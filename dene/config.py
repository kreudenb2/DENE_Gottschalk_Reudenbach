"""Explizite Modellannahmen und strikte Parameterprüfung."""
import copy
import json
import math
from pathlib import Path

DEFAULTS = {
    "model_year": 2025,
    "example_assumptions": True,
    "source": {"sharepoint_url": None, "access_route": "local_download",
               "load_shape": "WPuQ 2.0 / 2020_data_15min.hdf5 / SFH20 / HOUSEHOLD",
               "load_measurement_year": 2020, "weather_year": 2025, "spot_year": 2025},
    "columns": {},
    "pv": {"kwp": 5.0, "tilt_deg": 35, "azimuth_deg": 180},
    "battery": {"capacity_kwh": 7.0, "charge_kw": 4.6, "discharge_kw": 4.6,
                "eta_charge": math.sqrt(.9), "eta_discharge": math.sqrt(.9),
                "initial_kwh": 0.0, "terminal_policy": "free_reported"},
    "heat_pump": {"target_electric_kwh": 5000.0, "heat_limit_c": 15.0,
                  "indoor_c": 20.0, "cop_curve": [[-15, 2.0], [-7, 2.6], [2, 3.3], [7, 4.0], [15, 4.8], [25, 5.2]],
                  "electric_limit_kw": 8.0},
    "ev": {"km_year": 10000.0, "meter_kwh_per_100km": 16.3, "home_share": 1.0,
           "charge_kw": 11.0, "departure_hour": 7, "arrival_hour": 18,
           "weekday_weight": 1.0, "weekend_weight": .6},
    "rod": {"enabled": True, "power_kw": 3.0, "eta": 1.0, "start_hour": 0.0, "end_hour": 24.0},
    "checks": {"energy_tolerance_kwh": .02, "share_tolerance": 1e-8,
               "pv_tolerance_kwh_kwp": .1, "spot_mean_tolerance_eur_mwh": .02,
               "balance_tolerance_kwh": 1e-8},
    "graph": {"tenant_id": None, "client_id": None, "drive_id": None, "item_id": None,
              "scopes": ["Files.Read"], "resolve_share": False},
    "tariff": {"scenario": None, "metering_concept": None, "section_14a_module": None,
               "import_energy_eur_kwh": None, "export_eur_kwh_by_scenario": {},
               "network_energy_eur_kwh": None, "base_eur_year": None,
               "discount_eur_year": None, "metering_eur_year": None,
               "tax_rate": None, "network_reference": "RheinNetz statt nationaler AP1-Komponente"}
}


def load_config(path=None):
    result = copy.deepcopy(DEFAULTS)
    def merge(dst, src, prefix=""):
        for k, v in src.items():
            if k not in dst:
                raise ValueError(f"Unbekannter Parameter: {prefix}{k}")
            if isinstance(dst[k], dict) and k not in {"columns", "export_eur_kwh_by_scenario"}:
                if not isinstance(v, dict):
                    raise ValueError(f"{prefix}{k} muss ein Objekt sein")
                merge(dst[k], v, prefix + k + ".")
            else:
                dst[k] = v
    if path:
        merge(result, json.loads(Path(path).read_text(encoding="utf-8")))
    validate_config(result)
    return result


def validate_config(c):
    if c["model_year"] != 2025 or any(c["source"][k] != y for k, y in
            [("load_measurement_year", 2020), ("weather_year", 2025), ("spot_year", 2025)]):
        raise ValueError("Dieser Eingabevertrag gilt für Modell/Wetter/Spot 2025 und Lastform 2020.")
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
    if b["terminal_policy"] != "free_reported":
        raise ValueError("Batterie-Endzustand: free_reported erforderlich")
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
        raise ValueError("Heizgrenze darf Innentemperatur nicht überschreiten")
    if (c["pv"]["tilt_deg"], c["pv"]["azimuth_deg"]) != (35, 180):
        raise ValueError("Die importierte PV-Reihe gilt nur für 35° Neigung und Süden (180°).")
    if c["source"]["access_route"] not in ("local_download", "onedrive_sync"):
        raise ValueError("Lokaler Zugriffsweg: local_download oder onedrive_sync")
