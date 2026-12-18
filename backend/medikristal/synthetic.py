from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import knowledge
from .util import artifact_ref, digest, now_iso

SYN = "urn:medikristal:synthetic"
MODEL = artifact_ref("synthetic-binary", "0.1.0")
SCORE_MODEL = artifact_ref("synthetic-score", "0.1.0")
PROTOCOL = artifact_ref("synthetic-protocol", "0.1.0")
POLICY = artifact_ref("synthetic-pareto", "0.1.0")
AUTH_POLICY = artifact_ref("engineering-only", "0.1.0")
RIGHTS = artifact_ref("synthetic-rights", "0.1.0")
CONSTRAINTS = artifact_ref("synthetic-constraints", "0.1.0")
SYN_RELEASE = artifact_ref("synthetic-release", "0.1.0")


def concept(code: str) -> dict:
    return {"system": SYN, "code": code, "version": "1"}


def _test_value(observations: list[dict]) -> bool | None:
    candidates = [o for o in observations if o.get("concept") == concept("SYN-T1") and o.get("status") != "entered_in_error" and o.get("quality") == "usable"]
    for obs in reversed(candidates):
        if obs.get("presence") in {"unknown", "not_assessed"}:
            return None
        value = obs.get("value")
        if obs.get("presence") == "absent":
            return False
        if isinstance(value, dict) and value.get("kind") == "boolean":
            return bool(value.get("value"))
    return None


def evaluate(case: dict, observations: list[dict], request: dict, content: dict | None = None) -> dict:
    params = knowledge.parameters(content)
    model_refs = request.get("model_refs", [])
    requested_model = next((m for m in model_refs if m.get("id") == MODEL["id"]), None)
    requested_score = next((m for m in model_refs if m.get("id") == SCORE_MODEL["id"]), None)
    base = {
        "case_id": case["id"],
        "case_revision": case["revision"],
        "knowledge_release": request["knowledge_release"],
        "evaluation_time": request["evaluation_time"],
        "intended_use": request["intended_use"],
        "stale": False,
        "synthetic": True,
        "limitations": ["Fixture d'ingénierie synthétique; aucune validation clinique."],
        "trace": [],
        "engine_version": "synthetic-oracle/1",
    }
    if request["intended_use"] != "engineering" or not case.get("synthetic", False):
        base.update({"status": "out_of_scope", "hypotheses": [], "missing_inputs": [], "limitations": base["limitations"] + ["Le modèle synthétique est interdit hors engineering."]})
    elif requested_model is None and requested_score is None:
        base.update({"status": "out_of_scope", "hypotheses": [], "missing_inputs": [], "limitations": base["limitations"] + ["Aucun modèle synthétique applicable demandé."]})
    elif requested_model is None and requested_score is not None:
        base.update({
            "status": "complete",
            "hypotheses": [{
                "concept": concept("SYN-D1"), "kind": "score", "probability": None, "score": params["synthetic-score"]["score"],
                "qualitative": None, "interval": None, "target_event": "Similarité fictive SYN-D1",
                "horizon": "instant synthétique", "model_ref": SCORE_MODEL, "scope_status": "applicable",
                "calibration_ref": None, "evidence_refs": [], "reason_codes": ["not_estimable", "synthetic_only"],
            }],
            "missing_inputs": [],
            "trace": [{"node_id": "n-score", "kind": "model", "reference": "synthetic-score@0.1.0", "parent_ids": [], "summary": "Score de similarité fictif; ce score n'est pas une probabilité."}],
        })
    else:
        observed = _test_value(observations)
        if observed is None:
            base.update({
                "status": "insufficient_data",
                "hypotheses": [],
                "missing_inputs": [{"concept": concept("SYN-T1"), "reason": "required_by_model", "required_by": MODEL["id"]}],
                "trace": [{"node_id": "n-model", "kind": "model", "reference": "synthetic-binary@0.1.0", "parent_ids": [], "summary": "Entrée SYN-T1 manquante ou inconnue."}],
            })
        else:
            prior = params["synthetic-binary"]["prior"]
            sensitivity = params["synthetic-binary"]["sensitivity"]
            specificity = params["synthetic-binary"]["specificity"]
            if observed:
                numerator = sensitivity * prior
                denominator = numerator + (1 - specificity) * (1 - prior)
                summary = "Oracle synthétique: test positif."
            else:
                numerator = (1 - sensitivity) * prior
                denominator = numerator + specificity * (1 - prior)
                summary = "Oracle synthétique: test négatif."
            if denominator <= 0:
                from .errors import DomainError
                raise DomainError("artifact_integrity_failed", 422, "Paramètres incompatibles avec le résultat synthétique.")
            posterior = numerator / denominator
            source_obs = next((o for o in reversed(observations) if o.get("concept") == concept("SYN-T1")), None)
            base.update({
                "status": "complete",
                "hypotheses": [{
                    "concept": concept("SYN-D1"), "kind": "probability", "probability": posterior,
                    "score": None, "qualitative": None, "interval": None,
                    "target_event": "Maladie fictive SYN-D1 présente", "horizon": "instant synthétique",
                    "model_ref": MODEL, "scope_status": "applicable", "calibration_ref": None,
                    "evidence_refs": [], "reason_codes": ["synthetic_only"],
                }],
                "missing_inputs": [],
                "trace": [
                    {"node_id": "n1", "kind": "observation", "reference": source_obs["id"] if source_obs else "unknown", "parent_ids": [], "summary": summary},
                    {"node_id": "n2", "kind": "model", "reference": "synthetic-binary@0.1.0", "parent_ids": ["n1"], "summary": f"Prior {prior}; sensibilité {sensitivity}; spécificité {specificity}; valeurs fictives."},
                ],
            })
    base["replay_digest"] = digest({
        "case": {"id": case["id"], "revision": case["revision"], "synthetic": case.get("synthetic")},
        "observations": [{k: o.get(k) for k in ("concept", "presence", "value", "effective_at", "status", "quality")} for o in observations],
        "request": request,
        "engine": base["engine_version"],
        "parameters": params,
        "corpus": content.get("source_corpus_digest") if content else knowledge.corpus_digest(),
    })
    return base


def proposals_for(evaluation: dict) -> list[dict]:
    if evaluation["status"] == "out_of_scope":
        return []
    common = {"case_id": evaluation["case_id"], "case_revision": evaluation["case_revision"], "evaluation_id": evaluation["id"], "protocol_ref": PROTOCOL, "preconditions": [], "evidence_refs": [], "status": "proposed"}
    expires = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat().replace("+00:00", "Z")
    return [
        {**common, "kind": "ask", "target": concept("SYN-Q1"), "reason_codes": ["synthetic_information_gain"], "expires_at": expires},
        {**common, "kind": "observe", "target": concept("SYN-OBS1"), "reason_codes": ["synthetic_monitoring"], "expires_at": expires},
        {**common, "kind": "test", "target": concept("SYN-T1"), "reason_codes": ["synthetic_test_option"], "expires_at": expires},
    ]


def models() -> list[dict]:
    return knowledge.section("models")


def protocols() -> list[dict]:
    return knowledge.section("protocols")


def assertions() -> list[dict]:
    return knowledge.section("assertions")


def evidence() -> list[dict]:
    return knowledge.section("evidence")


def optimization_policies() -> list[dict]:
    return knowledge.section("optimization_policies")


def treatment_option(case: dict, allergy_known: bool) -> dict:
    check_status = "pass" if allergy_known else "unknown"
    status = "proposed" if allergy_known else "needs_information"
    return {
        "case_id": case["id"], "case_revision": case["revision"], "target": concept("SYN-DRUG"), "protocol_ref": PROTOCOL,
        "goal": "Option fictive pour tester le contrôle de sécurité.",
        "checks": [{"name": "synthetic_allergy_check", "status": check_status, "reason": "Fixture engineering uniquement.", "evidence_refs": []}],
        "status": status, "evidence_refs": [], "limitations": ["Aucune dose, prescription ou administration n'est générée."],
    }
