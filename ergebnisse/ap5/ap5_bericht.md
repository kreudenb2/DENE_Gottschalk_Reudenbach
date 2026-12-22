# AP5 – Flexibilitätsmodelle

Verglichen werden je Woche fünf Fälle: AP4 ohne Flexibilität, jede Maßnahme einzeln und alle zusammen. Zeitraum jeweils Montag 07:00 bis Montag 07:00 Uhr, Schrittweite 15 Minuten. Sommer (ab 21.07.2025) und Winter (ab 01.12.2025) sind die Hauptfälle, der Übergang (ab 10.03.2025) ist ein Zusatzfall.

Als Prognose dienen die echten Werte 2025. Das ist eine perfekte Prognose, mit echten Vorhersagen fallen die Vorteile eher kleiner aus. Preise des Folgetags werden erst ab 13:00 Uhr verwendet.

## Regeln und Grenzen

| Komponente | Regel | Grenzen |
| --- | --- | --- |
| Wärmepumpe | Vorheizen bei PV-Überschuss oder in den 25 % günstigsten Viertelstunden des Tages, nur an Tagen mit Heizbedarf. Nach Erreichen der Obergrenze aus, bis 20,0 °C erreicht sind. | 20,0 bis 22,2 °C (Schritt 2,2 K: Bampoulas et al., 2021; nur nach oben: Seifert et al., 2024); 12,95 kWh/K (Karczewski et al., 2022, Gebäude 1, Obergrenze); Vorheizen bis 2,72 kW |
| Elektrofahrzeug | 1. PV-Überschuss, 2. ab 18:00 Uhr freier Inhalt der Hausbatterie, 3. warten, 4. günstigste Viertelstunden bis 07:00 Uhr | 79 kWh (ADAC, ID.3 GTX); Ladestand 40 bis 100 %, Ziel 70 %; 11 kW, aus der Hausbatterie 4,2 kW |
| Batterie | Netzladen, wenn p_teuer − p_billig/η > (1 − η)·γ/η, also 2,47 ct/kWh (Hirth, 2026). PV lädt zuerst, Netzstrom wird bis zur teuren Zeit zurückgehalten. | 7,5 kWh, je 4,6 kW, η = 0,9; keine Einspeisung aus der Batterie |
| Heizstab, PV | unverändert wie AP4 | 3 kW; keine Einspeisegrenze |

Werte ohne Quelle sind Annahmen, siehe `docs/parameter.md`. Das EV wartet nur, wenn nach der nächsten Fahrt mindestens 40 % bleiben und der Solarstrom des Folgetags die fehlende Energie und die nächste Fahrt deckt.

## Ergebnisse

Kosten sind vorläufig: Netzbezug × (Day-Ahead + 22,26 ct/kWh), netto, ohne Einspeisevergütung. Die vollständige Kostenfunktion folgt in AP6. „Endstand“ bewertet Batterieinhalt und Gebäudewärme am Ende gegenüber AP4 mit dem mittleren Wochenpreis. Er ist nicht mit den Kosten verrechnet, denn Gespeichertes ist noch keine Ersparnis.

### Sommer, 21. bis 28.07.2025

| Größe | AP4 | Nur EV | Nur Wärmepumpe | Nur Batterie | Alles |
| --- | ---: | ---: | ---: | ---: | ---: |
| Netzbezug (kWh) | 12,64 | 3,70 | 12,18 | 12,64 | 1,93 |
| Netzspitze (kW) | 5,69 | 5,70 | 5,69 | 5,69 | 1,87 |
| Einspeisung (kWh) | 192,40 | 182,57 | 188,92 | 192,40 | 177,59 |
| Autarkie (%) | 88,4 | 96,6 | 89,1 | 88,4 | 98,3 |
| Verschobene Energie (kWh) | 0,00 | 21,40 | 5,94 | 0,00 | 26,62 |
| Kosten (Euro) | 4,02 | 1,16 | 3,87 | 4,02 | 0,59 |
| Batterieinhalt am Ende (kWh) | 1,47 | 2,63 | 1,79 | 1,47 | 2,94 |
| Raumtemperatur am Ende (°C) | 20,0 | 20,0 | 20,0 | 20,0 | 20,0 |
| Endstand gegenüber AP4 (Euro) | 0,00 | 0,34 | 0,09 | 0,00 | 0,43 |

- Das EV bringt fast die ganze Wirkung: Der Netzbezug sinkt von 12,64 auf 3,70 kWh, weil das Auto Abendsonne und freien Batterieinhalt nutzt.
- Netzladen kommt nicht vor. 12,18 der 12,64 kWh Netzbezug fallen an, während die Batterie schon mit vollen 4,6 kW entlädt. Mehr Inhalt würde dort nicht helfen.
- Das Vorheizen erhöht den WP-Strom von 3,41 auf 6,33 kWh. Knapp die Hälfte der erzeugten Wärme (15,1 von 31,2 kWh) geht zusätzlich verloren. Der Netzbezug sinkt trotzdem um 0,46 kWh, weil dafür PV-Überschuss genutzt wird.
- Nur mit dem EV-Fahrplan steigt die Netzspitze minimal von 5,69 auf 5,70 kW, weil das Auto am 25.07. um 03:00 Uhr mit hoher Leistung nachlädt.

### Winter, 01. bis 08.12.2025

| Größe | AP4 | Nur EV | Nur Wärmepumpe | Nur Batterie | Alles |
| --- | ---: | ---: | ---: | ---: | ---: |
| Netzbezug (kWh) | 209,72 | 209,72 | 216,89 | 213,96 | 218,96 |
| Netzspitze (kW) | 13,03 | 12,42 | 13,03 | 13,03 | 18,50 |
| Einspeisung (kWh) | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 |
| Autarkie (%) | 16,2 | 16,2 | 15,9 | 14,5 | 15,1 |
| Verschobene Energie (kWh) | 0,00 | 31,25 | 67,87 | 42,36 | 119,78 |
| Kosten (Euro) | 70,85 | 68,51 | 71,30 | 68,69 | 67,75 |
| Batterieinhalt am Ende (kWh) | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 |
| Raumtemperatur am Ende (°C) | 20,0 | 20,0 | 21,0 | 20,0 | 21,0 |
| Endstand gegenüber AP4 (Euro) | 0,00 | 0,00 | 1,16 | 0,00 | 1,16 |

- Es gibt keinen PV-Überschuss für das EV. Es verschiebt nur in günstige Nachtstunden und spart 2,34 Euro bei gleichem Netzbezug.
- **Das Vorheizen erhöht Netzbezug (+7,17 kWh) und Kosten (+0,45 Euro).** Das wärmere Gebäude verliert 25,9 kWh Wärme mehr, und das Haus endet 1,0 K wärmer. Rechnet man den Endstand von 1,16 Euro voll an, bliebe ein Vorteil von 0,71 Euro.
- **Netzladen erhöht den Netzbezug um 4,24 kWh** durch Speicherverluste, senkt die Kosten aber um 2,17 Euro. Davon entstehen 1,36 Euro am 03.12. (Preisspitze 35,8 ct/kWh) und 0,62 Euro am 05.12.
- **Alle Maßnahmen zusammen erhöhen die Netzspitze von 13,03 auf 18,50 kW** (04.12., 03:45 Uhr): EV mit 11 kW, Batterie mit 4,6 kW und Wärmepumpe mit 2,72 kW laufen in derselben günstigen Viertelstunde.
- Ohne Vorheizen wäre die Kombination günstiger: 66,40 statt 67,75 Euro bei 213,81 kWh Netzbezug.

### Übergang, 10. bis 17.03.2025 (Zusatzfall)

| Größe | AP4 | Nur EV | Nur Wärmepumpe | Nur Batterie | Alles |
| --- | ---: | ---: | ---: | ---: | ---: |
| Netzbezug (kWh) | 195,75 | 184,66 | 182,73 | 198,88 | 173,34 |
| Netzspitze (kW) | 13,99 | 13,04 | 12,96 | 13,99 | 16,71 |
| Einspeisung (kWh) | 47,21 | 41,32 | 47,85 | 47,21 | 39,39 |
| Autarkie (%) | 41,0 | 43,5 | 42,7 | 40,1 | 45,2 |
| Verschobene Energie (kWh) | 0,00 | 31,25 | 59,22 | 31,31 | 105,20 |
| Kosten (Euro) | 67,52 | 61,95 | 62,13 | 66,80 | 56,35 |
| Batterieinhalt am Ende (kWh) | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 |
| Raumtemperatur am Ende (°C) | 20,0 | 20,0 | 20,0 | 20,0 | 20,0 |
| Endstand gegenüber AP4 (Euro) | 0,00 | 0,00 | 0,00 | 0,00 | 0,00 |

- Hier wirken EV und Wärmepumpe ähnlich stark: −5,57 und −5,39 Euro. Zusammen mit der Batterie sind es −11,17 Euro.
- Das Vorheizen lohnt sich, weil die Wärmepumpe PV-Strom nutzt, den in AP4 der Heizstab verbraucht. Der Heizstab-Strom sinkt von 27,60 auf 4,74 kWh.
- **Netzladen erhöht den Netzbezug um 3,13 kWh** (Speicherverluste) und spart allein nur 0,72 Euro.
- **Die Netzspitze steigt mit allen Maßnahmen von 13,99 auf 16,71 kW**, aus demselben Grund wie im Winter.

## Nächte, in denen das EV gewartet hat

- 14.03.2025 (Freitag auf Samstag): Es fehlten 5,04 kWh, der Ladestand blieb bei 63,6 %. Für Samstag waren 10,81 kWh PV-Überschuss am Auto zu erwarten, nötig waren 8,06 kWh. Das Auto lud am Samstag mit Sonne statt nachts aus dem Netz.
- 25.07.2025 (Freitag auf Samstag), nur im Fall „Nur EV“: Es fehlten 0,42 kWh, am Samstag kamen 34,25 kWh Überschuss. Mit allen Maßnahmen war das Ziel an diesem Abend schon erreicht.
- Winter: keine Nacht, am Folgetag gab es nie genug Solarstrom.

## Vereinfachungen

- Perfekte Prognose für Last, Wetter und PV. Batterieverschleiß und §14a-Dimmen fehlen.
- Das EV lädt stufenlos ohne Mindestleistung. Am Wochenende steht es ganztägig zu Hause, obwohl um 18:00 Uhr eine Fahrt abgebucht wird.
- Lädt das EV nachts aus dem Netz, entlädt sich dabei auch die Hausbatterie (Regel aus AP4). Der Haushalt bezieht dann später mehr Netzstrom.
- Das Gebäude ist ein einziger Wärmespeicher mit einer Kapazität an der Obergrenze der Literatur. Das Vorheizen wirkt in Wirklichkeit eher schwächer.
- Die Fahrpläne entstehen nacheinander nach festen Regeln, ohne gemeinsame Grenze für die Netzspitze. Das ist Aufgabe von AP7.

## Prüfung und Dateien

- 69 Tests bestanden: 51 bisherige und 18 neue. 501 Bilanz- und Grenzprüfungen der drei Wochen bestanden. Ohne Maßnahmen stimmt AP5 mit AP4 überein.
- Code: `dene/flexibilitaet.py` (neu), Erweiterungen in `simulation.py`, `validation.py`, `eingaben.py`, `config.py`, `plotting.py`, `__main__.py`. Tests: `tests/test_ap5.py`.
- Ergebnisse in `ergebnisse/ap5/`: `kennzahlen.csv`, `fahrplaene_*.csv`, `ev_naechte.csv`, `bilanzpruefung.csv`.
- Grafiken in `ergebnisse/grafiken/`: `ap5_sommerwoche`, `ap5_winterwoche`, `ap5_uebergangswoche`, `ap5_vergleich`, `ap4_kompakt` (je PNG und SVG).
