"""AP6: Bezugspreis, Kostenfunktion und Kontrollwerte aus gespeicherten Ergebnissen."""
import contextlib
import copy
import io
import unittest
import numpy as np
import pandas as pd
from dene import kosten as k
from dene.__main__ import lade_ergebnisse, lade_wochen, main
from dene.config import load_config, validate_config, MODULE, TARIFE
from dene.importer import TZ

MODUL3 = ("dynamisch", "modul1+3")


def reihe(von, bis, bezug=1., spot=100., einspeisung=0.):
    """Viertelstunden von bis vor bis, Ortszeit, mit konstanten Werten."""
    index = pd.date_range(pd.Timestamp(von, tz=TZ), pd.Timestamp(bis, tz=TZ), freq="15min", inclusive="left").tz_convert("UTC")
    return pd.DataFrame({"spot_eur_mwh": spot, "grid_import_kwh": bezug, "grid_export_kwh": einspeisung}, index=index)


class Kostenfunktion(unittest.TestCase):
    def setUp(self): self.c = load_config()

    def netz(self, zeit):
        ende = pd.Timestamp(zeit)+pd.Timedelta(minutes=15)
        return k.bezugspreis(reihe(zeit, ende), self.c, *MODUL3).netzentgelt.iloc[0]

    def test_tarifgrenzen(self):
        for zeit, preis in [("05:30", 1.73), ("05:45", 5.77), ("17:45", 5.77), ("18:00", 10.34),
                            ("20:00", 10.34), ("20:15", 5.77), ("23:30", 5.77), ("23:45", 1.73)]:
            with self.subTest(zeit=zeit): self.assertEqual(self.netz(f"2025-07-01 {zeit}"), preis)

    def test_modul3_ab_april(self):
        for zeit, preis in [("2025-01-01 18:00", 5.77), ("2025-03-31 18:00", 5.77), ("2025-03-31 23:45", 5.77),
                            ("2025-04-01 00:00", 1.73), ("2025-04-01 18:00", 10.34)]:
            with self.subTest(zeit=zeit): self.assertEqual(self.netz(zeit), preis)

    def test_zeitumstellung(self):
        self.c["tariff"]["module3_from"] = "2025-01-01"
        for tag, n, niedrig in [("2025-03-30", 92, 20), ("2025-10-26", 100, 28)]:   # sonst 24 von 96
            q = reihe(tag, pd.Timestamp(tag)+pd.Timedelta(days=1))
            zone = k.tarifzone(q.index, self.c["tariff"])
            self.assertEqual((len(q), (zone == "niedrig").sum(), (zone == "hoch").sum()), (n, niedrig, 9))
            self.assertAlmostEqual(k.kosten(q, self.c, *MODUL3)["Grundpreis abzüglich Pauschale [EUR]"], 49.5/365)

    def test_negativer_preis_und_bestandteile(self):
        q = reihe("2025-07-01 12:00", "2025-07-01 13:00", bezug=.5, spot=-300., einspeisung=.25)
        e = k.kosten(q, self.c, "dynamisch", "standard")
        # Von Hand: 2 kWh * -30 ct = -0,60 EUR; Netz 0,1154; Abgaben 0,2248; Grundpreis 160/365/24
        erwartet = [-.60, .1154, .2248, 160/365/24]
        erwartet += [.19*sum(erwartet), -.082]
        np.testing.assert_allclose(list(e.values()), erwartet+[sum(erwartet)], atol=1e-12)
        self.assertLess(e[k.KOSTEN], 0)

    def test_fester_tarif_ohne_doppelte_netzentgelte(self):
        p = k.bezugspreis(reihe("2025-07-01", "2025-07-02"), self.c, "fest", "modul1")
        np.testing.assert_allclose(p.bezugspreis, 11.39+5.77+11.24)

    def test_unzulaessige_eingaben(self):
        for key, value in [("name", "flex"), ("module", "modul2"), ("vat", 19), ("grid_ct_kwh", -1), ("export_ct_kwh", "8,2"),
                           ("low_hours", (23.8, 5.75)), ("high_hours", (5, 7)), ("module3_from", "01.04.2025")]:
            c = copy.deepcopy(self.c); c["tariff"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): validate_config(c)
        for argumente in (["--tarif", "variabel"], ["--modul", "modul3"]):
            fehler = io.StringIO()
            with self.subTest(argumente=argumente), contextlib.redirect_stderr(fehler):
                self.assertEqual(main(["ap6"]+argumente), 2)
                self.assertIn("erlaubt:", fehler.getvalue())


class Kontrollwerte(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = load_config()
        cls.ap4 = lade_ergebnisse()
        cls.letzte = cls.ap4["AP4_5_heizstab"]

    def test_handrechnung(self):
        t = pd.Timestamp("2025-12-03 18:00", tz=TZ)
        q = self.letzte.loc[[t.tz_convert("UTC")]]
        p = k.bezugspreis(q, self.c, *MODUL3).iloc[0]
        np.testing.assert_allclose(p, [21.969, 10.34, 11.24, 43.549])
        self.assertAlmostEqual(q.grid_import_kwh.iloc[0]*p.bezugspreis/100*1.19, 1.574, delta=.0005)

    def test_jahreskosten(self):
        soll = {"AP3_referenz": (1354.15, 1222.65, 1219.84), "AP4_1_pv": (95.81, -35.69, -46.21),
                "AP4_2_batterie": (-253.77, -385.26, -386.58), "AP4_3_waermepumpe": (1166.33, 1034.83, 1007.90),
                "AP4_4_elektrofahrzeug": (1649.62, 1518.13, 1525.33), "AP4_5_heizstab": (1679.12, 1547.62, 1554.83)}
        tabelle = k.jahreskosten(self.ap4, self.c)
        self.assertEqual(len(tabelle), 36)
        bestandteile = tabelle.filter(like="[EUR]").drop(columns=[k.KOSTEN, "PV-Gestehungskosten, getrennt [EUR]"])
        np.testing.assert_allclose(bestandteile.sum(axis=1), tabelle[k.KOSTEN], atol=1e-9)
        werte = tabelle.pivot(index=["Tarif", "Stufe"], columns="Variante", values=k.KOSTEN)[list(MODULE)]
        for stufe, zeile in soll.items():
            np.testing.assert_allclose(werte.loc[("dynamisch", stufe)], zeile, atol=.02, err_msg=stufe)
        np.testing.assert_allclose(werte.loc[("fest", "AP4_5_heizstab")], (1687.84, 1556.34, 1563.55), atol=.02)

    def test_modul2(self):
        for tarif, soll in zip(TARIFE, (1696.59, 1719.92)):
            self.assertAlmostEqual(k.kosten_modul2(self.ap4, self.c, tarif)[k.KOSTEN], soll, delta=.02)

    def test_wochen(self):
        tabelle = k.wochenkosten(lade_wochen(self.letzte), self.c)
        self.assertEqual(len(tabelle), 45)
        werte = tabelle[tabelle.Variante == "modul1+3"].set_index(["Woche", "Fall"])[k.KOSTEN]
        for woche, soll in [("sommer", (-9.99, -12.92)), ("winter", (72.85, 63.06)), ("uebergang", (65.37, 54.12))]:
            np.testing.assert_allclose(werte[woche][["AP4", "Alles zusammen"]], soll, atol=.02, err_msg=woche)

    def test_ap1_netzentgelte(self):
        tabelle = k.ap1_vergleich(self.letzte, self.c)
        self.assertAlmostEqual(tabelle["Netzentgelt [EUR/a]"].iloc[0], 506.0825)      # AP1/netzentgelte.py, Modul 1+3
        e = k.kosten(self.letzte, self.c, *MODUL3)
        self.assertAlmostEqual(tabelle["Netzentgelt [EUR/a]"].iloc[3],
                               e["Netzentgelt Arbeitspreis [EUR]"]+e["Grundpreis abzüglich Pauschale [EUR]"])


if __name__ == "__main__": unittest.main()
