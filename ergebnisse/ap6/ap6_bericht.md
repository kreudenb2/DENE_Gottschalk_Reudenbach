# AP6 – Kostenfunktionen

## Kostenfunktion

Für jede Viertelstunde t, Energien in kWh, Preise netto in ct/kWh:

- Bezugspreis(t) = Energie(t) + Netzentgelt(t) + Abgaben
- Bezug = (1 + USt) · (Σ Netzbezug(t) · Bezugspreis(t) / 100 + (Grundpreis − Modul-1-Pauschale) · Tage/365)
- Kosten = Bezug − Σ Einspeisung(t) · 8,20 / 100

**Annahmen:** Energie dynamisch (Day-Ahead 2025) oder fest 11,39 ct/kWh. Abgaben und Vertrieb 11,24 ct/kWh. RheinNetz statt des bundesweiten Netzentgelts aus AP1: 160 Euro/a und 5,77 ct/kWh, Modul 1 minus 110,50 Euro/a. Modul 3 ab 01.04.2025: 1,73 ct/kWh von 23:45 bis 05:45 Uhr, 10,34 ct/kWh von 18:00 bis 20:15 Uhr. Umsatzsteuer 19 % nur auf den Bezug. Herkunft der Werte: `docs/parameter.md`.

## Jahreskosten 2025 in Euro

| Stufe | dyn. Standard | dyn. Modul 1 | dyn. Modul 1+3 | fest Standard | fest Modul 1 | fest Modul 1+3 | PV-Gestehung* |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 Haushalt | 1354,15 | 1222,65 | 1219,84 | 1474,65 | 1343,15 | 1340,34 | – |
| 1 + PV | 95,81 | −35,69 | −46,21 | 110,44 | −21,05 | −31,57 | 553,10 |
| 2 + Batterie | −253,77 | −385,26 | −386,58 | −247,77 | −379,27 | −380,59 | 553,10 |
| 3 + Wärmepumpe | 1166,33 | 1034,83 | 1007,90 | 1195,48 | 1063,98 | 1037,05 | 553,10 |
| 4 + Elektrofahrzeug | 1649,62 | 1518,13 | 1525,33 | 1658,34 | 1526,84 | 1534,05 | 553,10 |
| 5 + Heizstab | 1679,12 | 1547,62 | 1554,83 | 1687,84 | 1556,34 | 1563,55 | 553,10 |

*Erzeugung × 5,10 ct/kWh, nicht in den Kosten enthalten. Die Stufen 0 und 1 haben keine steuerbare Verbrauchseinrichtung, Modul 1 und 1+3 sind dort nur Rechenwerte.

**Modul 2 (Näherung, Stufe 4):** dynamisch 1696,59, fest 1719,92 Euro. Wärmepumpe und EV haben dabei einen eigenen Zähler und bekommen keinen PV- und Batteriestrom.

## AP5-Wochen in Euro, dynamischer Tarif (Standard / Modul 1 / Modul 1+3)

| Fall | Sommer | Winter | Übergang |
| --- | ---: | ---: | ---: |
| AP4 | −8,13 / −10,65 / −9,99 | 74,86 / 72,34 / 72,85 | 67,90 / 65,37 / 65,37 |
| Nur EV | −10,17 / −12,69 / −12,84 | 72,08 / 69,56 / 67,14 | 62,44 / 59,92 / 59,92 |
| Nur Wärmepumpe | −7,99 / −10,51 / −9,85 | 74,95 / 72,43 / 71,36 | 62,25 / 59,73 / 59,73 |
| Nur Batterie | −8,13 / −10,65 / −9,99 | 72,02 / 69,50 / 67,62 | 66,85 / 64,32 / 64,32 |
| Alles zusammen | −10,33 / −12,85 / −12,92 | 70,60 / 68,08 / 63,06 | 56,65 / 54,12 / 54,12 |

Endstände sind nicht verrechnet. Mit allen Maßnahmen endet der Winter 1,0 K wärmer (laut AP5 1,16 Euro wert), der Sommer mit 1,47 kWh mehr Batterieinhalt (0,43 Euro). In der Übergangswoche galt Modul 3 noch nicht.

## Vergleich mit AP1: Netzentgelt netto bei Modul 1+3

| Rechnung | Bezug (kWh) | Niedriglast | Hochlast | Arbeitspreis (ct/kWh) | Netzentgelt (Euro/a) |
| --- | ---: | ---: | ---: | ---: | ---: |
| AP1: gleichmäßig, Modul 3 ganzjährig | 8800 | 25,0 % | 9,4 % | 5,19 | 506,08 |
| Stufe 5: gleichmäßig wie AP1 | 5800 | 25,0 % | 9,4 % | 5,19 | 350,41 |
| Stufe 5: echte Viertelstunden, ganzjährig | 5800 | 29,6 % | 24,7 % | 5,70 | 380,29 |
| Stufe 5: echte Viertelstunden, ab 01.04. | 5800 | 15,2 % | 15,7 % | 5,87 | 390,19 |
| Stufe 5: nur Modul 1 | 5800 | – | – | 5,77 | 384,14 |

Anteile am Jahresbezug. Nur ab 01.04. gerechnet liegen 27,9 % des Bezugs in der Niedriglast und 28,8 % in der Hochlast.

## Beobachtungen

1. **Warum ist Modul 1+3 mit dem AP4-Fahrplan nicht immer günstiger als Modul 1?** Eine kWh in der Niedriglast spart 4,04 ct, eine in der Hochlast kostet 4,57 ct mehr. Der Bezug in der Niedriglast muss also 1,13-mal so groß sein. Das EV lädt in AP4 immer ab 18:00 Uhr, ganz in der Hochlast. Dadurch steigt der Hochlastbezug ab April von 198 auf 913 kWh, in der Niedriglast sind es 883 kWh. Modul 3 kostet so 7,20 Euro mehr. Ohne EV (Stufe 3) spart es 26,93 Euro.
2. **Lohnt sich der Heizstab gegenüber der Einspeisung? Nein.** Er verbraucht 472 kWh PV-Strom und spart nur 113 kWh Wärmepumpenstrom, denn die Wärmepumpe macht aus einer kWh Strom rund 4,2 kWh Wärme. Der Netzbezug bleibt gleich, die Einspeisung sinkt um 360 kWh. Das kostet 29,50 Euro im Jahr.
3. PV senkt die Betriebskosten des Haushalts um 1266,05 Euro (Modul 1+3) bei 553,10 Euro Gestehungskosten. Die Batterie spart weitere 340,37 Euro, ihre Anschaffung ist nicht enthalten.
4. Der dynamische Tarif spart im reinen Haushalt 120,50 Euro, in Stufe 5 nur 8,72 Euro. Der Bezug fällt dort oft in teure Stunden: im Mittel 11,26 ct/kWh statt 8,93 ct/kWh im Jahresmittel des Day-Ahead-Preises.
5. Modul 2 ist mit dynamischem Tarif 178,46 Euro teurer als Modul 1. Das niedrige Netzentgelt gleicht 1324 kWh mehr Netzbezug nicht aus.
6. Mit EV braucht Modul 3 flexible Fahrpläne: In der Winterwoche sparen alle Maßnahmen mit Modul 1 4,26 Euro, mit Modul 1+3 9,79 Euro. Der Hochlastanteil sinkt von 24,0 auf 7,2 %.
7. **Vorheizen allein erhöht im Sommer die Kosten um 0,14 Euro**, weil die entgangene Vergütung mehr wert ist als der gesparte Bezug. Im Winter kostet es im Standardtarif 0,09 Euro mehr, mit Modul 1+3 spart es 1,49 Euro.

## Vereinfachungen

- Die AP5-Fahrpläne kennen Modul 3 und die Einspeisevergütung nicht. Darauf abgestimmte Fahrpläne sind Aufgabe von AP7.
- Kein Dimmen nach § 14a, kein Leistungspreis, kein Batterieverschleiß, keine Investitionskosten. Der zweite Zähler bei Modul 2 kostet hier nichts extra.
- Alle Abgaben fallen je kWh an, auch der Messstellenbetrieb. Lastform 2020, Wetter und Preise 2025.

## Prüfung und Dateien

- 80 Tests bestanden: 69 bisherige (einer an die neuen Tarife angepasst) und 11 neue. Alle Kontrollwerte auf 0,02 Euro getroffen. AP2 bis AP5 liefern unveränderte Zahlen.
- Code: `dene/kosten.py` (neu); erweitert `eingaben.py`, `config.py`, `plotting.py`, `__main__.py`; gekürzt `tariffs.py`. Tests: `tests/test_ap6.py`, `tests/test_models.py`. Doku: `README.md`, `docs/`.
- `ergebnisse/ap6/`: `jahreskosten.csv`, `modul2_vergleich.csv`, `wochenkosten.csv`, `ap1_vergleich.csv`. Grafiken: `ap6_jahreskosten`, `ap6_preisverlauf` (PNG, SVG).
