"""AP8: Schnittstelle für Home Assistant. Rechnet Referenz (AP4), Regeln (AP5) und Optimierung (AP7).

Platz im Ablauf: letzter Schritt; nutzt simulation.py, flexibilitaet.py, optimierung.py, kosten.py und
plotting.py unverändert. Die Integration in homeassistant/config/custom_components/dene ruft nur dienst() auf.
szenario(einstellungen) rechnet eine Woche mit gleichem Anfangsstand und gibt Kennzahlen, Viertelstunden und
das Wochenbild zurück; ohne Home Assistant testbar. eingaben.py bleibt unverändert: Änderungen wirken auf eine
Kopie der Konfiguration. Ändern sich PV oder Batterie, wird der AP4-Jahreslauf neu gerechnet.
Home Assistant kann pandas, scipy und matplotlib nicht laden; deshalb bietet dienst() dieselben
Funktionen über HTTP an (python -m dene.ha_schnittstelle, nur im internen Docker-Netz).
"""
import copy
import math
import tempfile
import threading
from pathlib import Path
import numpy as np
import pandas as pd
from . import flexibilitaet as flex, optimierung as opt
from .config import load_config, pruefe_tarif, TARIFE, MODULE
from .importer import DT, TZ, import_workbook
from .kosten import bezugspreis, KOSTEN
from .simulation import simulate

MAPPE = Path(__file__).resolve().parent.parent/"daten"/"DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx"
PV_BEREICH_KWP, BATTERIE_BEREICH_KWH = (0.0, 15.0), (0.0, 15.0)    # Bedienbereich im Dashboard [kWp], [kWh]
WP_MODI, EV_MODI, OPTIMIERT = ("normal", "vorheizen", "optimiert"), ("sofort", "intelligent", "optimiert"), "optimiert"
WOCHENNAMEN = {"sommer": "Sommer", "winter": "Winter", "uebergang": "Übergang"}
VARIANTEN = ("Referenz", "Regeln", "Optimierung")
# _lock: nur eine Rechnung gleichzeitig; _speicher: einmal geladene Mappe und der letzte AP4-Jahreslauf
_lock, _speicher = threading.Lock(), {}


# --- Einstellungen ---

def standard(config=None):
    """Startwerte aus eingaben.py; Woche Winter, Regeln wie AP5 'Alles zusammen'.

    Wärmepumpe "vorheizen", wenn WP_TEMPERATURBAND_K > 0, sonst "normal"; EV wie flexibilitaet.py,
    standard_optionen() ("intelligent").
    """
    c = config or load_config()
    return {"woche": "winter", "pv_kwp": float(c["pv"]["kwp"]), "batterie_kwh": float(c["battery"]["capacity_kwh"]),
            "wp_modus": "vorheizen" if c["flex"]["band_k"] > 0 else "normal", "ev_modus": flex.standard_optionen(c)["ev"],
            "heizstab": bool(c["rod"]["enabled"]), "netzladen": bool(c["flex"]["grid_charging"]),
            "netzgrenze_kw": c["opt"]["grid_limit_kw"], "tarif": c["tariff"]["name"], "modul": c["tariff"]["module"]}


def optionen(config=None):
    """Startwerte, Auswahllisten (Wert, Anzeige) und Bereiche für das Dashboard."""
    c = config or load_config()
    netz = [(None, "ohne")]+[(float(kw), f"{kw:g} kW".replace(".", ",")) for kw in c["opt"]["grid_limits_kw"]]
    return {"standard": standard(c),
            "auswahl": {"woche": [(w, WOCHENNAMEN.get(w, w)) for w in flex.WOCHEN],
                        "wp_modus": [("normal", "normal"), ("vorheizen", "Vorheizen"), (OPTIMIERT, "optimiert (mit EV und Batterie)")],
                        "ev_modus": [("sofort", "sofort"), ("intelligent", "intelligent"), (OPTIMIERT, "optimiert (mit WP und Batterie)")],
                        "netzgrenze_kw": netz, "tarif": [(t, t) for t in TARIFE], "modul": [(m, m) for m in MODULE]},
            "bereich": {"pv_kwp": PV_BEREICH_KWP, "batterie_kwh": BATTERIE_BEREICH_KWH}}


def pruefe_einstellungen(e, config=None):
    """Fehlende Werte mit Startwerten ergänzen, unzulässige und widersprüchliche mit Meldung abweisen.

    Schwellen: PV und Batterie 0 bis 15 (keine Wahrheitswerte, keine Texte, endlich); Woche, Modi, Tarif und
    Modul aus den erlaubten Listen; Netzgrenze None oder ein Wert aus AP7_NETZGRENZEN_VERGLEICH_KW.
    Widerspruch, wenn nur einer der Modi WP und EV "optimiert" ist, oder wenn beide optimiert sind und der
    Heizstab an oder das Netzladen aus ist (das LP plant ohne Heizstab und mit Netzladen).
    Ergebnis:  vollständige Einstellungen; Fehler als ValueError mit erlaubtem Bereich.
    """
    c = config or load_config()
    unbekannt = set(e)-set(standard(c))
    if unbekannt:
        raise ValueError(f"Unbekannte Einstellung: {', '.join(sorted(unbekannt))}")
    e = {**standard(c), **e}
    if e["woche"] not in flex.WOCHEN:
        raise ValueError(f"Woche '{e['woche']}' ist unzulässig; erlaubt: {', '.join(flex.WOCHEN)}")
    for key, name, (a, b), einheit in (("pv_kwp", "PV-Leistung", PV_BEREICH_KWP, "kWp"),
                                       ("batterie_kwh", "Batteriekapazität", BATTERIE_BEREICH_KWH, "kWh")):
        wert = e[key]
        if isinstance(wert, bool) or not isinstance(wert, (int, float)) or not math.isfinite(wert) or not a <= wert <= b:
            raise ValueError(f"{name} '{wert}' ist unzulässig; erlaubt: {a:g} bis {b:g} {einheit}")
        e[key] = float(wert)
    for key, name, erlaubt in (("wp_modus", "Wärmepumpen-Modus", WP_MODI), ("ev_modus", "EV-Ladeprofil", EV_MODI)):
        if e[key] not in erlaubt:
            raise ValueError(f"{name} '{e[key]}' ist unzulässig; erlaubt: {', '.join(erlaubt)}")
    for key, name in (("heizstab", "Heizstab"), ("netzladen", "Netzladen")):
        if not isinstance(e[key], bool):
            raise ValueError(f"{name} braucht an oder aus (True/False)")
    grenzen = [float(kw) for kw in c["opt"]["grid_limits_kw"]]
    if e["netzgrenze_kw"] is not None and (isinstance(e["netzgrenze_kw"], bool) or e["netzgrenze_kw"] not in grenzen):
        raise ValueError(f"Netzgrenze '{e['netzgrenze_kw']}' ist unzulässig; erlaubt: ohne, "+", ".join(f"{kw:g} kW" for kw in grenzen))
    pruefe_tarif(e["tarif"], e["modul"])
    optimiert = [e["wp_modus"] == OPTIMIERT, e["ev_modus"] == OPTIMIERT]
    if any(optimiert) and not all(optimiert):
        raise ValueError("'optimiert' gilt nur gemeinsam für Wärmepumpe, EV und Batterie: beide Modi auf optimiert stellen")
    if all(optimiert) and e["heizstab"]:
        raise ValueError("Die Optimierung plant ohne Heizstab: Heizstab ausschalten oder Regeln wählen")
    if all(optimiert) and not e["netzladen"]:
        raise ValueError("Die Optimierung plant das Netzladen der Batterie mit: Netzladen einschalten oder Regeln wählen")
    return e


def abgleichen(e, geaendert, config=None):
    """Nach einer Änderung im Dashboard widerspruchsfreie Einstellungen herstellen.

    Zweck:     "optimiert" gilt gemeinsam für WP, EV und Batterie, weil ein LP sie zusammen plant.
    Ablauf:
      1. Wurde WP oder EV auf "optimiert" gestellt: beide optimiert, Heizstab aus, Netzladen an.
      2. Sonst, wenn noch ein Modus optimiert ist und WP, EV, Heizstab oder Netzladen geändert wurde:
         jeder noch optimierte Modus kehrt zum Startwert zurück (WP "vorheizen", EV "intelligent").
         Die gerade gewählte Änderung bleibt, z. B. EV "sofort" mit WP "vorheizen".
      3. Alle anderen Änderungen (Woche, PV, Batterie, Netzgrenze, Tarif, Modul) wirken ohne Anpassung.
      4. pruefe_einstellungen() prüft das Ergebnis.
    Ergebnis:  vollständige, widerspruchsfreie Einstellungen
    """
    c = config or load_config()
    e, s = {**standard(c), **e}, standard(c)
    if geaendert in ("wp_modus", "ev_modus") and e[geaendert] == OPTIMIERT:
        e.update(wp_modus=OPTIMIERT, ev_modus=OPTIMIERT, heizstab=False, netzladen=True)
    elif geaendert in ("wp_modus", "ev_modus", "heizstab", "netzladen") and OPTIMIERT in (e["wp_modus"], e["ev_modus"]):
        for key in ("wp_modus", "ev_modus"):
            if e[key] == OPTIMIERT:
                e[key] = s[key] if s[key] != OPTIMIERT else ("vorheizen" if key == "wp_modus" else "intelligent")
    return pruefe_einstellungen(e, c)


# --- Rechnen ---

def _jahr(config):
    """Mappe nur einmal laden; Wärmebedarf und EV-Fahrten hängen nicht von PV und Batterie ab."""
    if "jahr" not in _speicher:
        _speicher["jahr"] = flex.lade_jahr(import_workbook(MAPPE).quarter, config)
    return _speicher["jahr"]


def _ap4_jahr(jahr, config):
    """AP4-Jahreslauf für die gewählte PV und Batterie; liefert den Batteriestand zu Wochenbeginn."""
    key = (config["pv"]["kwp"], config["battery"]["capacity_kwh"])
    if _speicher.get("ap4_key") != key:
        _speicher["ap4"], _speicher["ap4_key"] = simulate(jahr["q"], config, flex.STUFE, jahr["heat"], jahr["ev"]), key
    return _speicher["ap4"]


def _konfiguration(e):
    """Kopie der Konfiguration mit den Einstellungen; eingaben.py bleibt unverändert."""
    c = copy.deepcopy(load_config())
    c["pv"]["kwp"], c["battery"]["capacity_kwh"] = e["pv_kwp"], e["batterie_kwh"]
    c["tariff"]["name"], c["tariff"]["module"] = e["tarif"], e["modul"]
    c["opt"]["grid_limit_kw"] = e["netzgrenze_kw"]
    return c


def _zeile(r, config):
    """Kennzahlen einer Ergebnisreihe für die Tabelle; Batterie Ende in kWh."""
    k = opt.kennzahlen(r, config)
    return {"Kosten [EUR]": k[KOSTEN], "Netzbezug [kWh]": k["Netzbezug [kWh]"], "Netzspitze [kW]": k["Netzspitze [kW]"],
            "Autarkie [%]": k["Autarkie [%]"], "Einspeisung [kWh]": k["Einspeisung [kWh]"],
            "Batterie Ende [kWh]": float(r.battery_end_kwh.iloc[-1])}


def szenario(einstellungen, bild=True):
    """Referenz (AP4), Regeln (AP5) und Optimierung (AP7) für eine Woche mit gleichem Anfangsstand.

    Zweck:     Eine Rechnung für das Dashboard; alle drei Varianten starten mit demselben Batteriestand.
    Ablauf:
      1. Einstellungen prüfen, Kopie der Konfiguration mit PV, Batterie, Tarif, Modul und Netzgrenze.
      2. Mappe einmal laden; AP4-Jahreslauf für diese PV und Batterie (nur bei neuer Kombination neu).
      3. Woche ab Montag 07:00 Uhr ausschneiden; Batteriestand zu Beginn aus dem Jahreslauf.
      4. Referenz = AP4 Stufe 5. Regeln = AP5 "Alles zusammen" mit den Schaltern Heizstab und Netzladen.
         Optimierung = AP7 mit Netzgrenze; der EV-Stand am Ende gleicht dem am Anfang.
      5. Aktive Auswahl: beide Modi optimiert -> Optimierung; WP vorheizen und EV intelligent -> Regeln;
         sonst "Eigene Auswahl" mit flexibilitaet.py, rechne(): EV immer, WP bei vorheizen, Batterie bei Netzladen.
      6. Kennzahlen je Variante, Einsparung = Kosten Referenz - Kosten aktive Auswahl [EUR], Wochenbild.
    Ergebnis: einstellungen, kennzahlen (je Variante und 'Aktive Auswahl'), einsparung, aktiv (Name der
    Variante), reihen (Viertelstunden je Variante und 'Aktive Auswahl'), bild (PNG-Bytes oder None).
    """
    basis = load_config()
    e = pruefe_einstellungen(dict(einstellungen), basis)
    with _lock:     # nur eine Rechnung gleichzeitig
        c = _konfiguration(e)
        jahr = _jahr(basis)
        ap4 = _ap4_jahr(jahr, c)
        von = pd.Timestamp(flex.WOCHEN[e["woche"]])
        z = flex.zeitraum(jahr, c, von, von+pd.Timedelta(days=7), ap4)
        zc = z["config"]
        reihen = {"Referenz": ap4.loc[z["q"].index]}
        o = {**flex.standard_optionen(zc), "heizstab": e["heizstab"], "netzladen": e["netzladen"]}
        reihen["Regeln"], _, _ = flex.rechne(z, o, ("wp", "ev", "batterie"))
        g = opt.grundlage(z["q"], z["heat"], z["ev"], z["h_kw_k"], zc)
        start = opt.anfang(zc, zc["battery"]["initial_kwh"])
        reihen["Optimierung"], _ = opt.optimiere(g, zc, start, e["netzgrenze_kw"], start["ev_stand"])
        if e["wp_modus"] == OPTIMIERT:
            aktiv = "Optimierung"
        elif e["wp_modus"] == "vorheizen" and e["ev_modus"] == o["ev"]:
            aktiv = "Regeln"
        else:
            aktiv = "Eigene Auswahl"
            massnahmen = ("ev",)+(("wp",) if e["wp_modus"] == "vorheizen" else ())+(("batterie",) if e["netzladen"] else ())
            reihen[aktiv], _, _ = flex.rechne(z, {**o, "ev": e["ev_modus"]}, massnahmen)
        reihen["Aktive Auswahl"] = reihen[aktiv]
        kennzahlen = {name: _zeile(r, zc) for name, r in reihen.items()}
        png = _bild(reihen["Referenz"], reihen["Aktive Auswahl"], zc, aktiv, e) if bild else None
    return {"einstellungen": e, "kennzahlen": kennzahlen, "aktiv": aktiv,
            "einsparung": kennzahlen["Referenz"]["Kosten [EUR]"]-kennzahlen["Aktive Auswahl"]["Kosten [EUR]"],
            "reihen": reihen, "bild": png}


def _bild(ref, aktiv_reihe, config, aktiv, e):
    """Wochenbild mit ap5_woche() aus plotting.py: Netzbezug, EV, Batterie und Preis brutto."""
    from .plotting import ap5_woche
    preis = bezugspreis(ref, config).bezugspreis*(1+config["tariff"]["vat"])
    grenze = e["netzgrenze_kw"] if aktiv == "Optimierung" else None
    with tempfile.TemporaryDirectory() as ordner:
        pfad = Path(ordner)/"woche"
        ap5_woche(ref, aktiv_reihe, pfad, max(1.0, config["battery"]["capacity_kwh"]), f"Aktive Auswahl ({aktiv})",
                  preis, "Preis brutto\n(ct/kWh)", 9.5, grenze)
        return pfad.with_suffix(".png").read_bytes()


def sollwert(reihe, jetzt):
    """Sollwerte in kW für Wochentag und Uhrzeit von jetzt, abgebildet auf die Modellwoche 2025.

    Gewählt wird die letzte Viertelstunde der Woche, die nach Wochentag und Ortszeit nicht nach
    jetzt liegt. So gibt es auch bei Zeitumstellung genau einen Wert: eine doppelte Stunde nimmt
    den ersten Treffer, eine fehlende Stunde die Viertelstunde davor.
    """
    jetzt = pd.Timestamp(jetzt)
    jetzt = (jetzt.tz_localize(TZ) if jetzt.tzinfo is None else jetzt).tz_convert(TZ)
    ort = reihe.index.tz_convert(TZ)
    minute = ort.dayofweek*1440+ort.hour*60+ort.minute
    ziel = jetzt.dayofweek*1440+jetzt.hour*60+jetzt.minute
    i = int(np.argmin((ziel-np.asarray(minute)) % (7*1440)))
    r = reihe.iloc[i]
    return {"zeitpunkt": ort[i].isoformat(), "EV [kW]": float(r.ev_kwh/DT), "Wärmepumpe [kW]": float(r.hp_kwh/DT),
            "Batterie [kW]": float((r.battery_charge_kwh-r.battery_discharge_kwh)/DT), "Heizstab [kW]": float(r.rod_kwh/DT)}


# --- HTTP-Dienst für Home Assistant ---

def dienst(port=8099):
    """JSON über HTTP: GET /optionen, POST /abgleichen, /szenario, /sollwert. Fehler als {'fehler': Text}."""
    import base64
    import json
    from http.server import BaseHTTPRequestHandler, HTTPServer
    letztes = {}

    def ergebnis(e):
        """Letztes Ergebnis wiederverwenden, wenn die Einstellungen gleich sind, sonst neu rechnen."""
        e = pruefe_einstellungen(e)
        if letztes.get("einstellungen") != e:
            letztes.clear()
            letztes.update(szenario(e))
        return letztes

    def antwort(pfad, daten):
        """Antwort je Pfad; unbekannter Pfad -> KeyError (404)."""
        if pfad == "/optionen":
            return optionen()
        if pfad == "/abgleichen":
            return abgleichen(daten["einstellungen"], daten.get("geaendert"))
        if pfad == "/szenario":
            r = ergebnis(daten["einstellungen"])
            return {k: r[k] for k in ("einstellungen", "kennzahlen", "aktiv", "einsparung")} | \
                {"bild": base64.b64encode(r["bild"]).decode()}
        if pfad == "/sollwert":
            return sollwert(ergebnis(daten["einstellungen"])["reihen"]["Aktive Auswahl"], daten.get("jetzt") or pd.Timestamp.now(TZ))
        raise KeyError(pfad)

    class Handler(BaseHTTPRequestHandler):
        """HTTP-Anfragen an antwort() weitergeben und als JSON beantworten."""
        def _senden(self, code, inhalt):
            """Antwort mit Statuscode und JSON-Inhalt schreiben."""
            text = json.dumps(inhalt, ensure_ascii=False, allow_nan=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(text)))
            self.end_headers()
            self.wfile.write(text)

        def _bearbeiten(self, daten):
            """Fehler zu Statuscodes: 404 unbekannter Pfad, 400 falsche Eingabe, 500 interner Fehler."""
            try:
                self._senden(200, antwort(self.path, daten))
            except KeyError as exc:
                self._senden(404 if exc.args == (self.path,) else 400, {"fehler": f"Unbekannte Anfrage oder fehlender Wert: {exc}"})
            except ValueError as exc:
                self._senden(400, {"fehler": str(exc)})
            except Exception as exc:      # verständliche Meldung statt Absturz des Dienstes
                self._senden(500, {"fehler": f"Interner Fehler: {type(exc).__name__}: {exc}"})

        def do_GET(self):
            """GET ohne Daten, etwa /optionen."""
            self._bearbeiten({})

        def do_POST(self):
            """POST mit JSON-Inhalt; ungültiges JSON ergibt 400."""
            laenge = int(self.headers.get("Content-Length") or 0)
            try:
                daten = json.loads(self.rfile.read(laenge) or b"{}")
            except ValueError:
                return self._senden(400, {"fehler": "Anfrage ist kein gültiges JSON"})
            self._bearbeiten(daten)

        def log_message(self, format, *args):
            """Zugriffsprotokoll auf die Standardausgabe (Docker-Log)."""
            print(f"{self.address_string()} {format % args}", flush=True)

    def vorladen():
        """Mappe im Hintergrund laden, damit der Dienst sofort antwortet."""
        with _lock:
            _jahr(load_config())
        print("AP8: Mappe geladen", flush=True)

    threading.Thread(target=vorladen, daemon=True).start()
    print(f"AP8: Dienst bereit auf Port {port}; die Mappe wird im Hintergrund geladen", flush=True)
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    dienst()
