"""One offline qualification campaign. Never alters installed Klinik or reference files."""
import argparse, json, os, subprocess, sys, shutil, hashlib, xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
P=argparse.ArgumentParser(description=__doc__)
for n in ('installed','medical-root','index','projection','bridge-root','native-workspace','pathos-root','framework','pack','output','bridge-observation'):
    P.add_argument('--'+n,type=Path,required=True)
P.add_argument("--native-receipt-sha256", required=True, help="Independently verified current namespace receipt SHA-256")
a=P.parse_args()
if len(a.native_receipt_sha256)!=64 or any(c not in "0123456789abcdef" for c in a.native_receipt_sha256):
    P.error("--native-receipt-sha256 must be a lowercase SHA-256 digest")
out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
medical=a.pathos_root/'Pathos-Medical-02';staging=a.pathos_root/'Pathos-Staging-01'
# Strip inherited DB and production flags before ANY application tests or imports.
env={k:v for k,v in os.environ.items() if not (k.startswith('KLINIK_') or k.startswith('PATHOS_') or k.startswith('PYTEST_'))}
env.update({'PYTHONPATH':str(ROOT/'backend')+os.pathsep+str(ROOT),'PYTHONDONTWRITEBYTECODE':'1','PYTHONUTF8':'1',
            'PATHOS_MEDICAL_ROOT':str(medical),'PATHOS_STAGING_ROOT':str(staging),
            'PATHOS_FRAMEWORK_ROOT':str(a.framework),'PATHOS_PACK_ROOT':str(a.pack),'KLINIK_TEST_NATIVE_WORKSPACE':str(a.native_workspace),'KLINIK_TEST_NATIVE_RECEIPT_SHA256':a.native_receipt_sha256,
            'TMPDIR':str(out),'TEMP':str(out),'TMP':str(out)})
report={'schema':'klinik.consolidation-qualification/1','clinical_admission':False,'steps':{}}
def run(name,args,extra=None):
    print('\n=== '+name+' ===',flush=True)
    ee={**env,**(extra or {})}
    with (out/(name+'.log')).open('x',encoding='utf-8') as log:
        try:
            q=subprocess.Popen([str(x) for x in args],cwd=ROOT,env=ee,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
            for line in q.stdout:
                log.write(line);log.flush();print(line,end='',flush=True)
            code=q.wait()
        except OSError as ex:
            log.write(str(ex));code=-1
    report['steps'][name]={'exit_code':code,'status':'PASS' if code==0 else 'BLOCKED_OR_FAIL'}
    return code==0

py=[sys.executable,'-B']
def tool(name,script,*args,extra=None):return run(name,py+[str(ROOT/'tools'/script),*args],extra)
integrity=tool('delivery','check_delivery_integrity.py')
if integrity:
    tool('installed_baseline','check_klinik_baseline.py','--root',a.installed,'--output',out/'baseline.json')
    # Git status/log are evidence, not a write, and can be unavailable in unsupported local checkouts.
    git=shutil.which('git')
    if git:
        run('installed_git_status',[git,'--no-optional-locks','-C',a.installed,'status','--short'])
    else:report['steps']['installed_git_status']={'status':'NOT_RUN','reason':'git unavailable'}
    tool('core','check_consolidation_core.py')
    tool('sources','audit_reconciliation.py','--index',a.index,'--projection',a.projection,'--bridge-status',a.bridge_root/'status.json','--medical-root',a.medical_root,'--klinik-root',a.pathos_root,'--pathos-staging',staging,'--pathos-medical',medical,'--output',out/'sources.json')
    tool('native_bridges','check_native_bridge_receipts.py','--root',a.bridge_root,'--observation',a.bridge_observation,'--output',out/'native-bridges.json')
    # Pin the previously verified synthetic native workspace, not an arbitrary receipt.
    pinned=a.native_receipt_sha256
    run('native_fixture',py+['-c','from klinik.kristal_reader import read; d=read("fr-CA"); assert d["clinical_admission"] is False; assert d["view"]["coverage_counts"]=={"direct":8,"fallback":0,"missing":0}; print("Pinned native synthetic workspace verified")'],{'KLINIK_KRISTAL_WORKSPACE':str(a.native_workspace),'KLINIK_KRISTAL_RECEIPT_SHA256':pinned})
    run('installed_dependencies',py+['-c',"import sys; sys.path.insert(0,'tools'); from build_sbom import _parse_lock, _verify_installed; _verify_installed(_parse_lock()); print('Exact declared dependency versions verified (read-only)')"])
    # Actual dependency versions may differ from the lock; do not report qualification if they do.
    testdeps=run('test_dependencies',py+['-c','import pytest, httpx, fastapi, sqlalchemy, alembic, orjson; print("Runtime/test imports available")'])
    if testdeps:
        run('python_tests',py+['-m','pytest','-q','-p','no:cacheprovider','--junitxml',str(out/'pytest.xml'),'--basetemp',str(out/'pytest-temp'),str(ROOT/'tests')])
        if (out/'pytest.xml').is_file():
            xml=ET.parse(out/'pytest.xml').getroot()
            suites=[xml] if xml.tag=='testsuite' else list(xml.iter('testsuite'))
            totals={k:sum(int(s.attrib.get(k,0)) for s in suites) for k in ('tests','failures','errors','skipped')}
            report['pytest_counts']=totals
            if totals['skipped']:report['steps']['python_tests']['status']='INCOMPLETE_SKIPS'
    else:report['steps']['python_tests']={'status':'NOT_RUN','reason':'missing test dependencies'}
    node=shutil.which('node')
    if node:run('visual_projection_tests',[node,'--test',ROOT/'tests/test_pathos_visual_projection.mjs'])
    else:report['steps']['visual_projection_tests']={'status':'NOT_RUN','reason':'Node unavailable'}
checks=('delivery','core','sources','native_bridges','native_fixture','installed_dependencies','python_tests','visual_projection_tests')
report['verdict']='PASS_ENGINEERING_CAMPAIGN' if all(report['steps'].get(k,{}).get('status')=='PASS' for k in checks) else 'BLOCKED_OR_FAIL'
report['retirement_allowed']=False
report['remaining']='UI review, independent qualification, installed baseline reconciliation, local source and receipt verification'
with (out/'summary.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
print('\n'+report['verdict']+' — '+str(out/'summary.json'),flush=True)
sys.exit(0 if report['verdict']=='PASS_ENGINEERING_CAMPAIGN' else 1)
