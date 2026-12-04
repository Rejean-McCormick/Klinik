"""Development-only Pathos workshop; real source evidence with fictional inputs."""
import os
import pytest
from medikristal import pathos_workshop as w
from medikristal.pathos_adapter import PathosUnavailable
from tests.conftest import signed_token

URL='/api/v2/pathos-workshop/project'
STATES={k:'unknown' for k in w.FEATURES}

@pytest.fixture
def real_port():
    if not all(os.getenv(k) for k in ('PATHOS_MEDICAL_ROOT','PATHOS_STAGING_ROOT')):
        pytest.skip('Explicit private Pathos releases required')
    return w.get_port()

@pytest.fixture
def enabled(monkeypatch):
    monkeypatch.setenv('KLINIK_PATHOS_WORKSHOP','1')
    monkeypatch.setenv('MEDIKRISTAL_LOCAL_EPISODE_DEMO','1')
    monkeypatch.setenv('MEDIKRISTAL_ENV','test')
    return {'Authorization':'Bearer '+signed_token('t','reviewer',['pathos:review'])}


def test_disabled(client, monkeypatch):
    monkeypatch.delenv('KLINIK_PATHOS_WORKSHOP',raising=False)
    assert client.get('/pathos-workshop').status_code==404
    assert client.post(URL,json={'states':STATES}).status_code==404


def test_access_controls(client, enabled, monkeypatch):
    assert client.get('/pathos-workshop').status_code==200
    assert client.get('/pathos-workshop.js').status_code==200
    assert client.post(URL,json={'states':STATES}).status_code==401
    token=signed_token('t','other',['case:read'])
    assert client.post(URL,json={'states':STATES},headers={'Authorization':'Bearer '+token}).status_code==403
    monkeypatch.setenv('MEDIKRISTAL_ENV','production')
    monkeypatch.setenv('MEDIKRISTAL_LOCAL_EPISODE_DEMO','0')
    assert client.get('/pathos-workshop').status_code==404


def test_invalid_request_and_unavailable(client, enabled, monkeypatch):
    def unavailable(): raise PathosUnavailable('private path must not leak')
    monkeypatch.setattr(w,'get_port',unavailable)
    for body in ({'states':{'patient name':'present'}},{'states':STATES,'patient_id':'not accepted'}, {'states':{**STATES,'HP:0000246':'bad'}}):
        assert client.post(URL,json=body,headers=enabled).status_code==422
    r=client.post(URL,json={'states':STATES},headers=enabled)
    assert r.status_code==503 and 'private path' not in r.text


def test_real_http(client, enabled, real_port):
    states={**STATES,'HP:0000246':'present','HP:0000365':'absent','HP:0002069':'present'}
    r=client.post(URL,json={'states':states},headers=enabled)
    assert r.status_code==200,r.text
    assert r.headers['Cache-Control']=='no-store'
    x=r.json();assert x['retained']==len(w.SAMPLE) and x['excluded']==0
    assert x['clinical_use'] is False and x['formal_exclusion_enabled'] is False
    assert all(c['probability'] is None and c['visible'] and c['critical_status']=='unknown_unqualified' for c in x['conditions'])
    by={c['id']:c for c in x['conditions']}
    mixed=next(t for t in by['OMIM:121201']['trace'] if t['feature_key']=='HP:0002069')
    assert mixed['status']=='mixed_reference' and len(mixed['annotations'])==2
    assert all(t['status']=='no_reference_group' for t in by['ORPHA:999999999']['trace'] if t['observation_state']=='present')
    assert by['ORPHA:586']['documented_features']>=2


def test_replay_and_unknown(real_port):
    initial=w.project_evidence(real_port,STATES)
    one=w.project_evidence(real_port,{**STATES,'HP:0000246':'present'})
    two=w.project_evidence(real_port,{**STATES,'HP:0000246':'present','HP:0000365':'absent'})
    assert initial==w.project_evidence(real_port,STATES)
    assert one==w.project_evidence(real_port,{**STATES,'HP:0000246':'present'})
    assert all(r['documented_features']<=next(t['documented_features'] for t in two['conditions'] if t['id']==r['id']) for r in one['conditions'])
    assert all(c['focus']=='not_assessed' for c in initial['conditions'])
    assert sum(initial['counts'].values())==len(w.SAMPLE)
    assert all(c['visible'] for c in two['conditions'])
    no=w.project_evidence(real_port,{**STATES,'HP:0000246':'not_assessed'})
    assert all(not t['annotations'] for c in no['conditions'] for t in c['trace'])


def test_full_annotated_universe(real_port):
    from medikristal.pathos_adapter import Observation
    x=real_port.evaluate([Observation('HP:0000246','present'),Observation('HP:0000365','absent')])
    assert x['retained']==12880 and x['excluded']==0
    assert x['universe_kind']=='annotated_source_keys_not_exhaustive'
    assert all(c['posterior'] is None for c in x['candidates'])


def test_full_corpus_pagination_and_focus(client, enabled, real_port):
    states={**STATES,'HP:0000246':'present','HP:0000365':'absent'}
    body={'states':states,'universe':'annotated','focus_filter':'all_active_documented','page':1}
    r=client.post(URL,json=body,headers=enabled); assert r.status_code==200,r.text
    x=r.json(); assert x['retained']==12880 and x['excluded']==0
    assert x['filtered_count']==x['counts']['all_active_documented']
    assert sum(x['counts'].values())==12880 and len(x['conditions'])<=9
    assert all(c['focus']=='all_active_documented' for c in x['conditions'])
    b={**body,'focus_filter':'some_active_documented'}
    first=client.post(URL,json=b,headers=enabled).json()
    assert first['total_pages']>1
    y=client.post(URL,json={**b,'page':2},headers=enabled).json()
    assert y['retained']==x['retained'] and y['counts']==x['counts']
    assert not ({c['id'] for c in first['conditions']} & {c['id'] for c in y['conditions']})
    z=client.post(URL,json={**body,'focus_filter':'not_assessed'},headers=enabled).json()
    assert z['retained']==12880 and z['filtered_count']==0 and not z['conditions']


def test_isolated_host_exposes_no_patient_api(enabled, real_port):
    from fastapi.testclient import TestClient
    from medikristal.pathos_workshop_host import app
    with TestClient(app) as c:
        assert c.get('/pathos-workshop').status_code==200
        assert c.get('/konstellation-layout.mjs').status_code==200
        assert c.get('/episodes.css').status_code==200
        assert c.get('/console').status_code==404
        assert c.get('/api/v1/cases').status_code==404
        assert c.get('/openapi.json').status_code==404
        assert c.post(URL,json={'states':STATES}).status_code==401
        r=c.post(URL,json={'states':STATES},headers=enabled)
        assert r.status_code==200 and r.headers['Cache-Control']=='no-store'
        assert c.post(URL,json={'states':{'secret':'not a state'}},headers=enabled).status_code==422
        assert 'secret' not in c.post(URL,json={'states':{'secret':'not a state'}},headers=enabled).text
