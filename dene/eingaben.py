"""Alle Werte, die Nutzer ändern dürfen; jede Eingabe trägt einen INPUT-Kommentar.

Nach einer Änderung neu rechnen mit: python -m dene jahr, danach ap5, ap6 und ap7
"""
import math

# --- Photovoltaik ---
# INPUT: PV-Leistung, installiert [kWp]; die PV-Reihe der Mappe (35°, Süd) wird linear skaliert
PV_LEISTUNG_KWP = 10.0

# --- Batterie ---
# INPUT: Batteriekapazität, nutzbar [kWh]
BATTERIE_KAPAZITAET_KWH = 7.5
# INPUT: Batterie-Ladeleistung, AC [kW]
BATTERIE_LADELEISTUNG_KW = 4.6
# INPUT: Batterie-Entladeleistung, AC [kW]
BATTERIE_ENTLADELEISTUNG_KW = 4.6
# INPUT: Batterie-Wirkungsgrad Laden [-]; Wurzel aus 90 % Rundlauf
BATTERIE_WIRKUNGSGRAD_LADEN = math.sqrt(0.9)
# INPUT: Batterie-Wirkungsgrad Entladen [-]; Wurzel aus 90 % Rundlauf
BATTERIE_WIRKUNGSGRAD_ENTLADEN = math.sqrt(0.9)

# --- Wärmepumpe (nur Raumwärme) ---
# INPUT: WP-Jahresstrom zur Kalibrierung des Raumwärmebedarfs in Stufe 3 [kWh/a]
WP_JAHRESSTROM_KWH = 5000.0
# INPUT: Heizgrenze, darunter wird geheizt [°C]
HEIZGRENZE_C = 15.0
# INPUT: Raumtemperatur für Heizgradstunden [°C]
RAUMTEMPERATUR_C = 20.0
# INPUT: COP-Kennlinie als Paare (Außentemperatur [°C], COP [-]); linear interpoliert
COP_KENNLINIE = [[-15, 2.0], [-7, 2.6], [2, 3.3], [7, 4.0], [15, 4.8], [25, 5.2]]
# INPUT: Maximale elektrische WP-Leistung [kW]
WP_MAX_LEISTUNG_KW = 8.0

# --- Elektrofahrzeug ---
# INPUT: EV-Jahresstrecke [km/a]
EV_STRECKE_KM = 10000.0
# INPUT: EV-Verbrauch am Zähler inklusive Ladeverluste [kWh/100 km]
EV_VERBRAUCH_KWH_100KM = 16.3
# INPUT: Anteil der Ladung zu Hause [-]
EV_HEIMLADEANTEIL = 1.0
# INPUT: EV-Ladeleistung [kW]
EV_LADELEISTUNG_KW = 11.0
# INPUT: EV-Ankunft zu Hause, Ortszeit [h]; Viertelstundenraster
EV_ANKUNFT_H = 18
# INPUT: EV-Abfahrt, Ortszeit [h]; Viertelstundenraster
EV_ABFAHRT_H = 7
# INPUT: Fahrtgewicht Werktag [-]
EV_GEWICHT_WERKTAG = 1.0
# INPUT: Fahrtgewicht Wochenende [-]
EV_GEWICHT_WOCHENENDE = 0.6

# --- Heizstab ---
# INPUT: Heizstab freigegeben [True/False]
HEIZSTAB_AKTIV = True
# INPUT: Heizstab-Leistung, elektrisch [kW]
HEIZSTAB_LEISTUNG_KW = 3.0
# INPUT: Heizstab-Wirkungsgrad, Wärme/Strom [-]
HEIZSTAB_WIRKUNGSGRAD = 1.0
# INPUT: Heizstab-Freigabe ab, Ortszeit [h]
HEIZSTAB_START_H = 0.0
# INPUT: Heizstab-Freigabe bis (exklusiv), Ortszeit [h]
HEIZSTAB_ENDE_H = 24.0

# --- Flexibilität AP5: wirkt nur auf python -m dene ap5, nicht auf den Jahreslauf ---
# INPUT: EV-Batteriekapazität, als Energie am Zähler gerechnet [kWh]
EV_BATTERIE_KWH = 79
# INPUT: EV-Ladestand zu Beginn und am Ende, Ziel jeder Ladung [-]
EV_START_LADESTAND = 0.70
# INPUT: EV-Mindestreserve nach jeder Fahrt [-]
EV_MINDESTRESERVE = 0.40
# INPUT: EV-Ladeleistung beim Laden aus der Hausbatterie [kW]
EV_LANGSAM_KW = 4.2
# INPUT: Temperaturband über der Raumtemperatur beim Vorheizen [K]
WP_TEMPERATURBAND_K = 2.2
# INPUT: Wirksame Wärmekapazität des Gebäudes [kWh/K]
GEBAEUDE_WAERMEKAPAZITAET_KWH_K = 12.95
# INPUT: Elektrische WP-Leistung beim Vorheizen, höchstens [kW]
WP_VORHEIZEN_MAX_KW = 2.72
# INPUT: Batterie darf aus dem Netz laden [True/False]
NETZLADEN_AKTIV = True
# INPUT: Preisbestandteile ohne Beschaffung, netto [ct/kWh]; Summe aus AP1/verbraucherpreise.py
PREISBESTANDTEILE_CT_KWH = 22.26
# INPUT: Anteil der Viertelstunden eines Tages, die als günstig gelten [-]
GUENSTIG_ANTEIL = 0.25

# --- Kosten AP6: wirkt nur auf python -m dene ap6; alle Preise netto ---
# INPUT: Tarif, Day-Ahead je Viertelstunde oder fest [dynamisch/fest]
TARIF = "dynamisch"
# INPUT: Netzentgeltvariante nach § 14a EnWG [standard/modul1/modul1+3]
MODUL_14A = "modul1+3"
# INPUT: Energiepreis im festen Tarif [ct/kWh]
ENERGIE_FEST_CT_KWH = 11.39
# INPUT: Vertrieb und Marge [ct/kWh]
VERTRIEB_CT_KWH = 4.45
# INPUT: Messstellenbetrieb [ct/kWh]
MESSSTELLENBETRIEB_CT_KWH = 0.48
# INPUT: Konzessionsabgabe [ct/kWh]
KONZESSIONSABGABE_CT_KWH = 1.60
# INPUT: KWKG-Umlage [ct/kWh]
KWKG_UMLAGE_CT_KWH = 0.28
# INPUT: Umlage für besondere Netznutzung [ct/kWh]
BESONDERE_NETZNUTZUNG_CT_KWH = 1.56
# INPUT: Offshore-Netzumlage [ct/kWh]
OFFSHORE_UMLAGE_CT_KWH = 0.82
# INPUT: Stromsteuer [ct/kWh]
STROMSTEUER_CT_KWH = 2.05
# INPUT: Netzentgelt RheinNetz, Grundpreis [EUR/a]
NETZ_GRUNDPREIS_EUR = 160.0
# INPUT: Netzentgelt RheinNetz, Arbeitspreis [ct/kWh]
NETZ_ARBEITSPREIS_CT_KWH = 5.77
# INPUT: Modul 1, pauschale Entlastung [EUR/a]
MODUL1_PAUSCHALE_EUR = 110.50
# INPUT: Modul 2, Grundpreis des eigenen Zählers [EUR/a]
MODUL2_GRUNDPREIS_EUR = 0.0
# INPUT: Modul 2, Arbeitspreis [ct/kWh]
MODUL2_ARBEITSPREIS_CT_KWH = 2.31
# INPUT: Modul 3, Arbeitspreis Niedriglast [ct/kWh]
MODUL3_NIEDRIG_CT_KWH = 1.73
# INPUT: Modul 3, Arbeitspreis Hochlast [ct/kWh]
MODUL3_HOCH_CT_KWH = 10.34
# INPUT: Modul 3, Niedriglast von und bis (exklusiv), Ortszeit [h]; 23:45 bis 05:45 Uhr
MODUL3_NIEDRIG_H = (23.75, 5.75)
# INPUT: Modul 3, Hochlast von und bis (exklusiv), Ortszeit [h]; 18:00 bis 20:15 Uhr
MODUL3_HOCH_H = (18.0, 20.25)
# INPUT: Modul 3 gilt ab [JJJJ-MM-TT]; vorher Arbeitspreis ohne Zonen
MODUL3_AB = "2025-04-01"
# INPUT: Umsatzsteuer auf den Bezug [-]
UMSATZSTEUER = 0.19
# INPUT: Einspeisevergütung, Teileinspeisung bis 10 kWp, Inbetriebnahme 2023 [ct/kWh]
EINSPEISEVERGUETUNG_CT_KWH = 8.20
# INPUT: PV-Gestehungskosten, nur getrennt ausgewiesen [ct/kWh]
PV_GESTEHUNGSKOSTEN_CT_KWH = 5.10

# --- Optimierung AP7: wirkt nur auf python -m dene ap7 ---
# INPUT: Netzgrenze für den Netzbezug [kW]; None = keine Grenze
AP7_NETZGRENZE_KW = None
# INPUT: Netzgrenzen für den Vergleich der Netzspitze [kW]
AP7_NETZGRENZEN_VERGLEICH_KW = (11, 8, 6)
# INPUT: Netzgrenze der AP7-Fahrweise in der Grafik der Winterwoche [kW]
AP7_NETZGRENZE_GRAFIK_KW = 6
# INPUT: PV-Gestehungskosten für die Sensitivität, niedrig und hoch [ct/kWh]; Mitte: PV_GESTEHUNGSKOSTEN_CT_KWH
AP7_LCOE_SPANNE_CT_KWH = (4.10, 6.90)
