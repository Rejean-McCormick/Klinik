"""Local, immutable engineering corpus and explicit portable test exchange.

No clinical authority is asserted. No network, executable rule inputs, patient
records or external profiles are accepted by this module. The v1 legacy IDs
remain compatible; the content SHA is recorded separately.
"""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import math

from .contracts import validate
from .errors import DomainError
from .util import canonical_json, digest

NAMESPACE = "urn:medikristal:synthetic"
FORMAT = "medikristal.engineering-corpus/1"
EXCHANGE = "medikristal.engineering-knowledge-exchange/1"
PATH = Path(__file__).resolve().parent / "_assets" / "knowledge" / "engineering-corpus.json"
SECTIONS = ("concepts", "assertions", "evidence", "models", "protocols", "optimization_policies")
SCHEMAS = {"assertions": "Assertion", "evidence": "EvidenceEstimate",
           "models": "ModelManifest", "protocols": "ProtocolManifest",
           "optimization_policies": "OptimizationPolicy"}


def _fail(message: str):
    raise DomainError("artifact_integrity_failed", 422, message)


def _exact_keys(obj, expected, name):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        _fail(f"Structure du corpus invalide : {name}.")


def _concept_valid(c):
    validate("Concept", c)
    if c["system"] != NAMESPACE:
        _fail("Le corpus d'exercice ne peut contenir que des concepts synthétiques.")
    return (c["system"], c["code"], c["version"])


def validate_corpus(data: dict) -> dict:
    _exact_keys(data, ("format", "namespace", "version", "intended_use", "synthetic", "source",
                       *SECTIONS, "parameters", "episode"), "racine")
    if (data["format"], data["namespace"], data["intended_use"], data["synthetic"]) != (FORMAT, NAMESPACE, "engineering", True):
        _fail("Corpus non admissible à l'environnement d'ingénierie.")
    _exact_keys(data["source"], ("id", "version", "description"), "source")
    if data["source"]["id"] != "synthetic-fixture":
        _fail("Source non autorisée dans le paquet d'exercice.")
    codes = set()
    for item in data["concepts"]:
        _exact_keys(item, ("concept", "labels", "kind"), "concept")
        c = _concept_valid(item["concept"])
        if c in codes: _fail("Identité de concept dupliquée.")
        codes.add(c)
        if not item["labels"] or set(item["labels"]) - {"fr-CA", "en-CA"} or not all(isinstance(x, str) and x for x in item["labels"].values()):
            _fail("Libellés linguistiques invalides.")

    def known(c):
        if _concept_valid(c) not in codes: _fail("Référence de concept inconnue.")

    def source_refs(refs):
        for ref in refs:
            if ref["source_id"] != data["source"]["id"] or ref["source_version"] != data["source"]["version"]:
                _fail("Provenance distincte de la fixture déclarée.")

    for key, schema in SCHEMAS.items():
        seen = set()
        for item in data[key]:
            validate(schema, item)
            if item["id"] in seen: _fail("Identité dupliquée dans le corpus.")
            seen.add(item["id"])
    for a in data["assertions"]:
        known(a["subject"]); known(a["object"]); source_refs(a["source_refs"])
        if a["scope"]["population_id"] != "synthetic-only" or a["scope"]["setting"] != "engineering":
            _fail("Assertion hors périmètre d'exercice.")
    for evidence in data["evidence"]:
        known(evidence["target"])
        if evidence["test"]: known(evidence["test"])
        source_refs(evidence["source_refs"])
        if evidence["population_ref"] != "synthetic-only" or evidence["setting"] != "engineering":
            _fail("Estimation hors périmètre d'exercice.")
    for item in data["models"]:
        if item["intended_use"] != "engineering" or item["type"] != "synthetic":
            _fail("Modèle non synthétique.")
        for c in item["input_concepts"]: known(c)
    for p in data["protocols"]:
        if p["intended_use"] != "engineering": _fail("Protocole hors ingénierie.")
        for step in p["steps"]:
            if step["action_target"] is not None: known(step["action_target"])
    params=data["parameters"]
    _exact_keys(params, ("synthetic-binary","synthetic-score"), "paramètres")
    _exact_keys(params["synthetic-binary"], ("prior","sensitivity","specificity"), "modèle binaire")
    _exact_keys(params["synthetic-score"], ("score",), "score")
    for val in [*params["synthetic-binary"].values(), params["synthetic-score"]["score"]]:
        if type(val) not in {float,int} or not math.isfinite(val) or not 0 <= val <= 1:
            _fail("Valeur synthétique non finie ou hors bornes.")
    episode=data["episode"]
    _exact_keys(episode, ("legacy_package","unified_package","fixtures","aliases","resources"), "épisodes")
    for pkg in (episode["legacy_package"],episode["unified_package"]):
        if pkg["namespace"] != NAMESPACE: _fail("Procédure de domaine non synthétique.")
    questions={"alarm","discomfort","itch"}
    for key, fixture in episode["fixtures"].items():
        _exact_keys(fixture, ("label","questions"), "fiche")
        previous=set()
        for q in fixture["questions"]:
            if set(q) not in ({"code","prompt"},{"code","prompt","after_present"}):
                _fail("Question de fixture invalide.")
            if q["code"] in questions or not q["code"].replace("_","").isalnum():
                _fail("Identité de question en conflit.")
            if "after_present" in q and q["after_present"] not in previous:
                _fail("Condition de question sans antécédent.")
            questions.add(q["code"]); previous.add(q["code"])
    for alias in episode["aliases"]:
        _exact_keys(alias, ("region","symptom","motif"), "alias")
        if alias["motif"] not in episode["fixtures"]: _fail("Alias vers fiche inconnue.")
    return data


@lru_cache(maxsize=1)
def _load() -> dict:
    try:
        data = json.loads(PATH.read_text(encoding="utf-8"))
        return validate_corpus(data)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise DomainError("artifact_integrity_failed", 503, "Corpus d'ingénierie illisible.") from exc


def corpus() -> dict:
    return deepcopy(_load())


def corpus_digest() -> str:
    return digest(_load())


def section(name: str, content: dict | None = None) -> list[dict]:
    if name not in SECTIONS: raise ValueError("unknown knowledge section")
    return deepcopy((content if content is not None else _load())[name])


def parameters(content: dict | None = None) -> dict:
    return deepcopy((content if content is not None else _load())["parameters"])


def episode_config() -> dict:
    return deepcopy(_load()["episode"])


def concepts(q: str = "", locale: str = "fr-CA", *, content: dict | None = None) -> list[dict]:
    if locale not in {"fr-CA","en-CA"}: raise ValueError("unsupported locale")
    selection=[]
    for row in section("concepts",content):
        c=row["concept"]; labels=row["labels"]
        if q.casefold() not in " ".join([*c.values(),*labels.values()]).casefold(): continue
        label=labels.get(locale)
        fallback=None
        if label is None and labels:
            fallback, label=next(iter(labels.items()))
        selection.append({**row,"display":label,"locale":locale,"fallback_locale":fallback})
    return selection


def select_release(model_refs, protocol_refs) -> dict:
    """Frozen synthetic subset; no imported raw rows or patient data are copied."""
    data=corpus()
    key=lambda r: (r["id"],r["version"],r["digest"])
    for name, refs in (("models",model_refs),("protocols",protocol_refs)):
        wanted={key(r) for r in refs}
        data[name]=[r for r in data[name] if key(r) in wanted]
    selected_models={key(m) for m in data["models"]}
    for protocol in data["protocols"]:
        if any(key(ref) not in selected_models for ref in protocol["model_refs"]):
            raise DomainError("artifact_integrity_failed", 422, "Une dépendance de modèle du protocole manque.")
    data["parameters"] = {k:v for k,v in data["parameters"].items() if k in {m["id"] for m in data["models"]}}
    # The procedure fixture belongs to the bundled engine, not a selected portable
    # v1 model/profile. The selected release is a read-only subset for local readers.
    return {"format":"medikristal.engineering-release-content/1",
            "namespace":NAMESPACE,"synthetic":True,"intended_use":"engineering",
            "source":data["source"],"source_corpus_digest":corpus_digest(),
            **{k:data[k] for k in SECTIONS},"parameters":data["parameters"]}


def file_descriptor(content: dict) -> dict:
    raw=canonical_json(content)
    return {"path":"engineering-knowledge.json","sha256":"sha256:"+sha256(raw).hexdigest(),"size_bytes":len(raw)}


def local_exchange(content: dict) -> dict:
    """Only emit the allowlisted, generated knowledge fields; no external claim."""
    keys={"format","namespace","synthetic","intended_use","source","source_corpus_digest",*SECTIONS,"parameters"}
    _exact_keys(content,keys,"export")
    if content["namespace"]!=NAMESPACE or content["synthetic"] is not True or content["intended_use"]!="engineering":
        _fail("Export non synthétique interdit.")
    # Only a subset of the shipped content is eligible, not arbitrary JSON with
    # syntactically valid fields. This also excludes identifiers of private cases.
    expected=select_release(content["models"],content["protocols"])
    if content!=expected: _fail("Contenu d'export différent du corpus de référence autorisé.")
    return {"format":EXCHANGE,"profile":"local-engineering-only","qualification":"not_external_conformance",
            "file":file_descriptor(content),"content":deepcopy(content)}
