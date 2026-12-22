"""Einstieg: python -m dene jahr | python -m dene ansicht --von JJJJ-MM-TT --bis JJJJ-MM-TT"""
import argparse
from pathlib import Path
import sys
import pandas as pd
from .config import load_config
from .importer import import_workbook, TZ
from .quality import check_inputs
from .simulation import STAGES, heat_demand, ev_schedule, simulate, scenario_daily
from .validation import validate_scenario
from .analysis import profilvergleich, pv_comparison, netzprofilvergleich, metrics
from .reporting import csv, datenpruefung, ap5_eingaben, stufenbericht

PROJEKT = Path(__file__).resolve().parent.parent
MAPPE = PROJEKT/"daten"/"DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx"
ERGEBNISSE = PROJEKT/"ergebnisse"
AP3_SPALTEN = ["h25_kwh", "h0_kwh", "p25_share", "s25_share", "pv_kwh_kwp"]


def ordner(name):
    path = ERGEBNISSE/name
    path.mkdir(parents=True, exist_ok=True)
    return path


def jahr():
    """AP2 bis AP4 aus daten/ rechnen und nach ergebnisse/ schreiben."""
    config = load_config()
    print("AP2: Mappe importieren und prüfen …", flush=True)
    data = import_workbook(MAPPE)
    checks, daily = check_inputs(data, config)
    ap2 = ordner("ap2")
    if checks.failed:
        datenpruefung(ap2/"datenpruefung.md", data, checks)
        raise ValueError("AP2-Prüfung fehlgeschlagen; siehe ergebnisse/ap2/datenpruefung.md")
    datenpruefung(ap2/"datenpruefung.md", data, checks, *pv_comparison(daily, data.daily_source))
    heat, _ = heat_demand(data.quarter, config)
    ev, _ = ev_schedule(data.quarter, config)
    ap5_eingaben(ap2, data, config, heat, ev)
    csv(profilvergleich(data.quarter, daily), ordner("ap3")/"profilvergleich.csv")
    results, all_metrics, balance = {}, {}, []
    for stage in STAGES:
        print(f"AP4: {stage} rechnen und prüfen …", flush=True)
        result = simulate(data.quarter, config, stage, heat, ev)
        validation = validate_scenario(result, config)
        balance += [{"stage": stage, **r} for r in validation.rows]
        if validation.failed:
            raise ValueError(f"Bilanzprüfung {stage} fehlgeschlagen")
        if stage == "AP3_referenz":
            for key in AP3_SPALTEN:
                result[key] = data.quarter[key]
        day_result = scenario_daily(result)
        if stage == "AP3_referenz":
            for key in AP3_SPALTEN:
                day_result[key] = daily[key]
        folder = ordner(f"ap4/{stage}")
        csv(result, folder/"quarter.csv")
        csv(day_result, folder/"daily.csv")
        results[stage] = result
        all_metrics[stage] = metrics(result)
    ap4 = ERGEBNISSE/"ap4"
    csv(pd.DataFrame(all_metrics), ap4/"kennzahlen.csv", float_format=None)
    csv(pd.DataFrame(balance), ap4/"bilanzpruefung.csv", False)
    stufenbericht(ap4/"stufen.md", config, all_metrics, netzprofilvergleich(results, data.quarter))
    print("Grafiken …", flush=True)
    from .plotting import grafiken
    grafiken(results, daily, ordner("grafiken"), config["battery"]["capacity_kwh"])
    print(f"Fertig: {len(checks.rows)} Daten- und {len(balance)} Bilanzprüfungen bestanden.")


def lade_ergebnisse():
    """Gespeicherte Viertelstunden aller Stufen lesen."""
    results = {}
    for stage in STAGES:
        path = ERGEBNISSE/"ap4"/stage/"quarter.csv"
        if not path.is_file():
            raise ValueError(f"{path.relative_to(PROJEKT)} fehlt; zuerst python -m dene jahr ausführen")
        q = pd.read_csv(path, index_col=0, low_memory=False)
        q.index = pd.to_datetime(q.index, utc=True)
        q["local_time"] = q.index.tz_convert(TZ)
        q["date"] = pd.to_datetime(q["date"])
        results[stage] = q
    return results


def ansicht(von, bis):
    """Grafik der sechs Stufen für einen Zeitraum aus gespeicherten Ergebnissen."""
    from .plotting import ansicht as zeichne
    path = ordner("ansichten")/f"stufen_{von}_{bis}"
    zeichne(lade_ergebnisse(), von, bis, path, load_config()["battery"]["capacity_kwh"])
    print(f"Gespeichert: {path.relative_to(PROJEKT)}.svg und .png")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m dene", description="DeNe: Stromflüsse eines Einfamilienhauses, AP2 bis AP4")
    commands = parser.add_subparsers(dest="befehl", required=True)
    commands.add_parser("jahr", help="Jahreslauf AP2 bis AP4 rechnen")
    view = commands.add_parser("ansicht", help="Sechs Stufen für einen Zeitraum zeichnen, ohne Neurechnung")
    view.add_argument("--von", required=True, help="Startdatum oder Ortszeit, z. B. 2025-07-21")
    view.add_argument("--bis", required=True, help="Enddatum inklusive, z. B. 2025-07-27")
    args = parser.parse_args(argv)
    try:
        jahr() if args.befehl == "jahr" else ansicht(args.von, args.bis)
    except (ValueError, OSError, KeyError) as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
