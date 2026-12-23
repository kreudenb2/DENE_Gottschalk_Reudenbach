"""AP4: deterministische AC-Energiebilanz je Viertelstunde (0,25 h) für sechs aufeinander aufbauende Stufen.

Platz im Ablauf: nach dem Import (importer.py) und der Datenprüfung (quality.py); __main__.py, jahr() rechnet
alle Stufen, validation.py prüft sie. AP5 und AP7 rufen simulate() erneut mit eigenen Fahrplänen auf.
Wichtigste Funktionen: heat_demand() (Raumwärme), ev_schedule() (EV-Ladung nach Ankunft), simulate() (Bilanz).
Alle Energien in kWh je Viertelstunde; Leistung [kW] = Energie / 0,25 h.
"""
import numpy as np
import pandas as pd
from .importer import DT

STAGES = {
    "AP3_referenz": "Reine Haushaltslast WPuQ; H25 primärer, H0 ergänzender Vergleich.",
    "AP4_1_pv": "Haushalt und PV; Direktverbrauch vor Einspeisung.",
    "AP4_2_batterie": "Zusätzlich Batterie: PV-Überschuss laden, bei Restlast entladen.",
    "AP4_3_waermepumpe": "Zusätzlich ausschließlich Raumwärme; 5.000-kWh-Ansatz als Skalierungsziel.",
    "AP4_4_elektrofahrzeug": "Zusätzlich reproduzierbare Fahrten und ungesteuerte Heimladung nach Ankunft.",
    "AP4_5_heizstab": "Zusätzlich Heizstab für zeitgleiche Raumwärme aus PV-Überschuss nach Batterieladung.",
}


def heat_demand(q, config):
    """Raumwärmebedarf und COP je Viertelstunde aus der Außentemperatur, einmal kalibriert.

    Zweck:     Liefert die Wärme, die das Haus in jeder Viertelstunde braucht, und den COP der Wärmepumpe.
    Ablauf:
      1. COP aus der Kennlinie linear interpolieren; außerhalb der Stützstellen gilt der Randwert.
      2. Heizgradstunden je Viertelstunde: (Raumtemperatur - Außentemperatur) * 0,25 h [K*h].
      3. Faktor so wählen, dass Summe(Raumwärme / COP) genau dem WP-Jahresstrom entspricht. Das ist die
         einmalige Kalibrierung in Stufe 3, in der die WP alle Wärme liefert. Spätere Stufen ändern den
         Wärmebedarf nicht mehr; der Heizstab in Stufe 5 ersetzt nur einen Teil der WP-Wärme.
    Schwellen: Außentemperatur unter der Heizgrenze: Heizgradstunden > 0, sonst 0 (kein Heizbedarf).
    Eingaben:  WP_JAHRESSTROM_KWH [kWh/a], Standard 5.000; HEIZGRENZE_C [°C], Standard 15;
               RAUMTEMPERATUR_C [°C], Standard 20; COP_KENNLINIE (Außentemperatur [°C], COP [-])
    Ergebnis:  Tabelle space_heat_kwh [kWh je Viertelstunde] und cop_space [-], dazu der Faktor in kW/K.
               Der Faktor ist zugleich der Wärmeverlust H des Gebäudes (Standard 0,251 kW/K), den AP5 und AP7
               für die Raumtemperatur nutzen.
    """
    h = config["heat_pump"]
    temp = q.temperature_c.to_numpy()
    curve = np.array(h["cop_curve"], dtype=float)
    cop = np.interp(temp, curve[:, 0], curve[:, 1])
    degree = np.where(temp < h["heat_limit_c"], np.maximum(h["indoor_c"]-temp, 0), 0) * DT
    denominator = (degree/cop).sum()
    if denominator <= 0:
        raise ValueError("Keine Heizgradstunden zur Raumwärmekalibrierung")
    coefficient = h["target_electric_kwh"]/denominator
    return pd.DataFrame({"space_heat_kwh": degree*coefficient, "cop_space": cop}, index=q.index), coefficient


def rod_availability(local_time, config):
    """Heizstab-Freigabe je Viertelstunde aus HEIZSTAB_AKTIV und dem Fenster HEIZSTAB_START_H bis HEIZSTAB_ENDE_H.

    Start < Ende: Fenster am selben Tag; Start > Ende: Fenster über Mitternacht; Start = Ende: nie frei.
    """
    r = config["rod"]
    hours = local_time.dt.hour + local_time.dt.minute/60
    a, b = r["start_hour"], r["end_hour"]
    window = ((hours >= a) & (hours < b)) if a < b else ((hours >= a) | (hours < b)) if a > b else hours.lt(0)
    return window & r["enabled"]


def ev_schedule(q, config):
    """AP4-Ladefahrplan des EV: sofort nach Ankunft laden, bis der Bedarf der Tagesfahrt gedeckt ist.

    Zweck:     Zählerenergiemodell ohne Fahrzeug-Ladestand. Jede Tagesfahrt erzeugt Ladebedarf bei Ankunft.
    Ablauf:
      1. Jahresstrecke nach Fahrtgewicht auf die Tage verteilen (Werktag 1, Wochenende 0,6).
      2. Bedarf je Tag [kWh am Zähler] = km * Verbrauch / 100 * Heimladeanteil; fällig um EV_ANKUNFT_H.
      3. Je Viertelstunde zu Hause (ab Ankunft bis vor Abfahrt): min(offener Bedarf, Ladeleistung * 0,25 h).
    Schwellen:
      - Ist um EV_ABFAHRT_H noch Bedarf offen (> 1e-8 kWh): Abbruch, das Ladefenster reicht nicht.
      - Ist am Jahresende Bedarf offen: Abbruch.
      Anders als AP5 (flexibilitaet.py, _ev_grundlage()) gilt das Wochenende hier nicht als ganztägig zu Hause.
    Eingaben:  EV_STRECKE_KM [km/a], Standard 10.000; EV_VERBRAUCH_KWH_100KM, Standard 16,3;
               EV_HEIMLADEANTEIL [-], Standard 1; EV_LADELEISTUNG_KW [kW], Standard 11;
               EV_ANKUNFT_H / EV_ABFAHRT_H [h], Standard 18 / 7; EV_GEWICHT_WERKTAG / _WOCHENENDE, Standard 1 / 0,6
    Ergebnis:  Tabelle ev_kwh (Ladung je Viertelstunde), ev_home, ev_demand_kwh (fälliger Bedarf) und der
               offene Bedarf zu Beginn und Ende [kWh]; dazu eine Tabelle der Fahrten je Tag.
    """
    e = config["ev"]
    days = pd.DatetimeIndex(q.date.unique())
    weights = np.where(days.dayofweek < 5, e["weekday_weight"], e["weekend_weight"])
    if weights.sum() <= 0:
        raise ValueError("EV-Fahrtgewichte müssen in Summe positiv sein")
    km = weights/weights.sum() * e["km_year"]
    trips = pd.DataFrame({"date": days, "distance_km": km,
                          "meter_demand_kwh": km*e["meter_kwh_per_100km"]/100*e["home_share"]})
    hours = q.local_time.dt.hour.to_numpy() + q.local_time.dt.minute.to_numpy()/60
    arrivals = pd.Series(trips.meter_demand_kwh.to_numpy(), index=days)
    due = q.date.map(arrivals).to_numpy() * np.isclose(hours, e["arrival_hour"])
    home = (hours >= e["arrival_hour"]) | (hours < e["departure_hour"])
    charged, backlog, begin = np.zeros(len(q)), np.zeros(len(q)), np.zeros(len(q))
    pending = 0.0
    for i in range(len(q)):
        begin[i] = pending
        if np.isclose(hours[i], e["departure_hour"]) and pending > 1e-8:
            raise ValueError(f"EV-Ladefenster unzureichend vor Abfahrt {q.local_time.iloc[i]}")
        pending += due[i]
        if home[i]:
            charged[i] = min(pending, e["charge_kw"]*DT)
            pending -= charged[i]
        backlog[i] = pending
    if pending > 1e-8:
        raise ValueError("EV-Ladebedarf am Jahresende nicht vollständig erfüllt; Ladefenster/Leistung anpassen")
    trips["departure_local"] = [str(x + pd.Timedelta(hours=e["departure_hour"])) for x in days]
    trips["arrival_local"] = [str(x + pd.Timedelta(hours=e["arrival_hour"])) for x in days]
    return pd.DataFrame({"ev_kwh": charged, "ev_home": home, "ev_demand_kwh": due,
                         "ev_pending_begin_kwh": begin, "ev_pending_end_kwh": backlog}, index=q.index), trips


def simulate(q, config, stage, heat=None, ev=None, netzladung=None, entladesperre=None):
    """Energiebilanz einer Stufe je Viertelstunde; Batterie und Heizstab regelbasiert.

    Zweck:     Verteilt PV, Batterie und Netz auf die Lasten. Fahrpläne aus AP5/AP7 kommen über heat, ev,
               netzladung und entladesperre herein; die Reihenfolge der Regeln bleibt immer gleich.
    Ablauf je Viertelstunde:
      1. Last = Haushalt + WP-Strom (alle Raumwärme über die WP) + EV-Ladung.
      2. PV deckt zuerst die Last (Direktverbrauch). Rest: PV-Überschuss oder Restlast.
      3. Batterie laden mit PV-Überschuss, begrenzt durch drei Grenzen (siehe Schwellen).
      4. Netzladung: Ist netzladung > 0, lädt zusätzlich Netzstrom; in dieser Viertelstunde wird nicht entladen.
         Sonst Entladen für die Restlast, aber nur den Inhalt oberhalb der entladesperre.
      5. Heizstab mit dem PV-Überschuss, der nach der Batterieladung übrig ist.
      6. WP-Strom neu, Last neu; Netzbezug = Restlast - Entladung + Netzladung; Einspeisung = PV-Rest.
    Schwellen:
      - Laden: min(PV-Überschuss, Ladeleistung * 0,25 h, freie Kapazität / eta_laden). eta = Wirkungsgrad.
      - Netzladung: min(Wunsch, verbleibende Ladeleistung nach der PV-Ladung, freie Kapazität / eta_laden).
      - Entladen: min(Restlast, Entladeleistung * 0,25 h, freier Inhalt * eta_entladen);
        freier Inhalt = Inhalt - entladesperre, wenn eine Sperre gesetzt ist, sonst der ganze Inhalt.
      - Heizstab nur bei Freigabe, Raumwärmebedarf > 0 und PV-Rest > 0.
      - WP-Strom über WP_MAX_LEISTUNG_KW * 0,25 h: Abbruch, Raumwärme wäre ungedeckt.
    Eingaben:  PV_LEISTUNG_KWP [kWp], 10; BATTERIE_KAPAZITAET_KWH [kWh], 7,5; BATTERIE_LADELEISTUNG_KW und
               BATTERIE_ENTLADELEISTUNG_KW [kW], je 4,6; BATTERIE_WIRKUNGSGRAD_LADEN/_ENTLADEN [-], je 0,949;
               HEIZSTAB_LEISTUNG_KW [kW], 3; HEIZSTAB_WIRKUNGSGRAD [-], 1; WP_MAX_LEISTUNG_KW [kW], 8
    Ergebnis:  Tabelle je Viertelstunde mit allen Flüssen [kWh], Batterieinhalt zu Beginn und Ende [kWh],
               Leistungen [kW]; mit netzladung zusätzlich battery_grid_charge_kwh (in Ladung und Netzbezug enthalten).
    Ohne netzladung und entladesperre ist das Ergebnis exakt die AP4-Regel.
    """
    level = list(STAGES).index(stage)
    # Stufen bauen aufeinander auf: ab Stufe 2 Batterie, ab 3 Wärmepumpe, ab 4 EV, ab 5 Heizstab
    with_battery, with_hp, with_ev, with_rod = [level >= n for n in (2, 3, 4, 5)]
    b, r, hp = (config[k] for k in ("battery", "rod", "heat_pump"))
    n = len(q)
    household = q.household_kwh.to_numpy()
    pv = q.pv_kwh_kwp.to_numpy()*config["pv"]["kwp"] if level >= 1 else np.zeros(n)
    if with_hp and heat is None: heat, _ = heat_demand(q, config)
    if with_ev and ev is None: ev, _ = ev_schedule(q, config)
    out = q[["local_time", "date", "day_type", "measurement_day", "temperature_c", "spot_eur_mwh",
             "pv_flag", "temperature_flag", "pv_replaced", "pvgis_replaced", "temperature_replaced"]].copy()
    cols = ["household_kwh", "pv_kwh", "hp_kwh", "ev_kwh", "rod_kwh", "load_kwh", "pv_direct_kwh",
            "grid_import_kwh", "grid_export_kwh", "battery_charge_kwh", "battery_discharge_kwh",
            "battery_loss_kwh", "battery_begin_kwh", "battery_end_kwh", "space_heat_kwh", "hp_heat_kwh", "rod_heat_kwh"]
    values = np.zeros((n, len(cols)))
    state_b = b["initial_kwh"] if with_battery else 0.0
    if with_hp:
        space, cop = [heat[k].to_numpy() for k in ("space_heat_kwh", "cop_space")]
    allowed = rod_availability(q.local_time, config).to_numpy() & with_rod
    ev_energy = ev.ev_kwh.to_numpy() if with_ev else np.zeros(n)
    wunsch = np.zeros(n) if netzladung is None else np.asarray(netzladung, dtype=float)
    sperre = np.zeros(n) if entladesperre is None else np.asarray(entladesperre, dtype=float)
    netz = np.zeros(n)
    for i in range(n):
        initial_b = state_b
        space_q = space[i] if with_hp else 0.0
        hp_e = space_q/cop[i] if with_hp else 0.0
        load = household[i] + hp_e + ev_energy[i]
        direct = min(load, pv[i])
        surplus, residual = pv[i]-direct, load-direct
        charge = discharge = loss_b = rod = 0.0
        if with_battery:
            # Drei Grenzen: PV-Überschuss, Ladeleistung, freie Kapazität (auf der Netzseite: Kapazität / eta_laden)
            charge = min(surplus, b["charge_kw"]*DT, max(0, b["capacity_kwh"]-state_b)/b["eta_charge"])
            state_b += charge*b["eta_charge"]
            if wunsch[i] > 0:
                # Netzladung kommt nach der PV-Ladung; in dieser Viertelstunde wird nicht entladen
                netz[i] = min(wunsch[i], b["charge_kw"]*DT-charge, max(0, b["capacity_kwh"]-state_b)/b["eta_charge"])
                state_b += netz[i]*b["eta_charge"]
            else:
                # Die Entladesperre hält gespeicherten Netzstrom für eine teurere Viertelstunde zurück
                frei = max(0, state_b-sperre[i]) if sperre[i] > 0 else state_b
                discharge = min(residual, b["discharge_kw"]*DT, frei*b["eta_discharge"])
            state_b -= discharge/b["eta_discharge"]
            loss_b = (charge+netz[i])*(1-b["eta_charge"]) + discharge*(1/b["eta_discharge"]-1)
        # Batterievorrang aus dem reinen WP-Betrieb bleibt fest. Ersetzte WP-Wärme
        # macht im SELBEN Intervall eta*Heizstab/COP elektrische PV frei.
        spare = max(0, surplus-charge)
        if allowed[i] and space_q > 0 and spare > 1e-12:
            # 1 kWh Heizstabstrom ersetzt eta/COP kWh WP-Strom; die Last steigt netto nur um 1 - eta/COP.
            # Deshalb darf der Heizstab mehr Strom ziehen, als PV-Rest da ist: spare / increment.
            increment = 1-r["eta"]/cop[i]
            rod = min(r["power_kw"]*DT, space_q/r["eta"])
            if increment > 1e-12: rod = min(rod, spare/increment)
        rod_q = rod*r["eta"]
        hp_q = space_q-rod_q
        hp_e = hp_q/cop[i] if with_hp else 0.0
        if hp_e > hp["electric_limit_kw"]*DT + 1e-9:
            raise ValueError(f"WP-Leistungsgrenze überschritten bei {q.index[i]}; Raumwärme ungedeckt")
        load = household[i]+ev_energy[i]+hp_e+rod
        # Netzbezug = Restlast - Entladung, plus Netzladung; Einspeisung = PV nach Direktverbrauch und PV-Ladung
        direct = min(load,pv[i])
        values[i] = [household[i],pv[i],hp_e,ev_energy[i],rod,load,direct,
                     max(0,load-direct-discharge)+netz[i],max(0,pv[i]-direct-charge),charge+netz[i],discharge,loss_b,
                     initial_b,state_b,space_q,hp_q,rod_q]
    for k,v in zip(cols,values.T): out[k]=v
    if netzladung is not None: out["battery_grid_charge_kwh"] = netz
    out["rod_allowed"] = allowed
    if with_ev:
        for k in ev.columns:
            if k != "ev_kwh": out[k]=ev[k]
    if with_hp: out["cop_space"]=heat.cop_space
    for k in ("load","pv","grid_import","grid_export"): out[k+"_kw"]=out[k+"_kwh"]/DT
    out.attrs["stage"]=stage
    return out


def scenario_daily(q):
    """Tageswerte nach Ortsdatum: Energien summiert, Spitzen als Maximum, Batteriestand am Anfang und Ende."""
    groups = q.groupby("date")
    energies = [c for c in q if c.endswith("_kwh") and not any(x in c for x in ("begin", "end"))]
    daily = groups[energies].sum()
    for k in ("load_kw", "pv_kw", "grid_import_kw", "grid_export_kw"):
        daily[k+"_max"] = groups[k].max()
    for prefix in ("battery",):
        daily[prefix+"_begin_kwh"] = groups[prefix+"_begin_kwh"].first()
        daily[prefix+"_end_kwh"] = groups[prefix+"_end_kwh"].last()
    daily["temperature_c"] = groups.temperature_c.mean()
    for flag in ("pv_replaced", "temperature_replaced", "pvgis_replaced"):
        daily[flag+"_intervals"] = groups[flag].sum()
    daily["intervals"] = groups.size()
    return daily
