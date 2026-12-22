import json
from pathlib import Path
import unittest
import numpy as np
import pandas as pd
from test_models import frame
from dene.config import load_config
from dene.simulation import simulate, STAGES
from dene.views import local_period, select_period, daily_view, selected_stages, example_period
from dene.plotting import cumulative_figure, plt

class Revision(unittest.TestCase):
    def test_dst_selection_daily_sum(self):
        q=frame(); r=simulate(q,load_config(),'AP4_1_pv')
        for day,n in [('2025-03-30',92),('2025-10-26',100)]:
            v=select_period(r,local_period(day,day)); d=daily_view(v)
            self.assertEqual(len(v),n); self.assertEqual(d.intervals.iloc[0],n)
            self.assertAlmostEqual(d.load_kwh.sum(),v.load_kwh.sum())
            self.assertFalse(d.partial_day.iloc[0])
    def test_partial_day_marked(self):
        r=simulate(frame(),load_config(),'AP4_1_pv')
        d=daily_view(select_period(r,local_period('2025-03-30T12:00','2025-03-30T18:00')))
        self.assertEqual(d.intervals.iloc[0],24); self.assertTrue(d.partial_day.iloc[0])
    def test_view_inherits_state(self):
        q=frame();q['pv_kwh_kwp']=1
        r=simulate(q,load_config(),'AP4_2_batterie')
        v=select_period(r,local_period('2025-07-22','2025-07-22'))
        self.assertGreater(v.battery_begin_kwh.iloc[0],0)
        self.assertEqual(v.battery_begin_kwh.iloc[0],r.loc[v.index[0],'battery_begin_kwh'])
    def test_pv_linear_scaling_and_flows(self):
        q=frame();q['pv_kwh_kwp']=.1;c=load_config()
        c['pv']['kwp']=.8;a=simulate(q,c,'AP4_1_pv')
        c['pv']['kwp']=5;b=simulate(q,c,'AP4_1_pv')
        np.testing.assert_allclose(b.pv_kwh,a.pv_kwh*6.25)
        np.testing.assert_array_equal(a.household_kwh,b.household_kwh)
        self.assertLessEqual(b.grid_import_kwh.sum(),a.grid_import_kwh.sum())
    def test_selection_and_presets(self):
        self.assertEqual(selected_stages('ev'),['AP4_4_elektrofahrzeug'])
        e=pd.DataFrame({'Saison':['Sommer'],'Datum':['2025-07-22']})
        self.assertEqual(str(example_period(e,'sommer')[0].date()),'2025-07-22')
    def test_common_axes_and_order(self):
        q=frame().iloc[:96];c=load_config();r=simulate(q,c,'AP4_1_pv')
        results={s:r.copy() for s in STAGES}
        for resolution in ('daily','quarter'):
            fig,axes=cumulative_figure(results,resolution=resolution)
            self.assertEqual(len(axes),6 if resolution=='daily' else 8)
            self.assertEqual(len({tuple(a.get_ylim()) for a in axes[:6]}),1)
            self.assertEqual(len({tuple(a.get_xlim()) for a in axes[:6]}),1)
            self.assertTrue(axes[0].get_title(loc='left').startswith('0'))
            self.assertTrue(axes[5].get_title(loc='left').startswith('5'))
            plt.close(fig)
    def test_non_interval_boundary_rejected(self):
        with self.assertRaises(ValueError):local_period('2025-01-01T12:01','2025-01-02')
