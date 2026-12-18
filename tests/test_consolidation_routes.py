"""Merged app must retain both sets of engineering routes and controls."""
from dataclasses import replace
from fastapi.testclient import TestClient
from medikristal import app as app_module, episodes

def test_one_app_contains_original_klinik_and_new_studio(client, all_headers, monkeypatch):
    r=client.get('/api/v2/studio/overview',headers=all_headers)
    assert r.status_code==200 and r.json()['clinical_admission'] is False
    assert client.get('/studio').status_code==200
    assert client.get('/pathology-demo').status_code==404
    assert client.get('/pathos-workshop').status_code==404
    monkeypatch.setattr(app_module,'settings',replace(app_module.settings,local_episode_demo=True))
    monkeypatch.setenv('KLINIK_PATHOS_WORKSHOP','1')
    monkeypatch.setenv('MEDIKRISTAL_LOCAL_EPISODE_DEMO','1')
    assert client.get('/pathology-demo').status_code==200
    r=client.get('/api/v2/pathology-demo',params={'a':'present','b':'present'})
    assert r.status_code==200 and r.json()['clinical_use'] is False
    assert client.get('/pathos-workshop').status_code==200
    assert client.get('/api/v2/studio/overview',headers=all_headers).status_code==200

def test_remote_peer_cannot_spoof_local_workshop_host(monkeypatch):
    monkeypatch.setattr(episodes,'settings',replace(episodes.settings,local_episode_demo=True))
    with TestClient(app_module.app,client=('203.0.113.5',54321)) as c:
        r=c.get('/api/v2/episodes/catalog',headers={'Host':'127.0.0.1:8010'})
        assert r.status_code==401
