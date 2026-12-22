# Revisionsabnahme – 22.12.2026

Die drei Startbefehle am Anfang der README wurden tatsächlich ausgeführt und mit Exitcode 0 abgeschlossen.

- Vorher: 42 Tests bestanden; nach Revision: **49 Tests bestanden**, siehe [Protokoll](revision-test-results.txt).
- Alle drei Läufe: **221 Daten-/Bilanzprüfungen bestanden**, je Stufe 35.040 Viertelstunden und 365 Tageswerte.
- Referenzparameter: **alle verglichenen numerischen Kennzahlen identisch**, größte absolute Differenz 0. Eingabehash identisch. Modellgleichungen und Konfigurationsdatei unverändert.
- Referenzansicht 29.–30.03.2025: 96 und 92 Intervalle; Tagesenergien werden aus genau diesen Intervallen summiert. 100-Intervall-Herbsttag zusätzlich im Test geprüft.
- Variante 0,8 kWp: Zeitraum 11.–13.08.2025, gezielte PV-Tagesansicht mit drei Tagen. PV-Erzeugung exakt 0,16 der 5-kWp-Erzeugung; gleiche Haushaltslast. Flüsse ändern sich wegen zeitlicher Gleichzeitigkeit nicht proportional.
- Wintervoreinstellung: EV-Viertelstundenansicht 04.12.2025 mit 96 Intervallen, ohne Plotexport geprüft.
- Alle kumulativen Diagramme: sechs Stufen in korrekter Reihenfolge; gemeinsame x-/y-Grenzen maschinenlesbar in `overview/*.axes.json` geprüft. Temperatur, SoC und Wärmeinhalt separat.
- Jahresübersicht und Sommerdetail zusätzlich visuell kontrolliert. Alle relativen Links der drei Abgabeindizes zeigen auf vorhandene Dateien.
- P25-/S25-Saisonanteile summieren sowohl für Modell als auch Referenz auf 100 %.
- Sämtliche Dateien des bisherigen Ergebnisordners `results`, die Beispielkonfiguration und die Originalmappe sind anhand ihrer vor Beginn protokollierten SHA-256 unverändert.

## Änderungen

CLI-Auswahl und zusätzliche Ansichtsdateien; Sechs-Stufen-Übersicht und Details; PV-Größenvergleich; AP3-Tagesgang- und PV-Monatsgrafiken; Word-Tabellen mit Änderungen; Komponentennachweise, P25/S25-Kennzahlen und Saisonanteile; relative Abgabeindizes; versionierte AP5-Eingabe-/Restriktionsschnittstelle und EV-Fristen.

Die Stufenauswahl steuert zusätzliche Ansichtsdateien. Vergleichsrechnung und vollständige Kerndatensätze bleiben für alle Stufen erhalten. Der Zusatzexport saisonaler P25/S25-Anteile wurde auf den bereits berechneten, unveränderten Zeitreihen erzeugt und auf Summenkonsistenz geprüft.

## Fachliche offene Punkte

Gebäude-/COP-Parameter und Nutzungsprofile bleiben Beispielannahmen; keine dynamische Gebäudespeichermasse oder Fahrzeug-SoC. AP5 muss Abregelung, Einspeisegrenzen und zusätzliche Betriebsoptionen vor einer Optimierung festlegen. Home Assistant, Kostenrechnung und Tarifentscheidung sind weiter abgegrenzt; keine reale Gerätesteuerung. Der lokale Dateiweg ist ausreichend und geprüft; keine neue Hochschulanmeldung erforderlich.
