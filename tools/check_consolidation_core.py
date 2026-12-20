"""Executable integration checks not requiring ORM, HTTP server, or real clinical content."""
from pathlib import Path
import os, hashlib, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from klinik import episode_rules as rules, kristal_reader, reference_projection as rp
from klinik.episode_constellation import project_constellation
from klinik.pathology_reference import load_reference
from klinik.pathology_overlay import project_compiled
from klinik.util import digest
import unittest

class ConsolidationCore(unittest.TestCase):
    def test_current_synthetic_episode_digests(self):
        self.assertEqual(rules.DEMO_PACKAGE_REF,"sha256:fb8613f892e88e1e20028eed15e02d5f2d6856adb0bf7ad8586718bc4d1b393d")
        self.assertEqual(rules.UNIFIED_PACKAGE_REF,"sha256:6c77e952c5e98ae909378632a56bdf68438ec3a331513cf6a2fad09d16517290")
        self.assertEqual(digest(rules.combined_package(['abdpain','cough'])),"sha256:1f1bef9bcd820697ea7b651cc2c5e963666145c860197c0abf3911017c9d8a68")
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
        configured=os.environ.get('KLINIK_TEST_NATIVE_WORKSPACE')
        expected=os.environ.get('KLINIK_TEST_NATIVE_RECEIPT_SHA256')
        if not configured or not expected:
            self.skipTest('Independent Klinik synthetic workspace and receipt pin required')
        path=Path(configured)
        rec=path/'derived/klinik/receipt.json'
        self.assertEqual(hashlib.sha256(rec.read_bytes()).hexdigest(),expected)
        old={k:os.environ.get(k) for k in ('KLINIK_KRISTAL_WORKSPACE','KLINIK_KRISTAL_RECEIPT_SHA256')}
        try:
            os.environ['KLINIK_KRISTAL_WORKSPACE']=str(path)
            os.environ['KLINIK_KRISTAL_RECEIPT_SHA256']=expected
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
