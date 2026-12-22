# Parameter

Alle änderbaren Werte stehen in [dene/eingaben.py](../dene/eingaben.py) und sind dort mit `# INPUT:` markiert. Nach einer Änderung neu rechnen: `python -m dene jahr`. `dene/config.py` prüft die Werte und bricht bei unzulässigen Angaben ab.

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

Feste Werte in `dene/config.py` (keine Nutzereingaben): Batterie startet leer; Prüftoleranzen der Daten- und Bilanzprüfung (Bilanz 1e−8 kWh); AP6-Tarifvorlage `TARIF`, deren Werte noch festzulegen sind.

Eingabedaten: `daten/DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx` mit Haushaltslast [WPuQ](https://doi.org/10.5281/zenodo.5642902) SFH20 (Messjahr 2020), BDEW H25/H0/P25/S25, DWD-Temperatur Köln/Bonn, PV-Ertrag und PVGIS-Vergleich sowie Day-Ahead-Spotpreise 2025. Alle Haushaltsprofile sind auf 3.800 kWh/a normiert.
