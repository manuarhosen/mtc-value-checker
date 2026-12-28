from pathlib import Path
import unittest
import tempfile
import mtc_check as m


class Validation(unittest.TestCase):
    def setUp(self):
        self.spec = m.load_limits('sample_limits.csv')
        self.row = m.load_certificate('sample_certificate.csv')[0]

    def test_nonfinite_and_malformed(self):
        for v in ('NaN', 'inf', '-inf', '1e999', 'abc', '', '-2', '1_0'):
            self.assertEqual(m.check([dict(self.row,C=v)],self.spec)[0]['overall'],'CHECK')
        self.assertNotEqual(m.check_value(float('nan'),None,0.03),'PASS')

    def test_limits(self):
        for spec in [{}, *[dict(self.spec,C=x) for x in [(None,None),(1,0),(0,float('nan'))]]]:
            with self.assertRaises(ValueError):
                m.check([self.row],spec)

    def test_mandatory(self):
        for field in list(self.spec):
            with self.assertRaises(ValueError):
                m.check([self.row],{k:v for k,v in self.spec.items() if k!=field})
            self.assertEqual(m.check([dict(self.row,**{field:''})],self.spec)[0]['overall'],'CHECK')

    def test_identity(self):
        for rows in [[],[dict(self.row,heat=' ')],[{}]]:
            with self.assertRaises(ValueError):
                m.check(rows,self.spec)

    def test_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.csv'
            for extra in ['C,,0.04,%,',' c ,,0.04,%,','X,NaN,1,%,']:
                p.write_text(Path('sample_limits.csv').read_text().strip()+'\n'+extra+'\n')
                with self.assertRaises(ValueError):
                    m.load_limits(p)
            for data in ['', 'heat,C\n', 'heat,C,C\nD,1,2',Path('sample_certificate.csv').read_text().splitlines()[0]]:
                p.write_text(data)
                with self.assertRaises(ValueError):
                    m.load_certificate(p)
