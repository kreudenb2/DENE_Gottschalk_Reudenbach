"""Modellparameter aus eingaben.py lesen und prüfen."""
import math
from . import eingaben as e

# Feste Prüftoleranzen der Datenprüfung und Bilanzprüfung, keine Nutzereingaben.
PRUEFGRENZEN = {"energy_tolerance_kwh": .02, "share_tolerance": 1e-8, "pv_tolerance_kwh_kwp": .1,
                "spot_mean_tolerance_eur_mwh": .02, "balance_tolerance_kwh": 1e-8}

# Für AP6 festzulegen; tariffs.require_tariff_decisions meldet fehlende Werte.
TARIF = {"scenario": None, "metering_concept": None, "section_14a_module": None,
         "import_energy_eur_kwh": None, "export_eur_kwh_by_scenario": {},
         "network_energy_eur_kwh": None, "base_eur_year": None, "discount_eur_year": None,
         "metering_eur_year": None, "tax_rate": None,
         "network_reference": "RheinNetz statt nationaler AP1-Komponente"}


def load_config():
    """Parameter als verschachteltes Wörterbuch für Simulation und Prüfungen."""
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
        "checks": dict(PRUEFGRENZEN),
        "tariff": dict(TARIF),
    }
    validate_config(c)
    return c


def validate_config(c):
    """Physikalisch unzulässige Werte mit verständlicher Meldung abweisen."""
    for group in ("pv", "battery", "heat_pump", "ev", "rod", "checks"):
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
