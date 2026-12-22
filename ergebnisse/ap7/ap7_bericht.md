# AP7 – Optimierung mit rollierendem Horizont

**Verfahren.** Lineares Programm (LP) in `dene/optimierung.py`, gelöst mit `scipy.optimize.linprog(method="highs")` und `scipy.sparse`. Der erste Plan reicht bis 24 Uhr, danach wird täglich um 13:00 Uhr Ortszeit bis zum Ende des Folgetags geplant (35 h, an Umstellungstagen 34/36 h) und bis 13:00 Uhr des Folgetags umgesetzt. Literatur: Langer & Volling (arXiv 2009.02349) und Stute et al. (arXiv 2402.06711) nutzen MILP mit rollierendem Horizont für Haushalte; das LP hier ist die einfachere Form ohne ganzzahlige Variablen.

- Variablen je Viertelstunde (kWh, ≥ 0): Bezug, Einspeisung, Laden, Entladen, EV, WP sowie die Endstände von Batterie, EV und Raum θ über 20 °C.
- Ziel: min Σ Bezug · max(p_brutto, Vergütung + 0,01 ct) − Σ Einspeisung · 8,20 ct + EV-Fehlmenge bis 70 % · Mittel von p_brutto + Zuschläge (Laden 0 bis 1e−6, Entladen 1e−6 EUR/kWh); der Grundpreis kommt fest dazu.
- Bilanz: PV + Bezug + Entladen = Haushalt + EV + WP + Laden + Einspeisung; Einspeisung ≤ PV; Entladen ≤ Haushalt + EV + WP.
- Batterie 0 bis 7,5 kWh, 4,6 kW, η wie AP4. EV: Anwesenheit wie AP5, ≤ 11 kW, Fahrt um 18:00 Uhr abgebucht, danach 40 bis 100 %, werktags 07:00 Uhr ≥ 70 %.
- Gebäude: θ_t = (1 − H·Δt/C)·θ_{t−1} + (COP·WP − Q_ref)/C, C = 12,95 kWh/K, 0 ≤ θ ≤ 2,2 K; WP ≤ 2,72 kW, nur an Heiztagen; Heizstab aus; optional Netzgrenze.
- Umsetzung je Abschnitt mit `simulate(..., "AP4_5_heizstab")`: `netzladung` = geplante Ladung über den geplanten PV-Überschuss, `entladesperre` = geplanter Stand − 1e−7. Der echte Batteriestand startet den nächsten Plan. Kosten mit `kosten()`, jeder Lauf mit `validate_scenario()` geprüft.

## Jahr (dynamisch, Modul 1+3)

| Größe | Referenz AP4 | AP7 | Kontrolle AP7 |
| --- | ---: | ---: | ---: |
| Energie / Netzentgelt AP / Abgaben, Vertrieb [EUR] | 653,25 / 340,69 / 651,87 | 411,21 / 201,19 / 555,61 | |
| Grundpreis / USt / Vergütung [EUR] | 49,50 / 322,11 / −462,59 | 49,50 / 231,33 / −415,24 | |
| **Kosten [EUR]** | **1554,83** | **1033,61** (−521,22; −33,5 %) | 1030,25 (−524,58) |
| Netzbezug / Einspeisung [kWh] | 5800 / 5641 | 4943 / 5064 | 4922 / 5041 |
| Netzspitze [kW] / Autarkie [%] | 16,43 / 46,2 | 18,92 / 52,8 | 18,92 / 53,0 |

Endstände AP7: Batterie 0 kWh, EV 55,3 kWh (70 %), Raum 20,0 °C.

## Wochen (gleicher Anfangsstand; AP5 und AP7 mit EV-Endstand 55,3 kWh)

| Woche | Kosten AP4 / AP5 / AP7 [EUR] | Kontrolle AP7 | Netzbezug AP4 / AP5 / AP7 [kWh] | Batterie Ende AP4 / AP5 / AP7 [kWh] | Raum Ende AP5 / AP7 [°C] |
| --- | --- | ---: | --- | --- | --- |
| Sommer | −9,99 / −12,92 / −13,52 | −13,53 | 12,6 / 1,9 / 0,0 | 1,47 / 2,94 / 2,63 | 20,0 / 20,0 |
| Winter | 72,85 / 63,06 / 57,19 | 57,19 | 209,7 / 219,0 / 217,9 | 0 / 0 / 0 | 21,04 / 20,0 |
| Übergang | 65,37 / 54,12 / 51,87 | 51,87 | 195,7 / 173,3 / 168,3 | 0 / 0 / 0 | 20,0 / 20,0 |

## Netzgrenze (Jahr)

| Grenze | ohne | 11 kW | 8 kW | 6 kW |
| --- | ---: | ---: | ---: | ---: |
| Kosten [EUR] | 1033,61 | 1034,33 | 1036,04 | 1037,57 |
| Kontrolle [EUR] | 1030,25 | 1031,04 | 1032,74 | 1034,16 |
| Mehrkosten [EUR] | 0 | 0,72 | 2,43 | 3,97 |
| Netzspitze [kW] | 18,92 | 11,00 | 8,00 | 6,00 |

## Sensitivitäten (Referenz und Optimum jeweils neu gerechnet; EUR/a)

| Gruppe | Fall | Referenz | AP7 | Einsparung | Kontrolle AP7 |
| --- | --- | ---: | ---: | ---: | ---: |
| Netzentgelt | Modul 1+3 (Basis) | 1554,83 | 1033,61 | 521,22 | 1030,25 |
| | standard | 1679,12 | 1252,76 | 426,36 | 1249,21 |
| | Modul 1 | 1547,62 | 1121,26 | 426,36 | 1117,72 |
| | Modul-3-Abstand × 0,5 / × 1,5 / × 2 | 1551,23 / 1558,43 / 1562,03 | 1081,69 / 982,80 / 930,43 | 469,53 / 575,63 / 631,61 | 1077,95 / 979,76 / 927,68 |
| | Netz-Arbeitspreise × 0,8 / × 1,2 | 1473,75 / 1635,91 | 985,44 / 1081,35 | 488,30 / 554,56 | 981,96 / 1077,59 |
| | fester Tarif, Modul 1+3 | 1563,55 | 1185,43 | 378,12 | 1180,55 |
| Wetter | PV × 0,8 / × 1,2 | 1797,85 / 1327,29 | 1291,33 / 794,14 | 506,52 / 533,15 | 1288,99 / 792,01 |
| | Außentemperatur −2 K / +2 K | 1939,19 / 1225,71 | 1350,15 / 755,56 | 589,04 / 470,14 | 1346,69 / 754,44 |
| | PV-Prognose vom Vortag | 1554,83 | 1154,17 | 400,66 | 1152,01 |
| LCOE | + PV × 4,10 / 5,10 / 6,90 ct/kWh | 1999,48 / 2107,93 / 2303,14 | 1478,25 / 1586,70 / 1781,91 | 521,22 | – |
| | Vergütung 5,10 statt 8,20 ct/kWh | 1729,71 | 1190,41 | 539,30 | 1186,48 |

**Kontrollwerte.** Alle Referenzen stimmen auf den Cent, alle Wochen innerhalb ±0,30 EUR. Alle optimierten Jahreswerte liegen innerhalb ±5 EUR, aber systematisch 1,1 bis 4,9 EUR darüber (fester Tarif +4,88 EUR, knapp an der Grenze). Ursache: Das LP hat viele gleich gute Lösungen, und `simulate()` setzt sie verschieden um, weil es PV-Überschuss gierig lädt. Die Batterie liegt in 4474 Viertelstunden über dem Plan, die Einspeisung 651 kWh unter dem Plan. Mit Zuschlag 0 statt 1e−6 ergeben sich 1030,52 EUR (Kontrolle 1030,25), mit 1e−5 sind es 1032,29 EUR. Der Zuschlag bleibt wie vorgegeben. Die PV-Prognose lag zuerst bei 1201,43 EUR: Dort war `netzladung` aus der echten PV berechnet. Richtig ist der geplante Überschuss; im Basisfall ist beides gleich.

## Beobachtungen

1. AP7 spart 521 EUR/a (33,5 %). Davon entfallen 242 EUR auf Energie, 139 EUR auf das Netzentgelt, 96 EUR auf Abgaben und 91 EUR auf die USt; dagegen fehlen 47 EUR Vergütung, weil 578 kWh weniger eingespeist werden.
2. Der Netzbezug sinkt um 856 kWh, die Autarkie steigt von 46,2 auf 52,8 %. 819 kWh lädt die Batterie gezielt aus dem Netz in günstigen Stunden.
3. Die Netzspitze steigt von 16,43 auf 18,92 kW, weil EV, WP und Batterie in denselben billigen Viertelstunden laufen.
4. Modul 3 trägt rund ein Fünftel der Einsparung: 521 statt 426 EUR mit standard oder Modul 1. Modul 1 allein ändert die Einsparung nicht, weil es eine Pauschale ist. Beim doppelten Abstand steigt die Einsparung auf 632 EUR.
5. Auch mit festem Energiepreis bleiben 378 EUR Einsparung, aus den Modul-3-Zonen, dem Eigenverbrauch und dem Vorheizen.
6. Bei Kälte (−2 K) spart AP7 mehr (589 EUR) als bei Wärme (+2 K, 470 EUR): mehr Wärme lässt sich verschieben. PV ± 20 % verändert die Einsparung nur um −15 bis +12 EUR.
7. Die Gestehungskosten erhöhen beide Seiten um 445 bis 748 EUR und lassen die Einsparung unverändert, denn die PV-Menge hängt nicht vom Fahrplan ab. Mit 5,10 ct Vergütung wird Eigenverbrauch wertvoller: 539 EUR.
8. In den Wochen ist AP7 immer günstiger als AP5: Sommer −0,60, Winter −5,87, Übergang −2,25 EUR. AP5 endet im Winter zudem 1,04 K wärmer (≈ 13,5 kWh Wärme), im Sommer liegt AP7 mit 0,31 kWh weniger in der Batterie (≈ 0,03 EUR).

## Antworten

- **Was kostet eine kleinere Netzspitze?** Wenig: 11 kW kosten 0,72 EUR/a, 8 kW 2,43 EUR/a und 6 kW 3,97 EUR/a (−68 % Spitze gegenüber 18,92 kW). Der Netzbezug bleibt fast gleich, nur die Ladung verteilt sich auf mehr Viertelstunden.
- **Wie viel Einsparung bleibt mit schlechter PV-Prognose?** Mit der PV des Vortags bleiben 401 von 521 EUR (77 %), Kosten 1154,17 statt 1033,61 EUR.
- **Welche Größe wirkt am stärksten?** Auf die Einsparung die Netzentgeltstruktur: zwischen festem Tarif (378 EUR) und doppeltem Modul-3-Abstand (632 EUR) liegen 253 EUR. Auf die Kosten die Außentemperatur: −2 K bis +2 K spannt 595 EUR (AP7) bzw. 713 EUR (Referenz); dahinter PV ± 20 % (497 EUR) und LCOE 4,10 bis 6,90 ct (304 EUR).
- **Ist AP7 überall besser als AP5?** In allen drei Wochen ja, bei gleichem Start und gleichem EV-Endstand. AP7 plant Batterie, EV und WP gemeinsam mit dem echten Bruttopreis, den Modul-3-Zonen und der Vergütung. AP5 arbeitet mit Regeln: den günstigsten 25 % der Viertelstunden und einem festen Aufschlag von 22,26 ct ohne Zonen. Garantiert ist das nicht, denn der rollierende Horizont kennt Preise nur bis zum Folgetag und `simulate()` lädt PV-Überschuss auch gegen den Plan. Im Sommer ist der Vorteil mit 0,60 EUR deshalb klein, und die Netzspitze sinkt mit AP7 nicht.

## Vereinfachungen

Haushaltslast, Wärmebedarf und Preise im Horizont sind perfekt bekannt; die PV ist es außer im Prognosefall. LP ohne Ganzzahligkeit: gleichzeitiges Laden und Entladen verhindern die Verluste und `simulate()`. Raum als Einknotenmodell mit explizitem Schritt, H aus AP5, bei ±2 K nicht neu kalibriert. Keine Batteriealterung. Der Heizstab ist in AP7 aus, in der Referenz an. Die EV-Fehlmenge am Horizontende ist nur bepreist; Endstände sind wie oben getrennt ausgewiesen.

## Test, Rechenzeit, Dateien

- Tests: 89 bestanden (80 bisher und 9 neu in `tests/test_ap7.py`), 16 s, ohne vollen Jahreslauf.
- Rechenzeit: Woche 0,1 s, Jahr 3,4 s (365 LPs), `python -m dene ap7` 70 s mit 21 Jahresläufen und 814 bestandenen Prüfungen.
- Neu: `dene/optimierung.py`, `tests/test_ap7.py`, `ergebnisse/ap7/` (`jahresvergleich.csv`, `wochenvergleich.csv`, `netzgrenze.csv`, `sensitivitaet.csv`, `bilanzpruefung.csv`, `ap7_bericht.md`), `ergebnisse/grafiken/ap7_winterwoche` und `ap7_sensitivitaet` (PNG, SVG).
- Geändert: `dene/__main__.py` (Befehl `ap7`), `eingaben.py` und `config.py` (4 Eingaben `AP7_*`), `plotting.py` (`ap5_woche` mit optionalem Preis und Grenze, `ap7_sensitivitaet`), `validation.py` (EV-Sollstände über `sollwerte`), `requirements.txt` und `pyproject.toml` (scipy), `README.md`, `docs/schnittstelle.md`, `docs/parameter.md`.
