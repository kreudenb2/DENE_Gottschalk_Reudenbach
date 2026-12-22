# Komponentennachweise

| component | quantity | result | unit | source | interpretation |
| --- | --- | --- | --- | --- | --- |
| Batterie | battery_begin_kwh min/max | -0.000000 / 7.500000 | kWh | https://solar.htw-berlin.de/studien/stromspeicher-inspektion-2026/ | Grenzen 0 bis nutzbare Kapazität |
| Batterie | battery_end_kwh min/max | -0.000000 / 7.500000 | kWh | https://solar.htw-berlin.de/studien/stromspeicher-inspektion-2026/ | Grenzen 0 bis nutzbare Kapazität |
| Batterie | battery_charge_kwh Spitzenleistung | 4.6000 | kW | https://solar.htw-berlin.de/studien/stromspeicher-inspektion-2026/ | AC-Grenze separat je Richtung |
| Batterie | battery_discharge_kwh Spitzenleistung | 4.6000 | kW | https://solar.htw-berlin.de/studien/stromspeicher-inspektion-2026/ | AC-Grenze separat je Richtung |
| Batterie | Verluste | 161.2390 | kWh | https://solar.htw-berlin.de/studien/stromspeicher-inspektion-2026/ | Rundlauf eta_charge × eta_discharge; HTW-SPI ist eine andere Kennzahl |
| Batterie | Endzustand | 0.0000 | kWh | Modell | Freier, berichteter Endzustand |
| WP | Erzeugerarbeitszahl | 3.6926 | 1 | https://www.ise.fraunhofer.de/de/forschungsprojekte/wp-qs-im-bestand.html | Raumwärme am Erzeuger / Strom für WP + Heizstab. ISE 3,4 (2,6–4,9) umfasst auch Trinkwasserbereitung: eingeschränkter Orientierungsvergleich, keine Feldvalidierung. |
| EV | Jahresladeenergie | 1630.0000 | kWh | https://www.adac.de/rund-ums-fahrzeug/autokatalog/marken-modelle/vw/vw-id-3/ | Zählerverbrauch inklusive Ladeverluste |
| EV | max. Rückstand vor Abfahrt | 0.0000 | kWh | Modell | Muss 0 sein |
| EV | Ladung außerhalb Fenster | 0.0000 | kWh | Modell | Muss 0 sein |
| EV | Netzspitze | 16.4287 | kW | Modell | 2025-02-22T18:00:00+01:00 |
| Heizstab | rod_kwh | 472.3734 | kWh | Szenarioannahme elektrischer Raumwärme-Zuheizer | Elektrische bzw. thermische Energie separat |
| Heizstab | rod_heat_kwh | 472.3734 | kWh | Szenarioannahme elektrischer Raumwärme-Zuheizer | Elektrische bzw. thermische Energie separat |
| Heizstab | WP-Arbeit Änderung | -112.6426 | kWh | Modell | Stufe 5 minus Stufe 4; Wärmebedarf unverändert |
| Heizstab | Max. Wärmebilanzrest | 0.0000 | kWh/Intervall | Bilanzprüfung | Gemeinsame zeitgleiche Raumwärmebilanz |
