# Schnittstelle für AP5 bis AP8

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

## AP7: Optimierung

`dene/optimierung.py` minimiert die AP6-Kosten mit einem linearen Programm (LP) in einem rollierenden Horizont, gelöst mit `scipy.optimize.linprog(method="highs")`. Zeitbasis UTC, Schnittpunkte nach Ortszeit:

- Der erste Plan reicht vom Beginn bis 24 Uhr. Danach wird täglich um 13:00 Uhr bis zum Ende des Folgetags geplant (35 h, an Umstellungstagen 34 oder 36 h) und bis 13:00 Uhr des Folgetags umgesetzt. Am Ende des Zeitraums endet auch der Horizont.
- Variablen je Viertelstunde in kWh, alle ≥ 0: Bezug, Einspeisung, Batterieladung und -entladung, EV-Ladung, WP-Strom, Endstände von Batterie, EV und Raumtemperatur über 20 °C (θ).
- Ziel: Σ Bezug · max(Bezugspreis brutto, Vergütung + 0,01 ct/kWh) − Σ Einspeisung · Vergütung + EV-Fehlmenge bis 70 % am Horizontende · mittlerer Bezugspreis des Horizonts + Zuschläge (Laden linear 0 bis 1e−6, Entladen 1e−6 EUR/kWh). Der Grundpreis kommt fest dazu; bewertet wird mit dem echten Preis.
- Bilanz: PV + Bezug + Entladung = Haushalt + EV + WP + Ladung + Einspeisung; Einspeisung ≤ PV, Entladung ≤ Haushalt + EV + WP (keine Batterieeinspeisung).
- Batterie: 0 bis 7,5 kWh, je 4,6 kW, Wirkungsgrade wie AP4. EV: Laden nur bei Anwesenheit wie AP5, höchstens 11 kW; die Fahrt wird um 18:00 Uhr abgebucht; danach 40 bis 100 %, werktags um 07:00 Uhr mindestens 70 %; Start 70 %.
- Gebäude: θ(t) = (1 − H · 0,25 h / C) · θ(t−1) + (COP · WP − Raumwärme(t)) / C mit C = 12,95 kWh/K und H aus AP5, 0 ≤ θ ≤ 2,2 K; WP höchstens 2,72 kW, nur an Heiztagen; Heizstab aus. Optional Bezug ≤ Netzgrenze · 0,25 h.
- Umsetzung: Jeder Abschnitt läuft durch `simulate(..., "AP4_5_heizstab")` mit Wärme und EV aus dem Plan, `netzladung` = geplante Ladung über den geplanten PV-Überschuss hinaus und `entladesperre` = geplanter Batteriestand − 1e−7 kWh. Der echte Batteriestand startet den nächsten Plan. Bewertet wird mit `kosten()`, geprüft mit `validate_scenario()` (Soll-Ladestände des EV über `sollwerte`).

| Funktion | Ergebnis |
| --- | --- |
| `grundlage(q, heat, ev, h_kw_k, config, tarif, modul, pv_plan)` | Arrays für das LP; `pv_plan` ersetzt die PV im Plan (Prognosefehler) |
| `abschnitte(q)` | (Planbeginn, Umsetzung bis, Horizont bis) als Indizes |
| `plane(g, a, h, start, config, netzgrenze_kw, ev_ende)` | LP-Lösung je Variable; unlösbar → `ValueError` mit Zeitpunkt und Netzgrenze |
| `optimiere(g, config, start, netzgrenze_kw, ev_ende)` | Viertelstunden wie `simulate()` plus Raumzustand, und die Bilanzprüfung |
| `sensitivitaeten(jahr, referenz, config, tarif, modul, lcoe, rechne)` | Tabelle Referenz / optimiert / Einsparung je Fall |

`python -m dene ap7` ohne Angaben schreibt nach `ergebnisse/ap7/`: `jahresvergleich.csv`, `wochenvergleich.csv`, `netzgrenze.csv`, `sensitivitaet.csv`, `bilanzpruefung.csv` und `ap7_bericht.md`, dazu `grafiken/ap7_winterwoche` und `ap7_sensitivitaet`. Mit `--woche`, `--tarif`, `--modul` oder `--netzgrenze` nur die Wochen (mit `--woche` eine) und das Jahr nach `ergebnisse/ansichten/ap7/`. Vorher müssen `jahr` und `ap5` gelaufen sein. `simulate()`, die AP5-Fahrpläne und die Ergebnisse aus AP2 bis AP6 bleiben unverändert.

## AP8: Home Assistant

`dene/ha_schnittstelle.py` verbindet Home Assistant mit dem Modell. Die Integration `homeassistant/config/custom_components/dene` rechnet nicht selbst; sie ruft nur diese Funktionen auf. Home Assistant 2026.12.3 läuft mit Python 3.14 auf musl, dort gibt es matplotlib ≥ 3.9 (kiwisolver, contourpy) nicht als fertiges Paket. Deshalb bietet ein zweiter Container (`python:3.12-slim` mit `requirements.txt`) die Funktionen über HTTP an, nur im internen Docker-Netz.

| Funktion | Ergebnis |
| --- | --- |
| `standard()`, `optionen()` | Startwerte und Auswahllisten aus `eingaben.py`, Bereich PV und Batterie 0 bis 15 |
| `pruefe_einstellungen(e)` | ergänzt fehlende Werte, weist unzulässige und widersprüchliche mit Meldung ab (`ValueError`) |
| `abgleichen(e, geaendert)` | widerspruchsfreie Einstellungen nach einer Änderung (siehe unten) |
| `szenario(e, bild=True)` | `kennzahlen` je Variante, `einsparung`, `aktiv`, `reihen` (Viertelstunden), `bild` (PNG) |
| `sollwert(reihe, jetzt)` | EV, Wärmepumpe, Batterie (+ laden, − entladen) und Heizstab in kW zur Uhrzeit von `jetzt` |
| `dienst(port=8099)` | HTTP: `GET /optionen`, `POST /abgleichen`, `/szenario`, `/sollwert`; Fehler als `{"fehler": Text}` |

Einstellungen: `woche` (`sommer`, `winter`, `uebergang`), `pv_kwp`, `batterie_kwh`, `wp_modus` (`normal`, `vorheizen`, `optimiert`), `ev_modus` (`sofort`, `intelligent`, `optimiert`), `heizstab`, `netzladen`, `netzgrenze_kw` (`None` oder eine Grenze aus `AP7_NETZGRENZEN_VERGLEICH_KW`), `tarif`, `modul`.

- `szenario()` arbeitet auf einer Kopie der Konfiguration; `eingaben.py` bleibt unverändert. Die Mappe wird einmal geladen, der AP4-Jahreslauf für jede neue Kombination aus PV und Batterie neu gerechnet; er liefert den Batteriestand zu Wochenbeginn (07:00 Uhr). Alle drei Varianten starten damit.
- Referenz = AP4-Stufe 5. Regeln = AP5 „Alles zusammen“ (Vorheizen, EV intelligent) mit den Schaltern Heizstab und Netzladen. Optimierung = AP7 mit Netzgrenze, Tarif und Modul, EV-Endstand wie Start.
- Aktive Auswahl: beide Modi `optimiert` ergeben die Optimierung, Vorheizen mit EV intelligent die Regeln; sonst rechnet `flex.rechne()` die gewählten Maßnahmen (EV immer, Wärmepumpe bei Vorheizen, Batterie bei Netzladen). Ohne Maßnahmen ist das Ergebnis gleich der Referenz.
- `optimiert` gilt nur gemeinsam für Wärmepumpe, EV und Batterie, ohne Heizstab und mit Netzladen; andere Kombinationen weist `pruefe_einstellungen` ab. `abgleichen` setzt nach `optimiert` beide Modi, Heizstab aus und Netzladen an; ein Regelmodus, Heizstab an oder Netzladen aus führt zurück zu Vorheizen und intelligent.
- `sollwert()` bildet Wochentag und Ortszeit von jetzt auf die Modellwoche ab (Montag 07:00 bis Montag 07:00). Gewählt wird die letzte Viertelstunde, die nicht nach jetzt liegt: Bei einer doppelten Stunde gilt der erste Treffer, bei einer fehlenden die Viertelstunde davor.
- Das Wochenbild zeichnet `plotting.ap5_woche()`: Referenz grau, aktive Auswahl blau, Preis brutto, bei der Optimierung mit Netzgrenze.
- Eine Rechnung gleichzeitig (Sperre im Dienst und in der Integration). Die Integration wartet asynchron auf den Dienst und blockiert den Event-Loop nicht.

