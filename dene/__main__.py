"""Einstieg: python -m dene jahr | ansicht --von JJJJ-MM-TT --bis JJJJ-MM-TT | ap5 [Optionen] | ap6 [Optionen]"""
import argparse
from pathlib import Path
import sys
import pandas as pd
from .config import load_config, pruefe_tarif, TARIFE, MODULE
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


def lade_ergebnisse(stufen=STAGES):
    """Gespeicherte Viertelstunden der gewählten Stufen lesen."""
    results = {}
    for stage in stufen:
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


AP5_SPALTEN = ["local_time", "spot_eur_mwh", "temperature_c", "pv_kwh", "household_kwh", "hp_kwh", "rod_kwh", "ev_kwh", "load_kwh",
               "grid_import_kwh", "grid_export_kwh", "battery_charge_kwh", "battery_grid_charge_kwh", "battery_discharge_kwh",
               "battery_end_kwh", "space_heat_kwh", "room_end_k", "ev_soc_end_kwh"]
WOCHENNAMEN = {"sommer": "Sommer", "winter": "Winter", "uebergang": "Übergang"}


def ap5_eingabe(args, config):
    """Kommandozeile in Zeiträume und Optionen übersetzen; Fehler mit erlaubtem Bereich melden."""
    from .flexibilitaet import WOCHEN, standard_optionen, pruefe_optionen, pruefe_zeitraum
    def zahl(text, name, bereich):
        try:
            return float(text.replace(",", "."))
        except ValueError:
            raise ValueError(f"{name}: '{text}' ist keine Zahl; erlaubt: {bereich}") from None
    def schalter(text, name):
        if text not in ("an", "aus"):
            raise ValueError(f"{name}: '{text}' ist unzulässig; erlaubt: an, aus")
        return text == "an"
    def datum(text, name):
        try:
            return pd.to_datetime(text, format="%Y-%m-%d")
        except ValueError:
            raise ValueError(f"{name}: '{text}' ist kein Datum; erlaubt: JJJJ-MM-TT innerhalb von 2025") from None
    o = standard_optionen(config)
    if args.ev is not None: o["ev"] = args.ev
    if (args.ev_start is not None or args.ev_leistung is not None) and o["ev"] != "manuell":
        raise ValueError("--ev-start und --ev-leistung gelten nur zusammen mit --ev manuell")
    if args.ev_start is not None:
        stunde, _, minute = args.ev_start.partition(":")
        o["ev_start_h"] = zahl(stunde, "--ev-start", "18:00 bis vor 07:00 Uhr")+zahl(minute or "0", "--ev-start", "18:00 bis vor 07:00 Uhr")/60
    if args.ev_leistung is not None:
        o["ev_leistung_kw"] = zahl(args.ev_leistung, "--ev-leistung", f"über 0 bis {config['ev']['charge_kw']:g} kW")
    if args.netzladen is not None: o["netzladen"] = schalter(args.netzladen, "--netzladen")
    if args.temperaturband is not None: o["band_k"] = zahl(args.temperaturband, "--temperaturband", "0 bis 2,2 K")
    if args.heizstab is not None: o["heizstab"] = schalter(args.heizstab, "--heizstab")
    pruefe_optionen(o, config)
    if args.woche is not None and (args.von or args.bis) or bool(args.von) != bool(args.bis):
        raise ValueError("Entweder --woche oder --von zusammen mit --bis angeben")
    if args.von:
        a, b = datum(args.von, "--von"), datum(args.bis, "--bis")
        pruefe_zeitraum(a, b)
        return {f"{a:%Y-%m-%d}_{b:%Y-%m-%d}": (a, b)}, o
    if args.woche is not None and args.woche not in WOCHEN:
        raise ValueError(f"--woche: '{args.woche}' ist unzulässig; erlaubt: {', '.join(WOCHEN)}")
    namen = [args.woche] if args.woche else list(WOCHEN)
    return {n: (pd.Timestamp(WOCHEN[n]), pd.Timestamp(WOCHEN[n])+pd.Timedelta(days=7)) for n in namen}, o


def ap5(args):
    """AP5 rechnen. Nur der Lauf ohne Angaben schreibt nach ergebnisse/ap5 und grafiken."""
    from . import flexibilitaet as flex
    from .plotting import ap5_woche, ap5_vergleich, komma
    config = load_config()
    zeitraeume, optionen = ap5_eingabe(args, config)
    standard = all(v is None for k, v in vars(args).items() if k != "befehl")
    ap4 = lade_ergebnisse([flex.STUFE])[flex.STUFE]
    print("AP5: Mappe lesen …", flush=True)
    jahr_daten = flex.lade_jahr(import_workbook(MAPPE).quarter, config)
    ziel = ordner("ap5" if standard else "ansichten/ap5")
    tabellen, naechte, pruefungen = {}, [], []
    for name, (von, bis) in zeitraeume.items():
        z = flex.zeitraum(jahr_daten, config, von, bis, ap4)
        e = flex.rechne_zeitraum(z, optionen)
        tabellen[name] = e["tabelle"]
        naechte += [{"woche": name, "fall": fall, **zeile} for fall, p in e["ev_naechte"].items() for zeile in p]
        pruefungen += [{"woche": name, **zeile} for zeile in e["pruefungen"]]
        reihen = pd.concat({fall: r.reindex(columns=AP5_SPALTEN) for fall, r in e["reihen"].items()}, names=["fall", "utc"])
        csv(reihen, ziel/f"fahrplaene_{name}.csv", float_format="%.6g")
        bild = ordner("grafiken")/f"ap5_{name}woche".replace("uebergangwoche", "uebergangswoche") if standard else ziel/f"woche_{name}"
        ap5_woche(e["reihen"]["AP4"], e["reihen"]["Alles zusammen"], bild, config["battery"]["capacity_kwh"])
        print(f"\n{WOCHENNAMEN.get(name, name)}: {von:%d.%m.%Y} bis {bis:%d.%m.%Y}, jeweils {config['ev']['departure_hour']:g} Uhr\n")
        print(e["tabelle"].T.to_string(float_format=lambda x: komma(x, 2)))
    csv(pd.concat(tabellen, names=["Woche"]), ziel/"kennzahlen.csv", float_format="%.6g")
    csv(pd.DataFrame(naechte), ziel/"ev_naechte.csv", False, float_format="%.6g")
    csv(pd.DataFrame(pruefungen), ziel/"bilanzpruefung.csv", False)
    if standard:
        ap5_vergleich({WOCHENNAMEN[n]: tabellen[n] for n in ("sommer", "winter")}, ordner("grafiken")/"ap5_vergleich")
    print(f"\nFertig: {len(pruefungen)} Prüfungen bestanden. Ergebnisse in {ziel.relative_to(PROJEKT).as_posix()}")


def lade_wochen(ap4):
    """Gespeicherte AP5-Fahrpläne je Woche und Fall lesen; der Fall AP4 muss zu ergebnisse/ap4 passen."""
    wochen = {}
    for woche in WOCHENNAMEN:
        path = ERGEBNISSE/"ap5"/f"fahrplaene_{woche}.csv"
        if not path.is_file():
            raise ValueError(f"{path.relative_to(PROJEKT)} fehlt; zuerst python -m dene ap5 ausführen")
        q = pd.read_csv(path)
        q.index = pd.to_datetime(q["utc"], utc=True)
        wochen[woche] = dict(iter(q.groupby("fall", sort=False)))
        alt = wochen[woche]["AP4"].grid_import_kwh
        if (alt-ap4.grid_import_kwh.loc[alt.index]).abs().max() > 1e-4:
            raise ValueError("ergebnisse/ap5 passt nicht zu ergebnisse/ap4; zuerst python -m dene ap5 ausführen")
    return wochen


def ap6(args):
    """Kosten aus gespeicherten Ergebnissen. Nur der Lauf ohne Angaben schreibt nach ergebnisse/ap6 und grafiken."""
    from . import kosten as k
    from .plotting import ap6_jahreskosten, ap6_preisverlauf, komma
    config = load_config()
    t, standard = config["tariff"], args.tarif is None and args.modul is None
    if args.tarif is not None: t["name"] = args.tarif
    if args.modul is not None: t["module"] = args.modul
    pruefe_tarif(t["name"], t["module"])
    tarife, module = (TARIFE, MODULE) if standard else ((t["name"],), (t["module"],))
    print("AP6: gespeicherte Ergebnisse lesen …", flush=True)
    ap4 = lade_ergebnisse()
    letzte = ap4["AP4_5_heizstab"]
    wochen = lade_wochen(letzte)
    tabellen = {"jahreskosten": k.jahreskosten(ap4, config, tarife, module),
                "modul2_vergleich": k.modul2_vergleich(ap4, config, tarife),
                "wochenkosten": k.wochenkosten(wochen, config, ("dynamisch",) if standard else tarife, module),
                "ap1_vergleich": k.ap1_vergleich(letzte, config)}
    ziel = ordner("ap6" if standard else "ansichten/ap6")
    for name, tabelle in tabellen.items():
        csv(tabelle, ziel/f"{name}.csv", False, float_format="%.4f")
    zahl = lambda x: komma(x, 2)
    spalten = {"jahreskosten": ["Stufe"], "modul2_vergleich": ["Variante"], "wochenkosten": ["Woche", "Fall"]}
    for name, index in spalten.items():
        oben = ["Tarif"] if name == "modul2_vergleich" else ["Tarif", "Variante"]
        print(f"\n{name}, Kosten in EUR\n"+tabellen[name].pivot_table(k.KOSTEN, index, oben, sort=False).to_string(float_format=zahl))
    print("\nap1_vergleich, Netzentgelt netto\n"+tabellen["ap1_vergleich"].set_index("Fall").T.to_string(float_format=zahl))
    if standard:
        ap6_jahreskosten(k.jahreskosten(ap4, config, ("dynamisch",), ("modul1+3",)), ordner("grafiken")/"ap6_jahreskosten")
        ap6_preisverlauf(letzte, k.bezugspreis(letzte, config, "dynamisch", "modul1+3"), ordner("grafiken")/"ap6_preisverlauf")
    print(f"\nFertig: Ergebnisse in {ziel.relative_to(PROJEKT).as_posix()}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m dene", description="DeNe: Stromflüsse und Kosten eines Einfamilienhauses, AP2 bis AP6")
    commands = parser.add_subparsers(dest="befehl", required=True)
    commands.add_parser("jahr", help="Jahreslauf AP2 bis AP4 rechnen")
    view = commands.add_parser("ansicht", help="Sechs Stufen für einen Zeitraum zeichnen, ohne Neurechnung")
    view.add_argument("--von", required=True, help="Startdatum oder Ortszeit, z. B. 2025-07-21")
    view.add_argument("--bis", required=True, help="Enddatum inklusive, z. B. 2025-07-27")
    flex = commands.add_parser("ap5", help="Flexibilität rechnen; ohne Angaben alle drei Beispielwochen")
    flex.add_argument("--woche", help="sommer, winter oder uebergang")
    flex.add_argument("--von", help="Starttag, Beginn 07:00 Uhr, z. B. 2025-07-21")
    flex.add_argument("--bis", help="Endtag, Ende 07:00 Uhr, z. B. 2025-07-28; höchstens 14 Tage")
    flex.add_argument("--ev", help="sofort, manuell oder intelligent")
    flex.add_argument("--ev-start", help="nur manuell: Ladebeginn, 18:00 bis vor 07:00 Uhr")
    flex.add_argument("--ev-leistung", help="nur manuell: Ladeleistung in kW, höchstens EV_LADELEISTUNG_KW")
    flex.add_argument("--netzladen", help="an oder aus")
    flex.add_argument("--temperaturband", help="Vorheizen über 20 °C, 0 bis 2,2 K")
    flex.add_argument("--heizstab", help="an oder aus")
    cost = commands.add_parser("ap6", help="Kosten aus ergebnisse/ap4 und ap5; ohne Angaben alle Tarife und Varianten")
    cost.add_argument("--tarif", help="dynamisch oder fest")
    cost.add_argument("--modul", help="standard, modul1 oder modul1+3")
    args = parser.parse_args(argv)
    try:
        if args.befehl == "ap5": ap5(args)
        elif args.befehl == "ap6": ap6(args)
        else: jahr() if args.befehl == "jahr" else ansicht(args.von, args.bis)
    except (ValueError, OSError, KeyError) as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
