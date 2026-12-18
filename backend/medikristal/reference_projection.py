"""Reproducible, read-only reference adjacency projection. Not clinical evidence."""
from __future__ import annotations

from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import xml.etree.ElementTree as ET

from .errors import DomainError

VERSION = "medikristal.reference-projection/1"
KINDS = ("hpo-terme", "hpo-annotation", "orphadata-maladie", "cim-11",
         "dpd-produit", "dpd-ingredient", "dpd-statut", "rxnrel")
SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE source_file(id INTEGER PRIMARY KEY, source TEXT, filename TEXT, sha256 TEXT);
CREATE TABLE edge(id INTEGER PRIMARY KEY, file_id INTEGER NOT NULL, record_id INTEGER NOT NULL,
  subject TEXT NOT NULL, predicate TEXT NOT NULL, object TEXT NOT NULL, details TEXT NOT NULL);
CREATE TABLE node(code TEXT PRIMARY KEY, label TEXT NOT NULL);
"""


def readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro", uri=True)


def sha256_file(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def key(source, kind, code):
    if kind == "hpo-terme" and source == "hpo":
        return code
    if kind == "hpo-annotation" and source == "hpo":
        return code
    if source == "orphadata" and kind == "orphadata-maladie":
        return "ORPHA:"+code
    if source == "cim-11" and kind == "cim-11":
        return "ICD11:"+code
    if source == "dpd" and kind == "dpd-produit":
        return "DIN:"+code
    if source == "dpd" and kind in ("dpd-ingredient", "dpd-statut"):
        return "DPD-DRUG:"+code
    if source == "rxnorm" and kind == "rxnconso":
        return "RXCUI:"+code
    return None


def extract(kind, code, label, data):
    """Yield exact source relations and original qualifiers, never inferred edges."""
    if kind == "hpo-terme":
        for value in data.get("is_a", []):
            parent = value.split()[0]
            if re.fullmatch(r"HP:\d+", parent):
                yield code, "hpo_is_a", parent, {"raw": value, "is_obsolete": data.get("is_obsolete", [])}
    elif kind == "hpo-annotation":
        if data.get("database_id") and data.get("hpo_id"):
            # Do not treat non-P aspects or NOT as positive phenotype evidence.
            yield data["database_id"], "hpo_annotation", data["hpo_id"], data
    elif kind == "orphadata-maladie":
        root = ET.fromstring(data["xml"])
        for item in root.findall("./HPODisorderAssociationList/HPODisorderAssociation"):
            hp = item.findtext("HPO/HPOId")
            if hp:
                yield "ORPHA:"+code, "orpha_association", hp, {
                    "association_id": item.get("id"), "disease_label":label,
                    "hpo_label":item.findtext("HPO/HPOTerm"),
                    "frequency_id":item.find("HPOFrequency").get("id") if item.find("HPOFrequency") is not None else None,
                    "frequency_label":item.findtext("HPOFrequency/Name"),
                    "frequency_language":item.find("HPOFrequency/Name").get("lang") if item.find("HPOFrequency/Name") is not None else None,
                    "diagnostic_criteria_xml":ET.tostring(item.find("DiagnosticCriteria"),encoding="unicode") if item.find("DiagnosticCriteria") is not None else None}
    elif kind == "cim-11":
        if data.get("Parent"):
            yield "ICD11:"+code, "icd11_parent", "ICD11:"+data["Parent"], {"code":data.get("Code"),"class_kind":data.get("ClassKind"),"title":label}
    elif kind == "dpd-produit":
        if data.get("drug_code") and data.get("din"):
            yield "DIN:"+data["din"], "dpd_product_record", "DPD-DRUG:"+data["drug_code"], {"label":label}
    elif kind == "dpd-ingredient":
        if data.get("drug_code") and data.get("active_ingredient_code"):
            yield "DPD-DRUG:"+data["drug_code"], "dpd_ingredient_record", "DPD-ING:"+data["active_ingredient_code"], {
                "ingredient":data.get("ingredient"),"ingredient_fr":data.get("ingredient_fr")}
    elif kind == "dpd-statut":
        if data.get("drug_code") and data.get("status"):
            yield "DPD-DRUG:"+data["drug_code"], "dpd_status_record", "DPD-STATUS:"+data["status"], {
                k:data.get(k) for k in ("status","status_fr","current_status_flag","history_date")}
    elif kind == "rxnrel":
        # RXNREL's two positional columns are preserved, not interpreted as a
        # clinical direction. AUI-only records are outside this projection.
        if data.get("RXCUI1") and data.get("RXCUI2") and data.get("STYPE1")==data.get("STYPE2")=="CUI":
            yield "RXCUI:"+data["RXCUI1"], "rxnorm_rel_record", "RXCUI:"+data["RXCUI2"], data


def build(index, destination, expected_sha256=None):
    index, destination = Path(index).resolve(), Path(destination).resolve()
    if index==destination or destination.exists():
        raise ValueError("La sortie doit être un nouveau fichier distinct.")
    before=index.stat()
    digest=sha256_file(index)
    if expected_sha256 and digest.casefold()!=expected_sha256.casefold():
        raise ValueError("Empreinte de l'index source inattendue.")
    destination.parent.mkdir(parents=True,exist_ok=True)
    temp=destination.with_name(destination.name+".partial")
    counts=Counter(); scanned=Counter()
    if temp.exists():
        raise ValueError("Projection partielle existante; examiner avant suppression.")
    try:
        with closing(readonly(index)) as src, closing(sqlite3.connect(temp)) as out:
            out.executescript(SCHEMA)
            out.executemany("INSERT INTO source_file VALUES(?,?,?,?)",src.execute("SELECT id,source,filename,sha256 FROM source_file"))
            rows=src.execute("SELECT r.id,r.file_id,r.kind,r.code,r.label,r.data,s.source FROM record r JOIN source_file s ON r.file_id=s.id WHERE r.kind IN ("+",".join("?"*len(KINDS))+") ORDER BY r.id",KINDS)
            batch=[]; nodes=[]
            for row_id,file_id,kind,code,label,raw,source in rows:
                scanned[kind]+=1
                data=json.loads(raw)
                ident=key(source,kind,code)
                if ident and label and kind not in ("dpd-ingredient","dpd-statut"):
                    nodes.append((ident,label))
                for subj,pred,obj,details in extract(kind,code,label,data):
                    counts[pred]+=1
                    batch.append((file_id,row_id,subj,pred,obj,json.dumps(details,ensure_ascii=False,separators=(",",":"))))
                if len(batch)>=5000 or len(nodes)>=5000:
                    out.executemany("INSERT INTO edge(file_id,record_id,subject,predicate,object,details) VALUES(?,?,?,?,?,?)",batch)
                    out.executemany("INSERT OR IGNORE INTO node VALUES(?,?)",nodes)
                    batch.clear();nodes.clear()
            out.executemany("INSERT INTO edge(file_id,record_id,subject,predicate,object,details) VALUES(?,?,?,?,?,?)",batch)
            out.executemany("INSERT OR IGNORE INTO node VALUES(?,?)",nodes)
            out.executescript("CREATE INDEX edge_subject ON edge(subject,id); CREATE INDEX edge_object ON edge(object,id);")
            after=index.stat()
            if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):
                raise ValueError("Index source modifié pendant la projection.")
            metadata={"version":VERSION,"source_sha256":digest,"source_size":after.st_size,
                      "source_mtime_ns":after.st_mtime_ns,"counts":dict(counts),"scanned":dict(scanned),
                      "usage":"reference_only","clinical_admission":False}
            out.executemany("INSERT INTO meta VALUES(?,?)",((k,json.dumps(v)) for k,v in metadata.items()))
            out.commit()
            if out.execute("PRAGMA quick_check").fetchone()[0]!="ok":
                raise ValueError("Projection SQLite invalide.")
        if destination.exists():
            raise ValueError("La sortie existe déjà.")
        temp.rename(destination)
        return metadata
    finally:
        if temp.exists(): temp.unlink()


def metadata(db,index):
    info={k:json.loads(v) for k,v in db.execute("SELECT key,value FROM meta")}
    stat=Path(index).stat()
    if info["version"]!=VERSION or info["source_size"]!=stat.st_size or info["source_mtime_ns"]!=stat.st_mtime_ns:
        raise ValueError("Projection périmée; reconstruire à partir de l'index.")
    return info


def _paths():
    from .config import load_settings
    settings=load_settings()
    if not settings.public_reference_index or not settings.reference_projection:
        raise DomainError("capability_unavailable",503,"Projection non configurée.")
    return settings.public_reference_index,settings.reference_projection


def status():
    index,path=_paths()
    try:
        with closing(readonly(path)) as db:
            return metadata(db,index)
    except (sqlite3.Error,OSError,ValueError,KeyError) as exc:
        raise DomainError("capability_unavailable",503,"Projection absente, illisible ou périmée.") from exc


def neighbors(code, direction="both", limit=30, after=0, *, predicate=None, source=None):
    index,path=_paths()
    try:
        with closing(readonly(path)) as db:
            db.row_factory=sqlite3.Row
            info=metadata(db,index)
            queries=[]; params=[]
            for col in ("subject","object"):
                if direction in ("both", "out" if col=="subject" else "in"):
                    queries.append(f"SELECT id FROM edge WHERE {col}=? AND id>?")
                    params.extend((code,after))
                    if predicate:
                        queries[-1]+=" AND predicate=?"
                        params.append(predicate)
                    if source:
                        queries[-1]+=" AND file_id IN (SELECT id FROM source_file WHERE source=?)"
                        params.append(source)
            ids=" UNION ".join(queries)
            rows=db.execute(f"""SELECT e.*, s.source,s.filename,s.sha256,
                a.label AS subject_label,b.label AS object_label
                FROM (SELECT id FROM ({ids}) ORDER BY id LIMIT ?) p
                JOIN edge e ON e.id=p.id JOIN source_file s ON e.file_id=s.id
                LEFT JOIN node a ON e.subject=a.code LEFT JOIN node b ON e.object=b.code
                ORDER BY e.id""",(*params,limit+1)).fetchall()
            result=[{**dict(r),"details":json.loads(r["details"])} for r in rows[:limit]]
            return {"usage":"reference_only","clinical_admission":False,"code":code,
                    "source_sha256":info["source_sha256"],"items":result,
                    "next_after":result[-1]["id"] if len(rows)>limit else None}
    except (sqlite3.Error,OSError,ValueError,KeyError) as exc:
        raise DomainError("capability_unavailable",503,"Projection absente, illisible ou périmée.") from exc


def selected_occurrences(edge_ids, expected_source):
    """Freeze selected occurrences only after checking them against the original raw rows.

    No inference, no new semantic identity, no source data redistribution decision.
    """
    if not edge_ids or len(edge_ids)>40 or len(set(edge_ids))!=len(edge_ids):
        raise DomainError("invalid_request",422,"Sélection de 1 à 40 occurrences distinctes requise.")
    index,path=_paths()
    try:
        with closing(readonly(path)) as db, closing(readonly(index)) as raw:
            db.row_factory=sqlite3.Row
            raw.row_factory=sqlite3.Row
            info=metadata(db,index)
            if info["source_sha256"]!=expected_source:
                raise DomainError("artifact_integrity_failed",409,"La projection sélectionnée a changé.")
            marks=",".join("?" for _ in edge_ids)
            rows=db.execute(f"""SELECT e.*,s.source,s.filename,s.sha256 FROM edge e
                         JOIN source_file s ON s.id=e.file_id
                         WHERE e.id IN ({marks}) ORDER BY e.id""",tuple(edge_ids)).fetchall()
            if len(rows)!=len(edge_ids):
                raise DomainError("not_found",404,"Occurrence de référence introuvable.")
            result=[]
            for r in rows:
                record=raw.execute("""SELECT r.id,r.file_id,r.kind,r.code,r.label,r.data,
                                      s.source,s.filename,s.sha256
                                     FROM record r JOIN source_file s ON r.file_id=s.id
                                     WHERE r.id=?""",(r["record_id"],)).fetchone()
                if record is None or any(record[k]!=r[k] for k in ("file_id","source","filename","sha256")):
                    raise DomainError("artifact_integrity_failed",409,"Provenance de référence incohérente.")
                details=json.loads(r["details"])
                edge=(r["subject"],r["predicate"],r["object"],details)
                if not any(edge==e for e in extract(record["kind"],record["code"],record["label"],json.loads(record["data"]))):
                    raise DomainError("artifact_integrity_failed",409,"Occurrence différente du brut source.")
                result.append({"edge_id":r["id"],"subject":r["subject"],"predicate":r["predicate"],
                    "object":r["object"],"details":details,
                    "source":{"system":record["source"],"filename":record["filename"],"file_sha256":record["sha256"],
                              "record_id":record["id"],"record_kind":record["kind"],"record_code":record["code"],
                              "raw_record_sha256":hashlib.sha256(record["data"].encode("utf-8")).hexdigest()}})
            return {"format":"medikristal.reference-review-packet/1","usage":"engineering_reference_review_only",
                    "clinical_admission":False,"source_sha256":expected_source,"projection_version":VERSION,
                    "identity_resolution":"unresolved","redistribution":"not_authorized",
                    "occurrences":result}
    except (sqlite3.Error,OSError,ValueError,KeyError) as exc:
        raise DomainError("capability_unavailable",503,"Projection ou source indisponible.") from exc


def identity_profile(code):
    """Explain exact source-identity occurrences; never infer cross-system equality."""
    index,path=_paths()
    try:
        with closing(readonly(path)) as db, closing(readonly(index)) as raw:
            db.row_factory=sqlite3.Row
            raw.row_factory=sqlite3.Row
            info=metadata(db,index)
            # Keep source languages/files distinct; a shared string alone is not
            # a mapping. The projection keys were made from explicit source IDs.
            grouped=db.execute("""WITH ids AS (
                SELECT id FROM edge WHERE subject=? UNION SELECT id FROM edge WHERE object=?
                ) SELECT s.source,s.filename,s.sha256,e.predicate,COUNT(*) AS occurrences
                FROM ids JOIN edge e ON e.id=ids.id JOIN source_file s ON s.id=e.file_id
                GROUP BY s.source,s.filename,s.sha256,e.predicate
                ORDER BY s.source,s.filename,e.predicate""",(code,code)).fetchall()
            # Resolve labels solely by exact source code and source/kind filter.
            options=[]
            for prefix,source,kind in (("HP:","hpo","hpo-terme"),("ORPHA:","orphadata","orphadata-maladie"),
                ("ORPHA:","hpo","hpo-annotation"),("OMIM:","hpo","hpo-annotation"),("DECIPHER:","hpo","hpo-annotation"),
                ("ICD11:","cim-11","cim-11"),("DIN:","dpd","dpd-produit"),("RXCUI:","rxnorm","rxnconso")):
                if code.startswith(prefix):
                    rawcode=code if source=="hpo" else code[len(prefix):]
                    options.append((rawcode,source,kind))
            labels=[]
            for rawcode,source,kind in options:
                rows=raw.execute("""SELECT r.label,r.code,r.kind,s.source,s.filename,s.sha256
                 FROM record r JOIN source_file s ON r.file_id=s.id
                 WHERE r.code=? COLLATE NOCASE AND r.kind=? AND s.source=? AND r.label<>''
                 GROUP BY r.label,r.code,r.kind,s.source,s.filename,s.sha256
                 ORDER BY length(r.label),r.label,s.filename LIMIT 12""",(rawcode,kind,source)).fetchall()
                labels.extend(dict(r) for r in rows)
            return {"code":code,"source_sha256":info["source_sha256"],"usage":"reference_only",
                    "native_identity":None,"mapping_status":"not_resolved_to_native_registry",
                    "clinical_admission":False,"occurrences":[dict(r) for r in grouped],
                    "labels":labels}
    except (sqlite3.Error,OSError,ValueError,KeyError) as exc:
        raise DomainError("capability_unavailable",503,"Projection ou source indisponible.") from exc
