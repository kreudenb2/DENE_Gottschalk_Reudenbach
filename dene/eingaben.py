"""Alle Werte, die Nutzer ändern dürfen; jede Eingabe trägt einen INPUT-Kommentar.

Nach einer Änderung neu rechnen mit: python -m dene jahr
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
