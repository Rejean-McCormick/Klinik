"""Read-only, synthetic outcome reachability; assessment remains the authority."""
from functools import lru_cache

from .episode_rules import assessment, investigation_options, RESULTS, TESTS

OUTCOMES = {
    "urgent": "Priority signal",
    "no_indication": "No confirmed sign",
    "confirmed": "Fictional syndrome A retained",
    "excluded": "Fictional syndrome A excluded",
    "unresolved": "Review required",
}
ANSWERS = {"present": "Yes", "absent": "No", "unknown": "Uncertain"}


def project_constellation(episode: dict, choices: list[dict]) -> dict:
    package = episode["package"]

    def key(values):
        return tuple(sorted(values.items()))

    @lru_cache(maxsize=None)
    def reachable(obs_key, res_key, pending=None):
        obs, res = dict(obs_key), dict(res_key)
        state = assessment(obs, res, package)
        if state["phase"] == "collect":
            code = state["observation"]
            outcomes = set()
            for value in ANSWERS:
                updated = {**obs, code: value}
                # Legacy uncertain input can leave the same question open. It
                # does not supply evidence and must not form a recursion cycle.
                if assessment(updated, res, package).get("observation") == code:
                    continue
                outcomes.update(reachable(key(updated), res_key))
            return frozenset(outcomes)
        if state["phase"] == "investigate":
            tests = [pending] if pending else [test for test, _ in investigation_options(res)]
            return frozenset().union(*(reachable(obs_key, key({**res, test: value}))
                                       for test in tests for value in RESULTS))
        return frozenset([state["review_kind"]])

    obs, res = episode["observations"], episode["results"]
    state = episode["assessment"]
    pending = (episode.get("order") or {}).get("test")
    initial = reachable((), ())
    remaining = reachable(key(obs), key(res), pending)
    branches = []
    if episode["status"] == "open":
        if state["phase"] == "collect" and not pending:
            code = state["observation"]
            for value, label in ANSWERS.items():
                updated = {**obs, code: value}
                retry = assessment(updated, res, package).get("observation") == code
                after = remaining if retry else reachable(key(updated), key(res))
                branches.append({"id": value, "label": label, "kind": "answer",
                                 "outcomes": sorted(after), "retry": retry})
        elif state["phase"] == "investigate":
            if pending:
                for value, label in RESULTS.items():
                    after = reachable(key(obs), key({**res, pending: value}))
                    branches.append({"id": value, "label": label, "kind": "result", "outcomes": sorted(after)})
            else:
                for choice in choices:
                    after = reachable(key(obs), key(res), choice["test"])
                    branches.append({"id": choice["test"], "label": TESTS[choice["test"]], "kind": "test",
                                     "outcomes": sorted(after), "available": choice["available"], "reason": choice["reason"]})
    return {"format": "medikristal.constellation/1", "initial_count": len(initial),
            "remaining_count": len(remaining), "outcomes": [
                {"id": code, "label": label, "status": "remaining" if code in remaining else "pruned"}
                for code, label in OUTCOMES.items() if code in initial or code in remaining],
            "branches": branches, "closed": episode["status"] == "closed"}
