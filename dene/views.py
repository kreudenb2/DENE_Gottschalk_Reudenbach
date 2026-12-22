"""Auswahl von Ergebnisansichten nach vollständiger Jahressimulation."""
import pandas as pd
from .importer import TZ
from .simulation import STAGES, scenario_daily

ALIASES = dict(zip(("referenz", "pv", "batterie", "waermepumpe", "ev", "heizstab"), STAGES))
STAGE_LABELS = ["0 · WPuQ-Haushalt", "1 · Haushalt + PV", "2 · + Batterie", "3 · + Wärmepumpe", "4 · + Elektrofahrzeug", "5 · + Heizstab"]
PRESETS = {"winter": "Winter", "fruehling": "Frühling", "sommer": "Sommer", "herbst": "Herbst"}


def selected_stages(selection):
    if selection == "all":
        return list(STAGES)
    name = ALIASES.get(selection, selection)
    if name not in STAGES:
        raise ValueError(f"Unbekannte Stufe: {selection}")
    return [name]


def local_period(start, end):
    def parse(value, is_end=False):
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


def example_period(examples, preset):
    rows = examples.loc[examples.Saison.eq(PRESETS[preset]), "Datum"]
    if len(rows) != 1:
        raise ValueError(f"Beispieltag für {preset} ist nicht eindeutig")
    day = pd.Timestamp(rows.iloc[0]).strftime("%Y-%m-%d")
    return local_period(day, day)


def select_period(q, period=None):
    if period is None:
        return q.copy()
    start, end = period
    result = q.loc[(q.index >= start.tz_convert("UTC")) & (q.index < end.tz_convert("UTC"))].copy()
    if result.empty:
        raise ValueError("Zeitraum enthält keine Intervalle")
    return result


def daily_view(q):
    """Auch partielle Ortsdaten und 23/25-Stunden-Tage korrekt kennzeichnen."""
    d = scenario_daily(q)
    d["coverage_hours"] = d.intervals * .25
    expected = [((day+pd.Timedelta(days=1)).tz_localize(TZ)-day.tz_localize(TZ)).total_seconds()/900 for day in d.index]
    d["partial_day"] = d.intervals.to_numpy() != expected
    return d
