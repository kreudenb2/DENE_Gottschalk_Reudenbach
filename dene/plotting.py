"""Grafiken als SVG und PNG (300 dpi); Zeitachsen in Ortszeit Europe/Berlin.

Platz im Ablauf: am Ende von jahr, ap5, ap6 und ap7 sowie für das Wochenbild im Dashboard (ap5_woche()).
Liest nur fertige Ergebnisreihen, rechnet nichts am Modell. Wordgrafiken sind 16 cm breit, Schrift 9 pt.
Wichtigste Funktionen: cumulative_figure(), ap4_kompakt(), ap5_woche(), ap6_jahreskosten(), ap7_sensitivitaet().
"""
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
AP4_GRAU, AP5_BLAU, TEXT = "#9a9a9a", "#1f5fa8", "#333333"
# Bestandteile der Kosten: feste Reihenfolge, benachbarte Farben bei Farbfehlsichtigkeit unterscheidbar.
KOSTEN_FARBEN = {"Energie": "#257de0", "Netzentgelt": "#f47230", "Abgaben und Vertrieb": "#00b894", "Grundpreis": "#f2a600",
                 "Umsatzsteuer": "#ee7fac", "Einspeisevergütung": "#008a17"}
PREISTAG = "2025-12-03"
WOCHENTAG = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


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
            # Netzbezug bleibt sichtbar, auch wenn er genau der Bruttolast entspricht
            width = 1.65 if k == "grid_import" else .85
            z = 5 if k == "grid_import" else 2
            if detail:
                # Ende des letzten Intervalls mitzeichnen, damit es seine volle Breite behält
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
    # Eine gemeinsame Legende, weil Farben und Linien in allen sechs Feldern dasselbe bedeuten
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
    """Die Abgabegrafiken aus dem Jahreslauf: ap3_jahr, ap4_jahr, ap4_sommertag, ap4_kompakt."""
    ap3_jahr(daily, folder/"ap3_jahr")
    fig, _ = cumulative_figure(results, None, "daily", capacity_kwh)
    save(fig, folder/"ap4_jahr")
    fig, _ = cumulative_figure(results, local_period(SOMMERTAG, SOMMERTAG), "quarter", capacity_kwh)
    save(fig, folder/"ap4_sommertag")
    ap4_kompakt(results, folder/"ap4_kompakt")


def komma(x, stellen=None):
    """Zahl als Text mit Dezimalkomma."""
    return (f"{x:g}" if stellen is None else f"{x:.{stellen}f}").replace(".", ",").replace("-", "\u2212")


def wordgrafik(zeilen, spalten, hoehe_cm, **kwargs):
    """Leere Grafik für Word: genau 16 cm breit, Schrift 9 pt, Dezimalkomma.

    save() schneidet auf den Inhalt zu; der unsichtbare Rahmen hält die Breite fest.
    """
    breite, hoehe, rand = 16/2.54, hoehe_cm/2.54, .1
    fig, axes = plt.subplots(zeilen, spalten, figsize=(breite, hoehe), layout="constrained", facecolor="white", **kwargs)
    innen = (rand/breite, rand/hoehe, 1-2*rand/breite, 1-2*rand/hoehe)
    fig.get_layout_engine().set(rect=innen, w_pad=.04, h_pad=.03, hspace=.03, wspace=.03)
    fig.add_artist(plt.Rectangle(innen[:2], *innen[2:], fill=False, lw=0))
    for ax in np.ravel(axes):
        ax.yaxis.set_major_formatter(lambda x, _: komma(x))
        ax.set_axisbelow(True)
    return fig, axes


def stufen(ax, q, werte, **kwargs):
    """Viertelstundenwerte als Treppe einschließlich Ende des letzten Intervalls."""
    x = q.index.tz_convert(TZ)
    x = x.append(pd.DatetimeIndex([x[-1]+pd.Timedelta(minutes=15)]))
    y = np.append(np.asarray(werte, dtype=float), np.asarray(werte, dtype=float)[-1])
    if kwargs.pop("flaeche", False):
        return ax.fill_between(x, y, step="post", lw=0, **kwargs)
    return ax.step(x, y, where="post", **kwargs)[0]


def ap5_woche(ap4, ap5, path, capacity_kwh, neu_name="AP5 (alle Maßnahmen)", preis=None, preis_name="Preis\n(ct/kWh)",
              hoehe_cm=13.8, grenze_kw=None):
    """AP4 gegen AP5 (oder AP7): Netzbezug, EV-Leistung, Batterieinhalt und Preis untereinander.

    preis: Reihe in ct/kWh, ohne Angabe der Day-Ahead-Preis; grenze_kw: gestrichelte Netzgrenze.
    """
    preis = ap4.spot_eur_mwh/10 if preis is None else preis
    fig, axes = wordgrafik(4, 1, hoehe_cm, sharex=True, height_ratios=[1.35, 1, 1, 1])
    felder = [("Netzbezug\n(kW)", "grid_import_kwh", 1/DT), ("EV-Ladung\n(kW)", "ev_kwh", 1/DT),
              ("Batterie\n(kWh)", "battery_end_kwh", 1)]
    for ax, (name, spalte, faktor) in zip(axes, felder):
        alt = stufen(ax, ap4, ap4[spalte]*faktor, flaeche=True, color=AP4_GRAU, alpha=.75)
        neu = stufen(ax, ap5, ap5[spalte]*faktor, color=AP5_BLAU, lw=1.1)
        ax.set_ylabel(name)
        ax.set_ylim(0, max(1, ap4[spalte].max()*faktor, ap5[spalte].max()*faktor)*1.08)
    axes[2].set_ylim(0, capacity_kwh*1.08)
    if grenze_kw is not None:
        axes[0].axhline(grenze_kw, color=AP5_BLAU, lw=.8, ls="--")
        axes[0].annotate(f"Netzgrenze {komma(grenze_kw)} kW", (1, grenze_kw), xycoords=("axes fraction", "data"),
                         xytext=(-2, 2), textcoords="offset points", ha="right", va="bottom", color=AP5_BLAU)
    stufen(axes[3], ap4, preis, color=TEXT, lw=1.1)
    axes[3].set_ylabel(preis_name)
    axes[3].set_ylim(min(0, np.min(preis)), None)
    zone, x = ZoneInfo(TZ), ap4.index.tz_convert(TZ)
    axes[3].set_xlim(x[0], x[-1]+pd.Timedelta(minutes=15))
    axes[3].xaxis.set_major_locator(mdates.DayLocator(tz=zone, interval=1 if len(x) <= 800 else 2))
    axes[3].xaxis.set_major_formatter(lambda t, _: f"{WOCHENTAG[mdates.num2date(t, zone).weekday()]} {mdates.num2date(t, zone):%d.%m.}")
    fig.align_ylabels(axes)
    fig.legend([alt, neu], ["AP4 (ohne Flexibilität)", neu_name], loc="outside upper center", ncol=2, frameon=False)
    save(fig, path)


def ap7_sensitivitaet(tabelle, path):
    """Je Fall Kosten der Referenz und der Optimierung als waagerechte Balken, Einsparung als Zahl; nach Gruppe."""
    gruppen = list(dict.fromkeys(tabelle.Gruppe))
    fig, axes = wordgrafik(len(gruppen), 1, 11, sharex=True, height_ratios=[(tabelle.Gruppe == g).sum() for g in gruppen])
    rechts = tabelle[["Referenz [EUR]", "Optimiert [EUR]"]].max().max()
    for ax, gruppe in zip(axes, gruppen):
        t = tabelle[tabelle.Gruppe == gruppe]
        y = np.arange(len(t))
        ref = ax.barh(y-.19, t["Referenz [EUR]"], height=.36, color=AP4_GRAU, label="Referenz (AP4, Stufe 5)")
        opt = ax.barh(y+.19, t["Optimiert [EUR]"], height=.36, color=AP5_BLAU, label="AP7 optimiert")
        for i, (a, b) in enumerate(zip(t["Referenz [EUR]"], t["Optimiert [EUR]"])):
            ax.text(max(a, b)+rechts*.015, i, komma(a-b, 0), va="center", color=TEXT)
        ax.set_yticks(y, t.Fall)
        ax.set_ylim(len(t)-.45, -.55)
        ax.set_ylabel(gruppe)
        ax.grid(False, axis="y")
    axes[-1].set_xlim(0, rechts*1.13)
    axes[-1].set_xlabel("Kosten (Euro/Jahr); Zahl: Einsparung durch AP7 (Euro/Jahr)")
    axes[-1].xaxis.set_major_formatter(lambda x, _: komma(x))
    fig.align_ylabels(axes)
    fig.legend(handles=[ref, opt], loc="outside upper center", ncol=2, frameon=False)
    save(fig, path)


def ap5_vergleich(tabellen, path):
    """Netzbezug und Kosten je Maßnahme; Spalten Sommer und Winter mit eigener Skala."""
    fig, axes = wordgrafik(2, 2, 11, sharey=True)
    for spalte, (woche, t) in enumerate(tabellen.items()):
        for ax, (groesse, name, stellen) in zip(axes[:, spalte], [("Netzbezug [kWh]", "Netzbezug (kWh)", 1), ("Kosten [EUR]", "Kosten (Euro)", 2)]):
            werte = t[groesse]
            ax.barh(range(len(t)), werte, height=.62, color=[AP4_GRAU]+[AP5_BLAU]*(len(t)-1))
            for i, wert in enumerate(werte):
                ax.text(wert+werte.max()*.02, i, komma(wert, stellen), va="center", color=TEXT)
            ax.set_xlim(0, werte.max()*1.24)
            ax.set_yticks(range(len(t)), t.index)
            ax.set_xlabel(f"{name}, {woche}")
            ax.xaxis.set_major_locator(plt.MaxNLocator(4))
            ax.xaxis.set_major_formatter(lambda x, _: komma(x))
            ax.grid(False)
    axes[0, 0].invert_yaxis()
    save(fig, path)


def ap4_kompakt(results, path, tag=SOMMERTAG):
    """AP4 an einem Tag: je Stufe nur Netzbezug und PV, sechs Felder mit gleicher Skala."""
    fig, axes = wordgrafik(2, 3, 8.8, sharex=True, sharey=True)
    namen = ["0 Haushalt", "1 + PV", "2 + Batterie", "3 + Wärmepumpe", "4 + Elektrofahrzeug", "5 + Heizstab"]
    for ax, name, stage in zip(axes.flat, namen, STAGES):
        q = select_period(results[stage], local_period(tag, tag))
        pv = stufen(ax, q, q.pv_kwh/DT, flaeche=True, color=COLORS["pv"], alpha=.45)
        netz = stufen(ax, q, q.grid_import_kwh/DT, color=COLORS["grid_import"], lw=1.3)
        ax.set_title(name, loc="left", fontsize=9, pad=3)
        ax.set_xlim(q.index[0], q.index[-1]+pd.Timedelta(minutes=15))
        ax.xaxis.set_major_locator(mdates.HourLocator(byhour=[0, 6, 12, 18], tz=ZoneInfo(TZ)))
        ende = mdates.date2num(q.index[-1]+pd.Timedelta(minutes=15))
        ax.xaxis.set_major_formatter(lambda t, _, ende=ende: "24" if abs(t-ende) < .01 else str(mdates.num2date(t, ZoneInfo(TZ)).hour))
    axes[0, 0].set_ylim(0, None)
    for ax in axes[:, 0]: ax.set_ylabel("Leistung (kW)")
    for ax in axes[1]: ax.set_xlabel("Uhrzeit")
    fig.legend([netz, pv], ["Netzbezug", "PV-Erzeugung"], loc="outside upper center", ncol=2, frameon=False)
    save(fig, path)


def ap6_jahreskosten(tabelle, path):
    """Jahreskosten der sechs Stufen: Bestandteile gestapelt, Vergütung negativ, Summe als Punkt."""
    fig, ax = wordgrafik(1, 1, 7.8)
    unten = np.zeros(len(tabelle))
    for name, farbe in KOSTEN_FARBEN.items():
        werte = tabelle[next(k for k in tabelle if k.startswith(name))].to_numpy()
        verguetung = name == "Einspeisevergütung"
        ax.bar(range(len(tabelle)), werte, bottom=0 if verguetung else unten, width=.46, color=farbe, ec="white", lw=.8, label=name)
        unten += 0 if verguetung else werte
    summe = tabelle["Kosten [EUR]"].to_numpy()
    ax.axhline(0, color=TEXT, lw=.8)
    ax.plot(range(len(tabelle)), summe, "o", ms=6, color=TEXT, mec="white", mew=1, label="Gesamtkosten")
    for i, wert in enumerate(summe):
        ax.annotate(komma(wert, 0), (i, wert), xytext=(18, 0), textcoords="offset points", va="center",
                    color=TEXT, bbox={"fc": "white", "ec": "none", "pad": .6})
    ax.set_xticks(range(len(tabelle)), ["Haushalt", "+ PV", "+ Batterie", "+ Wärme-\npumpe", "+ Elektro-\nfahrzeug", "+ Heizstab"])
    ax.set_xlim(-.45, len(tabelle)-.3)
    ax.grid(False, axis="x")
    ax.set_ylabel("Kosten (Euro/Jahr)")
    punkt, *balken = ax.get_legend_handles_labels()[0]
    fig.legend(handles=[*balken, punkt], loc="outside upper center", ncol=4, frameon=False, handlelength=1.3, handletextpad=.5, columnspacing=1.2)
    save(fig, path)


def ap6_preisverlauf(q, preise, path, tag=PREISTAG):
    """Ein Tag: Bezugspreis netto aus drei Bestandteilen, darunter der Netzbezug."""
    q = select_period(q, local_period(tag, tag))
    p = preise.loc[q.index]
    fig, axes = wordgrafik(2, 1, 7.8, sharex=True, height_ratios=[1.6, 1])
    summe = p[["energie", "netzentgelt", "abgaben"]].cumsum(axis=1)
    flaechen = []
    for name, spalte in reversed(list(zip(KOSTEN_FARBEN, summe))):     # höchste Summe zuerst, der Rest liegt darüber
        flaechen.insert(0, stufen(axes[0], q, summe[spalte], flaeche=True, color=KOSTEN_FARBEN[name], label=name))
        stufen(axes[0], q, summe[spalte], color="white", lw=.8)
    stufen(axes[1], q, q.grid_import_kwh/DT, flaeche=True, color=COLORS["grid_import"])
    axes[0].set_ylabel("Bezugspreis\n(ct/kWh, netto)")
    axes[1].set_ylabel("Netzbezug\n(kW)")
    axes[1].set_xlabel("Uhrzeit")
    for ax in axes: ax.set_ylim(0, None)
    stunden = pd.date_range(q.index[0], periods=9, freq="3h")
    axes[1].set_xlim(stunden[0], stunden[-1])
    axes[1].set_xticks(stunden, [str(3*i) for i in range(9)])
    fig.align_ylabels(axes)
    fig.legend(handles=flaechen, loc="outside upper center", ncol=3, frameon=False)
    save(fig, path)


def ansicht(results, von, bis, path, capacity_kwh):
    """Sechs Stufen für einen frei wählbaren Zeitraum; bis 14 Tage in Viertelstunden."""
    period = local_period(von, bis)
    resolution = "quarter" if period[1]-period[0] <= pd.Timedelta(days=14) else "daily"
    title = f"Kumulative Stufen · {von} bis {bis} · " + ("Viertelstunden" if resolution == "quarter" else "Tageswerte")
    fig, _ = cumulative_figure(results, period, resolution, capacity_kwh, title)
    save(fig, path)
