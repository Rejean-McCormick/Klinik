"""Run a full synthetic workflow against the isolated local HTTP workshop."""
import argparse,json,time
from urllib.request import Request,urlopen
from urllib.parse import urlencode,urlsplit
from uuid import uuid4

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--base-url",default="http://127.0.0.1:8006")
parser.add_argument("--index-query",default="")
args=parser.parse_args()
parsed=urlsplit(args.base_url)
if parsed.scheme!="http" or parsed.hostname not in {"127.0.0.1","localhost","::1"} or parsed.username or parsed.password or parsed.path not in {"","/"}:
    parser.error("Local loopback HTTP only")
base=args.base_url.rstrip("/")
checks=[]

def api(path,body=None,revision=None):
    headers={"Accept":"application/json"}
    if body is not None:
        headers.update({"Content-Type":"application/json","Idempotency-Key":str(uuid4())})
    if revision is not None:headers["If-Match"]=f'"{revision}"'
    with urlopen(Request(base+path,headers=headers,data=None if body is None else json.dumps(body).encode()),timeout=30) as r:
        return json.load(r)

def check(label,condition):
    assert condition,label
    checks.append(label)

check("database ready",api("/readyz")["status"]=="ready")
overview=api("/api/v2/studio/overview")
check("corpus and engineering boundary",overview["version"]=="2.5.0" and not overview["clinical_admission"])
check("local exchange",api("/api/v2/studio/exchange")["qualification"]=="not_external_conformance")
if args.index_query:
    data=api("/api/v2/studio/reference?"+urlencode({"q":args.index_query}))
    check("real read-only index",len(data["items"])>0 and data["usage"]=="reference_only")
intake=api("/api/v2/intake/episodes",{"motifs":["abdpain","cough"]})
episode="/api/v2/episodes/"+intake["id"]
api("/api/v2/intake/episodes/"+intake["id"]+"/simulate",{},intake["revision"])
state=api(episode)
for code,value in (("alarm","absent"),("belly_cue","present"),("belly_repeat","absent"),("cough_cue","absent")):
    check("active question "+code,state["assessment"]["observation"]==code)
    state=api(episode+"/observations",{"values":{code:value}},state["revision"])
check("investigation options",state["assessment"]["phase"]=="investigate" and bool(state["choices"]))
for test in ("screen","confirm"):
    state=api(episode+"/orders",{"test":test},state["revision"])
    check("queued "+test,state["order"]["task_status"]=="queued")
    order=episode+"/orders/"+state["order"]["id"]
    for _ in range(100):
        state=api(episode)
        if state["order"]["task_status"]=="accepted":break
        time.sleep(.15)
    check("worker acknowledgement "+test,state["order"]["task_status"]=="accepted")
    state=api(order+"/task-completed",{},state["revision"])
    check("task is not result "+test,state["order"]["task_status"]=="completed" and test not in state["results"])
    state=api(order+"/result",{"value":"positive","version":1},state["revision"])
check("review after result",state["assessment"]["review_kind"]=="confirmed")
state=api(episode+"/decision",{"disposition":"accept"},state["revision"])
check("decision signed",state["status"]=="closed")
state=api(order+"/result",{"value":"negative","version":2},state["revision"])
check("result correction reopens signed decision",state["status"]=="open" and state["decision_needs_review"])
projection=api("/api/v2/intake/episodes/"+intake["id"]+"/casefile")
check("single episode identity and review projection",projection["episode"]["id"]==intake["id"] and projection["workflow"]["review_required"])
print(json.dumps({"status":"PASS","scope":"engineering only; no patient data","checks":checks,"count":len(checks)},ensure_ascii=False,indent=2))
