# AP2 – Datenprüfbericht

Datei `daten/DeNe_AP2-AP4_Jahreslastprofil_2025.xlsx`, SHA-256 `5d292e15ebdb6f7c1d91ad290fa5e7a41061ef26335895c968de1a1a7c81b5da`. Die Mappe wird nur gelesen.
Zeitbasis: UTC-Raster mit 35.040 Viertelstunden; Ortsdatum Europe/Berlin (Umstelltage mit 92 bzw. 100 Intervallen).
Lastform WPuQ SFH20 (Messjahr 2020) auf Kalender 2025, Wetter und Spotpreise 2025.

**57 Prüfungen, 0 nicht bestanden.**

## Ersatzwerte

| Kennzeichen | Viertelstunden |
| --- | --- |
| PV-Ergänzung | 94 |
| davon PVGIS-Ersatz (Strahlung leer) | 80 |
| Temperatur-Messlücke ersetzt | 70 |

Ersatzwerte stammen aus der Mappe und werden unverändert übernommen. Null- und Negativpreise sind gültige Werte.

## PV-Vergleich je 1 kWp (35°, Süd)

DWD-basiertes Modell der Mappe 1084.50 kWh/kWp gegenüber PVGIS 1166.39 kWh/kWp: -81.88 kWh/kWp (-7.02 %).
Zwei Modellketten, keine Anlagenmessung.

| Monat | pv_kwh_kwp | pvgis_kwh_kwp | deviation_kwh_kwp | deviation_pct |
| --- | --- | --- | --- | --- |
| 1 | 24.7210 | 34.0847 | -9.3637 | -27.4720 |
| 2 | 50.0905 | 61.3688 | -11.2783 | -18.3779 |
| 3 | 118.6733 | 129.1718 | -10.4985 | -8.1276 |
| 4 | 135.3018 | 135.7699 | -0.4681 | -0.3448 |
| 5 | 150.4279 | 148.6379 | 1.7900 | 1.2043 |
| 6 | 149.3018 | 151.3500 | -2.0481 | -1.3532 |
| 7 | 130.8530 | 132.6069 | -1.7539 | -1.3226 |
| 8 | 133.3603 | 141.2368 | -7.8765 | -5.5768 |
| 9 | 89.7641 | 96.5745 | -6.8105 | -7.0520 |
| 10 | 40.0169 | 46.4442 | -6.4274 | -13.8389 |
| 11 | 34.3106 | 51.4741 | -17.1636 | -33.3440 |
| 12 | 27.6815 | 37.6655 | -9.9841 | -26.5071 |

Zehn Tage mit der größten Abweichung (Spalten `*_replaced_intervals`: Anzahl ersetzter Viertelstunden):

| Datum | pv_kwh_kwp | pv_replaced_intervals | pvgis_replaced_intervals | pvgis_kwh_kwp | deviation_kwh_kwp |
| --- | --- | --- | --- | --- | --- |
| 2025-01-28 | 1.4227 | 0 | 0 | 2.6255 | -1.2028 |
| 2025-02-04 | 1.4207 | 0 | 0 | 2.7298 | -1.3091 |
| 2025-02-16 | 3.2213 | 0 | 0 | 4.5150 | -1.2936 |
| 2025-03-14 | 1.5664 | 0 | 0 | 2.8515 | -1.2851 |
| 2025-06-04 | 3.5994 | 0 | 0 | 4.9058 | -1.3063 |
| 2025-08-04 | 3.6599 | 0 | 0 | 4.8761 | -1.2162 |
| 2025-11-04 | 1.8498 | 0 | 0 | 3.0578 | -1.2080 |
| 2025-11-10 | 1.3735 | 0 | 0 | 2.6225 | -1.2489 |
| 2025-11-23 | 1.3367 | 0 | 0 | 2.6973 | -1.3607 |
| 2025-12-30 | 0.8823 | 0 | 0 | 2.3104 | -1.4281 |

## Alle Prüfungen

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

## Quellenlinks der Mappe

- https://data.bundesnetzagentur.de/Bundesnetzagentur/SharedDocs/Mediathek/Monitoringberichte/MonitoringberichtEnergie2026.pdf#page=179
- https://doi.org/10.1038/s41597-022-01156-1
- https://doi.org/10.5281/zenodo.5642902
- https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/10_minutes/air_temperature/historical/10minutenwerte_TU_02667_20200101_20251231_hist.zip
- https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/10_minutes/solar/historical/
- https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/power/series?longitude=6.974602&latitude=50.936365&installation_height=0&surface_orientation=180&surface_tilt=35&mounting=Fixed&start_time=2024-12-31T23%3A00%3A00&end_time=2025-12-31T23%3A00%3A00&frequency=Hourly&timezone=UTC&irradiance_source=SARAH-3&linke_turbidity_factor_series=2&apply_atmospheric_refraction=true&refracted_solar_zenith=90.833&albedo=0.2&apply_reflectivity_factor=true&solar_position_model=NOAA&solar_incidence_model=Iqbal&horizon_profile=PVGIS&shading_model=PVGIS&zero_negative_solar_incidence_angle=true&solar_time_model=Milne1921&solar_constant=1360.8&perigee_offset=0.048869&eccentricity_correction_factor=0.03344&photovoltaic_module=cSi%3AFree%20standing%202025&photovoltaic_module_type=Mono-Facial&bifacialy_factor=0.7&module_height=1&module_length=2&system_efficiency=0.86&power_model=Huld%202011&peak-power=1&temperature_model=Faiman&radiation_cutoff_threshold=0&angle_output_units=Radians&statistics=false&groupby=None&csv=PVGIS6_KoelnDeutz_2025_1kWp.csv&verbose=0&quiet=false&fingerprint=false&quick_response_code=None&surface_position_optimisation_mode=None&surface_position_optimisation_method=L-BFGS-B&sampling_method_shgo=sobol&number_of_sampling_points=100&iterations=20
- https://reiner-lemoine-institut.de/tool/simbev/
- https://solar.htw-berlin.de/studien/stromspeicher-inspektion-2026
- https://stromchronik.de/strompreis-deutschland/
- https://web.cdn.rheinnetz.de/cms/dokumente/netzentgelte-strom/netzentgelte-strom-ab-dem-01.01.2025.pdf#page=5
- https://www.adac.de/rund-ums-fahrzeug/autokatalog/marken-modelle/vw/vw-id-3/
- https://www.bdew.de/media/documents/2025-03-17_AWH_Aktualisierte_SLP_Strom_2025_Ver%C3%B6ffentlichung.pdf#page=4
- https://www.ise.fraunhofer.de/de/forschungsprojekte/wp-qs-im-bestand.html
- https://www.mobilitaet-in-deutschland.de/pdf/MiD2023_Ergebnisbericht.pdf#page=89
- https://www.saena.de/download/broschueren/BEE_Leitfaden_Photovoltaik.pdf#page=42
- https://www.smard.de/home/downloadcenter/download-marktdaten/
