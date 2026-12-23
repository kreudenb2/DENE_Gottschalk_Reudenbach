"""AP7: lineare Optimierung (LP) mit rollierendem Horizont, gelöst mit scipy.optimize.linprog (HiGHS).

Platz im Ablauf: nach AP4 bis AP6; __main__.py, ap7() und das Dashboard (ha_schnittstelle.py) rufen es auf.
Je Viertelstunde in kWh: Netzbezug, Einspeisung, Batterieladung und -entladung, EV-Ladung, WP-Strom
und die Endstände von Batterie, EV und Raumtemperatur über 20 °C. Ziel: Bezug mal Bezugspreis brutto
minus Einspeisung mal Vergütung. Geplant wird zu Beginn bis Mitternacht, danach täglich um 13:00 Uhr
bis zum Ende des Folgetags; umgesetzt wird bis 13:00 Uhr des Folgetags. Jeder umgesetzte Abschnitt
läuft durch simulate(); bewertet wird mit kosten() aus AP6.
Wichtigste Funktionen: grundlage(), abschnitte(), plane(), optimiere(), sensitivitaeten().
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

# Entscheidungsvariablen je Viertelstunde, alle >= 0: Flüsse in kWh je Viertelstunde (bezug bis wp) und
# Stände am Ende der Viertelstunde (batterie und ev_stand in kWh, raum = theta in K über 20 °C).
VARIABLEN = ("bezug", "einspeisung", "laden", "entladen", "ev", "wp", "batterie", "ev_stand", "raum")
# kWh unter dem geplanten Batterie-Endstand: Die Entladesperre für simulate() liegt knapp unter dem Plan, damit
# Rundungsfehler die geplante Entladung nicht blockieren.
SPERRE_ABSTAND = 1e-7
# EUR/kWh: winziger Zuschlag nur zur Auswahl unter gleich teuren Lösungen. Entladen kostet ihn immer, Laden
# steigt im Horizont von 0 bis hierher; so lädt das LP lieber früh und lädt/entlädt nicht ohne Nutzen.
ZUSCHLAG = 1e-6
# ct/kWh: Der Planungspreis für Bezug liegt mindestens so weit über der Vergütung. Sonst könnte das LP bei
# negativen oder sehr niedrigen Preisen gleichzeitig beziehen und PV einspeisen; das kann simulate() nicht abbilden.
MINDESTABSTAND_CT = 0.01
GENAUIGKEIT = {"primal_feasibility_tolerance": 1e-10, "dual_feasibility_tolerance": 1e-10}   # Toleranzen von HiGHS


def ohne_heizstab(config):
    """Kopie der Konfiguration mit ausgeschaltetem Heizstab.

    Das LP kennt keinen Heizstab: Wärme kommt nur aus der WP, gespeichert im Gebäude. Liefe die Heizstab-Regel in
    simulate() mit, würde sie geplante WP-Wärme ersetzen und Plan und Umsetzung auseinanderbringen. Zudem macht
    1 kWh Strom im Heizstab 1 kWh Wärme, in der WP 2 bis 5 kWh; vorheizen mit der WP ist fast immer günstiger.
    """
    c = copy.deepcopy(config)
    c["rod"]["enabled"] = False
    return c


def grundlage(q, heat, ev, h_kw_k, config, tarif=None, modul=None, pv_plan=None):
    """Reihen des Zeitraums als Arrays für das LP (Wörterbuch g).

    Inhalt: hh = Haushalt [kWh], pv_plan = PV im Plan [kWh] (sonst echte PV), ref = Raumwärme aus AP4 [kWh],
    cop [-], h_kw_k = Wärmeverlust H [kW/K], heiztag, zuhause (EV anwesend), bedarf (Fahrt, abgebucht um 18:00
    Uhr) [kWh], preis = Bezugspreis brutto [ct/kWh] = bezugspreis() * (1 + UMSATZSTEUER), werktag_abfahrt
    (werktags EV_ABFAHRT_H). tarif und modul ersetzen TARIF und MODUL_14A; pv_plan dient der Prognosefehler-Rechnung.
    """
    stunde, zuhause, bedarf, _, _ = _ev_grundlage({"q": q, "config": config, "ev": ev})
    pv = (q.pv_kwh_kwp*config["pv"]["kwp"]).to_numpy()
    preis = bezugspreis(q, config, tarif, modul).bezugspreis.to_numpy()*(1+config["tariff"]["vat"])
    return {"q": q, "hh": q.household_kwh.to_numpy(), "pv_plan": pv if pv_plan is None else np.asarray(pv_plan),
            "ref": heat.space_heat_kwh.to_numpy(), "cop": heat.cop_space.to_numpy(), "h_kw_k": h_kw_k,
            "heiztag": (heat.space_heat_kwh.groupby(q.date).transform("sum") > 0).to_numpy(),
            "zuhause": zuhause, "bedarf": bedarf, "preis": preis,
            "werktag_abfahrt": (stunde == config["ev"]["departure_hour"]) & (q.date.dt.dayofweek < 5).to_numpy()}


def abschnitte(q):
    """Abschnitte des rollierenden Horizonts als (Planbeginn a, Umsetzung bis x, Horizont bis h), Indizes in q.

    Zeitstrahl für eine Woche ab Montag 07:00 Uhr:
      Plan 1: a = Mo 07:00, h = Mo 24:00 (Preise des Tages bekannt), umgesetzt bis x = Mo 13:00.
      Plan 2: a = Mo 13:00, h = Di 24:00 (35 h; Preise des Folgetags seit 13:00 bekannt), umgesetzt bis Di 13:00.
      ... täglich gleich ...
      Letzter Plan: a = So 13:00, h = Ende des Zeitraums (Mo 07:00), umgesetzt bis zum Ende.
    Schwellen: Beginnt der Zeitraum genau um 13:00 Uhr, reicht schon der erste Plan bis Ende des Folgetags.
               An Tagen mit Zeitumstellung hat der Horizont 34 oder 36 h, weil die Schnitte nach Ortszeit liegen.
    """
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
    """Ein LP für den Horizont a bis h (n = h - a Viertelstunden); start: Batterie, EV-Stand, Raum zu Beginn.

    Zweck:     Kostenminimaler Fahrplan für Batterie, EV und WP gemeinsam, bei bekannten Preisen und PV.
    Variablen: je Viertelstunde die neun aus VARIABLEN, dazu eine einzelne Variable "fehlt" am Ende: EV-Energie,
               die am Horizontende bis zum Ziel-Ladestand fehlt [kWh].
    Ziel:      Summe Bezug * Planungspreis - Summe Einspeisung * Vergütung + fehlt * mittlerer Preis des Horizonts
               + Zuschläge (ZUSCHLAG). Planungspreis = max(Bezugspreis brutto, Vergütung + MINDESTABSTAND_CT).
               Der Grundpreis hängt nicht vom Plan ab und fehlt deshalb.
    Nebenbedingungen (Gleichungen):
      1. Bilanz: PV + Bezug + Entladung = Haushalt + EV + WP + Ladung + Einspeisung.
      2. Batterie: Stand(t) = Stand(t-1) + eta_laden * Ladung - Entladung / eta_entladen.
      3. EV: Stand(t) = Stand(t-1) + Ladung - Fahrt (die Fahrt wird um 18:00 Uhr abgebucht).
      4. Gebäude: theta(t) = alpha * theta(t-1) + (COP * WP - Raumwärme) / C, alpha = 1 - H * 0,25 h / C.
    Nebenbedingungen (Ungleichungen):
      5. Entladung <= Haushalt + EV + WP: die Batterie speist nicht ins Netz ein.
      6. Nach jeder Fahrt: EV-Stand >= Mindestreserve (0,40 * 79 = 31,6 kWh).
      7. Werktags zur Abfahrt um 07:00 Uhr: EV-Stand >= Ziel (0,70 * 79 = 55,3 kWh).
      8. Horizontende: EV-Stand + fehlt >= Ziel; fehlende Energie kostet den mittleren Preis.
    Grenzen je Variable:
      Bezug <= Netzgrenze * 0,25 h (ohne Netzgrenze unbegrenzt); Einspeisung <= PV; Ladung und Entladung <=
      Leistung * 0,25 h; EV <= 11 kW * 0,25 h nur bei Anwesenheit, sonst 0; WP <= 2,72 kW * 0,25 h nur an
      Heiztagen, sonst 0; Batterie <= Kapazität; EV-Stand <= 79 kWh; 0 <= theta <= Temperaturband (2,2 K).
      Mit ev_ende ist der EV-Stand am Horizontende fest (letzter Plan: Ende wie Anfang).
    Schwellen: Findet HiGHS keine Lösung (z. B. Netzgrenze zu klein), Abbruch mit Zeitpunkt und Netzgrenze.
    Eingaben:  BATTERIE_* (7,5 kWh, je 4,6 kW, je 0,949), EV_BATTERIE_KWH 79, EV_START_LADESTAND 0,70,
               EV_MINDESTRESERVE 0,40, EV_LADELEISTUNG_KW 11, GEBAEUDE_WAERMEKAPAZITAET_KWH_K 12,95,
               WP_VORHEIZEN_MAX_KW 2,72, WP_TEMPERATURBAND_K 2,2, EINSPEISEVERGUETUNG_CT_KWH 8,20, AP7_NETZGRENZE_KW
    Ergebnis:  Wörterbuch Variable -> Array der Länge n [kWh bzw. K]
    """
    # n: Anzahl Viertelstunden im Horizont, s: Ausschnitt der Arrays aus g, b: Batterie, f: Flexibilitätswerte
    n, s, b, f = h-a, slice(a, h), config["battery"], config["flex"]
    kap, ziel, reserve = f["ev_capacity_kwh"], f["ev_start_share"]*f["ev_capacity_kwh"], f["ev_reserve_share"]*f["ev_capacity_kwh"]
    # alpha: Anteil von theta, der nach einer Viertelstunde Wärmeverlust bleibt
    alpha = 1-g["h_kw_k"]*DT/f["building_kwh_k"]
    eins, null, vorher = sparse.identity(n, format="csr"), sparse.csr_matrix((n, n)), sparse.eye(n, k=-1, format="csr")
    def zeilen(**bloecke):
        """Ein Block Matrixzeilen (n Zeilen) aus Teilmatrizen je Variable; fehlende Variablen sind 0."""
        return sparse.hstack([bloecke.get(v, null) for v in VARIABLEN]+[sparse.csr_matrix((n, 1))], format="csr")
    erster = np.eye(1, n).ravel()
    # Gleichungen; die Startwerte stehen auf der rechten Seite der ersten Zeile jedes Blocks (erster)
    gleich = sparse.vstack([
        # 1. Bilanz: Bezug - Einspeisung + Entladung - Ladung - EV - WP = Haushalt - PV
        zeilen(bezug=eins, einspeisung=-eins, entladen=eins, laden=-eins, ev=-eins, wp=-eins),
        # 2. Batterie: Stand(t) - Stand(t-1) - eta_laden * Ladung + Entladung / eta_entladen = 0 (bzw. Startstand)
        zeilen(laden=-b["eta_charge"]*eins, entladen=eins/b["eta_discharge"], batterie=eins-vorher),
        # 3. EV: Stand(t) - Stand(t-1) - Ladung = -Fahrt (bzw. Startstand - Fahrt)
        zeilen(ev=-eins, ev_stand=eins-vorher),
        # 4. Gebäude: theta(t) - alpha * theta(t-1) - COP / C * WP = -Raumwärme / C (bzw. + alpha * Startwert)
        zeilen(wp=-sparse.diags(g["cop"][s]/f["building_kwh_k"]), raum=eins-alpha*vorher)])
    rechts_gleich = np.concatenate([g["hh"][s]-g["pv_plan"][s], erster*start["batterie"],
                                    erster*start["ev_stand"]-g["bedarf"][s], erster*alpha*start["raum"]-g["ref"][s]/f["building_kwh_k"]])
    # EV-Stand zu Beginn einer Viertelstunde nach der Fahrt = ev_stand - ev
    nach_fahrt = zeilen(ev=eins, ev_stand=-eins)
    fahrt, abfahrt = g["bedarf"][s] > 0, g["werktag_abfahrt"][s]
    # 8. Horizontende: -EV-Stand(Ende) - fehlt <= -Ziel, also EV-Stand + fehlt >= Ziel
    fehlt = sparse.csr_matrix(([-1.0, -1.0], ([0, 0], [VARIABLEN.index("ev_stand")*n+n-1, len(VARIABLEN)*n])), shape=(1, len(VARIABLEN)*n+1))
    # 5. Entladung - EV - WP <= Haushalt (keine Batterieeinspeisung)
    # 6. nur Viertelstunden mit Fahrt: Stand nach der Fahrt >= Mindestreserve
    # 7. nur werktags zur Abfahrt: Stand zu Beginn der Viertelstunde >= Ziel; dann 8.
    kleiner = sparse.vstack([zeilen(entladen=eins, ev=-eins, wp=-eins), nach_fahrt[fahrt], nach_fahrt[abfahrt], fehlt])
    rechts_kleiner = np.concatenate([g["hh"][s], np.full(fahrt.sum(), -reserve), np.full(abfahrt.sum(), -ziel), [-ziel]])
    # Obergrenzen je Variable; alle Untergrenzen sind 0
    oben = {"bezug": np.inf if netzgrenze_kw is None else netzgrenze_kw*DT, "einspeisung": g["pv_plan"][s],
            "laden": b["charge_kw"]*DT, "entladen": b["discharge_kw"]*DT, "ev": np.where(g["zuhause"][s], config["ev"]["charge_kw"]*DT, 0),
            "wp": np.where(g["heiztag"][s], f["preheat_kw"]*DT, 0), "batterie": b["capacity_kwh"], "ev_stand": kap, "raum": f["band_k"]}
    unten = np.zeros(len(VARIABLEN)*n+1)
    hoch = np.concatenate([np.broadcast_to(oben[v], n) for v in VARIABLEN]+[[np.inf]])
    if ev_ende is not None:     # EV-Stand am Horizontende fest vorgegeben
        unten[VARIABLEN.index("ev_stand")*n+n-1] = hoch[VARIABLEN.index("ev_stand")*n+n-1] = ev_ende
    verguetung = config["tariff"]["export_ct_kwh"]
    # Planungspreis [EUR/kWh]: mindestens Vergütung + MINDESTABSTAND_CT, damit Bezug nie billiger als Einspeisung ist
    preis = np.maximum(g["preis"][s], verguetung+MINDESTABSTAND_CT)/100
    kosten_je = {"bezug": preis, "einspeisung": np.full(n, -verguetung/100), "laden": np.linspace(0, ZUSCHLAG, n),
                 "entladen": np.full(n, ZUSCHLAG)}
    # Zielfunktion c: Kosten je Variable; die letzte Stelle bewertet "fehlt" mit dem mittleren Bruttopreis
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
    """Rollierender Horizont: planen, Abschnitt mit simulate() umsetzen, echte Stände an den nächsten Plan geben.

    Ablauf je Abschnitt aus abschnitte():
      1. plane() ab dem aktuellen Stand; nur im letzten Horizont gilt ev_ende für den EV-Stand.
      2. Umgesetzt werden die ersten x - a Viertelstunden: Wärme = WP-Plan * COP, EV-Ladung aus dem Plan.
      3. netzladung = geplante Ladung über den geplanten PV-Überschuss hinaus; entladesperre = geplanter
         Batteriestand - SPERRE_ABSTAND. simulate() rechnet damit die echte Bilanz (Heizstab aus).
      4. Raumtemperatur und EV-Stand aus den umgesetzten Flüssen nachrechnen.
      5. Übergabe an den nächsten Tag: echter Batteriestand aus simulate(), EV-Stand und theta am Abschnittsende.
    Danach alle Abschnitte zusammensetzen und mit validate_scenario() prüfen (Soll: EV-Strom, Anfangsstände).
    Schwellen: Schlägt eine Prüfung fehl: Abbruch mit den Namen der Prüfungen.
    Ergebnis:  Viertelstunden wie simulate() plus Raumzustand (room_begin_k, room_end_k [K]) und das Prüfergebnis.
    """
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
    """Startwerte: Batterie [kWh], EV-Stand = EV_START_LADESTAND * EV_BATTERIE_KWH (55,3 kWh), theta = 0 K."""
    f = config["flex"]
    return {"batterie": batterie, "ev_stand": f["ev_start_share"]*f["ev_capacity_kwh"], "raum": 0.0}


def kennzahlen(r, config, tarif=None, modul=None):
    """Kosten nach Bestandteilen aus kosten() [EUR] und Netzbezug, Einspeisung [kWh], Autarkie [%], Netzspitze [kW]."""
    k = kosten(r, config, tarif, modul)
    return {**k, "Netzbezug [kWh]": r.grid_import_kwh.sum(), "Einspeisung [kWh]": r.grid_export_kwh.sum(),
            "Autarkie [%]": 100*(1-r.grid_import_kwh.sum()/r.load_kwh.sum()), "Netzspitze [kW]": r.grid_import_kwh.max()/DT}


def endstaende(r, config):
    """Endstände von Batterie und EV [kWh] und Raumtemperatur [°C]; sie sind in den Kosten nicht bewertet."""
    stand = float(r.ev_soc_end_kwh.iloc[-1]) if "ev_soc_end_kwh" in r else np.nan
    raum = float(r.room_end_k.iloc[-1]) if "room_end_k" in r else 0.0
    return {"Batterie Ende [kWh]": float(r.battery_end_kwh.iloc[-1]), "EV Ende [kWh]": stand,
            "Raumtemperatur Ende [°C]": config["heat_pump"]["indoor_c"]+raum}


# --- Sensitivitäten ---

def waerme_verschoben(q, config, h_kw_k, delta_k):
    """Wärmebedarf [kWh] und COP bei um delta_k [K] verschobener Außentemperatur; H bleibt, keine neue Kalibrierung."""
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
        """Einen Fall neu optimieren und Kosten gegen die Referenz als Zeile ablegen."""
        g = grundlage(qq, hh, ev, h, c, t, m, pv_plan)
        r = rechne(name, g, c, t, m)
        a, b = kosten(ref, c, t, m)[KOSTEN], kosten(r, c, t, m)[KOSTEN]
        zeilen.append({"Gruppe": gruppe, "Fall": name, "Referenz [EUR]": a, "Optimiert [EUR]": b, "Einsparung [EUR]": a-b,
                       "PV [kWh]": float(r.pv_kwh.sum())})
        return r
    def tarifwerte(**neu):
        """Kopie der Konfiguration mit geänderten Tarifwerten."""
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
