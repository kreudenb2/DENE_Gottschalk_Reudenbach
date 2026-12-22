"""AP3/AP4-Kennzahlen und strukturierte Referenzvergleiche."""
import numpy as np
import pandas as pd
from .importer import DT, TZ


def season(months):
    return pd.Series(months).map({12:"Winter",1:"Winter",2:"Winter",3:"Frühling",4:"Frühling",5:"Frühling",6:"Sommer",7:"Sommer",8:"Sommer",9:"Herbst",10:"Herbst",11:"Herbst"}).to_numpy()


def load_comparisons(q, daily):
    profiles = ["household_kwh", "h25_kwh", "h0_kwh"]
    months = daily[profiles].groupby(daily.index.month).sum()
    shares = months / months.sum() * 100
    table = months.add_suffix("_sum").join(shares.add_suffix("_share_pct"))
    rows = []
    for key in profiles[1:]:
        table[key+"_deviation_pp"] = shares[key]-shares.household_kwh
        rows.append({"comparison": key+" daily_MAE_kwh", "source": "Tagesaggregation der Mappe", "result": float((daily[key]-daily.household_kwh).abs().mean()),
                     "reference": 0, "deviation": None, "interpretation": "Formvergleich: einzelner Messhaushalt gegenüber geglättetem Gruppenprofil; Jahresenergie vorgegeben."})
        for month in table.index:
            rows.append({"comparison": f"{key} Monatsanteil {month:02d}", "source": "Mappe / lokale Monate",
                         "result": shares.loc[month,key], "reference": shares.loc[month,"household_kwh"],
                         "deviation": table.loc[month,key+"_deviation_pp"], "interpretation": "Prozentpunkte, Vergleich minus WPuQ."})
    seasonal = daily[profiles].assign(season=season(daily.index.month), day_type=daily.day_type).groupby(["season","day_type"]).mean()
    hourly = q[profiles].div(DT).assign(season=season(q.local_time.dt.month), day_type=q.day_type,
                                      slot=q.local_time.dt.hour*4+q.local_time.dt.minute//15).groupby(["season","day_type","slot"]).mean()
    peaks = []
    for k in profiles:
        when = q[k].idxmax()
        peaks.append({"profile": k, "peak_kw": q.loc[when,k]/DT, "utc": when, "local_time": when.tz_convert(TZ),
                      "mean_kw": q[k].mean()/DT, "p99_kw": q[k].quantile(.99)/DT})
    return {"load_monthly": table, "load_season_daytype_mean_kwh_day": seasonal,
            "load_daily_shape_mean_kw": hourly, "load_peaks": pd.DataFrame(peaks)}, rows


def pv_comparison(daily, source):
    d = daily[["pv_kwh_kwp","pv_replaced_intervals","pvgis_replaced_intervals"]].join(source[["pvgis_kwh_kwp"]])
    d["deviation_kwh_kwp"] = d.pv_kwh_kwp-d.pvgis_kwh_kwp
    monthly = d[["pv_kwh_kwp","pvgis_kwh_kwp","deviation_kwh_kwp"]].groupby(d.index.month).sum()
    monthly["deviation_pct"] = monthly.deviation_kwh_kwp/monthly.pvgis_kwh_kwp*100
    # Ten largest absolute daily differences; inclusion of replacements is explicit.
    unusual = d.loc[d.deviation_kwh_kwp.abs().nlargest(10).index].sort_index()
    rows = [{"comparison": "PV Jahresertrag bei 1 kWp", "source": "DWD-Modell / PVGIS-Stundenreferenz der Mappe",
             "result": d.pv_kwh_kwp.sum(), "reference": d.pvgis_kwh_kwp.sum(), "deviation": d.deviation_kwh_kwp.sum(),
             "interpretation": "kWh/kWp; identische 35°/Südausrichtung. Zwei Modellketten, keine unabhängige Anlagenmessung."}]
    for month, row in monthly.iterrows():
        rows.append({"comparison": f"PV Monatsenergie {month:02d}", "source": "DWD / PVGIS, 1 kWp, 35°, Süd",
                     "result": row.pv_kwh_kwp, "reference": row.pvgis_kwh_kwp, "deviation": row.deviation_kwh_kwp,
                     "interpretation": "kWh/kWp; Wetterdatenbasis, Umrechnung und zeitliche Auflösung unterscheiden sich."})
    return {"pv_daily": d, "pv_monthly": monthly, "pv_unusual_days": unusual}, rows


def grid_comparison(q, source, share_key):
    total = q.grid_import_kwh.sum()
    if total <= 0:
        return pd.DataFrame(), [{"comparison": share_key, "source": "BDEW / Modell", "result": None,
            "reference": 1, "deviation": None, "interpretation": "Kein Netzbezug: Normierung mathematisch nicht definiert."}]
    normalized = q.grid_import_kwh/total
    comp = pd.DataFrame({"model_share": normalized, "reference_share": source[share_key], "date": q.date})
    monthly = comp.groupby(q.local_time.dt.month)[["model_share","reference_share"]].sum()*100
    monthly["deviation_pp"] = monthly.model_share-monthly.reference_share
    daily = comp.groupby("date")[["model_share","reference_share"]].sum()
    rows = [{"comparison": share_key+" Viertelstunden-MAE Anteil/a", "source": "Normierter Modellnetzbezug / BDEW",
             "result": float((normalized-source[share_key]).abs().mean()), "reference": 0, "deviation": None,
             "interpretation": "PV-Fall bzw. PV+Batterie vor WP/EV; Gruppenprofil mit unbekanntem Anlagenmix ist kein Sollprofil des Einzelhauses."},
            {"comparison": share_key+" Tages-MAE Anteil/a", "source": "Normierter Modellnetzbezug / BDEW",
             "result": float((daily.model_share-daily.reference_share).abs().mean()), "reference": 0,
             "deviation": None, "interpretation": "Vergleich der Form, nicht der absoluten Jahresenergie."}]
    for month, row in monthly.iterrows():
        rows.append({"comparison": f"{share_key} Monatsanteil {month:02d}", "source": "Modell / BDEW",
                     "result": row.model_share, "reference": row.reference_share, "deviation": row.deviation_pp,
                     "interpretation": "Prozentpunkte; Einzelfall gegenüber repräsentativer Gruppe."})
    return monthly, rows


def metrics(q):
    keys = [k for k in q if k.endswith("_kwh") and not any(x in k for x in ("begin", "end"))]
    m = {k: float(q[k].sum()) for k in keys}
    for k in ("load_kw", "grid_import_kw", "pv_kw", "grid_export_kw"):
        when = q[k].idxmax()
        m[k+"_max"] = float(q.loc[when,k])
        m[k+"_max_local"] = when.tz_convert(TZ).isoformat()
        m[k+"_max_utc"] = when.isoformat()
    for k in ("battery",):
        m[k+"_initial_kwh"] = float(q[k+"_begin_kwh"].iloc[0])
        m[k+"_final_kwh"] = float(q[k+"_end_kwh"].iloc[-1])
        m[k+"_change_kwh"] = m[k+"_final_kwh"]-m[k+"_initial_kwh"]
    m["self_consumption_ratio"] = (m["pv_kwh"]-m["grid_export_kwh"])/m["pv_kwh"] if m["pv_kwh"] else None
    m["self_sufficiency_ratio"] = 1-m["grid_import_kwh"]/m["load_kwh"] if m["load_kwh"] else None
    m["useful_pv_ratio"] = (m["pv_direct_kwh"]+m["battery_discharge_kwh"])/m["pv_kwh"] if m["pv_kwh"] else None
    m["jaz_hp"] = m["hp_heat_kwh"]/m["hp_kwh"] if m["hp_kwh"] else None
    heating_e = m["hp_kwh"]+m["rod_kwh"]
    m["jaz_generator_including_rod"] = (m["hp_heat_kwh"]+m["rod_heat_kwh"])/heating_e if heating_e else None
    m["heat_use_efficiency"] = m["space_heat_kwh"]/heating_e if heating_e else None
    return m


def metric_deltas(all_metrics):
    table = pd.DataFrame.from_dict(all_metrics, orient="index")
    numeric = table.select_dtypes(include="number")
    previous = numeric.diff().add_suffix("_delta_previous")
    baseline = numeric.subtract(numeric.iloc[0]).add_suffix("_delta_baseline")
    return table.join(previous).join(baseline)
