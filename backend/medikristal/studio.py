"""Engineering studio; separate from v1 and clinical/episode case data."""
from typing import Annotated, Literal
from fastapi import APIRouter, Query, Request, Header
from pydantic import BaseModel, Field, ConfigDict, StringConstraints
from fastapi.responses import Response
from fastapi.openapi.utils import get_openapi
from sqlalchemy import select, func

from . import knowledge, synthetic as syn, reference_projection, native_candidate, kristal_reader, reference_review, contribution_workflow
from .config import load_settings
from .db import Entity, OutboxEvent
from .episode_catalog import public_lookup
from .episodes import Context, Database, LOCAL
from .errors import DomainError
from .knowledge_store import read_content
from .store import idempotent, get_row
from .util import uuid4

routes = APIRouter(prefix="/api/v2/studio", tags=["Studio engineering"])


def allow(ctx, permission="read"):
    if ctx is not LOCAL and not ctx.permits("knowledge:"+permission):
        raise DomainError("permission_denied", 403, "Accès au studio non autorisé.")


def pick(db, ctx, selector):
    if selector in (syn.SYN_RELEASE["id"],syn.SYN_RELEASE["digest"]):
        return None, knowledge.select_release(syn.models(),syn.protocols())
    row = db.scalar(select(Entity).where(Entity.tenant_id==ctx.tenant_id,
        Entity.kind=="KnowledgeRelease", (Entity.id==selector)|(Entity.foreign_key==selector)))
    if row is None:
        raise DomainError("not_found",404,"Release introuvable.")
    if row.data["status"]=="revoked":
        raise DomainError("release_not_admitted",409,"Release révoquée.")
    return row, read_content(db,ctx,row)


@routes.get("/openapi.json", include_in_schema=False)
def schema():
    return get_openapi(title="Klinik — Studio", version="2.9.0", routes=routes.routes)


@routes.get("/overview")
def overview(ctx: Context, db: Database):
    allow(ctx)
    data = knowledge.corpus()
    rows = db.scalars(select(Entity).where(Entity.tenant_id==ctx.tenant_id,
        Entity.kind=="KnowledgeRelease").order_by(Entity.created_at.desc())).all()
    index = load_settings().public_reference_index
    index_status = "not_configured"
    if index is not None:
        try:
            public_lookup("MediKristal",1)
            index_status = "readable"
        except DomainError:
            index_status = "unavailable"
    return {"version":"2.9.0","mode":"engineering","clinical_admission":False,
            "corpus_digest":knowledge.corpus_digest(),
            "counts":{name:len(data[name]) for name in knowledge.SECTIONS},
            "fixtures":[{"id":k,"label":v["label"],"questions":len(v["questions"])}
                        for k,v in data["episode"]["fixtures"].items()],
            "reference_index":index_status,
            "releases":[{"selector":syn.SYN_RELEASE["id"],"status":"builtin","release_id":syn.SYN_RELEASE["digest"],
                         "file":knowledge.file_descriptor(knowledge.select_release(syn.models(),syn.protocols()))},
                        *[{"selector":row.id,"status":row.data["status"],"release_id":row.data["release_id"],
                           "file":next(iter(row.data.get("files",[])),None)} for row in rows]],
            "can_export":ctx is LOCAL or ctx.permits("knowledge:export"),
            "external_exchange":"unavailable","local_exchange":"engineering_only",
            "native_candidate":"v11_synthetic_provisional","reference_projection":bool(load_settings().reference_projection)}


@routes.get("/knowledge")
def browse(ctx: Context, db: Database, q: Annotated[str,Query(max_length=120)]="",
           locale: Literal["fr-CA","en-CA"]="fr-CA", release: Annotated[str,Query(max_length=128)]="synthetic-release"):
    allow(ctx)
    row, data = pick(db,ctx,release)
    concepts = knowledge.concepts(q,locale,content=data)
    codes = {c["concept"]["code"] for c in concepts}
    return {"synthetic":True,"source":data["source"],"source_corpus_digest":data["source_corpus_digest"],
            "status":row.data["status"] if row is not None else "builtin","file":knowledge.file_descriptor(data),
            "concepts":concepts,
            "assertions":[a for a in data["assertions"] if a["subject"]["code"] in codes or a["object"]["code"] in codes],
            "evidence":[e for e in data["evidence"] if e["target"]["code"] in codes or (e["test"] and e["test"]["code"] in codes)],
            "models":data["models"],"protocols":data["protocols"]}


@routes.get("/exchange")
def exchange(ctx: Context, db: Database, release: Annotated[str,Query(max_length=128)]="synthetic-release"):
    allow(ctx,"export")
    row, data = pick(db,ctx,release)
    if row is not None and row.data["status"]!="published":
        raise DomainError("release_not_admitted",409,"Seule une release publiée peut être exportée.")
    return knowledge.local_exchange(data)


@routes.get("/reference")
def reference(ctx: Context, q: Annotated[str,Query(min_length=1,max_length=120)],
              limit: Annotated[int,Query(ge=1,le=100)]=30,
              source: Annotated[str|None,Query(max_length=60)]=None,
              kind: Annotated[str|None,Query(max_length=60)]=None,
              offset: Annotated[int,Query(ge=0,le=1000)]=0):
    allow(ctx)
    items=public_lookup(q,limit+1,source=source,kind=kind,offset=offset)
    for item in items:
        item["projection_id"]=reference_projection.key(item["source"],item["kind"],item["code"])
    return {"usage":"reference_only","query":q,"items":items[:limit],
            "next_offset":offset+limit if len(items)>limit and offset+limit<=1000 else None}


@routes.get("/operations")
def operations(ctx: Context, db: Database):
    """Tenant-scoped aggregate counters; no case ids, records, event payloads or secrets."""
    if ctx is not LOCAL and not ctx.permits("operations:read"):
        raise DomainError("permission_denied",403,"Accès aux mesures d’exploitation non autorisé.")
    base=select(func.count()).select_from(OutboxEvent).where(OutboxEvent.tenant_id==ctx.tenant_id)
    pending=db.scalar(base.where(OutboxEvent.delivered.is_(False)))
    delivered=db.scalar(base.where(OutboxEvent.delivered.is_(True)))
    oldest=db.scalar(select(func.min(OutboxEvent.occurred_at)).where(
        OutboxEvent.tenant_id==ctx.tenant_id,OutboxEvent.delivered.is_(False)))
    booking_counts={status:count for status,count in db.execute(select(Entity.status,func.count())
        .where(Entity.tenant_id==ctx.tenant_id,Entity.kind=="Booking").group_by(Entity.status))}
    return {"scope":"tenant_aggregate","pending_events":pending,"delivered_events":delivered,
            "oldest_pending_at":oldest.isoformat() if oldest else None,
            "booking_reconciliation":sum(booking_counts.get(k,0) for k in ("reconciling","confirm_requested","cancel_requested"))}

@routes.get("/projection/status")
def projection_status(ctx: Context):
    allow(ctx)
    return reference_projection.status()


@routes.get("/projection/neighbors")
def projection_neighbors(ctx: Context, code: Annotated[str,Query(min_length=1,max_length=240)],
                         direction: Literal["both","in","out"]="both",
                         limit: Annotated[int,Query(ge=1,le=100)]=30,
                         after: Annotated[int,Query(ge=0,le=2147483647)]=0,
                         predicate: Annotated[str|None,Query(max_length=60)]=None,
                         source: Annotated[str|None,Query(max_length=60)]=None):
    allow(ctx)
    return reference_projection.neighbors(code,direction,limit,after,predicate=predicate,source=source)


@routes.get("/native-candidate", response_class=Response, responses={200:{"content":{"application/zip":{}}}})
def native_export(ctx: Context, db: Database, release: Annotated[str,Query(max_length=128)]="synthetic-release", lexical: bool=False):
    allow(ctx,"export")
    row,data=pick(db,ctx,release)
    if row is not None and row.data["status"]!="published":
        raise DomainError("release_not_admitted",409,"Seule une release publiée peut être exportée.")
    return Response(native_candidate.zip_bytes(data,lexical=lexical),media_type="application/zip",
                    headers={"Content-Disposition":'attachment; filename="medikristal-v11-candidate.zip"'})


class PacketInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    edge_ids: list[Annotated[int,Field(ge=1,le=2147483647)]]=Field(min_length=1,max_length=40)
    source_sha256: Annotated[str,StringConstraints(pattern=r"^[a-f0-9]{64}$")]


class ReferenceReviewInput(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
    verdict: Literal["accept","reject","request_changes"]
    rationale: Annotated[str,StringConstraints(min_length=1,max_length=500)]


def contribution_permission(ctx,permission):
    if ctx is not LOCAL and not ctx.permits("contributions:"+permission):
        raise DomainError("permission_denied",403,"Accès aux contributions non autorisé.")


@routes.get("/native-read")
def native_read(ctx: Context, db: Database, locale: Literal["fr-CA","en-CA"]="fr-CA",
                release: Annotated[str,Query(max_length=128)]="synthetic-release"):
    allow(ctx)
    _,content=pick(db,ctx,release)
    view=kristal_reader.read(locale)
    return {**view,"matches_selected_release":view["source_file"]==knowledge.file_descriptor(content)}


@routes.post("/reference-candidates",status_code=201)
def packet_submit(ctx: Context, db: Database, request: Request, body: PacketInput,
                  key: Annotated[str,Header(alias="Idempotency-Key",min_length=1,max_length=200)]):
    contribution_permission(ctx,"submit")
    allow(ctx)
    def action():
        item=reference_review.create_packet(db,ctx,body.edge_ids,body.source_sha256,
                         getattr(request.state,"correlation_id",uuid4()))
        return item,201,str(item["revision"])
    item,_,_=idempotent(db,ctx,"studio.reference.submit",key,body.model_dump(),action)
    return item


@routes.get("/reference-candidates")
def packet_list(ctx: Context, db: Database, limit: Annotated[int,Query(ge=1,le=100)]=30,
                offset: Annotated[int,Query(ge=0,le=1000)]=0):
    contribution_permission(ctx,"read")
    allow(ctx)
    rows=db.scalars(select(Entity).where(Entity.tenant_id==ctx.tenant_id,Entity.kind=="Contribution",
                               Entity.data["target_ref"]["id"].as_string()==reference_review.TARGET)
                      .order_by(Entity.created_at.desc(),Entity.id).offset(offset).limit(limit+1)).all()
    return {"items":[r.data for r in rows[:limit]],"next_offset":offset+limit if len(rows)>limit and offset+limit<=1000 else None}


@routes.get("/reference-candidates/{contribution_id}")
def packet_get(ctx: Context, db: Database, contribution_id: str):
    contribution_permission(ctx,"read")
    allow(ctx)
    return reference_review.detail(db,ctx,contribution_id)


@routes.post("/reference-candidates/{contribution_id}/reviews")
def packet_review(ctx: Context, db: Database, request: Request, contribution_id: str, body: ReferenceReviewInput,
                  key: Annotated[str,Header(alias="Idempotency-Key",min_length=1,max_length=200)],
                  match: Annotated[str,Header(alias="If-Match",max_length=64)]):
    contribution_permission(ctx,"review")
    allow(ctx)
    def action():
        row=get_row(db,ctx,"Contribution",contribution_id)
        reference_review.read_packet(db,ctx,row)
        review_body={**body.model_dump(),"evidence_refs":[row.data["proposed_artifact_ref"]],
                     "conflict_of_interest":"engineering exercise; no clinical authority asserted"}
        item=contribution_workflow.review(db,ctx,contribution_id,review_body,match,
                                        getattr(request.state,"correlation_id",uuid4()))
        return item,200,str(item["revision"])
    item,_,_=idempotent(db,ctx,"studio.reference.review:"+contribution_id,key,{"review":body.model_dump(),"expected_revision":match},action)
    return item


@routes.get("/projection/identity")
def projection_identity(ctx: Context, code: Annotated[str,Query(min_length=1,max_length=240)]):
    allow(ctx)
    return reference_projection.identity_profile(code)


@routes.get("/reference-candidates/{contribution_id}/handoff")
def packet_handoff(ctx: Context, db: Database, contribution_id: str):
    contribution_permission(ctx,"read")
    allow(ctx)
    return reference_review.handoff(db,ctx,contribution_id)


# The Studio exposes the existing v1 engineering release lifecycle. No second
# release store or direct state edits. Only the explicit loopback demo identity
# receives the narrow permission for an individual engineering operation.
def _release_ctx(ctx, operation):
    from .contracts import permission_for
    from .security import AuthContext
    if ctx is LOCAL:
        return AuthContext(ctx.tenant_id,ctx.principal_id,frozenset({permission_for(operation)}))
    return ctx


@routes.get("/release-lifecycle")
def release_lifecycle(ctx: Context, db: Database):
    from .db import ConfigurationState
    allow(ctx)
    config=db.get(ConfigurationState,ctx.tenant_id)
    active=config.data.get("local_release_ref") if config else None
    rows=db.scalars(select(Entity).where(Entity.tenant_id==ctx.tenant_id,
        Entity.kind=="KnowledgeRelease").order_by(Entity.created_at.desc(),Entity.id)).all()
    return {"active_ref":active,"releases":[{"selector":r.id,"release_id":r.data["release_id"],
        "version":r.data["version"],"status":r.data["status"],"usage":r.data["usage"],
        "synthetic":r.data["synthetic"],"active_pointer":bool(active and active["digest"]==r.data["release_id"]),
        "file":next(iter(r.data["files"]),None)} for r in rows],
        "can_build":ctx is LOCAL or ctx.permits("knowledge:build"),
        "can_publish":ctx is LOCAL or ctx.permits("knowledge:publish"),
        "can_activate":ctx is LOCAL or ctx.permits("knowledge:activate"),
        "clinical_admission":False,"native_publication":"separate_not_performed"}


class EngineeringReleaseAction(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
    action: Literal["publish","activate","revoke"]
    reason: Annotated[str,StringConstraints(min_length=1,max_length=300)]


@routes.post("/release-lifecycle/build",status_code=202)
def build_engineering_release(ctx: Context, db: Database, request: Request,
                              key: Annotated[str,Header(alias="Idempotency-Key",min_length=1,max_length=200)]):
    from . import api
    allow(ctx)
    # Exact fixture only, no public source refs and no runtime admission implied.
    return api.build_release(request,{"intended_use":"engineering","synthetic":True,
       "model_refs":[syn.MODEL,syn.SCORE_MODEL],"protocol_refs":[syn.PROTOCOL],"source_snapshot_refs":[]},
       key,db,_release_ctx(ctx,"buildRelease"))


@routes.post("/release-lifecycle/{selector}/actions",status_code=202)
def act_engineering_release(ctx: Context, db: Database, request: Request, selector: str, body: EngineeringReleaseAction,
                            key: Annotated[str,Header(alias="Idempotency-Key",min_length=1,max_length=200)]):
    from . import api
    allow(ctx)
    row=get_row(db,ctx,"KnowledgeRelease",selector)
    if row.data.get("synthetic") is not True or row.data.get("usage")!="engineering":
        raise DomainError("release_not_admitted",409,"Seules les releases synthétiques d'ingénierie sont gérées ici.")
    if body.action=="activate":
        return api.activate_release(request,{"release_ref":api._release_ref_for_row(row),"reason":body.reason,
            "policy_ref":syn.AUTH_POLICY},key,db,_release_ctx(ctx,"activateRelease"))
    return api.decide_release(selector,request,{"verdict":body.action,"reason":body.reason,
        "review_refs":[],"policy_ref":syn.AUTH_POLICY},key,db,_release_ctx(ctx,"decideRelease"))

@routes.get("/corpus-bridges")
def corpus_bridges_status(ctx: Context):
    from . import corpus_bridges
    allow(ctx)
    return corpus_bridges.status()


@routes.get("/corpus-bridges/attributions")
def corpus_bridge_attributions(ctx: Context, code: Annotated[str,Query(min_length=1,max_length=240)]):
    from . import corpus_bridges
    allow(ctx)
    return corpus_bridges.attributions(code)
