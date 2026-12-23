"""AP2: Quell- und Rasterprüfungen, ohne Auswertung des Anzeigetextes Prüfhinweis.

Platz im Ablauf: direkt nach importer.py; scheitert eine Prüfung, bricht jahr ab und schreibt
ergebnisse/ap2/datenpruefung.md. Checks sammelt Prüfungen auch für validation.py.
Wichtigste Funktionen: Checks, check_inputs().
"""
import numpy as np
import pandas as pd
from .importer import expected_index, aggregate_daily, ENERGIES, TZ


class Checks:
    """Sammelt Prüfergebnisse als Tabellenzeilen."""
    def __init__(self):
        """Leere Liste der Prüfzeilen."""
        self.rows = []

    def add(self, name, actual, reference, ok, source="Arbeitsmappe", interpretation="", severity="error"):
        """Eine Prüfung eintragen; ok entscheidet über "pass" oder severity."""
        numeric = isinstance(actual, (float, int, np.number)) and isinstance(reference, (float, int, np.number))
        self.rows.append({"check": name, "source": source, "result": actual, "reference": reference,
                          "deviation": float(actual-reference) if numeric else None,
                          "status": "pass" if bool(ok) else severity, "interpretation": interpretation})

    def near(self, name, actual, reference, tol, **kwargs):
        """Bestanden, wenn |actual - reference| <= tol und actual endlich ist."""
        self.add(name, float(actual), float(reference), np.isfinite(actual) and abs(actual-reference) <= tol, **kwargs)

    @property
    def failed(self):
        """Wahr, wenn mindestens eine Prüfung den Status "error" hat."""
        return any(r["status"] == "error" for r in self.rows)


def check_inputs(data, config):
    """AP2: Raster, Vollständigkeit, Jahressummen, Ersatzwerte und Herkunft prüfen.

    Kontrollwerte stammen aus der Mappe, z. B. 35.040 Viertelstunden, 3.800 kWh je Haushaltsprofil,
    1.084,50 kWh/kWp PV, 89,32 EUR/MWh mittlerer Spotpreis. Ergebnis: Checks und berechnete Tageswerte
    (None, wenn schon das Zeitraster falsch ist).
    """
    q, d = data.quarter, data.daily_source
    c = Checks()
    idx = expected_index()
    c.add("UTC-Raster vollständig, eindeutig und sortiert", len(q), 35040, q.index.equals(idx),
          interpretation="2024-12-31 23:00Z inklusive bis 2025-12-31 23:00Z exklusive; 15 Minuten.")
    if not q.index.equals(idx):
        return c, None
    calculated = aggregate_daily(q)
    c.near("Lokale Tage", len(calculated), 365, 0)
    for date, n in [("2025-03-30", 92), ("2025-10-26", 100)]:
        c.near("DST " + date, calculated.loc[date, "intervals"], n, 0)
    local_source = pd.to_datetime(q.local_source, utc=True, errors="coerce", format="mixed")
    c.add("Ortszeit-Quellfeld entspricht UTC", int((local_source.array == q.index).sum()), len(q),
          np.all(local_source.array == q.index))
    date_source = pd.to_datetime(q.date_source, errors="coerce")
    c.add("Ortsdatum-Quellfeld", int((date_source == q.date).sum()), len(q), (date_source == q.date).all())
    for key in ENERGIES + ["temperature_c", "spot_eur_mwh"]:
        missing = int((~np.isfinite(q[key])).sum())
        c.near("Gültige Werte " + key, len(q)-missing, 35040, 0)
        if key in ENERGIES:
            c.near("Negative Werte " + key, int((q[key] < 0).sum()), 0, 0)
    for key in ("household_kwh", "h0_kwh", "h25_kwh"):
        c.near("Jahresenergie " + key, q[key].sum(), 3800, config["checks"]["energy_tolerance_kwh"],
               interpretation="Gemeinsame Jahresenergie ist Modellvorgabe, kein Gütenachweis der Lastform.")
    for key in ("p25_share", "s25_share"):
        c.near("Jahresanteile " + key, q[key].sum(), 1, config["checks"]["share_tolerance"])
    for flag, n in [("pv_replaced", 94), ("pvgis_replaced", 80), ("temperature_replaced", 70)]:
        c.near("Quellkennzeichen " + flag, int(q[flag].sum()), n, 0)
    for key in ("global_wh_m2", "diffuse_wh_m2"):
        c.add("Erwartete Strahlungslücken " + key, int(q[key].isna().sum()), 80,
              q[key].isna().equals(q.pvgis_replaced), interpretation="Nur in PVGIS-Ersatzintervallen erwartungsgemäß leer.")
        c.near("Ungültige Strahlung " + key, int(((q[key] < 0) | np.isinf(q[key])).sum()), 0, 0)
    for key in ENERGIES + ["temperature_c"]:
        source_key = "temperature_daily_c" if key == "temperature_c" else key
        error = (calculated[key]-d[source_key]).abs()
        c.add("Unabhängige Tagesaggregation " + key, float(error.max()), 0,
              np.isfinite(d[source_key]).all() and (error <= 1e-7).all(),
              interpretation="Energien summiert, Temperatur gleich langer Intervalle gemittelt.")
    c.near("PV-Modell Jahresertrag kWh/kWp", q.pv_kwh_kwp.sum(), 1084.50, config["checks"]["pv_tolerance_kwh_kwp"])
    c.add("PVGIS-Tagesreferenz vollständig", int(np.isfinite(d.pvgis_kwh_kwp).sum()), 365,
          np.isfinite(d.pvgis_kwh_kwp).all() and (d.pvgis_kwh_kwp >= 0).all())
    c.near("PVGIS Jahresertrag kWh/kWp", d.pvgis_kwh_kwp.sum(), 1166.39, config["checks"]["pv_tolerance_kwh_kwp"])
    c.near("Spot Raster-Jahresmittel EUR/MWh", q.spot_eur_mwh.mean(), 89.32, config["checks"]["spot_mean_tolerance_eur_mwh"])
    early = q[q.local_time.dt.month <= 9]
    hours = early.groupby(early.index.floor("h")).spot_eur_mwh
    c.near("Originalstunden bis September (aus Raster)", len(hours), 6551, 0)
    c.add("Vier gleiche Preise je Originalstunde", int(((hours.size() == 4) & (hours.nunique() == 1)).sum()),
          6551, ((hours.size() == 4) & (hours.nunique() == 1)).all(),
          interpretation="Gleichheit und Raster geprüft; unabhängige Originaldatei liegt nicht vor.")
    c.near("Originalviertelstunden ab Oktober (aus Raster)", len(q)-len(early), 8836, 0)
    for label, mask in [("Nullpreise", q.spot_eur_mwh.eq(0)), ("Negative Preise", q.spot_eur_mwh.lt(0)),
                        ("Fehlende Preise", q.spot_eur_mwh.isna())]:
        c.add(label, int(mask.sum()), "separat ausgewiesen", True, interpretation="Null und negativ sind gültige Preiswerte.")
    c.near("Separate Jahreswertezeile", len(data.annual_source), 1, 0)
    c.add("WPuQ-Messtage und Tagtypen vollständig", int(d.measurement_day.notna().sum()), 365,
          d.measurement_day.notna().all() and d.measurement_day.dt.year.eq(2020).all() and d.day_type.notna().all())
    text = str(data.provenance)
    tokens = ["2020_data_15min.hdf5", "SFH20", "HOUSEHOLD", "35.136", "2.0"]
    c.add("WPuQ-Herkunft Datenlogbuch Zeilen 58–64", [t for t in tokens if t in text], tokens,
          all(t in text for t in tokens), interpretation="Dokumentarischer Nachweis; kein erneuter Abruf der HDF5-Rohmessung.")
    for day, expected in [("2025-02-22", "2020-02-29"), ("2025-10-19", "2020-10-31"), ("2025-10-26", "2020-10-25")]:
        actual = d.loc[day, "measurement_day"]
        c.add("Dokumentierte Zuordnung " + day, str(actual.date()), expected, actual == pd.Timestamp(expected))
    source_days = d.measurement_day
    duration = source_days.map(lambda x: (pd.Timestamp(x + pd.Timedelta(days=1)).tz_localize(TZ) - pd.Timestamp(x).tz_localize(TZ)).total_seconds()/900 if pd.notna(x) else np.nan)
    c.add("WPuQ-Quelltageslängen passend", int((duration == calculated.intervals).sum()), 365,
          (duration == calculated.intervals).all(), interpretation="Zuordnung der Mappe unverändert; keine Zeitstempelverschiebung.")
    exdates = pd.to_datetime(data.examples["Datum"], errors="coerce")
    c.add("Vier Beispieltage A4:I8", int(exdates.nunique()), 4, len(exdates) == 4 and exdates.nunique() == 4 and exdates.isin(d.index).all())
    return c, calculated
