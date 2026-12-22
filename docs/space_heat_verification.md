# Abnahme: ausschließlich Raumwärme

Der in README dokumentierte vollständige Jahresaufruf wurde erfolgreich ausgeführt (Exitcode 0). Ausgabe: `results_space_heat`, Referenz: `results_revision`.

- **58 Tests bestanden**, siehe [Protokoll](space_heat_test_results.txt). Von den vorherigen 49 Tests wurden zwei ausschließlich auf den entfernten thermischen Speicher bezogene Tests gestrichen, die weiteren relevanten Tests angepasst/erhalten und elf neue Tests ergänzt.
- **213 Daten-/Bilanzprüfungen bestanden**, gegenüber 221 zuvor. Thermische Speicherprüfungen entfallen; Raumwärmekalibrierung, Freigabe und zeitgleiche Wärmegrenze werden geprüft.
- AP3, PV und Batterie liefern bei allen gemeinsam vorhandenen numerischen Kennzahlen dieselben Ergebnisse (Toleranz 1e−8). Entfernte Speicherfelder werden nicht als aktive Ergebnisse weitergeführt.
- Je Stufe 35.040 UTC-Viertelstunden, 365 Ortsdaten; identischer Raumwärmebedarf in WP-, EV- und Heizstabstufe. Elektrische und thermische Bilanz geschlossen, WP-Stufe auf 5.000 kWh kalibriert.
- Heizstabeinsatz im echten Jahr vorhanden. Fälle mit Bedarf/Überschuss sowie ohne Raumwärme sind in `heater_operating_cases.csv` ausgewiesen. Zusätzlich konstruierte Tests für zeitgleiche WP-Verdrängung, rückgekoppelten Überschuss, Leistung/Wärmegrenze, Batterievorrang, gesperrte Freigabe, Wirkungsgrad und fehlenden Bedarf bestanden.
- Keine aktiven `dhw_*`-/`thermal_*`-Spalten in Szenario- oder AP5-Datensätzen. Historische Quelle und Änderungsvergleich bleiben nachvollziehbar und unverändert bzw. ausdrücklich historisch gekennzeichnet.
- 58 Grafiken als PNG mit SVG-Pendants; gleiche Achsen und Stufenreihenfolge geprüft. AP3-Jahresgrafik ohne thermische Speicheranzeige visuell kontrolliert.
- Relative Links von Abgabeindex, Grafikwegweiser und Bildunterschriften geprüft.
- Originalmappe und alle Dateien des revidierten Referenzordners anhand vorher protokollierter SHA-256 unverändert.

## Startbefehl

```bash
source .venv/bin/activate
python -m dene --xlsx "/Users/karlreudenbach/Downloads/DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx" --config config.example.json --baseline results_revision --output results_space_heat --von 2025-03-29 --bis 2025-03-30
```

Die Raumwärme steigt von 14.708,37 auf 18.462,94 kWh/a, weil nun das ganze elektrische 5.000-kWh-Budget der WP darauf entfällt. Der Strom der WP-Stufe bleibt deshalb gleich; zeitliche Verteilung und Netzflüsse ändern sich. In der letzten Stufe ergeben sich 4.984,69 kWh WP-Strom und 69,52 kWh Heizstabstrom statt zuvor 4.757,56 und 687,03 kWh. Heizstabwärme verdrängt nun zeitgleiche WP-Wärme; sie kann nicht für späteren Bedarf gespeichert werden. Jahresnetzbezug der letzten Stufe: 6.821,79 statt 6.534,61 kWh. Änderungen vollständig in `heating_boundary_changes.csv`.

Fachliche Grenzen: 5.000 kWh sind eine neue Raumwärme-Szenarioannahme, keine Gebäudemessung. Keine Gebäudespeichermasse, dynamische Raumtemperatur oder Fahrzeug-SoC. Fraunhofer-Feldwerte mit Trinkwasserbereitung sind nur als eingeschränkte Orientierung verwendbar. AP5-Steuerung, AP6-Kosten und Home Assistant bleiben spätere Schritte.
