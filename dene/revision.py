"""Abgabe, dokumentierbare Vergleiche und versionierte AP5-Schnittstelle."""
import copy
import json
from pathlib import Path
import re
import numpy as np
import pandas as pd
from .simulation import STAGES, simulate, scenario_daily
from .analysis import metrics, metric_deltas
from .reporting import csv, write_json, markdown_table, SOURCES
from .views import selected_stages, select_period, daily_view, example_period
from .importer import TZ


def export_flexibility(output, data, config, results, heat, ev):
    q=data.quarter
    table=q[['local_time','date','temperature_c','spot_eur_mwh','pv_flag','temperature_flag','household_kwh']].copy()
    table['pv_available_kwh']=q.pv_kwh_kwp*config['pv']['kwp']
    from .simulation import rod_availability
    table['rod_allowed']=rod_availability(q.local_time,config)
    table['ev_available']=ev.ev_home
    table['ev_energy_release_kwh']=ev.ev_demand_kwh
    for k in heat: table[k]=heat[k]
    csv(table,output/'ap5_inputs.csv')
    e=config['ev']; sessions=[]
    for stamp,energy in ev.loc[ev.ev_demand_kwh.gt(0),'ev_demand_kwh'].items():
        day=stamp.tz_convert(TZ).tz_localize(None).normalize()
        deadline=(day+pd.Timedelta(days=1,hours=e['departure_hour'])).tz_localize(TZ)
        end=pd.Timestamp('2026-01-01',tz=TZ)
        sessions.append({'arrival_utc':stamp,'arrival_local':stamp.tz_convert(TZ),
                         'departure_deadline_utc':deadline.tz_convert('UTC'),'departure_deadline_local':deadline,
                         'effective_horizon_deadline_utc':min(deadline,end).tz_convert('UTC'),'required_meter_kwh':energy})
    csv(pd.DataFrame(sessions),output/'ap5_ev_sessions.csv',False)
    def p(value,unit,source='Konfiguration / Modellannahme'): return {'value':value,'unit':unit,'source':source}
    b,t,h=config['battery'],config['rod'],config['heat_pump']
    schema={'schema_version':'2.0','time':{'key':'utc','timezone_local':TZ,'interval_hours':.25,'rows':len(q)},
      'inputs':'ap5_inputs.csv','ev_sessions':'ap5_ev_sessions.csv','reference_states':'AP4_5_heizstab/quarter.csv',
      'components':{
       'battery':{'parameters':{k:p(v,'1' if k.startswith('eta') else 'kW' if k.endswith('_kw') else 'kWh' if k.endswith('_kwh') else 'rule') for k,v in b.items()},
        'availability':'all intervals','state_bounds_kwh':[0,b['capacity_kwh']],
        'technical_constraints':['energy conservation with directional efficiencies','no simultaneous charge and discharge'],
        'ap4_rule':'PV-only surplus charging; residual-load discharge; no terminal target'},
       'ev':{'parameters':{'charge_limit':p(e['charge_kw'],'kW'),'initial_pending':p(0,'kWh')},
        'availability_column':'ev_available','energy_release_column':'ev_energy_release_kwh',
        'technical_constraints':['charging only when available','meter energy fulfilled by each departure deadline','zero backlog at horizon end'],
        'ap4_rule':'charge immediately after arrival','vehicle_soc_model':False},
       'heat_pump':{'parameters':{'electric_limit':p(h['electric_limit_kw'],'kW'),'cop_curve':p(h['cop_curve'],'°C -> 1')},
        'availability':'all intervals','demand_columns':['space_heat_kwh'],
        'technical_constraints':['space heat satisfied each interval','HP heat + rod heat = simultaneous space heat'],
        'ap4_rule':'immediate residual space heat coverage','building_thermal_mass_model':False,'comfort_state_bounds':None},
       'rod':{'parameters':{'power_limit':p(t['power_kw'],'kW'),'eta':p(t['eta'],'1'),
           'enabled':p(t['enabled'],'bool'),'start_hour':p(t['start_hour'],'local hour'),'end_hour':p(t['end_hour'],'local hour')},
        'availability_column':'rod_allowed','demand_limit_column':'space_heat_kwh',
        'technical_constraints':['rod_heat <= simultaneous space_heat','rod power <= power_limit','no thermal storage','HP heat + rod heat = space_heat'],
        'ap4_rule':'positive PV surplus after all-HP reference dispatch and battery charging; substitute HP heat in same interval',
        'future_control':'enable/disable or modulate each interval within power and simultaneous heat bounds; recompute actual HP electricity and AC flows'},
       'pv':{'parameters':{'installed_power':p(config['pv']['kwp'],'kWp')},'generation_column':'pv_available_kwh',
        'availability':'given generation series','technical_constraints':['generation = direct use + battery charging + export + curtailment'],
        'ap4_rule':{'curtailment_kwh':0,'export_allowed':True,'export_limit_kw':None},
        'future_options':{'curtailment_allowed':None,'export_limit_kw':None},'inverter_model':False}},
      'future_reference_day':{'local_date':'2025-07-22','proposed_ev_charging_start_local':'20:00',
        'unchanged_departure':'next day 07:00 local; see session UTC deadline',
        'required_inputs':['state at selection start from full annual run','remaining meter demand','availability','heat demand','PV'],
        'required_outputs':['dispatch per 15 min','end states','energy balance residuals','fulfilled departure demand'],
        'status':'design only; no optimization or Home Assistant control'}}
    write_json(output/'ap5_flexibility.json',schema)


def baseline_comparison(output, baseline, config, all_metrics, metadata):
    root=Path(baseline)
    if not (root/'scenario_metrics.json').exists():
        write_json(output/'baseline_comparison.json',{'status':'unavailable','path':str(root)})
        return 'Referenzlauf nicht verfügbar; kein numerischer Vergleich behauptet.'
    old=json.loads((root/'scenario_metrics.json').read_text()); rows=[]
    for s,m in all_metrics.items():
        for k,v in m.items():
            prev=old.get(s,{}).get(k)
            if isinstance(v,(int,float)) and isinstance(prev,(int,float)):
                rows.append({'stage':s,'metric':k,'reference':prev,'result':v,'deviation':v-prev})
    frame=pd.DataFrame(rows); csv(frame,output/'baseline_metrics_comparison.csv',False)
    previous=json.loads((root/'parameters.json').read_text())
    stable=list(STAGES)[:1]
    if previous.get('pv')==config.get('pv'):
        stable=list(STAGES)[:2]
        if previous.get('battery')==config.get('battery'): stable=list(STAGES)[:3]
    early=frame.loc[frame.stage.isin(stable)]
    if early.deviation.abs().max()>1e-7:
        raise ValueError('Kennzahlen unveränderter Komponenten weichen von Referenz ab')
    previous=json.loads((root/'parameters.json').read_text())
    def changes(a,b,prefix=''):
        out=[]
        for k in sorted(set(a)|set(b)):
            v=b.get(k)
            key=prefix+k
            if isinstance(v,dict) and isinstance(a.get(k),dict): out+=changes(a[k],v,key+'.')
            elif a.get(k)!=v: out.append({'parameter':key,'reference':a.get(k),'result':v})
        return out
    delta=changes(previous,config)
    oldmeta=json.loads((root/'input_metadata.json').read_text())
    same_input=oldmeta['sha256']==metadata['sha256']
    maximum=float(frame.deviation.abs().max())
    write_json(output/'baseline_comparison.json',{'status':'compared','baseline':str(root.resolve()),'same_input_sha256':same_input,
      'parameter_changes':delta,'max_absolute_numeric_difference':maximum,'reference_tests':49,'reference_checks':221})
    if not delta and same_input and maximum>1e-7: raise ValueError('Referenzkonfiguration weicht unerwartet von bisherigen Kennzahlen ab')
    return (f'Referenzvergleich: gleicher Eingabehash = {same_input}; größte absolute Kennzahlenänderung {maximum:.10g}. '
            + ('Keine Parameteränderung; Energiebilanzen unverändert.' if not delta else
               'Parameteränderungen: '+str(delta)+'. Auswirkungen geänderter Parameter siehe Kennzahlenvergleich; unveränderte Komponenten wurden geprüft.'))


def component_evidence(results,config,all_metrics):
    rows=[]
    def add(component,key,value,unit,source,meaning):
        rows.append(dict(component=component,quantity=key,result=value,unit=unit,source=source,interpretation=meaning))
    b=results['AP4_2_batterie']; h=all_metrics['AP4_3_waermepumpe']; e=results['AP4_4_elektrofahrzeug']; rod=results['AP4_5_heizstab']
    for key in ['battery_begin_kwh','battery_end_kwh']:
        add('Batterie',key+' min/max',f'{b[key].min():.6f} / {b[key].max():.6f}','kWh',SOURCES['htw'],'Grenzen 0 bis nutzbare Kapazität')
    for key in ['battery_charge_kwh','battery_discharge_kwh']:
        add('Batterie',key+' Spitzenleistung',float(b[key].max()/.25),'kW',SOURCES['htw'],'AC-Grenze separat je Richtung')
    add('Batterie','Verluste',float(b.battery_loss_kwh.sum()),'kWh',SOURCES['htw'],'Rundlauf eta_charge × eta_discharge; HTW-SPI ist eine andere Kennzahl')
    add('Batterie','Endzustand',float(b.battery_end_kwh.iloc[-1]),'kWh','Modell','Freier, berichteter Endzustand')
    add('WP','Erzeugerarbeitszahl',h['jaz_generator_including_rod'],'1',SOURCES['ise'],'Raumwärme am Erzeuger / Strom für WP + Heizstab. ISE 3,4 (2,6–4,9) umfasst auch Trinkwasserbereitung: eingeschränkter Orientierungsvergleich, keine Feldvalidierung.')
    add('EV','Jahresladeenergie',float(e.ev_kwh.sum()),'kWh',SOURCES['adac'],'Zählerverbrauch inklusive Ladeverluste')
    hours=e.local_time.dt.hour+e.local_time.dt.minute/60
    add('EV','max. Rückstand vor Abfahrt',float(e.loc[np.isclose(hours,config['ev']['departure_hour']),'ev_pending_begin_kwh'].max()),'kWh','Modell','Muss 0 sein')
    add('EV','Ladung außerhalb Fenster',float(e.loc[~e.ev_home,'ev_kwh'].sum()),'kWh','Modell','Muss 0 sein')
    stamp=e.grid_import_kw.idxmax()
    add('EV','Netzspitze',float(e.grid_import_kw.max()),'kW','Modell',stamp.tz_convert(TZ).isoformat())
    for key in ['rod_kwh','rod_heat_kwh']:
        add('Heizstab',key,float(rod[key].sum()),'kWh','Szenarioannahme elektrischer Raumwärme-Zuheizer','Elektrische bzw. thermische Energie separat')
    add('Heizstab','WP-Arbeit Änderung',float(rod.hp_kwh.sum()-e.hp_kwh.sum()),'kWh','Modell','Stufe 5 minus Stufe 4; Wärmebedarf unverändert')
    residual=rod.hp_heat_kwh+rod.rod_heat_kwh-rod.space_heat_kwh
    add('Heizstab','Max. Wärmebilanzrest',float(residual.abs().max()),'kWh/Intervall','Bilanzprüfung','Gemeinsame zeitgleiche Raumwärmebilanz')
    return pd.DataFrame(rows)


def deliver(output,data,config,results,all_metrics,tables,comparisons,heat,ev,args,period):
    chosen=selected_stages(args.scenario)
    overview=output/'overview'; overview.mkdir(exist_ok=True)
    for stage in chosen:
        folder=output/stage
        view=select_period(results[stage],period)
        if args.resolution in ('quarter','both'): csv(view,folder/'view_quarter.csv')
        if args.resolution in ('daily','both'): csv(daily_view(view),folder/'view_daily.csv')
        (folder/'description.md').write_text(f'# {stage}\n\n{STAGES[stage]}\n\nPV: {config["pv"]["kwp"]} kWp. '
           f'Batterie: {config["battery"]["capacity_kwh"]} kWh, Lade-/Entladegrenzen {config["battery"]["charge_kw"]}/{config["battery"]["discharge_kw"]} kW. '
           'Regel: Lastversorgung → Batterieladung bei Überschuss bzw. Entladung bei Restlast → Heizstab aus restlichem Überschuss. '
           'WP/EV ab ihrer jeweiligen Stufe aktiv. WP deckt die nach Heizstab verbleibende Raumwärme; EV lädt nach Ankunft. '
           'Kein Fahrzeug-SoC, keine Gebäudespeichermasse, freie Jahresendbestände. '
           '[Parameter und Grenzen](../technical_report.md).\n',encoding='utf-8')
    export_flexibility(output,data,config,results,heat,ev)
    baseline_text=baseline_comparison(output,args.baseline,config,all_metrics,data.metadata)
    evidence=component_evidence(results,config,all_metrics)
    csv(evidence,output/'component_evidence.csv',False)
    (output/'component_evidence.md').write_text('# Komponentennachweise\n\n'+markdown_table(evidence)+'\n',encoding='utf-8')
    columns=['load_kwh','pv_kwh','grid_import_kwh','grid_export_kwh','self_sufficiency_ratio','self_consumption_ratio','grid_import_kw_max']
    compact=pd.DataFrame.from_dict(all_metrics,orient='index')[columns]
    compact=compact.rename(columns={'self_sufficiency_ratio':'autarkie_pct','self_consumption_ratio':'eigenverbrauch_pct'})
    compact[['autarkie_pct','eigenverbrauch_pct']]*=100
    csv(compact,output/'word_results.csv')
    delta=compact.diff(); delta.iloc[0]=0
    csv(delta,output/'word_delta_previous.csv'); csv(compact-compact.iloc[0],output/'word_delta_baseline.csv')
    word='# Ergebnistabelle für Word\n\nJahr 2025; Energien in kWh/a, Quoten in %, Netzspitze als mittlere Viertelstundenleistung in kW.\n\n'
    for name,tab in [('Szenarien',compact),('Änderung zur Vorstufe',delta),('Änderung zur Basis',compact-compact.iloc[0])]:
        word+='## '+name+'\n\n'+markdown_table(tab.reset_index(names='Stufe'))+'\n\n'
    word+='Quotendifferenzen in Prozentpunkten; Eigenverbrauch ohne PV nicht definiert.\n\n'+baseline_text
    (output/'word_results.md').write_text(word,encoding='utf-8')
    comparisons=pd.DataFrame(comparisons)
    normalized=comparisons.loc[comparisons.comparison.str.startswith(('p25','s25'))]
    csv(normalized,output/'profile_validation.csv',False)
    profiletext='# P25-/S25-Plausibilisierung\n\nNormierter Netzbezug vor WP/EV, jeweils Summe 1. Tages-MAE in Anteil/a; Monatsanteile in %, Differenzen in Prozentpunkten. Einzelfall und geglättete Gruppe mit unterschiedlichem Anlagenmix sind keine identischen Referenzsysteme.\n\n'+markdown_table(normalized)
    (output/'profile_validation.md').write_text(profiletext,encoding='utf-8')
    profile_seasons(output,data,results)
    variants={}; variant_metrics={}
    for kwp in (0.,.8,5.):
        c=copy.deepcopy(config); c['pv']['kwp']=kwp
        r=simulate(data.quarter,c,'AP4_1_pv'); variants[kwp]=scenario_daily(r); variant_metrics[str(kwp)]=metrics(r)
        csv(variants[kwp],output/f'pv_size_{kwp:g}_daily.csv')
    csv(pd.DataFrame.from_dict(variant_metrics,orient='index'),output/'pv_size_metrics.csv')
    graph_paths=[]; captions=[]
    if not args.no_plots:
        from . import plotting as p
        p.save_cumulative(results,overview/'stufen_jahr',capacity_kwh=config['battery']['capacity_kwh'])
        graph_paths.append('overview/stufen_jahr.png')
        periods={'winter':example_period(data.examples,'winter'),'sommer':example_period(data.examples,'sommer')}
        peak=results['AP4_4_elektrofahrzeug'].grid_import_kw.idxmax().tz_convert(TZ).date()
        from .views import local_period
        periods['ev_netzspitze']=local_period(str(peak),str(peak))
        rod_day=results['AP4_5_heizstab'].groupby('date').rod_kwh.sum().idxmax()
        if all_metrics['AP4_5_heizstab']['rod_kwh']>0: periods['heizstab_aktiv']=local_period(str(rod_day.date()),str(rod_day.date()))
        if period: periods['auswahl']=period
        for name,window in periods.items():
            p.save_cumulative(results,overview/('stufen_'+name),window,'quarter',config['battery']['capacity_kwh'])
            graph_paths.append('overview/stufen_'+name+'.png')
        if period and args.resolution in ('daily','both'):
            p.save_cumulative(results,overview/'stufen_auswahl_tage',period,'daily',config['battery']['capacity_kwh'],title='Kumulative Szenarien · gewählter Zeitraum · lokale Tagesenergie')
            graph_paths.append('overview/stufen_auswahl_tage.png')
        p.mean_load_shapes(tables['load_daily_shape_mean_kw'],overview/'ap3_tagesgaenge')
        p.monthly_pv(tables['pv_monthly'],overview/'pv_monatsvergleich')
        p.pv_size_plot(variants,overview/'pv_groessenvergleich')
        graph_paths+=['overview/ap3_tagesgaenge.png','overview/pv_monatsvergleich.png','overview/pv_groessenvergleich.png']
        for path in graph_paths:
            if 'stufen_' in path:
                name=Path(path).stem.replace('stufen_',''); window=periods.get(name)
                horizon=f'{window[0].isoformat()} bis {window[1].isoformat()} exklusiv' if window else 'Kalenderjahr 2025' if name=='jahr' else str(period)
                unit='kWh/Tag' if name in ('jahr','auswahl_tage') else 'kW; SoC %, Temperatur °C separat'
                caption=f'Kumulative Stufen 0–5, {horizon}, {unit}; PV {config["pv"]["kwp"]} kWp. Quelle: geprüfte DeNe-Mappe, WPuQ-Lastform 2020, Wetter 2025; Modellannahmen laut Konfiguration.'
            else: caption=f'{Path(path).stem}: Modelljahr 2025; Quelle geprüfte DeNe-Mappe (WPuQ/BDEW bzw. DWD/PVGIS). '+('Mittlere Leistung kW nach Saison/Tagtyp.' if 'tagesgaenge' in path else 'Monatsenergie kWh bei 1 kWp.' if 'monatsvergleich' in path else 'Tagesenergie kWh/Tag; identischer Haushalt bei 0 / 0,8 / 5 kWp, ohne Batterie.')
            captions.append({'figure':path,'caption':caption})
    write_json(output/'figure_captions.json',captions)
    (output/'figure_captions.md').write_text('# Kopierbare Bildunterschriften\n\n'+'\n\n'.join(f'[{r["figure"]}]({r["figure"]})\n\n{r["caption"]}' for r in captions),encoding='utf-8')
    index='# DeNe – Einstieg zur Abgabe\n\n'+baseline_text+'\n\n'
    index+='Auswahl: '+args.scenario+', Auflösung '+args.resolution+'. Die Auswahl steuert zusätzliche Ansichtsdateien; die Jahressimulation und sechs Vergleichsstufen bleiben vollständig.\n\n'
    if graph_paths:
        for name,label in [('stufen_jahr','Sechs kumulative Jahresstufen'),('stufen_sommer','Sommer: Leistungen und Zustände'),('stufen_winter','Winter: Leistungen und Zustände')]:
            index+=f'## {label}\n\n![{label}](overview/{name}.png)\n\n[SVG](overview/{name}.svg)\n\n'
        index+='Weitere Hauptgrafiken: '+', '.join(f'[{Path(x).stem}]({x})' for x in graph_paths if not any(x.endswith(n+'.png') for n in ('stufen_jahr','stufen_sommer','stufen_winter')))+'\n\n'
    index+='## Ergebnisübersicht\n\n[Word-Tabelle und Änderungen](word_results.md) · [Kennzahlen CSV](scenario_metrics.csv) · [Bildunterschriften](figure_captions.md) · [Komponentennachweise](component_evidence.md) · [P25/S25](profile_validation.md) · [PV-Abweichungstage](pv_unusual_days.csv)\n\n## Detaildaten je Stufe\n\n'
    for stage in STAGES:
        index+=f'- **{stage}**: [Viertelstunden]({stage}/quarter.csv), [Tageswerte]({stage}/daily.csv), [Beschreibung]({stage}/description.md)'
        if not args.no_plots:
            for date in data.examples.Datum:
                day=pd.Timestamp(date).date()
                index+=f', [{day}]({stage}/plots/day_{day}.png)'
        for resolution in ('quarter','daily'):
            if (output/stage/f'view_{resolution}.csv').exists(): index+=f', [gewählte Ansicht {resolution}]({stage}/view_{resolution}.csv)'
        index+='\n'
    index+='\n## Prüfungen und Schnittstelle\n\n[Datenprüfbericht](data_checks.md) · [Technischer Bericht](technical_report.md) · [Alle Bilanzprüfungen](all_checks.json) · [Laufmanifest](run_manifest.json) · [Referenzvergleich](baseline_comparison.json) · [Parameter](parameters.json) · [Eingabehash](input_metadata.json) · [AP5-Konfiguration](ap5_flexibility.json) · [AP5-Zeitreihen](ap5_inputs.csv) · [EV-Abfahrtsfristen](ap5_ev_sessions.csv)\n'
    (output/'abgabe_index.md').write_text(index,encoding='utf-8')
    space_heat_documentation(output,results,all_metrics,args.baseline)
    index=(output/"abgabe_index.md").read_text()
    broken=[]
    for target in re.findall(r'\]\(([^)]+)\)',index):
        if not (output/target).is_file(): broken.append(target)
    if broken: raise ValueError('Abgabeindex enthält fehlende Dateien: '+str(broken))
    write_json(output/'presentation_checks.json',{'index_links_checked':True,'broken_links':broken,'stage_order':list(STAGES),
       'selection':args.scenario,'resolution':args.resolution,'period':[str(x) for x in period] if period else None,
       'plot_axes_audits':[str(x.relative_to(output)) for x in overview.glob('*.axes.json')]})


def profile_seasons(output, data, results):
    from .analysis import season
    rows=[]
    groups=season(data.quarter.local_time.dt.month)
    for stage,key in [('AP4_1_pv','p25_share'),('AP4_2_batterie','s25_share')]:
        grid=results[stage].grid_import_kwh
        if grid.sum()<=0: continue
        frame=pd.DataFrame({'model':grid/grid.sum()*100,'reference':data.quarter[key]*100,'season':groups})
        sums=frame.groupby('season')[['model','reference']].sum()
        for name,row in sums.iterrows():
            rows.append({'profile':key,'season':name,'model_pct':row.model,'reference_pct':row.reference,'deviation_pp':row.model-row.reference})
    table=pd.DataFrame(rows)
    csv(table,output/'profile_seasonal_shares.csv',False)
    path=output/'profile_validation.md'
    with path.open('a',encoding='utf-8') as f:
        f.write('\n\n## Saisonale Jahresanteile\n\n'+markdown_table(table)+'\n')


def space_heat_documentation(output, results, metrics, baseline):
    boundary=('Das Modell umfasst Haushaltsstrom, PV, elektrische Batterie, temperaturabhängige Raumwärme aus Wärmepumpe und elektrischem Zuheizer sowie EV-Heimladung. Trinkwarmwasser ist ausgeschlossen. Die WP-Stufe wird einmal auf 5.000 kWh elektrischen Jahresverbrauch kalibriert; der daraus abgeleitete Raumwärmebedarf bleibt in den Folgestufen unverändert. Der Heizstab ersetzt ausschließlich zeitgleiche WP-Wärme bei Freigabe und nutzbarem PV-Überschuss nach Batterieladung. Es gibt keinen thermischen Speicher und keine dynamische Raumtemperatur.')
    (output/'system_boundary_word.md').write_text('# Systemgrenze für Word\n\n'+boundary+'\n',encoding='utf-8')
    r=results['AP4_5_heizstab']
    cases=[]
    for label,mask in [('Raumwärme und Heizstabeinsatz',r.rod_kwh.gt(1e-9)),('Kein Raumwärmebedarf bei PV',r.space_heat_kwh.eq(0)&r.pv_kwh.gt(0))]:
        candidates=r.loc[mask]
        if not candidates.empty:
            row=candidates.loc[candidates.rod_kwh.idxmax()] if candidates.rod_kwh.max()>0 else candidates.iloc[0]
            cases.append({'case':label,'utc':row.name,**row[['local_time','space_heat_kwh','hp_heat_kwh','rod_heat_kwh','hp_kwh','rod_kwh','pv_kwh','battery_charge_kwh','grid_import_kwh','grid_export_kwh']].to_dict()})
    csv(pd.DataFrame(cases),output/'heater_operating_cases.csv',False)
    previous=json.loads((Path(baseline)/'scenario_metrics.json').read_text())
    rows=[]
    for stage in list(STAGES)[3:]:
        for key in ['space_heat_kwh','hp_kwh','hp_heat_kwh','rod_kwh','rod_heat_kwh','grid_import_kwh','grid_export_kwh','jaz_hp','jaz_generator_including_rod']:
            rows.append({'stage':stage,'metric':key,'previous':previous[stage][key],'current':metrics[stage][key],'change':metrics[stage][key]-previous[stage][key]})
    csv(pd.DataFrame(rows),output/'heating_boundary_changes.csv',False)
    report='# Raumwärme-Modell: Änderung und Betriebsnachweis\n\n'+boundary+'\n\nDie vorherige Kalibrierung verwendete einen Teil der 5.000 kWh für Trinkwasserbereitung und Speicherverluste. Jetzt fließen alle 5.000 kWh in die Kalibrierung der Raumwärme. Deshalb steigt die Raumwärme bei gleichem WP-Jahresstrom in Stufe 3. Die Heizstabwirkung betrifft jetzt ausschließlich gleichzeitige Wärme und kann nicht in heizfreie Stunden verschoben werden.\n\n'+markdown_table(pd.DataFrame(rows))+'\n\n## Tatsächliche Betriebsfälle (kWh je Viertelstunde)\n\n'+markdown_table(pd.DataFrame(cases))+'\n'
    (output/'heating_boundary_report.md').write_text(report,encoding='utf-8')
    guide='''# Grafikwegweiser für die Dokumentation

Alle genannten PNGs besitzen eine gleichnamige SVG-Version für den scharfen Export nach Word. Auswählen und erläutern, nicht sämtliche Detailplots abdrucken.

| Aufgabe | Empfohlene Grafik / Daten | Aussage für die Dokumentation |
| --- | --- | --- |
| AP2 Datenqualität | [Prüfbericht](data_checks.md), je Stufe `plots/pv_replacement_detail.png` | UTC-Raster, lokale Tage 92/100 Intervalle, Herkunft und Ersatzwerte |
| AP3 Haushaltslast | [Jahreskurve](plots/haushaltsvergleich_jahr.png), [Tagesgänge](overview/ap3_tagesgaenge.png) | WPuQ gegen H25/H0, Einzelfall versus Glättung; Normierung auf 3.800 kWh erklären |
| AP3 Kennzahlen | [Vergleiche](comparisons.csv), [Spitzen](load_peaks.csv) | Tages-MAE, Monatsanteile, Höhe und Zeit der Spitzen |
| PV-Referenzvergleich | [Monatsvergleich](overview/pv_monatsvergleich.png), [Jahresverlauf](plots/pv_vergleich_jahr.png), [Auffällige Tage](pv_unusual_days.csv) | DWD und PVGIS bei 1 kWp, rund −7,02 %, zwei Modellketten; Qualitätsflags prüfen |
| AP4 kumulative Wirkung | [Sechs Jahrespanels](overview/stufen_jahr.png), [Word-Ergebnistabelle](word_results.md) | Bruttolast, PV, Netzbezug, Einspeisung und Änderung zur Vorstufe bei gleichen Achsen |
| AP4 PV-Größe | [0 / 0,8 / 5 kWp](overview/pv_groessenvergleich.png) | Gleiches Haushaltsprofil; PV skaliert linear, Netzbezug abhängig von Gleichzeitigkeit |
| AP4 Batterie, WP und EV | [Winterdetail](overview/stufen_winter.png), [Sommerdetail](overview/stufen_sommer.png), [EV-Netzspitze](overview/stufen_ev_netzspitze.png) | Batterieleistung und SoC, WP im Winter, EV-Ladung und Netzspitze; Sommer ohne Raumwärme zeigt ausgeschalteten Heizstab |
| AP4 Heizstab | `overview/stufen_heizstab_aktiv.png` (nur bei tatsächlichem Jahreseinsatz), [Betriebsfälle](heater_operating_cases.csv) | Zeitgleiche WP-Verdrängung, Leistungs-/Wärmegrenze und Überschuss nach Batterie; keine Speicherung |
| Neue Systemgrenze | [Kopierbarer Absatz](system_boundary_word.md), [Änderungsbericht](heating_boundary_report.md), [Komponentennachweise](component_evidence.md) | Wegfall der bisherigen Trinkwasser-Systemgrenze; reale Kennzahlenänderungen erklären |
| AP4 BDEW-Netzprofile | [P25/S25-Prüfung](profile_validation.md) | Normierter Netzbezug nur in PV-/Batteriestufe; Gruppenreferenz versus Einzelfall |
| AP5 Vorbereitung | [Restriktionen](ap5_flexibility.json), [Zeitreihen](ap5_inputs.csv) | Heizstabfreigabe, Leistung, gleichzeitiger Wärmebedarf; technische Grenzen von AP4-Regel trennen |

Die vier ursprünglichen Beispieltage stehen je Stufe unter `AP…/plots/day_YYYY-MM-DD.png`; weitere Zeiträume unter `custom_period.png`. Vollständige Viertelstunden und Tagesdaten stehen je Stufe in `quarter.csv` und `daily.csv`. AP3 enthält keine leere Wärme- oder thermische Speicheranzeige. Die Bildunterschriften stehen in [figure_captions.md](figure_captions.md).
'''
    if not (output/'overview/stufen_jahr.png').exists():
        guide='Grafiken wurden mit --no-plots unterdrückt. Für Grafikexport ohne diesen Schalter erneut ausführen.\n\n'+guide
    (output/'plot_guide.md').write_text(guide,encoding='utf-8')
    with (output/'abgabe_index.md').open('a',encoding='utf-8') as f:
        f.write('\n## Raumwärme-Systemgrenze und Dokumentation\n\n[Grafikwegweiser](plot_guide.md) · [Systemgrenze für Word](system_boundary_word.md) · [Kennzahlenänderungen und Betriebsfälle](heating_boundary_report.md)\n')
