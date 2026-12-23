"""Regression tests for AT-003 / AT-004, using the normal isolated test DB."""
from .helpers import new_case, observation_body, post


def test_transition_replay_is_scoped_to_the_case_and_precondition(client, all_headers):
    a = new_case(client, all_headers, 'scope-a')
    b = new_case(client, all_headers, 'scope-b')
    def transition(case, rev):
        return post(client, f"/cases/{case['id']}/transitions", all_headers,
                    {"target": "waiting", "reason": "test"}, "same-transition", rev)
    first = transition(a, a['revision'])
    assert first.status_code == 200
    assert transition(a, a['revision']).json() == first.json()
    for invalid in (transition(b, b['revision']), transition(a, first.json()['revision'])):
        assert invalid.status_code == 409
        assert invalid.json()['code'] == 'idempotency_conflict'
    assert client.get('/api/v1/cases/'+b['id'],headers=all_headers).json() == b


def test_observation_replay_does_not_move_a_source_to_another_case(client, all_headers):
    a = new_case(client, all_headers, 'source-a')
    b = new_case(client, all_headers, 'source-b')
    body = observation_body('one-source')
    def record(case, key, rev):
        return post(client, f"/cases/{case['id']}/observations", all_headers, body, key, rev)
    first = record(a, 'obs-a', a['revision'])
    assert first.status_code == 200
    other = record(b, 'obs-b', b['revision'])
    assert other.status_code == 409
    assert other.json()['code'] == 'source_version_conflict'
    assert client.get('/api/v1/cases/'+b['id'],headers=all_headers).json() == b
    current = client.get('/api/v1/cases/'+a['id'],headers=all_headers).json()
    again = record(a, 'obs-a2', current['revision'])
    assert again.status_code == 200
    assert again.json()['id'] == first.json()['id']
