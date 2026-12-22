# Aktive Parameter – Raumwärmefall

`config.example.json` ist vor der Rechnung editierbar. `parameters.json` enthält die tatsächlich verwendete Konfiguration. Unbekannte oder entfernte Parameter werden abgewiesen; frühere Konfigurationen mit der Gruppe `thermal` müssen migriert werden.

| Gruppe | Ausgangswerte und Bedeutung |
| --- | --- |
| `model_year`, `source` | Modell/Wetter/Spot 2025; Lastform WPuQ 2020. Lokaler Pfad oder OneDrive, Herkunftslink optional |
| `pv` | 5 kWp; 35°/Süd sind feste Kennwerte der vorhandenen Ertragsreihe. Leistung linear skalierbar |
| `battery` | Nutzbar 7 kWh; 4,6 kW je Richtung; eta_charge/eta_discharge jeweils √0,9. Start leer; freier berichteter Endzustand. Elektrischer Speicher unverändert |
| `heat_pump.target_electric_kwh` | 5.000 kWh/a als neue Raumwärme-Szenarioannahme; einmalige Kalibrierung in Stufe 3 |
| `heat_pump.heat_limit_c`, `indoor_c` | 15 °C Heizgrenze, 20 °C Referenztemperatur für Heizgradstunden |
| `heat_pump.cop_curve` | Effektive temperaturabhängige Kennlinie; lineare Interpolation, konstante Randwerte. Hilfsaufwand pauschal, keine separate Abtau-/Taktungssimulation |
| `heat_pump.electric_limit_kw` | 8 kW; tatsächliche WP-Leistungsüberschreitung führt zum Abbruch |
| `rod.enabled` | true: grundsätzliche Freigabe des Raumwärme-Zuheizers in Stufe 5 |
| `rod.power_kw`, `eta` | 3 kW elektrisch, Wärme/Strom = 1; Annahmen des Zuheizers |
| `rod.start_hour`, `end_hour` | 0 bis 24 Ortszeit, also ganztägig. Viertelstundengrenzen; start > end erlaubt ein Fenster über Mitternacht; gleiche Grenzen sperren den Betrieb |
| `ev` | 10.000 km/a, 16,3 kWh/100 km am Zähler inklusive Ladeverluste; Heimanteil 1; 11 kW. Abfahrt 7 Uhr, Ankunft 18 Uhr; Werktags-/Wochenendgewicht 1/0,6 |
| `checks` | Haushaltsjahresenergie 0,02 kWh; Anteilssumme 1e−8; PV-Ertrag 0,1 kWh/kWp; Spotmittel 0,02 EUR/MWh; Bilanz 1e−8 kWh |
| `tariff`, `graph`, `columns` | Bestehende getrennte AP6-Festlegungen, optionaler Graph-Zugang und Spaltenzuordnung |

Heizstabfreigabe bedeutet keine Wärmeanforderung: Betrieb braucht zusätzlich zeitgleiche Raumwärme und nach Batterie verbleibenden PV-Überschuss. Keine Wärmespeicherkapazität, Entnahme, thermischen Verlust- oder Anfangs-/Endzustandsparameter. Alte Werte im exportierten Original-Datenlogbuch sind Herkunftsdokumentation und werden nicht als Modellparameter verwendet.
