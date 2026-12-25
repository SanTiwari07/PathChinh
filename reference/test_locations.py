import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zone_score import rank_zones,upper_tail
from benchmark import case,check
from analysis_core import analyse
import trajectory
class LocationTests(unittest.TestCase):
    def test_original_failures(self):
        self.assertEqual(check(),[['busy_uniform',[2,3,4,5],[]],['quiet_cluster',[],[3]]])
    def test_nearby_invariance(self):
        a,b=[analyse(list(case(20,3,near=n)))[2] for n in (True,False)]
        for u,v in zip(a,b):
            for k in ['all_shifts','per_100','p_adjusted','repeat_location','eligible_tracks']:
                self.assertEqual(u[k],v[k])
        self.assertEqual((a[2]['nearby_shifts'],b[2]['nearby_shifts']),(20,0))
    def test_high_volume(self):
        rows=[dict(zone=z,track=i,status='review' if i%10==z else 'no_trigger') for z in range(1,6) for i in range(1000)]
        self.assertTrue(all(k['repeat_location']=='no signal' for k in rank_zones(rows)))
    def test_count_does_not_set_rate(self):
        for n,want in [(20,'inspect video'),(1000,'no signal')]:
            rows=[dict(zone=z,track=i,status='shift_only' if i<10 and z==1 else 'no_trigger') for z in range(1,6) for i in range(n)]
            self.assertEqual(rank_zones(rows)[0]['repeat_location'],want)
    def test_repeated_everywhere(self):
        rows=[dict(track=t,zone=z,status='review') for t in range(35) for z in range(1,6)]
        self.assertTrue(all(k['p_adjusted']==1 for k in rank_zones(rows)))
    def test_too_few(self):
        self.assertEqual(analyse(list(case(10,3)))[2][2]['repeat_location'],'insufficient coverage')
    def test_duplicate_ids(self):
        with self.assertRaises(ValueError):rank_zones([dict(track=1,zone=2,status='review')]*2)
    def test_sparse(self):
        self.assertEqual(rank_zones([dict(track=1,zone=1,status='review')])[0]['eligible_tracks'],0)
    def test_probability(self):
        self.assertAlmostEqual(upper_tail([.5,.25,.4],2),.325)
        self.assertEqual(upper_tail([0,1],1),1.)
    def test_noida_input(self):
        by,dt,info=trajectory.load(Path(__file__).parent/'data/NDA_1_first120s.csv')
        self.assertEqual(info['source_rows'],14747);self.assertAlmostEqual(dt,.099175)
        pts=trajectory.convert(by,dt,[-20,120,44,58])
        self.assertEqual(len(pts),7818)
        a=analyse(pts,width=14,length=140)[2]
        self.assertEqual(a[0]['all_shifts'],2)
        self.assertFalse(any(z['repeat_location']=='inspect video' for z in a))
    def test_del_style_fixture(self):
        with TemporaryDirectory() as d:
            f=Path(d)/'fixture.csv'
            f.write_text('Track ID,Type,x [m],y [m],Time [s]\n'+''.join(f'1, Motorcycle,{i},2,{.1001*i}\n' for i in range(175)))
            by,dt,info=trajectory.load(f)
            self.assertAlmostEqual(dt,.1001)
            self.assertEqual(len(trajectory.convert(by,dt,trajectory.region(by,10.5,200))),175)
