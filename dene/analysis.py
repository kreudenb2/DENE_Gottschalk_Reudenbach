"""AP3/AP4-Kennzahlen und Vergleiche mit Referenzprofilen.

Platz im Ablauf: in jahr nach der Datenprüfung (AP3) und nach simulate() (AP4); die Tabellen schreibt
reporting.py. Wichtigste Funktionen: profilvergleich(), pv_comparison(), netzprofilvergleich(), metrics().
"""
import pandas as pd
from .importer import DT, TZ

PROFILE = {"household_kwh": "WPuQ", "h25_kwh": "H25", "h0_kwh": "H0"}
SAISON = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Frühling", 4: "Frühling", 5: "Frühling",
          6: "Sommer", 7: "Sommer", 8: "Sommer", 9: "Herbst", 10: "Herbst", 11: "Herbst"}


def profilvergleich(q, daily):
    """AP3: WPuQ, H25 und H0 als eine Tabelle (Zeilen Kennzahl, Spalten Profil)."""
    rows = {}
    rows["Jahresenergie [kWh]"] = {k: q[k].sum() for k in PROFILE}
    rows["Tages-MAE gegenüber WPuQ [kWh/Tag]"] = {k: (daily[k]-daily.household_kwh).abs().mean() for k in PROFILE}
    rows["Mittlere Leistung [kW]"] = {k: q[k].mean()/DT for k in PROFILE}
    rows["99-%-Quantil Leistung [kW]"] = {k: q[k].quantile(.99)/DT for k in PROFILE}
    rows["Spitzenleistung [kW]"] = {k: q[k].max()/DT for k in PROFILE}
    rows["Zeitpunkt der Spitze (Ortszeit)"] = {k: q[k].idxmax().tz_convert(TZ).isoformat() for k in PROFILE}
    months = daily[list(PROFILE)].groupby(daily.index.month).sum()
    shares = months/months.sum()*100
    for month, row in shares.iterrows():
        rows[f"Monatsanteil {month:02d} [%]"] = row.to_dict()
    rows = {k: {p: round(v, 4) if isinstance(v, float) else v for p, v in r.items()} for k, r in rows.items()}
    table = pd.DataFrame.from_dict(rows, orient="index").rename(columns=PROFILE)
    table.index.name = "Kennzahl"
    return table


def pv_comparison(daily, source):
    """PV-Modell der Mappe gegen PVGIS je 1 kWp: Monate und zehn auffälligste Tage."""
    d = daily[["pv_kwh_kwp", "pv_replaced_intervals", "pvgis_replaced_intervals"]].join(source[["pvgis_kwh_kwp"]])
    d["deviation_kwh_kwp"] = d.pv_kwh_kwp-d.pvgis_kwh_kwp
    monthly = d[["pv_kwh_kwp", "pvgis_kwh_kwp", "deviation_kwh_kwp"]].groupby(d.index.month).sum()
    monthly["deviation_pct"] = monthly.deviation_kwh_kwp/monthly.pvgis_kwh_kwp*100
    unusual = d.loc[d.deviation_kwh_kwp.abs().nlargest(10).index].sort_index()
    return monthly, unusual


def netzprofilvergleich(results, source):
    """AP4: normierter Netzbezug der PV- und Batteriestufe gegen BDEW P25 bzw. S25."""
    kennzahlen, monate, saisons = [], {}, []
    for stage, key in [("AP4_1_pv", "p25_share"), ("AP4_2_batterie", "s25_share")]:
        q = results[stage]
        total = q.grid_import_kwh.sum()
        if total <= 0:
            continue
        model = q.grid_import_kwh/total
        comp = pd.DataFrame({"model": model, "reference": source[key], "date": q.date,
                             "month": q.local_time.dt.month, "season": q.local_time.dt.month.map(SAISON)})
        daily = comp.groupby("date")[["model", "reference"]].sum()
        kennzahlen.append({"Profil": key[:3].upper(), "Viertelstunden-MAE [% des Jahres]": (model-source[key]).abs().mean()*100,
                           "Tages-MAE [% des Jahres]": (daily.model-daily.reference).abs().mean()*100})
        m = comp.groupby("month")[["model", "reference"]].sum()*100
        monate[key[:3].upper()+" Modell [%]"] = m.model
        monate[key[:3].upper()+" BDEW [%]"] = m.reference
        s = comp.groupby("season")[["model", "reference"]].sum()*100
        for name, row in s.iterrows():
            saisons.append({"Profil": key[:3].upper(), "Saison": name, "Modell [%]": row.model,
                            "BDEW [%]": row.reference, "Abweichung [pp]": row.model-row.reference})
    monate = pd.DataFrame(monate)
    monate.index.name = "Monat"
    return pd.DataFrame(kennzahlen), monate.reset_index(), pd.DataFrame(saisons)


def metrics(q):
    """Jahreskennzahlen einer Stufe: Energiesummen [kWh], Spitzen [kW] mit Zeitpunkt, Batterie, Quoten.

    Autarkie = 1 - Netzbezug / Last; Eigenverbrauch = (PV - Einspeisung) / PV; JAZ = WP-Wärme / WP-Strom.
    """
    keys = [k for k in q if k.endswith("_kwh") and not any(x in k for x in ("begin", "end"))]
    m = {k: float(q[k].sum()) for k in keys}
    for k in ("load_kw", "grid_import_kw", "pv_kw", "grid_export_kw"):
        when = q[k].idxmax()
        m[k+"_max"] = float(q.loc[when, k])
        m[k+"_max_local"] = when.tz_convert(TZ).isoformat()
        m[k+"_max_utc"] = when.isoformat()
    m["battery_initial_kwh"] = float(q["battery_begin_kwh"].iloc[0])
    m["battery_final_kwh"] = float(q["battery_end_kwh"].iloc[-1])
    m["battery_change_kwh"] = m["battery_final_kwh"]-m["battery_initial_kwh"]
    m["self_consumption_ratio"] = (m["pv_kwh"]-m["grid_export_kwh"])/m["pv_kwh"] if m["pv_kwh"] else None
    m["self_sufficiency_ratio"] = 1-m["grid_import_kwh"]/m["load_kwh"] if m["load_kwh"] else None
    m["useful_pv_ratio"] = (m["pv_direct_kwh"]+m["battery_discharge_kwh"])/m["pv_kwh"] if m["pv_kwh"] else None
    m["jaz_hp"] = m["hp_heat_kwh"]/m["hp_kwh"] if m["hp_kwh"] else None
    heating_e = m["hp_kwh"]+m["rod_kwh"]
    m["jaz_generator_including_rod"] = (m["hp_heat_kwh"]+m["rod_heat_kwh"])/heating_e if heating_e else None
    m["heat_use_efficiency"] = m["space_heat_kwh"]/heating_e if heating_e else None
    return m
