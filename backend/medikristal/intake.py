"""General intake, local review and private projection of the same episode."""
from __future__ import annotations

import json
from datetime import timedelta
from functools import lru_cache
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Request
from fastapi.openapi.utils import get_openapi
from fastapi.responses import FileResponse, ORJSONResponse
from pydantic import Field, StringConstraints
from sqlalchemy import select

from .config import load_settings
from .db import Entity, EntityRevision, utcnow
from .episode_rules import assessment, combined_package, intake_matches
from .reported_symptoms import Report, capture, catalogue as symptom_catalogue
from .episodes import Context, Database, Input, LOCAL, Match, WriteKey, command, conflict, require, seed_resources
from .errors import DomainError
from .store import audit, create_entity, enforce_match, get_row, list_entities, update_row
from .util import digest, now_iso

settings = load_settings()
routes = APIRouter(prefix="/api/v2/intake")
pages = APIRouter(include_in_schema=False)
KIND = "EpisodeIntake"
REVIEW_STATES = ("submitted", "received", "claimed")


class Intake(Input):
    motifs: list[Annotated[str, StringConstraints(min_length=1, max_length=45)]] = Field(max_length=146)
    unspecified: bool = False

    reported_symptoms: list[Report] | None = Field(default=None, max_length=180)


@lru_cache(maxsize=1)
def catalog():
    return json.loads((settings.frontend_dir / "intake-catalog.json").read_text(encoding="utf-8"))


def selection(body: Intake, previous=(), previous_reports=()) -> dict:
    reports = (list(previous_reports) if body.reported_symptoms is None
               else capture(body.reported_symptoms, previous_reports))
    if not body.motifs and not body.unspecified and not reports:
        raise DomainError("empty_intake", 422, "Sélectionnez au moins un symptôme ou un motif.")
    catalogue = catalog()
    stored = {item["id"]: item for item in previous}
    keys = list(dict.fromkeys(body.motifs))
    if any(key not in stored and key not in catalogue["motifs"] for key in keys):
        raise DomainError("unknown_motif", 422, "Un motif est indisponible dans le catalogue.")
    return {
        "motifs": [stored[key] if key in stored else {
            "id": key, "label": catalogue["motifs"][key], "catalog_version": catalogue["version"],
        } for key in keys],
        "unspecified": body.unspecified, "catalog_version": catalogue["version"],
        **({"reported_symptoms": reports} if reports or previous_reports else {}),
    }


def staff(ctx) -> bool:
    return ctx is not LOCAL and ctx.permits("episode:intake-review")


def sim_allowed(data: dict, ctx) -> bool:
    # Old local synthetic records had no explicit fixture flag.
    old_local = data.get("practice") is None and ctx is LOCAL
    return (data["status"] == "draft" and data["access_owner"] == ctx.principal_id
            and ctx.permits("episode:simulate") and (old_local or data.get("practice") is True))


def public_state(data: dict, ctx) -> dict:
    keys = ("id", "revision", "status", "motifs", "unspecified", "catalog_version", "submitted_at",
            "received_at", "claimed_at", "updated_at")
    owner = data["access_owner"] == ctx.principal_id
    can_practice = sim_allowed(data, ctx) and ctx.permits("episode:collect")
    matches = intake_matches(data) if can_practice else []
    return {**{key: data.get(key) for key in keys},
            "reported_symptoms": data.get("reported_symptoms", []),
            "protocol_status": "simulation" if data.get("unified_simulation") else "unavailable",
            "in_simulation": bool(data.get("unified_simulation")),
            "can_simulate": bool(matches), "simulation_uncovered": can_practice and not matches,
            "can_export": ctx.permits("episode:export"),
            "editable": owner and ctx.permits("episode:collect") and data["status"] != "closed"}


def candidates(ctx):
    return select(Entity).where(Entity.tenant_id == ctx.tenant_id, Entity.kind == KIND,
                                Entity.status.in_(REVIEW_STATES))


def scoped_row(db, ctx, identifier, *, lock=False):
    try:
        return get_row(db, ctx, KIND, str(identifier), for_update=lock)
    except DomainError as error:
        if error.status != 404 or not staff(ctx):
            raise
    query = candidates(ctx).where(Entity.id == str(identifier))
    row = db.scalar(query.with_for_update() if lock else query)
    if row is None or row.data.get("reviewer") not in (None, ctx.principal_id):
        raise DomainError("not_found", 404, "Recueil introuvable.")
    return row


def stamp(db, ctx, request, name, row_id):
    audit(db, ctx, f"intake.{name}", request.state.correlation_id, target_kind=KIND, target_id=row_id)


def mutate(identifier, request, ctx, db, key, match, action, body, apply, *, review=False):
    if review:
        if not staff(ctx):
            raise DomainError("permission_denied", 403, "Action réservée à l’équipe de reprise.")
        require(ctx, "read")
    else:
        require(ctx, "collect")

    def run():
        row = scoped_row(db, ctx, identifier, lock=True)
        owner = row.data["access_owner"] == ctx.principal_id
        if owner == review or (review and row.data.get("reviewer") not in (None, ctx.principal_id)):
            raise DomainError("permission_denied", 403, "Ce rôle ne permet pas cette action sur ce recueil.")
        enforce_match(row, match)
        updates = apply(row.data)
        if updates:
            update_row(row, **updates)
            stamp(db, ctx, request, action, row.id)
        return public_state(row.data, ctx), 200, str(row.revision)

    return command(db, ctx, key, f"intake.{action}", {"id": str(identifier), "match": match, **body}, run)


@routes.get("/openapi.json", include_in_schema=False)
def schema():
    return get_openapi(title="MediKristal — Entrée générale", version="1.5.0", routes=routes.routes)


@routes.get("/symptom-catalog")
def get_symptom_catalog():
    return symptom_catalogue()


@routes.get("/catalog")
def get_catalog():
    return catalog()


@routes.get("/session")
def session(ctx: Context):
    return {"read": ctx.permits("episode:read"), "collect": ctx.permits("episode:collect"),
            "review": staff(ctx), "local": ctx is LOCAL,
            "submit": ctx is not LOCAL and ctx.permits("episode:intake-submit")}


@routes.get("/episodes")
def list_intakes(ctx: Context, db: Database, queue: Annotated[bool, Query()] = False):
    require(ctx, "read")
    if queue:
        if not staff(ctx):
            raise DomainError("permission_denied", 403, "Accès à la file de reprise refusé.")
        ordered = db.scalars(candidates(ctx).order_by(Entity.updated_at.desc(), Entity.id))
        records = [r.data for r in ordered if r.data["access_owner"] != ctx.principal_id
                   and r.data.get("reviewer") in (None, ctx.principal_id)]
    else:
        records = reversed(list_entities(db, ctx, KIND))
    return [{key: item[key] for key in ("id", "revision", "status", "updated_at")} for item in records]


@routes.get("/episodes/{identifier}")
def get_intake(identifier: UUID, ctx: Context, db: Database):
    require(ctx, "read")
    row = scoped_row(db, ctx, identifier)
    return ORJSONResponse(public_state(row.data, ctx), headers={"ETag": f'"{row.revision}"'})


@routes.post("/episodes", status_code=201)
def create_intake(body: Intake, request: Request, ctx: Context, db: Database, key: WriteKey):
    require(ctx, "collect")

    def run():
        data = create_entity(db, ctx, KIND, {**selection(body), "access_owner": ctx.principal_id,
            "status": "draft", "protocol_status": "unavailable", "reviewer": None,
            "practice": ctx is LOCAL or ctx.permits("episode:simulate"),
            "submitted_at": None, "received_at": None, "claimed_at": None})
        stamp(db, ctx, request, "created", data["id"])
        return public_state(data, ctx), 201, str(data["revision"])

    return command(db, ctx, key, "intake.create", body.model_dump(), run)


@routes.put("/episodes/{identifier}")
def edit_intake(identifier: UUID, body: Intake, request: Request, ctx: Context, db: Database, key: WriteKey, match: Match):
    def apply(data):
        if data["status"] == "closed" or data.get("order"):
            raise conflict("Terminez la demande en cours ou rouvrez le dossier avant une correction.")
        edits = selection(body, data["motifs"], data.get("reported_symptoms", []))
        if all(data.get(k) == v for k, v in edits.items()):
            return {}
        if data.get("unified_simulation"):
            # Motifs réels et signaux fictifs sont indépendants.
            return edits
        if data["status"] in REVIEW_STATES:
            edits.update(status="submitted", received_at=None, claimed_at=None)
        return edits

    return mutate(identifier, request, ctx, db, key, match, "edit", body.model_dump(), apply)


@routes.post("/episodes/{identifier}/simulate")
def start_simulation(identifier: UUID, request: Request, ctx: Context, db: Database, key: WriteKey, match: Match):
    def apply(data):
        if data.get("unified_simulation"):
            return {}
        if not sim_allowed(data, ctx):
            raise DomainError("capability_unavailable", 409, "Ce recueil ne peut pas entrer dans l’atelier fictif.")
        matches = intake_matches(data)
        if not matches:
            raise DomainError("capability_unavailable", 409, "Aucun exercice fictif ne correspond à ce recueil.")
        package = combined_package(matches)
        seed_resources(db, ctx)
        return {
            "title": "Épisode fictif", "status": "open", "unified_simulation": True,
            "protocol_status": "simulation", "observations": {}, "results": {}, "order": None,
            "decision": None, "decision_needs_review": False, "sharing": False,
            "assessment": assessment({}, {}, package),
            "package": package, "package_ref": digest(package),
            "deadline": (utcnow() + timedelta(minutes=package["procedure"]["deadline_minutes"])).isoformat(),
        }

    return mutate(identifier, request, ctx, db, key, match, "simulate", {}, apply)


@routes.post("/episodes/{identifier}/submit")
def submit_intake(identifier: UUID, request: Request, ctx: Context, db: Database, key: WriteKey, match: Match):
    def apply(data):
        if ctx is LOCAL or not ctx.permits("episode:intake-submit") or data.get("unified_simulation"):
            raise DomainError("capability_unavailable", 409, "Transmission indisponible dans ce profil.")
        return {"status": "submitted", "submitted_at": now_iso()} if data["status"] == "draft" else {}

    return mutate(identifier, request, ctx, db, key, match, "submit", {}, apply)


@routes.post("/episodes/{identifier}/review/{action}")
def review_intake(identifier: UUID, action: Literal["receive", "claim"], request: Request,
                  ctx: Context, db: Database, key: WriteKey, match: Match):
    def apply(data):
        if action == "receive" and data["status"] == "submitted":
            return {"status": "received", "received_at": now_iso(), "reviewer": ctx.principal_id}
        if action == "claim" and data["status"] == "received" and data["reviewer"] == ctx.principal_id:
            return {"status": "claimed", "claimed_at": now_iso()}
        raise conflict("Cette transition ne correspond pas à l’état du dossier.")

    return mutate(identifier, request, ctx, db, key, match, action, {}, apply, review=True)


def timeline_events(before: dict, after: dict) -> list[dict]:
    events = []
    if not before:
        events.append({"kind": "intake_created"})
    elif any(before.get(field) != after.get(field) for field in ("motifs", "unspecified")):
        events.append({"kind": "motifs_updated"})
    if before.get("reported_symptoms", []) != after.get("reported_symptoms", []):
        events.append({"kind": "symptoms_updated"})

    if not after.get("unified_simulation"):
        if before and before["status"] != after["status"]:
            events.append({"kind": "handoff_changed", "value": after["status"]})
        return events

    if not before.get("unified_simulation"):
        events.append({"kind": "simulation_started"})
    if before.get("observations", {}) != after.get("observations", {}):
        events.append({"kind": "answer_recorded"})

    old_order, order = before.get("order"), after.get("order")
    if order and order != old_order:
        kind = {"queued": "order_requested", "accepted": "task_accepted",
                "completed": "task_completed"}.get(order.get("task_status"))
        if kind:
            events.append({"kind": kind, "label": order["label"]})
    old_reports, reports = before.get("reported_orders", {}), after.get("reported_orders", {})
    for identifier, result in reports.items():
        if old_reports.get(identifier) == result:
            continue
        events.append({"kind": "result_corrected" if result["result_version"] > 1 else "result_received",
                       "label": result["label"], "value": result["value"]})
        if after.get("decision_needs_review"):
            events.append({"kind": "decision_review_required"})
    if old_order and not order and old_order["id"] not in reports:
        events.append({"kind": "order_cancelled", "label": old_order["label"]})
    if after.get("decision") and after["decision"] != before.get("decision"):
        events.append({"kind": "decision_signed"})
    return events


@routes.get("/episodes/{identifier}/casefile")
def casefile(identifier: UUID, request: Request, ctx: Context, db: Database,
             revision: Annotated[int | None, Query(ge=1)] = None, version: Literal["1", "2"] | None = None):
    require(ctx, "read")
    require(ctx, "export")
    row = scoped_row(db, ctx, identifier)
    revision = row.revision if revision is None else revision
    snapshots = db.scalars(select(EntityRevision).where(EntityRevision.tenant_id == ctx.tenant_id,
        EntityRevision.kind == KIND, EntityRevision.entity_id == row.id, EntityRevision.revision <= revision,
    ).order_by(EntityRevision.revision)).all()
    if not snapshots or snapshots[-1].revision != revision:
        raise DomainError("not_found", 404, "Révision introuvable.")
    data = snapshots[-1].data
    has_reports = any(item.data.get("reported_symptoms") for item in snapshots)
    version = version or ("2" if row.data.get("unified_simulation") or has_reports else "1")
    if version == "1" and (has_reports or data.get("unified_simulation")):
        raise conflict("Cette révision requiert le profil de dossier 2.0.")
    chronology = []
    active = {}
    previous_handoff = None
    previous_state = {}
    for snapshot in snapshots:
        state = snapshot.data
        selected = {item["id"]: item for item in state["motifs"]}
        if state["unspecified"]:
            selected[None] = {"id": None, "label": "Motif non précisé"}
        added = [code for code in selected if code not in active]
        removed = [code for code in active if code not in selected]
        for code in added:
            item = selected[code]
            active[code] = {**item, "kind": "unspecified" if code is None else "reported_motif",
                "catalog_version": item.get("catalog_version", state["catalog_version"]),
                "recorded_at": state["updated_at"], "from_revision": snapshot.revision,
                "source": "intake_report", "reporter_role": "intake_author"}
        for code in removed:
            del active[code]
        handoff = state["status"] if not state.get("unified_simulation") else "draft"
        chronology.append({"revision": snapshot.revision, "recorded_at": state["updated_at"],
                           "motifs_added": added, "motifs_removed": removed,
                           "handoff_status": handoff, "handoff_changed": handoff != previous_handoff,
                           **({"events": timeline_events(previous_state, state)} if version == "2" else {})})
        previous_handoff = handoff
        previous_state = state
    payload = {
        "format": "medikristal.episode-de-soins/2.0", "visibility": "restricted",
        "recipe": "dossier-medical", "primary_arketype": "ARK-19", "supporting_arketypes": ["ARK-11", "ARK-08"],
        "episode": {"id": row.id, "revision": revision, "catalog_version": data["catalog_version"]},
        "observations": list(active.values()), "timeline": chronology,
        "handoff": {"status": "draft" if data.get("unified_simulation") else data["status"],
                    **{key: data.get(key) for key in ("submitted_at", "received_at", "claimed_at")}},
        "workflow": {
            "status": data["status"] if data.get("unified_simulation") else "not_assessed",
            "mode": "synthetic" if data.get("unified_simulation") else None,
            "protocol_ref": data.get("package_ref"), "answers": data.get("observations", {}),
            "answer_sources": data.get("observation_sources", {}),
            "current_order": data.get("order"), "results": list(data.get("reported_orders", {}).values()),
            "assessment": data.get("assessment"), "decision": data.get("decision"),
            "review_required": bool(data.get("decision_needs_review")),
        },
    }
    if version == "2" and has_reports:
        payload["reported_symptoms"] = data.get("reported_symptoms", [])
    if version == "1":
        payload["format"] = "medikristal.episode-de-soins/1.0"
        payload["representation"] = "private_projection"
        payload["assessment"] = {"status": "not_assessed", "protocol_ref": None,
                                 "hypotheses": [], "results": [], "decision": None}
        del payload["workflow"]
    hash_value = digest(payload)
    stamp(db, ctx, request, "casefile.read", row.id)
    db.commit()
    return ORJSONResponse({**payload, "digest": hash_value}, headers={"ETag": f'"{hash_value}"'})


@pages.get("/symptom-board.js")
def symptom_board():
    return FileResponse(settings.frontend_dir / "symptom-board.js", media_type="application/javascript")


@pages.get("/symptom-board.css")
def symptom_css():
    return FileResponse(settings.frontend_dir / "symptom-board.css", media_type="text/css")


@pages.get("/intake.js")
def script():
    return FileResponse(settings.frontend_dir / "intake.js", media_type="application/javascript")
