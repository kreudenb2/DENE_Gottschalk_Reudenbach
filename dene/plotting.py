"""Headless Matplotlib-Diagramme in PNG und SVG; Ortszeit inklusive DST-Offset."""
import os
import tempfile
os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "dene-matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", os.path.join(tempfile.gettempdir(), "dene-cache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from zoneinfo import ZoneInfo
import pandas as pd
from .importer import TZ, DT

COLORS = {"load":"#213f64", "pv":"#db9b00", "grid_import":"#bd423c", "grid_export":"#30886c"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                    "axes.grid": True, "grid.alpha": .2, "svg.fonttype": "none"})


def save(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("png", "svg"):
        fig.savefig(path.with_suffix("."+suffix), dpi=150, bbox_inches="tight")
    plt.close(fig)


def annual(d, stage, path, example=True):
    has_battery = stage not in ("AP3_referenz", "AP4_1_pv")
    fig, axes = plt.subplots(3 if has_battery else 2, 1, figsize=(12, 8), sharex=True, constrained_layout=True)
    for k, label in [("load","Verbrauch"),("pv","PV-Erzeugung"),("grid_import","Netzbezug"),("grid_export","Einspeisung")]:
        axes[0].plot(d.index, d[k+"_kwh"], label=label, color=COLORS[k], lw=.9)
    axes[0].set_ylabel("kWh/Tag")
    axes[0].legend(ncol=4, fontsize=8)
    for k, label in [("household","Haushalt"),("hp","Wärmepumpe"),("ev","Fahrzeug"),("rod","Heizstab")]:
        if k != "household" and d[k+"_kwh"].eq(0).all(): continue
        axes[1].plot(d.index,d[k+"_kwh"],label=label,lw=.9)
    axes[1].set_ylabel("Verbrauch kWh/Tag")
    axes[1].legend(ncol=4,fontsize=8)
    if has_battery:
        axes[2].plot(d.index,d.battery_end_kwh,label="Batterie, Tagesende [kWh elektrisch]")
        axes[2].set_ylabel("Batterieinhalt kWh")
        axes[2].legend(fontsize=8)
    axes[-1].xaxis.set_major_locator(mdates.MonthLocator())
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    fig.suptitle(f"{stage} · 365 lokale Tageswerte 2025" + (" · Beispielparameter" if example else ""))
    save(fig,path)


def details(q, stage, path, start, end):
    data = q.loc[(q.index >= start.tz_convert("UTC")) & (q.index < end.tz_convert("UTC"))]
    if data.empty:
        raise ValueError("Gewählter Plot-Zeitraum enthält keine Intervalle")
    x = data.index.tz_convert(TZ)
    has_battery = stage not in ("AP3_referenz", "AP4_1_pv")
    fig, ax = plt.subplots(4 if has_battery else 3,1,figsize=(12,10),sharex=True,constrained_layout=True)
    for k, label in [("load","Verbrauch"),("pv","PV"),("grid_import","Netzbezug"),("grid_export","Einspeisung")]:
        ax[0].step(x,data[k+"_kwh"]/DT,where="post",label=label,color=COLORS[k],lw=1)
    ax[0].set_ylabel("Intervallleistung kW")
    ax[0].legend(ncol=4,fontsize=8)
    for k, label in [("household","Haushalt"),("hp","WP"),("ev","EV"),("rod","Heizstab")]:
        if k != "household" and data[k+"_kwh"].eq(0).all(): continue
        ax[1].step(x,data[k+"_kwh"]/DT,where="post",label=label)
    ax[1].set_ylabel("Verbrauch kW")
    ax[1].legend(ncol=4,fontsize=8)
    if has_battery:
        ax[2].step(x+pd.Timedelta(minutes=15),data.battery_end_kwh,where="post",label="Batterie [kWh elektrisch]")
        ax[2].set_ylabel("Endzustand kWh")
        ax[2].legend(fontsize=8)
    ax[-1].plot(x,data.temperature_c,label="Außentemperatur",color="#805a95")
    ax[-1].set_ylabel("Temperatur °C")
    for k,color,label in [("pv_replaced","#f0ab25","PV ergänzt"),("temperature_replaced","#ac78b5","Temperatur ergänzt")]:
        indices = data.index[data[k]]
        for a in ax:
            for i,stamp in enumerate(indices):
                a.axvspan(stamp,stamp+pd.Timedelta(minutes=15),alpha=.18,color=color,label=label if i==0 and a is ax[-1] else None)
    ax[-1].legend(ncol=3,fontsize=8)
    loc=mdates.AutoDateLocator(tz=ZoneInfo(TZ),minticks=4,maxticks=9)
    ax[-1].xaxis.set_major_locator(loc)
    ax[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d.%m.\n%H:%M %z",tz=ZoneInfo(TZ)))
    fig.suptitle(f"{stage} · {start.date()} bis {end.isoformat()} exklusiv\nViertelstunden; Kennzeichen aus den Quellfeldern")
    save(fig,path)


def ap3_plots(q,daily,pvdaily,path,example_dates):
    fig,ax=plt.subplots(figsize=(12,4),constrained_layout=True)
    for k,label in [("household_kwh","WPuQ · Referenz"),("h25_kwh","H25 · primärer Vergleich"),("h0_kwh","H0 · ergänzend")]:
        ax.plot(daily.index,daily[k],label=label,lw=1)
    ax.set(title="AP3 · reine Haushaltslast · 365 Tageswerte",ylabel="kWh/Tag")
    ax.legend(ncol=3)
    save(fig,path/"haushaltsvergleich_jahr")
    fig,ax=plt.subplots(figsize=(12,4),constrained_layout=True)
    ax.plot(pvdaily.index,pvdaily.pv_kwh_kwp,label="DWD-basiertes PV-Modell")
    ax.plot(pvdaily.index,pvdaily.pvgis_kwh_kwp,label="PVGIS · Stundenbasis",alpha=.7)
    marked=pvdaily.pv_replaced_intervals.gt(0)
    ax.scatter(pvdaily.index[marked],pvdaily.loc[marked,"pv_kwh_kwp"],color="#b52e28",s=18,label="Tage mit PV-Ergänzungen",zorder=5)
    ax.set(title="PV-Modellketten · je 1 kWp, 35°, Süd · 365 Tageswerte",ylabel="kWh/Tag bei 1 kWp")
    ax.legend(ncol=3,fontsize=8)
    save(fig,path/"pv_vergleich_jahr")
    for date in example_dates:
        sub=q.loc[q.date.eq(pd.Timestamp(date))]
        fig,ax=plt.subplots(figsize=(11,4),constrained_layout=True)
        for k,label in [("household_kwh","WPuQ"),("h25_kwh","H25"),("h0_kwh","H0")]:
            ax.step(sub.index,sub[k]/DT,where="post",label=label)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M %z",tz=ZoneInfo(TZ)))
        ax.set(title=f"AP3 · Lastformvergleich · {pd.Timestamp(date).date()}",ylabel="Mittlere Intervallleistung kW")
        ax.legend(ncol=3)
        save(fig,path/f"lastvergleich_{pd.Timestamp(date).date()}")

# Gleiche semantische Farben in allen kumulativen Ansichten.
from .simulation import STAGES
from .views import STAGE_LABELS, select_period, daily_view
from .reporting import write_json
import numpy as np

FLOW_STYLES = {
    "load": ("Bruttolast", COLORS["load"], "-"),
    "pv": ("PV-Erzeugung", COLORS["pv"], "-"),
    "grid_import": ("Netzbezug", COLORS["grid_import"], "-"),
    "grid_export": ("Einspeisung", COLORS["grid_export"], "-"),
    "pv_direct": ("PV-Direktverbrauch", "#77a65e", ":"),
    "battery_charge": ("Batterieladung", "#8054ae", "--"),
    "battery_discharge": ("Batterieentladung", "#bc7cb3", "-."),
    "hp": ("WP-Strom", "#de7616", "--"),
    "ev": ("EV-Ladung", "#079ca4", "--"),
    "rod": ("Heizstab", "#a47147", "--"),
}


def cumulative_figure(results, period=None, resolution="daily", capacity_kwh=7, title=None):
    """Sechs Energie-/Leistungspanels mit identischen Grenzen; Zustände separat."""
    detail = resolution == "quarter"
    selected = {s: select_period(results[s], period) for s in STAGES}
    data = selected if detail else {s: daily_view(q) for s, q in selected.items()}
    n = 8 if detail else 6
    fig, axes = plt.subplots(n, 1, figsize=(13, 19 if detail else 13), sharex=True,
                             gridspec_kw={"height_ratios": [1]*6 + ([.65]*2 if detail else [])},
                             constrained_layout=True)
    previous = None
    max_y = 0
    lines = {}
    for i, (stage, q) in enumerate(data.items()):
        ax = axes[i]
        x = q.index.tz_convert(TZ) if detail else q.index
        keys = ["load", "pv", "grid_import", "grid_export"]
        if detail:
            keys += ["pv_direct"]
            if i >= 2: keys += ["battery_charge", "battery_discharge"]
            if i >= 3: keys += ["hp"]
            if i >= 4: keys += ["ev"]
            if i >= 5: keys += ["rod"]
        for k in keys:
            label, color, style = FLOW_STYLES[k]
            y = q[k+"_kwh"] / (DT if detail else 1)
            max_y = max(max_y, float(y.max()))
            # Netzbezug remains legible even when exactly equal to gross load.
            width = 1.65 if k == "grid_import" else .85
            z = 5 if k == "grid_import" else 2
            if detail:
                # Include end of final interval without dropping its visible width.
                xe = x.append(pd.DatetimeIndex([x[-1]+pd.Timedelta(minutes=15)]))
                ye = np.r_[y.to_numpy(), y.iloc[-1]]
                line, = ax.step(xe, ye, where="post", color=color, ls=style, lw=width, label=label, zorder=z)
            else:
                line, = ax.plot(x, y, color=color, ls=style, lw=width, label=label, zorder=z)
            lines.setdefault(label, line)
        if previous is not None:
            y = previous.grid_import_kwh / (DT if detail else 1)
            line, = ax.plot(x, y, color="#7b7b7b", lw=.9, ls=":", alpha=.65,
                            drawstyle="steps-post" if detail else "default", label="Netzbezug Vorstufe")
            lines.setdefault("Netzbezug Vorstufe", line)
        ax.set_title(STAGE_LABELS[i], loc="left", fontsize=10, pad=3)
        ax.set_ylabel("kW" if detail else "kWh/Tag")
        previous = q
    for ax in axes[:6]:
        ax.set_ylim(0, max(1, max_y*1.08))
    first = next(iter(selected.values()))
    if detail:
        x = first.index.tz_convert(TZ)
        for i, stage in enumerate(list(STAGES)[2:], 2):
            q = selected[stage]
            soc = q.battery_end_kwh/capacity_kwh*100 if capacity_kwh else q.battery_end_kwh*0
            axes[6].plot(x+pd.Timedelta(minutes=15), soc, label=STAGE_LABELS[i], lw=1)
        axes[6].set(ylabel="Batterie-SoC %", ylim=(0, 105))
        axes[6].legend(ncol=4, fontsize=7, loc="upper right")
        axes[7].plot(x, first.temperature_c, color="#805a95", label="Außentemperatur Köln/Bonn")
        axes[7].set_ylabel("Temperatur °C")
        for flag, color, label in [("pv_replaced", "#f0ab25", "PV ergänzt"), ("temperature_replaced", "#ac78b5", "Temperatur ergänzt")]:
            for j, stamp in enumerate(first.index[first[flag]]):
                for ax in axes:
                    ax.axvspan(stamp, stamp+pd.Timedelta(minutes=15), color=color, alpha=.12,
                               label=label if j == 0 and ax is axes[7] else None)
        axes[7].legend(ncol=3, fontsize=7)
        axes[-1].xaxis.set_major_locator(mdates.AutoDateLocator(tz=ZoneInfo(TZ), minticks=5, maxticks=9))
        axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d.%m.\n%H:%M %z", tz=ZoneInfo(TZ)))
        axes[-1].set_xlim(first.index[0], first.index[-1]+pd.Timedelta(minutes=15))
    else:
        start = next(iter(data.values())).index[0]
        end = next(iter(data.values())).index[-1]+pd.Timedelta(days=1)
        axes[-1].set_xlim(start, end)
        axes[-1].xaxis.set_major_locator(mdates.AutoDateLocator(minticks=6, maxticks=12))
        axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d.%m."))
    fig.suptitle(title or ("Kumulative Szenarien · 2025 · lokale Tagesenergie" if not detail else
                          f"Kumulative Szenarien · {first.local_time.iloc[0].date()} · Viertelstunden"), fontsize=14)
    # Figure-level legend keeps identical meaning across all six panels.
    fig.legend(lines.values(), lines.keys(), loc="outside lower center", ncol=4 if detail else 5, fontsize=8)
    return fig, axes


def save_cumulative(results, path, period=None, resolution="daily", capacity_kwh=7, title=None):
    fig, axes = cumulative_figure(results, period, resolution, capacity_kwh, title)
    audit = {"stages": list(STAGES), "resolution": resolution,
             "xlim": [list(a.get_xlim()) for a in axes[:6]], "ylim": [list(a.get_ylim()) for a in axes[:6]],
             "state_panels_separate": resolution == "quarter", "units": "kW" if resolution == "quarter" else "kWh/Tag"}
    if len({tuple(x) for x in audit["xlim"]}) != 1 or len({tuple(x) for x in audit["ylim"]}) != 1:
        raise ValueError("Kumulative Ansicht hat ungleiche Achsen")
    save(fig, path)
    write_json(path.with_suffix(".axes.json"), audit)


def mean_load_shapes(table, path):
    seasons = ["Winter", "Frühling", "Sommer", "Herbst"]
    types = list(table.index.get_level_values("day_type").unique())
    fig, axes = plt.subplots(4, len(types), figsize=(13, 10), sharex=True, sharey=True, squeeze=False, constrained_layout=True)
    for i, season_name in enumerate(seasons):
        for j, day_type in enumerate(types):
            ax = axes[i, j]
            subset = table.loc[(season_name, day_type)]
            for key, label, color in [("household_kwh", "WPuQ", "#213f64"), ("h25_kwh", "H25", "#bd423c"), ("h0_kwh", "H0", "#db9b00")]:
                ax.plot(subset.index/4, subset[key], label=label, color=color)
            ax.set_title(f"{season_name} · {day_type}", fontsize=9)
            ax.set(xlim=(0, 24), xticks=[0, 6, 12, 18, 24])
            if j == 0: ax.set_ylabel("Mittlere Leistung kW")
            if i == 3: ax.set_xlabel("Ortszeit Stunde")
    axes[0, 0].legend(ncol=3, fontsize=7)
    fig.suptitle("AP3 · mittlere Viertelstunden-Tagesgänge nach Saison und Tagtyp · 2025")
    save(fig, path)


def monthly_pv(table, path):
    fig, ax = plt.subplots(figsize=(11, 4), constrained_layout=True)
    x = np.arange(len(table))
    ax.bar(x-.18, table.pv_kwh_kwp, width=.36, color=COLORS["pv"], label="DWD-Modell")
    ax.bar(x+.18, table.pvgis_kwh_kwp, width=.36, color=COLORS["load"], label="PVGIS")
    ax.set(xticks=x, xticklabels=[f"{m:02d}" for m in table.index], ylabel="Monatsenergie kWh bei 1 kWp", xlabel="Monat 2025",
           title="PV-Modellvergleich · 1 kWp, 35°, Süd · Jahresdifferenz −7,02 %" if abs(table.pv_kwh_kwp.sum()/table.pvgis_kwh_kwp.sum()-1+.0702)<.0001 else "PV-Modellvergleich · 1 kWp, 35°, Süd")
    ax.legend()
    save(fig, path)


def pv_size_plot(variants, path):
    fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True, sharey=True, constrained_layout=True)
    ymax = max(max(d.grid_import_kwh.max(), d.pv_kwh.max(), d.load_kwh.max()) for d in variants.values())*1.08
    for ax, (kwp, d) in zip(axes, variants.items()):
        for k in ("load", "pv", "grid_import", "grid_export"):
            label, color, style = FLOW_STYLES[k]
            ax.plot(d.index, d[k+"_kwh"], color=color, label=label, lw=1)
        ax.set(title=f"Haushalt + {kwp:g} kWp · ohne Batterie/weitere Verbraucher", ylabel="kWh/Tag", ylim=(0,ymax))
    axes[0].legend(ncol=4)
    fig.suptitle("PV-Größenvergleich · identische Haushaltslast 2025 · 0,8 kWp als Modellvariante")
    save(fig, path)
