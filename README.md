# DeNe – Stromkosten eines Einfamilienhauses

Hochschulprojekt DeNe: Stromflüsse eines Einfamilienhauses im Jahr 2025 in Viertelstunden. Haushalt, PV, Batterie, Wärmepumpe, Elektrofahrzeug und Heizstab kommen stufenweise hinzu. Darauf bauen Flexibilität (AP5), Kosten (AP6) und die Optimierung (AP7) auf. AP8 zeigt und bedient das Modell in Home Assistant.

## Installation

Python 3.9 bis 3.12; alle Befehle im Projektordner.

macOS und Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Unter Windows in allen folgenden Befehlen `.venv/bin/python` durch `.venv\Scripts\python` ersetzen.

## Befehle

```bash
.venv/bin/python -m dene jahr                                    # AP2 bis AP4 rechnen, rund 15 s
.venv/bin/python -m dene ansicht --von 2025-07-21 --bis 2025-07-27  # sechs Stufen für einen Zeitraum
.venv/bin/python -m dene ap5                                     # AP5: drei Beispielwochen mit Flexibilität, rund 10 s
.venv/bin/python -m dene ap6                                     # AP6: Kosten für alle Tarife und Varianten, rund 5 s
.venv/bin/python -m dene ap7                                     # AP7: Optimierung, Jahr, Wochen, Sensitivitäten, rund 70 s
.venv/bin/python -m unittest discover -s tests -v                # Tests, auch mit der echten Mappe
```

Dieselben Befehle unter Windows:

```powershell
.venv\Scripts\python -m dene jahr
.venv\Scripts\python -m dene ansicht --von 2025-07-21 --bis 2025-07-27
.venv\Scripts\python -m dene ap5
.venv\Scripts\python -m dene ap6
.venv\Scripts\python -m dene ap7
.venv\Scripts\python -m unittest discover -s tests -v
```

`jahr` liest `daten/`, prüft die Daten, rechnet die sechs Stufen, prüft alle Bilanzen und schreibt `ergebnisse/`. `ansicht` liest die gespeicherten Ergebnisse ohne Neurechnung und schreibt SVG und PNG nach `ergebnisse/ansichten/` (nicht versioniert). Bis 14 Tage werden Viertelstunden gezeigt, darüber Tageswerte. Ein reines Enddatum zählt inklusive.

### AP5 mit eigenen Angaben

```bash
.venv/bin/python -m dene ap5 --woche winter --netzladen aus --temperaturband 1,5
.venv/bin/python -m dene ap5 --von 2025-07-21 --bis 2025-07-28 --ev manuell --ev-start 20:00 --ev-leistung 3,7
```

| Angabe | Erlaubt | Ohne Angabe |
| --- | --- | --- |
| `--woche` | `sommer`, `winter`, `uebergang` | alle drei |
| `--von`, `--bis` | Tage in 2025, 1 bis 14 Tage; gerechnet wird von 07:00 bis 07:00 Uhr | – |
| `--ev` | `sofort`, `manuell`, `intelligent` | `intelligent` |
| `--ev-start`, `--ev-leistung` | nur bei `manuell`: 18:00 bis vor 07:00 Uhr, bis 11 kW | 18:00 Uhr, 11 kW |
| `--netzladen`, `--heizstab` | `an`, `aus` | `dene/eingaben.py` |
| `--temperaturband` | 0 bis 2,2 K | `dene/eingaben.py` |

`ap5` liest die Mappe und die gespeicherten AP4-Ergebnisse. Nur der Lauf ganz ohne Angaben schreibt nach `ergebnisse/ap5/` und `ergebnisse/grafiken/`. Mit eigenen Angaben landet das Ergebnis in `ergebnisse/ansichten/ap5/` (nicht versioniert).

### AP6 mit eigenen Angaben

```bash
.venv/bin/python -m dene ap6 --tarif fest --modul modul1
```

| Angabe | Erlaubt | Ohne Angabe |
| --- | --- | --- |
| `--tarif` | `dynamisch`, `fest` | `dene/eingaben.py` |
| `--modul` | `standard`, `modul1`, `modul1+3` | `dene/eingaben.py` |

`ap6` liest nur die gespeicherten Ergebnisse aus AP4 und AP5. Der Lauf ganz ohne Angaben rechnet alle Kombinationen und schreibt nach `ergebnisse/ap6/` und `ergebnisse/grafiken/`, mit Angaben nach `ergebnisse/ansichten/ap6/` (nicht versioniert).

### AP7 mit eigenen Angaben

```bash
.venv/bin/python -m dene ap7 --woche winter --netzgrenze 6
.venv/bin/python -m dene ap7 --tarif fest --modul modul1
```

| Angabe | Erlaubt | Ohne Angabe |
| --- | --- | --- |
| `--woche` | `sommer`, `winter`, `uebergang`; nur diese Woche, kein Jahr | drei Wochen und Jahr |
| `--tarif` | `dynamisch`, `fest` | `dene/eingaben.py` |
| `--modul` | `standard`, `modul1`, `modul1+3` | `dene/eingaben.py` |
| `--netzgrenze` | Zahl über 0 in kW | `AP7_NETZGRENZE_KW` (keine Grenze) |

`ap7` liest die Mappe sowie die gespeicherten Ergebnisse aus AP4 und AP5 und optimiert mit einem LP im rollierenden Horizont (Verfahren in [docs/schnittstelle.md](docs/schnittstelle.md)). Der Lauf ganz ohne Angaben rechnet Jahr, drei Wochen, Netzgrenzen und Sensitivitäten und schreibt nach `ergebnisse/ap7/` und `ergebnisse/grafiken/`, mit Angaben nach `ergebnisse/ansichten/ap7/` (nicht versioniert). Ist eine Netzgrenze nicht einzuhalten, meldet `ap7` den ersten Planzeitpunkt.

### AP8: Home Assistant

Ein Dashboard in Home Assistant zeigt PV, Batterie, Wärmepumpe, EV und Heizstab und rechnet Referenz (AP4), Regeln (AP5) und Optimierung (AP7) für eine Woche. Start mit Docker Desktop im Ordner `homeassistant/`:

```bash
docker compose up -d --build     # danach http://localhost:8123, Seitenleiste „DeNe“
docker compose down
```

Bedienung, Windows und Mac: [homeassistant/README.md](homeassistant/README.md). Es werden keine Geräte gesteuert.

### AP1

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

Windows: `Select-String -Path dene\*.py, AP1\*.py -Pattern "INPUT:"`

Werte, Einheiten und Quellen: [docs/parameter.md](docs/parameter.md). Nach einer Änderung `python -m dene jahr` erneut ausführen, danach `ap5`, `ap6` und `ap7`. Die Werte im Abschnitt „Flexibilität AP5“ brauchen nur `ap5` bis `ap7`, die im Abschnitt „Kosten AP6“ nur `ap6` und `ap7`, die im Abschnitt „Optimierung AP7“ nur `ap7`.

## Ordner

| Ordner | Inhalt |
| --- | --- |
| `daten/` | Excel-Mappe DeNe AP2–AP4 2025 (wird nur gelesen) |
| `AP1/` | Netzentgelte, Merit Order, Verbraucherpreise |
| `dene/` | Modellcode |
| `tests/` | Tests mit synthetischen Reihen und mit der echten Mappe |
| `docs/` | [Parameter](docs/parameter.md), [Schnittstelle AP5 bis AP8](docs/schnittstelle.md) |
| `homeassistant/` | AP8: `docker-compose.yml`, Konfiguration, Dashboard und Integration für Home Assistant |
| `ergebnisse/ap2/` | Datenprüfbericht, Eingaben für AP5 |
| `ergebnisse/ap3/` | Profilvergleich WPuQ mit H25 und H0 |
| `ergebnisse/ap4/` | je Stufe `quarter.csv` und `daily.csv`, `kennzahlen.csv`, `bilanzpruefung.csv`, `stufen.md` |
| `ergebnisse/ap5/` | `kennzahlen.csv`, `fahrplaene_*.csv`, `ev_naechte.csv`, `bilanzpruefung.csv`, `ap5_bericht.md` |
| `ergebnisse/ap6/` | `jahreskosten.csv`, `modul2_vergleich.csv`, `wochenkosten.csv`, `ap1_vergleich.csv`, `ap6_bericht.md` |
| `ergebnisse/ap7/` | `jahresvergleich.csv`, `wochenvergleich.csv`, `netzgrenze.csv`, `sensitivitaet.csv`, `bilanzpruefung.csv`, `ap7_bericht.md` |
| `ergebnisse/ap8/` | `ap8_bericht.md` |
| `ergebnisse/grafiken/` | `ap3_jahr`, `ap4_jahr`, `ap4_sommertag`, `ap4_kompakt`, `ap5_*`, `ap6_*`, `ap7_*` (SVG, PNG 300 dpi), AP1-Grafiken |

## Arbeitspakete

| AP | Inhalt | Code | Ergebnisse |
| --- | --- | --- | --- |
| AP1 | Netzentgelte, Merit Order, Verbraucherpreise | `AP1/` | `ergebnisse/grafiken/ap1_*.png` |
| AP2 | Import, Zeitraster, Datenqualität | `dene/importer.py`, `quality.py` | `ergebnisse/ap2/` |
| AP3 | Haushaltslast gegen H25/H0 | `dene/analysis.py` | `ergebnisse/ap3/`, `grafiken/ap3_jahr` |
| AP4 | Sechs kumulative Stufen, Bilanzprüfung | `dene/simulation.py`, `validation.py` | `ergebnisse/ap4/`, `grafiken/ap4_*` |
| AP5 | Fahrpläne für Wärmepumpe, EV und Batterie in drei Beispielwochen | `dene/flexibilitaet.py` | `ergebnisse/ap5/`, `grafiken/ap5_*` |
| AP6 | Kosten mit dynamischem und festem Tarif, § 14a Modul 1, 2 und 3 | `dene/kosten.py` | `ergebnisse/ap6/`, `grafiken/ap6_*` |
| AP7 | Kostenminimale Fahrpläne: LP mit rollierendem Horizont, Netzgrenzen, Sensitivitäten | `dene/optimierung.py` | `ergebnisse/ap7/`, `grafiken/ap7_*` |
| AP8 | Home-Assistant-Dashboard mit drei Varianten und Sollwerten | `dene/ha_schnittstelle.py`, `homeassistant/` | `ergebnisse/ap8/` |

Gemeinsam genutzt: `dene/__main__.py` (Einstieg), `eingaben.py`, `config.py`, `views.py`, `plotting.py`, `reporting.py`.

Systemgrenze: nur Raumwärme (einmalige Kalibrierung der Wärmepumpe auf 5.000 kWh/a), kein Trinkwarmwasser. Bis AP4 kein Wärmespeicher und kein Fahrzeug-Ladestand; AP5 ergänzt beides. Lastform 2020, Wetter und Preise 2025. Zeitbasis UTC, Kalender Europe/Berlin.

## Lizenz

Eigener Code unter der [MIT-Lizenz](LICENSE). Daten in `daten/` und externe Quellen behalten ihre jeweiligen Rechte.
