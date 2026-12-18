"""Exercise a NEW local 2.8 demo instance. Creates only fictional episodes and
local technical review records. Run on a disposable demo DB, never production.
Evidence omits source labels, raw data and episode contents.
"""
import argparse,json,time,uuid,urllib.request,urllib.error,urllib.parse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--base",default="http://127.0.0.1:8009");p.add_argument("--output",type=Path,required=True);a=p.parse_args()
base=a.base.rstrip("/")
url=urllib.parse.urlsplit(base)
if url.scheme!="http" or url.hostname not in ("localhost","127.0.0.1","::1") or url.path or url.query or url.fragment or url.username or url.password:
    p.error("Local isolated demo required.")
steps=[]
def call(method,path,body=None,rev=None,expect=200):
    hdr={"Accept":"application/json"}
    if method!="GET":
        hdr["Idempotency-Key"]=str(uuid.uuid4());hdr["Content-Type"]="application/json"
    if rev is not None:hdr["If-Match"]=str(rev)
    request=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=hdr,method=method)
    try:
        with urllib.request.urlopen(request,timeout=30) as r:code=r.status;raw=r.read()
    except urllib.error.HTTPError as e:code=e.code;raw=e.read()
    # Never retain real source labels or private case content in the package.
    steps.append({"method":method,"path":path.split("?")[0],"status":code,"expected":expect})
    assert code==expect,(path,code,raw[:300])
    try:return json.loads(raw)
    except ValueError:return raw
S="/api/v2/studio"
def get(path,expect=200):return call("GET",path,expect=expect)
def post(path,body=None,rev=None,expect=200):return call("POST",path,body,rev,expect)
checks={}
try:
    get("/readyz");get("/studio");get("/studio.js");get("/studio.css");get("/episodes?scenario=multi")
    assert get("/api/v2/intake/session")["local"] is True
    assert get(S+"/overview")["version"]=="2.9.0"
    proj=get(S+"/projection/status");checks["source_occurrences"]=sum(proj["counts"].values())
    assert checks["source_occurrences"]==1526958
    for lang in ("fr-CA","en-CA"):
        d=get(S+"/native-read?locale="+lang)
        assert d["view"]["coverage_counts"]=={"direct":8,"fallback":0,"missing":0}
        assert len(d["members"])==7 and d["matches_selected_release"] and not d["clinical_admission"]
        checks[lang]=d["view"]["coverage_counts"]
        checks["native_commitment"]=d["state_commitment"]["digest"]
    d=get(S+"/projection/neighbors?code=ORPHA%3A58&source=orphadata&predicate=orpha_association&limit=5")
    assert d["items"] and all(r["source"]=="orphadata" and r["predicate"]=="orpha_association" for r in d["items"])
    get(S+"/projection/identity?code=ORPHA%3A58")
    c=post(S+"/reference-candidates",{"edge_ids":[r["id"] for r in d["items"]],"source_sha256":d["source_sha256"]},expect=201)
    cu=S+"/reference-candidates/"+c["id"]
    pre=get(cu+"/handoff");assert "technical_review_required" in pre["blocked_by"]
    post(cu+"/reviews",{"verdict":"accept","rationale":"Comparaison technique des occurrences source, non clinique."},rev=c["revision"])
    handoff=get(cu+"/handoff");assert handoff["technical_review"]=="accepted" and handoff["native_registration"]=="blocked"
    checks["handoff_identities"]=len(handoff["identities"]);checks["real_source_registration_blocked"]=True
    r=post(S+"/release-lifecycle/build",{},expect=202);rid=r["result_ref"]
    path=S+"/release-lifecycle/"+rid+"/actions"
    for action,status in (("activate",409),("publish",202),("activate",202),("revoke",202),("activate",409)):
        post(path,{"action":action,"reason":"Exercice synthétique local"},expect=status)
    assert get(S+"/release-lifecycle")["releases"][0]["status"]=="revoked"
    get(S+"/knowledge?release="+rid,409)
    checks["release_lifecycle"]="build_publish_activate_revoke_refuse_reactivation"
    # Existing episode workflow; same case persists through lab correction.
    draft=post("/api/v2/intake/episodes",{"motifs":["abdpain","cough"]},expect=201)
    ep="/api/v2/episodes/"+draft["id"];ip="/api/v2/intake/episodes/"+draft["id"]
    post(ip+"/simulate",rev=draft["revision"])
    state=get(ep)
    for code,value in (("alarm","absent"),("belly_cue","present"),("belly_repeat","absent"),("cough_cue","absent")):
        assert state["assessment"]["observation"]==code
        state=post(ep+"/observations",{"values":{code:value}},state["revision"])
    for test in ("screen","confirm"):
        state=post(ep+"/orders",{"test":test},state["revision"])
        order=ep+"/orders/"+state["order"]["id"]
        for _ in range(80):
            state=get(ep)
            if state["order"]["task_status"]=="accepted":break
            time.sleep(.25)
        assert state["order"]["task_status"]=="accepted"
        state=post(order+"/task-completed",rev=state["revision"])
        state=post(order+"/result",{"value":"positive","version":1},state["revision"])
    state=post(ep+"/decision",{"disposition":"accept"},state["revision"])
    assert state["status"]=="closed"
    state=post(order+"/result",{"value":"negative","version":2},state["revision"])
    assert state["decision_needs_review"]
    assert get(ip+"/casefile")["workflow"]["review_required"]
    checks["episode_correction"]="closed_then_review_required"
    # A separate fictitious case tests abstention on an unknown priority signal.
    draft=post("/api/v2/intake/episodes",{"motifs":["headache"]},expect=201)
    post("/api/v2/intake/episodes/"+draft["id"]+"/simulate",rev=draft["revision"])
    ep="/api/v2/episodes/"+draft["id"];state=get(ep)
    state=post(ep+"/observations",{"values":{"alarm":"unknown"}},state["revision"])
    assert state["assessment"]["review_kind"]=="unresolved" and not state["choices"]
    checks["unknown"]="abstention_without_order"
    status="PASS"
except Exception as e:
    status="FAIL";checks["error_type"]=type(e).__name__;raise
finally:
    # Paths in evidence contain only generated synthetic IDs. Replace these too.
    import re
    for row in steps:row["path"]=re.sub(r"[0-9a-f]{8}-[0-9a-f-]{27,}",":id",row["path"])
    a.output.write_text(json.dumps({"status":status,"requests":len(steps),"checks":checks,"steps":steps},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
