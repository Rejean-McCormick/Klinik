"""Reachability follows the existing synthetic rules, not a second diagnostic model."""
from medikristal.episode_rules import assessment, combined_package, DEMO_PACKAGE
from medikristal.episode_constellation import project_constellation


def project(obs=None, results=None, package=None, pending=None, closed=False, choices=None):
    obs, results = obs or {}, results or {}
    package = package or combined_package(["abdpain", "cough"])
    return project_constellation({"package": package, "observations": obs, "results": results,
        "assessment": assessment(obs, results, package), "order": {"test": pending} if pending else None,
        "status": "closed" if closed else "open"}, choices or [])


def live(model):
    return {item["id"] for item in model["outcomes"] if item["status"] == "remaining"}


def test_progressive_pruning_and_correction():
    root = project()
    assert root["remaining_count"] == root["initial_count"] == 5
    assert live(root) == {"urgent", "no_indication", "confirmed", "excluded", "unresolved"}
    no_alarm = project({"alarm": "absent"})
    assert live(no_alarm) == live(root) - {"urgent"}
    assert next(b for b in root["branches"] if b["id"] == "absent")["outcomes"] == sorted(live(no_alarm))
    no_cues = project({"alarm": "absent", "belly_cue": "absent", "cough_cue": "absent"})
    assert live(no_cues) == {"no_indication"}
    assert live(project({"alarm": "unknown"})) == {"unresolved"}
    assert live(project({"alarm": "present"})) == {"urgent"}
    assert live(project({"alarm": "absent"})) > live(no_cues)  # corrected/removed observation reopens paths


def test_result_correction_and_indeterminate():
    obs = {"alarm": "absent", "belly_cue": "present", "belly_repeat": "absent", "cough_cue": "absent"}
    model = project(obs, pending="direct")
    assert live(model) == {"confirmed", "excluded", "unresolved"}
    assert next(b for b in model["branches"] if b["id"] == "unusable")["outcomes"] == ["unresolved"]
    assert live(project(obs, {"direct": "positive"})) == {"confirmed"}
    assert live(project(obs, {"direct": "negative"})) == {"excluded"}
    assert live(project(obs, {"direct": "unusable"})) == {"unresolved"}
    assert project(obs, {"direct": "positive"}, closed=True)["branches"] == []


def test_resources_do_not_prune_issues_and_legacy_unknown_retries():
    obs = {"alarm": "absent", "belly_cue": "present", "belly_repeat": "absent", "cough_cue": "absent"}
    available = project(obs, choices=[{"test": "direct", "available": True, "reason": None}])
    blocked = project(obs, choices=[{"test": "direct", "available": False, "reason": "Capacité insuffisante"}])
    assert live(available) == live(blocked)
    assert blocked["branches"][0]["available"] is False
    legacy = project({"alarm": "unknown"}, package=DEMO_PACKAGE)
    uncertain = next(b for b in legacy["branches"] if b["id"] == "unknown")
    assert uncertain["retry"] and set(uncertain["outcomes"]) == live(legacy)
