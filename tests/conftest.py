from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# Always override database settings before importing the application. The
# discardable test schema must never target a developer's real database.
_TEST_DIR = tempfile.TemporaryDirectory(prefix="klinik-consolidation-test-")
DB_PATH = (Path(_TEST_DIR.name) / "test.sqlite").as_posix()
os.environ.update({
    "MEDIKRISTAL_DATABASE_URL": f"sqlite+pysqlite:///{DB_PATH}",
    "MEDIKRISTAL_ENV": "test",
    "MEDIKRISTAL_ALLOW_TEST_TOKEN": "1",
    "MEDIKRISTAL_AUTH_SECRET": "x" * 64,
    "MEDIKRISTAL_CONTRACT_DIR": str(ROOT / "contracts"),
    "MEDIKRISTAL_FRONTEND_DIR": str(ROOT / "frontend"),
    "MEDIKRISTAL_BLOB_DIR": str(Path(_TEST_DIR.name) / "blobs"),
    "MEDIKRISTAL_LOCAL_EPISODE_DEMO": "0",
    "MEDIKRISTAL_AUTO_CREATE_SCHEMA": "0",
    "KLINIK_PATHOS_WORKSHOP": "0",
})
for _name in ("MEDIKRISTAL_PUBLIC_INDEX", "MEDIKRISTAL_REFERENCE_PROJECTION",
              "MEDIKRISTAL_CORPUS_BRIDGE_ROOT", "MEDIKRISTAL_KRISTAL_WORKSPACE",
              "MEDIKRISTAL_KRISTAL_RECEIPT_SHA256", "MEDIKRISTAL_INITIAL_CONFIGURATION"):
    os.environ.pop(_name, None)


from fastapi.testclient import TestClient
from medikristal.app import app
from medikristal.db import Base, engine


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode().rstrip("=")


def signed_token(tenant_id: str, principal_id: str, permissions: list[str], case_grants: list[str] | None = None) -> str:
    payload = {
        "tenant_id": tenant_id,
        "principal_id": principal_id,
        "permissions": permissions,
        "case_grants": case_grants or [],
        "exp": int(time.time()) + 3600,
    }
    pb = _b64(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
    sig = _b64(hmac.new(os.environ["MEDIKRISTAL_AUTH_SECRET"].encode(), pb.encode(), hashlib.sha256).digest())
    return pb + "." + sig


@pytest.fixture(scope="session", autouse=True)
def release_test_database():
    """Explicit Windows-safe finalization of the test-only SQLite pool."""
    yield
    engine.dispose()
    _TEST_DIR.cleanup()


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def all_headers():
    return {"Authorization": "Bearer test-all"}


@pytest.fixture
def tenant_one():
    return "00000000-0000-4000-8000-000000000001"


@pytest.fixture
def tenant_two():
    return "00000000-0000-4000-8000-000000000099"
