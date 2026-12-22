"""AP7: lineare Optimierung (LP) mit rollierendem Horizont, gelöst mit scipy.optimize.linprog (HiGHS).

Je Viertelstunde in kWh: Netzbezug, Einspeisung, Batterieladung und -entladung, EV-Ladung, WP-Strom
und die Endstände von Batterie, EV und Raumtemperatur über 20 °C. Ziel: Bezug mal Bezugspreis brutto
minus Einspeisung mal Vergütung. Geplant wird zu Beginn bis Mitternacht, danach täglich um 13:00 Uhr
bis zum Ende des Folgetags; umgesetzt wird bis 13:00 Uhr des Folgetags. Jeder umgesetzte Abschnitt
läuft durch simulate(); bewertet wird mit kosten() aus AP6.
"""
import copy
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import linprog
from .importer import DT
from .kosten import bezugspreis, kosten, KOSTEN
from .flexibilitaet import STUFE, PREISE_AB_H, _ev_grundlage
from .simulation import simulate
from .validation import validate_scenario
from .config import pruefe_netzgrenze

VARIABLEN = ("bezug", "einspeisung", "laden", "entladen", "ev", "wp", "batterie", "ev_stand", "raum")
SPERRE_ABSTAND = 1e-7       # kWh unter dem geplanten Batterie-Endstand
ZUSCHLAG = 1e-6             # EUR/kWh: Entladung, Ladung steigt im Horizont von 0 bis hierher
MINDESTABSTAND_CT = 0.01    # Planungspreis für Bezug mindestens Vergütung plus diesen Wert
GENAUIGKEIT = {"primal_feasibility_tolerance": 1e-10, "dual_feasibility_tolerance": 1e-10}


def ohne_heizstab(config):
    """Kopie der Konfiguration mit ausgeschaltetem Heizstab."""
    c = copy.deepcopy(config)
    c["rod"]["enabled"] = False
    return c


def grundlage(q, heat, ev, h_kw_k, config, tarif=None, modul=None, pv_plan=None):
    """Reihen des Zeitraums als Arrays: Lasten, PV, Wärme, EV-Anwesenheit und Bezugspreis brutto [ct/kWh]."""
    stunde, zuhause, bedarf, _, _ = _ev_grundlage({"q": q, "config": config, "ev": ev})
    pv = (q.pv_kwh_kwp*config["pv"]["kwp"]).to_numpy()
    preis = bezugspreis(q, config, tarif, modul).bezugspreis.to_numpy()*(1+config["tariff"]["vat"])
    return {"q": q, "hh": q.household_kwh.to_numpy(), "pv_plan": pv if pv_plan is None else np.asarray(pv_plan),
            "ref": heat.space_heat_kwh.to_numpy(), "cop": heat.cop_space.to_numpy(), "h_kw_k": h_kw_k,
            "heiztag": (heat.space_heat_kwh.groupby(q.date).transform("sum") > 0).to_numpy(),
            "zuhause": zuhause, "bedarf": bedarf, "preis": preis,
            "werktag_abfahrt": (stunde == config["ev"]["departure_hour"]) & (q.date.dt.dayofweek < 5).to_numpy()}


def abschnitte(q):
    """(Planbeginn, Umsetzung bis, Horizont bis) als Indizes; Schnittpunkte aus der Ortszeit."""
    ort, tage = q.local_time, q.date.to_numpy()
    starts = [0]+[i for i in np.flatnonzero((ort.dt.hour == PREISE_AB_H) & (ort.dt.minute == 0)) if i > 0]
    teile = []
    for k, s in enumerate(starts):
        umsetzen = starts[k+1] if k+1 < len(starts) else len(q)
        tage_voraus = 1 if k > 0 or (ort.iloc[s].hour == PREISE_AB_H and ort.iloc[s].minute == 0) else 0
        horizont = np.searchsorted(tage, tage[s]+np.timedelta64(tage_voraus, "D"), side="right")
        teile.append((s, umsetzen, max(horizont, umsetzen)))
    return teile


def plane(g, a, h, start, config, netzgrenze_kw=None, ev_ende=None):
    """LP für den Horizont a bis h; start: Batterie, EV-Stand und Raum zu Beginn. Ergebnis je Variable."""
    n, s, b, f = h-a, slice(a, h), config["battery"], config["flex"]
    kap, ziel, reserve = f["ev_capacity_kwh"], f["ev_start_share"]*f["ev_capacity_kwh"], f["ev_reserve_share"]*f["ev_capacity_kwh"]
    alpha = 1-g["h_kw_k"]*DT/f["building_kwh_k"]
    eins, null, vorher = sparse.identity(n, format="csr"), sparse.csr_matrix((n, n)), sparse.eye(n, k=-1, format="csr")
    def zeilen(**bloecke):
        return sparse.hstack([bloecke.get(v, null) for v in VARIABLEN]+[sparse.csr_matrix((n, 1))], format="csr")
    erster = np.eye(1, n).ravel()
    gleich = sparse.vstack([
        zeilen(bezug=eins, einspeisung=-eins, entladen=eins, laden=-eins, ev=-eins, wp=-eins),
        zeilen(laden=-b["eta_charge"]*eins, entladen=eins/b["eta_discharge"], batterie=eins-vorher),
        zeilen(ev=-eins, ev_stand=eins-vorher),
        zeilen(wp=-sparse.diags(g["cop"][s]/f["building_kwh_k"]), raum=eins-alpha*vorher)])
    rechts_gleich = np.concatenate([g["hh"][s]-g["pv_plan"][s], erster*start["batterie"],
                                    erster*start["ev_stand"]-g["bedarf"][s], erster*alpha*start["raum"]-g["ref"][s]/f["building_kwh_k"]])
    # EV-Stand zu Beginn einer Viertelstunde nach der Fahrt = ev_stand - ev
    nach_fahrt = zeilen(ev=eins, ev_stand=-eins)
    fahrt, abfahrt = g["bedarf"][s] > 0, g["werktag_abfahrt"][s]
    fehlt = sparse.csr_matrix(([-1.0, -1.0], ([0, 0], [VARIABLEN.index("ev_stand")*n+n-1, len(VARIABLEN)*n])), shape=(1, len(VARIABLEN)*n+1))
    kleiner = sparse.vstack([zeilen(entladen=eins, ev=-eins, wp=-eins), nach_fahrt[fahrt], nach_fahrt[abfahrt], fehlt])
    rechts_kleiner = np.concatenate([g["hh"][s], np.full(fahrt.sum(), -reserve), np.full(abfahrt.sum(), -ziel), [-ziel]])
    oben = {"bezug": np.inf if netzgrenze_kw is None else netzgrenze_kw*DT, "einspeisung": g["pv_plan"][s],
            "laden": b["charge_kw"]*DT, "entladen": b["discharge_kw"]*DT, "ev": np.where(g["zuhause"][s], config["ev"]["charge_kw"]*DT, 0),
            "wp": np.where(g["heiztag"][s], f["preheat_kw"]*DT, 0), "batterie": b["capacity_kwh"], "ev_stand": kap, "raum": f["band_k"]}
    unten = np.zeros(len(VARIABLEN)*n+1)
    hoch = np.concatenate([np.broadcast_to(oben[v], n) for v in VARIABLEN]+[[np.inf]])
    if ev_ende is not None:
        unten[VARIABLEN.index("ev_stand")*n+n-1] = hoch[VARIABLEN.index("ev_stand")*n+n-1] = ev_ende
    verguetung = config["tariff"]["export_ct_kwh"]
    preis = np.maximum(g["preis"][s], verguetung+MINDESTABSTAND_CT)/100
    kosten_je = {"bezug": preis, "einspeisung": np.full(n, -verguetung/100), "laden": np.linspace(0, ZUSCHLAG, n),
                 "entladen": np.full(n, ZUSCHLAG)}
    c = np.concatenate([kosten_je.get(v, np.zeros(n)) for v in VARIABLEN]+[[g["preis"][s].mean()/100]])
    r = linprog(c, A_ub=kleiner, b_ub=rechts_kleiner, A_eq=gleich, b_eq=rechts_gleich,
                bounds=np.column_stack([unten, hoch]), method="highs", options=GENAUIGKEIT)
    if r.status != 0:
        zeit = g["q"].local_time.iloc[a]
        grenze = f" mit Netzgrenze {netzgrenze_kw:g} kW".replace(".", ",") if netzgrenze_kw is not None else ""
        raise ValueError(f"AP7: Plan ab {zeit:%d.%m.%Y %H:%M} ist{grenze} nicht lösbar ({r.message.strip()}); "
                         "größere Netzgrenze wählen oder keine angeben")
    x = np.clip(r.x, unten, hoch)      # Löserrauschen an den Grenzen entfernen
    return {v: x[k*n:(k+1)*n] for k, v in enumerate(VARIABLEN)}


def optimiere(g, config, start, netzgrenze_kw=None, ev_ende=None):
    """Rollierender Horizont: planen, Abschnitt mit simulate() umsetzen, echten Batteriestand übernehmen."""
    pruefe_netzgrenze(netzgrenze_kw)
    cfg, q, teile, stand = ohne_heizstab(config), g["q"], [], dict(start)
    for a, x, h in abschnitte(q):
        p = plane(g, a, h, stand, cfg, netzgrenze_kw, ev_ende if h == len(q) else None)
        k, s = x-a, slice(a, x)
        heat = pd.DataFrame({"space_heat_kwh": p["wp"][:k]*g["cop"][s], "cop_space": g["cop"][s]}, index=q.index[s])
        # Stände aus den umgesetzten Flüssen nachrechnen, damit die Bilanzen exakt schließen
        soc = stand["ev_stand"]+np.concatenate([[0], np.cumsum(p["ev"][:k]-g["bedarf"][s])])
        ev = pd.DataFrame({"ev_kwh": p["ev"][:k], "ev_home": g["zuhause"][s], "ev_demand_kwh": g["bedarf"][s],
                           "ev_soc_begin_kwh": soc[:-1], "ev_soc_end_kwh": soc[1:]}, index=q.index[s])
        last = g["hh"][s]+p["ev"][:k]+p["wp"][:k]
        # Netzladung = geplante Ladung über den geplanten PV-Überschuss hinaus (der Plan entscheidet die Herkunft)
        netz = np.maximum(0, p["laden"][:k]-np.maximum(0, g["pv_plan"][s]-last))
        cfg["battery"]["initial_kwh"] = stand["batterie"]
        r = simulate(q.iloc[s], cfg, STUFE, heat, ev, netz, p["batterie"][:k]-SPERRE_ABSTAND)
        raum = [stand["raum"]]
        for zufuhr, verlust in zip(heat.space_heat_kwh, g["ref"][s]):
            raum.append(raum[-1]*(1-g["h_kw_k"]*DT/cfg["flex"]["building_kwh_k"])+(zufuhr-verlust)/cfg["flex"]["building_kwh_k"])
        raum = np.array(raum)
        r["heat_reference_kwh"], r["heat_extra_loss_kwh"] = g["ref"][s], g["h_kw_k"]*raum[:-1]*DT
        r["room_begin_k"], r["room_end_k"] = raum[:-1], raum[1:]
        teile.append(r)
        stand = {"batterie": float(r.battery_end_kwh.iloc[-1]), "ev_stand": float(soc[-1]), "raum": float(raum[-1])}
    r = pd.concat(teile)
    r.attrs["stage"] = STUFE
    cfg["battery"]["initial_kwh"] = start["batterie"]
    soll = {"ev_kwh": g["bedarf"].sum()+stand["ev_stand"]-start["ev_stand"], "battery_initial_kwh": start["batterie"],
            "ev_soc_begin_kwh": start["ev_stand"], "ev_soc_end_kwh": stand["ev_stand"]}
    pruefung = validate_scenario(r, cfg, soll)
    if pruefung.failed:
        raise ValueError("AP7-Prüfung fehlgeschlagen: "+", ".join(x["check"] for x in pruefung.rows if x["status"] == "error"))
    return r, pruefung


def anfang(config, batterie=0.0):
    """Startwerte: Batterie, EV-Stand mit Start-Ladestand, Raum auf Sollwert."""
    f = config["flex"]
    return {"batterie": batterie, "ev_stand": f["ev_start_share"]*f["ev_capacity_kwh"], "raum": 0.0}


def kennzahlen(r, config, tarif=None, modul=None):
    """Kosten nach Bestandteilen aus kosten() und technische Kennzahlen."""
    k = kosten(r, config, tarif, modul)
    return {**k, "Netzbezug [kWh]": r.grid_import_kwh.sum(), "Einspeisung [kWh]": r.grid_export_kwh.sum(),
            "Autarkie [%]": 100*(1-r.grid_import_kwh.sum()/r.load_kwh.sum()), "Netzspitze [kW]": r.grid_import_kwh.max()/DT}


def endstaende(r, config):
    """Endstände von Batterie, EV und Raum."""
    stand = float(r.ev_soc_end_kwh.iloc[-1]) if "ev_soc_end_kwh" in r else np.nan
    raum = float(r.room_end_k.iloc[-1]) if "room_end_k" in r else 0.0
    return {"Batterie Ende [kWh]": float(r.battery_end_kwh.iloc[-1]), "EV Ende [kWh]": stand,
            "Raumtemperatur Ende [°C]": config["heat_pump"]["indoor_c"]+raum}


# --- Sensitivitäten ---

def waerme_verschoben(q, config, h_kw_k, delta_k):
    """Wärmebedarf und COP bei um delta_k verschobener Außentemperatur; H bleibt, keine neue Kalibrierung."""
    h = config["heat_pump"]
    temp = q.temperature_c.to_numpy()+delta_k
    kurve = np.array(h["cop_curve"], dtype=float)
    grad = np.where(temp < h["heat_limit_c"], np.maximum(h["indoor_c"]-temp, 0), 0)*DT
    return pd.DataFrame({"space_heat_kwh": grad*h_kw_k, "cop_space": np.interp(temp, kurve[:, 0], kurve[:, 1])}, index=q.index)


def sensitivitaeten(jahr, referenz, config, tarif, modul, lcoe, rechne):
    """Je Fall Referenz (AP4_5) und Optimum neu: Netzentgelte, Wetter, Prognosefehler, LCOE.

    rechne(name, g, c, tarif, modul) liefert die optimierte Ergebnisreihe; lcoe: PV-Gestehungskosten [ct/kWh].
    """
    q, heat, ev, h = jahr["q"], jahr["heat"], jahr["ev"], jahr["h_kw_k"]
    zeilen = []
    def fall(gruppe, name, c=config, t=tarif, m=modul, ref=referenz, qq=q, hh=heat, pv_plan=None):
        g = grundlage(qq, hh, ev, h, c, t, m, pv_plan)
        r = rechne(name, g, c, t, m)
        a, b = kosten(ref, c, t, m)[KOSTEN], kosten(r, c, t, m)[KOSTEN]
        zeilen.append({"Gruppe": gruppe, "Fall": name, "Referenz [EUR]": a, "Optimiert [EUR]": b, "Einsparung [EUR]": a-b,
                       "PV [kWh]": float(r.pv_kwh.sum())})
        return r
    def tarifwerte(**neu):
        c = copy.deepcopy(config)
        c["tariff"].update(neu)
        return c
    t, zahl = config["tariff"], lambda x: f"{x:g}".replace(".", ",")
    basis = fall("Netzentgelt", f"{modul} (Basis)")
    for m in ("standard", "modul1"):
        fall("Netzentgelt", m, m=m)
    for faktor in (0.5, 1.5, 2):
        neu = {k: t["grid_ct_kwh"]+faktor*(t[k]-t["grid_ct_kwh"]) for k in ("module3_low_ct_kwh", "module3_high_ct_kwh")}
        fall("Netzentgelt", f"Modul-3-Abstand × {zahl(faktor)}", c=tarifwerte(**neu))
    for faktor in (0.8, 1.2):
        fall("Netzentgelt", f"Netz-Arbeitspreise × {zahl(faktor)}",
             c=tarifwerte(**{k: t[k]*faktor for k in ("grid_ct_kwh", "module3_low_ct_kwh", "module3_high_ct_kwh")}))
    fall("Netzentgelt", f"fester Tarif, {modul}", t="fest")
    for faktor in (0.8, 1.2):
        c = copy.deepcopy(config)
        c["pv"]["kwp"] *= faktor
        fall("Wetter", f"PV × {zahl(faktor)}", c=c, ref=simulate(q, c, STUFE, heat, ev))
    for delta in (-2, 2):
        qq = q.assign(temperature_c=q.temperature_c+delta)
        hh = waerme_verschoben(q, config, h, delta)
        fall("Wetter", f"Außentemperatur {delta:+d} K".replace("-", "−"), qq=qq, hh=hh, ref=simulate(qq, config, STUFE, hh, ev))
    pv = (q.pv_kwh_kwp*config["pv"]["kwp"]).to_numpy()
    fall("Wetter", "PV-Prognose vom Vortag", pv_plan=np.concatenate([pv[:96], pv[:-96]]))
    for wert in lcoe:
        a, b = kosten(referenz, config, tarif, modul)[KOSTEN], kosten(basis, config, tarif, modul)[KOSTEN]
        extra = float(basis.pv_kwh.sum())*wert/100
        zeilen.append({"Gruppe": "LCOE", "Fall": f"LCOE {wert:.2f} ct/kWh".replace(".", ","), "Referenz [EUR]": a+extra,
                       "Optimiert [EUR]": b+extra, "Einsparung [EUR]": a-b, "PV [kWh]": float(basis.pv_kwh.sum())})
    fall("LCOE", f"Vergütung {t['pv_lcoe_ct_kwh']:.2f} ct/kWh".replace(".", ","), c=tarifwerte(export_ct_kwh=t["pv_lcoe_ct_kwh"]))
    return pd.DataFrame(zeilen)
