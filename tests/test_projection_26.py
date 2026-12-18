"""Projection and candidate regression tests."""
import hashlib
import io
import json
import sqlite3
from contextlib import closing
import zipfile

import pytest

from medikristal import knowledge, synthetic as syn
from medikristal.native_candidate import candidate, zip_bytes
from medikristal.reference_projection import build,neighbors,sha256_file
from medikristal.errors import DomainError


@pytest.fixture
def projected(tmp_path,monkeypatch):
    source=tmp_path/"raw.sqlite"
    with closing(sqlite3.connect(source)) as db, db:
        db.executescript("""CREATE TABLE source_file(id INTEGER PRIMARY KEY,source,filename,sha256);
        CREATE TABLE record(id INTEGER PRIMARY KEY,file_id,kind,code,label,data);
        INSERT INTO source_file VALUES(1,'hpo','hp.obo','fixture-hpo'),(2,'hpo','phenotype.hpoa','fixture-annotation'),
        (3,'orphadata','fr.xml','fixture-orpha'),(4,'dpd','allfiles.zip','fixture-dpd'),
        (5,'cim-11','icd.zip','fixture-icd'),(6,'rxnorm','rxnorm.zip','fixture-rxnorm');""")
        rows=[
            (1,1,"hpo-terme","HP:123","Parent fixture",{"is_a":["HP:456 ! Parent"],"is_obsolete":["true"]}),
            (2,2,"hpo-annotation","ORPHA:1","Fixture",{"database_id":"ORPHA:1","hpo_id":"HP:123","qualifier":"NOT","aspect":"P","frequency":"1/2"}),
            (3,3,"orphadata-maladie","1","Fixture",{"xml":'<Disorder><HPODisorderAssociationList><HPODisorderAssociation id="3"><HPO><HPOId>HP:123</HPOId></HPO><HPOFrequency id="x"><Name lang="fr">Fixture</Name></HPOFrequency><DiagnosticCriteria /></HPODisorderAssociation></HPODisorderAssociationList></Disorder>'}),
            (4,4,"dpd-produit","1","Fixture",{"drug_code":"x","din":"1"}),
            (5,5,"cim-11","uri:x","Fixture",{"Parent":"uri:y","Code":"fixture"}),
            (6,6,"rxnrel","10","",{"RXCUI1":"10","RXCUI2":"20","STYPE1":"CUI","STYPE2":"CUI","REL":"RB","RELA":"fixture","SUPPRESS":"Y"}),
            (7,6,"rxnrel","100","",{"RXCUI1":"","RXAUI1":"100","STYPE1":"AUI","STYPE2":"CUI","RXCUI2":"20"})]
        db.executemany("INSERT INTO record VALUES(?,?,?,?,?,?)",[(*r[:5],json.dumps(r[5])) for r in rows])
    target=tmp_path/"projection.sqlite"
    fingerprint=sha256_file(source)
    info=build(source,target,fingerprint)
    assert sha256_file(source)==fingerprint
    assert sum(info["counts"].values())==6
    monkeypatch.setenv("MEDIKRISTAL_PUBLIC_INDEX",str(source))
    monkeypatch.setenv("MEDIKRISTAL_REFERENCE_PROJECTION",str(target))
    return source,target


def test_projection_preserves_negation_occurrences_and_direction(projected):
    first=neighbors("HP:123","both",1)
    assert first["items"][0]["predicate"]=="hpo_is_a"
    second=neighbors("HP:123","in",1,first["next_after"])
    assert second["items"][0]["details"]["qualifier"]=="NOT"
    third=neighbors("HP:123","in",1,second["next_after"])
    assert third["items"][0]["details"]["association_id"]=="3"
    assert third["next_after"] is None
    assert neighbors("RXCUI:20")["items"][0]["details"]["SUPPRESS"]=="Y"
    assert neighbors("RXCUI:100")["items"]==[]
    assert neighbors("DIN:1")["items"][0]["object"]=="DPD-DRUG:x"
    assert neighbors("ICD11:uri:y")["items"][0]["subject"]=="ICD11:uri:x"


def test_projection_refuses_stale_source_and_overwrite(projected):
    source,target=projected
    with pytest.raises(ValueError):build(source,target)
    with pytest.raises(ValueError):build(source,source)
    with pytest.raises(ValueError):build(source,target.with_suffix(".bad"),"0"*64)
    with source.open("ab") as f:f.write(b"modified")
    with pytest.raises(DomainError):neighbors("HP:123")


def test_projection_permissions(client,all_headers,projected,tenant_two):
    from tests.conftest import signed_token
    reader={"Authorization":"Bearer "+signed_token(tenant_two,"reader",["knowledge:read"])}
    denied={"Authorization":"Bearer "+signed_token(tenant_two,"other",["episode:read"])}
    assert client.get("/api/v2/studio/projection/status",headers=reader).json()["clinical_admission"] is False
    url="/api/v2/studio/projection/neighbors"
    assert client.get(url,params={"code":"HP:123","limit":1},headers=reader).status_code==200
    assert client.get(url,params={"code":"HP:123","limit":101},headers=reader).status_code==422
    assert client.get(url,params={"code":"HP:123"},headers=denied).status_code==403
    assert client.get("/api/v2/studio/native-candidate",headers=reader).status_code==403


def test_candidate_deterministic_and_no_real_data(client,all_headers):
    content=knowledge.select_release(syn.models(),syn.protocols())
    files=candidate(content)
    manifest=json.loads(files["candidate-manifest.json"])
    assert all(hashlib.sha256(files[n]).hexdigest()==h for n,h in manifest["files"].items())
    assert json.loads(files["external-crosswalk.json"])["mappings"]==[]
    assert all(x["status"]=="provisional" for x in json.loads(files["identity-registry.json"])["identities"])
    graph=json.loads(files["semantic-graph.json"])
    assert len(graph["assertions"])==len(content["assertions"])
    data=zip_bytes(content)
    assert data==zip_bytes(content)
    response=client.get("/api/v2/studio/native-candidate",headers=all_headers)
    assert response.status_code==200
    assert response.content==data
    assert set(zipfile.ZipFile(io.BytesIO(data)).namelist())==set(files)
    content["assertions"][0]["predicate"]="injected"
    with pytest.raises(DomainError):candidate(content)
