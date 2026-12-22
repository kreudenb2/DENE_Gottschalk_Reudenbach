# DeNe – Stromkosten eines Einfamilienhauses

Hochschulprojekt DeNe: Stromflüsse eines Einfamilienhauses im Jahr 2025 in Viertelstunden. Haushalt, PV, Batterie, Wärmepumpe, Elektrofahrzeug und Heizstab kommen stufenweise hinzu. Grundlage für Flexibilität (AP5), Kosten (AP6) und Optimierung (AP7).

## Installation

Python 3.9 oder neuer; alle Befehle im Projektordner.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Befehle

```bash
.venv/bin/python -m dene jahr                                    # AP2 bis AP4 rechnen, rund 15 s
.venv/bin/python -m dene ansicht --von 2025-07-21 --bis 2025-07-27  # sechs Stufen für einen Zeitraum
.venv/bin/python -m unittest discover -s tests -v                # Tests, auch mit der echten Mappe
```

`jahr` liest `daten/`, prüft die Daten, rechnet die sechs Stufen, prüft alle Bilanzen und schreibt `ergebnisse/`. `ansicht` liest die gespeicherten Ergebnisse ohne Neurechnung und schreibt SVG und PNG nach `ergebnisse/ansichten/` (nicht versioniert). Bis 14 Tage werden Viertelstunden gezeigt, darüber Tageswerte. Ein reines Enddatum zählt inklusive.

AP1 besteht aus drei eigenständigen Skripten. Sie schreiben ihre PNG nach `ergebnisse/grafiken/`:

```bash
.venv/bin/python AP1/netzentgelte.py
.venv/bin/python AP1/merit_order.py
.venv/bin/python AP1/verbraucherpreise.py
```

Die Eingabewerte stehen oben in jedem Skript (übertragen aus `Datenbasis_MK_KI(3).xlsx`). Die Skripte lesen keine Excel-Datei.

## Eingaben ändern

Alle änderbaren Werte stehen in [dene/eingaben.py](dene/eingaben.py), in AP1 oben in jedem Skript. Jede Eingabe ist mit `# INPUT:` markiert:

```bash
grep -rn "INPUT:" dene AP1
```

Werte, Einheiten und Quellen: [docs/parameter.md](docs/parameter.md). Nach einer Änderung `python -m dene jahr` erneut ausführen.

## Ordner

| Ordner | Inhalt |
| --- | --- |
| `daten/` | Excel-Mappe DeNe AP2–AP4 2025 (wird nur gelesen) |
| `AP1/` | Netzentgelte, Merit Order, Verbraucherpreise |
| `dene/` | Modellcode |
| `tests/` | Tests mit synthetischen Reihen und mit der echten Mappe |
| `docs/` | [Parameter](docs/parameter.md), [Schnittstelle AP5/AP6](docs/schnittstelle.md) |
| `ergebnisse/ap2/` | Datenprüfbericht, Eingaben für AP5 |
| `ergebnisse/ap3/` | Profilvergleich WPuQ mit H25 und H0 |
| `ergebnisse/ap4/` | je Stufe `quarter.csv` und `daily.csv`, `kennzahlen.csv`, `bilanzpruefung.csv`, `stufen.md` |
| `ergebnisse/grafiken/` | `ap3_jahr`, `ap4_jahr`, `ap4_sommertag` (SVG, PNG 300 dpi), AP1-Grafiken |

## Arbeitspakete

| AP | Inhalt | Code | Ergebnisse |
| --- | --- | --- | --- |
| AP1 | Netzentgelte, Merit Order, Verbraucherpreise | `AP1/` | `ergebnisse/grafiken/ap1_*.png` |
| AP2 | Import, Zeitraster, Datenqualität | `dene/importer.py`, `quality.py` | `ergebnisse/ap2/` |
| AP3 | Haushaltslast gegen H25/H0 | `dene/analysis.py` | `ergebnisse/ap3/`, `grafiken/ap3_jahr` |
| AP4 | Sechs kumulative Stufen, Bilanzprüfung | `dene/simulation.py`, `validation.py` | `ergebnisse/ap4/`, `grafiken/ap4_*` |
| AP5 | Flexibilität: Schnittstelle vorbereitet | `dene/reporting.py` (`ap5_eingaben`) | `ergebnisse/ap2/ap5_*` |
| AP6 | Kosten: Tarifschnittstelle vorbereitet | `dene/tariffs.py` | – |
| AP7 | Optimierung: offen | – | – |

Gemeinsam genutzt: `dene/__main__.py` (Einstieg), `eingaben.py`, `config.py`, `views.py`, `plotting.py`, `reporting.py`.

Systemgrenze: nur Raumwärme (einmalige Kalibrierung der Wärmepumpe auf 5.000 kWh/a), kein Trinkwarmwasser, kein Wärmespeicher, kein Fahrzeug-SoC. Lastform 2020, Wetter und Preise 2025. Zeitbasis UTC, Kalender Europe/Berlin.

## Lizenz

Eigener Code unter der [MIT-Lizenz](LICENSE). Daten in `daten/` und externe Quellen behalten ihre jeweiligen Rechte.
