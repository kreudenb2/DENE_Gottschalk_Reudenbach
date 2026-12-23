"""Alle Werte, die Nutzer ändern dürfen; jede Eingabe trägt einen INPUT-Kommentar.

Platz im Ablauf: config.py liest diese Namen, prüft sie und legt sie als config-Schlüssel ab (load_config()).
Alle Rechenschritte lesen nur config, nie diese Datei direkt. "Wirkt in" nennt Datei und Funktion.
Die Abschnitte Photovoltaik bis Heizstab wirken ab dem Jahreslauf (jahr) und damit in allen späteren Schritten.
ap6 und ap7 lesen die gespeicherten Ergebnisse von jahr und ap5; deshalb nach jeder Änderung neu rechnen.
Das Dashboard (dene/ha_schnittstelle.py) liest diese Datei beim Start des Rechendienstes neu.

Nach einer Änderung neu rechnen mit: python -m dene jahr, danach ap5, ap6 und ap7
"""
import math

# --- Photovoltaik: wirkt ab jahr in allen Schritten und als Startwert im Dashboard ---
# INPUT: PV-Leistung, installiert [kWp]; die PV-Reihe der Mappe (35°, Süd) wird linear skaliert
# Wirkt in: simulation.py, simulate(); flexibilitaet.py, fahrplan_waermepumpe(); optimierung.py, grundlage()
# Größer: mehr PV-Erzeugung, mehr Direktverbrauch und Einspeisung, weniger Netzbezug.
PV_LEISTUNG_KWP = 10.0

# --- Batterie: wirkt ab jahr in allen Schritten; die Kapazität auch als Startwert im Dashboard ---
# INPUT: Batteriekapazität, nutzbar [kWh]
# Wirkt in: simulation.py, simulate(); flexibilitaet.py, fahrplan_batterie(); optimierung.py, plane()
# Größer: mehr PV-Überschuss lässt sich in den Abend verschieben; Grenze für Netzladung in AP5 und AP7.
BATTERIE_KAPAZITAET_KWH = 7.5
# INPUT: Batterie-Ladeleistung, AC [kW]
# Wirkt in: simulation.py, simulate(); flexibilitaet.py, fahrplan_batterie(); optimierung.py, plane()
BATTERIE_LADELEISTUNG_KW = 4.6
# INPUT: Batterie-Entladeleistung, AC [kW]
# Wirkt in: simulation.py, simulate(); flexibilitaet.py, fahrplan_batterie(), fahrplan_ev_intelligent();
#           optimierung.py, plane()
BATTERIE_ENTLADELEISTUNG_KW = 4.6
# INPUT: Batterie-Wirkungsgrad Laden [-]; Wurzel aus 90 % Rundlauf
# Wirkt in: simulation.py, simulate(); flexibilitaet.py, fahrplan_batterie(); optimierung.py, plane()
# Kleiner: mehr Verluste; Netzladen lohnt dann erst bei größerem Preisabstand (flexibilitaet.py, netzladen_lohnt()).
BATTERIE_WIRKUNGSGRAD_LADEN = math.sqrt(0.9)
# INPUT: Batterie-Wirkungsgrad Entladen [-]; Wurzel aus 90 % Rundlauf
# Wirkt in: simulation.py, simulate(); flexibilitaet.py, fahrplan_batterie(), fahrplan_ev_intelligent();
#           optimierung.py, plane()
BATTERIE_WIRKUNGSGRAD_ENTLADEN = math.sqrt(0.9)

# --- Wärmepumpe (nur Raumwärme): wirkt ab jahr in allen Schritten ---
# INPUT: WP-Jahresstrom zur Kalibrierung des Raumwärmebedarfs in Stufe 3 [kWh/a]
# Wirkt in: simulation.py, heat_demand(); daraus Raumwärme und Wärmeverlust H für AP5 und AP7
# Größer: mehr Raumwärme in jeder Viertelstunde und größeres H (Gebäude kühlt schneller ab).
WP_JAHRESSTROM_KWH = 5000.0
# INPUT: Heizgrenze, darunter wird geheizt [°C]
# Wirkt in: simulation.py, heat_demand(); optimierung.py, waerme_verschoben()
# Größer: mehr Heiztage; die Kalibrierung verteilt dieselben 5.000 kWh auf mehr Stunden.
HEIZGRENZE_C = 15.0
# INPUT: Raumtemperatur für Heizgradstunden [°C]
# Wirkt in: simulation.py, heat_demand(); Anzeige der Raumtemperatur in flexibilitaet.py, kennzahlen() und
#           optimierung.py, endstaende()
RAUMTEMPERATUR_C = 20.0
# INPUT: COP-Kennlinie als Paare (Außentemperatur [°C], COP [-]); linear interpoliert
# Wirkt in: simulation.py, heat_demand() (COP je Viertelstunde für alle Stufen, AP5 und AP7);
#           optimierung.py, waerme_verschoben()
# Höherer COP: weniger WP-Strom je kWh Wärme.
COP_KENNLINIE = [[-15, 2.0], [-7, 2.6], [2, 3.3], [7, 4.0], [15, 4.8], [25, 5.2]]
# INPUT: Maximale elektrische WP-Leistung [kW]
# Wirkt in: simulation.py, simulate() (Abbruch bei Überschreitung); config.py, validate_config()
#           (WP_VORHEIZEN_MAX_KW darf nicht größer sein)
WP_MAX_LEISTUNG_KW = 8.0

# --- Elektrofahrzeug: wirkt ab jahr in allen Schritten ---
# INPUT: EV-Jahresstrecke [km/a]
# Wirkt in: simulation.py, ev_schedule() (Fahrbedarf je Tag, den auch AP5 und AP7 übernehmen)
EV_STRECKE_KM = 10000.0
# INPUT: EV-Verbrauch am Zähler inklusive Ladeverluste [kWh/100 km]
# Wirkt in: simulation.py, ev_schedule()
EV_VERBRAUCH_KWH_100KM = 16.3
# INPUT: Anteil der Ladung zu Hause [-]
# Wirkt in: simulation.py, ev_schedule()
EV_HEIMLADEANTEIL = 1.0
# INPUT: EV-Ladeleistung [kW]
# Wirkt in: simulation.py, ev_schedule(); flexibilitaet.py, fahrplan_ev_fest(), fahrplan_ev_intelligent(),
#           pruefe_optionen(); optimierung.py, plane()
# Größer: AP4 lädt schneller nach Ankunft, die Netzspitze steigt.
EV_LADELEISTUNG_KW = 11.0
# INPUT: EV-Ankunft zu Hause, Ortszeit [h]; Viertelstundenraster
# Wirkt in: simulation.py, ev_schedule(); flexibilitaet.py, _ev_grundlage() (Anwesenheit und Nächte), rechne()
EV_ANKUNFT_H = 18
# INPUT: EV-Abfahrt, Ortszeit [h]; Viertelstundenraster
# Wirkt in: simulation.py, ev_schedule(); flexibilitaet.py, _ev_grundlage(), zeitraum() (Wochen beginnen um diese
#           Uhrzeit); optimierung.py, grundlage() (werktags Mindestladestand zur Abfahrt)
EV_ABFAHRT_H = 7
# INPUT: Fahrtgewicht Werktag [-]
# Wirkt in: simulation.py, ev_schedule()
EV_GEWICHT_WERKTAG = 1.0
# INPUT: Fahrtgewicht Wochenende [-]
# Wirkt in: simulation.py, ev_schedule()
# Kleiner: am Wochenende kürzere Fahrten, werktags entsprechend längere (Jahresstrecke bleibt gleich).
EV_GEWICHT_WOCHENENDE = 0.6

# --- Heizstab: wirkt ab jahr; in ap7 bleibt er immer aus (optimierung.py, ohne_heizstab()) ---
# INPUT: Heizstab freigegeben [True/False]
# Wirkt in: simulation.py, rod_availability(); flexibilitaet.py, standard_optionen() (Startwert AP5);
#           Startwert im Dashboard
HEIZSTAB_AKTIV = True
# INPUT: Heizstab-Leistung, elektrisch [kW]
# Wirkt in: simulation.py, simulate()
HEIZSTAB_LEISTUNG_KW = 3.0
# INPUT: Heizstab-Wirkungsgrad, Wärme/Strom [-]
# Wirkt in: simulation.py, simulate()
HEIZSTAB_WIRKUNGSGRAD = 1.0
# INPUT: Heizstab-Freigabe ab, Ortszeit [h]
# Wirkt in: simulation.py, rod_availability()
HEIZSTAB_START_H = 0.0
# INPUT: Heizstab-Freigabe bis (exklusiv), Ortszeit [h]
# Wirkt in: simulation.py, rod_availability()
HEIZSTAB_ENDE_H = 24.0

# --- Flexibilität: wirkt ab ap5, nicht im Jahreslauf. Einige Werte wirken auch in ap7 und im Dashboard; ---
# --- über die gespeicherten AP5-Fahrpläne zudem auf die Wochenvergleiche von ap6 und ap7.               ---
# INPUT: EV-Batteriekapazität, als Energie am Zähler gerechnet [kWh]
# Wirkt in: flexibilitaet.py, _ev_grundlage(), fahrplan_ev_intelligent(); optimierung.py, anfang(), plane()
EV_BATTERIE_KWH = 79
# INPUT: EV-Ladestand zu Beginn und am Ende, Ziel jeder Ladung [-]
# Wirkt in: flexibilitaet.py, _ev_grundlage() (Ziel); optimierung.py, anfang(), plane() (werktags um 07:00 Uhr
#           und am Horizontende mindestens dieser Anteil)
EV_START_LADESTAND = 0.70
# INPUT: EV-Mindestreserve nach jeder Fahrt [-]
# Wirkt in: flexibilitaet.py, fahrplan_ev_intelligent() (Bedingung für "warten"); optimierung.py, plane()
# Größer: das intelligente Laden wartet seltener auf Sonne und lädt öfter nachts aus dem Netz.
EV_MINDESTRESERVE = 0.40
# INPUT: EV-Ladeleistung beim Laden aus der Hausbatterie [kW]
# Wirkt in: flexibilitaet.py, fahrplan_ev_intelligent() (Stufe 2, Abendsonne und Hausbatterie)
EV_LANGSAM_KW = 4.2
# INPUT: Temperaturband über der Raumtemperatur beim Vorheizen [K]
# Wirkt in: flexibilitaet.py, standard_optionen() -> fahrplan_waermepumpe(); optimierung.py, plane()
#           (Obergrenze von theta); ha_schnittstelle.py, standard() (über 0: Startwert "Vorheizen")
# Größer: das Gebäude speichert mehr Wärme, die Wärmeverluste steigen. 0 schaltet das Vorheizen in AP5 ab.
WP_TEMPERATURBAND_K = 2.2
# INPUT: Wirksame Wärmekapazität des Gebäudes [kWh/K]
# Wirkt in: flexibilitaet.py, fahrplan_waermepumpe(); optimierung.py, plane(), optimiere()
# Größer: je Kelvin mehr speicherbare Wärme, die Raumtemperatur ändert sich langsamer.
GEBAEUDE_WAERMEKAPAZITAET_KWH_K = 12.95
# INPUT: Elektrische WP-Leistung beim Vorheizen, höchstens [kW]
# Wirkt in: flexibilitaet.py, fahrplan_waermepumpe(); optimierung.py, plane() (dort Grenze der WP überhaupt)
WP_VORHEIZEN_MAX_KW = 2.72
# INPUT: Batterie darf aus dem Netz laden [True/False]
# Wirkt in: flexibilitaet.py, standard_optionen() -> rechne() (nur dann fahrplan_batterie()); Startwert im Dashboard
NETZLADEN_AKTIV = True
# INPUT: Preisbestandteile ohne Beschaffung, netto [ct/kWh]; Summe aus AP1/verbraucherpreise.py
# Wirkt in: flexibilitaet.py, fahrplan_batterie() (gamma in netzladen_lohnt()), kennzahlen() (vorläufige Kosten)
# Größer: Netzladen braucht einen größeren Preisabstand, weil Verluste den vollen Endpreis kosten.
PREISBESTANDTEILE_CT_KWH = 22.26
# INPUT: Anteil der Viertelstunden eines Tages, die als günstig gelten [-]
# Wirkt in: flexibilitaet.py, lade_jahr() (Spalte guenstig für fahrplan_waermepumpe())
# Größer: die Wärmepumpe heizt in mehr Viertelstunden mit Netzstrom vor.
GUENSTIG_ANTEIL = 0.25

# --- Kosten: wirkt in ap6, ap7 und im Dashboard, nicht in jahr und ap5; alle Preise netto ---
# INPUT: Tarif, Day-Ahead je Viertelstunde oder fest [dynamisch/fest]
# Wirkt in: kosten.py, bezugspreis() als Vorgabe ohne Angabe: in ap7 und als Startwert im Dashboard.
#           ap6 ohne Angaben rechnet ohnehin beide Tarife; mit nur --modul gilt dieser Tarif.
TARIF = "dynamisch"
# INPUT: Netzentgeltvariante nach § 14a EnWG [standard/modul1/modul1+3]
# Wirkt in: kosten.py, bezugspreis(), kosten() als Vorgabe ohne Angabe: in ap7 und als Startwert im Dashboard.
#           ap6 ohne Angaben rechnet ohnehin alle Varianten; mit nur --tarif gilt diese Variante.
MODUL_14A = "modul1+3"
# INPUT: Energiepreis im festen Tarif [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (nur Tarif fest)
ENERGIE_FEST_CT_KWH = 11.39
# INPUT: Vertrieb und Marge [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (Summe der Abgaben, alle sieben zusammen 11,24 ct/kWh)
VERTRIEB_CT_KWH = 4.45
# INPUT: Messstellenbetrieb [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (Summe der Abgaben)
MESSSTELLENBETRIEB_CT_KWH = 0.48
# INPUT: Konzessionsabgabe [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (Summe der Abgaben)
KONZESSIONSABGABE_CT_KWH = 1.60
# INPUT: KWKG-Umlage [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (Summe der Abgaben)
KWKG_UMLAGE_CT_KWH = 0.28
# INPUT: Umlage für besondere Netznutzung [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (Summe der Abgaben)
BESONDERE_NETZNUTZUNG_CT_KWH = 1.56
# INPUT: Offshore-Netzumlage [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (Summe der Abgaben)
OFFSHORE_UMLAGE_CT_KWH = 0.82
# INPUT: Stromsteuer [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (Summe der Abgaben)
STROMSTEUER_CT_KWH = 2.05
# INPUT: Netzentgelt RheinNetz, Grundpreis [EUR/a]
# Wirkt in: kosten.py, grundpreis()
NETZ_GRUNDPREIS_EUR = 160.0
# INPUT: Netzentgelt RheinNetz, Arbeitspreis [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (standard, modul1 und Normalzone von modul1+3), ap1_vergleich();
#           optimierung.py, sensitivitaeten()
NETZ_ARBEITSPREIS_CT_KWH = 5.77
# INPUT: Modul 1, pauschale Entlastung [EUR/a]
# Wirkt in: kosten.py, grundpreis() (modul1 und modul1+3)
MODUL1_PAUSCHALE_EUR = 110.50
# INPUT: Modul 2, Grundpreis des eigenen Zählers [EUR/a]
# Wirkt in: kosten.py, grundpreis() (nur kosten_modul2())
MODUL2_GRUNDPREIS_EUR = 0.0
# INPUT: Modul 2, Arbeitspreis [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (nur kosten_modul2())
MODUL2_ARBEITSPREIS_CT_KWH = 2.31
# INPUT: Modul 3, Arbeitspreis Niedriglast [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (modul1+3), ap1_vergleich(); optimierung.py, sensitivitaeten()
# Kleiner: Laden in der Nacht wird günstiger; die Optimierung verschiebt mehr dorthin.
MODUL3_NIEDRIG_CT_KWH = 1.73
# INPUT: Modul 3, Arbeitspreis Hochlast [ct/kWh]
# Wirkt in: kosten.py, bezugspreis() (modul1+3), ap1_vergleich(); optimierung.py, sensitivitaeten()
MODUL3_HOCH_CT_KWH = 10.34
# INPUT: Modul 3, Niedriglast von und bis (exklusiv), Ortszeit [h]; 23:45 bis 05:45 Uhr
# Wirkt in: kosten.py, tarifzone(), ap1_vergleich()
MODUL3_NIEDRIG_H = (23.75, 5.75)
# INPUT: Modul 3, Hochlast von und bis (exklusiv), Ortszeit [h]; 18:00 bis 20:15 Uhr
# Wirkt in: kosten.py, tarifzone(), ap1_vergleich()
MODUL3_HOCH_H = (18.0, 20.25)
# INPUT: Modul 3 gilt ab [JJJJ-MM-TT]; vorher Arbeitspreis ohne Zonen
# Wirkt in: kosten.py, tarifzone(), ap1_vergleich()
MODUL3_AB = "2025-04-01"
# INPUT: Umsatzsteuer auf den Bezug [-]
# Wirkt in: kosten.py, kosten(); optimierung.py, grundlage() (Planungspreis brutto); Wochenbild im Dashboard
UMSATZSTEUER = 0.19
# INPUT: Einspeisevergütung, Teileinspeisung bis 10 kWp, Inbetriebnahme 2023 [ct/kWh]
# Wirkt in: kosten.py, kosten(); optimierung.py, plane() (Erlös und Untergrenze des Planungspreises)
# Größer: Einspeisen lohnt mehr; Eigenverbrauch und Netzladen verlieren an Wert.
EINSPEISEVERGUETUNG_CT_KWH = 8.20
# INPUT: PV-Gestehungskosten, nur getrennt ausgewiesen [ct/kWh]
# Wirkt in: kosten.py, jahreskosten() (Zusatzspalte, nicht in den Kosten); optimierung.py, sensitivitaeten()
PV_GESTEHUNGSKOSTEN_CT_KWH = 5.10

# --- Optimierung: wirkt in ap7; die Netzgrenzen auch im Dashboard ---
# INPUT: Netzgrenze für den Netzbezug [kW]; None = keine Grenze
# Wirkt in: __main__.py, ap7() -> optimierung.py, plane() (Obergrenze des Bezugs); Startwert im Dashboard
# Kleiner: die Netzspitze sinkt, die Kosten steigen; zu klein macht den Plan unlösbar.
AP7_NETZGRENZE_KW = None
# INPUT: Netzgrenzen für den Vergleich der Netzspitze [kW]
# Wirkt in: __main__.py, ap7() (Tabelle netzgrenze.csv); Auswahlliste im Dashboard (ha_schnittstelle.py, optionen())
AP7_NETZGRENZEN_VERGLEICH_KW = (11, 8, 6)
# INPUT: Netzgrenze der AP7-Fahrweise in der Grafik der Winterwoche [kW]
# Wirkt in: __main__.py, ap7() (Grafik ap7_winterwoche)
AP7_NETZGRENZE_GRAFIK_KW = 6
# INPUT: PV-Gestehungskosten für die Sensitivität, niedrig und hoch [ct/kWh]; Mitte: PV_GESTEHUNGSKOSTEN_CT_KWH
# Wirkt in: __main__.py, ap7() -> optimierung.py, sensitivitaeten()
AP7_LCOE_SPANNE_CT_KWH = (4.10, 6.90)
