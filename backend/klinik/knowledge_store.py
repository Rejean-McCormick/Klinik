"""Persist and verify the exact engineering content bound to a release."""
from sqlalchemy import select

from . import knowledge
from .db import Entity
from .errors import DomainError
from .store import create_entity


def persist_content(db, ctx, row, content):
    create_entity(db, ctx, "KnowledgeArtifact", {"content": content},
                  parent_id=row.id, envelope=False, status="immutable",
                  foreign_key=knowledge.file_descriptor(content)["sha256"])


def read_content(db, ctx, row):
    files = row.data.get("files")
    if not files:
        raise DomainError("capability_unavailable", 409, "Release historique sans contenu figé; reconstruire une release.")
    artifacts = db.scalars(select(Entity).where(
        Entity.tenant_id == ctx.tenant_id, Entity.kind == "KnowledgeArtifact",
        Entity.parent_id == row.id, Entity.status == "immutable")).all()
    if len(artifacts) != 1:
        raise DomainError("artifact_integrity_failed", 409, "Contenu de release absent ou ambigu.")
    content = artifacts[0].data.get("content")
    if not isinstance(content, dict) or files != [knowledge.file_descriptor(content)]:
        raise DomainError("artifact_integrity_failed", 409, "Empreinte du contenu de release non conforme.")
    if {(m["id"],m["version"],m["digest"]) for m in row.data["model_refs"]} != {
        (m["id"],m["version"],m["digest"]) for m in content["models"]}:
        raise DomainError("artifact_integrity_failed", 409, "Modèles du manifeste incohérents.")
    if {(m["id"],m["version"],m["digest"]) for m in row.data["protocol_refs"]} != {
        (m["id"],m["version"],m["digest"]) for m in content["protocols"]}:
        raise DomainError("artifact_integrity_failed", 409, "Protocoles du manifeste incohérents.")
    return knowledge.local_exchange(content)["content"]
