"""AP6: Bezugspreis je Viertelstunde und Kosten eines Zeitraums.

Preise netto in ct/kWh, Energien in kWh. bezugspreis() und kosten() brauchen nur einen UTC-Index,
spot_eur_mwh und die Netzflüsse; AP7 kann sie direkt auf Ergebnisse von simulate() anwenden.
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
    """Zone von Modul 3 nach Ortszeit: niedrig, hoch oder normal; Endzeiten exklusiv, vor dem Start normal."""
    ort = index.tz_convert(TZ)
    viertel, gilt = ort.hour*4+ort.minute//15, ort >= pd.Timestamp(t["module3_from"], tz=TZ)
    niedrig, hoch = [gilt & np.isin(viertel, list(viertelstunden(*t[k]))) for k in ("low_hours", "high_hours")]
    return np.select([niedrig, hoch], ["niedrig", "hoch"], "normal")


def bezugspreis(q, config, tarif=None, modul=None):
    """Nettopreis je Viertelstunde in ct/kWh: Energie, Netzentgelt, Abgaben und Summe.

    Ohne Angabe gelten Tarif und Variante aus eingaben.py. modul2 gilt nur für den eigenen Zähler
    von Wärmepumpe und EV (kosten_modul2).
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
    """Jahresbetrag netto in EUR, abzüglich der Pauschale von Modul 1."""
    if modul == "modul2":
        return t["module2_base_eur"]
    return t["grid_base_eur"]-(0 if modul == "standard" else t["module1_eur"])


def kosten(q, config, tarif=None, modul=None):
    """Alle Bestandteile in EUR; die Vergütung ist negativ, die Summe der Bestandteile sind die Kosten."""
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
    """Näherung mit eigenem Zähler für Wärmepumpe und EV, deshalb ohne PV- und Batteriestrom."""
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
        zone = tarifzone(q.index, {**t, "module3_from": start})
        return [float(q.grid_import_kwh[zone == z].sum()/bezug) for z in ("niedrig", "hoch")]
    def zeile(fall, kwh, niedrig, hoch):
        preis = niedrig*t["module3_low_ct_kwh"]+hoch*t["module3_high_ct_kwh"]+(1-niedrig-hoch)*t["grid_ct_kwh"]
        return {"Fall": fall, "Netzbezug [kWh]": kwh, "Anteil Niedriglast [%]": 100*niedrig, "Anteil Hochlast [%]": 100*hoch,
                "Arbeitspreis im Mittel [ct/kWh]": preis, "Netzentgelt [EUR/a]": kwh*preis/100+grundpreis("modul1+3", t)}
    return pd.DataFrame([zeile("AP1: gleichmäßig, Modul 3 ganzjährig", AP1_VERBRAUCH_KWH, *gleich),
                         zeile("AP4_5: gleichmäßig, Modul 3 ganzjährig", bezug, *gleich),
                         zeile("AP4_5: Viertelstunden, Modul 3 ganzjährig", bezug, *echt("2025-01-01")),
                         zeile(f"AP4_5: Viertelstunden, Modul 3 ab {t['module3_from']}", bezug, *echt(t["module3_from"])),
                         zeile("AP4_5: nur Modul 1", bezug, 0, 0)])
