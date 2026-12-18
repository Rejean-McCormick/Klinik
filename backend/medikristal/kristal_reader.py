"""Read a local, pinned synthetic Kit-build observation, never a publication grant."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

from . import knowledge, native_candidate, synthetic as syn
from .config import load_settings
from .errors import DomainError
from .util import canonical_json

FOLDER="canon/domain/medikristal/"
PROOF="derived/medikristal/"
NATIVE_FILES=("identity-registry.json","semantic-graph.json","external-crosswalk.json","dictionary-catalog.json")
META_FILES=("medical-profile-sidecar.json","candidate-manifest.json","pack-check.json","kit-qualification.json","view-fr-CA.json","view-en-CA.json")
REQUIRED={*(FOLDER+n for n in NATIVE_FILES),"canon/state.index.json","build/v9/state-snapshot.json","build/v9/build-receipt.json",".kristal/v11/authoring.json",
          FOLDER+"engineering-knowledge.json",*(PROOF+n for n in META_FILES)}


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _read_bounded(path):
    with path.open("rb") as f:
        raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:
        raise ValueError("Oversized synthetic artifact.")
    return raw


def read(locale="fr-CA"):
    settings=load_settings()
    if not settings.kristal_workspace or not settings.kristal_receipt_sha256:
        raise DomainError("capability_unavailable",503,"Aucun état Kristal d'exercice configuré.")
    root=settings.kristal_workspace.resolve()
    try:
        if locale not in {"fr-CA","en-CA"}:raise ValueError("Unsupported locale.")
        def load(rel):
            path=root/rel
            if not path.resolve().is_relative_to(root) or path.is_symlink():
                raise ValueError("Unsafe artifact path.")
            return _read_bounded(path)
        raw=load(PROOF+"receipt.json")
        if _sha(raw)!=settings.kristal_receipt_sha256:
            raise ValueError("Pinned receipt changed.")
        receipt=json.loads(raw)
        version=receipt["format"]
        modern=version=="medikristal.kristal-engineering-read-receipt/2"
        native_files=(*NATIVE_FILES,*native_candidate.LEXICAL_FILES) if modern else NATIVE_FILES
        required=REQUIRED | {FOLDER+n for n in native_files}
        if (version not in {"medikristal.kristal-engineering-read-receipt/1","medikristal.kristal-engineering-read-receipt/2"}
            or receipt["profile"]!=native_candidate.PROFILE or receipt["clinical_admission"] is not False
            or receipt["publication"]!="not_published" or receipt["activation"]!="not_activated"
            or set(receipt["files"])!=required):
            raise ValueError("Unexpected receipt scope.")
        files={rel:load(rel) for rel in required}
        if any(_sha(data)!=receipt["files"][rel] for rel,data in files.items()):
            raise ValueError("Pinned file changed.")
        content=knowledge.select_release(syn.models(),syn.protocols())
        expected=(native_candidate.lexical_candidate if modern else native_candidate.candidate)(content)
        if any(files[FOLDER+n]!=expected[n] for n in native_files):
            raise ValueError("Unexpected native synthetic content.")
        if files[FOLDER+"engineering-knowledge.json"]!=canonical_json(content):
            raise ValueError("Unexpected medical content.")
        for name in ("medical-profile-sidecar.json","candidate-manifest.json"):
            if files[PROOF+name]!=expected[name]:raise ValueError("Unexpected candidate source.")
        state=json.loads(files["build/v9/state-snapshot.json"])
        if state!=receipt["state"] or state["artifact_type"]!="kristal_state_snapshot":
            raise ValueError("Unexpected state snapshot.")
        build=json.loads(files["build/v9/build-receipt.json"])
        qualification=json.loads(files[PROOF+"kit-qualification.json"])
        if (build["state_logical_commitment"]!=state["logical_commitment"] or build["kit_version"]!="4.0.0-draft.4"
            or qualification["valid"] is not True or qualification["reference_coverage_match"] is not True):
            raise ValueError("Kit build or qualification mismatch.")
        check=json.loads(files[PROOF+"pack-check.json"])
        if check["valid"] is not True or check["framework_version"]!="11.0.0-draft.4":
            raise ValueError("Pinned reader check missing.")
        bindings={"registry":"identity-registry.json","graph":"semantic-graph.json",
                  "crosswalk":"external-crosswalk.json","catalog":"dictionary-catalog.json"}
        if check["source_sha256"]!={k:_sha(files[FOLDER+v]) for k,v in bindings.items()}:
            raise ValueError("Reader input differs.")
        view=json.loads(files[PROOF+"view-"+locale+".json"])
        graph=json.loads(files[FOLDER+"semantic-graph.json"])
        if view["requested_locale"]!=locale or view["assertions"]!=graph["assertions"] or view["derived_only"] is not True:
            raise ValueError("Reader view differs.")
        if modern:
            dictionary=json.loads(files[FOLDER+"fixture-"+locale+".json"])
            terms={r["semantic_id"]:r["preferred_term"] for r in dictionary["entries"]}
            presentation={r["semantic_id"]:r["lexical"] for r in view["presentation"]}
            if set(presentation)!=set(terms) or any(v.get("status")!="direct" or v.get("term")!=terms[k] for k,v in presentation.items()):
                raise ValueError("Native lexical view differs from exact fixture layer.")
        if receipt["source_file"]!=knowledge.file_descriptor(content):
            raise ValueError("Source file differs.")
        return {"status":"local_build_verified_against_pinned_receipt","state_ref":state["state_ref"],
                "state_commitment":state["logical_commitment"],"members":state["members"],
                "registry_status":"provisional_fixture","publication":"not_published","activation":"not_activated",
                "clinical_admission":False,"source_file":receipt["source_file"],
                "namespace_id":graph["namespace_id"],"graph":graph,"view":view,
                "fixture_labels":json.loads(files[PROOF+"medical-profile-sidecar.json"])["entity_map"],
                "qualification":"local_engineering_only","lexical_status":"authored_fixture_engineering_only" if modern else "legacy_missing_native_labels"}
    except (OSError,ValueError,KeyError,TypeError) as exc:
        raise DomainError("artifact_integrity_failed",409,"État Kristal absent, altéré ou hors profil d'exercice.") from exc
