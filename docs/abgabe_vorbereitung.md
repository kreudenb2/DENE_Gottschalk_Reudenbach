# Lokale Abgabevorbereitung

## Erfasster Ausgangsstand

- Arbeitsordner: `/Users/karlreudenbach/DENE`; vor der Vorbereitung kein `.git`, deshalb keine lokale Branch-/Status-/Diff-Auskunft möglich.
- Dateiinventar mit Größen: [dateistand_vor_abgabe.json](dateistand_vor_abgabe.json). Virtuelle Umgebung und Python-Caches sind ausgenommen.
- Vorhandene `.gitignore` wurde weder erstellt noch geändert; sie schließt insbesondere `results*/` aus.
- GitHub lesend abgerufen: `https://github.com/kreudenb2/DENE_Gottschalk_Reudenbach.git`, Branch `main`, HEAD `8c0143a6499ab335d07f15d478425849549847af`, Commit „Initial commit“, 22.12.2026 10:18:10 +0100.
- Remote-Dateibaum enthält ausschließlich `LICENSE` (MIT, Copyright 2026 kreudenb2). Diese Datei wurde unverändert lokal übernommen. Kein eigenständiger widersprüchlicher Lizenztext.
- Der erste Netzwerkabruf scheiterte an DNS in der Sandbox; der freigegebene Abruf war erfolgreich. Temporärer Vergleichsklon außerhalb des Projektordners: `/tmp/dene-remote-review-20261222`.

## Struktur und Zuordnung

| Verzeichnis/Datei | Zweck |
| --- | --- |
| `README.md`, `LICENSE`, `requirements.txt`, `pyproject.toml` | Einstieg, Lizenz, Installation |
| `AP1/` | Eigenständige AP1-Skripte, Werte und vorhandene Ausgaben |
| `dene/` | AP2 Import/Qualität; AP3 Analyse; AP4 Simulation/Validierung; gemeinsame CLI und Exporte; AP5/AP6-Schnittstellen |
| `config.abgabe.json`, `config.example.json` | Aktuelle 10-kWp-/7,5-kWh-Abgabe bzw. historisches Raumwärmebeispiel |
| `docs/` | Parameter, Schnittstellen, Prüfprotokolle, Vorbereitung |
| `tests/` | Vorhandene Funktions-/Integrationsprüfungen |
| `results_abgabe/` | Geprüfte aktuelle AP2–AP4-Abgabe, sieben SVGs, CSVs, Prüfberichte und AP5-Übergabe |
| `results_space_heat/` | Referenz des aktuellen Abgabebefehls; fünf notwendige Dateien in Commit-Liste |
| `results/`, `results_revision*` | Historische lokale Läufe; nicht für den geplanten kompakten Commit ausgewählt |

Keine Datei wurde verschoben. Startbefehle und bestehende lokale Pfade bleiben erhalten. Aktueller Einstieg: [Abgabeindex](../results_abgabe/abgabe_index.md). Die AP-Zuordnung und der geprüfte Start stehen im [README](../README.md).

## Vorgesehene Dateien für den ersten Projekt-Commit

Die vollständige, explizite Auswahl steht in [first_commit_files.txt](first_commit_files.txt), eine Datei pro Zeile. Ausgewählt werden:

- Eigener Quellcode, AP1-Dateien, Konfiguration, Installationsdateien und bestehende `.gitignore`.
- README, vorhandene MIT-Lizenz, Dokumentation und Tests.
- Aktuelle Abgabe mit allen Stufendaten, Eingabesnapshot/Herkunft, Prüfberichten und genau sieben SVGs.
- Für den unveränderten Abgabestart erforderliche Referenzdateien: `results_space_heat/scenario_metrics.json`, `parameters.json`, `input_metadata.json`, `AP3_referenz/quarter.csv`; zusätzlich `run_manifest.json` als Herkunftsnachweis.

Nicht ausgewählt: `.venv`, `__pycache__`, `.pyc`, `.DS_Store`, übrige historische Laufdateien, temporärer GitHub-Vergleichsklon. Die Dateien werden lokal nicht gelöscht.

GitHub hat bereits einen initialen Lizenz-Commit. „Erster Projekt-Commit“ bezeichnet deshalb den späteren ersten Commit der eigentlichen Projektdateien auf dieser bestehenden Historie. Kein separates konkurrierendes Initial-Repository angelegt. Beim späteren Einchecken muss die bestehende Remote-Historie zugrunde liegen. Ignorierte Ergebnisdateien müssen gezielt gemäß Liste hinzugefügt werden; weder `git add .` allein noch pauschales Erzwingen sämtlicher lokaler Dateien entspricht dieser Auswahl.

Commit und Push wurden nicht ausgeführt; auch kein Staging. Eigene MIT-Lizenz und Rechte an externen Eingabe-/Referenzdaten sind getrennt zu behandeln.

## Prüfung dieser Vorbereitung

Nur Struktur und Dokumentation geändert; keine Simulation und keine neuen Modelltests erforderlich. Existenz der vorgesehenen Dateien und Links in README, Abgabeindex, Übergabe und dieser Vorbereitung geprüft. Bestehende `.gitignore` anhand SHA-256 unverändert. Lokale LICENSE bytegleich zur Remote-Version. Der bereits geprüfte Jahreslauf bleibt maßgeblich; siehe dortige Prüfberichte. Einzelheiten und Dateigrößen: [preparation_checks.json](preparation_checks.json).
