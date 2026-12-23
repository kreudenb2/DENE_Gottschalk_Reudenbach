"""Zeitraumauswahl für Ansichten aus dem vollständigen Jahreslauf.

Platz im Ablauf: nach jahr; plotting.py nutzt local_period(), select_period() und daily_view() für Grafiken
einzelner Zeiträume (python -m dene ansicht). Zeitgrenzen in Ortszeit Europe/Berlin.
"""
import pandas as pd
from .importer import TZ
from .simulation import scenario_daily

STAGE_LABELS = ["0 · WPuQ-Haushalt", "1 · Haushalt + PV", "2 · + Batterie", "3 · + Wärmepumpe", "4 · + Elektrofahrzeug", "5 · + Heizstab"]


def local_period(start, end):
    """Ortszeit-Zeitraum prüfen und zurückgeben; reines Enddatum zählt inklusive, Uhrzeit exklusiv.

    Mehrdeutige oder fehlende Ortszeiten (Zeitumstellung) und Zeiten außerhalb des 15-Minuten-Rasters
    oder außerhalb von 2025 werden mit Meldung abgewiesen.
    """
    def parse(value, is_end=False):
        """Zeitstempel in Ortszeit lesen; ein reines Enddatum zählt bis Ende des Tages."""
        ts = pd.Timestamp(value)
        if pd.isna(ts):
            raise ValueError("Zeitraum braucht gültige Zeitstempel")
        if ts.tzinfo is None:
            try:
                ts = ts.tz_localize(TZ, ambiguous="raise", nonexistent="raise")
            except Exception as exc:
                raise ValueError(f"Ortszeit {value} ist mehrdeutig oder existiert nicht; expliziten UTC-Offset angeben.") from exc
        else:
            ts = ts.tz_convert(TZ)
        if is_end and len(value) == 10:
            ts += pd.DateOffset(days=1)
        if ts.minute % 15 or ts.second or ts.microsecond or ts.nanosecond:
            raise ValueError("Zeitraumgrenzen müssen auf dem 15-Minuten-Raster liegen")
        return ts
    a, b = parse(start), parse(end, True)
    if b <= a or a < pd.Timestamp("2025-01-01", tz=TZ) or b > pd.Timestamp("2026-01-01", tz=TZ):
        raise ValueError("Plot-Zeitraum muss aufsteigend innerhalb des lokalen Modelljahrs 2025 liegen")
    return a, b


def select_period(q, period=None):
    """Viertelstunden im Zeitraum; Zustände stammen aus dem Jahreslauf."""
    if period is None:
        return q.copy()
    start, end = period
    result = q.loc[(q.index >= start.tz_convert("UTC")) & (q.index < end.tz_convert("UTC"))].copy()
    if result.empty:
        raise ValueError("Zeitraum enthält keine Intervalle")
    return result


def daily_view(q):
    """Tageswerte mit Abdeckung in Stunden; partial_day kennzeichnet unvollständige Tage, 23/25-Stunden-Tage zählen
    als vollständig."""
    d = scenario_daily(q)
    d["coverage_hours"] = d.intervals * .25
    expected = [((day+pd.Timedelta(days=1)).tz_localize(TZ)-day.tz_localize(TZ)).total_seconds()/900 for day in d.index]
    d["partial_day"] = d.intervals.to_numpy() != expected
    return d
