"""Reproduzierbare kompakte Abgabe; Spezialansichten weiterhin über python -m dene."""
import argparse
import json
import re
from pathlib import Path
import numpy as np
import pandas as pd
from .__main__ import main
from .simulation import STAGES
from .views import local_period
from . import plotting as p
from .local_plots import local_axis


def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('--xlsx',required=True)
    parser.add_argument('--output',default='results_abgabe')
    args=parser.parse_args()
    command=['--xlsx',args.xlsx,'--config','config.abgabe.json','--baseline','results_space_heat','--output',args.output,'--no-plots']
    if main(command): return 2
    out=Path(args.output); graphs=out/'figures'; graphs.mkdir(exist_ok=True)
    results={}
    for stage in STAGES:
        q=pd.read_csv(out/stage/'quarter.csv',index_col=0)
        q.index=pd.to_datetime(q.index,utc=True)
        q['local_time']=q.index.tz_convert('Europe/Berlin');q['date']=pd.to_datetime(q['date'])
        assert len(q)==35040 and q.date.nunique()==365
        results[stage]=q
    old=pd.read_csv('results_space_heat/AP3_referenz/quarter.csv')
    assert np.allclose(old.household_kwh,results['AP3_referenz'].household_kwh,atol=1e-10,rtol=0)
    captions=[]
    def save(fig,name,caption,claim):
        fig.savefig(graphs/(name+'.svg'),bbox_inches='tight');p.plt.close(fig)
        captions.append((name+'.svg',caption,claim))
    q=results['AP3_referenz']
    for name,day in [('ap3_jahr',None),('ap3_winter','2025-12-04'),('ap3_sommer','2025-07-22')]:
        fig,ax=p.plt.subplots(figsize=(12,4),constrained_layout=True)
        sub=q if day is None else q.loc[q.date.eq(pd.Timestamp(day))]
        for key,label in [('household_kwh','WPuQ'),('h25_kwh','H25'),('h0_kwh','H0')]:
            y=sub.groupby('date')[key].sum() if day is None else sub[key]/.25
            ax.plot(y.index,y,label=label)
        ax.set(ylabel='kWh/Tag' if day is None else 'kW',title='AP3 Haushaltslast · '+(day or '2025'));ax.legend()
        if day is not None: local_axis(ax,day)
        save(fig,name,'Haushaltslast im Vergleich mit H25 und H0; '+(day+'; Ortszeit Europe/Berlin' if day else '365 Tageswerte')+'.','Einzelhaushalt und geglättete Referenzprofile bei gleicher Jahresenergie vergleichen.')
    audits=[]
    for name,period,resolution in [('jahr',None,'daily'),('sommer',local_period('2025-07-22','2025-07-22'),'quarter')]:
        fig,axes=p.cumulative_figure(results,period,resolution,7.5)
        save(fig,'ap4_'+name+'_detail','Sechs kumulative Stufen; '+('2025, kWh/Tag.' if period is None else '22.07.2025, kW je Viertelstunde; Batterie-SoC und Temperatur separat.'),'Komponentenflüsse und Netzbezug gemeinsam erklären.')
        fig,axes=p.plt.subplots(6,1,figsize=(13,13),sharex=True,sharey=True,constrained_layout=True)
        for ax,(stage,q) in zip(axes,results.items()):
            sub=q if period is None else q.loc[(q.index>=period[0])&(q.index<period[1])]
            y=sub.groupby('date').grid_import_kwh.sum() if period is None else sub.grid_import_kwh/.25
            ax.plot(y.index,y,color='#bd423c',label='Netzbezug',drawstyle='default' if period is None else 'steps-post')
            ax.set(title=stage,ylabel='kWh/Tag' if period is None else 'kW');ax.legend()
        if period is not None: local_axis(axes[-1],'2025-07-22')
        assert all(len(ax.lines)==1 for ax in axes)
        assert len({ax.get_ylim() for ax in axes})==1 and len({ax.get_xlim() for ax in axes})==1
        audits.append({'period':name,'six_panels':True,'one_line_each':True,'identical_axes':True})
        save(fig,'ap4_'+name+'_kurz','Netzbezug der sechs Stufen bei identischen Achsen.'+(' Ortszeit Europe/Berlin.' if period is not None else ''),'Änderung zur Vorstufe; Sommer zeigt PV, Batterie und EV. Wärme anhand Jahreswerten und Betriebsfall beurteilen.')
    (out/'heating_boundary_report.md').write_text('# Vergleich zum Raumwärmelauf\n\nDie Raumwärme-Systemgrenze bleibt unverändert. Änderungen entstehen durch 10 kWp PV und 7,5 kWh Batterie. Numerischer Vergleich: heating_boundary_changes.csv; Betriebsfälle: heater_operating_cases.csv.\n')
    metrics=pd.read_csv(out/'scenario_metrics.csv',index_col=0)
    def table(frame):
        return '| '+' | '.join(map(str,frame.columns))+' |\n| '+' | '.join(['---']*len(frame.columns))+' |\n'+'\n'.join('| '+' | '.join(str(round(v,3)) if isinstance(v,float) else str(v) for v in row)+' |' for row in frame.itertuples(index=False,name=None))
    m=json.loads((out/'scenario_metrics.json').read_text())
    summary=pd.DataFrame([{'Stufe':s,**{k:v[k] for k in ['household_kwh','pv_kwh','grid_import_kwh','grid_export_kwh','hp_kwh','rod_kwh','ev_kwh','space_heat_kwh']}} for s,v in m.items()])
    sessions=pd.read_csv(out/'ap5_ev_sessions.csv');session=sessions.loc[sessions.arrival_local.str.startswith('2025-07-22')]
    text='# Übergabe AP2–AP5\n\nGeprüfter Start im Repository:\n\n```bash\n.venv/bin/python -m dene.abgabe --xlsx "'+args.xlsx+'" --output '+args.output+'\n```\n\n[Abgabeindex](abgabe_index.md). AP2: Herkunft, Raster und Datenqualität in data_checks.md und input_metadata.json. AP3: Haushaltsvergleich und unveränderte Last. AP4: sechs Stufen, Jahresbilanzen, Komponenten- und Betriebsnachweise.\n\nAnnahmen: 10 kWp, lineare Skalierung der PV-Reihe je 1 kWp; Batterie 7,5 kWh nutzbar, Lade- und Entladeleistung jeweils separat 4,6 kW. Raumwärme: einmalige WP-Kalibrierung auf 5.000 kWh/a Strom, gleicher Wärmebedarf in Folgestufen. Heizstab maximal 3 kW, zeitgleiche WP-Wärmesubstitution nach Batterieladung, ohne Wärmespeicher. Kein Trinkwarmwasser, keine dynamische Raumtemperatur; Lastform aus 2020, Wetter 2025, Szenarioannahmen statt Gebäudemessung.\n\n## Jahreskennzahlen\n\nAlle Energien in kWh/a, space_heat_kwh ist Wärme.\n\n'+table(summary)+'\n\n## Abbildungen\n\n'
    for filename,caption,claim in captions: text+=f'- [figures/{filename}](figures/{filename}): {caption} Kernaussage: {claim}\n'
    text+='\n## Wärme-Betriebsnachweis\n\n'+table(pd.read_csv(out/'heater_operating_cases.csv'))+'\n\n## AP5-Einstieg und offene Punkte\n\nAP4-Regel als unveränderte Vergleichsbasis verwenden: EV lädt ab Ankunft sofort mit maximal 11 kW; Batterie vor Heizstab, Heizstab nur bei zeitgleichem Bedarf und PV-Überschuss. Für AP5 EV-Ladung innerhalb des Anwesenheitsfensters verschieben. Summe der Ladeenergie am Zähler muss je Sitzung bis Abfahrt gleich bleiben, mit 0 ≤ P ≤ 11 kW; außerhalb des Fensters P=0. Beispiel:\n\n'+table(session)+'\n\nDie Sitzung vom Vorabend am 22.07. bis 07:00 zusätzlich berücksichtigen; Fenster nicht an Mitternacht abschneiden. ap5_ev_sessions.csv liefert Fristen und Sollenergie, ap5_inputs.csv die Viertelstundenwerte, ap5_flexibility.json die Restriktionen. Zielgröße und Tarif für AP5 noch festlegen; Optimierung und Kostenrechnung folgen separat. Weitere Detailzeiträume sind über python -m dene --von/--bis in separatem Ausgabeordner abrufbar.\n'
    manifest=json.loads((out/'run_manifest.json').read_text())
    text+=f'\n## Prüfungen\n\n{manifest["checks_passed"]} vorhandene Daten-/Bilanzprüfungen im Jahreslauf bestanden; sechs mal 35.040 Intervalle und 365 lokale Tage, AP3 unverändert, Energie-/Wärmebilanzen und Batteriegrenzen geprüft. Kurzfassungen: genau eine Kurve je Stufe und identische Achsen geprüft.\n'
    (out/'doku_uebergabe.md').write_text(text)
    index='# Abgabe AP2–AP4, AP5-Vorbereitung\n\n[Doku-Übergabe](doku_uebergabe.md)\n\n'
    for file in ['data_checks.md','technical_report.md','scenario_metrics.csv','component_evidence.md','heater_operating_cases.csv','all_checks.json','ap5_inputs.csv','ap5_ev_sessions.csv','ap5_flexibility.json','run_manifest.json']: index+=f'- [{file}]({file})\n'
    for filename,caption,claim in captions:index+=f'- [{caption}](figures/{filename})\n'
    for stage in STAGES:
        for file in ['quarter.csv','daily.csv','balance_checks.md']:index+=f'- [{stage}/{file}]({stage}/{file})\n'
    (out/'abgabe_index.md').write_text(index)
    (out/'plot_guide.md').write_text(text)
    (out/'figure_captions.md').write_text('\n\n'.join(f'{a}: {b} {c}' for a,b,c in captions))
    for doc in ['abgabe_index.md','doku_uebergabe.md']:
        assert all((out/link).exists() for link in re.findall(r'\]\(([^)]+)\)',(out/doc).read_text()))
    (out/'presentation_checks.json').write_text(json.dumps({'index_links_checked':True,'short_plots':audits,'ap3_unchanged':True},indent=2))
    manifest['plots_generated']=True;manifest['files']=sorted(str(f.relative_to(out)) for f in out.rglob('*') if f.is_file())
    (out/'run_manifest.json').write_text(json.dumps(manifest,indent=2))
    print('Kompakte Abgabe erfolgreich:',out/'doku_uebergabe.md')
    return 0

if __name__=='__main__': raise SystemExit(run())
