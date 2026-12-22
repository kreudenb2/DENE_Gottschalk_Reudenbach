# Schnittstelle für AP5 und AP6

`python -m dene jahr` schreibt die Eingaben für AP5 nach `ergebnisse/ap2/`. Zeitachse: 35.040 Viertelstunden, Schlüssel `utc`, `local_time` mit Europe/Berlin-Offset. Energien in kWh je 0,25 h; Leistung = Energie / 0,25 h; COP und Wirkungsgrade dimensionslos.

## Dateien

- `ap5_inputs.csv`: Haushaltsenergie, PV-Angebot (`pv_available_kwh`), Außentemperatur, Spotpreis, Qualitätskennzeichen, EV-Verfügbarkeit (`ev_available`), ankommender EV-Ladebedarf (`ev_energy_release_kwh`), `space_heat_kwh`, `cop_space`, `rod_allowed`.
- `ap5_ev_sessions.csv`: je Ladesitzung Ankunft, Abfahrtsfrist (UTC und Ortszeit), am Jahresende die Horizontfrist, sowie die Energie am Zähler bis zur Abfahrt (`required_meter_kwh`).
- `ap5_flexibility.json`: Werte, Einheiten und technische Grenzen je Komponente, getrennt von der AP4-Regel (`ap4_rule`).
- Zustände des AP4-Betriebs: `ergebnisse/ap4/AP4_5_heizstab/quarter.csv`.

## Grenzen der Komponenten

- Batterie: 0 ≤ Inhalt ≤ Kapazität, Lade- und Entladeleistung getrennt begrenzt, Wirkungsgrad je Richtung, nicht gleichzeitig laden und entladen. AP4-Regel: nur PV-Überschuss lädt, Restlast entlädt.
- Elektrofahrzeug: Laden nur bei `ev_available`, 0 ≤ P ≤ Ladeleistung, Energie je Sitzung bis zur Abfahrtsfrist vollständig. Sitzungen über Mitternacht vollständig betrachten. Kein Fahrzeug-SoC. AP4-Regel: sofort nach Ankunft laden.
- Wärmepumpe und Heizstab: `hp_heat_kwh + rod_heat_kwh = space_heat_kwh` in jedem Intervall, `hp_kwh = hp_heat_kwh / cop_space`, `rod_heat_kwh = eta · rod_kwh`, Heizstab nur bei `rod_allowed` und bis zur Leistungsgrenze. Kein Wärmespeicher: Raumwärme lässt sich nicht zeitlich verschieben. AP4-Regel: Heizstab nur bei PV-Überschuss nach Batterieladung.
- PV: Erzeugung = Direktverbrauch + Batterieladung + Einspeisung; keine Abregelung.

`simulate(q, config, stage, heat, ev)` in `dene/simulation.py` nimmt mit `ev` einen eigenen EV-Fahrplan (Spalte `ev_kwh`) an. `validate_scenario` prüft danach Bilanzen und Grenzen. Batterie und Heizstab sind in AP4 fest regelbasiert.

## AP6

Gleiche Zeitachse. Spotbewertung mit `dene/tariffs.py`: kWh × EUR/MWh / 1000 = EUR. Bezugstarif, Messkonzept, §-14a-Modul und Einspeisevergütung stehen in `TARIF` in `dene/config.py` und sind noch festzulegen. `require_tariff_decisions` bricht ab, solange sie fehlen.
