"""Engineering handoff regression tests (no clinical admission)."""
import hashlib
import os
import json
from pathlib import Path
import shutil
import sqlite3
from contextlib import closing
from uuid import uuid4

import pytest
from sqlalchemy import select
from klinik.db import Entity,SessionLocal
from klinik.reference_projection import neighbors,identity_profile
from klinik.errors import DomainError
from tests.test_projection_26 import projected
from tests.conftest import signed_token

PREFIX="/api/v2/studio/reference-candidates"


def submit(client,headers,ids=None,source=None,key=None):
    data=neighbors("HP:123")
    return client.post(PREFIX,headers={**headers,"Idempotency-Key":key or str(uuid4())},
       json={"edge_ids":ids or [r["id"] for r in data["items"]],
             "source_sha256":source or data["source_sha256"]})


def test_packet_uses_original_source_and_existing_contribution(client,all_headers,projected):
    key=str(uuid4())
    r=submit(client,all_headers,key=key);assert r.status_code==201,r.text
    row=r.json()
    assert submit(client,all_headers,key=key).json()==row
    assert submit(client,all_headers,key=key,ids=[1]).status_code==409
    url=PREFIX+"/"+row["id"]
    detail=client.get(url,headers=all_headers).json()
    assert detail["packet"]["clinical_admission"] is False
    assert detail["packet"]["identity_resolution"]=="unresolved"
    assert any(x["details"].get("qualifier")=="NOT" for x in detail["packet"]["occurrences"])
    assert all(len(x["source"]["raw_record_sha256"])==64 for x in detail["packet"]["occurrences"])
    assert client.get("/api/v1/contributions/"+row["id"],headers=all_headers).json()==row
    listing=client.get(PREFIX,headers=all_headers).json()
    assert [x["id"] for x in listing["items"]]==[row["id"]]
    review={"verdict":"accept","rationale":"Engineering source comparison only"}
    r=client.post(url+"/reviews",headers={**all_headers,"Idempotency-Key":str(uuid4()),"If-Match":"2"},json=review)
    assert r.status_code==412,r.text
    key=str(uuid4())
    h={**all_headers,"Idempotency-Key":key,"If-Match":"1"}
    r=client.post(url+"/reviews",headers=h,json=review)
    assert r.status_code==200,r.text
    assert client.post(url+"/reviews",headers=h,json=review).json()==r.json()
    detail=client.get(url,headers=all_headers).json()
    assert detail["contribution"]["status"]=="accepted"
    assert detail["native_registration"]=="not_registered"
    assert detail["clinical_admission"] is False
    assert len(detail["reviews"])==1
    assert detail["reviews"][0]["reviewer"]=="test-principal"
    assert detail["reviews"][0]["decision"]["evidence_refs"]==[row["proposed_artifact_ref"]]


def test_packet_permission_tenant_and_source_drift(client,all_headers,projected,tenant_two):
    reader={"Authorization":"Bearer "+signed_token(tenant_two,"reader",["knowledge:read","contributions:read"])}
    no={"Authorization":"Bearer "+signed_token(tenant_two,"other",["knowledge:read"])}
    r=submit(client,all_headers);assert r.status_code==201
    url=PREFIX+"/"+r.json()["id"]
    assert client.get(url,headers=reader).status_code==404
    assert client.get(PREFIX,headers=reader).json()["items"]==[]
    assert client.get(PREFIX,headers=no).status_code==403
    assert submit(client,no).status_code==403
    assert submit(client,all_headers,source="a"*64).status_code==409
    assert submit(client,all_headers,ids=[99999]).status_code==404


def test_cache_tamper_fails_closed(client,all_headers,projected):
    _,target=projected
    with closing(sqlite3.connect(target)) as db, db:
        db.execute("UPDATE edge SET predicate='invented' WHERE id=1")
    r=submit(client,all_headers,ids=[1])
    assert r.status_code==409
    assert client.get(PREFIX,headers=all_headers).json()["items"]==[]


def test_packet_tamper_blocks_review(client,all_headers,projected):
    r=submit(client,all_headers);row=r.json()
    with SessionLocal() as db:
        art=db.get(Entity,row["proposed_artifact_ref"]["id"])
        payload=dict(art.data);packet=dict(payload["content"]);packet["identity_resolution"]="accepted";payload["content"]=packet
        art.data=payload;db.commit()
    url=PREFIX+"/"+row["id"]
    assert client.get(url,headers=all_headers).status_code==409
    assert client.post(url+"/reviews",headers={**all_headers,"Idempotency-Key":str(uuid4()),"If-Match":"1"},
                json={"verdict":"accept","rationale":"engineering"}).status_code==409


def test_identity_is_not_native_mapping(client,all_headers,projected):
    d=identity_profile("HP:123")
    assert d["native_identity"] is None
    assert d["mapping_status"]=="not_resolved_to_native_registry"
    assert sum(x["occurrences"] for x in d["occurrences"])==3
    assert any(r["label"]=="Parent fixture" for r in d["labels"])
    assert client.get("/api/v2/studio/projection/identity",params={"code":"HP:123"},headers=all_headers).status_code==200


@pytest.fixture
def native_workspace(tmp_path,monkeypatch):
    src=os.environ.get("KLINIK_TEST_NATIVE_WORKSPACE")
    expected=os.environ.get("KLINIK_TEST_NATIVE_RECEIPT_SHA256")
    if not src or not expected:
        pytest.skip("Independent Klinik synthetic workspace and receipt pin required")
    original=Path(src)
    assert hashlib.sha256((original/"derived/klinik/receipt.json").read_bytes()).hexdigest()==expected
    dest=tmp_path/"workspace";shutil.copytree(original,dest)
    receipt=dest/"derived/klinik/receipt.json"
    monkeypatch.setenv("KLINIK_KRISTAL_WORKSPACE",str(dest))
    monkeypatch.setenv("KLINIK_KRISTAL_RECEIPT_SHA256",expected)
    return dest


def test_native_reader_actual_kit_proof(client,all_headers,native_workspace):
    for locale in ("fr-CA","en-CA"):
        r=client.get("/api/v2/studio/native-read",headers=all_headers,params={"locale":locale})
        assert r.status_code==200,r.text
        d=r.json()
        assert d["matches_selected_release"] is True
        assert d["view"]["requested_locale"]==locale
        assert len(d["members"])==7
        assert d["publication"]=="not_published"
        assert d["activation"]=="not_activated"
        assert d["clinical_admission"] is False
    from tests.test_studio_25 import build
    from klinik import synthetic as syn
    rid=build(client,all_headers,models=[syn.SCORE_MODEL],protocols=[])
    r=client.get("/api/v2/studio/native-read",headers=all_headers,params={"release":rid})
    assert r.status_code==200 and r.json()["matches_selected_release"] is False


def test_native_reader_integrity_and_permissions(client,all_headers,native_workspace,tenant_two):
    denied={"Authorization":"Bearer "+signed_token(tenant_two,"episode",["episode:read"])}
    url="/api/v2/studio/native-read"
    assert client.get(url,headers=denied).status_code==403
    path=native_workspace/"canon/domain/klinik/semantic-graph.json"
    path.write_bytes(path.read_bytes()+b" ")
    assert client.get(url,headers=all_headers).status_code==409


def test_native_reader_absent(client,all_headers,monkeypatch):
    monkeypatch.delenv("KLINIK_KRISTAL_WORKSPACE",raising=False)
    monkeypatch.delenv("KLINIK_KRISTAL_RECEIPT_SHA256",raising=False)
    assert client.get("/api/v2/studio/native-read",headers=all_headers).status_code==503
