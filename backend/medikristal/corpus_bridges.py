"""Read-only observations of the explicit local corpus bridge run.
No admission, no new allocator and no endpoints that execute authoring.
"""
from contextlib import closing
import json
from .config import load_settings
from .errors import DomainError
from . import reference_projection as rp

FORMAT="medikristal.corpus-bridge/1"


def root_and_status():
    root=load_settings().corpus_bridge_root
    if root is None:
        raise DomainError("capability_unavailable",503,"Aucun dossier de ponts configuré.")
    try:
        root=root.resolve();path=root/"status.json"
        if path.is_symlink() or path.stat().st_size>1024*1024:raise ValueError("Unsafe status")
        d=json.loads(path.read_bytes())
        if d["format"]!=FORMAT or d["clinical_admission"] is not False or d["publication"]!="not_authorized":raise ValueError("Wrong bridge profile.")
        source=rp.status()
        if d["index_sha256"]!=source["source_sha256"]:raise ValueError("Wrong source index.")
        return root,d
    except (OSError,ValueError,KeyError,TypeError) as e:
        raise DomainError("capability_unavailable",503,"État du pont absent, invalide ou lié à une autre source.") from e


def status():
    _,d=root_and_status()
    bridges=[]
    for b in d.get("bridges",[]):
        bridges.append({k:b[k] for k in ("source","namespace_id","entities","assertions","source_records","records_with_projected_edges","native_lexical_coverage","status","commitment","members","error_type") if k in b})
    return {"format":FORMAT,"phase":d["phase"],"scanned_rows":d.get("scanned_rows",0),"verified_occurrences":d.get("verified_occurrences",0),
            "families":[{k:f[k] for k in ("source","indexed_files","verified_raw_files","distinct_artifacts","status") if k in f} for f in d["families"]],
            "duplicate_groups":d["duplicate_groups"],"dispositions":d.get("dispositions",{}),"bridges":bridges,
            "clinical_admission":False,"publication":"not_authorized","qualification":"local_bridge_observation_only"}


def attributions(code):
    root,d=root_and_status()
    try:
        dest=root/"identity-lookup.sqlite"
        if dest.is_symlink() or rp.sha256_file(dest)!=d["identity_lookup_sha256"]:raise ValueError("Derived index differs")
        with closing(rp.readonly(dest)) as db:
            rows=db.execute("SELECT source,native_id,namespace_id FROM identity WHERE source_code=? ORDER BY source",(code,)).fetchall()
        stages={b["source"]:b["status"] for b in d.get("bridges",[])}
        return {"code":code,"candidates":[{"source":s,"native_id":i,"namespace_id":ns,"status":stages.get(s,"unknown"),
                                           "relation":"provisional_source_attribution_not_equivalence"} for s,i,ns in rows],
                "clinical_admission":False,"qualification":"derived_local_lookup_not_identity_authority"}
    except (OSError,ValueError,KeyError,TypeError,__import__("sqlite3").Error) as e:
        raise DomainError("capability_unavailable",503,"Attributions dérivées absentes ou incohérentes.") from e
