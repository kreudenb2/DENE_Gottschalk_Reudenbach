"""Nur drei Ortszeit-SVGs aus dem vorhandenen Abgabelauf erneuern."""
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import pandas as pd
from . import plotting as p
from .simulation import STAGES

TZ=ZoneInfo('Europe/Berlin')

def local_axis(ax, day):
    start=pd.Timestamp(day,tz=TZ)
    ax.set_xlim(start,start+pd.DateOffset(days=1))
    ax.xaxis.set_major_locator(p.mdates.HourLocator(byhour=range(0,24,3),tz=TZ))
    ax.xaxis.set_major_formatter(p.mdates.DateFormatter('%H:%M',tz=TZ))
    ax.set_xlabel('Ortszeit Europe/Berlin · '+day+' · '+start.strftime('%Z (UTC%z)'))


def export(root=Path('results_abgabe')):
    results={}
    for stage in STAGES:
        q=pd.read_csv(root/stage/'quarter.csv',index_col=0,low_memory=False)
        q.index=pd.to_datetime(q.index,utc=True).tz_convert(TZ)
        results[stage]=q
    figures=root/'figures'
    for name,day in [('ap3_sommer','2025-07-22'),('ap3_winter','2025-12-04')]:
        q=results['AP3_referenz'].loc[day]
        fig,ax=p.plt.subplots(figsize=(12,4),constrained_layout=True)
        for key,label in [('household_kwh','WPuQ'),('h25_kwh','H25'),('h0_kwh','H0')]:
            ax.plot(q.index,q[key]/.25,label=label)
        ax.set(title='AP3 Haushaltslast · '+day,ylabel='kW');ax.legend();local_axis(ax,day)
        assert ax.xaxis.get_major_formatter()(p.mdates.date2num(q.index[72]))=='18:00'
        fig.savefig(figures/(name+'.svg'),bbox_inches='tight');p.plt.close(fig)
    fig,axes=p.plt.subplots(6,1,figsize=(13,13),sharex=True,sharey=True,constrained_layout=True)
    for ax,(stage,q) in zip(axes,results.items()):
        q=q.loc['2025-07-22'];y=q.grid_import_kwh/.25
        x=q.index.append(pd.DatetimeIndex([q.index[-1]+pd.Timedelta(minutes=15)]))
        ax.step(x,list(y)+[y.iloc[-1]],where='post',color='#bd423c',label='Netzbezug')
        ax.set(title=stage,ylabel='kW');ax.legend()
    local_axis(axes[-1],'2025-07-22')
    assert all(len(a.lines)==1 for a in axes)
    assert len({a.get_ylim() for a in axes})==1 and len({a.get_xlim() for a in axes})==1
    ev=results['AP4_4_elektrofahrzeug'].loc['2025-07-22']
    peak=ev.ev_kwh.idxmax(); grid_peak=ev.grid_import_kwh.idxmax()
    assert peak.hour==18 and peak.minute==0 and grid_peak==peak
    assert axes[-1].xaxis.get_major_formatter()(p.mdates.date2num(peak))=='18:00'
    fig.savefig(figures/'ap4_sommer_kurz.svg',bbox_inches='tight');p.plt.close(fig)
    audit={'source':'existing CSVs; no simulation','timezone':str(TZ),'ev_peak_local':str(peak),'ev_peak_kw':float(ev.loc[peak,'ev_kwh']/.25),'grid_peak_local':str(grid_peak),'grid_peak_kw':float(ev.loc[peak,'grid_import_kwh']/.25),'short_plot_one_line_each':True,'identical_axes':True,'ap3_summer_and_winter_axis_checked':True}
    (root/'local_plot_checks.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))

if __name__=='__main__': export()
