import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError
from email.message import Message
import numpy as np
import pandas as pd
from dene.config import load_config, validate_config
from dene.importer import expected_index, TZ, hash_file, snapshot
from dene.simulation import simulate, heat_demand, ev_schedule, scenario_daily
from dene.validation import validate_scenario
from dene.__main__ import local_period
from dene.graph import fetch_bytes, download
from dene.tariffs import spot_value_eur, require_tariff_decisions
from dene.reporting import write_json


def frame(index=None):
    index=expected_index() if index is None else index
    local=index.tz_convert(TZ)
    q=pd.DataFrame(index=index)
    q['local_time']=local; q['date']=local.tz_localize(None).normalize()
    q['household_kwh']=.1; q['pv_kwh_kwp']=0.; q['temperature_c']=5.; q['spot_eur_mwh']=90.
    q['day_type']='Werktag'; q['measurement_day']=pd.Timestamp('2020-01-02')
    for key in ['pv_flag','temperature_flag']: q[key]=''
    for key in ['pv_replaced','pvgis_replaced','temperature_replaced']: q[key]=False
    return q


class Models(unittest.TestCase):
    def setUp(self): self.c=load_config()
    def test_dst_counts_and_spacing(self):
        idx=expected_index(); counts=pd.Series(1,index=idx.tz_convert(TZ)).resample('D').sum()
        self.assertEqual(len(idx),35040); self.assertEqual(len(counts),365)
        self.assertEqual(counts.loc['2025-03-30'],92); self.assertEqual(counts.loc['2025-10-26'],100)
        self.assertTrue((np.diff(idx.asi8)==900*10**9).all())
    def test_local_period_date_inclusive(self):
        a,b=local_period('2025-03-30','2025-03-30'); self.assertEqual((b-a).total_seconds()/3600,23)
        a,b=local_period('2025-10-26','2025-10-26'); self.assertEqual((b-a).total_seconds()/3600,25)
    def test_explicit_fold_offsets(self):
        a,b=local_period('2025-10-26T02:00+02:00','2025-10-26T02:00+01:00')
        self.assertEqual((b-a).total_seconds(),3600)
    def test_bad_period(self):
        with self.assertRaises(ValueError): local_period('2024-12-31','2025-01-01')
    def test_kwh_to_kw(self):
        q=frame(expected_index()[:4]); q['household_kwh']=.5
        r=simulate(q,self.c,'AP4_1_pv'); self.assertEqual(r.load_kw.iloc[0],2)
    def test_spot_units_and_negative_prices(self):
        self.assertEqual(spot_value_eur(10,100),1)
        self.assertEqual(spot_value_eur(10,-100),-1)
    def test_battery_roundtrip_and_limits(self):
        q=frame(expected_index()[:12]); q['household_kwh']=0.
        q.iloc[0:4,q.columns.get_loc('pv_kwh_kwp')]=2
        q.iloc[4:,q.columns.get_loc('household_kwh')]=2
        r=simulate(q,self.c,'AP4_2_batterie')
        self.assertAlmostEqual(r.battery_charge_kwh.max(),4.6*.25)
        self.assertAlmostEqual(r.battery_discharge_kwh.sum()/r.battery_charge_kwh.sum(),.9)
        self.assertFalse(validate_scenario(r,self.c).failed)
    def test_capacity_saturation(self):
        q=frame(expected_index()[:100]); q['pv_kwh_kwp']=10
        r=simulate(q,self.c,'AP4_2_batterie')
        self.assertAlmostEqual(r.battery_end_kwh.max(),7)
        self.assertTrue((r.grid_export_kwh>0).any())
    def test_zero_capacity_equivalent_pv(self):
        q=frame(expected_index()[:100]); q['pv_kwh_kwp']=.05
        self.c['battery']['capacity_kwh']=0
        a=simulate(q,self.c,'AP4_1_pv'); b=simulate(q,self.c,'AP4_2_batterie')
        np.testing.assert_array_equal(a.grid_import_kwh,b.grid_import_kwh)
    def test_state_crosses_midnight(self):
        q=frame(expected_index()[94:98]); q['pv_kwh_kwp']=[1,1,0,0]
        r=simulate(q,self.c,'AP4_2_batterie')
        self.assertGreater(r.battery_begin_kwh.iloc[2],0)
        self.assertAlmostEqual(r.battery_begin_kwh.iloc[2],r.battery_end_kwh.iloc[1])
    def test_validator_detects_injected_energy(self):
        q=frame(expected_index()[:12]); r=simulate(q,self.c,'AP4_2_batterie')
        r.iloc[2,r.columns.get_loc('grid_import_kwh')]+=.5
        self.assertTrue(validate_scenario(r,self.c).failed)
    def test_ev_reproducible_complete_and_no_double_loss(self):
        q=frame(); a,trips=ev_schedule(q,self.c); b,_=ev_schedule(q,self.c)
        pd.testing.assert_frame_equal(a,b)
        self.assertAlmostEqual(a.ev_kwh.sum(),1630); self.assertAlmostEqual(trips.distance_km.sum(),10000)
        self.assertTrue(a.loc[~a.ev_home,'ev_kwh'].eq(0).all())
    def test_ev_midnight_charging(self):
        idx=expected_index()
        q=frame(idx[(idx >= '2025-01-02T23:00Z') & (idx < '2025-01-05T23:00Z')])
        self.c['ev']['charge_kw']=.5; self.c['ev']['km_year']=60
        ev,_=ev_schedule(q,self.c)
        self.assertGreater(ev.loc[q.local_time.dt.hour.eq(0),'ev_kwh'].sum(),0)
        self.assertEqual(ev.ev_pending_end_kwh.iloc[-1],0)
    def test_ev_unfinished_year_rejected(self):
        self.c['ev']['charge_kw']=.5
        with self.assertRaisesRegex(ValueError,'Jahresende'): ev_schedule(frame(),self.c)
    def test_impossible_ev_is_rejected(self):
        self.c['ev']['charge_kw']=.01
        with self.assertRaisesRegex(ValueError,'Ladefenster'): ev_schedule(frame(),self.c)
    def test_hp_space_only_scaling(self):
        q=frame(); h,factor=heat_demand(q,self.c)
        self.assertGreater(factor,0)
        r=simulate(q,self.c,'AP4_3_waermepumpe',heat=h)
        self.assertAlmostEqual(r.hp_kwh.sum(),5000)
        self.assertFalse(validate_scenario(r,self.c).failed)
    def test_hp_impossible_target(self):
        q=frame(); q['temperature_c']=30
        with self.assertRaises(ValueError): heat_demand(q,self.c)
    def test_hp_power_limit(self):
        self.c['heat_pump']['electric_limit_kw']=.01
        with self.assertRaisesRegex(ValueError,'Leistungsgrenze'): simulate(frame(),self.c,'AP4_3_waermepumpe')
    def test_heater_shared_heat_balance(self):
        q=frame(); hours=q.local_time.dt.hour
        q.loc[hours.between(10,15),'pv_kwh_kwp']=.5
        heat,_=heat_demand(q,self.c); ev,_=ev_schedule(q,self.c)
        base=simulate(q,self.c,'AP4_4_elektrofahrzeug',heat,ev)
        rod=simulate(q,self.c,'AP4_5_heizstab',heat,ev)
        self.assertGreater(rod.rod_kwh.sum(),0)
        self.assertLess(rod.hp_kwh.sum(),base.hp_kwh.sum())
        np.testing.assert_array_equal(rod.space_heat_kwh,base.space_heat_kwh)
        self.assertFalse(validate_scenario(rod,self.c).failed)
    def test_thermal_state_not_daily_sum(self):
        q=frame(expected_index()[:100]); q['pv_kwh_kwp']=1
        r=simulate(q,self.c,'AP4_2_batterie'); d=scenario_daily(r)
        self.assertLessEqual(d.battery_end_kwh.max(),7)
    def test_invalid_parameters(self):
        for group,key,value in [('battery','eta_charge',1.2),('ev','home_share',1.1),('pv','kwp',-1),('pv','tilt_deg',40)]:
            c=copy.deepcopy(self.c); c[group][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): validate_config(c)
    def test_typo_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'c.json'; p.write_text('{"pv":{"kwpp":5}}')
            with self.assertRaises(ValueError): load_config(p)
    def test_missing_tariff_decisions(self):
        with self.assertRaisesRegex(ValueError,'AP6'): require_tariff_decisions(self.c,['pv'])
    def test_no_graph_config(self):
        with self.assertRaisesRegex(ValueError,'Tenant-ID'): download(self.c,'.')
    def test_json_is_standard_no_nan(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.json'; write_json(p,{'x':float('nan'),'y':pd.NaT})
            self.assertEqual(json.loads(p.read_text()),{'x':None,'y':None})
    def test_snapshot_rejects_wrong_filetype(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.xlsx'; p.write_text('not a workbook')
            with self.assertRaises(ValueError): snapshot(p,Path(d)/'out')


class GraphSafety(unittest.TestCase):
    def test_redirect_strips_bearer(self):
        class Opener:
            def __init__(self): self.requests=[]
            def open(self,request,timeout):
                self.requests.append(request)
                if len(self.requests)==1:
                    headers=Message(); headers['Location']='https://download.example.test/file'
                    raise HTTPError(request.full_url,302,'found',headers,None)
                return io.BytesIO(b'xlsx')
        o=Opener(); self.assertEqual(fetch_bytes('https://graph.microsoft.com/v1.0/content','secret',o),b'xlsx')
        self.assertEqual(o.requests[0].get_header('Authorization'),'Bearer secret')
        self.assertIsNone(o.requests[1].get_header('Authorization'))
    def test_token_never_sent_to_other_host(self):
        with self.assertRaises(ValueError): fetch_bytes('https://example.test/','secret')
    def test_plain_http_rejected(self):
        with self.assertRaises(ValueError): fetch_bytes('http://example.test/')


if __name__=='__main__': unittest.main()
