# AP4 – Stufen

Sechs kumulative Stufen auf 35.040 Viertelstunden des Jahres 2025. Eingaben: `dene/eingaben.py`.

| Stufe | Beschreibung |
| --- | --- |
| AP3_referenz | Reine Haushaltslast WPuQ; H25 primärer, H0 ergänzender Vergleich. |
| AP4_1_pv | Haushalt und PV; Direktverbrauch vor Einspeisung. |
| AP4_2_batterie | Zusätzlich Batterie: PV-Überschuss laden, bei Restlast entladen. |
| AP4_3_waermepumpe | Zusätzlich ausschließlich Raumwärme; 5.000-kWh-Ansatz als Skalierungsziel. |
| AP4_4_elektrofahrzeug | Zusätzlich reproduzierbare Fahrten und ungesteuerte Heimladung nach Ankunft. |
| AP4_5_heizstab | Zusätzlich Heizstab für zeitgleiche Raumwärme aus PV-Überschuss nach Batterieladung. |

## Annahmen und Regeln

- PV 10 kWp: PV-Reihe der Mappe je kWp linear skaliert, keine Abregelung.
- Batterie 7.5 kWh nutzbar, Laden/Entladen je 4.6/4.6 kW, Rundlauf 90%. Start leer, nur PV-Überschuss lädt, Restlast entlädt.
- Wärmepumpe nur Raumwärme: Heizgradstunden unter 15 °C gegen 20 °C; einmalige Kalibrierung auf 5000 kWh Strom in Stufe 3, danach gleicher Wärmebedarf. COP-Kennlinie linear interpoliert.
- Elektrofahrzeug 10000 km/a, 16.3 kWh/100 km am Zähler; lädt ab 18 Uhr sofort mit bis zu 11 kW, fertig bis 7 Uhr. Kein Fahrzeug-SoC.
- Heizstab 3 kW: ersetzt zeitgleich WP-Wärme, nur bei PV-Überschuss nach Batterieladung. Kein Wärmespeicher, kein Trinkwarmwasser.
- Autarkie = 1 − Netzbezug/Verbrauch; Eigenverbrauch = (PV − Einspeisung)/PV; Leistung = Viertelstundenenergie/0,25 h.

## Jahreswerte

| Stufe | Verbrauch kWh | PV kWh | Netzbezug kWh | Einspeisung kWh | Autarkie % | Eigenverbrauch % | Netzspitze kW |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AP3_referenz | 3800.0000 | 0.0000 | 3800.0000 | 0.0000 | 0.0000 | – | 5.0598 |
| AP4_1_pv | 3800.0000 | 10845.0268 | 1944.5745 | 8989.6013 | 48.8270 | 17.1085 | 4.9981 |
| AP4_2_batterie | 3800.0000 | 10845.0268 | 493.4239 | 7377.2117 | 87.0152 | 31.9761 | 3.8989 |
| AP4_3_waermepumpe | 8800.0000 | 10845.0268 | 4521.5991 | 6378.5895 | 48.6182 | 41.1842 | 5.5526 |
| AP4_4_elektrofahrzeug | 10430.0000 | 10845.0268 | 5799.5912 | 6001.1264 | 44.3951 | 44.6647 | 16.4287 |
| AP4_5_heizstab | 10789.7308 | 10845.0268 | 5799.5912 | 5641.3956 | 46.2490 | 47.9817 | 16.4287 |

Alle Kennzahlen: `kennzahlen.csv`; Bilanzprüfungen aller Stufen: `bilanzpruefung.csv`.

## Vergleich mit BDEW P25/S25

Normierter Netzbezug der Stufen PV (P25) und PV + Batterie (S25), jeweils Jahressumme 1. Einzelhaus gegenüber geglättetem Gruppenprofil.

| Profil | Viertelstunden-MAE [% des Jahres] | Tages-MAE [% des Jahres] |
| --- | --- | --- |
| P25 | 0.0022 | 0.0875 |
| S25 | 0.0039 | 0.2685 |

| Monat | P25 Modell [%] | P25 BDEW [%] | S25 Modell [%] | S25 BDEW [%] |
| --- | --- | --- | --- | --- |
| 1 | 9.3820 | 14.4999 | 19.9185 | 20.7214 |
| 2 | 11.0767 | 10.5545 | 15.4928 | 12.4089 |
| 3 | 9.4728 | 9.4724 | 1.7855 | 7.8448 |
| 4 | 6.2035 | 7.1753 | 1.0352 | 4.2486 |
| 5 | 5.1037 | 4.5030 | 0.0000 | 1.4654 |
| 6 | 4.3626 | 4.0316 | 0.0000 | 1.0681 |
| 7 | 6.3620 | 4.1915 | 0.0000 | 1.3833 |
| 8 | 7.1390 | 4.6842 | 0.0621 | 1.8669 |
| 9 | 7.8604 | 5.3329 | 3.2176 | 2.1894 |
| 10 | 10.0813 | 7.8659 | 12.4576 | 7.0266 |
| 11 | 10.1547 | 11.5237 | 17.4068 | 15.0479 |
| 12 | 12.8014 | 16.1651 | 28.6240 | 24.7287 |

| Profil | Saison | Modell [%] | BDEW [%] | Abweichung [pp] |
| --- | --- | --- | --- | --- |
| P25 | Frühling | 20.7800 | 21.1507 | -0.3707 |
| P25 | Herbst | 28.0964 | 24.7225 | 3.3739 |
| P25 | Sommer | 17.8636 | 12.9073 | 4.9563 |
| P25 | Winter | 33.2600 | 41.2195 | -7.9595 |
| S25 | Frühling | 2.8206 | 13.5588 | -10.7382 |
| S25 | Herbst | 33.0821 | 24.2639 | 8.8181 |
| S25 | Sommer | 0.0621 | 4.3183 | -4.2562 |
| S25 | Winter | 64.0352 | 57.8590 | 6.1762 |
