"""Real-source regression of the unified research workspace."""
import os
import pytest
from medikristal import pathos_workshop as w
from tests.conftest import signed_token

@pytest.fixture
def port():
    if not all(os.getenv(k) for k in ('PATHOS_MEDICAL_ROOT','PATHOS_STAGING_ROOT')):
        pytest.skip('Explicit private Pathos releases required')
    return w.get_port()

@pytest.fixture
def access(monkeypatch):
    monkeypatch.setenv('KLINIK_PATHOS_WORKSHOP','1');monkeypatch.setenv('MEDIKRISTAL_LOCAL_EPISODE_DEMO','1');monkeypatch.setenv('MEDIKRISTAL_ENV','test')
    return {'Authorization':'Bearer '+signed_token('t','reviewer',['pathos:review'])}

def test_catalog(port):
    c=w.catalog_for(port)
    assert len(c.keys)==12880 and len(c.names)==12880 and len(c.features)==11597
    assert c.search_features('sinus inflammation')[0]['key']=='HP:0000246'
    assert c.search_features('headache')[0]['key'] not in w.FEATURES
    assert c.search_features('zzzzqxxxxx')==[]
    assert c.names['OMIM:121201']!='OMIM:121201'

def test_cumulative_auto(port):
    c=w.catalog_for(port); s={}
    for f,expected in zip(w.FEATURES,(56,8,3,0)):
        s[f]='present'; r=w.project_evidence(port,s,universe='annotated',focus_filter='auto',catalog=c)
        assert r['counts'].get('all_active_documented',0)==expected
        assert r['retained']==12880 and r['excluded']==0 and not r['clinical_use']
        assert all(x['probability'] is None for x in r['conditions'])
    assert r['filtered_count']==2253 and r['focus_filter']=='some_active_documented' and len(r['conditions'])==9
    assert all(x['focus']=='some_active_documented' for x in r['conditions'])

def test_search_reference_and_dynamic(port):
    c=w.catalog_for(port); f=c.search_features('headache')[0]['key']
    r=w.project_evidence(port,{f:'absent'},universe='annotated',focus_filter='all',catalog=c,query='cystic fibrosis')
    assert r['retained']==12880 and r['filtered_count']>0
    assert any(x['id']=='ORPHA:586' for x in r['conditions'])
    assert all(t['observation_state']=='absent' for x in r['conditions'] for t in x['trace'])
    with pytest.raises(ValueError):w.project_evidence(port,{'HP:9999999':'present'},catalog=c)
    with pytest.raises(ValueError):w.project_evidence(port,{k:'present' for k in list(c.features)[:25]},catalog=c)

def test_http(client, access, port):
    base='/api/v2/pathos-workshop/'
    assert client.post(base+'search',json={'query':'headache'}).status_code==401
    assert client.post(base+'search',json={'query':'headache'},headers={'Authorization':'Bearer '+signed_token('t','other',['case:read'])}).status_code==403
    assert client.post(base+'search',json={'query':'headache'},headers=access).json()['items']
    assert client.post(base+'explore',json={'states':{'HP:9999999':'present'}},headers=access).status_code==422
    assert client.post(base+'explore',json={'states':{},'patient_id':'not allowed'},headers=access).status_code==422
    r=client.post(base+'explore',json={'states':{}},headers=access)
    assert r.status_code==200 and r.json()['retained']==12880
