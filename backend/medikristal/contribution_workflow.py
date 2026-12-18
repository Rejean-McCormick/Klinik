"""The existing Contribution workflow, with durable exact review receipts."""
from .contracts import validate
from .errors import DomainError
from .store import create_entity,emit_event,enforce_match,get_row,update_row,audit
from .util import digest


def submit(db,ctx,body,correlation,entity_id=None):
    validate("ContributionInput",body)
    item=create_entity(db,ctx,"Contribution",{**body,"status":"submitted"},status="submitted",entity_id=entity_id)
    emit_event(db,ctx,"contribution.updated","Contribution",item["id"],item["revision"],correlation,{"status":"submitted"})
    return item


def review(db,ctx,contribution_id,body,if_match,correlation):
    validate("ReviewDecision",body)
    row=get_row(db,ctx,"Contribution",contribution_id,for_update=True)
    enforce_match(row,if_match)
    if row.data["status"] not in {"submitted","screening","under_review","changes_requested"}:
        raise DomainError("workflow_transition_forbidden",409,"Contribution non révisable dans cet état.")
    packet_ref=row.data["proposed_artifact_ref"]
    # A reference-review packet is bound to the selected immutable artifact.
    # Even an accepted review is not an identity approval or clinical admission.
    if row.data["target_ref"]["id"]=="medikristal:reference-projection":
        from .reference_review import read_packet
        read_packet(db,ctx,row)
        if packet_ref not in body["evidence_refs"]:
            raise DomainError("invalid_request",422,"La décision doit référencer l'empreinte exacte du candidat.")
    current_revision=row.revision
    status={"accept":"accepted","reject":"rejected","request_changes":"changes_requested"}[body["verdict"]]
    item=update_row(row,status=status)
    receipt=create_entity(db,ctx,"ContributionReview",{
        "contribution_id":row.id,"input_revision":current_revision,"result_revision":item["revision"],
        "proposed_artifact_ref":packet_ref,"decision":body,"decision_digest":digest(body),
        "reviewer":ctx.principal_id,"status":"immutable","effect":"local_contribution_review_only",
        "clinical_admission":False},parent_id=row.id,status="immutable")
    audit(db,ctx,"contribution.reviewed",correlation,target_kind="Contribution",target_id=row.id,
          detail={"review_id":receipt["id"],"decision_digest":receipt["decision_digest"],"verdict":body["verdict"]})
    emit_event(db,ctx,"contribution.updated","Contribution",row.id,item["revision"],correlation,{"status":status})
    return item
