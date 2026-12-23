"""AP2: Excel-Mappe aus daten/ nur lesend importieren.

Platz im Ablauf: erster Rechenschritt von jahr; danach prüft quality.py die Daten. Spalten der Mappe werden
in kurze Namen übersetzt (COLUMNS), die Zeitachse ist UTC, dazu Ortszeit und Ortsdatum Europe/Berlin.
Wichtigste Funktionen: import_workbook(), expected_index(), aggregate_daily(). DT = 0,25 h je Viertelstunde.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import zipfile
import pandas as pd
import openpyxl

TZ = "Europe/Berlin"
DT = .25
COLUMNS = {
    "utc": "Intervallbeginn UTC", "local_source": "Intervallbeginn Ortszeit",
    "date_source": "Kalendertag Ortszeit", "date": "Datum", "day_type": "Tagtyp",
    "measurement_day": "WPuQ-Messtag 2020", "note": "Prüfhinweis",
    "household_kwh": "Haushaltslast WPuQ, 15-min-Quelle [kWh]",
    "h0_kwh": "Haushaltslast H0 aus AP1 [kWh]", "h25_kwh": "Haushaltslast H25 (BDEW) [kWh]",
    "p25_share": "Netzbezug Haushalt mit PV (P25) [Anteil/a]",
    "s25_share": "Netzbezug Haushalt mit PV und Speicher (S25) [Anteil/a]",
    "pv_kwh_kwp": "PV-Ertrag Köln-Deutz [kWh/kWp]",
    "global_wh_m2": "Globalstrahlung horizontal [Wh/m²]",
    "diffuse_wh_m2": "Diffusstrahlung horizontal [Wh/m²]",
    "temperature_c": "Außentemperatur Köln/Bonn [°C]",
    "temperature_daily_c": "Außentemperatur im Tagesmittel [°C]",
    "spot_eur_mwh": "Day-Ahead-Spotpreis [EUR/MWh]",
    "pv_flag": "PV-Ergänzung", "temperature_flag": "Temperatur-Messlücke",
    "pvgis_kwh_kwp": "PVGIS-Vergleich (Stundenbasis) [kWh/kWp]",
}
ENERGIES = ["household_kwh", "h0_kwh", "h25_kwh", "p25_share", "s25_share", "pv_kwh_kwp"]
SHEETS = ["Lesehilfe", "Datenlogbuch AP2", "Tageswerte 2025", "Viertelstunden 2025", "Beispieltage", "Referenzdaten"]


@dataclass
class Inputs:
    """Eingelesene Daten: Viertelstunden, Tageswerte, Beispiele und Metadaten."""
    quarter: pd.DataFrame
    daily_source: pd.DataFrame
    examples: pd.DataFrame
    metadata: dict
    provenance: list
    annual_source: list


def expected_index():
    """Erwartetes UTC-Raster 2025: 35.040 Viertelstunden."""
    return pd.date_range("2024-12-31 23:00", "2025-12-31 23:00", freq="15min", inclusive="left", tz="UTC", name="utc")


def dates(values):
    """Datumszellen lesen; Zahlen ablehnen, sonst deutet pandas sie als Nanosekunden."""
    return values.map(lambda v: pd.to_datetime(v, errors="coerce") if not isinstance(v, (int, float)) else pd.NaT)


def hash_file(path):
    """SHA-256 einer Datei."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def import_workbook(path):
    """Mappe nur lesend importieren; Prüfsumme vor und nach dem Lesen vergleichen.

    Ablauf: Dateityp prüfen, SHA-256 bilden, Blätter und Spalten prüfen, Viertelstunden und Tageswerte lesen,
    Ortszeit und Kennzeichen ergänzen, Herkunftszeilen und Quellenlinks lesen, Prüfsumme erneut vergleichen.
    Ergebnis: Inputs mit quarter (35.040 Viertelstunden), daily_source (365 Tage), Beispieltagen und Metadaten.
    """
    path = Path(path)
    if path.suffix.lower() != ".xlsx" or not path.is_file() or not zipfile.is_zipfile(path):
        raise ValueError(f"Gültige .xlsx-Datei erforderlich: {path.name}")
    digest = hash_file(path)
    metadata = {"filename": path.name, "sha256": digest, "bytes": path.stat().st_size, "model_year": 2025}
    with pd.ExcelFile(path, engine="openpyxl") as book:
        missing = set(SHEETS) - set(book.sheet_names)
        if missing:
            raise ValueError(f"Fehlende Blätter: {sorted(missing)}; gefunden: {book.sheet_names}")
        # Spalten werden vor dem Laden der Datentabellen geprüft.
        for sheet, required in [("Viertelstunden 2025", ["utc", "local_source", "date_source"] + ENERGIES +
                    ["global_wh_m2", "diffuse_wh_m2", "temperature_c", "spot_eur_mwh", "pv_flag", "temperature_flag"]),
                    ("Tageswerte 2025", ["date", "day_type", "measurement_day", "note"] + ENERGIES +
                    ["temperature_daily_c", "pvgis_kwh_kwp"])]:
            header = pd.read_excel(book, sheet_name=sheet, header=4, nrows=0)
            absent = [COLUMNS[k] for k in required if COLUMNS[k] not in header.columns]
            if absent:
                raise ValueError(f"{sheet}: Spalten fehlen: {absent}")
        rename = {v: k for k, v in COLUMNS.items()}
        q = pd.read_excel(book, sheet_name="Viertelstunden 2025", header=4).rename(columns=rename)
        d = pd.read_excel(book, sheet_name="Tageswerte 2025", header=4).rename(columns=rename)
        examples = pd.read_excel(book, sheet_name="Beispieltage", header=3, nrows=4, usecols="A:I")
    annual = d.loc[d["date"].astype(str).str.strip().eq("Jahreswerte")].to_dict("records")
    parsed = dates(d["date"])
    invalid = parsed.isna() & ~d["date"].astype(str).str.strip().eq("Jahreswerte") & d["date"].notna()
    if invalid.any():
        raise ValueError(f"Tageswerte: unbekannte Nicht-Datumszeilen: {d.loc[invalid, 'date'].tolist()}")
    d = d.loc[parsed.notna()].copy()
    d.index = pd.DatetimeIndex(parsed[parsed.notna()], name="date")
    d = d.drop(columns="date")
    if d.index.has_duplicates or not d.index.equals(pd.date_range("2025-01-01", "2025-12-31", name="date")):
        raise ValueError("Tageswerte müssen 365 eindeutige, sortierte Datumszeilen für 2025 enthalten")
    d["measurement_day"] = dates(d["measurement_day"])
    utc = pd.to_datetime(q.pop("utc"), errors="coerce", utc=True, format="mixed")
    if utc.isna().any():
        raise ValueError("Ungültiger UTC-Schlüssel im Viertelstundenblatt")
    q.index = pd.DatetimeIndex(utc, name="utc")
    local = q.index.tz_convert(TZ)
    q["local_time"] = local
    q["date"] = local.tz_localize(None).normalize()
    for key in ENERGIES + ["global_wh_m2", "diffuse_wh_m2", "temperature_c", "spot_eur_mwh"]:
        q[key] = pd.to_numeric(q[key], errors="coerce")
    for key in ENERGIES + ["temperature_daily_c", "pvgis_kwh_kwp"]:
        d[key] = pd.to_numeric(d[key], errors="coerce")
    for key in ("day_type", "measurement_day", "note"):
        q[key] = q["date"].map(d[key])
    for key in ("pv_flag", "temperature_flag"):
        q[key] = q[key].fillna("").astype(str).str.strip()
    q["pv_replaced"] = q.pv_flag.ne("")
    q["pvgis_replaced"] = q.pv_flag.str.contains("PVGIS", case=False)
    q["temperature_replaced"] = q.temperature_flag.ne("")
    with zipfile.ZipFile(path) as archive:
        metadata["xlsx_members"] = len(archive.namelist())
    w = openpyxl.load_workbook(path, read_only=True, data_only=True)
    def rows(sheet, start=1, end=None):
        """Nicht leere Zeilen eines Blatts mit Excel-Zeilennummer."""
        return [{"excel_row": i, "values": list(row)} for i, row in enumerate(
                w[sheet].iter_rows(min_row=start, max_row=end, values_only=True), start) if any(v is not None for v in row)]
    provenance = rows("Datenlogbuch AP2", 58, 64)
    w.close()
    # Quellenlinks direkt aus dem ZIP-XML, ohne die 35.040 Zeilen erneut zu laden.
    import xml.etree.ElementTree as ET
    links = []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.startswith("xl/worksheets/_rels/") and name.endswith(".rels"):
                for el in ET.fromstring(z.read(name)):
                    if el.attrib.get("Type", "").endswith("/hyperlink"):
                        links.append(el.attrib["Target"])
    metadata["source_links"] = sorted(set(links))
    if hash_file(path) != digest:
        raise ValueError("Mappe änderte sich während des Imports. Bitte erneut ausführen.")
    return Inputs(q, d, examples, metadata, provenance, annual)


def aggregate_daily(q):
    """Energiemengen summieren; gleich lange Temperaturintervalle mitteln."""
    grouped = q.groupby("date", sort=True)
    d = grouped[ENERGIES].sum(min_count=1)
    d["temperature_c"] = grouped.temperature_c.mean()
    d["spot_eur_mwh"] = grouped.spot_eur_mwh.mean()
    for k in ("pv_replaced", "pvgis_replaced", "temperature_replaced"):
        d[k + "_intervals"] = grouped[k].sum()
    d["intervals"] = grouped.size()
    d["day_type"] = grouped.day_type.first()
    d["measurement_day"] = grouped.measurement_day.first()
    d["note"] = grouped.note.first()
    return d
