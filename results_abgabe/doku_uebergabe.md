# Übergabe AP2–AP5

Geprüfter Start im Repository:

```bash
.venv/bin/python -m dene.abgabe --xlsx "/Users/karlreudenbach/Downloads/DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx" --output results_abgabe
```

[Abgabeindex](abgabe_index.md). AP2: Herkunft, Raster und Datenqualität in data_checks.md und input_metadata.json. AP3: Haushaltsvergleich und unveränderte Last. AP4: sechs Stufen, Jahresbilanzen, Komponenten- und Betriebsnachweise.

Annahmen: 10 kWp, lineare Skalierung der PV-Reihe je 1 kWp; Batterie 7,5 kWh nutzbar, Lade- und Entladeleistung jeweils separat 4,6 kW. Raumwärme: einmalige WP-Kalibrierung auf 5.000 kWh/a Strom, gleicher Wärmebedarf in Folgestufen. Heizstab maximal 3 kW, zeitgleiche WP-Wärmesubstitution nach Batterieladung, ohne Wärmespeicher. Kein Trinkwarmwasser, keine dynamische Raumtemperatur; Lastform aus 2020, Wetter 2025, Szenarioannahmen statt Gebäudemessung.

## Jahreskennzahlen

Alle Energien in kWh/a, space_heat_kwh ist Wärme.

| Stufe | household_kwh | pv_kwh | grid_import_kwh | grid_export_kwh | hp_kwh | rod_kwh | ev_kwh | space_heat_kwh |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AP3_referenz | 3800.0 | 0.0 | 3800.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| AP4_1_pv | 3800.0 | 10845.027 | 1944.575 | 8989.601 | 0.0 | 0.0 | 0.0 | 0.0 |
| AP4_2_batterie | 3800.0 | 10845.027 | 493.424 | 7377.212 | 0.0 | 0.0 | 0.0 | 0.0 |
| AP4_3_waermepumpe | 3800.0 | 10845.027 | 4521.599 | 6378.59 | 5000.0 | 0.0 | 0.0 | 18462.939 |
| AP4_4_elektrofahrzeug | 3800.0 | 10845.027 | 5799.591 | 6001.126 | 5000.0 | 0.0 | 1630.0 | 18462.939 |
| AP4_5_heizstab | 3800.0 | 10845.027 | 5799.591 | 5641.396 | 4887.357 | 472.373 | 1630.0 | 18462.939 |

## Abbildungen

- [figures/ap3_jahr.svg](figures/ap3_jahr.svg): Haushaltslast im Vergleich mit H25 und H0; 365 Tageswerte. Kernaussage: Einzelhaushalt und geglättete Referenzprofile bei gleicher Jahresenergie vergleichen.
- [figures/ap3_winter.svg](figures/ap3_winter.svg): Haushaltslast im Vergleich mit H25 und H0; 2025-12-04. Kernaussage: Einzelhaushalt und geglättete Referenzprofile bei gleicher Jahresenergie vergleichen. Ortszeit Europe/Berlin; MEZ (UTC+01:00).
- [figures/ap3_sommer.svg](figures/ap3_sommer.svg): Haushaltslast im Vergleich mit H25 und H0; 2025-07-22. Kernaussage: Einzelhaushalt und geglättete Referenzprofile bei gleicher Jahresenergie vergleichen. Ortszeit Europe/Berlin; MESZ (UTC+02:00).
- [figures/ap4_jahr_detail.svg](figures/ap4_jahr_detail.svg): Sechs kumulative Stufen; 2025, kWh/Tag. Kernaussage: Komponentenflüsse und Netzbezug gemeinsam erklären.
- [figures/ap4_jahr_kurz.svg](figures/ap4_jahr_kurz.svg): Netzbezug der sechs Stufen bei identischen Achsen. Kernaussage: Änderung zur Vorstufe; Sommer zeigt PV, Batterie und EV. Wärme anhand Jahreswerten und Betriebsfall beurteilen.
- [figures/ap4_sommer_detail.svg](figures/ap4_sommer_detail.svg): Sechs kumulative Stufen; 22.07.2025, kW je Viertelstunde; Batterie-SoC und Temperatur separat. Kernaussage: Komponentenflüsse und Netzbezug gemeinsam erklären.
- [figures/ap4_sommer_kurz.svg](figures/ap4_sommer_kurz.svg): Netzbezug der sechs Stufen bei identischen Achsen. Kernaussage: Änderung zur Vorstufe; Sommer zeigt PV, Batterie und EV. Wärme anhand Jahreswerten und Betriebsfall beurteilen. Ortszeit Europe/Berlin; EV- und Netzbezugsspitze am 22.07. um 18:00 Uhr MESZ.

## Wärme-Betriebsnachweis

| case | utc | local_time | space_heat_kwh | hp_heat_kwh | rod_heat_kwh | hp_kwh | rod_kwh | pv_kwh | battery_charge_kwh | grid_import_kwh | grid_export_kwh |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Raumwärme und Heizstabeinsatz | 2025-01-13 11:45:00+00:00 | 2025-01-13 12:45:00+01:00 | 1.139 | 0.389 | 0.75 | 0.118 | 0.75 | 1.43 | 0.043 | 0 | 0.425 |
| Kein Raumwärmebedarf bei PV | 2025-01-06 12:15:00+00:00 | 2025-01-06 13:15:00+01:00 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.525 | 0.428 | 0 | 0.0 |

## AP5-Einstieg und offene Punkte

AP4-Regel als unveränderte Vergleichsbasis verwenden: EV lädt ab Ankunft sofort mit maximal 11 kW; Batterie vor Heizstab, Heizstab nur bei zeitgleichem Bedarf und PV-Überschuss. Für AP5 EV-Ladung innerhalb des Anwesenheitsfensters verschieben. Summe der Ladeenergie am Zähler muss je Sitzung bis Abfahrt gleich bleiben, mit 0 ≤ P ≤ 11 kW; außerhalb des Fensters P=0. Beispiel:

| arrival_utc | arrival_local | departure_deadline_utc | departure_deadline_local | effective_horizon_deadline_utc | required_meter_kwh |
| --- | --- | --- | --- | --- | --- |
| 2025-07-22 16:00:00+00:00 | 2025-07-22 18:00:00+02:00 | 2025-07-23 05:00:00+00:00 | 2025-07-23 07:00:00+02:00 | 2025-07-23 05:00:00+00:00 | 5.04 |

Die Sitzung vom Vorabend am 22.07. bis 07:00 zusätzlich berücksichtigen; Fenster nicht an Mitternacht abschneiden. ap5_ev_sessions.csv liefert Fristen und Sollenergie, ap5_inputs.csv die Viertelstundenwerte, ap5_flexibility.json die Restriktionen. Zielgröße und Tarif für AP5 noch festlegen; Optimierung und Kostenrechnung folgen separat. Weitere Detailzeiträume sind über python -m dene --von/--bis in separatem Ausgabeordner abrufbar.

## Prüfungen

213 vorhandene Daten-/Bilanzprüfungen im Jahreslauf bestanden; sechs mal 35.040 Intervalle und 365 lokale Tage, AP3 unverändert, Energie-/Wärmebilanzen und Batteriegrenzen geprüft. Kurzfassungen: genau eine Kurve je Stufe und identische Achsen geprüft.

Sieben direkt betroffene bestehende Tests (test_revision.py) bestanden; keine neuen Tests erforderlich. Keine Lauf- oder Bilanzfehler. Pandas meldete beim Wiedereinlesen gemischte Typen in Quellflag-Spalten; numerische Bilanzdaten und Prüfungen sind davon nicht betroffen. Tagesdetailachsen, Tagesauswahl und EV-Fristen verwenden Europe/Berlin (Sommer MESZ, Winter MEZ).

Ortszeit-Exporte ohne Jahreslauf reproduzieren: `.venv/bin/python -m dene.local_plots`. Nachweis: [Ortszeitprüfung](local_plot_checks.json).
