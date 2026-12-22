# Ergebnistabelle für Word

Jahr 2025; Energien in kWh/a, Quoten in %, Netzspitze als mittlere Viertelstundenleistung in kW.

## Szenarien

| Stufe | load_kwh | pv_kwh | grid_import_kwh | grid_export_kwh | autarkie_pct | eigenverbrauch_pct | grid_import_kw_max |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AP3_referenz | 3800.0000 | 0.0000 | 3800.0000 | 0.0000 | 0.0000 | – | 5.0598 |
| AP4_1_pv | 3800.0000 | 10845.0268 | 1944.5745 | 8989.6013 | 48.8270 | 17.1085 | 4.9981 |
| AP4_2_batterie | 3800.0000 | 10845.0268 | 493.4239 | 7377.2117 | 87.0152 | 31.9761 | 3.8989 |
| AP4_3_waermepumpe | 8800.0000 | 10845.0268 | 4521.5991 | 6378.5895 | 48.6182 | 41.1842 | 5.5526 |
| AP4_4_elektrofahrzeug | 10430.0000 | 10845.0268 | 5799.5912 | 6001.1264 | 44.3951 | 44.6647 | 16.4287 |
| AP4_5_heizstab | 10789.7308 | 10845.0268 | 5799.5912 | 5641.3956 | 46.2490 | 47.9817 | 16.4287 |

## Änderung zur Vorstufe

| Stufe | load_kwh | pv_kwh | grid_import_kwh | grid_export_kwh | autarkie_pct | eigenverbrauch_pct | grid_import_kw_max |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AP3_referenz | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| AP4_1_pv | 0.0000 | 10845.0268 | -1855.4255 | 8989.6013 | 48.8270 | – | -0.0617 |
| AP4_2_batterie | 0.0000 | 0.0000 | -1451.1506 | -1612.3896 | 38.1882 | 14.8675 | -1.0992 |
| AP4_3_waermepumpe | 5000.0000 | 0.0000 | 4028.1753 | -998.6222 | -38.3970 | 9.2081 | 1.6537 |
| AP4_4_elektrofahrzeug | 1630.0000 | 0.0000 | 1277.9921 | -377.4631 | -4.2231 | 3.4805 | 10.8761 |
| AP4_5_heizstab | 359.7308 | 0.0000 | 0.0000 | -359.7308 | 1.8539 | 3.3170 | 0.0000 |

## Änderung zur Basis

| Stufe | load_kwh | pv_kwh | grid_import_kwh | grid_export_kwh | autarkie_pct | eigenverbrauch_pct | grid_import_kw_max |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AP3_referenz | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | – | 0.0000 |
| AP4_1_pv | 0.0000 | 10845.0268 | -1855.4255 | 8989.6013 | 48.8270 | – | -0.0617 |
| AP4_2_batterie | 0.0000 | 10845.0268 | -3306.5761 | 7377.2117 | 87.0152 | – | -1.1609 |
| AP4_3_waermepumpe | 5000.0000 | 10845.0268 | 721.5991 | 6378.5895 | 48.6182 | – | 0.4928 |
| AP4_4_elektrofahrzeug | 6630.0000 | 10845.0268 | 1999.5912 | 6001.1264 | 44.3951 | – | 11.3689 |
| AP4_5_heizstab | 6989.7308 | 10845.0268 | 1999.5912 | 5641.3956 | 46.2490 | – | 11.3689 |

Quotendifferenzen in Prozentpunkten; Eigenverbrauch ohne PV nicht definiert.

Referenzvergleich: gleicher Eingabehash = True; größte absolute Kennzahlenänderung 5422.513414. Parameteränderungen: [{'parameter': 'battery.capacity_kwh', 'reference': 7.0, 'result': 7.5}, {'parameter': 'pv.kwp', 'reference': 5.0, 'result': 10.0}]. Auswirkungen geänderter Parameter siehe Kennzahlenvergleich; unveränderte Komponenten wurden geprüft.