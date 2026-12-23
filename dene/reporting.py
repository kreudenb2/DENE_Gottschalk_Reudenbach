"""Ergebnisdateien schreiben: CSV, JSON und Markdown-Berichte.

Platz im Ablauf: am Ende von jahr (AP2 bis AP4); ap5 bis ap7 nutzen csv(). Schreibt u. a.
ergebnisse/ap2/datenpruefung.md, die AP5-Eingaben in ergebnisse/ap2/ und ergebnisse/ap4/stufen.md.
Wichtigste Funktionen: csv(), datenpruefung(), ap5_eingaben(), stufenbericht().
"""
import json
from datetime import date, datetime
from pathlib import Path
import numpy as np
import pandas as pd
from .importer import TZ
from .simulation import STAGES, rod_availability


def clean_json(value):
    """Werte in Standard-JSON umwandeln; NaN und NaT werden null."""
    if isinstance(value, dict):
        return {str(k): clean_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [clean_json(v) for v in value]
    if value is None or value is pd.NaT or value is pd.NA:
        return None
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (datetime, date, pd.Timestamp)):
        return value.isoformat()
    return value


def write_json(path, value):
    """JSON-Datei in UTF-8 schreiben, NaN als null (clean_json())."""
    Path(path).write_text(json.dumps(clean_json(value), ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def csv(df, path, index=True, float_format="%.12g"):
    """CSV mit UTF-8-BOM, Komma als Trenner und Punkt als Dezimalzeichen."""
    df.to_csv(path, index=index, encoding="utf-8-sig", float_format=float_format)


def markdown_table(df):
    """Tabelle als Markdown; Zahlen mit vier Nachkommastellen, NaN als Strich."""
    def cell(x):
        """Eine Zelle als Text; Zahl mit vier Stellen, NaN als Strich."""
        if isinstance(x, float):
            return f"{x:.4f}" if np.isfinite(x) else "–"
        return str(x).replace("|", "/").replace("\n", " ")
    rows = ["| " + " | ".join(map(str, df.columns)) + " |", "| " + " | ".join(["---"]*len(df.columns))+" |"]
    rows += ["| " + " | ".join(cell(x) for x in row) + " |" for row in df.itertuples(index=False, name=None)]
    return "\n".join(rows)


def pv_abschnitt(data, pv_monthly, pv_unusual):
    """PV-Vergleich je 1 kWp als Markdown."""
    if pv_monthly is None:
        return "Nicht berechnet, weil die Rasterprüfung fehlschlug."
    pv, pvgis = data.quarter.pv_kwh_kwp.sum(), data.daily_source.pvgis_kwh_kwp.sum()
    unusual = pv_unusual.reset_index(names="Datum").assign(Datum=lambda d: d.Datum.dt.date.astype(str))
    return f"""DWD-basiertes Modell der Mappe {pv:.2f} kWh/kWp gegenüber PVGIS {pvgis:.2f} kWh/kWp: {pv-pvgis:+.2f} kWh/kWp ({100*(pv/pvgis-1):+.2f} %).
Zwei Modellketten, keine Anlagenmessung.

{markdown_table(pv_monthly.reset_index(names="Monat"))}

Zehn Tage mit der größten Abweichung (Spalten `*_replaced_intervals`: Anzahl ersetzter Viertelstunden):

{markdown_table(unusual)}"""


def datenpruefung(path, data, checks, pv_monthly=None, pv_unusual=None):
    """AP2-Prüfbericht: Herkunft, alle Prüfungen, Ersatzwerte und PV-Vergleich."""
    rows = pd.DataFrame(checks.rows)
    failed = int(rows.status.ne("pass").sum())
    q = data.quarter
    replaced = pd.DataFrame([
        {"Kennzeichen": "PV-Ergänzung", "Viertelstunden": int(q.pv_replaced.sum())},
        {"Kennzeichen": "davon PVGIS-Ersatz (Strahlung leer)", "Viertelstunden": int(q.pvgis_replaced.sum())},
        {"Kennzeichen": "Temperatur-Messlücke ersetzt", "Viertelstunden": int(q.temperature_replaced.sum())}])
    links = "\n".join(f"- {x}" for x in data.metadata["source_links"])
    text = f"""# AP2 – Datenprüfbericht

Datei `daten/{data.metadata["filename"]}`, SHA-256 `{data.metadata["sha256"]}`. Die Mappe wird nur gelesen.
Zeitbasis: UTC-Raster mit 35.040 Viertelstunden; Ortsdatum Europe/Berlin (Umstelltage mit 92 bzw. 100 Intervallen).
Lastform WPuQ SFH20 (Messjahr 2020) auf Kalender 2025, Wetter und Spotpreise 2025.

**{len(rows)} Prüfungen, {failed} nicht bestanden.**

## Ersatzwerte

{markdown_table(replaced)}

Ersatzwerte stammen aus der Mappe und werden unverändert übernommen. Null- und Negativpreise sind gültige Werte.

## PV-Vergleich je 1 kWp (35°, Süd)

{pv_abschnitt(data, pv_monthly, pv_unusual)}

## Alle Prüfungen

{markdown_table(rows)}

## Quellenlinks der Mappe

{links}
"""
    Path(path).write_text(text, encoding="utf-8")


def ap5_eingaben(folder, data, config, heat, ev):
    """Zeitreihen, EV-Ladesitzungen und technische Grenzen für AP5."""
    q = data.quarter
    table = q[["local_time", "date", "temperature_c", "spot_eur_mwh", "pv_flag", "temperature_flag", "household_kwh"]].copy()
    table["pv_available_kwh"] = q.pv_kwh_kwp*config["pv"]["kwp"]
    table["rod_allowed"] = rod_availability(q.local_time, config)
    table["ev_available"] = ev.ev_home
    table["ev_energy_release_kwh"] = ev.ev_demand_kwh
    for k in heat:
        table[k] = heat[k]
    csv(table, folder/"ap5_inputs.csv")
    e = config["ev"]
    sessions = []
    end = pd.Timestamp("2026-01-01", tz=TZ)
    for stamp, energy in ev.loc[ev.ev_demand_kwh.gt(0), "ev_demand_kwh"].items():
        day = stamp.tz_convert(TZ).tz_localize(None).normalize()
        deadline = (day+pd.Timedelta(days=1, hours=e["departure_hour"])).tz_localize(TZ)
        sessions.append({"arrival_utc": stamp, "arrival_local": stamp.tz_convert(TZ),
                         "departure_deadline_utc": deadline.tz_convert("UTC"), "departure_deadline_local": deadline,
                         "effective_horizon_deadline_utc": min(deadline, end).tz_convert("UTC"), "required_meter_kwh": energy})
    csv(pd.DataFrame(sessions), folder/"ap5_ev_sessions.csv", False)
    write_json(folder/"ap5_flexibility.json", flexibilitaet(config, len(q)))


def flexibilitaet(config, rows):
    """Technische Grenzen je Komponente, getrennt von der AP4-Regel."""
    def p(value, unit):
        """Wert mit Einheit und Quelle eingaben.py."""
        return {"value": value, "unit": unit, "source": "dene/eingaben.py"}
    b, t, h, e = config["battery"], config["rod"], config["heat_pump"], config["ev"]
    unit = lambda k: "1" if k.startswith("eta") else "kW" if k.endswith("_kw") else "kWh"
    return {"schema_version": "2.1", "time": {"key": "utc", "timezone_local": TZ, "interval_hours": .25, "rows": rows},
      "inputs": "ap5_inputs.csv", "ev_sessions": "ap5_ev_sessions.csv", "reference_states": "../ap4/AP4_5_heizstab/quarter.csv",
      "components": {
       "battery": {"parameters": {k: p(v, unit(k)) for k, v in b.items()},
        "availability": "all intervals", "state_bounds_kwh": [0, b["capacity_kwh"]],
        "technical_constraints": ["energy conservation with directional efficiencies", "no simultaneous charge and discharge"],
        "ap4_rule": "PV-only surplus charging; residual-load discharge; no terminal target"},
       "ev": {"parameters": {"charge_limit": p(e["charge_kw"], "kW"), "initial_pending": p(0, "kWh")},
        "availability_column": "ev_available", "energy_release_column": "ev_energy_release_kwh",
        "technical_constraints": ["charging only when available", "meter energy fulfilled by each departure deadline", "zero backlog at horizon end"],
        "ap4_rule": "charge immediately after arrival", "vehicle_soc_model": False},
       "heat_pump": {"parameters": {"electric_limit": p(h["electric_limit_kw"], "kW"), "cop_curve": p(h["cop_curve"], "°C -> 1")},
        "availability": "all intervals", "demand_columns": ["space_heat_kwh"],
        "technical_constraints": ["space heat satisfied each interval", "HP heat + rod heat = simultaneous space heat"],
        "ap4_rule": "immediate residual space heat coverage", "building_thermal_mass_model": False},
       "rod": {"parameters": {"power_limit": p(t["power_kw"], "kW"), "eta": p(t["eta"], "1"), "enabled": p(t["enabled"], "bool"),
           "start_hour": p(t["start_hour"], "local hour"), "end_hour": p(t["end_hour"], "local hour")},
        "availability_column": "rod_allowed", "demand_limit_column": "space_heat_kwh",
        "technical_constraints": ["rod_heat <= simultaneous space_heat", "rod power <= power_limit", "no thermal storage"],
        "ap4_rule": "positive PV surplus after all-HP reference dispatch and battery charging; substitute HP heat in same interval"},
       "pv": {"parameters": {"installed_power": p(config["pv"]["kwp"], "kWp")}, "generation_column": "pv_available_kwh",
        "technical_constraints": ["generation = direct use + battery charging + export"],
        "ap4_rule": {"curtailment_kwh": 0, "export_allowed": True, "export_limit_kw": None}}}}


def stufenbericht(path, config, all_metrics, netzprofil):
    """AP4-Kurzbeschreibung aller Stufen mit Annahmen, Jahreswerten und P25/S25-Vergleich."""
    b, h, e, t = config["battery"], config["heat_pump"], config["ev"], config["rod"]
    table = pd.DataFrame.from_dict(all_metrics, orient="index")
    summary = pd.DataFrame({"Stufe": table.index, "Verbrauch kWh": table.load_kwh, "PV kWh": table.pv_kwh,
                            "Netzbezug kWh": table.grid_import_kwh, "Einspeisung kWh": table.grid_export_kwh,
                            "Autarkie %": table.self_sufficiency_ratio*100,
                            "Eigenverbrauch %": table.self_consumption_ratio.astype(float)*100,
                            "Netzspitze kW": table.grid_import_kw_max})
    stages = pd.DataFrame({"Stufe": list(STAGES), "Beschreibung": list(STAGES.values())})
    kennzahlen, monate, saisons = netzprofil
    text = f"""# AP4 – Stufen

Sechs kumulative Stufen auf 35.040 Viertelstunden des Jahres 2025. Eingaben: `dene/eingaben.py`.

{markdown_table(stages)}

## Annahmen und Regeln

- PV {config["pv"]["kwp"]:g} kWp: PV-Reihe der Mappe je kWp linear skaliert, keine Abregelung.
- Batterie {b["capacity_kwh"]:g} kWh nutzbar, Laden/Entladen je {b["charge_kw"]:g}/{b["discharge_kw"]:g} kW, Rundlauf {b["eta_charge"]*b["eta_discharge"]:.0%}. Start leer, nur PV-Überschuss lädt, Restlast entlädt.
- Wärmepumpe nur Raumwärme: Heizgradstunden unter {h["heat_limit_c"]:g} °C gegen {h["indoor_c"]:g} °C; einmalige Kalibrierung auf {h["target_electric_kwh"]:.0f} kWh Strom in Stufe 3, danach gleicher Wärmebedarf. COP-Kennlinie linear interpoliert.
- Elektrofahrzeug {e["km_year"]:.0f} km/a, {e["meter_kwh_per_100km"]:g} kWh/100 km am Zähler; lädt ab {e["arrival_hour"]} Uhr sofort mit bis zu {e["charge_kw"]:g} kW, fertig bis {e["departure_hour"]} Uhr. Kein Fahrzeug-SoC.
- Heizstab {t["power_kw"]:g} kW: ersetzt zeitgleich WP-Wärme, nur bei PV-Überschuss nach Batterieladung. Kein Wärmespeicher, kein Trinkwarmwasser.
- Autarkie = 1 − Netzbezug/Verbrauch; Eigenverbrauch = (PV − Einspeisung)/PV; Leistung = Viertelstundenenergie/0,25 h.

## Jahreswerte

{markdown_table(summary)}

Alle Kennzahlen: `kennzahlen.csv`; Bilanzprüfungen aller Stufen: `bilanzpruefung.csv`.

## Vergleich mit BDEW P25/S25

Normierter Netzbezug der Stufen PV (P25) und PV + Batterie (S25), jeweils Jahressumme 1. Einzelhaus gegenüber geglättetem Gruppenprofil.

{markdown_table(kennzahlen)}

{markdown_table(monate)}

{markdown_table(saisons)}
"""
    Path(path).write_text(text, encoding="utf-8")
