import json
from pathlib import Path
import pytest
from medikristal.pathology_overlay import project

REF = json.loads((Path(__file__).resolve().parents[1] / 'examples/pathology-synthetic.json').read_text())

def by_id(model):
    return {row['id']: row for row in model['conditions']}

def test_formal_pruning_and_replay():
    baseline = project(REF, {})
    active = project(REF, {'a':'present', 'b':'present'})
    rows = by_id(active)
    assert rows['A']['status'] == rows['B']['status'] == 'formally_excluded'
    assert active['branches'][0]['formally_excluded']
    assert rows['C']['status'] == 'below_threshold'
    assert rows['D']['probability'] == pytest.approx(4/7)
    assert rows['E']['status'] == 'unquantified'
    assert rows['F']['status'] == 'below_threshold' and rows['F']['visible']
    assert by_id(project(REF, {'a':'unknown'})) == by_id(baseline)
    assert by_id(project(REF, {'b':'present'}))['A']['status'] == 'retained'

def test_threshold_changes_view_not_probability():
    obs = {'a':'present', 'b':'present'}
    low, high = by_id(project(REF, obs, .0001)), by_id(project(REF, obs, .05))
    assert low['C']['visible'] and not high['C']['visible']
    assert low['C']['probability'] == high['C']['probability']

def test_correlated_and_uncovered_not_statistically_pruned():
    rows = by_id(project(REF, {'b':'present','b_repeat':'present'}))
    assert rows['C']['status'] == 'unquantified'
    assert rows['C']['probability'] is None
    assert rows['E']['visible']

def test_rejects_non_synthetic_and_invalid_inputs():
    with pytest.raises(ValueError): project({**REF,'scope':'clinical'}, {})
    with pytest.raises(ValueError): project(REF, {'a':'bad'})
    with pytest.raises(ValueError): project(REF, {}, float('nan'))

def test_demo_http_disabled_unless_explicit_local_mode(client, monkeypatch):
    from dataclasses import replace
    import medikristal.app as app_module
    assert client.get('/pathology-demo').status_code == 404
    assert client.get('/api/v2/pathology-demo').status_code == 404
    monkeypatch.setattr(app_module, 'settings', replace(app_module.settings, local_episode_demo=True))
    assert client.get('/pathology-demo').status_code == 200
    assert client.get('/pathology-demo.js').status_code == 200
    response = client.get('/api/v2/pathology-demo?a=present&b=present')
    assert response.status_code == 200
    assert response.json()['counts']['formally_excluded'] == 2
    assert client.get('/api/v2/pathology-demo?a=bad').status_code == 422


def test_compiled_reference_is_immutable_and_validates_inactive_rules():
    from copy import deepcopy
    from medikristal.pathology_overlay import compile_reference, project_compiled
    ref = deepcopy(REF)
    frozen = compile_reference(ref)
    ref['conditions'][0]['rules']['a']['absent']['value'] = 0
    with pytest.raises(ValueError):
        compile_reference(ref)
    assert project_compiled(frozen, {}) == project(REF, {})
    with pytest.raises(TypeError):
        frozen.groups['a'] = 'wrong'
    with pytest.raises(TypeError):
        frozen.conditions[0].rules['a', 'present'] = None


def test_numeric_saturation_never_creates_formal_exclusion():
    from copy import deepcopy
    ref = deepcopy(REF)
    condition = ref['conditions'][2]
    condition['prior'] = 1e-300
    condition['rules']['a']['present']['value'] = 1e-300
    row = by_id(project(ref, {'a':'present'}, 0))['C']
    assert row['status'] == 'retained' and 0 < row['probability'] < 1
    condition['prior'] = .99
    condition['rules']['a']['present']['value'] = 1e300
    row = by_id(project(ref, {'a':'present'}, 1))['C']
    assert row['status'] == 'below_threshold' and 0 < row['probability'] < 1


def test_reference_cache_bound_to_exact_bytes(tmp_path):
    from medikristal.pathology_reference import load_reference
    p = tmp_path / 'fixture.json'
    p.write_text(json.dumps(REF))
    a, digest = load_reference(p)
    b, digest2 = load_reference(p)
    assert a is b and digest == digest2
    p.write_text(json.dumps({**REF, 'version':'fixture/2'}))
    c, digest3 = load_reference(p)
    assert c.version == 'fixture/2' and digest3 != digest
    p.write_text('{"scope":"synthetic","scope":"clinical"}')
    with pytest.raises(ValueError): load_reference(p)


def test_reference_failure_does_not_serve_stale_projection(client, monkeypatch, tmp_path):
    from dataclasses import replace
    import medikristal.app as app_module
    monkeypatch.setattr(app_module, 'settings', replace(app_module.settings, local_episode_demo=True, frontend_dir=tmp_path))
    path = tmp_path / 'pathology-synthetic.json'
    path.write_text(json.dumps(REF))
    response = client.get('/api/v2/pathology-demo')
    assert response.status_code == 200 and len(response.json()['reference_sha256']) == 64
    assert response.headers['Cache-Control'] == 'no-store'
    path.write_text('invalid json')
    assert client.get('/api/v2/pathology-demo').status_code == 503
    path.unlink()
    assert client.get('/api/v2/pathology-demo').status_code == 503


def test_local_entrypoint_prioritizes_overlay_without_removing_legacy(client, monkeypatch):
    from dataclasses import replace
    import medikristal.app as app_module
    monkeypatch.setattr(app_module, 'settings', replace(app_module.settings, local_episode_demo=True))
    assert client.get('/', follow_redirects=False).headers['location'] == '/pathology-demo'
    for page in ['/episodes', '/episodes?atelier=true', '/console']:
        assert client.get(page).status_code == 200


def test_compiled_and_compatibility_match_all_fixture_states():
    from itertools import product
    from medikristal.pathology_overlay import compile_reference, project_compiled
    frozen = compile_reference(REF)
    for states in product(['present','absent','unknown','not_assessed'], repeat=3):
        observations = dict(zip(REF['features'], states))
        for threshold in [0, .01, .1, 1]:
            result = project_compiled(frozen, observations, threshold)
            assert result == project(REF, observations, threshold)
            assert sum(result['counts'].values()) == len(REF['conditions'])
            for branch in result['branches']:
                members = [r for r in result['conditions'] if r['branch'] == branch['id']]
                assert branch['count'] == len(members)
                assert branch['formally_excluded'] == all(r['status']=='formally_excluded' for r in members)
                assert branch['visible'] == any(r['visible'] for r in members)
