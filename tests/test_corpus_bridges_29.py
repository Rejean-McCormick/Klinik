"""Corpus bridge coverage on bounded fake source records; no clinical data."""
import importlib.util
import json
from pathlib import Path
import sqlite3
from contextlib import closing
import sys
from types import SimpleNamespace
import hashlib
import pytest

from medikristal import reference_projection as rp, corpus_bridges
from tests.conftest import signed_token

SCRIPT=Path(__file__).resolve().parents[1]/"scripts/bridge_medical_corpora.py"
sys.path.insert(0,str(SCRIPT.parent))
spec=importlib.util.spec_from_file_location("bridge29",SCRIPT)
bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)

@pytest.fixture
def corp(tmp_path):
    index=tmp_path/"index.sqlite";proj=tmp_path/"projection.sqlite"
    root=tmp_path/"data";root.mkdir()
    files=[("hpo","hp.obo"),("hpo","phenotype.hpoa"),("orphadata","fr_product4.xml"),("dpd","allfiles.zip"),("cim-11","SimpleTabulation-ICD-11-MMS-fr.zip"),("rxnorm","RxNorm_full_prescribe_11022026.zip")]
    with closing(sqlite3.connect(index)) as db, db:
        db.executescript("CREATE TABLE source_file(id INTEGER PRIMARY KEY,source,filename,sha256,provenance);CREATE TABLE record(id INTEGER PRIMARY KEY,file_id,kind,code,label,data);")
        for n,(source,name) in enumerate(files,1):
            raw=f"fixture source {n}".encode();h=hashlib.sha256(raw).hexdigest()
            meta={"source":source,"filename":name,"sha256":h,"bytes":len(raw),"version":"fixture"}
            folder=root/source/name/h;folder.mkdir(parents=True);(folder/name).write_bytes(raw);(folder/"provenance.json").write_text(json.dumps(meta))
            db.execute("INSERT INTO source_file VALUES(?,?,?,?,?)",(n,source,name,h,json.dumps(meta)))
        rows=[
            (1,"hpo-terme","HP:123","Fixture term",{"is_a":["HP:456 ! Parent"],"is_obsolete":["true"]}),
            (2,"hpo-annotation","ORPHA:1","Fixture",{"database_id":"ORPHA:1","hpo_id":"HP:123","qualifier":"NOT","aspect":"P","frequency":"1/2"}),
            (3,"orphadata-maladie","1","Fixture",{"xml":'<Disorder><HPODisorderAssociationList><HPODisorderAssociation id="3"><HPO><HPOId>HP:123</HPOId></HPO></HPODisorderAssociation></HPODisorderAssociationList></Disorder>'}),
            (4,"dpd-produit","1","Fixture",{"drug_code":"x","din":"1"}),
            (5,"cim-11","uri:x","Fixture",{"Parent":"uri:y","Code":"fixture"}),
            (6,"rxnrel","10","",{"RXCUI1":"10","RXCUI2":"20","STYPE1":"CUI","STYPE2":"CUI","REL":"RB","SUPPRESS":"Y"}),
            (6,"rxnrel","100","",{"RXCUI1":"","RXAUI1":"100","STYPE1":"AUI","RXAUI2":"200","STYPE2":"AUI"}),
            (6,"rxnconso","10","Fixture lex",{"RXCUI":"10","RXAUI":"1","LAT":"ENG"}),
            (6,"rxnsat","10","",{"RXCUI":"10","RXAUI":"1","ATN":"fixture","ATV":"value"}),
        ]
        db.executemany("INSERT INTO record(file_id,kind,code,label,data) VALUES(?,?,?,?,?)",[(a,b,c,d,json.dumps(e)) for a,b,c,d,e in rows])
    index_sha=bridge.sha(index);rp.build(index,proj,index_sha)
    return SimpleNamespace(index=index,projection=proj,sha256=index_sha,data_root=[root],output=tmp_path/"output",
                           author=False,inventory_only=False,kit=None,framework=None,pack=None,timeout=10)

def test_complete_inventory_exact_projection_and_dispositions(corp):
    # Loose duplicate must be found and reported, never create a second indexed import.
    root=corp.data_root[0]
    original=next(root.glob("hpo/hp.obo/*/hp.obo"))
    (root/"hp.obo").write_bytes(original.read_bytes())
    d=bridge.run(corp)
    assert d["phase"]=="prepared" and d["scanned_rows"]==9 and d["verified_occurrences"]==6
    assert len(d["bridges"])==5 and sum(x["source_records"] for x in d["bridges"])==9
    assert d["dispositions"]["source_attribute_records"]==1
    assert d["dispositions"]["unprojected_source_relation_records"]==1
    assert d["dispositions"]["source_lexical_records"]==1
    assert d["duplicate_groups"]==1
    assert all(x["status"]=="prepared_not_registered" for x in d["bridges"])
    hpo=corp.output/"prepared/hpo";orpha=corp.output/"prepared/orphadata"
    graph=json.loads((hpo/"semantic-graph.json").read_bytes())
    mapping=json.loads((hpo/"source-identities.json").read_bytes())
    assert graph["namespace_id"]!=json.loads((orpha/"semantic-graph.json").read_bytes())["namespace_id"]
    neg_prop=mapping["properties"]["source_qualifier"]
    assert any(q["predicate"]==neg_prop and q["object"]["value"]=="NOT" for a in graph["assertions"] for q in a["qualifiers"])
    assert json.loads((hpo/"external-crosswalk.json").read_bytes())["mappings"]==[]
    assert not any(l["layers"] for l in json.loads((hpo/"dictionary-catalog.json").read_bytes())["languages"])
    assert bridge.run(corp)["identity_lookup_sha256"]==d["identity_lookup_sha256"]

def test_tampered_projection_and_prepare_fail_closed(corp):
    with closing(sqlite3.connect(corp.projection)) as db, db:db.execute("UPDATE edge SET predicate='wrong' WHERE id=1")
    with pytest.raises(ValueError,match="différente du brut"):bridge.run(corp)
    assert not (corp.output/"prepared").exists()
    assert json.loads((corp.output/"status.json").read_bytes())["phase"]=="failed"

def test_prepared_content_tamper_fails_closed(corp):
    bridge.run(corp)
    path=corp.output/"prepared/hpo/semantic-graph.json"
    path.write_bytes(path.read_bytes()+b" ")
    with pytest.raises(ValueError,match="altéré"):bridge.run(corp)

def test_inventory_only_does_not_create_native_artifacts(corp):
    corp.inventory_only=True
    d=bridge.run(corp)
    assert d["phase"]=="inventory_complete"
    assert not (corp.output/"prepared").exists()
    assert any(f["source"]=="loinc" and f["status"]=="not_found_in_scanned_roots" for f in d["families"])

def test_bridge_ui_api_is_read_only_and_denies_other_roles(corp,client,all_headers,tenant_two,monkeypatch):
    bridge.run(corp)
    monkeypatch.setenv("MEDIKRISTAL_PUBLIC_INDEX",str(corp.index));monkeypatch.setenv("MEDIKRISTAL_REFERENCE_PROJECTION",str(corp.projection))
    monkeypatch.setenv("MEDIKRISTAL_CORPUS_BRIDGE_ROOT",str(corp.output))
    base="/api/v2/studio/corpus-bridges"
    r=client.get(base,headers=all_headers);assert r.status_code==200,r.text
    assert r.json()["scanned_rows"]==9 and not r.json()["clinical_admission"]
    r=client.get(base+"/attributions",params={"code":"HP:123"},headers=all_headers)
    assert r.status_code==200,r.text
    assert {x["source"] for x in r.json()["candidates"]}=={"hpo","orphadata"}
    assert len({x["namespace_id"] for x in r.json()["candidates"]})==2
    blocked={"Authorization":"Bearer "+signed_token(tenant_two,"episode",["episode:read"])}
    assert client.get(base,headers=blocked).status_code==403
    assert client.post(base,headers=all_headers).status_code==405
    assert "Inventaire des corpus" in client.get("/studio").text
