# DeNe – Abgabe AP2–AP4 und Vorbereitung AP5

[Einstieg: Abgabeindex](results_abgabe/abgabe_index.md) · [Übergabe an die Dokumentations-KI](results_abgabe/doku_uebergabe.md) · [Struktur und Git-Stand](docs/abgabe_vorbereitung.md)

Der geprüfte Jahreslauf 2025 liegt in `results_abgabe/`: sechs kumulative Stufen auf 35.040 Viertelstunden und 365 lokalen Tagen. Referenz: 10 kWp PV, 7,5 kWh nutzbare Batterie, Lade- und Entladeleistung separat jeweils 4,6 kW. 213 Daten-/Bilanzprüfungen bestanden; sieben zuletzt betroffene Tests bestanden. Die sieben Abgabegrafiken liegen ausschließlich als SVG in `results_abgabe/figures/`.

## Starten und reproduzieren

Vom Projektordner aus; Python ≥3.9. Auf einem neuen Rechner:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Geprüfter Startbefehl für die vollständige kompakte Abgabe:

```bash
.venv/bin/python -m dene.abgabe --xlsx "/Users/karlreudenbach/Downloads/DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx" --output results_abgabe
```

Auf anderen Rechnern den Excel-Pfad anpassen. Konfiguration: [config.abgabe.json](config.abgabe.json). Die Mappe wird lesend verwendet und als Snapshot archiviert. Der Befehl benötigt außerdem die Referenzdateien aus `results_space_heat/`; die vorgesehene Commit-Liste enthält diese ausdrücklich. Ein vorhandener Ausgabeordner wird aktualisiert; für neue Varianten einen anderen Ausgabeordner verwenden.

Nur AP3-Tagesplots und AP4-Sommer-Kurzfassung aus vorhandenen CSVs mit Ortszeit Europe/Berlin erneuern, ohne Simulation:

```bash
.venv/bin/python -m dene.local_plots
```

Dieser Export wurde geprüft: EV-Spitze am 22.07.2025 um 18:00 Uhr MESZ, 11 kW Ladeleistung. Netzbezugsspitze der EV-Stufe: rund 5,46 kW. [Ortszeit-Prüfung](results_abgabe/local_plot_checks.json).

Weitere Zeiträume bleiben über die allgemeine CLI abrufbar, beispielsweise `python -m dene --xlsx … --config config.abgabe.json --baseline results_space_heat --output results_detail --von 2025-07-22 --bis 2025-07-22`. Diese CLI rechnet das Jahr und erzeugt zusätzliche Detailansichten. `--scenario`, `--resolution`, `--example`, `--pv-kwp` und `--no-plots` bleiben verfügbar. Interne Zeitbasis UTC, lokaler Kalender Europe/Berlin; DST-Tage haben 92/100 Intervalle.

## Arbeitspakete und Dateien

| Paket | Stand | Quellcode, Dokumentation und Nachweise |
| --- | --- | --- |
| AP1 | Eigenständige vorhandene Berechnungen; in dieser Vorbereitung nicht neu geprüft | `AP1/`: drei Python-Skripte, Eingabewerte und Ausgaben |
| AP2 | Import, Herkunft, Raster und Datenqualität geprüft | `dene/importer.py`, `quality.py`; `results_abgabe/data_checks.md`, `input_metadata.json`, `ap2_quarter.csv`, `ap2_daily.csv` |
| AP3 | Haushaltslast und H25/H0-Vergleiche fertig | `dene/analysis.py`, `plotting.py`, `local_plots.py`; `results_abgabe/AP3_referenz/`, drei `figures/ap3_*.svg` |
| AP4 | Sechs Stufen, Jahresbilanzen, Sommeransichten und Wärme-Betriebsfall fertig | `dene/simulation.py`, `validation.py`; `results_abgabe/AP4_*/`, vier `figures/ap4_*.svg`, `scenario_metrics.csv`, `heater_operating_cases.csv` |
| AP5 | Schnittstelle und Vergleichsregel vorbereitet; Optimierung offen | [Schnittstelle](docs/interface.md); `ap5_inputs.csv`, `ap5_ev_sessions.csv`, `ap5_flexibility.json` in `results_abgabe/` |
| AP6 | Tarif-Schnittstelle vorbereitet; Kostenrechnung offen | `dene/tariffs.py`, Tarifparameter in den Konfigurationen |
| AP7–AP8 | Im aktuellen Python-Abgabestand nicht umgesetzt | Keine Fertigstellung behauptet; weitere Umsetzung separat |

Die Paketzuordnung erfolgt über diese Übersicht, ohne bestehende Verzeichnisse zu verschieben. Gemeinsame Infrastruktur: `dene/__main__.py`, `abgabe.py`, `config.py`, `reporting.py`, `revision.py`, `views.py`. Optionale SharePoint-Anbindung: `graph.py`, [Zugriffshinweise](docs/sharepoint.md).

## Systemgrenze und AP5-Einstieg

Ausschließlich Raumwärme: einmalige Kalibrierung der WP-Stufe auf 5.000 kWh elektrischen Jahresverbrauch als Szenarioannahme; danach identischer Wärmebedarf. Heizstab maximal 3 kW, zeitgleiche WP-Wärmesubstitution bei Freigabe und PV-Überschuss nach Batterieladung. Kein Trinkwarmwasser oder Wärmespeicher; keine dynamische Raumtemperatur und kein Fahrzeug-SoC. Lastform aus 2020, Wetter 2025. [Parameter](docs/parameters.md) und [Systemgrenze für Word](results_abgabe/system_boundary_word.md).

AP5 vergleicht verschobene EV-Ladung mit sofortiger AP4-Ladung. Beispiel: 22.07., 18:00 bis 23.07., 07:00 Uhr Ortszeit, unverändert 5,0402 kWh bis zur Abfahrt, maximal 11 kW. Sitzungen über Mitternacht vollständig betrachten. Zielgröße und Tarif sind noch festzulegen.

## Prüfungen und historische Stände

Aktuelle Nachweise stehen im [Abgabeindex](results_abgabe/abgabe_index.md). Historische Teststände sind in `docs/verification.md`, `revision_verification.md` und `space_heat_verification.md` gekennzeichnet. `results`, `results_revision*` und `results_space_heat` bleiben lokale Alt-/Referenzläufe. Ihre Kennzahlen dürfen nicht als 10-kWp-Abgabe ausgegeben werden.

```bash
DENE_TEST_XLSX="/Users/karlreudenbach/Downloads/DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx" .venv/bin/python -m unittest discover -s tests -v
```

Ohne diese Variable werden Tests gegen die echte Mappe übersprungen. Für reine Dokumentationsänderungen ist kein erneuter Jahreslauf nötig.

## Lizenz und Git-Vorbereitung

Eigener Projektcode steht unter der [MIT-Lizenz](LICENSE), identisch zur vorhandenen GitHub-Lizenz. Fremddaten, Excel-Inhalte, Referenzprofile und externe Quellen behalten ihre jeweiligen Rechte; die MIT-Lizenz vergibt daran keine neuen Rechte.

Die Projektdateien werden auf der bestehenden GitHub-Historie mit initialem MIT-Lizenz-Commit versioniert. Die vorhandene `.gitignore` bleibt unverändert und schließt `results*/` aus; bereits versionierte Ergebnisse bleiben dennoch nachverfolgbar. Die [Dateiliste des ersten Projekt-Commits](docs/first_commit_files.txt) nennt die ausgewählten Dateien ausdrücklich. Die [Vorbereitung](docs/abgabe_vorbereitung.md) dokumentiert den historischen Zustand vor der anschließenden Freigabe von Commit und Push.
