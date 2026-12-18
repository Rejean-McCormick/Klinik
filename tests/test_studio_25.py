"""Integrated engineering change coverage; no clinical validation."""
from copy import deepcopy
import json
import sqlite3
from contextlib import closing
from uuid import uuid4

import pytest
from sqlalchemy import select
from medikristal import knowledge, synthetic as syn
from medikristal.db import Entity, SessionLocal
from medikristal.errors import DomainError

def post(client, url, headers, body):
    return client.post("/api/v1"+url,headers={**headers,"Idempotency-Key":str(uuid4())},json=body)

def build(client, headers, models=None, protocols=None):
    result=post(client,"/knowledge/releases",headers,{"intended_use":"engineering","synthetic":True,
       "model_refs":models if models is not None else [syn.MODEL],
       "protocol_refs":protocols if protocols is not None else [syn.PROTOCOL],
       "source_snapshot_refs":[]})
    assert result.status_code==202,result.text
    return result.json()["result_ref"]

def publish(client, headers, rid):
    return post(client,f"/knowledge/releases/{rid}/decisions",headers,{"verdict":"publish","reason":"Synthetic test","review_refs":[],"policy_ref":syn.AUTH_POLICY})

def test_corpus_invalid_and_isolated():
    original=knowledge.corpus()
    amended=deepcopy(original);amended["parameters"]["synthetic-binary"]["prior"]=float("nan")
    with pytest.raises(DomainError):knowledge.validate_corpus(amended)
    amended=knowledge.corpus();amended["concepts"].clear()
    assert knowledge.corpus()==original
    assert len(original["episode"]["fixtures"])==4

def test_studio_and_local_export(client,all_headers):
    overview=client.get("/api/v2/studio/overview",headers=all_headers)
    assert overview.status_code==200,overview.text
    assert overview.json()["clinical_admission"] is False
    assert overview.json()["counts"]["concepts"]>=6
    body=client.get("/api/v2/studio/knowledge",headers=all_headers,params={"q":"SYN-T1","locale":"en-CA"}).json()
    assert body["concepts"] and body["assertions"] and body["source"]["id"]=="synthetic-fixture"
    ex=client.get("/api/v2/studio/exchange",headers=all_headers).json()
    assert ex["qualification"]=="not_external_conformance"
    assert ex["file"]==knowledge.file_descriptor(ex["content"])
    assert client.get("/studio").status_code==200
    for path in ("/studio.css","/studio.js","/api/v2/studio/openapi.json"):
        assert client.get(path).status_code==200

def test_frozen_release_publish_export_and_tamper(client,all_headers):
    rid=build(client,all_headers)
    manifest=client.get("/api/v1/knowledge/releases/"+rid,headers=all_headers).json()
    assert len(manifest["files"])==1
    assert client.get("/api/v2/studio/exchange",headers=all_headers,params={"release":rid}).status_code==409
    assert publish(client,all_headers,rid).status_code==202
    res=client.get("/api/v2/studio/exchange",headers=all_headers,params={"release":rid})
    assert res.status_code==200,res.text
    assert res.json()["file"]==manifest["files"][0]
    assert [m["id"] for m in res.json()["content"]["models"]]==[syn.MODEL["id"]]
    with SessionLocal() as db:
        artifact=db.scalar(select(Entity).where(Entity.kind=="KnowledgeArtifact",Entity.parent_id==rid))
        d=deepcopy(artifact.data);d["content"]["parameters"]["synthetic-binary"]["prior"]=0.99
        artifact.data=d;db.commit()
    assert client.get("/api/v2/studio/exchange",headers=all_headers,params={"release":rid}).status_code==409

def test_studio_permissions_and_tenant(client,all_headers,tenant_two):
    from tests.conftest import signed_token
    rid=build(client,all_headers)
    token={"Authorization":"Bearer "+signed_token(tenant_two,"reader",["knowledge:read"])}
    assert client.get("/api/v2/studio/overview",headers=token).status_code==200
    assert client.get("/api/v2/studio/knowledge",headers=token,params={"release":rid}).status_code==404
    assert client.get("/api/v2/studio/exchange",headers=token).status_code==403
    no={"Authorization":"Bearer "+signed_token(tenant_two,"reader",["episode:read"])}
    assert client.get("/api/v2/studio/overview",headers=no).status_code==403

def test_reference_is_read_only(client,all_headers,tmp_path,monkeypatch):
    path=tmp_path/"index.sqlite"
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""CREATE TABLE source_file(id INTEGER PRIMARY KEY,source,filename,sha256);
        CREATE TABLE record(id INTEGER PRIMARY KEY,file_id,kind,code,label);
        CREATE VIRTUAL TABLE lookup USING fts5(label);
        INSERT INTO source_file VALUES(1,'synthetic-test','fixture','test-hash');
        INSERT INTO record VALUES(1,1,'label','TEST-1','Synthetic test label');
        INSERT INTO lookup(rowid,label) VALUES(1,'Synthetic test label');""")
    monkeypatch.setenv("MEDIKRISTAL_PUBLIC_INDEX",str(path))
    response=client.get("/api/v2/studio/reference",headers=all_headers,params={"q":"Synthetic"})
    assert response.status_code==200,response.text
    assert response.json()["usage"]=="reference_only"
    assert response.json()["items"][0]["code"]=="TEST-1"
    monkeypatch.delenv("MEDIKRISTAL_PUBLIC_INDEX")
    assert client.get("/api/v2/studio/reference",headers=all_headers,params={"q":"Synthetic"}).status_code==503

def test_reconcile_receipt_fail_closed():
    from medikristal.api import _booking_receipt
    from medikristal.adapters import LocalSyntheticFacilityAdapter
    row=type("Row",(),{"id":"b1","data":{"owner":"synthetic-owner"}})()
    adapter=LocalSyntheticFacilityAdapter("synthetic-owner")
    assert _booking_receipt(row,adapter.reconcile("b1")) is None
    assert _booking_receipt(row,adapter.confirm({"booking_id":"b1"}),"confirmed")=="confirmed"
    assert _booking_receipt(row,adapter.confirm({"booking_id":"wrong"}),"confirmed") is None
    assert _booking_receipt(row,{"owner":"other","command_ref":"b1","status":"confirmed"}) is None

def test_new_multimotif_question_plan(client,all_headers):
    from tests.test_unified_episode import write, accepted
    draft=accepted(write(client,"/api/v2/intake/episodes",all_headers,body={"motifs":["headache","backpain"]}),201)
    accepted(write(client,"/api/v2/intake/episodes/"+draft["id"]+"/simulate",all_headers,draft["revision"]))
    uri="/api/v2/episodes/"+draft["id"]
    state=client.get(uri,headers=all_headers).json()
    for code,value in (("alarm","absent"),("head_cue","present"),("head_repeat","absent"),("back_cue","absent")):
        assert state["assessment"]["observation"]==code
        state=accepted(write(client,uri+"/observations",all_headers,state["revision"],{"values":{code:value}}))
    assert state["assessment"]["phase"]=="investigate"
    assert "back_repeat" not in state.get("observations",{})

def test_not_selected_model_and_dependency(client,all_headers):
    from tests.test_integrity_expanded import new_case, observation_body
    from tests.helpers import post as old_post
    bad=post(client,"/knowledge/releases",all_headers,{"intended_use":"engineering","synthetic":True,
       "model_refs":[syn.SCORE_MODEL],"protocol_refs":[syn.PROTOCOL],"source_snapshot_refs":[]})
    assert bad.status_code==422
    rid=build(client,all_headers,models=[syn.SCORE_MODEL],protocols=[])
    assert publish(client,all_headers,rid).status_code==202
    manifest=client.get("/api/v1/knowledge/releases/"+rid,headers=all_headers).json()
    case=new_case(client,all_headers,"subset-case")
    ref={"id":manifest["release_id"],"version":manifest["version"],"digest":manifest["release_id"]}
    body={"case_revision":case["revision"],"knowledge_release":ref,"model_refs":[syn.MODEL],"evaluation_time":"2026-12-17T00:00:00Z","intended_use":"engineering"}
    res=client.post("/api/v1/cases/"+case["id"]+"/evaluations",headers={**all_headers,"Idempotency-Key":"unselected","If-Match":str(case["revision"])},json=body)
    assert res.status_code==404,res.text

def test_expired_ambiguous_claim_is_not_released_or_retried(client,all_headers,monkeypatch):
    from datetime import datetime,timedelta,timezone
    from sqlalchemy import func
    from medikristal.db import ReservationClaim
    from medikristal.worker import expire_holds_once
    from medikristal import api
    from tests.test_integrity_expanded import new_case,_capability,_availability,_book
    case=new_case(client,all_headers,"ambiguous-case")
    cap=_capability(client,all_headers,"ambiguous")
    snap=_availability(client,all_headers,cap,key="ambiguous-av")
    booking=_book(client,all_headers,case,cap,snap,"ambiguous-book")
    with SessionLocal() as db:
        row=db.scalar(select(Entity).where(Entity.id==booking["id"]))
        row.data={**row.data,"status":"confirm_requested","hold_expires_at":(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat()}
        row.status="confirm_requested";db.commit()
    assert expire_holds_once()==0
    class Double:
        def confirm(self,*args): raise AssertionError("mutation repeated")
        def cancel(self,*args): raise AssertionError("mutation repeated")
        def reconcile(self,ref): return {"owner":booking["owner"],"status":"unknown","command_ref":ref}
    monkeypatch.setattr(api,"facility_adapter",lambda owner:Double())
    res=client.post("/api/v1/bookings/"+booking["id"]+"/confirmations",headers={**all_headers,
        "Idempotency-Key":"reconcile-expired","If-Match":str(booking["revision"])},json={"reason":"reconcile"})
    assert res.status_code==202,res.text
    assert res.json()["status"]=="reconciling"
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ReservationClaim).where(ReservationClaim.booking_id==booking["id"]))==1

def test_reference_pagination_and_filter(client,all_headers,tmp_path,monkeypatch):
    path=tmp_path/"paging.sqlite"
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""CREATE TABLE source_file(id INTEGER PRIMARY KEY,source,filename,sha256);
        CREATE TABLE record(id INTEGER PRIMARY KEY,file_id,kind,code,label);
        CREATE VIRTUAL TABLE lookup USING fts5(label);
        INSERT INTO source_file VALUES(1,'dpd','fixture','test-hash'),(2,'hpo','fixture2','hash2');
        INSERT INTO record VALUES(1,1,'label','T1','Test A'),(2,1,'label','T2','Test B'),(3,2,'label','T3','Test C');
        INSERT INTO lookup(rowid,label) VALUES(1,'Test A'),(2,'Test B'),(3,'Test C');""")
    monkeypatch.setenv("MEDIKRISTAL_PUBLIC_INDEX",str(path))
    params={"q":"Test","source":"dpd","limit":1,"kind":"label"}
    one=client.get("/api/v2/studio/reference",headers=all_headers,params=params).json()
    assert one["items"][0]["code"]=="T1" and one["next_offset"]==1
    two=client.get("/api/v2/studio/reference",headers=all_headers,params={**params,"offset":1}).json()
    assert two["items"][0]["code"]=="T2" and two["next_offset"] is None

def test_operations_are_aggregate_and_permission_bound(client,all_headers,tenant_two):
    from tests.conftest import signed_token
    r=client.get("/api/v2/studio/operations",headers=all_headers)
    assert r.status_code==200 and r.json()["pending_events"]==0
    h={"Authorization":"Bearer "+signed_token(tenant_two,"scientist",["knowledge:read"])}
    assert client.get("/api/v2/studio/operations",headers=h).status_code==403
