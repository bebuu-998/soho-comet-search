"""Repeatable safety checks for the replay and hash guards."""
import csv,json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import numpy as np
from tracker import load_fit,find,freeze,digest
from score import verify_lock,read

class Checks(unittest.TestCase):
    def test_lock(self):
        verify_lock()
        for code in 'ABCDEF':
            d=Path('batches')/code
            plan=read(d/'plan.json')
            refs=read(d/'source.json')
            self.assertEqual(set(plan),{'fit','mins','hashes'})
            self.assertEqual(len(plan['hashes']),plan['fit'])
            self.assertNotEqual(plan['fit'],len(plan['mins']))
            self.assertTrue(all((q['path'].startswith('fit/'))==(i<plan['fit']) for i,q in enumerate(refs['frames'])))
            for f in refs['frames']:self.assertEqual(digest((d/f['path']).read_bytes()),f['sha256'])
    def test_tamper(self):
        with TemporaryDirectory() as path:
            target=Path(path)/'trial'
            shutil.copytree('batches/B/fit',target/'fit')
            shutil.copyfile('batches/B/plan.json',target/'plan.json')
            f=target/'fit/000.gif'
            f.write_bytes(f.read_bytes()+b'changed')
            with self.assertRaises(ValueError):load_fit(target)
    def test_duplicate_time(self):
        with self.assertRaises(ValueError):find(np.zeros((5,2,2)),[0,10,10,20,30])
    def test_no_stars(self):
        t=np.arange(6)*12
        candidates,_=find(np.zeros((6,1024,1024),dtype=np.float32),t)
        self.assertFalse(candidates)
    def test_csv(self):
        for file in ('positions','followup'):
            with open(file+'.csv',newline='') as f:rows=list(csv.reader(f))
            self.assertEqual(len(rows),67)
            self.assertTrue(all(len(row)==len(rows[0]) for row in rows))
            self.assertEqual(sum(row[2]=='forecast' for row in rows),17)
    def test_scoring(self):
        for f in ('results','followup'):
            for a in read(f+'.json'):
                for row in a['rows']:
                    p=np.array(row['predicted']);q=np.array(row['reference'])
                    self.assertAlmostEqual(row['error'],np.linalg.norm(p-q))
                self.assertEqual(a['passed'],a['recovered'] and a['forecast_pass'] and a['image_hits']>=2)
if __name__=='__main__':unittest.main()
