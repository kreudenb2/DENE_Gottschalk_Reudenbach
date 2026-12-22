"""Raumwärme, Wärmepumpe und Heizstab."""
import unittest
import numpy as np
import pandas as pd
from test_models import frame, testwerte
from dene.simulation import simulate, heat_demand
from dene.validation import validate_scenario
from dene.importer import expected_index

class SpaceHeat(unittest.TestCase):
    def run_case(self, demand=1., pv=.1, enabled=True, capacity=0., eta=1.):
        c=testwerte();c['battery']['capacity_kwh']=capacity;c['rod']['enabled']=enabled;c['rod']['eta']=eta
        q=frame(expected_index()[48:52]);q['pv_kwh_kwp']=pv
        h=pd.DataFrame({'space_heat_kwh':demand,'cop_space':4.},index=q.index)
        ev=pd.DataFrame({'ev_kwh':0.},index=q.index)
        r=simulate(q,c,'AP4_5_heizstab',h,ev)
        self.assertFalse(validate_scenario(r,c).failed)
        return r
    def test_same_interval_hp_displacement_and_surplus_feedback(self):
        r=self.run_case()
        np.testing.assert_allclose(r.rod_kwh,.2)
        np.testing.assert_allclose(r.hp_kwh,.2)
        np.testing.assert_allclose(r.grid_import_kwh,0)
        np.testing.assert_allclose(r.grid_export_kwh,0,atol=1e-14)
    def test_no_heat_no_rod_even_with_solar(self):
        r=self.run_case(demand=0,pv=10)
        self.assertTrue(r.rod_kwh.eq(0).all());self.assertTrue(r.hp_kwh.eq(0).all())
    def test_disabled_no_rod(self):self.assertTrue(self.run_case(enabled=False).rod_kwh.eq(0).all())
    def test_battery_priority_no_rod(self):self.assertTrue(self.run_case(capacity=7).rod_kwh.eq(0).all())
    def test_no_surplus_no_rod(self):self.assertTrue(self.run_case(pv=0).rod_kwh.eq(0).all())
    def test_heat_and_power_limits(self):
        r=self.run_case(demand=.1,pv=10);np.testing.assert_allclose(r.rod_heat_kwh,.1)
        r=self.run_case(demand=7,pv=10);np.testing.assert_allclose(r.rod_kwh,.75)
    def test_rod_efficiency(self):
        r=self.run_case(pv=10,eta=.8);np.testing.assert_allclose(r.rod_heat_kwh,r.rod_kwh*.8)
    def test_closed_heat_balance_detects_mutation(self):
        r=self.run_case();r.iloc[0,r.columns.get_loc('hp_heat_kwh')]+=.1
        self.assertTrue(validate_scenario(r,testwerte()).failed)
    def test_calibration_only_space_heat(self):
        c=testwerte();q=frame();h,_=heat_demand(q,c)
        self.assertEqual(list(h.columns),['space_heat_kwh','cop_space'])
        self.assertAlmostEqual((h.space_heat_kwh/h.cop_space).sum(),5000)
        self.assertNotIn('thermal',c);self.assertNotIn('dhw_cop',c['heat_pump'])
    def test_freigabe_time_window(self):
        c=testwerte();c['rod']['start_hour']=20;c['rod']['end_hour']=22
        q=frame(expected_index()[48:52]);q['pv_kwh_kwp']=10
        h=pd.DataFrame({'space_heat_kwh':1.,'cop_space':4.},index=q.index)
        r=simulate(q,c,'AP4_5_heizstab',h,pd.DataFrame({'ev_kwh':0.},index=q.index))
        self.assertTrue(r.rod_kwh.eq(0).all())

