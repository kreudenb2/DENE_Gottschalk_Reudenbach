"""AP7: LP mit rollierendem Horizont; kleines Beispiel, Grenzen, Zeitumstellung, Winterwoche, Eingaben. Kein Jahreslauf."""
import contextlib
import io
import unittest
import numpy as np
import pandas as pd
from dene import flexibilitaet as flex, optimierung as opt
from dene.__main__ import MAPPE, lade_ergebnisse, main
from dene.config import load_config
from dene.importer import DT, TZ, import_workbook
from dene.kosten import kosten, KOSTEN

EPS = 1e-6


def beispiel(preise, hh=0.5):
    """Vier Viertelstunden ohne PV, EV und Wärme; Preise brutto in ct/kWh."""
    n, c = len(preise), load_config()
    q = pd.DataFrame({"local_time": pd.date_range("2025-01-06", periods=n, freq="15min", tz=TZ)})
    nein = np.zeros(n, dtype=bool)
    g = {"q": q, "hh": np.full(n, hh), "pv_plan": np.zeros(n), "ref": np.zeros(n), "cop": np.full(n, 3.0), "h_kw_k": .25,
         "heiztag": nein, "zuhause": nein, "bedarf": np.zeros(n), "preis": np.asarray(preise, float), "werktag_abfahrt": nein}
    return g, c


class Klein(unittest.TestCase):
    def test_batterie_kauft_billig_und_verschiebt(self):
        g, c = beispiel([10, 50, 50, 50])
        p = opt.plane(g, 0, 4, opt.anfang(c), opt.ohne_heizstab(c))
        b = c["battery"]
        laden = b["charge_kw"]*DT                                    # 1,15 kWh, volle Leistung im billigen Intervall
        self.assertAlmostEqual(p["laden"][0], laden, 6)
        self.assertAlmostEqual(p["bezug"][0], .5+laden, 6)
        self.assertAlmostEqual(p["entladen"][1:].sum(), laden*b["eta_charge"]*b["eta_discharge"], 6)
        self.assertAlmostEqual(p["bezug"][1:].sum(), 1.5-laden*b["eta_charge"]*b["eta_discharge"], 6)
        self.assertAlmostEqual(p["batterie"][-1], 0, 6)
        self.assertLess(p["einspeisung"].max(), EPS)                 # keine Batterieeinspeisung, auch wenn Preis gleich

    def test_zeitumstellung(self):
        for tag, stunden in (("2025-03-29", 23), ("2025-10-25", 25)):
            von, bis = (pd.Timestamp(tag)+pd.Timedelta(days=d) for d in (0, 3))
            utc = pd.date_range(von.tz_localize(TZ).tz_convert("UTC"), bis.tz_localize(TZ).tz_convert("UTC"), freq="15min", inclusive="left")
            ort = utc.tz_convert(TZ)
            q = pd.DataFrame({"local_time": ort, "date": ort.tz_localize(None).normalize()}, index=utc)
            teile = opt.abschnitte(q)
            self.assertEqual(teile[0][0], 0)
            for s, x, h in teile[1:]:
                self.assertEqual((ort[s].hour, ort[s].minute), (13, 0))
                self.assertTrue(h == len(q) or (ort[h].hour, ort[h].minute) == (0, 0))   # Ende des Folgetags
                self.assertTrue(x == len(q) or (ort[x].hour, ort[x].minute) == (13, 0))
            s, x, h = teile[1]                                            # Plan um 13:00 Uhr vor der Umstellungsnacht
            self.assertEqual((x-s)*DT, stunden)
            self.assertEqual((h-s)*DT, 11+stunden)


class Woche(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = load_config()
        cls.ap4 = lade_ergebnisse([flex.STUFE])[flex.STUFE]
        jahr = flex.lade_jahr(import_workbook(MAPPE).quarter, cls.c)
        von = pd.Timestamp(flex.WOCHEN["winter"])
        cls.z = flex.zeitraum(jahr, cls.c, von, von+pd.Timedelta(days=7), cls.ap4)
        cls.g = opt.grundlage(cls.z["q"], cls.z["heat"], cls.z["ev"], cls.z["h_kw_k"], cls.z["config"])
        cls.start = opt.anfang(cls.z["config"], cls.z["config"]["battery"]["initial_kwh"])
        cls.r, cls.pruefung = opt.optimiere(cls.g, cls.z["config"], cls.start, ev_ende=cls.start["ev_stand"])

    def test_winterwoche_kosten(self):
        self.assertFalse(self.pruefung.failed)
        self.assertAlmostEqual(kosten(self.ap4.loc[self.r.index], self.c)[KOSTEN], 72.85, delta=.02)
        self.assertAlmostEqual(kosten(self.r, self.c)[KOSTEN], 57.19, delta=.30)

    def test_grenzen_aller_speicher(self):
        r, f, b = self.r, self.c["flex"], self.c["battery"]
        self.assertTrue(r.battery_end_kwh.between(-EPS, b["capacity_kwh"]+EPS).all())
        self.assertLessEqual(r.battery_charge_kwh.max(), b["charge_kw"]*DT+EPS)
        self.assertLessEqual(r.battery_discharge_kwh.max(), b["discharge_kw"]*DT+EPS)
        kap = f["ev_capacity_kwh"]
        self.assertTrue(r.ev_soc_end_kwh.between(f["ev_reserve_share"]*kap-EPS, kap+EPS).all())
        self.assertLessEqual(r.ev_kwh.max(), self.c["ev"]["charge_kw"]*DT+EPS)
        self.assertLess(r.ev_kwh[~self.g["zuhause"]].max(), EPS)
        self.assertTrue(r.room_end_k.between(-EPS, f["band_k"]+EPS).all())
        self.assertLessEqual(r.hp_kwh.max(), f["preheat_kw"]*DT+EPS)
        self.assertLess(r.rod_kwh.abs().max(), EPS)

    def test_ev_werktags_um_7_uhr(self):
        ziel = self.c["flex"]["ev_start_share"]*self.c["flex"]["ev_capacity_kwh"]
        abfahrt = self.g["werktag_abfahrt"]
        self.assertGreater(abfahrt.sum(), 0)
        self.assertTrue((self.r.ev_soc_begin_kwh[abfahrt] >= ziel-EPS).all())

    def test_keine_batterieeinspeisung(self):
        r = self.r
        self.assertTrue((r.grid_export_kwh <= r.pv_kwh+EPS).all())
        self.assertTrue((r.battery_discharge_kwh <= r.household_kwh+r.ev_kwh+r.hp_kwh+EPS).all())

    def test_netzgrenze_eingehalten(self):
        r, p = opt.optimiere(self.g, self.z["config"], self.start, 6, self.start["ev_stand"])
        self.assertFalse(p.failed)
        self.assertLessEqual(r.grid_import_kwh.max(), 6*DT+EPS)
        self.assertGreaterEqual(kosten(r, self.c)[KOSTEN], kosten(self.r, self.c)[KOSTEN]-EPS)

    def test_unloesbare_netzgrenze(self):
        with self.assertRaisesRegex(ValueError, "Netzgrenze 0,5 kW nicht lösbar.*größere Netzgrenze"):
            opt.optimiere(self.g, self.z["config"], self.start, .5)


class Eingaben(unittest.TestCase):
    def test_unzulaessige_eingabe(self):
        for argv, text in ((["--woche", "herbst"], "--woche: 'herbst' ist unzulässig"), (["--netzgrenze", "-3"], "Netzgrenze '-3.0'"),
                           (["--netzgrenze", "viel"], "keine Zahl"), (["--tarif", "billig"], "Tarif 'billig'")):
            fehler = io.StringIO()
            with contextlib.redirect_stderr(fehler):
                self.assertEqual(main(["ap7", *argv]), 2)
            self.assertIn(text, fehler.getvalue())
        g, c = beispiel([10, 20])
        with self.assertRaisesRegex(ValueError, "Netzgrenze '0' ist unzulässig"):
            opt.optimiere(g, c, opt.anfang(c), 0)


if __name__ == "__main__":
    unittest.main()
