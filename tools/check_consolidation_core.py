"""Executable integration checks not requiring ORM, HTTP server, or real clinical content."""
from pathlib import Path
import os, hashlib, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from medikristal import episode_rules as rules, kristal_reader, reference_projection as rp
from medikristal.episode_constellation import project_constellation
from medikristal.pathology_reference import load_reference
from medikristal.pathology_overlay import project_compiled
from medikristal.util import digest
import unittest

class ConsolidationCore(unittest.TestCase):
    def test_legacy_episode_digests_unchanged(self):
        self.assertEqual(rules.DEMO_PACKAGE_REF,"sha256:4b161119aa23858bf67fad934ff16c5fa59078a4346c500f1b6b2f6c9e8c6472")
        self.assertEqual(rules.UNIFIED_PACKAGE_REF,"sha256:3d9474dcb1aea8171d7790ab28a075e97d1fcbafd4d0715113cf16c2af5dced7")
        self.assertEqual(digest(rules.combined_package(['abdpain','cough'])),"sha256:6fde0b6203e5b63e83436b5aabcbed30f944a4499b29f57a3c266a82930a2836")
    def test_new_fixture_constellation(self):
        self.assertEqual(rules.intake_matches({'motifs':[],'reported_symptoms':[{'region':'tete','symptom':'douleur'},{'region':'dos','symptom':'douleur'}]}),['headache','backpain'])
        p=rules.combined_package(['headache','backpain'])
        def run(o):
            a=rules.assessment(o,{},p)
            return a, project_constellation({'package':p,'observations':o,'results':{},'assessment':a,'status':'open'},[])
        a,root=run({})
        self.assertEqual(a['observation'],'alarm')
        a,focus=run({'alarm':'absent','head_cue':'present','head_repeat':'absent','back_cue':'absent'})
        self.assertEqual(a['phase'],'investigate')
        self.assertIsNone(a['estimate'])
        self.assertLess(focus['remaining_count'],root['remaining_count'])
        a,unknown=run({'alarm':'unknown'})
        self.assertEqual(a['review_kind'],'unresolved')
        self.assertEqual(unknown['remaining_count'],1)
    def test_klinik_reasoner_kept_synthetic(self):
        ref,_=load_reference(ROOT/'examples/pathology-synthetic.json')
        out=project_compiled(ref,{'a':'present','b':'present'},.01)
        self.assertFalse(out['clinical_use'])
        rows={c['id']:c for c in out['conditions']}
        self.assertEqual(len(rows),6)
        self.assertAlmostEqual(rows['D']['probability'],4/7)
        self.assertEqual(rows['A']['status'],'formally_excluded')
        self.assertIsNone(rows['E']['probability'])
    def test_synthetic_native_observation_unchanged(self):
        path=ROOT/'preuves-2.8/native-workspace-observation'
        rec=path/'derived/medikristal/receipt.json'
        old={k:os.environ.get(k) for k in ('MEDIKRISTAL_KRISTAL_WORKSPACE','MEDIKRISTAL_KRISTAL_RECEIPT_SHA256')}
        try:
            os.environ['MEDIKRISTAL_KRISTAL_WORKSPACE']=str(path)
            os.environ['MEDIKRISTAL_KRISTAL_RECEIPT_SHA256']=hashlib.sha256(rec.read_bytes()).hexdigest()
            view=kristal_reader.read('fr-CA')
            self.assertFalse(view['clinical_admission'])
            self.assertEqual(view['publication'],'not_published')
            self.assertEqual(view['view']['coverage_counts'],{'direct':8,'fallback':0,'missing':0})
        finally:
            for k,v in old.items():
                if v is None:os.environ.pop(k,None)
                else:os.environ[k]=v
    def test_unadmitted_projection_qualifiers(self):
        data={'database_id':'ORPHA:fixture','hpo_id':'HP:123','qualifier':'NOT','aspect':'P'}
        (s,p,o,d),=list(rp.extract('hpo-annotation','fixture','fixture',data))
        self.assertEqual((s,p,o),('ORPHA:fixture','hpo_annotation','HP:123'))
        self.assertEqual(d['qualifier'],'NOT')

if __name__=='__main__':unittest.main(verbosity=2)
