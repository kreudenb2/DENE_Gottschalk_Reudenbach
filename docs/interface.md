# AP5-/AP6-Schnittstelle, Version 2.0

Version 2.0 entfernt die frühere Trinkwasser-/Speicherkomponente. Parameter und Resultate sind nicht vollständig schema-kompatibel mit Version 1.0; historische Ergebnisordner bleiben unverändert.

`ap5_inputs.csv`: 35.040 Viertelstunden, eindeutiger `utc`-Schlüssel, `local_time` mit Europe/Berlin-Offset, Haushaltsenergie, PV-Angebot, Außentemperatur, Spotpreis, Qualitätsflags, EV-Verfügbarkeit und ankommender Ladebedarf, `space_heat_kwh`, `cop_space`, `rod_allowed`.

`ap5_flexibility.json`: Werte, Einheiten und Annahmen je Komponente; technische Restriktionen getrennt von `ap4_rule`. Heizstabgrenzen: Freigabe, elektrische Leistung und `rod_heat_kwh <= space_heat_kwh` im selben Intervall. Wärmebilanz: `hp_heat_kwh + rod_heat_kwh = space_heat_kwh`; `hp_kwh = hp_heat_kwh/cop_space`, `rod_heat_kwh = eta*rod_kwh`. Keine zeitliche Verschiebung von Raumwärme über einen Speicher.

AP4 erlaubt den Heizstab nur bei positivem PV-Restüberschuss nach Batterieladung des vollständigen WP-Referenzbetriebs. Die WP-Stromeinsparung durch zeitgleiche Heizstabwärme wird im zusätzlichen Strombedarf und den tatsächlichen Netzflüssen berücksichtigt. Keine gleichzeitige Batterieladung/-entladung, keine zusätzliche Wärme über den Bedarf hinaus.

Tagessteuerung: Freigabe global über `rod.enabled` oder in einem lokalen Zeitfenster über `start_hour`/`end_hour`; in AP5 kann später ein 15-Minuten-Freigabevektor oder ein Leistungs-Sollwert eingesetzt werden. Dabei sind Leistungs-/Wärmegrenzen und die gemeinsame elektrische Bilanz erneut zu prüfen. Preisbasierter Netzbetrieb wäre eine ausdrücklich andere Regel. Ein Freigabewechsel erzeugt keinen zusätzlichen Raumwärmebedarf. Komfortverschiebung ist ohne Gebäudespeichermasse nicht darstellbar.

Elektrische Batterie und EV-Zählerenergiebedarf mit Abfahrtsfrist bleiben unverändert. `ap5_ev_sessions.csv` führt UTC- und Ortszeitfristen; am Jahresende gilt zusätzlich die frühere Horizontfrist. Kein Fahrzeug-SoC. Anfangszustände einer Tagesansicht kommen aus dem vollständigen Jahresbetrieb.

Stabile Ergebnisfelder: `load_kwh`, `pv_kwh`, `pv_direct_kwh`, `grid_import_kwh`, `grid_export_kwh`, Batterielade-/Entladeenergie, Verluste und Zustände, `space_heat_kwh`, `hp_kwh`, `hp_heat_kwh`, `rod_kwh`, `rod_heat_kwh`, `rod_allowed`, `ev_kwh`. Energien in kWh pro 0,25 h; Leistung = Energie / 0,25 h; COP und eta dimensionslos. Es gibt keine thermischen Speicherzustände mehr.

AP6 nutzt weiterhin dieselbe Zeitachse und getrennte Bezugstarif-/Einspeiseparameter. Spotbewertung: kWh × EUR/MWh / 1000. Home Assistant kann später versionierte Feldnamen verwenden; aktuell keine Gerätesteuerung, Optimierung oder Kostenrechnung.
