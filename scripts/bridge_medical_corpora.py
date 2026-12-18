#!/usr/bin/env python3
"""Offline inventory and automated Kristal source-bridge orchestration.

Input is the existing checked reference index and projection. Never downloads,
changes an existing canon, guesses crosswalks, or admits/publishes medical data.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))
from medikristal import reference_projection as rp
from medikristal.native_candidate import json_bytes
from download_medical_sources import PUBLIC,SOURCES,INFOWAY_FILENAMES,LOINC_VERSION

FORMAT="medikristal.corpus-bridge/1"
ROLE_CONTRACTS={
    "identity-registry.json":"kristal.v11.identity-registry",
    "semantic-graph.json":"kristal.v11.semantic-graph",
    "external-crosswalk.json":"kristal.v11.external-crosswalk",
    "dictionary-catalog.json":"kristal.v11.dictionary-catalog",
    "source-identities.json":"medikristal.source-identity-attributions",
    "source-record-sets.json":"medikristal.source-record-sets",
}
NATIVE_ROLES={"registry":"identity-registry.json","graph":"semantic-graph.json",
              "crosswalk":"external-crosswalk.json","catalog":"dictionary-catalog.json"}
EXPECTED_KINDS={
    "dpd":{"dpd-produit","dpd-ingredient","dpd-statut"},
    "hpo":{"hpo-terme","hpo-annotation"},"cim-11":{"cim-11"},
    "orphadata":{"orphadata-maladie"},"rxnorm":{"rxnconso","rxnrel","rxnsat"},
}
TERM_KINDS={"dpd-produit","hpo-terme","cim-11","orphadata-maladie","rxnconso"}
# Additional documented candidate families are inventoried, not advertised as
# parsed. FHIR and clinical/private data are deliberately out of this module.
DOC_ONLY=("icd-10-ca","cci","umls","monarch","recommendations","studies","mimic","accessgudid","ucum")
EXTRA_QUALIFIERS=("qualifier","aspect","REL","RELA","STYPE1","STYPE2","SUPPRESS","current_status_flag","is_obsolete")
PINNED={"kit":"4.0.0-draft.4","framework":"11.0.0-draft.4","pack":"0.3.0-alpha.1"}
HEX=re.compile(r"^[a-f0-9]{64}$")
SAFE_NAME=re.compile(r"^[A-Za-z0-9_.-]+$")
RECORD_HASH_PROFILE="sha256-length-prefixed-index-rows/1"


def sha(path):
    return rp.sha256_file(path)


def write_json(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+".tmp-"+uuid.uuid4().hex)
    try:
        with tmp.open("xb") as out:out.write(json_bytes(value))
        os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()


def compact(v):
    return json.dumps(v,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False)


def safe_child(root,path):
    root=Path(root).resolve()
    path=Path(path)
    return not path.is_symlink() and path.resolve().is_relative_to(root)


def recognized(source,name):
    if source in PUBLIC:
        return name in {a.name for a in PUBLIC[source]}
    if source in INFOWAY_FILENAMES:
        return bool(INFOWAY_FILENAMES[source].fullmatch(name))
    if source=="loinc":return name==f"Loinc_{LOINC_VERSION}.zip"
    if source=="rxnorm-complet":return bool(re.fullmatch(r"RxNorm_full_\d{8}\.zip",name,re.I))
    return False


def source_files(index):
    with closing(rp.readonly(index)) as db:
        db.row_factory=__import__("sqlite3").Row
        rows=[dict(r) for r in db.execute("SELECT id,source,filename,sha256,provenance FROM source_file ORDER BY id")]
    for r in rows:
        if r["source"] not in EXPECTED_KINDS or not HEX.fullmatch(r["sha256"]) or not SAFE_NAME.fullmatch(r["filename"]):
            raise ValueError("Source de l'index hors profil ou empreinte invalide.")
        meta=json.loads(r.pop("provenance"))
        if (meta.get("source"),meta.get("filename"),meta.get("sha256"))!=(r["source"],r["filename"],r["sha256"]):
            raise ValueError("Provenance interne de source incohérente.")
        r["version"]=str(meta.get("version","unknown"))
        r["declared_bytes"]=meta.get("bytes")
    return rows


def inventory(roots,index_files):
    """Only examine receipt-shaped locations below explicitly listed data roots."""
    found=defaultdict(list);issues=[];roots_seen=[]
    for root0 in roots:
        root=Path(root0).resolve()
        roots_seen.append({"root":str(root),"exists":root.is_dir()})
        if not root.is_dir():continue
        for source in (*SOURCES,*DOC_ONLY):
            home=root/source
            if not home.is_dir() or not safe_child(root,home):continue
            for named in sorted(home.iterdir()):
                if not named.is_dir() or not safe_child(root,named):continue
                name=named.name
                if not SAFE_NAME.fullmatch(name):
                    issues.append({"source":source,"issue":"unrecognized_filename"});continue
                for version in sorted(named.iterdir()):
                    if not version.is_dir() or not safe_child(root,version) or not HEX.fullmatch(version.name):continue
                    receipt=version/"provenance.json";payload=version/name
                    token=(source,name,version.name)
                    entry={"location":str(payload),"status":"unknown","recognized":recognized(source,name)}
                    try:
                        if not receipt.is_file() or not safe_child(root,receipt) or receipt.stat().st_size>1024*1024:
                            raise ValueError("receipt_missing_or_unsafe")
                        meta=json.loads(receipt.read_text(encoding="utf-8-sig"))
                        if (meta.get("source"),meta.get("filename"),meta.get("sha256"))!=token:raise ValueError("receipt_mismatch")
                        entry["version"]=str(meta.get("version","unknown"))
                        if not payload.is_file():raise ValueError("payload_missing")
                        if not safe_child(root,payload) or payload.stat().st_size!=meta["bytes"]:raise ValueError("size_or_path_mismatch")
                        if sha(payload)!=version.name:raise ValueError("sha256_mismatch")
                        entry["status"]="verified_local_bytes";entry["bytes"]=payload.stat().st_size
                    except (OSError,ValueError,KeyError,TypeError) as e:
                        entry["status"]="unavailable_or_invalid";entry["issue"]=str(e) if isinstance(e,ValueError) and len(str(e))<80 else type(e).__name__
                    found[token].append(entry)
        # Find recognized loose copies under the explicit medical-data root,
        # never crawl user Documents, repositories or unrelated drives.
        already={c["location"] for copies in found.values() for c in copies}
        for base,dirs,names in os.walk(root,followlinks=False):
            dirs[:]=sorted(d for d in dirs if safe_child(root,Path(base)/d))
            for name in names:
                candidates=[source for source in SOURCES if recognized(source,name)]
                if len(candidates)!=1:continue
                path=Path(base)/name
                if str(path) in already or not safe_child(root,path) or not path.is_file():continue
                digest=sha(path)
                found[(candidates[0],name,digest)].append({"location":str(path),"status":"unreceipted_bytes",
                    "recognized":True,"bytes":path.stat().st_size,"issue":"no_verified_receipt"})
    indexed={(f["source"],f["filename"],f["sha256"]):f for f in index_files}
    items=[]
    for source,name,digest in sorted(set(found)|set(indexed)):
        copies=found[(source,name,digest)]
        verified=[c for c in copies if c["status"]=="verified_local_bytes"]
        items.append({"source":source,"filename":name,"sha256":digest,
                      "index_membership":(source,name,digest) in indexed,
                      "raw_status":"verified_local_bytes" if verified else "unreceipted_bytes" if any(c["status"]=="unreceipted_bytes" for c in copies) else "raw_unavailable",
                      "copies":copies,"verified_copy_count":len(verified),
                      "duplicate_copies":max(0,len(verified)-1),
                      "bridge":"indexed_projection" if (source,name,digest) in indexed else "requires_parser_or_reindex",
                      "rights":"unknown_not_redistributable"})
    families=[]
    for source in (*SOURCES,*DOC_ONLY):
        selected=[x for x in items if x["source"]==source]
        families.append({"source":source,"documented":True,"indexed_files":sum(x["index_membership"] for x in selected),
                         "verified_raw_files":sum(x["verified_copy_count"]>0 for x in selected),
                         "distinct_artifacts":len(selected),
                         "status":"bridge_supported_indexed" if any(x["index_membership"] for x in selected) else "inventory_only" if selected else "not_found_in_scanned_roots"})
    # Group content across files and roots, without treating different versions
    # or source aliases as independent evidence or selecting a newer version silently.
    bysha=defaultdict(list)
    for item in items:
        for copy in item["copies"]:
            if copy["status"] in {"verified_local_bytes","unreceipted_bytes"}:bysha[item["sha256"]].append(copy["location"])
    return {"format":FORMAT,"roots":roots_seen,"families":families,"artifacts":items,
            "duplicate_content_groups":[{"sha256":h,"locations":v} for h,v in sorted(bysha.items()) if len(v)>1],
            "issues":issues,"clinical_admission":False,"publication":"not_authorized"}


def update_hash(h,*fields):
    for f in fields:
        b=str(f).encode("utf-8")
        h.update(len(b).to_bytes(8,"big"));h.update(b)


def json_array(out,items):
    out.write("[")
    for n,item in enumerate(items):
        if n:out.write(",")
        out.write(compact(item))
    out.write("]")


def json_document(path,fields,arrays):
    with path.open("w",encoding="utf-8",newline="\n") as out:
        out.write("{")
        first=True
        for key,value in fields.items():
            if not first:out.write(",")
            first=False;out.write(compact(key)+":"+compact(value))
        for key,values in arrays.items():
            if not first:out.write(",")
            first=False;out.write(compact(key)+":");json_array(out,values)
        out.write("}\n")


def record_disposition(kind,n):
    if n:return "represented_projected_occurrences"
    if kind=="rxnconso":return "source_lexical_records"
    if kind=="rxnsat":return "source_attribute_records"
    if kind=="rxnrel":return "unprojected_source_relation_records"
    if kind in TERM_KINDS:return "source_term_without_projected_relation"
    return "source_record_without_projected_relation"


def scan(index,projection,files,index_sha,progress=None):
    """One merge pass validates EVERY cached projected edge against the raw
    record extraction. All raw records, including nonprojected kinds, get a
    source-record-set disposition and a streaming hash of the complete rows.
    """
    file_map={r["id"]:r for r in files}
    groups={};identities=defaultdict(set);predicates=defaultdict(set);edge_counts=Counter();dispositions=Counter();source_edges=Counter();detail_hashes=defaultdict(hashlib.sha256)
    before=[(p.stat().st_size,p.stat().st_mtime_ns) for p in (index,projection)]
    with closing(rp.readonly(index)) as raw,closing(rp.readonly(projection)) as proj:
        meta=rp.metadata(proj,index)
        if meta["source_sha256"]!=index_sha:raise ValueError("Projection non liée à l'index épinglé.")
        if list(proj.execute("SELECT id,source,filename,sha256 FROM source_file ORDER BY id"))!=[(r["id"],r["source"],r["filename"],r["sha256"]) for r in files]:
            raise ValueError("Tables source de la projection différentes.")
        edge_it=iter(proj.execute("SELECT id,file_id,record_id,subject,predicate,object,details FROM edge ORDER BY id"))
        next_edge=next(edge_it,None)
        for i,(rid,fid,kind,code,label,data) in enumerate(raw.execute("SELECT id,file_id,kind,code,label,data FROM record ORDER BY id"),1):
            f=file_map[fid];source=f["source"]
            if kind not in EXPECTED_KINDS[source]:raise ValueError("Type d'enregistrement hors profil.")
            if kind in TERM_KINDS:
                ident=rp.key(source,kind,code)
                if ident:identities[source].add(ident)
            n=0
            if kind in rp.KINDS:
                parsed=json.loads(data)
                for subject,predicate,obj,details in rp.extract(kind,code,label,parsed):
                    if next_edge is None:raise ValueError("Projection tronquée.")
                    eid,pfid,prid,ps,pp,po,pdetails=next_edge
                    if (fid,rid,subject,predicate,obj)!=(pfid,prid,ps,pp,po) or details!=json.loads(pdetails):
                        raise ValueError(f"Occurrence {eid} différente du brut {rid}.")
                    n+=1;edge_counts[predicate]+=1;source_edges[source]+=1
                    identities[source].update((subject,obj));predicates[source].add(predicate)
                    update_hash(detail_hashes[source],eid,fid,rid,subject,predicate,obj,compact(details))
                    next_edge=next(edge_it,None)
            key=(fid,kind)
            if key not in groups:groups[key]={"file_id":fid,"kind":kind,"first_record_id":rid,"last_record_id":rid,"records":0,"projected_records":0,"occurrences":0,"hash":hashlib.sha256(),"dispositions":Counter()}
            g=groups[key];g["last_record_id"]=rid;g["records"]+=1;g["projected_records"]+=bool(n);g["occurrences"]+=n
            role=record_disposition(kind,n);g["dispositions"][role]+=1;dispositions[role]+=1
            update_hash(g["hash"],rid,fid,kind,code,label,data)
            if progress and i%250000==0:progress(i,sum(source_edges.values()))
        if next_edge is not None or dict(edge_counts)!=meta["counts"]:raise ValueError("Relation supplémentaire ou compteurs incohérents.")
    if before!=[(p.stat().st_size,p.stat().st_mtime_ns) for p in (index,projection)]:raise ValueError("Entrée modifiée pendant le scan.")
    records=[]
    for (fid,kind),g in sorted(groups.items()):
        records.append({**{k:v for k,v in g.items() if k!="hash"},"row_commitment":g["hash"].hexdigest(),
                        "source":file_map[fid]["source"],"filename":file_map[fid]["filename"],"file_sha256":file_map[fid]["sha256"]})
    return records,identities,predicates,dict(edge_counts),dict(source_edges),dict(dispositions),{k:v.hexdigest() for k,v in detail_hashes.items()}


def make_source(out,source,files,records,codes,preds,index_sha,projection_sha,projection,counts,detail_digest):
    out.mkdir(parents=True,exist_ok=False)
    ns="urn:medikristal:reference:"+source+":"+index_sha
    prefix={"schema_version":"11.0","namespace_id":ns}
    source_files=[x for x in files if x["source"]==source]
    ids={code:f"KQ{i}" for i,code in enumerate(sorted(codes),1)}
    properties={p:f"KP{i}" for i,p in enumerate(sorted(preds|{"source_record_id","source_edge_id","source_details_sha256",*("source_"+q for q in EXTRA_QUALIFIERS)}),1)}
    ks={r["id"]:f"KS{r['id']}" for r in source_files}
    def edges():
        with closing(rp.readonly(projection)) as db:
            params=tuple(ks)
            marks=",".join("?" for _ in params)
            yield from db.execute(f"SELECT id,file_id,record_id,subject,predicate,object,details FROM edge WHERE file_id IN ({marks}) ORDER BY id",params)
    def qualifier(key,value,datatype="string"):
        return {"predicate":properties[key],"object":{"kind":"literal","datatype":datatype,"value":value}}
    def assertions():
        for eid,fid,rid,sub,pred,obj,raw in edges():
            details=json.loads(raw)
            qs=[qualifier("source_record_id",rid,"integer"),qualifier("source_edge_id",eid,"integer"),
                qualifier("source_details_sha256",hashlib.sha256(compact(details).encode()).hexdigest())]
            for field in EXTRA_QUALIFIERS:
                if field in details:
                    v=details[field]
                    qs.append(qualifier("source_"+field,v if isinstance(v,str) else compact(v)))
            yield {"id":f"KA{eid}","subject":ids[sub],"predicate":properties[pred],
                   "object":{"kind":"entity","id":ids[obj]},"sources":[ks[fid]],"qualifiers":qs}
    json_document(out/"semantic-graph.json",{**prefix,"artifact_type":"kristal_semantic_graph","graph_id":"medikristal-reference-"+source},
                  {"entities":ids.values(),"properties":properties.values(),"sources":ks.values(),"assertions":assertions()})
    def registry():
        for kind,vals in (("entity",ids.values()),("property",properties.values()),("source",ks.values())):
            for v in vals:yield {"id":v,"kind":kind,"status":"provisional"}
        for eid,*_ in edges():yield {"id":f"KA{eid}","kind":"assertion","status":"provisional"}
    json_document(out/"identity-registry.json",{**prefix,"artifact_type":"kristal_identity_registry","registry_id":"medikristal-provisional-"+source},{"identities":registry()})
    write_json(out/"external-crosswalk.json",{"schema_version":"11.0","artifact_type":"kristal_external_crosswalk",
        "crosswalk_id":"no-cross-source-equivalence","source_snapshot":"sha256:"+index_sha,"mappings":[]})
    # External lexical layers require rights and reviewed alignments. Do not
    # fabricate reviews. The exact lexical candidates remain in source rows.
    write_json(out/"dictionary-catalog.json",{**prefix,"artifact_type":"kristal_dictionary_catalog",
       "catalog_id":"source-lexical-candidates-not-admitted","languages":[{"tag":l,"fallbacks":[],"layers":[]} for l in ("fr-CA","en-CA")]})
    json_document(out/"source-identities.json",{"format":"medikristal.source-identity-attributions/1","namespace_id":ns,
        "source":source,"index_sha256":index_sha,"projection_sha256":projection_sha,
        "identity_policy":"source-context exact tokens in an isolated snapshot namespace; no cross-source equivalence",
        "properties":properties,"clinical_admission":False,"mapping_status":"provisional_attribution_only"},
        {"identities":({"source_code":code,"native_id":ident} for code,ident in ids.items()),
         "sources":({**f,"native_id":ks[f["id"]]} for f in source_files)})
    sets=[r for r in records if r["source"]==source]
    write_json(out/"source-record-sets.json",{"format":"medikristal.source-record-sets/1","namespace_id":ns,"source":source,
       "index_sha256":index_sha,"projection_sha256":projection_sha,"row_hash_profile":RECORD_HASH_PROFILE,
       "row_locator":"immutable index record WHERE file_id and kind and id BETWEEN first_record_id AND last_record_id",
       "lexical_policy":"source labels and attributes referenced not accepted as curated dictionary layers",
       "occurrence_details_commitment":detail_digest,"source_files":source_files,"sets":sets,
       "clinical_admission":False,"redistribution":"not_authorized"})
    receipt={"source":source,"namespace_id":ns,"entities":len(ids),"assertions":counts,"properties":len(properties),
        "source_records":sum(g["records"] for g in sets),"records_with_projected_edges":sum(g["projected_records"] for g in sets),
        "native_lexical_coverage":"not_admitted","status":"prepared_not_registered",
        "files":{n:sha(out/n) for n in ROLE_CONTRACTS}}
    return receipt


def prepare(index,projection,index_sha,projection_sha,root,files,status):
    final=root/"prepared"
    if final.exists():
        prepared=json.loads((final/"preparation.json").read_bytes())
        if prepared["index_sha256"]!=index_sha or prepared["projection_sha256"]!=projection_sha:raise ValueError("Plan existant pour une autre entrée.")
        if prepared["format"]!=FORMAT or {e["source"] for e in prepared["bridges"]}!={f["source"] for f in files}:raise ValueError("Plan de corpus incomplet.")
        for entry in prepared["bridges"]:
            if entry["source"] not in EXPECTED_KINDS or set(entry["files"])!=set(ROLE_CONTRACTS):raise ValueError("Plan non conforme.")
            if any(sha(final/entry["source"]/name)!=h for name,h in entry["files"].items()):raise ValueError("Plan existant altéré.")
        return prepared
    tmp=root/("preparing-"+uuid.uuid4().hex)
    tmp.mkdir()
    def progress(rows,edges):
        print(f"Scan complet en cours : {rows:,} lignes / {edges:,} occurrences",flush=True)
        status.update({"phase":"scanning","scanned_rows":rows,"verified_occurrences":edges});write_json(root/"status.json",status)
    records,identities,predicates,counts,source_counts,dispositions,details=scan(index,projection,files,index_sha,progress)
    status.update({"phase":"preparing","scanned_rows":sum(r["records"] for r in records),"verified_occurrences":sum(counts.values())})
    bridges=[]
    for source in sorted({x["source"] for x in files}):
        print("Préparation native : "+source,flush=True)
        bridge=make_source(tmp/source,source,files,records,identities[source],predicates[source],index_sha,projection_sha,projection,source_counts.get(source,0),details.get(source,hashlib.sha256().hexdigest()))
        bridges.append(bridge)
        status["bridges"]=[{k:v for k,v in b.items() if k!="files"} for b in bridges];write_json(root/"status.json",status)
    prepared={"format":FORMAT,"index_sha256":index_sha,"projection_sha256":projection_sha,
              "records":sum(r["records"] for r in records),"occurrences":sum(counts.values()),"relation_counts":counts,
              "dispositions":dispositions,"bridges":bridges,"clinical_admission":False,"publication":"not_authorized"}
    write_json(tmp/"preparation.json",prepared)
    if final.exists():raise ValueError("Plan de préparation déjà créé.")
    tmp.rename(final)
    return prepared


def derive_lookup(root,plan):
    import sqlite3
    final=root/"identity-lookup.sqlite"
    stamp=sha(root/"prepared/preparation.json")
    if final.exists():
        with closing(rp.readonly(final)) as db:
            if db.execute("SELECT value FROM meta WHERE key='plan_sha256'").fetchone()!=(stamp,):
                raise ValueError("Index d'identités dérivé périmé.")
            if db.execute("PRAGMA quick_check").fetchone()[0]!="ok":raise ValueError("Index d'identités dérivé corrompu.")
        return sha(final)
    tmp=root/("identity-lookup-"+uuid.uuid4().hex+".partial")
    with closing(sqlite3.connect(tmp)) as db:
        db.executescript("CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE identity(source_code TEXT, source TEXT, native_id TEXT, namespace_id TEXT, PRIMARY KEY(source_code,source));")
        db.execute("INSERT INTO meta VALUES('plan_sha256',?)",(stamp,))
        for entry in plan["bridges"]:
            file=root/"prepared"/entry["source"]/"source-identities.json"
            if sha(file)!=entry["files"]["source-identities.json"]:raise ValueError("Attributions modifiées.")
            d=json.loads(file.read_bytes())
            db.executemany("INSERT INTO identity VALUES(?,?,?,?)",((r["source_code"],entry["source"],r["native_id"],entry["namespace_id"]) for r in d["identities"]))
        db.commit()
        if db.execute("PRAGMA quick_check").fetchone()[0]!="ok":raise ValueError("Index d'identités dérivé invalide.")
    if final.exists():raise ValueError("Index dérivé concurrent.")
    tmp.rename(final)
    return sha(final)


def checked_tool_roots(kit,framework,pack):
    paths={"kit":Path(kit).resolve(),"framework":Path(framework).resolve(),"pack":Path(pack).resolve()}
    for k,p in paths.items():
        if (p/"VERSION").read_text(encoding="utf-8-sig").strip()!=PINNED[k]:raise ValueError(f"Version outillage différente : {k}")
    return paths


def author_one(root,entry,tools,timeout):
    source=entry["source"];home=root/"workspaces";home.mkdir(exist_ok=True)
    receipts=root/"receipts";receipts.mkdir(exist_ok=True);receipt=receipts/(source+".json")
    if receipt.exists():
        prior=json.loads(receipt.read_bytes())
        ws=root/prior["workspace"]
        if (prior["source"]!=source or prior["status"]!="native_build_verified" or prior["clinical_admission"] is not False or prior["files"]!=entry["files"] or not safe_child(root,ws) or any(sha(ws/"canon/domain/medikristal"/n)!=h for n,h in entry["files"].items())
            or sha(ws/"build/v9/state-snapshot.json")!=prior["snapshot_sha256"]
            or sha(ws/"derived/medikristal/qualification.json")!=prior["qualification_sha256"]
            or sha(ws/"build/v9/build-receipt.json")!=prior["build_receipt_sha256"]):
            raise ValueError(f"Workspace terminé modifié : {source}")
        return prior
    n=1
    while (home/f"{source}-attempt-{n:03}").exists():n+=1
    ws=home/f"{source}-attempt-{n:03}"
    kit=tools["kit"]/"tools/kristal.py"
    # The log is separate even if init is interrupted. Never reuse or delete a
    # partially authored workspace; a retry builds a new attempt.
    logs=root/"logs";logs.mkdir(exist_ok=True);log=logs/(ws.name+".log")
    def call(*args):
        print(f"[{source}] {args[0]}",flush=True)
        cmd=[sys.executable,str(kit),*map(str,args)]
        q=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf-8",errors="replace",timeout=timeout)
        with log.open("a",encoding="utf-8") as out:out.write(f"\n{args[0]} exit={q.returncode}\n"+q.stdout+"\n")
        if q.returncode:raise RuntimeError(f"{source}: {args[0]} échoué; voir {log}")
        return q.stdout
    slug="medikristal-reference-"+source+"-"+entry["namespace_id"].split(":")[-1][:12]
    call("init",ws,"--slug",slug,"--title","MediKristal reference bridge "+source,"--profile","research")
    call("classify",ws,"--archetype","ARK-15","--arketype-version","1.6.0","--organization","hybrid","--structure-mode","hybrid",
         "--domain","medical-reference-engineering","--variant-description","Existing medi-connaissances assembly; local attributed source records, no clinical admission")
    for f in json.loads((root/"prepared"/source/"source-record-sets.json").read_bytes())["source_files"]:
        call("add-source",ws,"--id",f"KS{f['id']}","--title",f["filename"],"--kind","reference",
             "--locator","urn:sha256:"+f["sha256"],"--version-or-date",f["version"],"--sha256",f["sha256"],
             "--authority-scope","source record attribution only","--trust-class","unreviewed",
             "--notes","Local reference only; no medical validation or redistribution authorization")
    dest=ws/"canon/domain/medikristal";dest.mkdir(parents=True,exist_ok=False)
    for name,contract in ROLE_CONTRACTS.items():
        target=dest/name;shutil.copyfile(root/"prepared"/source/name,target)
        if sha(target)!=entry["files"][name]:raise ValueError("Copie modifiée.")
        call("register-artifact",ws,"--file",target.relative_to(ws).as_posix(),"--artifact-id",entry["namespace_id"]+":"+name,
             "--contract-id",contract,"--contract-version","11.0" if name in NATIVE_ROLES.values() else "1.0")
    roles=[]
    for k,v in NATIVE_ROLES.items():roles.extend(("--"+k,(dest/v).relative_to(ws).as_posix()))
    call("enable-v11",ws,*roles);call("check-v11",ws);call("check",ws);call("build-v9",ws)
    qual=json.loads(call("qualify-v11",ws,"--framework",tools["framework"],"--integration-pack",tools["pack"],"--locales","fr-CA,en-CA"))
    if qual.get("valid") is not True or qual.get("reference_coverage_match") is not True:raise ValueError("Qualification native non concordante.")
    qpath=ws/"derived/medikristal/qualification.json";write_json(qpath,qual)
    sp=ws/"build/v9/state-snapshot.json";state=json.loads(sp.read_bytes())
    if len(state["members"])!=len(ROLE_CONTRACTS):raise ValueError("Nombre de membres natifs inattendu.")
    result={"source":source,"status":"native_build_verified","workspace":ws.relative_to(root).as_posix(),
            "files":entry["files"],"state_ref":state["state_ref"],"commitment":state["logical_commitment"]["digest"],
            "snapshot_sha256":sha(sp),"qualification_sha256":sha(qpath),"build_receipt_sha256":sha(ws/"build/v9/build-receipt.json"),"members":len(state["members"]),
            "clinical_admission":False,"publication":"not_published","activation":"not_activated"}
    write_json(receipt,result);return result


def run(args):
    index=Path(args.index).resolve();projection=Path(args.projection).resolve();root=Path(args.output).resolve()
    if any(p==root or p.is_relative_to(root) for p in (index,projection)):raise ValueError("Sortie séparée des entrées exigée.")
    for r in args.data_root:
        data=Path(r).resolve()
        if root==data or root.is_relative_to(data) or data.is_relative_to(root):raise ValueError("Sortie séparée des corpus exigée.")
    tools=checked_tool_roots(args.kit,args.framework,args.pack) if args.author else None
    if tools and any(root==p or root.is_relative_to(p) or p.is_relative_to(root) for p in tools.values()):raise ValueError("Sortie séparée des outils exigée.")
    print("Vérification SHA-256 de l'index et de la projection...",flush=True)
    index_sha=sha(index);projection_sha=sha(projection)
    if index_sha!=args.sha256:raise ValueError("Index source différent.")
    files=source_files(index)
    root.mkdir(parents=True,exist_ok=True)
    lock=root/".bridge.lock"
    # Exclusive lock. A hard-killed process leaves a visible lock; do not erase
    # it automatically or guess whether another process owns it.
    with lock.open("x",encoding="utf-8") as stream:stream.write(str(os.getpid()))
    try:
        inv=inventory(args.data_root,files);write_json(root/"inventory.json",inv)
        status={"format":FORMAT,"phase":"inventory_complete","index_sha256":index_sha,"projection_sha256":projection_sha,
                "families":inv["families"],"duplicate_groups":len(inv["duplicate_content_groups"]),
                "clinical_admission":False,"publication":"not_authorized","bridges":[]}
        write_json(root/"status.json",status)
        if args.inventory_only:return status
        plan=prepare(index,projection,index_sha,projection_sha,root,files,status)
        status.update({"phase":"prepared","scanned_rows":plan["records"],"verified_occurrences":plan["occurrences"],
                       "dispositions":plan["dispositions"],"identity_lookup_sha256":derive_lookup(root,plan),"bridges":[{k:v for k,v in e.items() if k!="files"} for e in plan["bridges"]]})
        write_json(root/"status.json",status)
        if args.author:
            failures=[]
            status["phase"]="authoring"
            write_json(root/"status.json",status)
            for b in plan["bridges"]:
                for row in status["bridges"]:
                    if row["source"]==b["source"]:row["status"]="native_build_in_progress"
                write_json(root/"status.json",status)
                try:
                    result=author_one(root,b,tools,args.timeout)
                    for row in status["bridges"]:
                        if row["source"]==b["source"]:row.update({k:v for k,v in result.items() if k not in ("files","workspace")})
                except (ValueError,OSError,RuntimeError,subprocess.TimeoutExpired) as e:
                    failures.append(b["source"])
                    for row in status["bridges"]:
                        if row["source"]==b["source"]:row["status"]="native_build_failed";row["error_type"]=type(e).__name__
                    print(f"Échec de {b['source']} : {e}",file=sys.stderr,flush=True)
                write_json(root/"status.json",status)
            status["phase"]="partial_failure" if failures else "native_builds_complete"
            write_json(root/"status.json",status)
            if failures:raise RuntimeError("Ponts non terminés : "+", ".join(failures))
        return status
    except BaseException as exc:
        # Preserve completed bridge receipts and report interruption explicitly.
        if "status" in locals() and status.get("phase")!="partial_failure":
            status["phase"]="interrupted" if isinstance(exc,KeyboardInterrupt) else "failed"
            status["error_type"]=type(exc).__name__
            write_json(root/"status.json",status)
        raise
    finally:
        lock.unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("index","projection","output"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--sha256",required=True)
    p.add_argument("--data-root",type=Path,action="append",default=[])
    mode=p.add_mutually_exclusive_group();mode.add_argument("--inventory-only",action="store_true");mode.add_argument("--author",action="store_true")
    for name in ("kit","framework","pack"):p.add_argument("--"+name,type=Path)
    p.add_argument("--timeout",type=int,default=7200)
    a=p.parse_args()
    if not HEX.fullmatch(a.sha256):p.error("SHA-256 exact requis")
    if a.author and not all((a.kit,a.framework,a.pack)):p.error("--author exige les trois checkouts épinglés")
    if a.timeout<1:p.error("timeout positif requis")
    print(json.dumps(run(a),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
