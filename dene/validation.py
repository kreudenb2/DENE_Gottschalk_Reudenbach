"""Unabhängige Intervall- und Zustandsprüfungen der simulierten Ergebnisreihen.

Platz im Ablauf: nach jeder Rechnung mit simulate() (AP4, AP5, AP7 und Dashboard). Die Prüfungen rechnen die
Bilanzen aus den Ergebnisspalten nach, ohne den Rechenweg von simulate() zu wiederholen.
Wichtigste Funktion: validate_scenario(); Toleranz der Bilanzen 1e-8 kWh (config.py, PRUEFGRENZEN).
"""
import numpy as np
from .quality import Checks
from .importer import DT


def validate_scenario(q, config, sollwerte=None):
    """Bilanz-, Grenz- und Zustandsprüfungen einer simulierten Stufe.

    Ohne sollwerte gelten die Werte des Jahreslaufs. Kürzere Zeiträume (AP5) übergeben
    ev_kwh und battery_initial_kwh; AP7 zusätzlich ev_soc_begin_kwh und ev_soc_end_kwh.
    Ergebnis: Checks-Objekt (quality.py) mit einer Zeile je Prüfung; failed ist wahr bei einem Fehler.
    """
    c = Checks()
    e = config["ev"]
    soll = {"ev_kwh": e["km_year"]*e["meter_kwh_per_100km"]/100*e["home_share"],
            "battery_initial_kwh": config["battery"]["initial_kwh"], **(sollwerte or {})}
    netz = q["battery_grid_charge_kwh"] if "battery_grid_charge_kwh" in q else 0*q.battery_charge_kwh
    pv_ladung = q.battery_charge_kwh-netz
    tol = config["checks"]["balance_tolerance_kwh"]
    def residual(name, values):
        """Prüfung bestanden, wenn der größte Betrag der Abweichungen höchstens die Bilanztoleranz ist."""
        c.near(name, np.max(np.abs(values)), 0, tol, source="Simulierte Viertelstunden")
    numeric = q.select_dtypes(include="number")
    # Fiele auf: NaN oder unendliche Werte, z. B. durch Division durch einen COP oder Wirkungsgrad von 0
    c.add("Endliche Simulationswerte", int(np.isfinite(numeric.to_numpy()).sum()), numeric.size,
          np.isfinite(numeric.to_numpy()).all())
    flows = [k for k in numeric if k.endswith("_kwh")]
    # Fiele auf: negative Flüsse oder Stände, z. B. eine überzogene Batterie oder negativer Netzbezug
    c.add("Nichtnegative Energien und Zustände", float(q[flows].min().min()), ">= 0", (q[flows] >= -tol).all().all())
    # Fiele auf: Energie, die in einer Viertelstunde entsteht oder verschwindet (Quellen ungleich Senken)
    residual("AC-Energiebilanz", q.pv_kwh+q.grid_import_kwh+q.battery_discharge_kwh-q.load_kwh-q.battery_charge_kwh-q.grid_export_kwh)
    # Fiele auf: Last, die nicht aus Haushalt, WP, EV und Heizstab besteht
    residual("Lastkomponenten", q.load_kwh-q.household_kwh-q.hp_kwh-q.ev_kwh-q.rod_kwh)
    # Fiele auf: PV, die weder direkt verbraucht noch gespeichert noch eingespeist wird
    residual("PV-Verteilung", q.pv_kwh-q.pv_direct_kwh-pv_ladung-q.grid_export_kwh)
    # Fiele auf: Last, die nicht aus PV, Batterie und Netz (ohne Netzladung) gedeckt ist
    residual("Lastversorgung", q.load_kwh-q.pv_direct_kwh-q.battery_discharge_kwh-(q.grid_import_kwh-netz))
    # Fiele auf: Batterieinhalt, der nicht zu Ladung, Entladung und Verlust passt
    residual("Batterie-Energiebilanz", q.battery_begin_kwh+q.battery_charge_kwh-q.battery_discharge_kwh-q.battery_loss_kwh-q.battery_end_kwh)
    b, t = config["battery"], config["rod"]
    # Fiele auf: falsch angewendete Wirkungsgrade (z. B. eta beim Entladen multipliziert statt geteilt)
    residual("Batterie-Richtungswirkungsgrade", q.battery_end_kwh-q.battery_begin_kwh-q.battery_charge_kwh*b["eta_charge"]+q.battery_discharge_kwh/b["eta_discharge"])
    # Fiele auf: Raumwärme, die WP und Heizstab zusammen nicht genau decken
    residual("Wärmebilanz gemeinsam", q.hp_heat_kwh+q.rod_heat_kwh-q.space_heat_kwh)
    # Fiele auf: Heizstabwärme, die nicht Strom * Wirkungsgrad ist
    residual("Heizstab-Wirkungsgrad", q.rod_heat_kwh-q.rod_kwh*t["eta"])
    if "cop_space" in q:
        # Fiele auf: WP-Strom, der nicht zur WP-Wärme und zum COP passt
        residual("WP-Wärmeerzeugung/COP", q.hp_kwh-q.hp_heat_kwh/q.cop_space)
    for prefix, cap in [("battery", b["capacity_kwh"])]:
        actual = q[prefix+"_end_kwh"].max()
        # Fielen auf: Inhalt über der Kapazität, Sprünge zwischen Viertelstunden, falscher Startwert
        c.add(prefix+" Kapazität", float(actual), cap, actual <= cap+tol)
        residual(prefix+" Zustandsübergänge inklusive Mitternacht", q[prefix+"_begin_kwh"].to_numpy()[1:]-q[prefix+"_end_kwh"].to_numpy()[:-1])
        c.near(prefix+" Anfangszustand", q[prefix+"_begin_kwh"].iloc[0], soll["battery_initial_kwh"], tol)
    # Fiele auf: Heizstab außerhalb der Freigabe oder ohne Wärmebedarf
    c.add("Heizstab nur bei Freigabe und Raumwärme", 0, 0,
          (q.loc[~q.rod_allowed | q.space_heat_kwh.eq(0), "rod_kwh"] <= tol).all())
    # Fiele auf: Heizstab erzeugt mehr Wärme, als in dieser Viertelstunde gebraucht wird (kein Wärmespeicher)
    c.add("Heizstab maximal zeitgleicher Wärmebedarf", float((q.rod_heat_kwh-q.space_heat_kwh).max()), 0,
          (q.rod_heat_kwh <= q.space_heat_kwh+tol).all())
    # Fiele auf: Kalibrierung verfehlt; nur Stufe 3, weil dort die WP alle Raumwärme liefert
    if q.attrs.get("stage") == "AP4_3_waermepumpe":
        c.near("Raumwärme-Kalibrierung WP-Stufe", q.hp_kwh.sum(), config["heat_pump"]["target_electric_kwh"], tol)
    # Fielen auf: Leistung über der Grenze bei Batterie, EV, Heizstab oder WP
    for k, limit in [("battery_charge_kwh", b["charge_kw"]), ("battery_discharge_kwh", b["discharge_kw"]),
                     ("ev_kwh", config["ev"]["charge_kw"]), ("rod_kwh", t["power_kw"]), ("hp_kwh", config["heat_pump"]["electric_limit_kw"])]:
        c.add(k+" Leistungsgrenze", float(q[k].max()/DT), limit, (q[k] <= limit*DT+tol).all())
    # Fiele auf: Laden und Entladen in derselben Viertelstunde
    c.add("Keine gleichzeitige Batterieladung/-entladung", int(((q.battery_charge_kwh > tol) & (q.battery_discharge_kwh > tol)).sum()), 0,
          ~((q.battery_charge_kwh > tol) & (q.battery_discharge_kwh > tol)).any())
    # Fiele auf: Bezug und Einspeisung in derselben Viertelstunde
    c.add("Keine gleichzeitigen Netzflüsse", int(((q.grid_import_kwh > tol) & (q.grid_export_kwh > tol)).sum()), 0,
          ~((q.grid_import_kwh > tol) & (q.grid_export_kwh > tol)).any())
    # Fiele auf: Heizstab mit Netz- oder Batteriestrom statt mit PV-Überschuss
    c.add("Heizstab nur nach PV-Überschuss und Batterieladung", 0, 0,
          (q.rod_kwh <= (q.pv_kwh-(q.load_kwh-q.rod_kwh)-pv_ladung).clip(lower=0)+tol).all())
    if "battery_grid_charge_kwh" in q:
        # Fiele auf: mehr Netzladung als Netzbezug oder als Ladung insgesamt
        c.add("Netzladung höchstens Netzbezug und Batterieladung", float(netz.max()), "<= beide",
              ((netz <= q.grid_import_kwh+tol) & (netz <= q.battery_charge_kwh+tol)).all())
        # Fiele auf: Netzladung, während PV eingespeist wird; PV müsste zuerst laden
        c.add("Netzladung nur ohne Einspeisung (PV zuerst)", int(((netz > tol) & (q.grid_export_kwh > tol)).sum()), 0,
              ~((netz > tol) & (q.grid_export_kwh > tol)).any())
    if "ev_home" in q:
        # Fiele auf: EV lädt, obwohl es nicht zu Hause ist
        residual("EV außerhalb Ladefenster", q.loc[~q.ev_home, "ev_kwh"].to_numpy())
    if "ev_pending_begin_kwh" in q:
        # Fielen auf (AP4): offener Bedarf, der nicht zu Fahrt und Ladung passt, Sprünge, falsches Ladefenster,
        # um 07:00 Uhr noch offener Bedarf
        residual("EV-Ladebedarfsbilanz", q.ev_pending_begin_kwh+q.ev_demand_kwh-q.ev_kwh-q.ev_pending_end_kwh)
        residual("EV-Bedarfsübergänge inklusive Mitternacht", q.ev_pending_begin_kwh.to_numpy()[1:]-q.ev_pending_end_kwh.to_numpy()[:-1])
        hour = q.local_time.dt.hour + q.local_time.dt.minute/60
        allowed = (hour >= e["arrival_hour"]) | (hour < e["departure_hour"])
        c.add("EV-Ladefenster aus Ortszeit", int((allowed == q.ev_home).sum()), len(q), (allowed == q.ev_home).all())
        departure = np.isclose(hour, e["departure_hour"])
        residual("EV-Ladebedarf vor Abfahrt gedeckt", q.loc[departure, "ev_pending_begin_kwh"].to_numpy())
    if "ev_home" in q:
        # Fiele auf: zu viel oder zu wenig EV-Strom gegenüber dem Fahrbedarf
        c.near("EV-Strom im Zeitraum am Zähler" if sollwerte else "EV-Jahresstrom am Zähler", q.ev_kwh.sum(), soll["ev_kwh"], tol)
    if "ev_pending_end_kwh" in q:
        # Fiele auf: am Ende noch nicht geladener Bedarf
        c.near("EV-Endrückstand", q.ev_pending_end_kwh.iloc[-1], 0, tol)
    f = config["flex"]
    if "ev_soc_end_kwh" in q:
        nach_fahrt = q.ev_soc_begin_kwh-q.ev_demand_kwh
        # Fielen auf (AP5, AP7): Ladestand passt nicht zu Fahrt und Ladung, Sprünge, Reserve unterschritten,
        # Kapazität überschritten, falscher Anfangs- oder Endstand
        residual("EV-Ladestandsbilanz", nach_fahrt+q.ev_kwh-q.ev_soc_end_kwh)
        residual("EV-Ladestandsübergänge", q.ev_soc_begin_kwh.to_numpy()[1:]-q.ev_soc_end_kwh.to_numpy()[:-1])
        untere, obere = f["ev_reserve_share"]*f["ev_capacity_kwh"], f["ev_capacity_kwh"]
        c.add("EV-Mindestreserve", float(nach_fahrt.min()), untere, nach_fahrt.min() >= untere-tol)
        c.add("EV-Kapazität", float(q.ev_soc_end_kwh.max()), obere, q.ev_soc_end_kwh.max() <= obere+tol)
        for name, wert, key in [("Beginn", q.ev_soc_begin_kwh.iloc[0], "ev_soc_begin_kwh"), ("Ende", q.ev_soc_end_kwh.iloc[-1], "ev_soc_end_kwh")]:
            c.near("EV-Ladestand "+name, wert, soll.get(key, f["ev_start_share"]*obere), tol)
    if "room_end_k" in q:
        verlust = q.heat_reference_kwh+q.heat_extra_loss_kwh
        # Fielen auf: Raumtemperatur passt nicht zu Wärmezufuhr und Verlust, Sprünge, theta außerhalb 0 bis Band
        residual("Wärmebilanz Gebäude", f["building_kwh_k"]*(q.room_end_k-q.room_begin_k)-q.space_heat_kwh+verlust)
        residual("Raumtemperaturübergänge", q.room_begin_k.to_numpy()[1:]-q.room_end_k.to_numpy()[:-1])
        c.add("Raumtemperatur über Sollwert [K]", float(q.room_end_k.max()), f["band_k"],
              q.room_end_k.min() >= -tol and q.room_end_k.max() <= f["band_k"]+tol)
    return c
