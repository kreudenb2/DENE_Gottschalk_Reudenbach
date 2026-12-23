"""AP5: Fahrpläne mit Flexibilität nach festen Regeln. simulate() rechnet danach die gemeinsame Bilanz.

Platz im Ablauf: nach dem Jahreslauf (jahr, gespeichert in ergebnisse/ap4); __main__.py, ap5() rechnet drei
Beispielwochen. Danach bewertet kosten.py (AP6) die Fahrpläne, optimierung.py (AP7) ersetzt sie durch ein LP.
Reihenfolge: Wärmepumpe, EV, Batterie; jede Funktion liefert nur einen Fahrplan.
Wichtigste Funktionen: fahrplan_waermepumpe(), fahrplan_ev_intelligent(), fahrplan_batterie(), rechne().
Als Prognose dienen die echten Werte 2025 (perfekte Prognose). Preise des Folgetags erst ab 13:00 Uhr.
Preise hier: Day-Ahead-Preis netto in ct/kWh (spot / 10), ohne Netzentgelt-Zonen aus AP6.
"""
import copy
import numpy as np
import pandas as pd
from .config import TEMPERATURBAND_MAX_K
from .importer import DT, TZ
from .simulation import heat_demand, ev_schedule, simulate
from .tariffs import spot_value_eur
from .validation import validate_scenario

STUFE = "AP4_5_heizstab"
WOCHEN = {"sommer": "2025-07-21", "winter": "2025-12-01", "uebergang": "2025-03-10"}
PREISE_AB_H = 13    # ab 13:00 Uhr Ortszeit sind die Day-Ahead-Preise des Folgetags bekannt
MAX_TAGE = 14
EV_MODI = ("sofort", "manuell", "intelligent")
MASSNAHMEN = {"AP4": (), "Nur EV": ("ev",), "Nur Wärmepumpe": ("wp",), "Nur Batterie": ("batterie",),
              "Alles zusammen": ("wp", "ev", "batterie")}
EPS = 1e-9          # kWh bzw. K; kleiner gilt als null (Rundungsrauschen)


# --- Zeitraum und Bedienung ---

def standard_optionen(config):
    """Startwerte der Bedienung: EV "intelligent" fest, Netzladen, Temperaturband und Heizstab aus eingaben.py.

    Die Kommandozeile (__main__.py, ap5_eingabe()) und das Dashboard überschreiben einzelne Werte.
    Eingaben: NETZLADEN_AKTIV (True), WP_TEMPERATURBAND_K (2,2 K), HEIZSTAB_AKTIV (True), EV_ANKUNFT_H (18 Uhr),
              EV_LADELEISTUNG_KW (11 kW) als Start und Leistung im Modus manuell.
    """
    return {"ev": "intelligent", "ev_start_h": float(config["ev"]["arrival_hour"]), "ev_leistung_kw": config["ev"]["charge_kw"],
            "netzladen": config["flex"]["grid_charging"], "band_k": config["flex"]["band_k"],
            "heizstab": config["rod"]["enabled"]}


def pruefe_optionen(o, config):
    """Unzulässige Bedienwerte mit erlaubtem Bereich abweisen: EV-Modus, Leistung 0 bis 11 kW, Start im Raster
    zwischen Ankunft und Abfahrt, Temperaturband 0 bis 2,2 K."""
    e, text = config["ev"], lambda x: f"{x:g}".replace(".", ",")
    if o["ev"] not in EV_MODI:
        raise ValueError(f"EV-Modus '{o['ev']}' ist unzulässig; erlaubt: {', '.join(EV_MODI)}")
    if not 0 < o["ev_leistung_kw"] <= e["charge_kw"]:
        raise ValueError(f"EV-Leistung {text(o['ev_leistung_kw'])} kW ist unzulässig; erlaubt: über 0 bis {text(e['charge_kw'])} kW")
    start = o["ev_start_h"]
    if start*4 != int(start*4) or not (e["arrival_hour"] <= start < 24 or 0 <= start < e["departure_hour"]):
        raise ValueError(f"EV-Start {text(start)} Uhr ist unzulässig; erlaubt: {text(e['arrival_hour'])} Uhr bis vor "
                         f"{text(e['departure_hour'])} Uhr im Viertelstundenraster")
    if not 0 <= o["band_k"] <= TEMPERATURBAND_MAX_K:
        raise ValueError(f"Temperaturband {text(o['band_k'])} K ist unzulässig; erlaubt: 0 bis {text(TEMPERATURBAND_MAX_K)} K")


def pruefe_zeitraum(von, bis):
    """Start- und Endtag prüfen: 1 bis 14 Tage in 2025; gerechnet wird jeweils ab der Abfahrt um 07:00 Uhr."""
    if not 1 <= (bis-von).days <= MAX_TAGE or von.year != 2025 or bis.year != 2025:
        raise ValueError(f"Zeitraum {von:%d.%m.%Y} bis {bis:%d.%m.%Y} ist unzulässig; erlaubt: 1 bis {MAX_TAGE} Tage innerhalb von 2025")


def lade_jahr(quarter, config):
    """Jahresreihen einmal vorbereiten: Wärmebedarf, H [kW/K], AP4-EV-Fahrplan und zwei Tageskennzeichen.

    guenstig: Viertelstunde gehört nach dem Day-Ahead-Preis zu den günstigsten GUENSTIG_ANTEIL (Standard 25 %)
    ihres Tages; bei gleichem Preis zählt die frühere. heiztag: der Tag hat Raumwärmebedarf > 0.
    """
    q = quarter.copy()
    heat, h_kw_k = heat_demand(q, config)
    ev, _ = ev_schedule(q, config)
    tag = q.groupby("date").spot_eur_mwh
    q["guenstig"] = tag.rank(method="first") <= (config["flex"]["cheap_share"]*tag.transform("size")).round()
    q["heiztag"] = heat.space_heat_kwh.groupby(q.date).transform("sum") > 0
    return {"q": q, "heat": heat, "ev": ev, "h_kw_k": h_kw_k}


def zeitraum(jahr, config, von, bis, ap4):
    """Ausschnitt von Abfahrt bis Abfahrt (07:00 Uhr); Batterie-Anfangswert aus den AP4-Ergebnissen.

    Die Kopie der Konfiguration bekommt den Batteriestand des Jahreslaufs zu Beginn des Zeitraums. Weicht die
    neu gerechnete Referenz um mehr als 1e-6 kWh vom gespeicherten AP4 ab, passen eingaben.py und
    ergebnisse/ap4 nicht zusammen: Abbruch mit Hinweis auf python -m dene jahr.
    Ergebnis: Wörterbuch z mit config, h_kw_k (Wärmeverlust H [kW/K]) und den Reihen q, heat, ev des Zeitraums.
    """
    von, bis = pd.Timestamp(von), pd.Timestamp(bis)
    pruefe_zeitraum(von, bis)
    a, b = [(t+pd.Timedelta(hours=config["ev"]["departure_hour"])).tz_localize(TZ) for t in (von, bis)]
    wahl = (jahr["q"].index >= a) & (jahr["q"].index < b)
    c = copy.deepcopy(config)
    c["battery"]["initial_kwh"] = float(ap4.battery_begin_kwh.loc[a.tz_convert("UTC")])
    z = {"config": c, "h_kw_k": jahr["h_kw_k"], **{k: jahr[k].loc[wahl] for k in ("q", "heat", "ev")}}
    referenz = simulate(z["q"], c, STUFE, z["heat"], z["ev"])
    if np.abs(referenz.grid_import_kwh-ap4.grid_import_kwh.loc[z["q"].index]).max() > 1e-6:
        raise ValueError("ergebnisse/ap4 passt nicht zu dene/eingaben.py; zuerst python -m dene jahr ausführen")
    return z


# --- Fahrplan Wärmepumpe ---

def fahrplan_waermepumpe(z, band_k):
    """Fahrplan der Wärmepumpe: heizt in günstigen oder sonnigen Viertelstunden vor.

    Zweck:     Das Gebäude dient als Wärmespeicher. theta ist die Raumtemperatur über dem Sollwert [K].
               Wärmebilanz: C * dtheta/dt = Q_zugeführt - Q_referenz - H * theta, expliziter Schritt über 0,25 h.
               C = Wärmekapazität [kWh/K], H = Wärmeverlust [kW/K] aus simulation.py, heat_demand().
    Ablauf je Viertelstunde:
      1. Bedarf = Raumwärme aus AP4 + zusätzliche Verluste H * theta * 0,25 h, weil es wärmer als der Sollwert ist.
      2. Verfügbaren Strom zum Vorheizen bestimmen (siehe Schwellen).
      3. Liegt er über dem normalen WP-Strom (Raumwärme / COP), wird vorgeheizt, höchstens bis zur Bandobergrenze.
         Sonst bleibt die Wärmepumpe aus, solange das Gebäude noch warm genug ist, und läuft danach normal.
      4. Neue Raumtemperatur: theta + (zugeführte Wärme - Bedarf) / C.
    Schwellen:
      - Viertelstunde gehört zu den günstigsten 25 % des Tages (Day-Ahead-Preis): Vorheizen mit voller
        Vorheizleistung, auch mit Netzstrom. Sonst nur mit PV-Überschuss (PV minus Haushalt, ohne EV und Batterie).
      - theta erreicht die Bandobergrenze: Sperre an, kein Vorheizen mehr.
      - theta ist wieder 0 (Sollwert): Sperre aus.
      - Tag ohne Raumwärmebedarf oder Band 0 K: kein Vorheizen.
    Eingaben:  WP_TEMPERATURBAND_K [K], Standard 2,2 (über band_k); WP_VORHEIZEN_MAX_KW [kW], Standard 2,72;
               GEBAEUDE_WAERMEKAPAZITAET_KWH_K [kWh/K], Standard 12,95; GUENSTIG_ANTEIL [-], Standard 0,25
    Ergebnis:  Tabelle je Viertelstunde: zugeführte Wärme space_heat_kwh [kWh], COP, Referenzwärme und
               Zusatzverlust [kWh], Raumtemperatur über Sollwert zu Beginn und Ende [K]
    """
    q, config, f = z["q"], z["config"], z["config"]["flex"]
    kapazitaet = f["building_kwh_k"]
    ueberschuss = (q.pv_kwh_kwp*config["pv"]["kwp"]-q.household_kwh).to_numpy()
    referenz, cop = z["heat"].space_heat_kwh.to_numpy(), z["heat"].cop_space.to_numpy()
    guenstig, heiztag = q.guenstig.to_numpy(), q.heiztag.to_numpy()
    waerme, beginn, ende = [np.zeros(len(q)) for _ in range(3)]
    theta, gesperrt = 0.0, False
    for i in range(len(q)):
        beginn[i] = theta
        bedarf = referenz[i]+z["h_kw_k"]*theta*DT
        strom = 0.0
        if band_k > 0 and heiztag[i] and not gesperrt:
            # günstig: volle Vorheizleistung, auch aus dem Netz; sonst nur PV-Überschuss (kann negativ sein)
            strom = f["preheat_kw"]*DT if guenstig[i] else min(f["preheat_kw"]*DT, ueberschuss[i])
        # Vorheizen nur, wenn mehr Strom da ist als der normale WP-Strom dieser Viertelstunde
        if strom > referenz[i]/cop[i]:
            waerme[i] = min(strom*cop[i], bedarf+kapazitaet*(band_k-theta))
        else:   # aus, solange das Gebäude über dem Sollwert liegt, sonst normaler Betrieb
            waerme[i] = max(0.0, bedarf-kapazitaet*theta)
        theta += (waerme[i]-bedarf)/kapazitaet
        # Sperre: nach Erreichen der Bandobergrenze erst wieder vorheizen, wenn theta auf 0 gefallen ist
        if theta < EPS: theta, gesperrt = 0.0, False
        elif theta > band_k-EPS: theta, gesperrt = band_k, True
        ende[i] = theta
    return pd.DataFrame({"space_heat_kwh": waerme, "cop_space": cop, "heat_reference_kwh": referenz,
                         "heat_extra_loss_kwh": z["h_kw_k"]*beginn*DT, "room_begin_k": beginn, "room_end_k": ende}, index=q.index)


# --- Fahrplan Elektrofahrzeug ---

def _ev_grundlage(z):
    """Stunde, Anwesenheit, Fahrbedarf, Ziel-Ladestand und Nächte (18:00 bis 07:00 Uhr).

    Anwesend: ab EV_ANKUNFT_H bis vor EV_ABFAHRT_H, am Samstag und Sonntag ganztägig.
    Ziel = EV_START_LADESTAND * EV_BATTERIE_KWH = 0,70 * 79 = 55,3 kWh. Nacht = (Index 18:00, Index 07:00).
    """
    q, e, f = z["q"], z["config"]["ev"], z["config"]["flex"]
    stunde = (q.local_time.dt.hour+q.local_time.dt.minute/60).to_numpy()
    zuhause = (stunde >= e["arrival_hour"]) | (stunde < e["departure_hour"]) | (q.date.dt.dayofweek >= 5).to_numpy()
    abende = np.flatnonzero(stunde == e["arrival_hour"])
    morgen = np.append(np.flatnonzero(stunde == e["departure_hour"]), len(q))
    naechte = [(k, morgen[morgen > k][0]) for k in abende]
    return stunde, zuhause, z["ev"].ev_demand_kwh.to_numpy(), f["ev_start_share"]*f["ev_capacity_kwh"], naechte


def _ev_tabelle(z, laden, zuhause, bedarf, ziel):
    """Ladestand [kWh] aus Fahrplan und Fahrten; die Fahrt wird zu Beginn der Ankunftsviertelstunde abgebucht."""
    ende = ziel+np.cumsum(laden-bedarf)
    return pd.DataFrame({"ev_kwh": laden, "ev_home": zuhause, "ev_demand_kwh": bedarf,
                         "ev_soc_begin_kwh": np.append(ziel, ende[:-1]), "ev_soc_end_kwh": ende}, index=z["q"].index)


def fahrplan_ev_fest(z, start_h, leistung_kw):
    """Modi sofort und manuell: ab start_h mit fester Leistung, bis die Fahrt des Tages nachgeladen ist.

    Schwelle: Reicht die Zeit von start_h bis zur Abfahrt nicht, Abbruch mit der nötigen Mindestdauer.
    Ergebnis: EV-Tabelle (siehe _ev_tabelle()) und eine leere Liste statt eines Nachtprotokolls.
    """
    stunde, zuhause, bedarf, ziel, naechte = _ev_grundlage(z)
    laden = np.zeros(len(stunde))
    for k, ende in naechte:
        fehlt = bedarf[k]
        # Ortszeit statt fester Schrittzahl, damit auch Nächte mit Zeitumstellung stimmen
        beginn = k+np.flatnonzero((stunde[k:ende]-stunde[k]) % 24 >= (start_h-stunde[k]) % 24)[0]
        for i in range(beginn, ende):
            laden[i] = min(leistung_kw*DT, fehlt)
            fehlt -= laden[i]
        if fehlt > EPS:
            noetig = int(np.ceil(bedarf[k]/(leistung_kw*DT)-EPS))*DT
            raise ValueError(f"EV-Start {start_h:g} Uhr mit {leistung_kw:g} kW ist unzulässig: bis zur Abfahrt fehlen {fehlt:.2f} kWh; "
                             f"erlaubt: Start mindestens {noetig:g} h vor der Abfahrt oder mehr Leistung")
    return _ev_tabelle(z, laden, zuhause, bedarf, ziel), []


def fahrplan_ev_intelligent(z, heat):
    """Intelligentes EV-Laden: erst Sonne, dann Abendsonne und Hausbatterie, dann warten oder günstig aus dem Netz.

    Zweck:     Das EV soll morgens den Ziel-Ladestand haben und dafür möglichst Solarstrom nutzen.
               soc = Ladestand des EV [kWh]; sonne = Einspeisung ohne Heizstab, also PV-Überschuss nach Haushalt,
               WP und Hausbatterie; rest = Restlast des Hauses (Netzbezug + Entladung) [kWh je Viertelstunde].
    Ablauf je Tag und Nacht (Nacht = 18:00 bis 07:00 Uhr):
      1. Sonne am Tag: in Viertelstunden zu Hause (Wochenende) den PV-Überschuss mit voller Leistung laden,
         höchstens bis zur Obergrenze (Ziel + alle noch folgenden Fahrten, höchstens die Kapazität).
      2. Um 18:00 Uhr die Fahrt des Tages abbuchen. Dann Abendsonne und freien Inhalt der Hausbatterie laden,
         zusammen höchstens EV_LANGSAM_KW. Frei ist der Inhalt * eta_entladen, den das Haus bis 07:00 Uhr
         nicht selbst braucht (batterie_frei()).
      3. Fehlt danach noch Energie bis zum Ziel: prüfen, ob Warten auf die Sonne des Folgetags reicht.
      4. Sonst den Rest in den günstigsten Viertelstunden bis 07:00 Uhr aus dem Netz laden (Day-Ahead-Preis).
    Schwellen:
      - Fehlt nichts mehr (<= 1e-9 kWh): "fertig".
      - "warten", wenn es nicht die letzte Nacht ist UND der Ladestand nach der nächsten Fahrt noch über der
        Mindestreserve liegt UND der Solarstrom des Folgetags mindestens Fehlmenge + nächste Fahrt deckt.
        Solarstrom des Folgetags: zu Hause am Tag (Wochenende) der Überschuss bis 18:00 Uhr, sonst Abendsonne
        plus freier Inhalt der Hausbatterie in der nächsten Nacht.
      - Sonst "Netz". In der letzten Nacht immer "Netz", weil der Zeitraum mit dem Ziel enden muss.
      - Fällt der Ladestand nach einer Fahrt unter die Mindestreserve: Abbruch.
    Eingaben:  EV_BATTERIE_KWH [kWh], 79; EV_START_LADESTAND [-], 0,70 (Ziel 55,3 kWh);
               EV_MINDESTRESERVE [-], 0,40 (31,6 kWh); EV_LANGSAM_KW [kW], 4,2; EV_LADELEISTUNG_KW [kW], 11
    Ergebnis:  EV-Tabelle (ev_kwh je Viertelstunde, Ladestand [kWh]) und ein Protokoll je Nacht mit Entscheidung
               und Grund.
    """
    q, config, f = z["q"], z["config"], z["config"]["flex"]
    _, zuhause, bedarf, ziel, naechte = _ev_grundlage(z)
    b, voll, langsam = config["battery"], config["ev"]["charge_kw"]*DT, f["ev_slow_kw"]*DT
    reserve = f["ev_reserve_share"]*f["ev_capacity_kwh"]
    preis = q.spot_eur_mwh.to_numpy()
    ohne_stab = copy.deepcopy(config)
    ohne_stab["rod"]["enabled"] = False     # Einspeisung ohne Heizstab = PV-Überschuss nach der Batterie
    laden = np.zeros(len(q))
    # Über das Ziel hinaus nur so viel Sonne laden, wie bis zum Ende noch verfahren wird.
    obergrenze = np.minimum(f["ev_capacity_kwh"], ziel+np.append(np.cumsum(bedarf[::-1])[::-1][1:], 0))

    def bilanz():
        """Bilanz mit dem bisherigen EV-Fahrplan: PV-Überschuss, Restlast und Batterieinhalt je Viertelstunde."""
        r = simulate(q, ohne_stab, STUFE, heat, pd.DataFrame({"ev_kwh": laden}, index=q.index))
        return r.grid_export_kwh.to_numpy(), (r.grid_import_kwh+r.battery_discharge_kwh).to_numpy(), r.battery_begin_kwh.to_numpy()

    def batterie_frei(rest, inhalt, k, ende):
        """Abgabe der Hausbatterie, die der Haushalt mit Wärmepumpe bis 07:00 Uhr nicht braucht."""
        return max(0.0, inhalt[k]*b["eta_discharge"]-rest[k:ende].sum())

    soc, tagbeginn, protokoll = ziel, 0, []
    for nr, (k, ende) in enumerate(naechte):
        sonne, rest, inhalt = bilanz()
        # 1. Tagsüber zu Hause: PV-Überschuss nach Haushalt, Wärmepumpe und Batterie
        for i in np.flatnonzero(zuhause[tagbeginn:k])+tagbeginn:
            laden[i] = max(0.0, min(sonne[i], voll, obergrenze[i]-soc))
            soc += laden[i]
        am_tag = laden[tagbeginn:k].sum()
        soc -= bedarf[k]
        if soc < reserve-EPS:
            raise ValueError(f"EV: Ladestand fällt am {q.date.iloc[k]:%d.%m.} unter die Mindestreserve; EV_START_LADESTAND erhöhen")
        # 2. Ab 18:00 Uhr: Abendsonne und freier Inhalt der Hausbatterie, zusammen höchstens EV_LANGSAM_KW;
        #    die Hausbatterie gibt nur ab, was ihre Entladeleistung neben der Restlast des Hauses noch zulässt
        frei = batterie_frei(rest, inhalt, k, ende)
        for i in range(k, ende):
            aus_pv = max(0.0, min(sonne[i], langsam, obergrenze[i]-soc))
            aus_batterie = max(0.0, min(frei, langsam-aus_pv, b["discharge_kw"]*DT-rest[i], ziel-soc-aus_pv))
            laden[i] = aus_pv+aus_batterie
            frei -= aus_batterie
            soc += laden[i]
        am_abend, fehlt = laden[k:ende].sum(), ziel-soc
        solar, entscheidung, grund = 0.0, "fertig", "Ziel mit Solarstrom erreicht"
        if fehlt > EPS:
            # 3. Warten, wenn Reserve und Sonne des Folgetags reichen
            entscheidung, grund = "Netz", "letzte Nacht, Ziel muss erreicht werden"
            if nr+1 < len(naechte):
                k2, ende2 = naechte[nr+1]
                sonne, rest, inhalt = bilanz()
                # zuhause[ende]: um 07:00 Uhr zu Hause, also Wochenende; dann zählt die Sonne bis 18:00 Uhr
                solar = sonne[ende:k2].sum() if zuhause[ende] else batterie_frei(rest, inhalt, k2, ende2)+sonne[k2:ende2].sum()
                if soc-bedarf[k2] < reserve-EPS:
                    grund = "Mindestreserve nach der nächsten Fahrt unterschritten"
                elif solar < fehlt+bedarf[k2]:
                    grund = "zu wenig Solarstrom am Folgetag"
                else:
                    entscheidung, grund = "warten", "Reserve und Solarstrom am Folgetag reichen"
            # 4. Sonst den Rest in den günstigsten Viertelstunden bis 07:00 Uhr laden
            if entscheidung == "Netz":
                offen = fehlt
                for i in sorted(range(k, ende), key=lambda i: (preis[i], i)):
                    menge = min(voll-laden[i], offen)
                    laden[i] += menge
                    offen -= menge
                if offen > EPS:
                    raise ValueError("EV: Ladefenster bis 07:00 Uhr reicht nicht; EV_LADELEISTUNG_KW erhöhen")
                soc = ziel
        protokoll.append({"nacht_ab": f"{q.date.iloc[k]:%Y-%m-%d}", "fahrt_kwh": bedarf[k], "sonne_am_tag_kwh": am_tag,
                          "sonne_und_batterie_abends_kwh": am_abend, "fehlt_bis_ziel_kwh": max(0.0, fehlt),
                          "solar_folgetag_kwh": solar, "noetig_folgetag_kwh": fehlt+bedarf[naechte[nr+1][0]] if solar else 0.0,
                          "entscheidung": entscheidung, "grund": grund, "ladestand_0700": soc/f["ev_capacity_kwh"]})
        tagbeginn = ende
    return _ev_tabelle(z, laden, zuhause, bedarf, ziel), protokoll


# --- Fahrplan Batterie ---

def netzladen_lohnt(p_billig, p_teuer, eta, gamma):
    """Lohnt es, die Batterie bei p_billig aus dem Netz zu laden und bei p_teuer zu entladen?

    Zweck:     Entscheidungsregel für fahrplan_batterie(). Preise: Day-Ahead-Preis netto [ct/kWh].
               eta = Rundlauf-Wirkungsgrad Laden * Entladen [-]; gamma = Preisbestandteile ohne Beschaffung,
               netto [ct/kWh] (Netzentgelt, Abgaben, Vertrieb), die auf jede bezogene kWh anfallen.
    Herleitung:
      Für 1 kWh Netzstrom zahlt man p_billig + gamma. Die Batterie gibt davon eta kWh zurück und ersetzt
      später eta kWh Netzbezug zu je p_teuer + gamma. Es lohnt, wenn eta * (p_teuer + gamma) > p_billig + gamma.
      Umgestellt: p_teuer - p_billig / eta > (1 - eta) * gamma / eta.
      Die rechte Seite ist die Schwelle: die Verluste kosten auch die festen Bestandteile gamma.
    Schwellen: Wenn p_teuer - p_billig / eta größer als die Schwelle ist, dann laden; sonst nicht (auch bei Gleichheit).
    Beispiel mit Standardwerten: eta = 0,949 * 0,949 = 0,90; gamma = 22,26 ct/kWh.
      Schwelle = 0,10 * 22,26 / 0,90 = 2,47 ct/kWh. Bei p_billig = 8 ct/kWh ist p_billig / eta = 8,89 ct/kWh.
      p_teuer = 12 ct/kWh: 12 - 8,89 = 3,11 > 2,47, Netzladen lohnt.
      p_teuer = 11 ct/kWh: 11 - 8,89 = 2,11 < 2,47, Netzladen lohnt nicht.
    Eingaben:  BATTERIE_WIRKUNGSGRAD_LADEN und _ENTLADEN [-], je Wurzel aus 0,9; PREISBESTANDTEILE_CT_KWH, 22,26
    Ergebnis:  True oder False
    """
    return p_teuer-p_billig/eta > (1-eta)*gamma/eta


def fahrplan_batterie(z, heat, ev):
    """Netzladung und Entladesperre: teure Viertelstunden mit günstigen früheren paaren.

    Zweck:     Die Batterie lädt in günstigen Viertelstunden Netzstrom und gibt ihn in teuren an das Haus ab.
               Grundlage ist die Bilanz mit WP- und EV-Fahrplan, aber ohne Netzladung.
    Ablauf:
      1. Planzeitpunkte t: Beginn des Zeitraums und täglich 13:00 Uhr. Bekannt sind die Preise bis Ende des
         Tages (Beginn) bzw. bis Ende des Folgetags (13:00 Uhr).
      2. Teure Viertelstunden j des bekannten Zeitraums in absteigender Preisfolge durchgehen. Übersprungen wird j,
         wenn dort kein Netzbezug mehr übrig ist oder j selbst schon Netzladung hat.
      3. Kandidaten i: frühere Viertelstunden ab t ohne Entladung. Die Suche rückwärts endet an der letzten
         PV-Ladung vor j; diese Viertelstunde ist selbst noch Kandidat, frühere nicht. So füllt PV-Strom die
         Batterie nicht zwischen Netzladung und Entladung.
      4. Kandidaten nach Preis aufsteigend: solange netzladen_lohnt(), die größte mögliche Menge verschieben.
      5. Menge eintragen: netz[i] += Menge / eta, Entladung und Inhalt zwischen i und j erhöhen, Sperre setzen.
         Bestehende Paare bleiben bei späteren Planzeitpunkten erhalten.
    Schwellen:
      - netzladen_lohnt(p_i, p_j, eta, gamma) falsch: Abbruch für dieses j, weil teurere Kandidaten folgen.
      - Menge [kWh, die bei j geliefert werden] = Minimum aus vier Grenzen:
          a) übriger Netzbezug in j (rest),
          b) freie Entladeleistung in j: Entladeleistung * 0,25 h - schon geplante Entladung,
          c) freie Ladeleistung in i, umgerechnet auf gelieferte Energie: (Ladeleistung * 0,25 h - PV-Ladung
             - schon geplante Netzladung) * eta,
          d) freie Kapazität zwischen i und j: (Kapazität - höchster Inhalt im Zeitraum) * eta_entladen.
    Eingaben:  BATTERIE_KAPAZITAET_KWH 7,5; BATTERIE_LADELEISTUNG_KW 4,6; BATTERIE_ENTLADELEISTUNG_KW 4,6;
               BATTERIE_WIRKUNGSGRAD_LADEN und _ENTLADEN je Wurzel aus 0,9; PREISBESTANDTEILE_CT_KWH 22,26
    Ergebnis:  zwei Reihen in kWh je Viertelstunde: netz (gewünschte Netzladung) und sperre (Inhalt, der nicht
               entladen werden darf); beide gehen an simulation.py, simulate().
    """
    q, config, b = z["q"], z["config"], z["config"]["battery"]
    r = simulate(q, config, STUFE, heat, ev)
    # Preis: Day-Ahead netto [ct/kWh]; gamma: feste Preisbestandteile [ct/kWh]
    preis, gamma = q.spot_eur_mwh.to_numpy()/10, config["flex"]["surcharge_ct_kwh"]
    eta = b["eta_charge"]*b["eta_discharge"]
    # rest: noch ersetzbarer Netzbezug; inhalt: Batterieinhalt am Ende jeder Viertelstunde [kWh]
    rest, pv_ladung = r.grid_import_kwh.to_numpy().copy(), r.battery_charge_kwh.to_numpy()
    entladung, inhalt = r.battery_discharge_kwh.to_numpy().copy(), r.battery_end_kwh.to_numpy().copy()
    netz, sperre = np.zeros(len(q)), np.zeros(len(q))
    tage = q.date.to_numpy()
    um13 = ((q.local_time.dt.hour == PREISE_AB_H) & (q.local_time.dt.minute == 0)).to_numpy()
    for t in np.append(0, np.flatnonzero(um13)):
        bekannt = np.searchsorted(tage, tage[t]+np.timedelta64(1 if um13[t] else 0, "D"), side="right")
        for j in sorted(range(t, bekannt), key=lambda j: (-preis[j], j)):
            if rest[j] <= EPS or netz[j] > 0:
                continue
            frueher = []
            for i in range(j-1, t-1, -1):
                if entladung[i] <= EPS: frueher.append(i)
                if pv_ladung[i] > EPS: break
            for i in sorted(frueher, key=lambda i: (preis[i], -i)):
                if not netzladen_lohnt(preis[i], preis[j], eta, gamma):
                    break
                menge = min(rest[j], b["discharge_kw"]*DT-entladung[j], (b["charge_kw"]*DT-pv_ladung[i]-netz[i])*eta,
                            (b["capacity_kwh"]-inhalt[i:j].max())*b["eta_discharge"])
                if menge <= EPS:
                    continue
                netz[i] += menge/eta
                rest[j] -= menge
                entladung[j] += menge
                inhalt[i:j] += menge/b["eta_discharge"]
                sperre[i:j] += menge/b["eta_discharge"]
    return netz, sperre


# --- Rechnen und bewerten ---

def rechne(z, optionen, massnahmen):
    """Fahrpläne der gewählten Maßnahmen bilden, gemeinsame Bilanz rechnen und prüfen.

    Zweck:     Ein Fall aus AP5, z. B. "Nur EV" oder "Alles zusammen" (Tabelle MASSNAHMEN).
    Ablauf:
      1. Mit mindestens einer Maßnahme gilt der Heizstab-Schalter aus optionen (in einer Kopie der Konfiguration).
      2. "wp": fahrplan_waermepumpe() mit dem Temperaturband; sonst Raumwärme wie AP4.
      3. "ev": intelligent, manuell oder sofort je nach optionen["ev"]; sonst EV-Ladung wie AP4.
      4. "batterie" und Netzladen an: fahrplan_batterie(); sonst Batterie nach AP4-Regel.
      5. simulate() in Stufe 5 rechnet die gemeinsame Bilanz; validate_scenario() prüft sie.
    Schwellen: Schlägt eine Prüfung fehl: Abbruch mit den Namen der Prüfungen.
    Ergebnis:  Viertelstunden wie simulate() plus Raumtemperatur, das EV-Protokoll und das Prüfergebnis.
    """
    heat, ev, netz, sperre, protokoll = z["heat"], z["ev"], None, None, []
    if massnahmen:
        z = {**z, "config": copy.deepcopy(z["config"])}
        z["config"]["rod"]["enabled"] = optionen["heizstab"]
    if "wp" in massnahmen:
        heat = fahrplan_waermepumpe(z, optionen["band_k"])
    if "ev" in massnahmen:
        if optionen["ev"] == "intelligent":
            ev, protokoll = fahrplan_ev_intelligent(z, heat)
        elif optionen["ev"] == "manuell":
            ev, protokoll = fahrplan_ev_fest(z, optionen["ev_start_h"], optionen["ev_leistung_kw"])
        else:
            ev, protokoll = fahrplan_ev_fest(z, z["config"]["ev"]["arrival_hour"], z["config"]["ev"]["charge_kw"])
    if "batterie" in massnahmen and optionen["netzladen"]:
        netz, sperre = fahrplan_batterie(z, heat, ev)
    r = simulate(z["q"], z["config"], STUFE, heat, ev, netz, sperre)
    for k in ("heat_reference_kwh", "heat_extra_loss_kwh", "room_begin_k", "room_end_k"):
        if k in heat: r[k] = heat[k]
    pruefung = validate_scenario(r, z["config"], {"ev_kwh": z["ev"].ev_demand_kwh.sum(),
                                                 "battery_initial_kwh": z["config"]["battery"]["initial_kwh"]})
    if pruefung.failed:
        raise ValueError("AP5-Prüfung fehlgeschlagen: "+", ".join(x["check"] for x in pruefung.rows if x["status"] == "error"))
    return r, protokoll, pruefung


def kosten_eur(r, gamma):
    """Vorläufige Bezugskosten netto [EUR]: Netzbezug * (Day-Ahead-Preis + gamma); ohne Vergütung und Grundpreis."""
    return float((spot_value_eur(r.grid_import_kwh, r.spot_eur_mwh)+r.grid_import_kwh*gamma/100).sum())


def kennzahlen(r, ap4, z):
    """Eine Tabellenzeile. Der Endstand (Batterie und Gebäudewärme gegenüber AP4, mittlerer Preis des
    Zeitraums) steht getrennt und wird nicht mit den Kosten verrechnet: Gespeichertes ist keine Ersparnis."""
    f, b = z["config"]["flex"], z["config"]["battery"]
    preis = (r.spot_eur_mwh.mean()/10+f["surcharge_ct_kwh"])/100
    theta = float(r.room_end_k.iloc[-1]) if "room_end_k" in r else 0.0
    mehr = lambda neu, alt: float((neu-alt).clip(lower=0).sum())
    netz = float(r.battery_grid_charge_kwh.sum()) if "battery_grid_charge_kwh" in r else 0.0
    endstand = ((r.battery_end_kwh.iloc[-1]-ap4.battery_end_kwh.iloc[-1])*b["eta_discharge"]
                + theta*f["building_kwh_k"]/r.cop_space.mean())
    return {"Netzbezug [kWh]": r.grid_import_kwh.sum(), "Netzspitze [kW]": r.grid_import_kw.max(),
            "Einspeisung [kWh]": r.grid_export_kwh.sum(), "Autarkie [%]": 100*(1-r.grid_import_kwh.sum()/r.load_kwh.sum()),
            "Verschobene Energie [kWh]": mehr(r.ev_kwh, ap4.ev_kwh)+mehr(r.hp_kwh+r.rod_kwh, ap4.hp_kwh+ap4.rod_kwh)+netz,
            "Kosten [EUR]": kosten_eur(r, f["surcharge_ct_kwh"]), "Batterieinhalt Ende [kWh]": r.battery_end_kwh.iloc[-1],
            "Raumtemperatur Ende [°C]": z["config"]["heat_pump"]["indoor_c"]+theta,
            "Wert Endstand gegenüber AP4 [EUR]": endstand*preis}


def rechne_zeitraum(z, optionen):
    """Alle fünf Fälle aus MASSNAHMEN rechnen: Ergebnisreihen, Kennzahlentabelle, EV-Protokoll und Prüfungen."""
    pruefe_optionen(optionen, z["config"])
    reihen, zeilen, protokolle, pruefungen = {}, {}, {}, []
    for name, massnahmen in MASSNAHMEN.items():
        r, protokolle[name], pruefung = rechne(z, optionen, massnahmen)
        reihen[name] = r
        zeilen[name] = kennzahlen(r, reihen["AP4"], z)
        pruefungen += [{"fall": name, **x} for x in pruefung.rows]
    tabelle = pd.DataFrame.from_dict(zeilen, orient="index")
    tabelle.index.name = "Fall"
    return {"reihen": reihen, "tabelle": tabelle, "ev_naechte": protokolle, "pruefungen": pruefungen}
