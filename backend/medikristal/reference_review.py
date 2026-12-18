"""Reuse Contribution and KnowledgeArtifact for bounded, source-backed review packets."""
from sqlalchemy import select
from . import reference_projection
from .contribution_workflow import submit
from .db import Entity
from .errors import DomainError
from .store import create_entity,get_row
from .util import digest,now_iso,uuid4

TARGET="medikristal:reference-projection"


def create_packet(db,ctx,edge_ids,source_sha256,correlation):
    packet=reference_projection.selected_occurrences(edge_ids,source_sha256)
    artifact_id=uuid4()
    contribution_id=uuid4()
    ref={"id":artifact_id,"version":"1","digest":digest(packet)}
    body={"kind":"assertion","target_ref":{"id":TARGET,"version":reference_projection.VERSION,"digest":"sha256:"+source_sha256},
          "proposed_artifact_ref":ref,"evidence_refs":[ref],
          "rationale":"Engineering review of exact source occurrences; no identity acceptance or clinical admission.",
          "scope":{"population_id":"reference-only-not-clinical","setting":"engineering","jurisdiction":"not-admitted",
                   "language":"und","valid_from":now_iso(),"valid_until":None}}
    item=submit(db,ctx,body,correlation,entity_id=contribution_id)
    create_entity(db,ctx,"KnowledgeArtifact",{"content":packet},parent_id=contribution_id,
                  entity_id=artifact_id,envelope=False,status="immutable",foreign_key=ref["digest"])
    return item


def read_packet(db,ctx,row):
    if row.data["target_ref"]["id"]!=TARGET:
        raise DomainError("not_found",404,"Candidat de référence introuvable.")
    ref=row.data["proposed_artifact_ref"]
    artifact=get_row(db,ctx,"KnowledgeArtifact",ref["id"])
    packet=artifact.data.get("content")
    if (artifact.parent_id!=row.id or artifact.status!="immutable" or not isinstance(packet,dict)
        or packet.get("format")!="medikristal.reference-review-packet/1" or digest(packet)!=ref["digest"]
        or packet.get("clinical_admission") is not False):
        raise DomainError("artifact_integrity_failed",409,"Candidat de référence incohérent.")
    return packet


def detail(db,ctx,contribution_id):
    row=get_row(db,ctx,"Contribution",contribution_id)
    packet=read_packet(db,ctx,row)
    reviews=db.scalars(select(Entity).where(Entity.tenant_id==ctx.tenant_id,Entity.kind=="ContributionReview",
        Entity.parent_id==row.id).order_by(Entity.created_at,Entity.id)).all()
    return {"contribution":row.data,"packet":packet,"reviews":[r.data for r in reviews],
            "handoff_status":"reviewed_reference_only" if row.status=="accepted" else "not_ready",
            "native_registration":"not_registered","clinical_admission":False}


def handoff(db,ctx,contribution_id):
    """Derived, non-exportable handoff readiness from the existing decision.
    This is not a second workflow, identity registry, or release.
    """
    from .util import digest
    d=detail(db,ctx,contribution_id)
    c,p=d["contribution"],d["packet"]
    reviews=[r for r in d["reviews"] if r["result_revision"]==c["revision"]
             and r["decision"]["verdict"]=="accept"]
    accepted=c["status"]=="accepted"
    if accepted:
        if len(reviews)!=1 or reviews[0]["proposed_artifact_ref"]!=c["proposed_artifact_ref"] or digest(reviews[0]["decision"])!=reviews[0]["decision_digest"] or c["proposed_artifact_ref"] not in reviews[0]["decision"]["evidence_refs"]:
            raise DomainError("artifact_integrity_failed",409,"Reçu de revue absent ou incohérent.")
    # Re-compare the selected packet, not just source metadata, on every handoff.
    fresh=reference_projection.selected_occurrences([r["edge_id"] for r in p["occurrences"]],p["source_sha256"])
    if fresh!=p:
        raise DomainError("artifact_integrity_failed",409,"Le dossier ne concorde plus avec le référentiel.")
    identities=sorted({r[k] for r in p["occurrences"] for k in ("subject","object")})
    # Names are exact source projection identifiers; never allocate KQ or accept
    # equivalence just because two records use the same textual key.
    body={"format":"medikristal.reference-handoff-readiness/1",
          "contribution_id":c["id"],"revision":c["revision"],"artifact_ref":c["proposed_artifact_ref"],
          "review_decision_digest":reviews[0]["decision_digest"] if accepted else None,
          "source_sha256":p["source_sha256"],"projection_version":p["projection_version"],
          "technical_review":"accepted" if accepted else c["status"],
          "source_check":"exact_packet_verified",
          "identities":[{"source_code":code,"native_ref":None,"mapping_status":"unresolved"} for code in identities],
          "blocked_by":([] if accepted else ["technical_review_required"])+["namespace_owner_mapping_required","source_rights_not_established","scientific_review_not_performed"],
          "native_registration":"blocked","clinical_admission":False,"redistribution":"not_authorized"}
    return {**body,"readiness_digest":digest(body)}
