# Schnittstelle für AP5 bis AP7

`python -m dene jahr` schreibt die Eingaben für AP5 nach `ergebnisse/ap2/`. Zeitachse: 35.040 Viertelstunden, Schlüssel `utc`, `local_time` mit Europe/Berlin-Offset. Energien in kWh je 0,25 h; Leistung = Energie / 0,25 h; COP und Wirkungsgrade dimensionslos.

## Dateien

- `ap5_inputs.csv`: Haushaltsenergie, PV-Angebot (`pv_available_kwh`), Außentemperatur, Spotpreis, Qualitätskennzeichen, EV-Verfügbarkeit (`ev_available`), ankommender EV-Ladebedarf (`ev_energy_release_kwh`), `space_heat_kwh`, `cop_space`, `rod_allowed`.
- `ap5_ev_sessions.csv`: je Ladesitzung Ankunft, Abfahrtsfrist (UTC und Ortszeit), am Jahresende die Horizontfrist, sowie die Energie am Zähler bis zur Abfahrt (`required_meter_kwh`).
- `ap5_flexibility.json`: Werte, Einheiten und technische Grenzen je Komponente, getrennt von der AP4-Regel (`ap4_rule`).
- Zustände des AP4-Betriebs: `ergebnisse/ap4/AP4_5_heizstab/quarter.csv`.

## Grenzen der Komponenten

- Batterie: 0 ≤ Inhalt ≤ Kapazität, Lade- und Entladeleistung getrennt begrenzt, Wirkungsgrad je Richtung, nicht gleichzeitig laden und entladen. AP4-Regel: nur PV-Überschuss lädt, Restlast entlädt.
- Elektrofahrzeug: Laden nur bei `ev_available`, 0 ≤ P ≤ Ladeleistung, Energie je Sitzung bis zur Abfahrtsfrist vollständig. Sitzungen über Mitternacht vollständig betrachten. Kein Fahrzeug-SoC in AP4. AP4-Regel: sofort nach Ankunft laden.
- Wärmepumpe und Heizstab: `hp_heat_kwh + rod_heat_kwh = space_heat_kwh` in jedem Intervall, `hp_kwh = hp_heat_kwh / cop_space`, `rod_heat_kwh = eta · rod_kwh`, Heizstab nur bei `rod_allowed` und bis zur Leistungsgrenze. In AP4 kein Wärmespeicher: Raumwärme lässt sich dort nicht zeitlich verschieben. AP4-Regel: Heizstab nur bei PV-Überschuss nach Batterieladung.
- PV: Erzeugung = Direktverbrauch + Batterieladung + Einspeisung; keine Abregelung.

`simulate(q, config, stage, heat, ev)` in `dene/simulation.py` nimmt mit `ev` einen eigenen EV-Fahrplan (Spalte `ev_kwh`) an. `validate_scenario` prüft danach Bilanzen und Grenzen. Batterie und Heizstab sind in AP4 fest regelbasiert.

## AP5: Fahrpläne

`dene/flexibilitaet.py` bildet je Komponente einen Fahrplan. Danach rechnet `simulate()` in Stufe `AP4_5_heizstab` die gemeinsame Bilanz. Reihenfolge: Wärmepumpe, EV, Batterie. AP7 ersetzt nur diese Funktionen.

| Funktion | Ergebnis | Übergabe an `simulate()` |
| --- | --- | --- |
| `fahrplan_waermepumpe(z, band_k)` | zugeführte Wärme `space_heat_kwh`, `cop_space`, Raumtemperatur | `heat` |
| `fahrplan_ev_fest(z, start_h, leistung_kw)`, `fahrplan_ev_intelligent(z, heat)` | `ev_kwh`, Ladestand, Protokoll je Nacht | `ev` |
| `fahrplan_batterie(z, heat, ev)` | zwei Reihen in kWh je Viertelstunde | `netzladung`, `entladesperre` |

- `netzladung`: gewünschter Netzstrom in die Batterie. PV lädt zuerst, Leistung und Kapazität begrenzen. In diesen Viertelstunden wird nicht entladen.
- `entladesperre`: Batterieinhalt, der nicht entladen werden darf. So bleibt Netzstrom bis zur teuren Zeit liegen, PV-Strom bleibt frei.
- Ohne beide Reihen ist das Ergebnis exakt wie in AP4. Mit `netzladung` kommt die Spalte `battery_grid_charge_kwh` hinzu; sie ist in `battery_charge_kwh` und `grid_import_kwh` enthalten.
- `validate_scenario(q, config, sollwerte)` prüft kürzere Zeiträume gegen `ev_kwh` und `battery_initial_kwh`. Ohne `sollwerte` gelten unverändert die Jahreswerte.
- `z` ist der Zeitraum aus `zeitraum()`: Eingaben, AP4-Fahrpläne und die Konfiguration mit dem Batterie-Anfangswert.

Dateien in `ergebnisse/ap5/`: `kennzahlen.csv` (Tabelle je Woche und Fall), `fahrplaene_<woche>.csv` (Viertelstunden aller fünf Fälle, Spalte `fall`), `ev_naechte.csv` (Entscheidung und Grund je Nacht), `bilanzpruefung.csv`. `ap5_flexibility.json` beschreibt weiterhin die Grenzen aus AP4; die zusätzlichen Grenzen stehen in [parameter.md](parameter.md).

## AP6: Kosten

`dene/kosten.py` bewertet gespeicherte oder neu gerechnete Viertelstunden. Preise netto in ct/kWh, Energien in kWh:

- Bezugspreis(t) = Energie(t) + Netzentgelt(t) + Abgaben
- Bezug = (1 + USt) · (Σ Netzbezug(t) · Bezugspreis(t) / 100 + (Grundpreis − Modul-1-Pauschale) · Tage/365)
- Kosten = Bezug − Σ Einspeisung(t) · Vergütung / 100

| Funktion | Ergebnis |
| --- | --- |
| `bezugspreis(q, config, tarif, modul)` | je Viertelstunde `energie`, `netzentgelt`, `abgaben`, `bezugspreis` |
| `kosten(q, config, tarif, modul)` | alle Bestandteile in EUR; Vergütung negativ, die Summe ergibt `Kosten [EUR]` |
| `kosten_modul2(ap4, config, tarif)` | Näherung mit eigenem Zähler für Wärmepumpe und EV |

`q` braucht nur einen UTC-Index sowie `spot_eur_mwh`, `grid_import_kwh` und `grid_export_kwh`, bei `bezugspreis()` nur den Index und `spot_eur_mwh`. Ohne `tarif` und `modul` gelten die Werte aus `eingaben.py`. Der Zeitraum muss lückenlos sein; gezählt werden Kalendertage nach Ortszeit.

`python -m dene ap6` liest nur `ergebnisse/ap4` und `ergebnisse/ap5`. Dateien in `ergebnisse/ap6/`: `jahreskosten.csv`, `modul2_vergleich.csv`, `wochenkosten.csv`, `ap1_vergleich.csv`, `ap6_bericht.md`. Die Kosten in `ergebnisse/ap5/kennzahlen.csv` bleiben die vorläufigen Werte: Netzbezug × (Day-Ahead + 22,26 ct/kWh) netto, ohne Einspeisevergütung und Grundpreis.

## Übergabe an AP7

- Zielgröße: `kosten(simulate(...), config)["Kosten [EUR]"]`. Der Grundpreis hängt nicht vom Fahrplan ab.
- Preissignal für die Fahrpläne: `bezugspreis(q, config).bezugspreis` mal (1 + USt) für den Bezug, 8,20 ct/kWh für entgangene Einspeisung. Ein Fahrplan lohnt sich nur, wenn er beides berücksichtigt.
- Day-Ahead-Preise des Folgetags sind weiter erst ab 13:00 Uhr bekannt, die Zonen von Modul 3 immer.
- Endstände von Batterie und Gebäude sind in den Kosten nicht enthalten und getrennt zu vergleichen.
- PV-Gestehungskosten sind vom Fahrplan unabhängig und gehören nicht in die Zielgröße.
