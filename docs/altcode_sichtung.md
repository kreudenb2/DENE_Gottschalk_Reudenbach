# Möglicher Altcode – kurze Sichtung

Keine automatische Löschung: fehlende Aufrufer im Jahreslauf allein belegen keinen entbehrlichen Code.

| Fundstelle | Aufrufer / Verwendung | Bewertung |
| --- | --- | --- |
| `dene/revision.py:103` – feste reference_tests=49, reference_checks=221 | `baseline_comparison` ← `deliver` ← `dene.__main__.main` | Historische Konstanten; bei anderer Baseline nicht verlässlich. Später aus Referenzmanifest lesen. |
| `dene/revision.py:275` – Text zur früheren Warmwasserkalibrierung | `space_heat_documentation` ← `deliver` | Historischer Text gilt nicht für jede Baseline; kompakte Abgabe überschreibt ihn. Kandidat für kontextabhängige Berichtserzeugung. |
| `dene/revision.py:277` – umfangreicher PNG-Grafikwegweiser | `space_heat_documentation` ← `deliver` | Kompakte Abgabe ersetzt ihn später; doppelte Berichtserzeugung. |
| `dene/abgabe.py:62` – lokale Variable `metrics` | `run`; danach unbenutzt | Entbehrlicher CSV-Lesezugriff, kein Modellcode. |
| `dene/plotting.py:19,26,48,83,208` – PNG/SVG- und Spezialexporte | `dene.__main__.main`, `dene.revision.deliver` | Weiter aktiv für ausdrücklich angeforderte Spezialansichten; behalten. |
| `dene/tariffs.py:3,7` | `tests/test_models.py:52,53,134`; kein Aufruf aus aktuellem Jahreslauf | Vorbereitung für Kostenrechnung, kein sicherer Löschkandidat. |
| `dene/graph.py:48` | `dene.__main__.main:63` bei `--graph`, `tests/test_models.py:136` | Optionaler Zugriff; weiterhin erreichbar, behalten. |

Die AP1-Skripte sind eigenständige Programme und gehören nicht zur Bereinigung der AP2–AP4-Abgabe.
