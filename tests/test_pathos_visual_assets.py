"""Gated development-only presentation modules, no clinical API changes."""
import re
from pathlib import Path
from fastapi.testclient import TestClient
from medikristal.pathos_workshop_host import app

ROOT=Path(__file__).resolve().parents[1]

def test_visual_modules(monkeypatch):
    monkeypatch.setenv('MEDIKRISTAL_ENV','test')
    monkeypatch.setenv('MEDIKRISTAL_LOCAL_EPISODE_DEMO','1')
    monkeypatch.setenv('MEDIKRISTAL_AUTH_SECRET','x'*64)
    monkeypatch.setenv('MEDIKRISTAL_ALLOW_TEST_TOKEN','0')
    monkeypatch.setenv('MEDIKRISTAL_FRONTEND_DIR',str(ROOT/'frontend'))
    with TestClient(app) as c:
        monkeypatch.delenv('KLINIK_PATHOS_WORKSHOP',raising=False)
        assert c.get('/pathos-visual/bridge.mjs').status_code==404
        monkeypatch.setenv('KLINIK_PATHOS_WORKSHOP','1')
        for p in (ROOT/'frontend').glob('kv-*.mjs'):
            response=c.get('/pathos-visual/'+p.name[3:])
            assert response.status_code==200,p.name
            assert response.content==p.read_bytes()
            assert response.headers['cache-control']=='no-store'
            assert 'application/javascript' in response.headers['content-type']
            assert (ROOT/'backend/medikristal/_assets/frontend'/p.name).read_bytes()==p.read_bytes()
            for imported in re.findall(r'''(?:from\s*|import\s*)["']\./([^"']+\.mjs)["']''',p.read_text()):
                assert (ROOT/'frontend'/('kv-'+imported)).is_file(),(p,imported)
        for asset in ['README.md','k-00000000000000000000.mjs','%2e%2e%2fREADME.md','bridge.py']:
            assert c.get('/pathos-visual/'+asset).status_code==404
        monkeypatch.setenv('MEDIKRISTAL_ENV','production')
        assert c.get('/pathos-visual/bridge.mjs').status_code==404
