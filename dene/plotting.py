"""Grafiken als SVG und PNG (300 dpi); Zeitachsen in Ortszeit Europe/Berlin."""
import os
import tempfile
os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "dene-matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", os.path.join(tempfile.gettempdir(), "dene-cache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
from .importer import TZ, DT
from .simulation import STAGES
from .views import STAGE_LABELS, local_period, select_period, daily_view

COLORS = {"load":"#213f64", "pv":"#db9b00", "grid_import":"#bd423c", "grid_export":"#30886c"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                    "axes.grid": True, "grid.alpha": .2, "svg.fonttype": "none"})


SOMMERTAG = "2025-07-22"


def save(fig, path):
    """Grafik als SVG und PNG mit 300 dpi speichern."""
    path.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("svg", "png"):
        fig.savefig(path.with_suffix("."+suffix), dpi=300, bbox_inches="tight")
    plt.close(fig)


# Gleiche Farben und Linien in allen Stufenansichten.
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


def ap3_jahr(daily, path):
    """AP3: Tagesenergie von WPuQ, H25 und H0 über das Jahr."""
    fig, ax = plt.subplots(figsize=(12, 4), constrained_layout=True)
    for key, label in [("household_kwh", "WPuQ"), ("h25_kwh", "H25"), ("h0_kwh", "H0")]:
        ax.plot(daily.index, daily[key], label=label, lw=1)
    ax.set(title="AP3 Haushaltslast · 365 Tageswerte 2025", ylabel="kWh/Tag")
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
    ax.legend(ncol=3)
    save(fig, path)


def grafiken(results, daily, folder, capacity_kwh):
    """Die drei Abgabegrafiken: ap3_jahr, ap4_jahr, ap4_sommertag."""
    ap3_jahr(daily, folder/"ap3_jahr")
    fig, _ = cumulative_figure(results, None, "daily", capacity_kwh)
    save(fig, folder/"ap4_jahr")
    fig, _ = cumulative_figure(results, local_period(SOMMERTAG, SOMMERTAG), "quarter", capacity_kwh)
    save(fig, folder/"ap4_sommertag")


def ansicht(results, von, bis, path, capacity_kwh):
    """Sechs Stufen für einen frei wählbaren Zeitraum; bis 14 Tage in Viertelstunden."""
    period = local_period(von, bis)
    resolution = "quarter" if period[1]-period[0] <= pd.Timedelta(days=14) else "daily"
    title = f"Kumulative Stufen · {von} bis {bis} · " + ("Viertelstunden" if resolution == "quarter" else "Tageswerte")
    fig, _ = cumulative_figure(results, period, resolution, capacity_kwh, title)
    save(fig, path)
