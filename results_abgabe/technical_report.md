# DeNe – technischer Bericht AP2 bis AP4

Status: 213 Prüfungen, 0 nicht bestanden. Alle Werte beziehen sich auf das Modelljahr 2025.
**BEISPIELPARAMETER / MODELLANNAHMEN – keine vermessene Gebäudeauslegung. Eingabedaten sind die importierte Arbeitsmappe, keine synthetischen Testreihen.

## Datenzugriff und Herkunft

Datei: `DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx`. SHA-256: `5d292e15ebdb6f7c1d91ad290fa5e7a41061ef26335895c968de1a1a7c81b5da`.
Tatsächlicher Zugriffsweg: `local_download`; lokaler Snapshot siehe `input_metadata.json`.
SharePoint-Herkunftslink: nicht bereitgestellt; Hochschulanmeldung nicht verfügbar.
Die Quelle wurde ausschließlich gelesen; Ergebnisdateien liegen separat.

Modelljahr **2025**: Lastform **WPuQ Version 2.0, Messjahr 2020**, `2020_data_15min.hdf5`, **SFH20 / HOUSEHOLD**, 35.136 Viertelstunden im UTC-Messjahr.
Spotpreisjahr **2025**, Wetterjahr **2025** (DWD Köln/Bonn; PVGIS-Vergleich 2025).
Die in der Mappe zugeordneten Werte werden übernommen und nicht zeitlich neu verschoben.
Datenlogbuch Zeilen 58–64 und alle 365 Zuordnungen sind in `provenance.json` und `reference_day_mapping.csv` exportiert.
Geprüft sind dokumentierte Herkunft, Zuordnungsbeispiele und Quelltageslängen; der HDF5-Rohdatensatz wurde nicht erneut abgeglichen. Quelle: [WPuQ](https://doi.org/10.5281/zenodo.5642902).

## AP2 und AP3

UTC ist der technische Schlüssel. Ortsdatum wird über Europe/Berlin abgeleitet. Sommer-/Winterzeit ergeben 92/100 Intervalle; der Zeitabstand bleibt 15 Minuten.
Die separate Jahreswertezeile ist kein 366. Tag. Tagesenergien werden unabhängig summiert, Temperaturen zeitgewichtet aus gleich langen Intervallen gemittelt.
Negative und Nullpreise sind gültig; fehlende Werte werden separat geprüft. Der Stundenproduktnachweis prüft Raster und vier gleiche Werte, nicht die externe Rohpreisdatei.

WPuQ ist reine Haushaltslast; H25 der primäre, H0 der ergänzende Formvergleich. Alle haben vorgegeben 3.800 kWh/a.
`comparisons.csv` enthält Tages-MAE, Monatsanteile in Prozentpunkten und Referenzbewertungen; `load_peaks.csv`, Saison-/Tagtypmittel und Tagesgangtabellen ergänzen die Beurteilung.
Die Tages-MAE beträgt im aktuellen Lauf:

| Vergleich | MAE kWh/Tag |
| --- | --- |
| h25_kwh daily_MAE_kwh | 2.4278 |
| h0_kwh daily_MAE_kwh | 2.2755 |

Größte absolute H25-Monatsanteilsabweichung: **h25_kwh Monatsanteil 01**, **+3.297 Prozentpunkte** (H25 minus WPuQ).
Die Viertelstundenspitzen zeigen deutlich die Glättung der Gruppenprofile:

| Profil | Spitze kW | Ortszeit |
| --- | --- | --- |
| household_kwh | 5.0598 | 2025-05-10T13:45:00+02:00 |
| h25_kwh | 0.8674 | 2025-01-19T18:00:00+01:00 |
| h0_kwh | 0.7621 | 2025-07-06T11:45:00+02:00 |

Ein einzelner Haushalt hat nicht gleichzeitig alle Nutzungen einer Gruppe: ausgeprägte Spitzen und Tagesabweichungen gegenüber geglätteten BDEW-Profilen sind plausibel. Gleiche Jahressummen belegen keine Formtreue.

PV wird bei 1 kWp, 35° und Südausrichtung verglichen. DWD-basierte Umrechnung und PVGIS sind zwei Modellketten; ihre Differenz ist kein Messfehlernachweis.
`pv_unusual_days.csv` zeigt die zehn größten Tagesdifferenzen samt Ersatzintervallen. Ersatzwerte können Auffälligkeiten erklären; eine Kausalität wird nicht aus dem Kennzeichen allein abgeleitet.
Aktueller Jahresvergleich: **1084.50 gegenüber 1166.39 kWh/kWp**, Differenz **-81.88 kWh/kWp (-7.02 %)**.
Von den zehn auffälligsten Tagen enthalten **0** PV-Ergänzungen. Zusätzlich zeigt `pv_replacement_detail` den Tag mit der größten Differenz innerhalb der ergänzten Tage.
Details markieren PV- und Temperaturergänzungen. In den 80 PVGIS-Ersatzintervallen bleiben Strahlungswerte leer; PV-Ertrag und Temperatur sind vollständig.

## Ergebnisse

| Stufe | Verbrauch kWh | PV kWh | Netzbezug kWh | Einspeisung kWh | Eigenverbrauch Anteil | Autarkie Anteil | Netzspitze kW |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AP3_referenz | 3800.0000 | 0.0000 | 3800.0000 | 0.0000 | – | 0.0000 | 5.0598 |
| AP4_1_pv | 3800.0000 | 10845.0268 | 1944.5745 | 8989.6013 | 0.1711 | 0.4883 | 4.9981 |
| AP4_2_batterie | 3800.0000 | 10845.0268 | 493.4239 | 7377.2117 | 0.3198 | 0.8702 | 3.8989 |
| AP4_3_waermepumpe | 8800.0000 | 10845.0268 | 4521.5991 | 6378.5895 | 0.4118 | 0.4862 | 5.5526 |
| AP4_4_elektrofahrzeug | 10430.0000 | 10845.0268 | 5799.5912 | 6001.1264 | 0.4466 | 0.4440 | 16.4287 |
| AP4_5_heizstab | 10789.7308 | 10845.0268 | 5799.5912 | 5641.3956 | 0.4798 | 0.4625 | 16.4287 |

Alle Jahresenergien, Spitzenzeitpunkte mit UTC und Ortszeit sowie Änderungen gegenüber Vorstufe und AP3 stehen in `scenario_metrics.csv`/`.json`.

Eigenverbrauchsquote = (PV − Einspeisung) / PV. Sie enthält Speicherverluste und gegebenenfalls PV-Energie im Endbestand.
Autarkie = 1 − Netzbezug / Verbrauch; Verbrauch = Haushalt + WP + EV + Heizstab, ohne Batterieladeenergie.
Zusätzlich nützlicher PV-Anteil = (PV-Direktverbrauch + Batterieausgang) / PV. Bei PV = 0 sind die PV-Quoten nicht definiert (`null`).
Spitzenleistung ist Intervallenergie / 0,25 h, keine momentane Einschaltspitze. Bei Gleichstand wird der erste Zeitpunkt ausgewiesen.

## Parametrisierung und Betriebsregeln

PV: 10.0 kWp als Beispiel für ein EFH; Skalierung des vorhandenen bereinigten Ertrags. Kein zusätzliches Wechselrichter-Clipping, keine neue Strahlungsmodellierung.
Batterie: nutzbarer DC-Inhalt 7.5 kWh; AC-Lade-/Entladegrenzen 4.6/4.6 kW.
Start leer; Wirkungsgrade je Richtung separat in `parameters.json`. PV deckt zuerst die elektrische Last, dann lädt die Batterie. Restlast wird aus der Batterie gedeckt; Netz deckt den Rest.
Kein Netzladen, keine Selbstentladung/Alterung, keine Mindestleistung. Endzustand frei und vollständig berichtet; keine künstliche Entleerung am Jahresende.
90 % Rundlaufwirkungsgrad ist eine Annahme. Der HTW-SPI (A1 laut Datenlogbuch 93,2 % im 5-kW-Referenzfall) ist eine andere, systembezogene Kennzahl. [HTW](https://solar.htw-berlin.de/studien/stromspeicher-inspektion-2026/).

WP: Raumwärme = max(20.0 °C − Außentemperatur, 0) × 0,25 h × Wärmeverlustkoeffizient, nur unter der Heizgrenze 15.0 °C.
Berechneter Koeffizient: **0.251432 kW/K**. COP wird linear interpoliert, außerhalb der Stützstellen konstant begrenzt.
Der AP1-Ansatz **5000 kWh/a** skaliert den Raumwärmefaktor im WP-Fall ausschließlich für Raumwärme; der Wert ist eine neue Szenarioannahme für diese Systemgrenze. In den Folgestufen bleibt der Wärmebedarf gleich; insbesondere wird nach Heizstabzugabe nicht nachskaliert.
Die Kennlinie ist eine effektive Erzeugerannahme einschließlich pauschal angenommener Hilfsaufwände; Taktung, Abtauung, Vorlauftemperatur und Gebäude-Speichermasse sind nicht separat dynamisch modelliert.
Die Leistungsgrenze führt bei Verletzung zum Abbruch, nicht zu verschwundenem Wärmebedarf.
Erzeugerarbeitszahl = (WP-Wärme + Heizstabwärme) / (WP-Strom + Heizstabstrom), gemessen vor dem Speicher; zusätzlich werden WP allein und Nutzwärmequotient ausgegeben.
Vergleich [Fraunhofer ISE WP-QS](https://www.ise.fraunhofer.de/de/forschungsprojekte/wp-qs-im-bestand.html): Luft/Wasser-Feldwerte 2024 2,6–4,9, Mittel 3,4. Heizstab ist in der Erzeugergrenze enthalten; das ISE-Feld umfasst dagegen auch Trinkwasserbereitung und ist deshalb nur ein eingeschränkt vergleichbarer Orientierungswert; Speicherverluste werden nicht von erzeugter Wärme abgezogen. Wegen pauschaler COP-Annahme ist dies eine Plausibilisierung, keine Feldvalidierung. [Bilanzgrenzen](https://www.ise.fraunhofer.de/content/dam/ise/de/documents/projekte/WP-QS_Schlussbericht.pdf#page=68).

EV: deterministischer Tagesfahrplan mit werktäglichem Gewicht 1.0 und Wochenende 0.6, auf 10000 km/a normiert (konfigurierbar).
Abfahrt 7 Uhr, Ankunft 18 Uhr Ortszeit; Ladefenster von Ankunft bis nächster Abfahrt. Ladung unmittelbar nach Ankunft bis Bedarf gedeckt.
Fahrten und Zählerenergie sind in `ev_trips.csv` dokumentiert. Es wird **kein Fahrzeug-SoC** behauptet: ein zu erfüllender Zählerenergiebedarf wird geführt und vor jeder Abfahrt geprüft. Ein unzureichendes Ladefenster oder Restbedarf am Jahresende führt zum Abbruch.
ADAC-Verbrauch 16.3 kWh/100 km enthält bereits Ladeverluste; keine erneute Wirkungsgradkorrektur. [ADAC](https://www.adac.de/rund-ums-fahrzeug/autokatalog/marken-modelle/vw/vw-id-3/).
MiD liefert den Gruppenvergleich, nicht den individuellen Fahrplan. [MiD 2023](https://www.bmv.de/SharedDocs/DE/Anlage/G/mid-2023-ergebnisbericht.pdf?__blob=publicationFile#page=89).

Heizstab: maximal 3.0 kW elektrisch, Wirkungsgrad 1.0. Nur freigegebene Intervalle mit zeitgleichem Raumwärmebedarf und PV-Überschuss nach Batterieladung sind zulässig.
Zuerst wird der Betrieb mit vollständiger WP-Versorgung berechnet und die Batterie bedient. Der verbleibende Überschuss S begrenzt den zusätzlichen Strombedarf x × (1 − eta/COP) des Heizstabeinsatzes. Zusätzlich gelten x ≤ P_max × 0,25 h und eta × x ≤ Raumwärmebedarf.
Die WP liefert danach nur Raumwärmebedarf − eta × x. Alle Netzflüsse werden aus der tatsächlichen Gesamtlast neu bilanziert. Bei COP = eta benötigt die Substitution keinen zusätzlichen Strom; die Regel verlangt trotzdem einen positiven Ausgangsüberschuss. Fehlende Wärme oder eine verletzte WP-Leistungsgrenze führen zum Abbruch.
Es gibt keinen thermischen Speicher, keine Wärmeentnahmeprofile und keine thermischen Anfangs-/Endzustände. Die gemeinsame Wärmebilanz lautet WP-Wärme + Heizstabwärme = Raumwärmebedarf in jedem Intervall.

Systemgrenze für Word: Das Hausmodell umfasst Haushaltsstrom, PV, elektrische Batterie, temperaturabhängige Raumwärme aus Wärmepumpe und elektrischem Zuheizer sowie EV-Heimladung. Trinkwarmwasser ist ausgeschlossen. Die WP-Stufe wird einmal auf 5.000 kWh elektrischen Jahresverbrauch kalibriert; der daraus abgeleitete Raumwärmebedarf bleibt in den Folgestufen unverändert. Der Heizstab ersetzt ausschließlich zeitgleiche WP-Wärme. Weder thermische Speicherung noch dynamische Raumtemperatur werden abgebildet.

## AP5 und AP6

`ap5_flexibility.json` enthält technische Grenzen. Die Viertelstunden-Datasets enthalten dieselbe UTC-Achse, Ladefenster, Zustände, Bedarfe und Preise für alle Stufen.
`ap6_tariff_template.json` trennt Bezugs-/Einspeisepreise, Arbeitspreise, Grundpreise, Rabatte und Messstellenkosten. Das Datenlogbuch einschließlich seiner Tarifgrundlagen wird separat unverändert exportiert.
Vor einer Kostenrechnung sind Bezugstarif, Messkonzept, §-14a-Modul und Einspeisevergütung pro PV-Szenario festzulegen. RheinNetz ersetzt dabei die nationale AP1-Netzentgeltkomponente; keine Doppelzählung.
Spotbewertung: kWh × EUR/MWh / 1000 = EUR. Sie allein ergibt keinen Haushaltstarif. AP4 führt keine Kostenrechnung und keine preis-/prognosebasierte Optimierung durch.

## Dateien und Reproduzierbarkeit

CSV: UTF-8 mit BOM, Komma als Feldtrenner, Punkt als Dezimalzeichen. UTC/Ortszeit mit Offset; Tagesdatum ohne Zeitzone.
`data_dictionary.json` beschreibt Einheiten und Aggregation. Prüfberichte in JSON/CSV/Markdown, Diagramme in PNG/SVG.
`run_manifest.json` hält Softwareversionen, Laufstatus und Dateiliste; nur ein erfolgreicher Lauf ist für die Ergebnisübergabe freigegeben.
