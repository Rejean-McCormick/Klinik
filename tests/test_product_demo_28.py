"""Integrated native lexicon, reference handoff, and release governance."""
import hashlib
import os
from pathlib import Path
from uuid import uuid4
import shutil
import sqlite3
from contextlib import closing
import pytest
from sqlalchemy import select
from klinik.db import Entity,SessionLocal
from klinik import knowledge,synthetic as syn
from tests.test_projection_26 import projected
from tests.test_kristal_handoff_27 import submit
from tests.conftest import signed_token

PREFIX="/api/v2/studio"

def post(client,path,h,body=None,key=None,rev=None):
    headers={**h,"Idempotency-Key":key or str(uuid4())}
    if rev:headers["If-Match"]=str(rev)
    return client.post(PREFIX+path,headers=headers,json=body)

def test_native_bilingual_registered_layer(client,all_headers,tmp_path,monkeypatch):
    src_value=os.environ.get("KLINIK_TEST_NATIVE_WORKSPACE")
    expected=os.environ.get("KLINIK_TEST_NATIVE_RECEIPT_SHA256")
    if not src_value or not expected:
        pytest.skip("Independent Klinik synthetic workspace and receipt pin required")
    src=Path(src_value)
    assert hashlib.sha256((src/"derived/klinik/receipt.json").read_bytes()).hexdigest()==expected
    dst=tmp_path/"native";shutil.copytree(src,dst)
    receipt=dst/"derived/klinik/receipt.json"
    monkeypatch.setenv("KLINIK_KRISTAL_WORKSPACE",str(dst))
    monkeypatch.setenv("KLINIK_KRISTAL_RECEIPT_SHA256",expected)
    views={}
    for lang in ("fr-CA","en-CA"):
        r=client.get(PREFIX+"/native-read",params={"locale":lang},headers=all_headers)
        assert r.status_code==200,r.text
        d=r.json();assert len(d["members"])==7
        assert d["view"]["coverage_counts"]=={"direct":8,"fallback":0,"missing":0}
        assert d["matches_selected_release"] and not d["clinical_admission"]
        assert d["publication"]=="not_published" and d["activation"]=="not_activated"
        views[lang]=d["view"]["presentation"]
    assert views["fr-CA"]!=views["en-CA"]
    p=dst/"canon/domain/klinik/fixture-fr-CA.json"
    p.write_bytes(p.read_bytes()+b" ")
    assert client.get(PREFIX+"/native-read",headers=all_headers).status_code==409

def test_reference_graph_filtered_and_raw_qualifiers(client,all_headers,projected):
    params={"code":"HP:123","source":"hpo","predicate":"hpo_annotation"}
    r=client.get(PREFIX+"/projection/neighbors",params=params,headers=all_headers)
    assert r.status_code==200,r.text
    d=r.json();assert len(d["items"])==1
    assert d["items"][0]["details"]["qualifier"]=="NOT"
    assert d["clinical_admission"] is False
    assert client.get(PREFIX+"/projection/neighbors",params={**params,"source":"orphadata"},headers=all_headers).json()["items"]==[]

def test_reviewed_handoff_is_still_blocked_and_exact(client,all_headers,projected,tenant_two):
    r=submit(client,all_headers);assert r.status_code==201,r.text
    row=r.json();path="/reference-candidates/"+row["id"]
    before=client.get(PREFIX+path+"/handoff",headers=all_headers).json()
    assert "technical_review_required" in before["blocked_by"]
    r=post(client,path+"/reviews",all_headers,{"verdict":"accept","rationale":"Fixture source check"},rev=1)
    assert r.status_code==200,r.text
    r=client.get(PREFIX+path+"/handoff",headers=all_headers)
    assert r.status_code==200,r.text
    d=r.json()
    assert d["technical_review"]=="accepted" and d["native_registration"]=="blocked"
    assert d["review_decision_digest"] and d["readiness_digest"]
    assert "technical_review_required" not in d["blocked_by"]
    assert d["redistribution"]=="not_authorized" and not d["clinical_admission"]
    assert all(i["native_ref"] is None for i in d["identities"])
    outside={"Authorization":"Bearer "+signed_token(tenant_two,"reader",["knowledge:read","contributions:read"])}
    assert client.get(PREFIX+path+"/handoff",headers=outside).status_code==404
    with closing(sqlite3.connect(projected[1])) as db, db:db.execute("UPDATE edge SET predicate='tampered' WHERE id=1")
    assert client.get(PREFIX+path+"/handoff",headers=all_headers).status_code==409

def test_release_lifecycle_reuses_v1_and_refuses_reactivation(client,all_headers):
    key=str(uuid4())
    r=post(client,"/release-lifecycle/build",all_headers,{},key)
    assert r.status_code==202,r.text
    assert post(client,"/release-lifecycle/build",all_headers,{},key).json()==r.json()
    rid=r.json()["result_ref"]
    path="/release-lifecycle/"+rid+"/actions"
    action=lambda v:post(client,path,all_headers,{"action":v,"reason":"Synthetic engineering exercise"})
    assert action("activate").status_code==409
    assert action("publish").status_code==202
    assert action("activate").status_code==202
    d=client.get(PREFIX+"/release-lifecycle",headers=all_headers).json()
    assert d["releases"][0]["active_pointer"]
    assert d["releases"][0]["file"]==knowledge.file_descriptor(knowledge.select_release(syn.models(),syn.protocols()))
    assert client.get("/api/v1/knowledge/releases/"+rid,headers=all_headers).json()["status"]=="published"
    assert action("revoke").status_code==202
    assert action("activate").status_code==409
    assert client.get(PREFIX+"/knowledge",params={"release":rid},headers=all_headers).status_code==409
    assert client.get(PREFIX+"/release-lifecycle",headers=all_headers).json()["releases"][0]["status"]=="revoked"

def test_release_permissions_and_subject_scope(client,all_headers,tenant_one,tenant_two):
    r=post(client,"/release-lifecycle/build",all_headers,{});assert r.status_code==202,r.text
    rid=r.json()["result_ref"];path="/release-lifecycle/"+rid+"/actions"
    reader={"Authorization":"Bearer "+signed_token(tenant_one,"reader",["knowledge:read"])}
    outsider={"Authorization":"Bearer "+signed_token(tenant_two,"other",["knowledge:*"])}
    assert post(client,"/release-lifecycle/build",reader,{}).status_code==403
    assert post(client,path,reader,{"action":"publish","reason":"Fixture"}).status_code==403
    assert post(client,path,outsider,{"action":"publish","reason":"Fixture"}).status_code==404
    assert client.get(PREFIX+"/release-lifecycle",headers=outsider).json()["releases"]==[]

def test_demo_html_has_navigation_and_presets(client,all_headers):
    html=client.get("/studio").text
    assert 'id="graph-view"' in html and 'id="release-panel"' in html
    assert all("scenario="+s in html for s in ("multi","uncertain","correction"))
    assert client.get(PREFIX+"/openapi.json").json()["info"]["version"]=="2.9.0"


def test_candidate_lexical_export_native_scope_only(client,all_headers):
    import io,zipfile,json
    r=client.get(PREFIX+"/native-candidate",params={"lexical":True},headers=all_headers)
    assert r.status_code==200,r.text
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        m=json.loads(z.read("candidate-manifest.json"))
        assert m["qualification"]=="candidate_not_registered_not_clinically_admitted"
        for lang in ("fr-CA","en-CA"):
            n="fixture-"+lang+".json"
            raw=z.read(n);assert hashlib.sha256(raw).hexdigest()==m["files"][n]
            assert len(json.loads(raw)["entries"])==8
        assert json.loads(z.read("external-crosswalk.json"))["mappings"]==[]
