"""Versioned engineering fixture for the episode engine.

The virtual syndrome and every number are fictional. Nothing from a public
terminology index enters this model.
"""
from __future__ import annotations

from copy import deepcopy

from .planning import BranchCost, expected_cost
from .knowledge import episode_config
from .util import digest

OBSERVATIONS = {
    "discomfort": "Discomfort",
    "itch": "Itching",
    "alarm": "Simulated emergency signal",
}
TESTS = {
    "screen": "Rapid test",
    "confirm": "Confirmatory investigation",
    "direct": "Direct investigation",
}
RESULTS = {
    "positive": "Positive",
    "negative": "Negative",
    "indeterminate": "Indeterminate",
    "unusable": "Unusable sample",
    "not_performed": "Not performed",
}
DEMO_PACKAGE = {
    "namespace": "urn:medikristal:synthetic",
    "procedure": {"id": "hospital-ops-demo", "version": "1", "deadline_minutes": 60,
                  "source": "Procédure Hospital Ops de démonstration",
                  "coverage": "Épisodes fictifs de l’atelier",
                  "steps": [
                      {"id": "collect", "role": "collect", "next": ["urgent", "investigate", "review"]},
                      {"id": "urgent", "role": "sign", "next": ["closed"]},
                      {"id": "investigate", "role": "order", "next": ["waiting", "closed"]},
                      {"id": "waiting", "role": "lab", "next": ["investigate", "review"]},
                      {"id": "review", "role": "sign", "next": ["closed"]},
                      {"id": "closed", "role": "lab", "next": ["review"]},
                  ]},
    "model": {"id": "synthetic-episode-model", "version": "1", "population": "Épisodes fictifs",
              "source": "Table de simulation v1",
              "synthetic_estimates": {"one_symptom": 20, "two_symptoms": 40},
              "measurement": "Fréquence de l’issue fictive A dans les groupes virtuels",
              "denominator": "100 observations fictives pour chaque groupe de symptômes",
              "uncertainty": "Valeurs de fixture définies pour la simulation",
              "branch_weights": {"positive": 20, "negative": 70, "indeterminate": 5,
                                 "unusable": 5, "not_performed": 0}},
}
DEMO_PACKAGE_REF = digest(DEMO_PACKAGE)
UNIFIED_PACKAGE = deepcopy(DEMO_PACKAGE)
UNIFIED_PACKAGE["procedure"].update(
    id="episode-demo-unifie", version="1", source="Protocole du parcours unifié fictif",
)
UNIFIED_PACKAGE["questions"] = {
    "alarm": "Does the scenario include a priority signal?",
    "discomfort": "Is fictional sign A present?",
    "itch": "Is fictional sign B present?",
}
UNIFIED_PACKAGE_REF = digest(UNIFIED_PACKAGE)
# The exercise fixtures describe simulated cues, not patient observations.
FIXTURE_QUESTIONS = {
    "abdpain": ("Abdominal pain", [
        {"code": "belly_cue", "prompt": "Does the fictional scenario describe abdominal discomfort?"},
        {"code": "belly_repeat", "prompt": "Does the discomfort recur in the fictional scenario?", "after_present": "belly_cue"},
    ]),
    "cough": ("Cough", [
        {"code": "cough_cue", "prompt": "Does the fictional scenario describe a coughing fit?"},
        {"code": "cough_repeat", "prompt": "Does the fictional scenario describe a second coughing fit?", "after_present": "cough_cue"},
    ]),
}

# Preserve the legacy two exercises byte-for-byte; reference the two extra
# source-owned engineering fixtures rather than inventing additional rules.
_EXTRA = episode_config()
for _key in ("headache", "backpain"):
    _row = _EXTRA["fixtures"][_key]
    FIXTURE_QUESTIONS[_key] = (_row["label"], _row["questions"])
ALIASES = {(row["region"], row["symptom"]): row["motif"] for row in _EXTRA["aliases"]}


def intake_matches(data: dict) -> list[str]:
    declared = {item["id"] for item in data["motifs"]}
    aliases = ALIASES
    for item in data.get("reported_symptoms", []):
        match = aliases.get((item["region"], item["symptom"]))
        if match:
            declared.add(match)
    return [code for code in FIXTURE_QUESTIONS if code in declared]


def combined_package(matches: list[str]) -> dict:
    package = deepcopy(UNIFIED_PACKAGE)
    package["procedure"].update(id="episode-demo-multimotifs", version="1",
                                source="Fiches fictives de l’atelier MediKristal")
    package["procedure"]["covered_motifs"] = [FIXTURE_QUESTIONS[code][0] for code in matches]
    package["question_plan"] = [{"code": "alarm", "prompt": UNIFIED_PACKAGE["questions"]["alarm"]}]
    for code in matches:
        label, questions = FIXTURE_QUESTIONS[code]
        package["question_plan"].extend({**question, "topic": label} for question in questions)
    return package


DEFAULT_RESOURCES = {
    "screen": {"minutes": 10, "cost_minor": 1500, "capacity": 2},
    "confirm": {"minutes": 40, "cost_minor": 18000, "capacity": 1},
    "direct": {"minutes": 35, "cost_minor": 18000, "capacity": 1},
}


def assessment(observations: dict, results: dict, package: dict = DEMO_PACKAGE) -> dict:
    if observations.get("alarm") == "present":
        return {"phase": "urgent", "next": "Proceed to the urgent scenario workflow.",
                "reason": "The demonstration protocol emergency signal is present.",
                "hypothesis": None, "review_kind": "urgent"}
    questions = package.get("questions")
    plan = package.get("question_plan")
    if plan is None:
        order = package.get("question_order") or questions or OBSERVATIONS
        plan = [{"code": code, "prompt": questions[code] if questions else f"Préciser « {OBSERVATIONS[code]} »"}
                for code in order]
    answered = []
    for question in plan:
        code = question["code"]
        if question.get("after_present") and observations.get(question["after_present"]) != "present":
            continue
        value = observations.get(code)
        if questions and value == "unknown":
            return {"phase": "review", "next": "Review the uncertain answer.",
                    "reason": "The fictional protocol calls for revisiting this answer.",
                    "hypothesis": None, "review_kind": "unresolved",
                    **({"topic": question["topic"]} if "topic" in question else {})}
        if value not in {"present", "absent"}:
            return {"phase": "collect", "next": question["prompt"],
                    "reason": "This information completes the scenario before any request.",
                    "observation": code, "hypothesis": None,
                    **({"topic": question["topic"]} if "topic" in question else {})}
        if code != "alarm":
            answered.append(value)
    if "present" not in answered:
        return {"phase": "review", "next": "Confirm the end of the scenario.",
                "reason": "No sign in the fictional scenario was confirmed.",
                "hypothesis": None, "review_kind": "no_indication"}
    for test in ("confirm", "direct"):
        if test in results:
            result = results[test]
            if result in {"positive", "negative"}:
                return {"phase": "review", "next": "Review and sign the decision.",
                        "reason": f"{TESTS[test]} : {RESULTS[result].lower()}.",
                        "hypothesis": "Fictional syndrome A" if result == "positive" else "Fictional syndrome A excluded",
                        "review_kind": "confirmed" if result == "positive" else "excluded"}
            return {"phase": "review", "next": "Review the result with the team.",
                    "reason": f"{TESTS[test]} : {RESULTS[result].lower()}.",
                    "hypothesis": "Fictional syndrome A to be verified", "review_kind": "unresolved"}
    if results.get("screen") == "negative":
        return {"phase": "review", "next": "Review and sign the decision.",
                "reason": "The fictional rapid test is negative under the scenario rules.",
                "hypothesis": "Fictional syndrome A excluded", "review_kind": "excluded"}
    probability = None
    if not results and not package.get("question_plan"):
        table = package["model"]["synthetic_estimates"]
        group = "two_symptoms" if observations["discomfort"] == observations["itch"] == "present" else "one_symptom"
        probability = {"value_percent": table[group], "source": package["model"]["source"],
                       "population": package["model"]["population"], "denominator": package["model"]["denominator"]}
    return {"phase": "investigate", "next": "Choose the next investigation.",
            "reason": "The observations allow comparison of the scenario investigations.",
            "hypothesis": "Fictional syndrome A to be verified", "estimate": probability}


def investigation_options(results: dict) -> list[tuple[str, bool]]:
    """Structural options, independent of resource constraints."""
    return [("confirm", False), ("direct", False)] if "screen" in results else [
        ("screen", True), ("direct", False)]


def plans(state: dict, results: dict, resources: dict, remaining: float, package: dict) -> list[dict]:
    if state["phase"] != "investigate":
        return []

    def option(test: str, confirmation: bool) -> dict:
        steps = [resources[test]]
        if confirmation:
            steps.append(resources["confirm"])
        costs = [step["cost_minor"] for step in steps]
        delays = [step["minutes"] for step in steps]
        reason = None
        minutes = None if None in delays else sum(delays)
        expected = None
        if None not in costs:
            followups = []
            if confirmation:
                weights = package["model"]["branch_weights"]
                total = sum(weights.values())
                followups = [BranchCost(weight / total, costs[1])
                             for outcome, weight in weights.items() if outcome != "negative"]
            expected = round(expected_cost(costs[0], followups), 2)
        if any(step["available"] <= 0 for step in steps):
            reason = "Insufficient capacity for this workflow."
        elif minutes is None:
            reason = "Unknown turnaround time."
        elif minutes > remaining:
            reason = "The result would exceed the workflow deadline."
        return {"test": test, "label": TESTS[test], "conditional": confirmation,
                "minutes": minutes, "expected_cost_minor": expected,
                "available": reason is None, "reason": reason,
                **({"initial_minutes": delays[0], "confirmation_minutes": delays[1]}
                   if confirmation and package.get("questions") else {})}

    # A screening result remains relevant until replaced by an authorized correction.
    options = [option(test, confirmation) for test, confirmation in investigation_options(results)]
    return sorted(options, key=lambda item: (
        not item["available"], item["expected_cost_minor"] is None,
        item["expected_cost_minor"] or 0, item["minutes"] is None, item["minutes"] or 0, item["test"],
    ))
