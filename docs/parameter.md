# Parameter

Alle änderbaren Werte stehen in [dene/eingaben.py](../dene/eingaben.py) und sind dort mit `# INPUT:` markiert. Nach einer Änderung neu rechnen: `python -m dene jahr`, danach `ap5` und `ap6`. `dene/config.py` prüft die Werte und bricht bei unzulässigen Angaben ab.

| Größe | Wert | Einheit | Quelle / Begründung |
| --- | --- | --- | --- |
| PV-Leistung | 10 | kWp | Szenarioannahme EFH; PV-Reihe der Mappe (Köln-Deutz, 35°, Süd, je kWp) linear skaliert |
| Batteriekapazität, nutzbar | 7,5 | kWh | Szenarioannahme; Vergleich [HTW Stromspeicher-Inspektion](https://solar.htw-berlin.de/studien/stromspeicher-inspektion-2026/) |
| Lade- / Entladeleistung | 4,6 / 4,6 | kW | Referenzsystem A1 laut Datenlogbuch der Mappe ([HTW](https://solar.htw-berlin.de/studien/stromspeicher-inspektion-2026/)) |
| Wirkungsgrad Laden / Entladen | je √0,9 ≈ 0,949 | – | Annahme 90 % AC-Rundlauf; der HTW-SPI ist eine andere Kennzahl |
| WP-Jahresstrom (Kalibrierung) | 5.000 | kWh/a | AP1-Ansatz; kalibriert einmalig den Raumwärmebedarf in Stufe 3 |
| Heizgrenze | 15 | °C | Annahme; darunter Heizgradstunden |
| Raumtemperatur | 20 | °C | Referenz für Heizgradstunden |
| COP-Kennlinie | −15 °C: 2,0 · −7: 2,6 · 2: 3,3 · 7: 4,0 · 15: 4,8 · 25: 5,2 | – | Effektive Erzeugerkennlinie, linear interpoliert, Randwerte konstant; Plausibilisierung mit [Fraunhofer ISE WP-QS](https://www.ise.fraunhofer.de/de/forschungsprojekte/wp-qs-im-bestand.html) (Luft/Wasser 2,6–4,9) |
| WP-Leistung, max. | 8 | kW el. | Annahme; Überschreitung bricht ab |
| EV-Jahresstrecke | 10.000 | km/a | Annahme; Vergleich [MiD 2023](https://www.bmv.de/SharedDocs/DE/Anlage/G/mid-2023-ergebnisbericht.pdf?__blob=publicationFile#page=89) |
| EV-Verbrauch am Zähler | 16,3 | kWh/100 km | [ADAC, VW ID.3](https://www.adac.de/rund-ums-fahrzeug/autokatalog/marken-modelle/vw/vw-id-3/), inklusive Ladeverluste |
| EV-Heimladeanteil | 1 | – | Annahme: vollständig zu Hause |
| EV-Ladeleistung | 11 | kW | Wallbox, Annahme |
| EV-Ankunft / Abfahrt | 18 / 7 | Uhr Ortszeit | Annahme; Ladefenster über Mitternacht |
| Fahrtgewicht Werktag / Wochenende | 1 / 0,6 | – | Annahme; verteilt die Jahresstrecke auf die Tage |
| Heizstab freigegeben | ja | – | Stufe 5 |
| Heizstab-Leistung | 3 | kW el. | Annahme |
| Heizstab-Wirkungsgrad | 1 | – | Elektrischer Widerstand |
| Heizstab-Freigabe | 0 bis 24 | Uhr Ortszeit | Ganztägig; Start > Ende ergibt ein Fenster über Mitternacht |

## AP5: Grenzen der Flexibilität

Diese Werte wirken nur auf `python -m dene ap5`, nicht auf den Jahreslauf. „Annahme“ heißt: ohne Literaturbeleg gesetzt.

| Komponente | Grenze | Wert | Einheit | Herkunft |
| --- | --- | --- | --- | --- |
| EV | Batteriekapazität | 79 | kWh | ADAC, VW ID.3 GTX; als Energie am Zähler gerechnet (Annahme) |
| EV | Ladestand zu Beginn und am Ende, Ziel jeder Ladung | 70 | % | Annahme |
| EV | Mindestreserve nach jeder Fahrt | 40 | % | Annahme |
| EV | Ladestand, höchstens | 100 | % | Batteriekapazität |
| EV | Ladeleistung voll / aus der Hausbatterie | 11 / 4,2 | kW | Wallbox wie AP4 / Annahme |
| EV | Anwesenheit | werktags 18 bis 7, Sa und So ganztägig | Uhr | Annahme |
| Wärmepumpe | Raumtemperatur | 20,0 bis 22,2 | °C | Temperaturschritt 2,2 K: Bampoulas et al. (2021); Band nur nach oben: Seifert et al. (2024) |
| Wärmepumpe | Wirksame Wärmekapazität des Gebäudes | 12,95 | kWh/K | Karczewski et al. (2022), Gebäude 1; dort die Obergrenze, das Haus speichert also eher weniger |
| Wärmepumpe | Wärmeverlust H | 0,251 | kW/K | aus der AP4-Kalibrierung, zweiter Rückgabewert von `heat_demand()` |
| Wärmepumpe | Leistung beim Vorheizen, höchstens | 2,72 | kW el. | Annahme: höchste WP-Leistung im AP4-Jahreslauf, aufgerundet |
| Wärmepumpe | Günstige Viertelstunden | 25 | % des Tages | Annahme |
| Batterie | Inhalt, Leistung, Wirkungsgrad | wie AP4 | – | siehe oben |
| Batterie | Netzladebedingung | p_teuer − p_billig/η > (1 − η)·γ/η | ct/kWh | Hirth (2026); mit η = 0,9 und γ = 22,26 sind das 2,47 ct/kWh |
| Batterie | Preisbestandteile ohne Beschaffung γ | 22,26 | ct/kWh netto | AP1, `verbraucherpreise.py` |
| Heizstab | Freigabe, Leistung | an, 3 | –, kW | wie AP4 |
| PV | Erzeugung | vorgegeben | – | keine Abregelung, keine Einspeisegrenze (Annahme) |
| Preise | Folgetag bekannt ab | 13 | Uhr | Annahme |

Zulässige Nutzereingaben: Temperaturband 0 bis 2,2 K, EV-Leistung über 0 bis 11 kW, EV-Start 18:00 bis vor 07:00 Uhr (muss bis zur Abfahrt reichen), Zeitraum 1 bis 14 Tage in 2025.

## AP6: Preise und Tarife

Alle Preise netto. Diese Werte wirken nur auf `python -m dene ap6`. „Auftrag“ heißt: im AP6-Auftrag vorgegeben, im Repository nicht belegt; die Quelle im Projektbericht angeben.

| Größe | Wert | Einheit | Herkunft |
| --- | --- | --- | --- |
| Tarif | dynamisch | – | Auswahl `dynamisch` oder `fest` |
| § 14a-Variante | modul1+3 | – | Auswahl `standard`, `modul1` oder `modul1+3` |
| Energie, dynamisch | Day-Ahead je Viertelstunde | ct/kWh | Spotpreise 2025 der Mappe; negative Preise bleiben negativ |
| Energie, fest | 11,39 | ct/kWh | AP1, `verbraucherpreise.py` |
| Vertrieb / Messstellenbetrieb | 4,45 / 0,48 | ct/kWh | AP1, `verbraucherpreise.py` |
| Konzession / KWKG / besondere Netznutzung | 1,60 / 0,28 / 1,56 | ct/kWh | AP1, `verbraucherpreise.py` |
| Offshore / Stromsteuer | 0,82 / 2,05 | ct/kWh | AP1, `verbraucherpreise.py`; alle sieben zusammen 11,24 |
| Netzentgelt, Grund- / Arbeitspreis | 160 / 5,77 | EUR/a, ct/kWh | RheinNetz, Auftrag; ersetzt das bundesweite Netzentgelt aus AP1 (11,02 ct/kWh) |
| Modul 1, Pauschale | 110,50 | EUR/a | RheinNetz, Auftrag |
| Modul 2, Grund- / Arbeitspreis | 0 / 2,31 | EUR/a, ct/kWh | RheinNetz, Auftrag |
| Modul 3, Niedriglast 23:45 bis 05:45 Uhr | 1,73 | ct/kWh | RheinNetz, Auftrag |
| Modul 3, Hochlast 18:00 bis 20:15 Uhr | 10,34 | ct/kWh | RheinNetz, Auftrag |
| Modul 3 gilt ab | 01.04.2025 | – | Auftrag; vorher 5,77 ct/kWh |
| Umsatzsteuer | 19 | % | AP1, `verbraucherpreise.py`; auf die Einspeisevergütung keine (Annahme) |
| Einspeisevergütung | 8,20 | ct/kWh | Auftrag: Teileinspeisung bis 10 kWp, Inbetriebnahme 2023 |
| PV-Gestehungskosten | 5,10 | ct/kWh | Auftrag: LCOE aus AP1, 51,01 EUR/MWh; steht nicht in den AP1-Skripten |

Gegenprobe: Mit 8.800 kWh und gleichmäßigem Verbrauch ergeben die Netzentgelte genau die Beträge in `AP1/netzentgelte.py` (667,76, 557,26, 494,76 und 506,08 EUR/a). `PREISBESTANDTEILE_CT_KWH` (22,26) gilt weiter nur für die AP5-Fahrpläne.

## Feste Werte

Feste Werte in `dene/config.py` (keine Nutzereingaben): Batterie startet leer; Prüftoleranzen der Daten- und Bilanzprüfung (Bilanz 1e−8 kWh).

Eingabedaten: `daten/DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx` mit Haushaltslast [WPuQ](https://doi.org/10.5281/zenodo.5642902) SFH20 (Messjahr 2020), BDEW H25/H0/P25/S25, DWD-Temperatur Köln/Bonn, PV-Ertrag und PVGIS-Vergleich sowie Day-Ahead-Spotpreise 2025. Alle Haushaltsprofile sind auf 3.800 kWh/a normiert.
