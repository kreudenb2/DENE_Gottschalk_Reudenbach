# AP8: Home-Assistant-Integration

**Aufbau.** Zwei Container (`homeassistant/docker-compose.yml`): Home Assistant 2026.12.3 (nur `127.0.0.1:8123`, nicht privileged, ohne Host-Netz, Europe/Berlin, ohne Zugriff auf den Projektordner) und ein Rechendienst `python:3.12-slim` mit unserer `requirements.txt`, nur im internen Docker-Netz. Die Integration `dene` rechnet nicht selbst; sie ruft über HTTP `dene/ha_schnittstelle.py` auf. `szenario()` rechnet für eine Woche Referenz (AP4), Regeln (AP5) und Optimierung (AP7) mit gleichem Anfangsstand, auf einer Kopie der Konfiguration; die Mappe wird einmal geladen, der AP4-Jahreslauf bei neuer PV oder Batterie neu gerechnet. Es werden keine Geräte gesteuert.

**Weg aus Schritt 1.** HA läuft mit Python 3.14 auf musl. pandas 2.3.3, scipy und openpyxl wären installierbar, matplotlib ≥ 3.9 nicht: kiwisolver und contourpy gibt es dort nicht als fertiges Paket, gebaut werden kann im Image nicht. Deshalb der zweite Container; `requirements.txt` bleibt unverändert, das manifest braucht keine Pakete.

**Einstellungen (links, Preise rechts).** Knöpfe „Berechnen“ und „Optimierung übernehmen“ oben; Woche (Sommer, Winter, Übergang), PV 0–15 kWp, Batterie 0–15 kWh, Wärmepumpe (normal, Vorheizen, optimiert), EV (sofort, intelligent, optimiert), Heizstab, Netzladen, Netzgrenze (ohne, 11, 8, 6 kW; nur Optimierung); rechts Tarif und § 14a-Modul. PV und Batterie als Eingabefeld. Startwerte und Listen aus `eingaben.py`. „optimiert“ gilt gemeinsam für WP, EV und Batterie: Wird eines gewählt, folgt das andere, Heizstab aus, Netzladen an; ein Regelmodus, Heizstab an oder Netzladen aus führt zurück zu den Regeln.

**Anzeigen.** Mitte: Kacheln Kosten, Einsparung, Netzbezug und Autarkie der aktiven Auswahl, Tabelle der drei Varianten (Kosten, Netzbezug, Netzspitze, Autarkie, Batterie-Endstand), Wochenbild aus `plotting.ap5_woche()` (Netzbezug, EV, Batterie, Preis brutto). Rechts: Sollwerte jetzt (EV, Wärmepumpe, Batterie, Heizstab in kW) für Wochentag und Uhrzeit, abgebildet auf die Modellwoche 2025. Status und Fehlermeldungen im Dashboard.

**Szenarien** (Kosten der Woche in EUR, dynamisch, modul1+3; Abweichung = größte Differenz der HA-Anzeige zum direkten Python-Aufruf)

| Szenario | Referenz AP4 | Regeln AP5 | Optimierung AP7 | Kontrollwert | Abweichung zu Python |
| --- | --: | --: | --: | --- | --: |
| A Winter, Standard | 72,85 | 63,06 | 57,19 | 72,85 / 63,06 / 57,19 | 0,00003 |
| B Sommer, Standard | −9,99 | −12,92 | −13,52 | −9,99 / −12,92 / −13,52 | 0,00003 |
| C Winter, 5 kWp, 5 kWh | 79,48 | 70,16 | 65,34 | – | 0,00002 |

**Plausibilität.**
- A: Im Winter liefert die PV nur 41,5 kWh bei 154,5 kWh WP-Strom, Einspeisung null. Die Einsparung (9,79 bzw. 15,66 EUR) kommt aus der Verschiebung in billige Viertelstunden, nicht aus mehr Eigenverbrauch; der Netzbezug steigt sogar leicht (Speicherverluste, Vorheizen). Dafür wächst die Netzspitze auf 18,5 kW, weil EV, Batterie und WP gemeinsam billig laden; die Netzgrenze begrenzt das.
- B: 290,7 kWh PV decken fast alles, die Kosten sind negativ (Vergütung). Regeln und Optimierung senken den Netzbezug von 12,6 auf 1,9 bzw. 0 kWh (Autarkie 98 bzw. 100 %); die kleine Einsparung (2,9 bzw. 3,5 EUR) passt zur geringen Restlast.
- C: Mit halber PV (20,8 kWh) und kleinerer Batterie steigen die Referenzkosten um 6,63 EUR gegenüber A, die Autarkie fällt auf 8 %. Die Einsparungen (9,32 bzw. 14,14 EUR) sind etwas kleiner als in A, weil die kleinere Batterie weniger verschieben kann; Richtung und Größe sind plausibel.

**Grenzen.** Perfekte Prognose wie AP5/AP7; nur drei feste Wochen 2025. Endstände (Batterie, Raumwärme +1,04 K bei den Regeln im Winter) sind in den Kosten nicht bewertet. Die Referenz nutzt den Heizstab wie AP4, die Optimierung plant ohne ihn. Die Sollwerte sind Modellwerte der Woche 2025, keine Steuerung. Sie werden minütlich nachgeführt, Einstellungen wirken erst nach „Berechnen“ und gehen beim Neustart auf die Startwerte zurück. Erste Rechnung nach dem Start rund 5 s, danach rund 1 s.

**Tests.** `tests/test_ap8.py`, 8 Tests ohne Container: A gegen Kontrollwerte, PV und Batterie wirken (AP4 neu gerechnet, `eingaben.py` unverändert), eigene Auswahl ohne Maßnahmen = Referenz und Optimierung mit 6 kW, Startwerte aus `eingaben.py`, unzulässige Werte, widersprüchliche Modi und Abgleich, Sollwert zur Uhrzeit, Zeitumstellung (fehlende und doppelte Stunde). Gesamt 97 Tests bestanden (vorher 89). Im Container: Start ohne Fehler im Log, Konfigurationscheck ohne Befund, alle 26 Entitäten vorhanden, „Berechnen“ und „Optimierung übernehmen“ über die API geprüft.

**Dateien**
- `dene/ha_schnittstelle.py`: `szenario()`, Prüfung und Abgleich der Einstellungen, Sollwert zur Uhrzeit, HTTP-Dienst.
- `tests/test_ap8.py`: Tests der Schnittstelle ohne laufenden Container.
- `homeassistant/docker-compose.yml`: Home Assistant und Rechendienst mit festen Versionen und internem Netz.
- `homeassistant/config/configuration.yaml`: Grundeinstellungen ohne Gerätesuche, Integration und YAML-Dashboard.
- `homeassistant/config/dashboards/dene.yaml`: Ansicht mit Einstellungen, Kennzahlen, Vergleich, Wochenbild, Sollwerten und Preisen.
- `homeassistant/config/custom_components/dene/`: Integration (manifest, Verbindung zum Dienst, Auswahlen, Zahlen, Schalter, Knöpfe, Sensoren, Bild).
- `homeassistant/README.md`: Start, Stopp und Bedienung für Windows und Mac.
- `docs/schnittstelle.md`, `README.md`, `.gitignore`: Abschnitt AP8, Kurzanleitung, Ausschlüsse (`.claude/`, erzeugte HA-Dateien).
