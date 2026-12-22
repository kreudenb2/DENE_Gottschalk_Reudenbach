# Ausgeführte Verifikation

Stand: 21.12.2026. Tatsächlicher Eingabestand: `DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx` aus Downloads, keine synthetische Eingabemappe.

SHA-256: `5d292e15ebdb6f7c1d91ad290fa5e7a41061ef26335895c968de1a1a7c81b5da`.

## Ergebnis

- **42 automatisierte Tests bestanden**, einschließlich 11 Integrationstests gegen die Originalmappe. Testprotokoll: [test-results.txt](test-results.txt).
- **221 Daten- und Bilanzprüfungen bestanden** im dokumentierten Gesamtlauf. Intervallprüfungen beziehen alle 35.040 Zeilen pro Szenario ein.
- Alle sechs Stufen (AP3 und fünf AP4-Stufen) exportieren 35.040 eindeutige UTC-Viertelstunden und 365 lokale Tageswerte.
- **48 Diagramme jeweils als PNG und SVG**: Jahresdarstellungen, vier Beispieltage, zusätzlicher Zeitraum 25.–26. Oktober, Ersatzwert-Detail sowie separate AP3-Vergleiche.
- Originaldatei, protokollierter Hash und lokaler Snapshot stimmen nach dem Lauf überein. Originaldatei unverändert.
- Modulkompilierung erfolgreich; Python-Cache beim separaten Kompilierungscheck nach `/tmp/dene-pycache` umgeleitet, da der macOS-Standardcache im Ausführungssandbox nicht beschreibbar ist.
- Stichproben der Jahres- und Detailplots visuell geprüft.

## Geprüfter Aufruf

```bash
source .venv/bin/activate
python -m dene --xlsx "/Users/karlreudenbach/Downloads/DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx" --config config.example.json --output results --von 2025-10-25 --bis 2025-10-26
```

Exitcode 0; Laufstatus `success` in `results/run_manifest.json`.

```bash
DENE_TEST_XLSX="/Users/karlreudenbach/Downloads/DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx" python -m unittest discover -s tests -v
```

## Grenzen

Die Anlagen-/Betriebsparameter sind als Beispiele gekennzeichnet. Die Testdaten einzelner Unit-Tests sind synthetisch; der vollständige dokumentierte Ergebnislauf verwendet die echte Arbeitsmappe. Die Prüfung belegt Rechenkonsistenz und die dokumentierten Eingabeerwartungen, keine gemessene Gebäudeprognose. Ein direkter Hochschul-Graph-Zugriff konnte mangels genehmigter Anmeldung nicht live getestet werden; seine Weiterleitungs-/Tokenbehandlung wurde ohne Netzwerk mit simulierten Antworten geprüft. SharePoint-Herkunftslink noch nicht bereitgestellt.
