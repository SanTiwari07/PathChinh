import csv, unittest, tempfile
from dataclasses import replace
from pathlib import Path
from analysis_core import analyse, Point, project_setup, read, outputs
from run import synthetic, validate

class TestCore(unittest.TestCase):
    def setUp(self):
        self.ps=synthetic()
        self.one=[p for p in self.ps if p.track in [0,100]]
    def test_flags(self):
        rows,excluded,stats=analyse(self.ps)
        self.assertEqual([r['track'] for r in rows if r['status']=='review'],[0,1,2])
        self.assertEqual([r['track'] for r in rows if r['status']=='shift_only'],[3,4])
        self.assertEqual(stats[2]['eligible_tracks'],8)
        self.assertEqual(stats[2]['repeat_location'],'insufficient coverage')
        self.assertEqual(stats[0]['per_100'],'')
    def test_no_traffic(self):
        rows,_,_=analyse([p for p in self.one if p.kind=='motorcycle'])
        self.assertFalse(any(r['status']=='review' for r in rows))
    def test_gap(self):
        rows,bad,_=analyse([p for p in self.one if not 41<p.frame<53])
        self.assertFalse(rows);self.assertEqual(bad[0]['reason'],'tracking gap')
    def test_duplicate(self):
        with self.assertRaises(ValueError):analyse(self.one+self.one[:1])
    def test_reverse(self):
        rows,bad,_=analyse([replace(p,s=1-p.s) for p in self.one])
        self.assertFalse(rows);self.assertEqual(len(bad),1)
    def test_drift(self):
        rows,_,_=analyse([replace(p,x=.1+.5*p.s) if p.track==0 else p for p in self.one])
        self.assertTrue(all(r['status']=='no_trigger' for r in rows))
    def test_clock(self):
        with self.assertRaises(ValueError):analyse([replace(p,seconds=0) for p in self.one])
    def test_nan(self):
        with self.assertRaises(ValueError):analyse([replace(self.one[0],x=math.nan)])
    def test_projection(self):
        m=project_setup([(0,100),(100,100),(75,0),(25,0)])
        for a,b in zip(m(50,100/3),(.5,.5)):self.assertAlmostEqual(a,b)
        with self.assertRaises(ValueError):project_setup([(1,2),(2,3),(1,2),(2,2)])
    def test_short(self):
        self.assertFalse(analyse(self.one[:4])[0])
    def test_bad_class(self):
        rows,bad,_=analyse([replace(p,kind='car') if p.frame<60 else p for p in self.one])
        self.assertFalse(rows);self.assertEqual(bad[0]['reason'],'unstable class')
    def test_report(self):
        with tempfile.TemporaryDirectory() as folder:
            outputs(self.ps,folder,'SYNTHETIC TEST')
            self.assertEqual(read(Path(folder)/'tracks.csv'),self.ps)
            self.assertIn('SYNTHETIC TEST',(Path(folder)/'report.html').read_text(encoding='utf-8'))
            t=Path(folder)/'labels.csv'
            t.write_text('status,human_label\nreview,yes\nreview,no\nshift_only,yes\nno_trigger,no\nno_trigger,uncertain\nno_trigger,\n')
            a=validate(t)
            self.assertEqual(a['precision'],.6667)
            self.assertEqual(a['recall_within_tracked_rows'],1.0)
            self.assertEqual(a['missing'],1)

import math
if __name__=='__main__': unittest.main()
