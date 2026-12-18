"""Read-only local reconciliation of the pinned MediKristal and Pathos generations."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def readonly(path):
    if not path.is_file():
        raise FileNotFoundError(path)
    if any(Path(str(path) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise ValueError(f"Active SQLite sidecar: {path}")
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    conn.execute("PRAGMA query_only=ON")
    conn.row_factory = sqlite3.Row
    return conn


def catalogue_reconciliation(manifest, index_rows, projection_rows, pathos_catalog):
    expected = {(r["source"], r["filename"], r["sha256"]) for r in manifest["source_catalog"] if r["origin"] == "MediKristal-Donnees"}
    index = {(r["source"], r["filename"], r["sha256"]) for r in index_rows}
    projection = {(r["source"], r["filename"], r["sha256"]) for r in projection_rows}
    pathos = {r["sha256"] for r in pathos_catalog}
    expected_pathos = {r["sha256"] for r in manifest["source_catalog"] if r["origin"] == "Klinik" or r["disposition"] == "shared_exact_source"}
    shared = sorted([{"source": s, "filename": f, "sha256": h} for s, f, h in index if h in pathos], key=lambda r:(r["source"],r["filename"]))
    return {
        "index_manifest_match": index == expected and len(index_rows) == len(expected),
        "projection_index_match": projection == index and len(projection_rows) == len(index_rows),
        "pathos_catalog_match": pathos == expected_pathos and len(pathos_catalog) == len(expected_pathos),
        "shared_exact_source_count": len(shared),
        "shared_exact_sources": shared,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("index", "projection", "bridge-status", "medical-root", "klinik-root", "pathos-staging", "pathos-medical", "output"):
        p.add_argument("--"+name, type=Path, required=True)
    a = p.parse_args()
    m = json.loads(Path(__file__).with_name("reconciliation.json").read_text(encoding="utf-8"))
    report = {"format":"medikristal.local-reconciliation-observation/1", "scope":"read-only engineering; no clinical admission or deletion", "checks":{}, "files":[]}
    checks = report["checks"]
    def check(name, value):
        checks[name] = bool(value)
        print(("PASS" if value else "FAIL")+": "+name, flush=True)
    try:
        actual = {
            "index": (a.index,m["index_sha256"]),
            "projection": (a.projection,m["projection_sha256"]),
            "pathos_medical": (a.pathos_medical/"medical-read-model.sqlite3", m["pathos_databases"]["pathos_medical"]["sha256"]),
            "pathos_layered":(a.pathos_staging/"private-data/pathos-layered.sqlite3",m["pathos_databases"]["pathos_layered"]["sha256"]),
            "pathos_identity":(a.pathos_staging/"private-data/identity-overlay.sqlite3",m["pathos_databases"]["pathos_identity"]["sha256"]),
        }
        report["database_hashes"] = {}
        for name,(path,expect) in actual.items():
            print("SHA-256: "+str(path),flush=True)
            sha = digest(path) if path.is_file() else None
            report["database_hashes"][name] = {"expected":expect,"actual":sha}
            check(name+"_sha256",sha==expect)
        intake=json.loads((a.pathos_staging/"validation/private-intake-report.json").read_text(encoding="utf-8-sig"))
        check("same_legacy_index",intake.get("legacy_index_sha256")==m["index_sha256"])
        status=json.loads(a.bridge_status.read_text(encoding="utf-8-sig"))
        check("bridge_generation",status.get("index_sha256")==m["index_sha256"] and status.get("projection_sha256")==m["projection_sha256"] and status.get("phase")=="native_builds_complete" and {b.get("source") for b in status.get("bridges",[]) if b.get("status")=="native_build_verified"}=={"cim-11","dpd","hpo","orphadata","rxnorm"} and status.get("clinical_admission") is False)
        if all(checks[k+"_sha256"] for k in ("index","projection","pathos_medical","pathos_layered","pathos_identity")):
            with closing(readonly(a.index)) as db:
                index_rows=[dict(x) for x in db.execute("select source,filename,sha256 from source_file")]
            with closing(readonly(a.projection)) as db:
                projection_rows=[dict(x) for x in db.execute("select source,filename,sha256 from source_file")]
                counts=dict(db.execute("select predicate,count(*) from edge group by predicate"))
            cat=json.loads((a.pathos_staging/"sources/source-catalog.json").read_text(encoding="utf-8-sig"))["sources"]
            relation=catalogue_reconciliation(m,index_rows,projection_rows,cat)
            report["catalogue_reconciliation"]=relation
            for key in ("index_manifest_match","projection_index_match","pathos_catalog_match"):
                check(key,relation[key])
            check("six_shared_sources",relation["shared_exact_source_count"]==6)
            report["projection_occurrences_by_predicate"]=counts
            check("projection_count",sum(counts.values())==m["observed_lineage"]["medikristal_projection_occurrences"])
            with closing(readonly(actual["pathos_medical"][0])) as db:
                acounts=dict(db.execute("select source,count(*) from annotation_index group by source"))
            with closing(readonly(actual["pathos_layered"][0])) as db:
                pairs=dict(db.execute("select json_extract(raw_json,'$.bilingual_semantics_equal'),count(*) from annotation where source='Orphanet' group by 1"))
            report["pathos_annotations"]=acounts
            report["orphanet_bilingual_match_counts"]=pairs
            check("annotation_counts",acounts==m["observed_lineage"]["pathos_annotation_counts"])
            check("orphanet_bilingual_pairs",pairs=={1:m["observed_lineage"]["orphanet_bilingual_pairs_agreed"]})
        else:
            check("derived_database_queries_safe",False)
        for r in m["source_catalog"]:
            root=a.medical_root if r["origin"]=="MediKristal-Donnees" else a.klinik_root
            path=root/r["relative_path"]
            if not path.is_file(): state="missing"
            elif path.stat().st_size!=r["bytes"]: state="size_mismatch"
            elif digest(path)!=r["sha256"]: state="hash_mismatch"
            else: state="verified"
            report["files"].append({"path":str(path),"sha256":r["sha256"],"status":state,"disposition":r["disposition"]})
        print("Raw sources: "+str(dict(Counter(x["status"] for x in report["files"]))),flush=True)
        check("all_56_original_files_verified",len(report["files"])==56 and all(r["status"]=="verified" for r in report["files"]))
    except (OSError,ValueError,sqlite3.Error,KeyError) as exc:
        report["error"] = str(exc)
        check("completed_without_error",False)
    report["verdict"]="PASS" if checks and all(checks.values()) else "BLOCKED"
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write("\n")
    print("Report: "+str(a.output),flush=True)
    return 0 if report["verdict"]=="PASS" else 1


if __name__=="__main__":
    sys.exit(main())
