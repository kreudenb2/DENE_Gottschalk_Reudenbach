"""Modellparameter aus eingaben.py lesen, als config-Wörterbuch ablegen und prüfen.

Platz im Ablauf: erster Schritt jedes Laufs. load_config() übersetzt die Namen aus eingaben.py in Schlüssel,
z. B. PV_LEISTUNG_KWP -> config["pv"]["kwp"], WP_TEMPERATURBAND_K -> config["flex"]["band_k"].
Danach lesen simulation.py, flexibilitaet.py, kosten.py, optimierung.py und ha_schnittstelle.py nur noch config.
Wichtigste Funktionen: load_config(), validate_config(), pruefe_tarif(), pruefe_netzgrenze(), viertelstunden().
"""
from datetime import date
import math
from . import eingaben as e

# Feste Prüftoleranzen der Datenprüfung und Bilanzprüfung, keine Nutzereingaben.
PRUEFGRENZEN = {"energy_tolerance_kwh": .02, "share_tolerance": 1e-8, "pv_tolerance_kwh_kwp": .1,
                "spot_mean_tolerance_eur_mwh": .02, "balance_tolerance_kwh": 1e-8}

# Größter belegter Temperaturschritt (Bampoulas et al., 2021); Obergrenze für WP_TEMPERATURBAND_K.
TEMPERATURBAND_MAX_K = 2.2

TARIFE, MODULE = ("dynamisch", "fest"), ("standard", "modul1", "modul1+3")


def load_config():
    """Parameter als verschachteltes Wörterbuch; jeder Aufruf liefert ein neues Wörterbuch.

    Gruppen: pv, battery, heat_pump, ev, rod (Heizstab), flex (AP5), checks (feste Toleranzen),
    tariff (AP6), opt (AP7). Die Batterie startet immer leer (initial_kwh = 0); AP5 und AP7 setzen
    für Wochen in einer Kopie den Stand aus dem Jahreslauf (flexibilitaet.py, zeitraum()).
    """
    c = {
        "pv": {"kwp": e.PV_LEISTUNG_KWP},
        "battery": {"capacity_kwh": e.BATTERIE_KAPAZITAET_KWH, "charge_kw": e.BATTERIE_LADELEISTUNG_KW,
                    "discharge_kw": e.BATTERIE_ENTLADELEISTUNG_KW, "eta_charge": e.BATTERIE_WIRKUNGSGRAD_LADEN,
                    "eta_discharge": e.BATTERIE_WIRKUNGSGRAD_ENTLADEN, "initial_kwh": 0.0},
        "heat_pump": {"target_electric_kwh": e.WP_JAHRESSTROM_KWH, "heat_limit_c": e.HEIZGRENZE_C,
                      "indoor_c": e.RAUMTEMPERATUR_C, "cop_curve": [list(p) for p in e.COP_KENNLINIE],
                      "electric_limit_kw": e.WP_MAX_LEISTUNG_KW},
        "ev": {"km_year": e.EV_STRECKE_KM, "meter_kwh_per_100km": e.EV_VERBRAUCH_KWH_100KM,
               "home_share": e.EV_HEIMLADEANTEIL, "charge_kw": e.EV_LADELEISTUNG_KW,
               "departure_hour": e.EV_ABFAHRT_H, "arrival_hour": e.EV_ANKUNFT_H,
               "weekday_weight": e.EV_GEWICHT_WERKTAG, "weekend_weight": e.EV_GEWICHT_WOCHENENDE},
        "rod": {"enabled": e.HEIZSTAB_AKTIV, "power_kw": e.HEIZSTAB_LEISTUNG_KW, "eta": e.HEIZSTAB_WIRKUNGSGRAD,
                "start_hour": e.HEIZSTAB_START_H, "end_hour": e.HEIZSTAB_ENDE_H},
        "flex": {"ev_capacity_kwh": e.EV_BATTERIE_KWH, "ev_start_share": e.EV_START_LADESTAND,
                 "ev_reserve_share": e.EV_MINDESTRESERVE, "ev_slow_kw": e.EV_LANGSAM_KW,
                 "band_k": e.WP_TEMPERATURBAND_K, "building_kwh_k": e.GEBAEUDE_WAERMEKAPAZITAET_KWH_K,
                 "preheat_kw": e.WP_VORHEIZEN_MAX_KW, "grid_charging": e.NETZLADEN_AKTIV,
                 "surcharge_ct_kwh": e.PREISBESTANDTEILE_CT_KWH, "cheap_share": e.GUENSTIG_ANTEIL},
        "checks": dict(PRUEFGRENZEN),
        "tariff": {"name": e.TARIF, "module": e.MODUL_14A, "energy_ct_kwh": e.ENERGIE_FEST_CT_KWH,
                   "levies_ct_kwh": {"vertrieb": e.VERTRIEB_CT_KWH, "messstellenbetrieb": e.MESSSTELLENBETRIEB_CT_KWH,
                                     "konzession": e.KONZESSIONSABGABE_CT_KWH, "kwkg": e.KWKG_UMLAGE_CT_KWH,
                                     "netznutzung": e.BESONDERE_NETZNUTZUNG_CT_KWH, "offshore": e.OFFSHORE_UMLAGE_CT_KWH,
                                     "stromsteuer": e.STROMSTEUER_CT_KWH},
                   "grid_base_eur": e.NETZ_GRUNDPREIS_EUR, "grid_ct_kwh": e.NETZ_ARBEITSPREIS_CT_KWH,
                   "module1_eur": e.MODUL1_PAUSCHALE_EUR, "module2_base_eur": e.MODUL2_GRUNDPREIS_EUR,
                   "module2_ct_kwh": e.MODUL2_ARBEITSPREIS_CT_KWH, "module3_low_ct_kwh": e.MODUL3_NIEDRIG_CT_KWH,
                   "module3_high_ct_kwh": e.MODUL3_HOCH_CT_KWH, "low_hours": tuple(e.MODUL3_NIEDRIG_H),
                   "high_hours": tuple(e.MODUL3_HOCH_H), "module3_from": e.MODUL3_AB, "vat": e.UMSATZSTEUER,
                   "export_ct_kwh": e.EINSPEISEVERGUETUNG_CT_KWH, "pv_lcoe_ct_kwh": e.PV_GESTEHUNGSKOSTEN_CT_KWH},
        "opt": {"grid_limit_kw": e.AP7_NETZGRENZE_KW, "grid_limits_kw": tuple(e.AP7_NETZGRENZEN_VERGLEICH_KW),
                "plot_limit_kw": e.AP7_NETZGRENZE_GRAFIK_KW, "lcoe_range_ct_kwh": tuple(e.AP7_LCOE_SPANNE_CT_KWH)},
    }
    validate_config(c)
    return c


def viertelstunden(von_h, bis_h):
    """Viertelstunden (0 bis 95) eines Zeitfensters, auch über Mitternacht; Ende exklusiv.

    Beispiel: 23,75 bis 5,75 Uhr ergibt die Viertelstunden 95 und 0 bis 22 (24 Stück, 6 Stunden).
    """
    a, b = int(von_h*4), int(bis_h*4)
    return {i % 96 for i in range(a, b if a < b else b+96)}


def pruefe_tarif(tarif, modul, module=MODULE):
    """Unbekannte Tarife und Netzentgeltvarianten mit den erlaubten Werten abweisen."""
    for name, wert, erlaubt in (("Tarif", tarif, TARIFE), ("§ 14a-Variante", modul, module)):
        if wert not in erlaubt:
            raise ValueError(f"{name} '{wert}' ist unzulässig; erlaubt: {', '.join(erlaubt)}")


def validate_tariff(t):
    """AP6-Preise, Zeitfenster und Startdatum prüfen."""
    pruefe_tarif(t["name"], t["module"])
    preise = {**t, **t["levies_ct_kwh"]}
    for key in set(preise)-{"name", "module", "levies_ct_kwh", "low_hours", "high_hours", "module3_from"}:
        if not isinstance(preise[key], (int, float)) or not math.isfinite(preise[key]) or preise[key] < 0:
            raise ValueError(f"tariff.{key} muss eine endliche, nichtnegative Zahl sein")
    if t["vat"] > 1:
        raise ValueError("UMSATZSTEUER als Anteil zwischen 0 und 1 angeben, z. B. 0.19")
    for von, bis in (t["low_hours"], t["high_hours"]):
        if not 0 <= von < 24 or not 0 < bis <= 24 or von == bis or von*4 != int(von*4) or bis*4 != int(bis*4):
            raise ValueError("Zeitfenster von Modul 3 müssen zwischen 0 und 24 Uhr auf dem 15-Minuten-Raster liegen")
    if viertelstunden(*t["low_hours"]) & viertelstunden(*t["high_hours"]):
        raise ValueError("Niedriglast und Hochlast von Modul 3 dürfen sich nicht überschneiden")
    try:
        date.fromisoformat(t["module3_from"])
    except (TypeError, ValueError):
        raise ValueError(f"MODUL3_AB '{t['module3_from']}' ist kein Datum; erlaubt: JJJJ-MM-TT") from None


def validate_config(c):
    """Physikalisch unzulässige Werte mit verständlicher Meldung abweisen (ValueError).

    Geprüft werden u. a.: alle Zahlen endlich und nicht negativ, Wirkungsgrade in (0, 1], Batterie startet leer,
    Zeiten auf dem 15-Minuten-Raster, Abfahrt vor Ankunft, COP-Kennlinie steigend sortiert, Heizgrenze nicht über
    der Raumtemperatur, EV-Mindestreserve <= Start-Ladestand, Temperaturband höchstens 2,2 K, Vorheizleistung
    höchstens WP-Maximalleistung, danach Tarif (validate_tariff()) und Netzgrenzen (pruefe_netzgrenze()).
    """
    for group in ("pv", "battery", "heat_pump", "ev", "rod", "flex", "checks"):
        for key, value in c[group].items():
            if isinstance(value, (int, float)) and (not math.isfinite(value) or value < 0):
                raise ValueError(f"{group}.{key} muss endlich und nichtnegativ sein")
    b, t, h, e = (c[k] for k in ("battery", "rod", "heat_pump", "ev"))
    for value in (b["eta_charge"], b["eta_discharge"], t["eta"]):
        if not 0 < value <= 1:
            raise ValueError("Wirkungsgrade müssen in (0, 1] liegen")
    if b["initial_kwh"] != 0:
        raise ValueError("Batterie beginnt leer: unbekannte Herkunft einer Anfangsladung vermeiden.")
    if not isinstance(t["enabled"], bool) or not 0 <= t["start_hour"] < 24 or not 0 < t["end_hour"] <= 24:
        raise ValueError("Heizstab-Freigabe benötigt bool und Stunden im Bereich 0 bis 24")
    if any(t[k]*4 != int(t[k]*4) for k in ("start_hour", "end_hour")):
        raise ValueError("Heizstab-Zeiten müssen auf dem 15-Minuten-Raster liegen")
    if not 0 <= e["home_share"] <= 1 or not 0 <= e["departure_hour"] < e["arrival_hour"] < 24:
        raise ValueError("EV: 0 <= Abfahrt < Ankunft < 24 und Heimladeanteil in [0,1] erforderlich")
    if any(e[k] * 4 != int(e[k] * 4) for k in ("departure_hour", "arrival_hour")):
        raise ValueError("EV-Zeiten müssen auf dem 15-Minuten-Raster liegen")
    curve = h["cop_curve"]
    if len(curve) < 2 or any(len(p) != 2 or not all(math.isfinite(v) for v in p) or p[1] < 1 for p in curve):
        raise ValueError("COP-Kennlinie braucht mindestens zwei endliche Punkte mit COP >= 1")
    if any(curve[i][0] >= curve[i+1][0] for i in range(len(curve)-1)):
        raise ValueError("COP-Stütztemperaturen müssen streng steigen")
    if h["indoor_c"] < h["heat_limit_c"]:
        raise ValueError("Heizgrenze darf Raumtemperatur nicht überschreiten")
    f = c["flex"]
    if f["ev_capacity_kwh"] <= 0 or not 0 <= f["ev_reserve_share"] <= f["ev_start_share"] <= 1:
        raise ValueError("EV: Batterie > 0 kWh und 0 <= Mindestreserve <= Start-Ladestand <= 1 erforderlich")
    if not 0 < f["ev_slow_kw"] <= e["charge_kw"]:
        raise ValueError(f"EV_LANGSAM_KW muss über 0 und höchstens bei {e['charge_kw']:g} kW liegen")
    if f["band_k"] > TEMPERATURBAND_MAX_K:
        raise ValueError(f"WP_TEMPERATURBAND_K muss zwischen 0 und {TEMPERATURBAND_MAX_K:g} K liegen")
    if f["building_kwh_k"] <= 0 or f["preheat_kw"] > h["electric_limit_kw"]:
        raise ValueError("Wärmekapazität > 0 und WP_VORHEIZEN_MAX_KW höchstens WP_MAX_LEISTUNG_KW erforderlich")
    if not isinstance(f["grid_charging"], bool) or f["cheap_share"] > 1:
        raise ValueError("NETZLADEN_AKTIV benötigt True/False, GUENSTIG_ANTEIL einen Wert zwischen 0 und 1")
    validate_tariff(c["tariff"])
    o = c["opt"]
    for wert in (o["grid_limit_kw"], o["plot_limit_kw"], *o["grid_limits_kw"]):
        pruefe_netzgrenze(wert)
    if len(o["lcoe_range_ct_kwh"]) != 2 or not all(isinstance(x, (int, float)) and 0 <= x < math.inf for x in o["lcoe_range_ct_kwh"]):
        raise ValueError("AP7_LCOE_SPANNE_CT_KWH braucht zwei endliche, nichtnegative Werte (niedrig, hoch)")


def pruefe_netzgrenze(wert):
    """Netzgrenze in kW: None oder eine endliche Zahl über 0."""
    if wert is not None and (isinstance(wert, bool) or not isinstance(wert, (int, float)) or not 0 < wert < math.inf):
        raise ValueError(f"Netzgrenze '{wert}' ist unzulässig; erlaubt: keine Angabe oder eine Zahl über 0 kW")
    return wert
