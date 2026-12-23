"""AP8: Schnittstelle für Home Assistant ohne laufenden Container. Kontrollwerte, PV und Batterie,
unzulässige Werte, widersprüchliche Modi, Sollwert zur Uhrzeit, Zeitumstellung."""
import unittest
import numpy as np
import pandas as pd
from dene import eingaben, ha_schnittstelle as ha
from dene.importer import DT, TZ

KONTROLLE_A = {"Referenz": 72.85, "Regeln": 63.06, "Optimierung": 57.19}     # EUR, dynamisch, modul1+3


def woche(von, bis):
    """Reihe mit den Spalten, die sollwert() braucht; Werte = laufende Nummer, damit der Treffer erkennbar ist."""
    utc = pd.date_range(pd.Timestamp(von, tz=TZ).tz_convert("UTC"), pd.Timestamp(bis, tz=TZ).tz_convert("UTC"),
                        freq="15min", inclusive="left")
    n = np.arange(len(utc), dtype=float)
    return pd.DataFrame({"ev_kwh": n, "hp_kwh": n, "rod_kwh": n, "battery_charge_kwh": n, "battery_discharge_kwh": 0*n}, index=utc)


class Szenario(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = ha.szenario({}, bild=False)

    def test_a_trifft_kontrollwerte(self):
        k = self.a["kennzahlen"]
        for name, wert in KONTROLLE_A.items():
            self.assertLess(abs(k[name]["Kosten [EUR]"]-wert), 0.30, name)
        self.assertEqual(self.a["aktiv"], "Regeln")
        self.assertEqual(k["Aktive Auswahl"], k["Regeln"])
        self.assertAlmostEqual(self.a["einsparung"], k["Referenz"]["Kosten [EUR]"]-k["Regeln"]["Kosten [EUR]"])
        self.assertEqual(len(self.a["reihen"]["Optimierung"]), 7*96)

    def test_pv_und_batterie_wirken_ohne_eingaben_zu_aendern(self):
        c = ha.szenario({"pv_kwp": 5.0, "batterie_kwh": 5.0}, bild=False)
        ref_a, ref_c = self.a["reihen"]["Referenz"], c["reihen"]["Referenz"]
        self.assertAlmostEqual(ref_c.pv_kwh.sum(), ref_a.pv_kwh.sum()/2, 6)         # PV linear skaliert
        self.assertLessEqual(ref_c.battery_end_kwh.max(), 5.0+1e-9)
        self.assertGreater(ref_c.grid_import_kwh.sum(), ref_a.grid_import_kwh.sum()+1)                # AP4 neu gerechnet
        self.assertGreater(c["kennzahlen"]["Referenz"]["Kosten [EUR]"], self.a["kennzahlen"]["Referenz"]["Kosten [EUR]"])
        self.assertEqual((eingaben.PV_LEISTUNG_KWP, eingaben.BATTERIE_KAPAZITAET_KWH), (10.0, 7.5))
        self.assertEqual(ha.standard()["pv_kwp"], 10.0)

    def test_eigene_auswahl_und_optimierung_mit_netzgrenze(self):
        ohne = ha.szenario({"wp_modus": "normal", "ev_modus": "sofort", "netzladen": False}, bild=False)
        self.assertEqual(ohne["aktiv"], "Eigene Auswahl")      # ohne Maßnahmen wie AP4
        self.assertAlmostEqual(ohne["kennzahlen"]["Aktive Auswahl"]["Kosten [EUR]"], ohne["kennzahlen"]["Referenz"]["Kosten [EUR]"], 6)
        opt = ha.szenario({"wp_modus": "optimiert", "ev_modus": "optimiert", "heizstab": False, "netzgrenze_kw": 6.0})
        self.assertEqual(opt["aktiv"], "Optimierung")
        self.assertLessEqual(opt["kennzahlen"]["Optimierung"]["Netzspitze [kW]"], 6+1e-6)
        self.assertTrue(opt["bild"].startswith(b"\x89PNG"))

    def test_sollwert_zur_uhrzeit(self):
        r = self.a["reihen"]["Aktive Auswahl"]
        s = ha.sollwert(r, pd.Timestamp("2026-12-23 12:07", tz=TZ))              # Mittwoch
        zeile = r.loc[pd.Timestamp("2025-12-03 12:00", tz=TZ)]
        self.assertEqual(s["zeitpunkt"], "2025-12-03T12:00:00+01:00")
        self.assertAlmostEqual(s["EV [kW]"], zeile.ev_kwh/DT)
        self.assertAlmostEqual(s["Batterie [kW]"], (zeile.battery_charge_kwh-zeile.battery_discharge_kwh)/DT)
        montag_frueh = ha.sollwert(r, pd.Timestamp("2026-12-21 06:59", tz=TZ))   # vor 07:00 Uhr: letzter Tag der Woche
        self.assertEqual(montag_frueh["zeitpunkt"], "2025-12-08T06:45:00+01:00")


class Eingaben(unittest.TestCase):
    def test_startwerte_und_auswahl_aus_eingaben(self):
        o = ha.optionen()
        self.assertEqual(o["standard"]["netzgrenze_kw"], eingaben.AP7_NETZGRENZE_KW)
        self.assertEqual([w for w, _ in o["auswahl"]["netzgrenze_kw"]], [None]+[float(x) for x in eingaben.AP7_NETZGRENZEN_VERGLEICH_KW])
        self.assertEqual((o["standard"]["tarif"], o["standard"]["modul"]), (eingaben.TARIF, eingaben.MODUL_14A))
        self.assertEqual(ha.pruefe_einstellungen({}), o["standard"])

    def test_unzulaessige_werte(self):
        for falsch in ({"pv_kwp": 15.5}, {"pv_kwp": -1}, {"batterie_kwh": "5"}, {"batterie_kwh": True}, {"pv_kwp": float("nan")},
                       {"woche": "herbst"}, {"netzgrenze_kw": 7}, {"tarif": "billig"}, {"modul": "modul2"},
                       {"heizstab": "an"}, {"ev_modus": "manuell"}, {"farbe": "blau"}):
            with self.subTest(falsch), self.assertRaises(ValueError):
                ha.pruefe_einstellungen(falsch)
        self.assertEqual(ha.pruefe_einstellungen({"pv_kwp": 0, "batterie_kwh": 15})["batterie_kwh"], 15.0)

    def test_widerspruechliche_modi(self):
        for falsch in ({"wp_modus": "optimiert"}, {"ev_modus": "optimiert", "heizstab": False},
                       {"wp_modus": "optimiert", "ev_modus": "optimiert"},                       # Heizstab an
                       {"wp_modus": "optimiert", "ev_modus": "optimiert", "heizstab": False, "netzladen": False}):
            with self.subTest(falsch), self.assertRaises(ValueError):
                ha.szenario(falsch, bild=False)
        e = ha.abgleichen({"ev_modus": "optimiert"}, "ev_modus")
        self.assertEqual((e["wp_modus"], e["ev_modus"], e["heizstab"], e["netzladen"]), ("optimiert", "optimiert", False, True))
        zurueck = ha.abgleichen({**e, "heizstab": True}, "heizstab")
        self.assertEqual((zurueck["wp_modus"], zurueck["ev_modus"], zurueck["heizstab"]), ("vorheizen", "intelligent", True))
        sofort = ha.abgleichen({**e, "ev_modus": "sofort"}, "ev_modus")
        self.assertEqual((sofort["wp_modus"], sofort["ev_modus"]), ("vorheizen", "sofort"))


class Zeitumstellung(unittest.TestCase):
    def test_fehlende_und_doppelte_stunde(self):
        maerz = woche("2025-03-24 07:00", "2025-03-31 07:00")         # So 30.03.: 02:00 bis 03:00 fehlt
        s = ha.sollwert(maerz, pd.Timestamp("2026-04-05 02:30", tz=TZ))
        self.assertEqual(s["zeitpunkt"], "2025-03-30T01:45:00+01:00")
        oktober = woche("2025-10-20 07:00", "2025-10-27 07:00")       # So 26.10.: 02:00 bis 03:00 doppelt
        sommerzeit = ha.sollwert(oktober, pd.Timestamp("2026-10-25 02:30+02:00"))
        winterzeit = ha.sollwert(oktober, pd.Timestamp("2026-10-25 02:30+01:00"))
        self.assertEqual(sommerzeit, winterzeit)
        self.assertEqual(sommerzeit["zeitpunkt"], "2025-10-26T02:30:00+02:00")    # erster Treffer
        self.assertEqual(len(oktober), 7*96+4)


if __name__ == "__main__":
    unittest.main()
