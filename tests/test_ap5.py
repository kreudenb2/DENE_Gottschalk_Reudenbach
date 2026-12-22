"""AP5: Fahrpläne mit Flexibilität gegen AP4, Grenzen, Netzladebedingung und Bedienung."""
import contextlib
import copy
import io
import unittest
import numpy as np
import pandas as pd
from test_models import frame, testwerte
from dene import flexibilitaet as flex
from dene.__main__ import MAPPE, lade_ergebnisse, main
from dene.config import load_config, validate_config
from dene.importer import DT, expected_index, import_workbook
from dene.simulation import simulate
from dene.validation import validate_scenario

FLUESSE = ["grid_import_kwh", "grid_export_kwh", "hp_kwh", "ev_kwh", "rod_kwh", "load_kwh",
           "battery_charge_kwh", "battery_discharge_kwh", "battery_end_kwh"]


class Wochen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = load_config()
        cls.quarter = import_workbook(MAPPE).quarter
        cls.jahr = flex.lade_jahr(cls.quarter, cls.c)
        cls.ap4 = lade_ergebnisse([flex.STUFE])[flex.STUFE]
        cls.o = flex.standard_optionen(cls.c)
        cls.z = {w: cls.zeitraum(von) for w, von in flex.WOCHEN.items()}
        cls.e = {w: flex.rechne_zeitraum(z, cls.o) for w, z in cls.z.items()}

    @classmethod
    def zeitraum(cls, von, tage=7):
        return flex.zeitraum(cls.jahr, cls.c, von, pd.Timestamp(von)+pd.Timedelta(days=tage), cls.ap4)

    def test_jahreslauf_unveraendert(self):
        r = simulate(self.jahr["q"], self.c, flex.STUFE, self.jahr["heat"], self.jahr["ev"])
        for k in FLUESSE:
            np.testing.assert_allclose(r[k], self.ap4[k], rtol=0, atol=1e-9, err_msg=k)
        self.assertNotIn("battery_grid_charge_kwh", r)
        self.assertFalse(validate_scenario(r, self.c).failed)

    def test_alles_aus_ist_ap4(self):
        aus = {**self.o, "ev": "sofort", "netzladen": False, "band_k": 0.0}
        for woche, bezug, kosten in [("sommer", 12.64, 4.02), ("uebergang", 195.75, 67.52), ("winter", 209.72, 70.85)]:
            with self.subTest(woche=woche):
                r, _, _ = flex.rechne(self.z[woche], aus, ("wp", "ev", "batterie"))
                for k in FLUESSE:
                    np.testing.assert_allclose(r[k], self.ap4.loc[r.index, k], rtol=0, atol=1e-9, err_msg=k)
                self.assertAlmostEqual(r.grid_import_kwh.sum(), bezug, delta=.005)
                self.assertAlmostEqual(flex.kosten_eur(r, 22.26), kosten, delta=.005)

    def test_ev_zwei_stunden_spaeter(self):
        nacht = lambda r: r.loc["2025-07-22T16:00Z":"2025-07-23T04:45Z", "grid_import_kwh"].sum()
        o = {**self.o, "ev": "manuell", "ev_start_h": 20.0, "ev_leistung_kw": 11.0}
        r, _, _ = flex.rechne(self.z["sommer"], o, ("ev",))
        self.assertAlmostEqual(nacht(self.e["sommer"]["reihen"]["AP4"]), 2.263, delta=.0005)
        self.assertAlmostEqual(nacht(r), 3.304, delta=.0005)

    def test_grenzen_und_bilanzen(self):
        for woche, e in self.e.items():
            for fall, r in e["reihen"].items():
                with self.subTest(woche=woche, fall=fall):
                    np.testing.assert_allclose(r.pv_kwh+r.grid_import_kwh+r.battery_discharge_kwh,
                                               r.load_kwh+r.battery_charge_kwh+r.grid_export_kwh, atol=1e-9)
                    np.testing.assert_allclose(r.hp_heat_kwh+r.rod_heat_kwh, r.space_heat_kwh, atol=1e-9)
                    for k, grenze in [("ev_kwh", 11), ("rod_kwh", 3), ("hp_kwh", 2.72), ("battery_charge_kwh", 4.6), ("battery_discharge_kwh", 4.6)]:
                        self.assertLessEqual(r[k].max()/DT, grenze+1e-9, k)
                    self.assertLessEqual(r.battery_end_kwh.max(), 7.5+1e-9)
                    if "ev_soc_end_kwh" in r:
                        self.assertGreaterEqual((r.ev_soc_begin_kwh-r.ev_demand_kwh).min()/79, .40)
                        self.assertLessEqual(r.ev_soc_end_kwh.max()/79, 1)
                        self.assertAlmostEqual(r.ev_soc_end_kwh.iloc[-1]/79, .70)
                    if "room_end_k" in r:
                        self.assertGreaterEqual(r.room_end_k.min(), 0)
                        self.assertLessEqual(r.room_end_k.max(), 2.2)
                        speicher = 12.95*r.room_end_k.iloc[-1]
                        self.assertAlmostEqual(r.space_heat_kwh.sum(), (r.heat_reference_kwh+r.heat_extra_loss_kwh).sum()+speicher)

    def test_ende_bei_70_prozent_in_allen_modi(self):
        for modus in flex.EV_MODI:
            r, _, _ = flex.rechne(self.z["uebergang"], {**self.o, "ev": modus}, ("ev",))
            self.assertAlmostEqual(r.ev_soc_end_kwh.iloc[-1], .7*79)

    def test_ev_wartet_nur_mit_sonne_und_reserve(self):
        naechte = {w: {p["nacht_ab"]: p["entscheidung"] for p in e["ev_naechte"]["Alles zusammen"]} for w, e in self.e.items()}
        self.assertEqual([n for n, x in naechte["uebergang"].items() if x == "warten"], ["2025-03-14"])
        self.assertNotIn("warten", naechte["winter"].values())
        z = copy.deepcopy(self.z["uebergang"])
        z["config"]["flex"]["ev_start_share"] = .47     # nach zwei Fahrten blieben unter 40 %
        _, protokoll, _ = flex.rechne(z, self.o, ("ev",))
        freitag = next(p for p in protokoll if p["nacht_ab"] == "2025-03-14")
        self.assertEqual((freitag["entscheidung"], freitag["grund"]), ("Netz", "Mindestreserve nach der nächsten Fahrt unterschritten"))

    def test_vorheizen_hysterese_und_heiztage(self):
        for woche, e in self.e.items():
            r = e["reihen"]["Nur Wärmepumpe"]
            theta, gesperrt = r.room_end_k.to_numpy(), False
            for i in range(1, len(r)):
                gesperrt = theta[i-1] >= 2.2-1e-9 or (gesperrt and theta[i-1] > 0)
                if gesperrt:     # aus, bis 20,0 °C erreicht sind
                    self.assertLessEqual(theta[i], theta[i-1], woche)
            ohne_bedarf = r.heat_reference_kwh.groupby(r.date).transform("sum").eq(0) & ~self.z[woche]["q"].heiztag
            self.assertTrue(r.loc[ohne_bedarf, "space_heat_kwh"].eq(0).all())

    def test_netzladen_verdraengt_keine_pv(self):
        for woche, e in self.e.items():
            a, r = e["reihen"]["AP4"], e["reihen"]["Nur Batterie"]
            np.testing.assert_allclose(r.battery_charge_kwh-r.battery_grid_charge_kwh, a.battery_charge_kwh, atol=1e-9)
            np.testing.assert_allclose(r.grid_export_kwh, a.grid_export_kwh, atol=1e-9)
            self.assertLessEqual(flex.kosten_eur(r, 22.26), flex.kosten_eur(a, 22.26)+1e-9, woche)

    def test_spaetere_preise_aendern_fruehere_plaene_nicht(self):
        z = self.z["winter"]
        spaeter = z["q"].date >= "2025-12-05"       # bekannt ab 04.12. 13:00 Uhr
        q = self.quarter.copy()
        q.loc[q.date >= "2025-12-05", "spot_eur_mwh"] = 500-q.spot_eur_mwh
        neu = {**z, "q": flex.lade_jahr(q, self.c)["q"].loc[z["q"].index]}
        a = self.e["winter"]["reihen"]["Alles zusammen"]
        b, _, _ = flex.rechne(neu, self.o, ("wp", "ev", "batterie"))
        vorher = a.index < pd.Timestamp("2025-12-04T12:00Z")
        for k in ("space_heat_kwh", "ev_kwh", "battery_grid_charge_kwh", "grid_import_kwh"):
            np.testing.assert_allclose(a.loc[vorher, k], b.loc[vorher, k], atol=1e-9, err_msg=k)
        self.assertGreater(np.abs(a.grid_import_kwh-b.grid_import_kwh)[spaeter].max(), .1)

    def test_zeitumstellung(self):
        for von in ("2025-03-28", "2025-10-24"):
            z = self.zeitraum(von, 4)
            flex.rechne_zeitraum(z, self.o)
            flex.rechne(z, {**self.o, "ev": "manuell", "ev_start_h": 2.0}, ("ev",))

    def test_jahrespruefung_bleibt_scharf(self):
        r = self.e["winter"]["reihen"]["AP4"]
        fehler = [x["check"] for x in validate_scenario(r, self.z["winter"]["config"]).rows if x["status"] == "error"]
        self.assertEqual(fehler, ["EV-Jahresstrom am Zähler"])
        r = self.e["sommer"]["reihen"]["AP4"]
        fehler = [x["check"] for x in validate_scenario(r, self.c, {"ev_kwh": r.ev_kwh.sum()}).rows if x["status"] == "error"]
        self.assertEqual(fehler, ["battery Anfangszustand"])

    def test_pruefung_findet_falsche_netzladung(self):
        z, r = self.z["winter"], self.e["winter"]["reihen"]["Nur Batterie"].copy()
        r.iloc[5, r.columns.get_loc("battery_grid_charge_kwh")] += .5
        self.assertTrue(validate_scenario(r, z["config"], {"ev_kwh": r.ev_kwh.sum()}).failed)


class Netzladen(unittest.TestCase):
    def lauf(self, preise, last, beginn=48):
        """Leere Batterie, keine PV; beginn 48 ist 12:00 Uhr Ortszeit am 01.01.2025."""
        c = testwerte()
        q = frame(expected_index()[beginn:beginn+len(preise)])
        q["spot_eur_mwh"], q["household_kwh"] = preise, last
        heat = pd.DataFrame({"space_heat_kwh": 0., "cop_space": 4.}, index=q.index)
        ev = pd.DataFrame({"ev_kwh": 0.}, index=q.index)
        netz, sperre = flex.fahrplan_batterie({"q": q, "config": c}, heat, ev)
        r = simulate(q, c, flex.STUFE, heat, ev, netz, sperre)
        self.assertFalse(validate_scenario(r, c).failed)
        return r

    def test_knapp_ueber_und_unter_der_schwelle(self):
        # Von Hand: 1,0 kWh laden kostet 10 + 22,26 = 32,26 ct und ersetzt 0,9 kWh.
        # Bei 13,59 ct sind das 0,9 * 35,85 = 32,265 ct (lohnt), bei 13,58 ct 32,256 ct (lohnt nicht).
        self.assertAlmostEqual((1-.9)*22.26/.9, 2.47, delta=.005)
        r = self.lauf([100., 135.9], [0., .9])
        np.testing.assert_allclose(r.grid_import_kwh, [1, 0], atol=1e-9)
        np.testing.assert_allclose(r.battery_discharge_kwh, [0, .9], atol=1e-9)
        r = self.lauf([100., 135.8], [0., .9])
        np.testing.assert_allclose(r.grid_import_kwh, [0, .9], atol=1e-9)

    def test_netzstrom_wird_zurueckgehalten(self):
        r = self.lauf([50., 100., 400.], [0., .5, .9])
        np.testing.assert_allclose(r.battery_discharge_kwh, [0, .135, .9], atol=1e-9)     # 1,15 kWh Ladegrenze * 0,9 = 0,9 + 0,135

    def test_folgetag_erst_ab_13_uhr(self):
        morgen = 96                                     # 02.01. 00:00 Uhr
        for beginn, erwartet in [(51, 0.), (52, 1.)]:   # 12:45 bzw. 13:00 Uhr
            n = morgen-beginn+1
            preise = np.full(n, 300.); preise[0], preise[-1] = 0., 500.
            last = np.zeros(n); last[-1] = .9
            netz = self.lauf(preise, last, beginn).battery_grid_charge_kwh
            self.assertAlmostEqual(netz.iloc[0], erwartet)


class Bedienung(unittest.TestCase):
    def test_unzulaessige_werte(self):
        for argumente in (["--woche", "herbst"], ["--ev", "schnell"], ["--ev", "manuell", "--ev-start", "12"],
                          ["--ev", "manuell", "--ev-start", "18:10"], ["--ev", "manuell", "--ev-leistung", "22"],
                          ["--ev", "manuell", "--ev-leistung", "0"], ["--ev", "manuell", "--ev-leistung", "viel"],
                          ["--netzladen", "ja"], ["--temperaturband", "3"], ["--temperaturband", "-1"], ["--heizstab", "1"],
                          ["--von", "2025-07-01", "--bis", "2025-07-30"], ["--von", "2024-12-30", "--bis", "2025-01-02"],
                          ["--von", "1.7.2025", "--bis", "2025-07-03"]):
            with self.subTest(argumente=argumente):
                fehler = io.StringIO()
                with contextlib.redirect_stderr(fehler):
                    self.assertEqual(main(["ap5"]+argumente), 2)
                self.assertIn("erlaubt:", fehler.getvalue())

    def test_unpassende_kombination(self):
        for argumente in (["--ev-start", "20"], ["--von", "2025-07-01"], ["--woche", "sommer", "--von", "2025-07-01", "--bis", "2025-07-02"]):
            fehler = io.StringIO()
            with self.subTest(argumente=argumente), contextlib.redirect_stderr(fehler):
                self.assertEqual(main(["ap5"]+argumente), 2)

    def test_eingaben_geprueft(self):
        for key, value in [("ev_capacity_kwh", 0), ("ev_start_share", 1.1), ("ev_reserve_share", .8), ("ev_slow_kw", 12), ("ev_slow_kw", 0),
                           ("band_k", 2.3), ("building_kwh_k", 0), ("preheat_kw", 9), ("grid_charging", 1), ("cheap_share", 1.5), ("surcharge_ct_kwh", -1)]:
            c = copy.deepcopy(load_config()); c["flex"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): validate_config(c)


if __name__ == "__main__": unittest.main()
