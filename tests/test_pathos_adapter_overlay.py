"""Opt-in tests on exact private Pathos releases, without patient data."""
import os, sys, unittest
from pathlib import Path
backend = Path(__file__).resolve().parents[1] / 'backend'
sys.path.insert(0, str(backend))
from medikristal import pathos_adapter as m
assert Path(m.__file__).resolve() == (backend / 'medikristal/pathos_adapter.py').resolve()
class ContractTests(unittest.TestCase):
    def test_invalid_observation(self):
        with self.assertRaises(ValueError):m.Observation('free text','present')
    def test_missing_store(self):
        with self.assertRaises(m.PathosUnavailable):m.PathosMedicalAdapter(Path('missing'),Path('missing'))
    def test_no_authority(self):
        self.assertFalse(m.envelope()['clinical_use']);self.assertFalse(m.envelope()['identity_admitted'])
@unittest.skipUnless(os.environ.get('PATHOS_MEDICAL_ROOT') and os.environ.get('PATHOS_STAGING_ROOT'),'Explicit private inputs required')
class MedicalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=m.PathosMedicalAdapter(Path(os.environ['PATHOS_MEDICAL_ROOT']),Path(os.environ['PATHOS_STAGING_ROOT']))
    def test_profile(self):
        x=self.a.profile('ORPHA:586',original=True);self.assertEqual(len(x['annotations']),70);self.assertEqual(len(x['details']),83);self.assertTrue(all('original' in r for r in x['annotations']));self.assertTrue(x['original_documents'])
    def test_feature(self):self.assertTrue(any(r['disease_key']=='ORPHA:586' for r in self.a.feature('HP:0000246')['evidence_groups']))
    def test_qid(self):self.assertFalse(self.a.qid('Q178194')['merge_allowed'])
    def test_cumulative(self):
        x=self.a.evaluate([m.Observation('HP:0000246','present'),m.Observation('HP:0000365','absent'),m.Observation('HP:0000716','unknown')],['ORPHA:586','ORPHA:999999999']);self.assertEqual(x['retained'],2);self.assertEqual(x['excluded'],0);a,b=x['candidates'];self.assertEqual(len(a['evidence_groups']),2);self.assertEqual(a['unknown_features'],['HP:0000716']);self.assertEqual(len(b['unknown_features']),3);self.assertTrue(all(r['posterior'] is None for r in x['candidates']))
    def test_conflict(self):
        with self.assertRaises(ValueError):self.a.evaluate([m.Observation('HP:0000246','present'),m.Observation('HP:0000246','absent')],['ORPHA:586'])
    def test_duplicate(self):self.assertEqual(len(self.a.evaluate([m.Observation('HP:0000246','present')]*2,['ORPHA:586'])['observations']),1)
    def test_unknown(self):self.assertEqual(self.a.profile('ORPHA:999999999')['evidence_status'],'unknown')
    def test_negative(self):
        with m.readonly(self.a.db) as c:r=c.execute("select disease_key,feature_key from evidence_group where aspect='phenotype' and negative_count>0 and feature_key like 'HP:%' limit 1").fetchone()
        x=self.a.evaluate([m.Observation(r['feature_key'],'present')],[r['disease_key']]);self.assertEqual(x['excluded'],0);self.assertGreater(x['candidates'][0]['evidence_groups'][0]['negative_count'],0)
@unittest.skipUnless(all(os.environ.get(k) for k in ('PATHOS_PACK_ROOT','PATHOS_FRAMEWORK_ROOT','PATHOS_STAGING_ROOT')),'Explicit Pack and Framework required')
class PackTests(unittest.TestCase):
    def test_actual_view(self):
        a=m.PackReadAdapter(Path(os.environ['PATHOS_PACK_ROOT']),Path(os.environ['PATHOS_FRAMEWORK_ROOT']));x=a.view(Path(os.environ['PATHOS_STAGING_ROOT']));self.assertEqual(len(x['view']['assertions']),88728);self.assertFalse(x['publication_allowed']);self.assertEqual(sum(x['view']['coverage_counts'].values()),44758)
    def test_locale(self):
        a=m.PackReadAdapter(Path(os.environ['PATHOS_PACK_ROOT']),Path(os.environ['PATHOS_FRAMEWORK_ROOT']))
        with self.assertRaises(ValueError):a.view(Path(os.environ['PATHOS_STAGING_ROOT']),'fr')
if __name__=='__main__':unittest.main()
