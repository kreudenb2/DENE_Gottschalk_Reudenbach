"""python -m dene --xlsx … --config config.example.json --output results"""
import argparse
from datetime import datetime, timezone
import platform
from pathlib import Path
import sys
import pandas as pd
import numpy as np
import openpyxl
from . import __version__
from .config import load_config
from .importer import import_workbook, TZ
from .quality import check_inputs
from .simulation import STAGES, heat_demand, ev_schedule, simulate, scenario_daily
from .validation import validate_scenario
from .analysis import load_comparisons, pv_comparison, grid_comparison, metrics, metric_deltas
from .reporting import write_json, csv, write_checks, technical_report, handoff, reference_comparisons


from .views import local_period, example_period, ALIASES, PRESETS
from .config import validate_config
from .revision import deliver


def main(argv=None):
    parser=argparse.ArgumentParser(description="DeNe AP2–AP4: Prüfung, Simulation und Plots")
    parser.add_argument("--xlsx",help="Lokale oder über OneDrive synchronisierte .xlsx-Datei")
    parser.add_argument("--graph",action="store_true",help="Optionalen Graph-Abruf versuchen; --xlsx dient als Rückfall")
    parser.add_argument("--config",default="config.example.json")
    parser.add_argument("--output",required=True,help="Separater Ergebnisordner")
    parser.add_argument("--von",help="Ortszeit/Datum für zusätzlichen Detailplot")
    parser.add_argument("--bis",help="Enddatum inklusive, explizite Uhrzeit exklusiv; bei DST ggf. Offset angeben")
    parser.add_argument("--no-plots",action="store_true",help="Nur Datensätze/Prüfberichte exportieren")
    parser.add_argument("--scenario", choices=["all"]+list(ALIASES)+list(STAGES), default="all", help="Stufe für gezielte Ansichtsdateien")
    parser.add_argument("--resolution", choices=["daily","quarter","both"], default="both", help="Auflösung der gewählten Ansicht")
    parser.add_argument("--example", choices=list(PRESETS), help="Vorhandenen Beispieltag auswählen")
    parser.add_argument("--pv-kwp", type=float, help="Installierte PV-Leistung überschreibt config.pv.kwp")
    parser.add_argument("--baseline", default="results_revision", help="Bisheriger Referenzordner, nur lesend")
    args=parser.parse_args(argv)
    if args.example and (args.von or args.bis):
        parser.error("--example oder --von/--bis verwenden")
    if Path(args.output).resolve() == Path(args.baseline).resolve():
        parser.error("Ausgabeordner muss vom Referenzordner --baseline verschieden sein")
    if not args.xlsx and not args.graph:
        parser.error("--xlsx oder --graph erforderlich")
    if bool(args.von)!=bool(args.bis):
        parser.error("--von und --bis gemeinsam angeben")
    output=Path(args.output).expanduser().resolve()
    output.mkdir(parents=True,exist_ok=True)
    manifest={"status":"running","started_utc":datetime.now(timezone.utc).isoformat(),
              "software":{"dene":__version__,"python":platform.python_version(),"pandas":pd.__version__,"numpy":np.__version__,"openpyxl":openpyxl.__version__}}
    write_json(output/"run_manifest.json",manifest)
    try:
        config=load_config(args.config)
        if args.pv_kwp is not None:
            config["pv"]["kwp"]=args.pv_kwp
            validate_config(config)
        custom=local_period(args.von,args.bis) if args.von else None
        path,route=args.xlsx,None
        if args.graph:
            from .graph import download
            try:
                path=download(config,output)
                route="microsoft_graph_delegated"
            except ValueError as exc:
                if not args.xlsx:
                    raise
                print(f"Graph: {exc} Rückfall auf --xlsx.",file=sys.stderr)
                manifest["graph_fallback"]=str(exc)
        if not config["source"]["sharepoint_url"]:
            print("Herkunftshinweis: SharePoint-Link fehlt; Dateiname und SHA-256 werden dokumentiert.")
        print("Importiere Snapshot und prüfe AP2 …",flush=True)
        data=import_workbook(path,output,config,route)
        if args.example:
            custom=example_period(data.examples,args.example)
        checks,daily=check_inputs(data,config)
        write_checks(output,checks,"data_checks")
        write_json(output/"input_metadata.json",data.metadata)
        if checks.failed:
            raise ValueError("AP2-Prüfung fehlgeschlagen; siehe data_checks.md. Simulation abgebrochen.")
        csv(data.quarter,output/"ap2_quarter.csv")
        csv(daily,output/"ap2_daily.csv")
        tables,comparison_rows=load_comparisons(data.quarter,daily)
        pvtables,pvrows=pv_comparison(daily,data.daily_source)
        tables.update(pvtables); comparison_rows.extend(pvrows)
        heat,coefficient=heat_demand(data.quarter,config)
        ev,trips=ev_schedule(data.quarter,config)
        csv(trips,output/"ev_trips.csv",index=False)
        scenario_results={}
        all_metrics={}; all_checks=list(checks.rows)
        examples=[pd.Timestamp(x).normalize() for x in data.examples.Datum]
        if not args.no_plots:
            from . import plotting
            manifest["software"]["matplotlib"]=plotting.matplotlib.__version__
            plotting.ap3_plots(data.quarter,daily,pvtables["pv_daily"],output/"plots",examples)
        for stage,description in STAGES.items():
            print(f"Berechne und validiere {stage} …",flush=True)
            result=simulate(data.quarter,config,stage,heat,ev)
            validation=validate_scenario(result,config)
            folder=output/stage; folder.mkdir(exist_ok=True)
            write_checks(folder,validation,"balance_checks")
            all_checks.extend([{**r,"stage":stage} for r in validation.rows])
            if validation.failed:
                raise ValueError(f"Bilanzprüfung {stage} fehlgeschlagen")
            if stage=="AP3_referenz":
                for key in ["h25_kwh","h0_kwh","p25_share","s25_share","pv_kwh_kwp"]:
                    result[key]=data.quarter[key]
                handoff(output,data,config,result)
            day_result=scenario_daily(result)
            if stage=="AP3_referenz":
                for key in ["h25_kwh","h0_kwh","p25_share","s25_share","pv_kwh_kwp"]:
                    day_result[key]=daily[key]
            csv(result,folder/"quarter.csv"); csv(day_result,folder/"daily.csv")
            scenario_results[stage]=result
            all_metrics[stage]=metrics(result)
            (folder/"description.md").write_text(f"# {stage}\n\n{description}\n\nModelljahr 2025; Lastform 2020, Wetter/Spot 2025. Parameter und Grenzen: ../technical_report.md.\n",encoding="utf-8")
            if stage in ("AP4_1_pv","AP4_2_batterie"):
                key="p25_share" if stage=="AP4_1_pv" else "s25_share"
                monthly,rows=grid_comparison(result,data.quarter,key)
                tables[key+"_comparison_monthly"]=monthly; comparison_rows.extend(rows)
                total=result.grid_import_kwh.sum()
                if total>0:
                    csv(pd.DataFrame({"model_share":result.grid_import_kwh/total,"reference_share":data.quarter[key]}),folder/"normalized_grid_comparison.csv")
            if not args.no_plots:
                plotting.annual(day_result,stage,folder/"plots"/"year",config["example_assumptions"])
                for date in examples:
                    start=date.tz_localize(TZ); end=(date+pd.Timedelta(days=1)).tz_localize(TZ)
                    plotting.details(result,stage,folder/"plots"/f"day_{date.date()}",start,end)
                if custom:
                    plotting.details(result,stage,folder/"plots"/"custom_period",*custom)
                flagged=pvtables["pv_daily"].loc[pvtables["pv_daily"].pv_replaced_intervals.gt(0)]
                if not flagged.empty:
                    day=flagged.deviation_kwh_kwp.abs().idxmax()
                    plotting.details(result,stage,folder/"plots"/"pv_replacement_detail",day.tz_localize(TZ),(day+pd.Timedelta(days=1)).tz_localize(TZ))
        comparison_rows.extend(reference_comparisons(config,all_metrics))
        for name,table in tables.items():
            csv(table,output/(name+".csv"))
        csv(pd.DataFrame(comparison_rows),output/"comparisons.csv",index=False)
        write_json(output/"comparisons.json",comparison_rows)
        csv(metric_deltas(all_metrics),output/"scenario_metrics.csv")
        write_json(output/"scenario_metrics.json",all_metrics)
        write_json(output/"all_checks.json",all_checks)
        technical_report(output,data,config,all_metrics,comparison_rows,all_checks,coefficient)
        deliver(output,data,config,scenario_results,all_metrics,tables,comparison_rows,heat,ev,args,custom)
        manifest["selection"]={"scenario":args.scenario,"resolution":args.resolution,"pv_kwp":config["pv"]["kwp"],"example":args.example}
        manifest.update({"status":"success","checks_passed":len(all_checks),"input_sha256":data.metadata["sha256"],
                         "plots_generated":not args.no_plots,"model_heat_loss_kw_k":coefficient,
                         "finished_utc":datetime.now(timezone.utc).isoformat(),
                         "files":sorted(str(p.relative_to(output)) for p in output.rglob("*") if p.is_file())})
        write_json(output/"run_manifest.json",manifest)
        print(f"Fertig: {output / 'technical_report.md'} ({len(all_checks)} Prüfungen bestanden)")
        return 0
    except (ValueError, OSError, KeyError) as exc:
        manifest.update({"status":"failed","error":str(exc)})
        write_json(output/"run_manifest.json",manifest)
        print(f"FEHLER: {exc}",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
