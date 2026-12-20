"""Read-only reconciliation of five actual native bridge workspaces, no authoring."""
import argparse, hashlib, json, sys
from pathlib import Path

def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def doc(p):return json.loads(p.read_text(encoding="utf-8-sig"))

def child(root,rel):
    p=root/rel
    if not p.resolve().is_relative_to(root.resolve()) or p.is_symlink():raise ValueError("unsafe artifact path")
    return p

SOURCES={"cim-11","dpd","hpo","orphadata","rxnorm"}
FILES={"identity-registry.json","semantic-graph.json","external-crosswalk.json","dictionary-catalog.json","source-identities.json","source-record-sets.json"}

def verify(root, observation):
    root=root.resolve()
    status=doc(root/"status.json")
    observed=doc(observation)
    if status["phase"]!="native_builds_complete" or status["clinical_admission"] is not False or status["publication"]!="not_authorized":
        raise ValueError("Incomplete or out-of-scope campaign")
    plan=doc(root/"prepared/preparation.json")
    for key in ("index_sha256","projection_sha256"):
        if status[key]!=observed[key] or plan[key]!=observed[key]:raise ValueError("Generation differs")
    src={b["source"]:b for b in status["bridges"]}
    pinned={b["source"]:b for b in observed["bridges"]}
    planned={b["source"]:b for b in plan["bridges"]}
    if set(src)!=SOURCES or set(planned)!=SOURCES or set(pinned)!=SOURCES or len(status["bridges"])!=5 or len(plan["bridges"])!=5:
        raise ValueError("Unexpected source set")
    if sha(root/"identity-lookup.sqlite")!=status["identity_lookup_sha256"]:raise ValueError("Identity lookup drift")
    result=[]
    for name in sorted(SOURCES):
        b=src[name]; e=planned[name]; r=doc(root/"receipts"/(name+".json"))
        if r["source"]!=name or r["status"]!="native_build_verified" or b["status"]!="native_build_verified" or r["clinical_admission"] is not False or r["publication"]!="not_published" or r["activation"]!="not_activated":
            raise ValueError("Invalid receipt scope: "+name)
        if r["files"]!=e["files"] or set(r["files"])!=FILES:raise ValueError("Receipt and plan mismatch: "+name)
        if r["commitment"]!=b["commitment"] or r["commitment"]!=pinned[name]["commitment"] or r["snapshot_sha256"]!=pinned[name]["snapshot_sha256"]:raise ValueError("Commitment mismatch: "+name)
        w=child(root,r["workspace"])
        for f,h in r["files"].items():
            if sha(child(w,"canon/domain/klinik/"+f))!=h:raise ValueError("Native artifact drift: "+name+"/"+f)
        for f,k in (("build/v9/state-snapshot.json","snapshot_sha256"),("build/v9/build-receipt.json","build_receipt_sha256"),("derived/klinik/qualification.json","qualification_sha256")):
            if sha(child(w,f))!=r[k]:raise ValueError("Native evidence drift: "+name+"/"+f)
        state=doc(child(w,"build/v9/state-snapshot.json"));qual=doc(child(w,"derived/klinik/qualification.json"));build=doc(child(w,"build/v9/build-receipt.json"))
        if (state["logical_commitment"]["digest"]!=r["commitment"] or state["state_ref"]!=r["state_ref"] or len(state["members"])!=r["members"] or r["members"]!=6
          or qual["valid"] is not True or qual["reference_coverage_match"] is not True or build["state_logical_commitment"]!=state["logical_commitment"]):
            raise ValueError("Qualification evidence inconsistent: "+name)
        result.append({"source":name,"commitment":r["commitment"],"assertions":b["assertions"],"status":"verified_against_pinned_receipt"})
        print("PASS:",name,b["assertions"],flush=True)
    if sum(x["assertions"] for x in result)!=1526958:raise ValueError("Occurrence count mismatch")
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",required=True,type=Path);p.add_argument("--output",required=True,type=Path);p.add_argument("--observation",required=True,type=Path);a=p.parse_args()
    try:report={"verdict":"PASS","bridges":verify(a.root,a.observation),"clinical_admission":False}
    except (OSError,ValueError,TypeError,KeyError) as e:report={"verdict":"BLOCKED","error":str(e),"clinical_admission":False}
    with a.output.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2);f.write("\n")
    print(report["verdict"]);sys.exit(0 if report["verdict"]=="PASS" else 1)
