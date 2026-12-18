"""Kristal v11 synthetic candidate: no registrar action, no clinical promotion."""
import hashlib
import io
import json
import zipfile

from . import knowledge

NAMESPACE="urn:medikristal:engineering:synthetic:v11"
PROFILE="medikristal:medical-knowledge-profile:1"


def json_bytes(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode("utf-8")


def candidate(content):
    # Reuse the stricter released-corpus allowlist, not a case or reference DB.
    knowledge.local_exchange(content)
    prefix={"schema_version":"11.0","namespace_id":NAMESPACE}
    entities={c["concept"]["code"]:f"KQ{i}" for i,c in enumerate(sorted(content["concepts"],key=lambda x:x["concept"]["code"]),1)}
    predicates={p:f"KP{i}" for i,p in enumerate(sorted({a["predicate"] for a in content["assertions"]}),1)}
    refs={json.dumps(r,sort_keys=True):r for a in content["assertions"] for r in a["source_refs"]}
    sources={k:f"KS{i}" for i,k in enumerate(sorted(refs),1)}
    assertions=[]; mapping=[]
    for i,a in enumerate(sorted(content["assertions"],key=lambda x:x["id"]),1):
        aid=f"KA{i}"
        assertions.append({"id":aid,"subject":entities[a["subject"]["code"]],
                           "predicate":predicates[a["predicate"]],
                           "object":{"kind":"entity","id":entities[a["object"]["code"]]},
                           "sources":sorted({sources[json.dumps(r,sort_keys=True)] for r in a["source_refs"]})})
        mapping.append({"id":aid,"original":a})
    graph={**prefix,"artifact_type":"kristal_semantic_graph","graph_id":"medikristal-synthetic-candidate",
           "entities":list(entities.values()),"properties":list(predicates.values()),
           "sources":list(sources.values()),"assertions":assertions}
    registry={**prefix,"artifact_type":"kristal_identity_registry","registry_id":"medikristal-synthetic-provisional",
              "identities":[{"id":ident,"kind":kind,"status":"provisional"} for kind,ids in
                (("entity",entities.values()),("property",predicates.values()),
                 ("source",sources.values()),("assertion",[a["id"] for a in assertions])) for ident in ids]}
    # Only Wikidata mappings belong in v11 crosswalk. No accepted external match
    # exists for this synthetic fixture, and no reviewed lexical layer is claimed.
    crosswalk={"schema_version":"11.0","artifact_type":"kristal_external_crosswalk",
               "crosswalk_id":"medikristal-no-wikidata-mapping","source_snapshot":"no-external-mapping","mappings":[]}
    catalog={**prefix,"artifact_type":"kristal_dictionary_catalog","catalog_id":"medikristal-no-reviewed-lexicon",
             "languages":[{"tag":tag,"fallbacks":[],"layers":[]} for tag in ("fr-CA","en-CA")]}
    sidecar={"profile":PROFILE,"status":"candidate_only","clinical_admission":False,"namespace_id":NAMESPACE,
             "source":content["source"],"source_file":knowledge.file_descriptor(content),
             "entity_map":[{"id":entities[c["concept"]["code"]],**c} for c in content["concepts"]],
             "predicate_map":predicates,"source_map":{sources[k]:refs[k] for k in sources},
             "assertion_map":mapping,
             "excluded_from_native_graph":["evidence","models","protocols","optimization_policies","parameters"],
             "lexical_status":"unreviewed_fixture_labels_sidecar_only",
             "registrar_status":"not_registered","clinical_use":"prohibited"}
    files={"semantic-graph.json":graph,"identity-registry.json":registry,"external-crosswalk.json":crosswalk,
           "dictionary-catalog.json":catalog,"medical-profile-sidecar.json":sidecar}
    encoded={name:json_bytes(data) for name,data in files.items()}
    encoded["candidate-manifest.json"]=json_bytes({"profile":PROFILE,"format":"medikristal.kristal-v11-candidate/1",
        "qualification":"candidate_not_registered_not_clinically_admitted",
        "source_file":knowledge.file_descriptor(content),
        "files":{name:hashlib.sha256(raw).hexdigest() for name,raw in encoded.items()}})
    return encoded


def zip_bytes(content, *, lexical=False):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,body in (lexical_candidate(content) if lexical else candidate(content)).items():
            info=zipfile.ZipInfo(name,date_time=(2026,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,body)
    return buf.getvalue()

# These are authored labels for the two deliberately fictitious predicates,
# not translations of medical terminologies or a reviewed external crosswalk.
FIXTURE_PREDICATE_LABELS={
    "broader_than":{"fr-CA":"Plus large que","en-CA":"Broader than"},
    "synthetic_supports":{"fr-CA":"Soutient (simulation)","en-CA":"Supports (simulation)"},
}
LEXICAL_FILES=("fixture-fr-CA.json","fixture-en-CA.json")


def lexical_candidate(content):
    """Prepare native lexical layers from exact authored synthetic material.

    The recorded decision is a deterministic engineering consistency review,
    not human clinical review, not authority over any external terminology.
    """
    files=candidate(content)
    sidecar=json.loads(files["medical-profile-sidecar.json"])
    graph=json.loads(files["semantic-graph.json"])
    catalog=json.loads(files["dictionary-catalog.json"])
    catalog["catalog_id"]="medikristal-engineering-fixture-lexicon"
    review={"decision_id":"medikristal-fixture-lexicon-2.8",
            "reviewer":"MediKristal synthetic-fixture engineering author",
            "reason":"Exact authored fixture labels and two explicitly authored synthetic predicate labels; engineering consistency only, not medical or external terminology review."}
    for lang,name in zip(catalog["languages"],LEXICAL_FILES):
        locale=lang["tag"]
        labels={e["id"]:e["labels"][locale] for e in sidecar["entity_map"]}
        labels.update({ident:FIXTURE_PREDICATE_LABELS[p][locale] for p,ident in sidecar["predicate_map"].items()})
        if set(labels)!=set(graph["entities"]+graph["properties"]) or any(not v.strip() for v in labels.values()):
            raise ValueError("Synthetic lexical review has incomplete or extra labels")
        layer={"schema_version":"11.0","artifact_type":"kristal_curated_dictionary","namespace_id":NAMESPACE,
               "language":locale,"entries":[{"semantic_id":k,"preferred_term":v,"review":review} for k,v in sorted(labels.items())]}
        files[name]=json_bytes(layer)
        lang["layers"]=[{"layer_id":"medikristal-fixture-"+locale,"kind":"curated","priority":0,
                          "path":name,"sha256":hashlib.sha256(files[name]).hexdigest()}]
    files["dictionary-catalog.json"]=json_bytes(catalog)
    sidecar["lexical_status"]="authored_fixture_engineering_consistency_review_only"
    files["medical-profile-sidecar.json"]=json_bytes(sidecar)
    manifest=json.loads(files.pop("candidate-manifest.json"))
    manifest["files"]={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()}
    files["candidate-manifest.json"]=json_bytes(manifest)
    return files
