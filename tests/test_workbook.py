"""Integrationstests optional mit DENE_TEST_XLSX gegen die echte Mappe."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
import numpy as np
import pandas as pd
from dene.config import load_config
from dene.importer import import_workbook, hash_file
from dene.quality import check_inputs


@unittest.skipUnless(os.environ.get('DENE_TEST_XLSX'),'DENE_TEST_XLSX nicht gesetzt')
class Workbook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.path=Path(os.environ['DENE_TEST_XLSX'])
        cls.before=hash_file(cls.path); cls.c=load_config()
        cls.data=import_workbook(cls.path,cls.tmp.name,cls.c)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def changed(self):
        data=copy.copy(self.data); data.quarter=data.quarter.copy(); return data
    def test_real_workbook_all_checks(self):
        c,d=check_inputs(self.data,self.c)
        self.assertFalse(c.failed,[r for r in c.rows if r['status']!='pass'])
        self.assertEqual(len(d),365); self.assertEqual(len(self.data.quarter),35040)
    def test_source_unchanged(self): self.assertEqual(hash_file(self.path),self.before)
    def test_snapshot_hash(self): self.assertEqual(self.data.metadata['sha256'],self.before)
    def test_missing_interval_stops(self):
        d=self.changed(); d.quarter=d.quarter.iloc[1:]
        c,day=check_inputs(d,self.c); self.assertTrue(c.failed); self.assertIsNone(day)
    def test_duplicate_interval_stops(self):
        d=self.changed(); d.quarter=pd.concat([d.quarter.iloc[:1],d.quarter.iloc[:-1]])
        c,_=check_inputs(d,self.c); self.assertTrue(c.failed)
    def test_missing_temperature_is_error(self):
        d=self.changed(); d.quarter.iloc[1,d.quarter.columns.get_loc('temperature_c')]=np.nan
        c,_=check_inputs(d,self.c); self.assertTrue(c.failed)
    def test_note_not_used_as_quality_flag(self):
        d=self.changed(); d.quarter['note']='beliebiger Text mit Fehler 999'
        c,_=check_inputs(d,self.c); self.assertFalse(c.failed)
    def test_wrong_daily_sum(self):
        d=self.changed(); d.daily_source=d.daily_source.copy()
        d.daily_source.iloc[0,d.daily_source.columns.get_loc('household_kwh')]+=1
        c,_=check_inputs(d,self.c); self.assertTrue(c.failed)
    def test_radiation_gap_outside_flag(self):
        d=self.changed(); d.quarter.iloc[0,d.quarter.columns.get_loc('global_wh_m2')]=np.nan
        c,_=check_inputs(d,self.c); self.assertTrue(c.failed)
    def test_missing_price_not_zero(self):
        d=self.changed(); d.quarter.iloc[0,d.quarter.columns.get_loc('spot_eur_mwh')]=np.nan
        c,_=check_inputs(d,self.c); self.assertTrue(c.failed)
    def test_mapping_preserved(self):
        self.assertEqual(self.data.daily_source.loc['2025-10-26','measurement_day'],pd.Timestamp('2020-10-25'))
        self.assertEqual(self.data.daily_source.loc['2025-02-22','measurement_day'],pd.Timestamp('2020-02-29'))
