# data_checks

| check | source | result | reference | deviation | status | interpretation |
| --- | --- | --- | --- | --- | --- | --- |
| UTC-Raster vollständig, eindeutig und sortiert | Arbeitsmappe | 35040 | 35040 | 0.0000 | pass | 2024-12-31 23:00Z inklusive bis 2025-12-31 23:00Z exklusive; 15 Minuten. |
| Lokale Tage | Arbeitsmappe | 365.0000 | 365.0000 | 0.0000 | pass |  |
| DST 2025-03-30 | Arbeitsmappe | 92.0000 | 92.0000 | 0.0000 | pass |  |
| DST 2025-10-26 | Arbeitsmappe | 100.0000 | 100.0000 | 0.0000 | pass |  |
| Ortszeit-Quellfeld entspricht UTC | Arbeitsmappe | 35040 | 35040 | 0.0000 | pass |  |
| Ortsdatum-Quellfeld | Arbeitsmappe | 35040 | 35040 | 0.0000 | pass |  |
| Gültige Werte household_kwh | Arbeitsmappe | 35040.0000 | 35040.0000 | 0.0000 | pass |  |
| Negative Werte household_kwh | Arbeitsmappe | 0.0000 | 0.0000 | 0.0000 | pass |  |
| Gültige Werte h0_kwh | Arbeitsmappe | 35040.0000 | 35040.0000 | 0.0000 | pass |  |
| Negative Werte h0_kwh | Arbeitsmappe | 0.0000 | 0.0000 | 0.0000 | pass |  |
| Gültige Werte h25_kwh | Arbeitsmappe | 35040.0000 | 35040.0000 | 0.0000 | pass |  |
| Negative Werte h25_kwh | Arbeitsmappe | 0.0000 | 0.0000 | 0.0000 | pass |  |
| Gültige Werte p25_share | Arbeitsmappe | 35040.0000 | 35040.0000 | 0.0000 | pass |  |
| Negative Werte p25_share | Arbeitsmappe | 0.0000 | 0.0000 | 0.0000 | pass |  |
| Gültige Werte s25_share | Arbeitsmappe | 35040.0000 | 35040.0000 | 0.0000 | pass |  |
| Negative Werte s25_share | Arbeitsmappe | 0.0000 | 0.0000 | 0.0000 | pass |  |
| Gültige Werte pv_kwh_kwp | Arbeitsmappe | 35040.0000 | 35040.0000 | 0.0000 | pass |  |
| Negative Werte pv_kwh_kwp | Arbeitsmappe | 0.0000 | 0.0000 | 0.0000 | pass |  |
| Gültige Werte temperature_c | Arbeitsmappe | 35040.0000 | 35040.0000 | 0.0000 | pass |  |
| Gültige Werte spot_eur_mwh | Arbeitsmappe | 35040.0000 | 35040.0000 | 0.0000 | pass |  |
| Jahresenergie household_kwh | Arbeitsmappe | 3800.0000 | 3800.0000 | 0.0000 | pass | Gemeinsame Jahresenergie ist Modellvorgabe, kein Gütenachweis der Lastform. |
| Jahresenergie h0_kwh | Arbeitsmappe | 3800.0000 | 3800.0000 | -0.0000 | pass | Gemeinsame Jahresenergie ist Modellvorgabe, kein Gütenachweis der Lastform. |
| Jahresenergie h25_kwh | Arbeitsmappe | 3800.0000 | 3800.0000 | -0.0000 | pass | Gemeinsame Jahresenergie ist Modellvorgabe, kein Gütenachweis der Lastform. |
| Jahresanteile p25_share | Arbeitsmappe | 1.0000 | 1.0000 | 0.0000 | pass |  |
| Jahresanteile s25_share | Arbeitsmappe | 1.0000 | 1.0000 | -0.0000 | pass |  |
| Quellkennzeichen pv_replaced | Arbeitsmappe | 94.0000 | 94.0000 | 0.0000 | pass |  |
| Quellkennzeichen pvgis_replaced | Arbeitsmappe | 80.0000 | 80.0000 | 0.0000 | pass |  |
| Quellkennzeichen temperature_replaced | Arbeitsmappe | 70.0000 | 70.0000 | 0.0000 | pass |  |
| Erwartete Strahlungslücken global_wh_m2 | Arbeitsmappe | 80 | 80 | 0.0000 | pass | Nur in PVGIS-Ersatzintervallen erwartungsgemäß leer. |
| Ungültige Strahlung global_wh_m2 | Arbeitsmappe | 0.0000 | 0.0000 | 0.0000 | pass |  |
| Erwartete Strahlungslücken diffuse_wh_m2 | Arbeitsmappe | 80 | 80 | 0.0000 | pass | Nur in PVGIS-Ersatzintervallen erwartungsgemäß leer. |
| Ungültige Strahlung diffuse_wh_m2 | Arbeitsmappe | 0.0000 | 0.0000 | 0.0000 | pass |  |
| Unabhängige Tagesaggregation household_kwh | Arbeitsmappe | 0.0000 | 0 | 0.0000 | pass | Energien summiert, Temperatur gleich langer Intervalle gemittelt. |
| Unabhängige Tagesaggregation h0_kwh | Arbeitsmappe | 0.0000 | 0 | 0.0000 | pass | Energien summiert, Temperatur gleich langer Intervalle gemittelt. |
| Unabhängige Tagesaggregation h25_kwh | Arbeitsmappe | 0.0000 | 0 | 0.0000 | pass | Energien summiert, Temperatur gleich langer Intervalle gemittelt. |
| Unabhängige Tagesaggregation p25_share | Arbeitsmappe | 0.0000 | 0 | 0.0000 | pass | Energien summiert, Temperatur gleich langer Intervalle gemittelt. |
| Unabhängige Tagesaggregation s25_share | Arbeitsmappe | 0.0000 | 0 | 0.0000 | pass | Energien summiert, Temperatur gleich langer Intervalle gemittelt. |
| Unabhängige Tagesaggregation pv_kwh_kwp | Arbeitsmappe | 0.0000 | 0 | 0.0000 | pass | Energien summiert, Temperatur gleich langer Intervalle gemittelt. |
| Unabhängige Tagesaggregation temperature_c | Arbeitsmappe | 0.0000 | 0 | 0.0000 | pass | Energien summiert, Temperatur gleich langer Intervalle gemittelt. |
| PV-Modell Jahresertrag kWh/kWp | Arbeitsmappe | 1084.5027 | 1084.5000 | 0.0027 | pass |  |
| PVGIS-Tagesreferenz vollständig | Arbeitsmappe | 365 | 365 | 0.0000 | pass |  |
| PVGIS Jahresertrag kWh/kWp | Arbeitsmappe | 1166.3852 | 1166.3900 | -0.0048 | pass |  |
| Spot Raster-Jahresmittel EUR/MWh | Arbeitsmappe | 89.3217 | 89.3200 | 0.0017 | pass |  |
| Originalstunden bis September (aus Raster) | Arbeitsmappe | 6551.0000 | 6551.0000 | 0.0000 | pass |  |
| Vier gleiche Preise je Originalstunde | Arbeitsmappe | 6551 | 6551 | 0.0000 | pass | Gleichheit und Raster geprüft; unabhängige Originaldatei liegt nicht vor. |
| Originalviertelstunden ab Oktober (aus Raster) | Arbeitsmappe | 8836.0000 | 8836.0000 | 0.0000 | pass |  |
| Nullpreise | Arbeitsmappe | 347 | separat ausgewiesen | – | pass | Null und negativ sind gültige Preiswerte. |
| Negative Preise | Arbeitsmappe | 2299 | separat ausgewiesen | – | pass | Null und negativ sind gültige Preiswerte. |
| Fehlende Preise | Arbeitsmappe | 0 | separat ausgewiesen | – | pass | Null und negativ sind gültige Preiswerte. |
| Separate Jahreswertezeile | Arbeitsmappe | 1.0000 | 1.0000 | 0.0000 | pass |  |
| WPuQ-Messtage und Tagtypen vollständig | Arbeitsmappe | 365 | 365 | 0.0000 | pass |  |
| WPuQ-Herkunft Datenlogbuch Zeilen 58–64 | Arbeitsmappe | ['2020_data_15min.hdf5', 'SFH20', 'HOUSEHOLD', '35.136', '2.0'] | ['2020_data_15min.hdf5', 'SFH20', 'HOUSEHOLD', '35.136', '2.0'] | – | pass | Dokumentarischer Nachweis; kein erneuter Abruf der HDF5-Rohmessung. |
| Dokumentierte Zuordnung 2025-02-22 | Arbeitsmappe | 2020-02-29 | 2020-02-29 | – | pass |  |
| Dokumentierte Zuordnung 2025-10-19 | Arbeitsmappe | 2020-10-31 | 2020-10-31 | – | pass |  |
| Dokumentierte Zuordnung 2025-10-26 | Arbeitsmappe | 2020-10-25 | 2020-10-25 | – | pass |  |
| WPuQ-Quelltageslängen passend | Arbeitsmappe | 365 | 365 | 0.0000 | pass | Zuordnung der Mappe unverändert; keine Zeitstempelverschiebung. |
| Vier Beispieltage A4:I8 | Arbeitsmappe | 4 | 4 | 0.0000 | pass |  |
