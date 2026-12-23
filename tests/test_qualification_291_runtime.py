"""Persistence and API boundary cases, to run with the locked Windows runtime."""
from datetime import datetime, timezone, timedelta
import pytest
from klinik import api, importers, synthetic
from klinik.config import load_settings
from klinik.db import ConfigurationState, Entity, SessionLocal
from klinik.errors import DomainError
from klinik.provider_budget import reserve_provider_budget, reconcile_provider_budget
from klinik.security import AuthContext
from klinik.store import create_entity, get_configuration
from klinik.worker import expire_holds_once


def test_invalid_csv_encoding_schema_and_required_fields():
    for raw in (b"\xff", b"x,y\n1,2", b"site_external_id\nfixture"):
        parsed = importers.parse_local_catalog_csv(raw)
        assert parsed.status == "quarantined" and not parsed.rows
    header = ",".join(importers.CAPABILITY_COLUMNS)
    for row in ("site,urn:fixture,,1,resource,1,1", "site,urn:fixture,code,1,resource,0,1",
                "site,urn:fixture,code,1,resource,x,1"):
        parsed = importers.parse_local_catalog_csv((header+"\n"+row).encode())
        assert parsed.status == "quarantined"
        assert parsed.raw_records[0]["line"] == 2 and not parsed.rows


def test_price_rows_preserve_raw_and_validate_units_and_dates():
    header = ",".join(importers.PRICE_COLUMNS)
    good = ["cap","0","cad","tariff","facility","2026-01-01T00:00:00Z","2026-01-02T00:00:00Z"]
    for column, value in ((1,"-1"),(2,"99X"),(3,"fake"),(4,""),(5,"no-date"),(5,"2026-01-01T00:00:00"),(6,"2025-01-01T00:00:00Z")):
        row=good.copy(); row[column]=value
        parsed=importers.parse_local_catalog_csv((header+"\n"+",".join(row)).encode())
        assert parsed.status == "quarantined" and not parsed.rows
        assert parsed.raw_records[0]["fields"][importers.PRICE_COLUMNS[column]] == value
    parsed=importers.parse_local_catalog_csv((header+",note\n"+",".join(good)+",fixture").encode())
    assert parsed.status == "completed" and parsed.rows[0]["currency"] == "CAD"
    assert parsed.raw_records[0]["fields"]["note"] == "fixture"
    assert parsed.extra_columns == ["note"]


def test_api_rejects_invalid_and_timezone_free_timestamps():
    for value in ("invalid", "2026-01-01T00:00:00"):
        with pytest.raises(DomainError) as exc:
            api._ts(value)
        assert exc.value.code == "invalid_request"
    assert api._ts("2026-01-01T01:00:00+01:00") == datetime(2026,1,1,tzinfo=timezone.utc)


def test_api_distinguishes_missing_artifact_from_changed_digest():
    ref = synthetic.models()[0]
    assert api._require_known_ref(ref, [ref], "fixture") == ref
    for changed, code in (({**ref, "digest":"sha256:"+"0"*64}, "artifact_integrity_failed"),
                          ({**ref, "id":"unknown"}, "not_found")):
        with pytest.raises(DomainError) as exc:
            api._require_known_ref(changed,[ref],"fixture")
        assert exc.value.code == code
    for changed, code in (({**synthetic.AUTH_POLICY,"digest":"sha256:"+"0"*64},"artifact_integrity_failed"),
                          ({**synthetic.AUTH_POLICY,"id":"unknown"},"release_not_admitted")):
        with pytest.raises(DomainError) as exc:
            api._require_engineering_policy(changed)
        assert exc.value.code == code


def _budget_context():
    ctx=AuthContext("00000000-0000-4000-8000-000000000001","fixture",frozenset({"*"}))
    def ts(days): return (datetime.now(timezone.utc)+timedelta(days=days)).isoformat()
    with SessionLocal() as db:
        cfg,_=get_configuration(db,ctx,load_settings().configuration_default)
        cfg.update(mode="online_extended",network_scope="internet",paid_budget_minor=100,
                   provider_allowlist=["fixture"],currency="CAD")
        db.get(ConfigurationState,ctx.tenant_id).data=cfg
        create_entity(db,ctx,"ProviderPolicy",{"provider_id":"fixture","enabled":True,
            "allowed_modes":["online_extended"],"budget_minor":100,"currency":"CAD",
            "period_start":ts(-1),"period_end":ts(1),"allows_patient_data":False,
            "allowed_purposes":["terminology_lookup"],"fallback_capability":None},foreign_key="fixture")
        db.commit()
    return ctx


def test_budget_unknown_outcome_retains_reservation_and_limits_reconciliation():
    ctx=_budget_context()
    with SessionLocal() as db:
        cfg=load_settings().configuration_default
        assert reserve_provider_budget(db,ctx,"fixture",80,cfg)["_reserved_minor"] == 80
        db.flush()
        assert reconcile_provider_budget(db,ctx,"fixture",80,"unknown")["_reserved_minor"] == 80
        assert reconcile_provider_budget(db,ctx,"fixture",50,"spent")["_spent_minor"] == 50
        assert reconcile_provider_budget(db,ctx,"fixture",30,"released")["_reserved_minor"] == 0
        for amount,outcome,code in ((-1,"spent","invalid_request"),(1,"spent","provider_outcome_unknown"),
                                    (0,"invented","invalid_request")):
            with pytest.raises(DomainError) as exc:
                reconcile_provider_budget(db,ctx,"fixture",amount,outcome)
            assert exc.value.code == code
        db.commit()


def test_budget_refuses_unconfigured_and_negative_requests():
    ctx=_budget_context()
    with SessionLocal() as db:
        cfg=load_settings().configuration_default
        for provider,amount,code in (("fixture",-1,"invalid_request"),("absent",10,"capability_unavailable")):
            with pytest.raises(DomainError) as exc:
                reserve_provider_budget(db,ctx,provider,amount,cfg)
            assert exc.value.code == code
        with pytest.raises(DomainError) as exc:
            reconcile_provider_budget(db,ctx,"absent",0,"unknown")
        assert exc.value.code == "capability_unavailable"


def test_worker_preserves_ambiguous_or_unparseable_hold_deadlines():
    ctx=AuthContext("00000000-0000-4000-8000-000000000001","fixture",frozenset({"*"}))
    with SessionLocal() as db:
        records=[]
        for deadline,state in ((None,"held"),("unparseable","held"),
                               ((datetime.now(timezone.utc)+timedelta(days=1)).isoformat(),"held"),
                               ("2000-01-01T00:00:00Z","reconciling")):
            item=create_entity(db,ctx,"Booking",{"hold_expires_at":deadline,"status":state},status=state)
            records.append((item["id"],state))
        db.commit()
    assert expire_holds_once()==0
    with SessionLocal() as db:
        assert all(db.get(Entity,key).status == state for key,state in records)


def test_reset_rejects_a_different_database_or_connection_options(verify_test_database, tmp_path):
    from klinik.db import engine

    verify_test_database(engine.url)
    for other in (
        engine.url.set(database=(tmp_path / "other.sqlite").as_posix()),
        engine.url.set(drivername="postgresql"),
        engine.url.set(query={"uri": "true"}),
    ):
        with pytest.raises(RuntimeError, match="non-temporary"):
            verify_test_database(other)
    assert not (tmp_path / "other.sqlite").exists()
