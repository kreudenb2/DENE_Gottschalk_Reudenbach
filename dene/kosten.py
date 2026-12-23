"""AP6: Bezugspreis je Viertelstunde und Kosten eines Zeitraums nach Tarif und § 14a EnWG.

Platz im Ablauf: nach AP4 und AP5; __main__.py, ap6() bewertet deren gespeicherte Viertelstunden. AP7
(optimierung.py) nutzt bezugspreis() als Preissignal und kosten() als Bewertung, ebenso das Dashboard.
Wichtigste Funktionen: tarifzone(), bezugspreis(), grundpreis(), kosten(), kosten_modul2().
Preise netto in ct/kWh, Energien in kWh je Viertelstunde, Beträge in EUR. bezugspreis() und kosten() brauchen
nur einen UTC-Index, spot_eur_mwh und die Netzflüsse grid_import_kwh, grid_export_kwh.
"""
from itertools import product
import numpy as np
import pandas as pd
from .config import TARIFE, MODULE, pruefe_tarif, viertelstunden
from .importer import TZ

BESTANDTEILE = {"energie": "Energie [EUR]", "netzentgelt": "Netzentgelt Arbeitspreis [EUR]", "abgaben": "Abgaben und Vertrieb [EUR]"}
KOSTEN = "Kosten [EUR]"
AP1_VERBRAUCH_KWH = 8800    # Haushalt 3.800 + Wärmepumpe 5.000, AP1/netzentgelte.py


# --- Kostenfunktion ---

def tarifzone(index, t):
    """Zone von Modul 3 je Viertelstunde nach Ortszeit: "niedrig", "hoch" oder "normal".

    Schwellen: vor MODUL3_AB (2025-04-01) immer "normal". Danach "niedrig" in MODUL3_NIEDRIG_H (23:45 bis
    05:45 Uhr), "hoch" in MODUL3_HOCH_H (18:00 bis 20:15 Uhr), sonst "normal". Endzeiten exklusiv.
    """
    ort = index.tz_convert(TZ)
    viertel, gilt = ort.hour*4+ort.minute//15, ort >= pd.Timestamp(t["module3_from"], tz=TZ)
    niedrig, hoch = [gilt & np.isin(viertel, list(viertelstunden(*t[k]))) for k in ("low_hours", "high_hours")]
    return np.select([niedrig, hoch], ["niedrig", "hoch"], "normal")


def bezugspreis(q, config, tarif=None, modul=None):
    """Nettopreis je Viertelstunde in ct/kWh: Energie, Netzentgelt, Abgaben und Summe.

    Zweck:     Preis jeder bezogenen kWh ohne Umsatzsteuer; Grundlage für kosten() und das Preissignal in AP7.
    Ablauf:
      1. Energie: dynamisch = Day-Ahead-Preis / 10 (negative Preise bleiben negativ); fest = ENERGIE_FEST_CT_KWH.
      2. Netzentgelt: standard und modul1 = NETZ_ARBEITSPREIS_CT_KWH; modul2 = MODUL2_ARBEITSPREIS_CT_KWH;
         modul1+3 = Preis der Zone aus tarifzone() (niedrig, hoch oder normal = Arbeitspreis).
      3. Abgaben: Summe der sieben festen Bestandteile (Vertrieb bis Stromsteuer), Standard 11,24 ct/kWh.
      4. bezugspreis = Energie + Netzentgelt + Abgaben.
    Schwellen: Modul 1 senkt nicht den Arbeitspreis, sondern nur den Grundpreis (grundpreis()).
               modul2 gilt nur für den eigenen Zähler von Wärmepumpe und EV (kosten_modul2()).
    Eingaben:  TARIF ("dynamisch") und MODUL_14A ("modul1+3"), wenn tarif oder modul fehlen; ENERGIE_FEST_CT_KWH 11,39;
               NETZ_ARBEITSPREIS_CT_KWH 5,77; MODUL2_ARBEITSPREIS_CT_KWH 2,31; MODUL3_NIEDRIG_CT_KWH 1,73;
               MODUL3_HOCH_CT_KWH 10,34
    Ergebnis:  Tabelle je Viertelstunde: energie, netzentgelt, abgaben, bezugspreis [ct/kWh netto]
    """
    t = config["tariff"]
    tarif, modul = tarif or t["name"], modul or t["module"]
    pruefe_tarif(tarif, modul, MODULE+("modul2",))
    netz = {"normal": t["grid_ct_kwh"], "niedrig": t["module3_low_ct_kwh"], "hoch": t["module3_high_ct_kwh"]}
    p = pd.DataFrame(index=q.index)
    p["energie"] = q.spot_eur_mwh/10 if tarif == "dynamisch" else t["energy_ct_kwh"]
    p["netzentgelt"] = t["module2_ct_kwh"] if modul == "modul2" else netz["normal"]
    if modul == "modul1+3":
        p["netzentgelt"] = [netz[z] for z in tarifzone(q.index, t)]
    p["abgaben"] = sum(t["levies_ct_kwh"].values())
    p["bezugspreis"] = p.sum(axis=1)
    return p


def grundpreis(modul, t):
    """Grundpreis des Netzentgelts netto [EUR/a]: 160 EUR; mit modul1 oder modul1+3 abzüglich 110,50 EUR = 49,50 EUR.

    modul2 hat einen eigenen Zähler mit MODUL2_GRUNDPREIS_EUR (Standard 0). Eingaben: NETZ_GRUNDPREIS_EUR,
    MODUL1_PAUSCHALE_EUR, MODUL2_GRUNDPREIS_EUR.
    """
    if modul == "modul2":
        return t["module2_base_eur"]
    return t["grid_base_eur"]-(0 if modul == "standard" else t["module1_eur"])


def kosten(q, config, tarif=None, modul=None):
    """Kosten eines lückenlosen Zeitraums in EUR, aufgeteilt in Bestandteile.

    Zweck:     Zielgröße für AP6, AP7 und das Dashboard.
    Ablauf:
      1. Energie, Netzentgelt und Abgaben: Summe aus Netzbezug [kWh] * Preisbestandteil [ct/kWh] / 100, netto.
      2. Grundpreis netto anteilig: grundpreis() * Tage / 365. Tage = Kalendertage nach Ortszeit, deshalb zählt
         auch eine Woche mit Zeitumstellung genau 7 Tage.
      3. Umsatzsteuer = UMSATZSTEUER * (Energie + Netzentgelt + Abgaben + Grundpreis).
         Nur der Bezug ist steuerpflichtig.
      4. Einspeisevergütung = - Einspeisung [kWh] * EINSPEISEVERGUETUNG_CT_KWH / 100, ohne Umsatzsteuer.
         Sie ist negativ, weil sie ein Erlös ist: so ergibt die Summe aller Bestandteile direkt die Kosten.
      5. Kosten [EUR] = Summe der Bestandteile; negativ heißt, die Vergütung übersteigt den Bezug.
    Eingaben:  UMSATZSTEUER [-], 0,19; EINSPEISEVERGUETUNG_CT_KWH [ct/kWh], 8,20; dazu alle aus bezugspreis()
               und grundpreis()
    Ergebnis:  Wörterbuch mit sieben Beträgen in EUR, der letzte ist "Kosten [EUR]"
    """
    t = config["tariff"]
    p = bezugspreis(q, config, tarif, modul)
    ort = q.index.tz_convert(TZ).tz_localize(None)     # Kalendertage, auch bei Zeitumstellung
    tage = (ort[-1]-ort[0]+pd.Timedelta(minutes=15))/pd.Timedelta(days=1)
    k = {name: float((q.grid_import_kwh*p[spalte]).sum()/100) for spalte, name in BESTANDTEILE.items()}
    k["Grundpreis abzüglich Pauschale [EUR]"] = grundpreis(modul or t["module"], t)*tage/365
    k["Umsatzsteuer [EUR]"] = t["vat"]*sum(k.values())
    k["Einspeisevergütung [EUR]"] = 0-float(q.grid_export_kwh.sum()*t["export_ct_kwh"]/100)
    k[KOSTEN] = sum(k.values())
    return k


# --- Auswertung gespeicherter Ergebnisse ---

def kostentabelle(reihen, config, tarife=TARIFE, module=MODULE, name="Stufe"):
    """Eine Zeile je Tarif, Variante und Ergebnisreihe."""
    return pd.DataFrame([{"Tarif": tarif, "Variante": modul, name: fall, **kosten(q, config, tarif, modul)}
                         for tarif, modul in product(tarife, module) for fall, q in reihen.items()])


def jahreskosten(ap4, config, tarife=TARIFE, module=MODULE):
    """Kosten der sechs Stufen; PV-Gestehungskosten nur als Zusatzspalte, nicht in den Kosten enthalten."""
    tabelle = kostentabelle(ap4, config, tarife, module)
    lcoe = {stufe: float(q.pv_kwh.sum()*config["tariff"]["pv_lcoe_ct_kwh"]/100) for stufe, q in ap4.items()}
    return tabelle.assign(**{"PV-Gestehungskosten, getrennt [EUR]": tabelle.Stufe.map(lcoe)})


def wochenkosten(wochen, config, tarife=("dynamisch",), module=MODULE):
    """Kosten der AP5-Wochen mit allen fünf Fällen."""
    tabellen = {woche: kostentabelle(faelle, config, tarife, module, "Fall") for woche, faelle in wochen.items()}
    return pd.concat(tabellen, names=["Woche"]).reset_index(level=0).reset_index(drop=True)


def kosten_modul2(ap4, config, tarif=None):
    """Modul 2: Näherung mit eigenem Zähler für Wärmepumpe und EV, deshalb ohne PV- und Batteriestrom.

    Ablauf: Haus = Stufe AP4_2_batterie (Haushalt mit PV und Batterie) im Tarif standard. Geräte = WP- und
    EV-Strom aus Stufe AP4_4_elektrofahrzeug, vollständig aus dem Netz zum Modul-2-Arbeitspreis, ohne Einspeisung.
    Beide Kostenrechnungen werden je Bestandteil addiert, also auch zwei Grundpreise (160 EUR + 0 EUR).
    Ergebnis: Wörterbuch wie kosten() in EUR.
    """
    haus, geraete = ap4["AP4_2_batterie"], ap4["AP4_4_elektrofahrzeug"]
    geraete = geraete.assign(grid_import_kwh=geraete.hp_kwh+geraete.ev_kwh, grid_export_kwh=0.0)
    a, b = kosten(haus, config, tarif, "standard"), kosten(geraete, config, tarif, "modul2")
    return {name: a[name]+b[name] for name in a}


def modul2_vergleich(ap4, config, tarife=TARIFE):
    """Modul 2 gegen die drei Varianten bei gleicher Ausstattung (Wärmepumpe und EV, ohne Heizstab)."""
    stufe = "AP4_4_elektrofahrzeug"
    zeilen = [{"Tarif": tarif, "Variante": "modul2 (Näherung)", **kosten_modul2(ap4, config, tarif)} for tarif in tarife]
    return pd.concat([kostentabelle({stufe: ap4[stufe]}, config, tarife).drop(columns="Stufe"), pd.DataFrame(zeilen)], ignore_index=True)


def ap1_vergleich(q, config):
    """Netzentgelt netto: AP1 rechnet Modul 3 ganzjährig mit gleichmäßigem Tagesverbrauch."""
    t, bezug = config["tariff"], float(q.grid_import_kwh.sum())
    gleich = [len(viertelstunden(*t[k]))/96 for k in ("low_hours", "high_hours")]
    def echt(start):
        """Anteile des Netzbezugs in Niedrig- und Hochlast [-], wenn Modul 3 ab start gilt."""
        zone = tarifzone(q.index, {**t, "module3_from": start})
        return [float(q.grid_import_kwh[zone == z].sum()/bezug) for z in ("niedrig", "hoch")]
    def zeile(fall, kwh, niedrig, hoch):
        """Mittlerer Arbeitspreis [ct/kWh] aus den Zonenanteilen und Netzentgelt [EUR/a] mit Grundpreis."""
        preis = niedrig*t["module3_low_ct_kwh"]+hoch*t["module3_high_ct_kwh"]+(1-niedrig-hoch)*t["grid_ct_kwh"]
        return {"Fall": fall, "Netzbezug [kWh]": kwh, "Anteil Niedriglast [%]": 100*niedrig, "Anteil Hochlast [%]": 100*hoch,
                "Arbeitspreis im Mittel [ct/kWh]": preis, "Netzentgelt [EUR/a]": kwh*preis/100+grundpreis("modul1+3", t)}
    return pd.DataFrame([zeile("AP1: gleichmäßig, Modul 3 ganzjährig", AP1_VERBRAUCH_KWH, *gleich),
                         zeile("AP4_5: gleichmäßig, Modul 3 ganzjährig", bezug, *gleich),
                         zeile("AP4_5: Viertelstunden, Modul 3 ganzjährig", bezug, *echt("2025-01-01")),
                         zeile(f"AP4_5: Viertelstunden, Modul 3 ab {t['module3_from']}", bezug, *echt(t["module3_from"])),
                         zeile("AP4_5: nur Modul 1", bezug, 0, 0)])
