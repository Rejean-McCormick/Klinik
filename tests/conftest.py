from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import stat
import tempfile
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# Always override database settings before importing the application. The
# discardable test schema must never target a developer's real database.
_TEST_DIR = tempfile.TemporaryDirectory(prefix="klinik-consolidation-test-")
_TEST_ROOT = Path(_TEST_DIR.name).resolve(strict=True)
_TEST_ROOT_ID = _TEST_ROOT.stat()
_DB_FILE = _TEST_ROOT / "test.sqlite"
DB_PATH = _DB_FILE.as_posix()
_TEST_URL = f"sqlite+pysqlite:///{DB_PATH}"
os.environ.update({
    "KLINIK_DATABASE_URL": _TEST_URL,
    "KLINIK_ENV": "test",
    "KLINIK_ALLOW_TEST_TOKEN": "1",
    "KLINIK_AUTH_SECRET": "x" * 64,
    "KLINIK_CONTRACT_DIR": str(ROOT / "contracts"),
    "KLINIK_FRONTEND_DIR": str(ROOT / "frontend"),
    "KLINIK_BLOB_DIR": str(Path(_TEST_DIR.name) / "blobs"),
    "KLINIK_LOCAL_EPISODE_DEMO": "0",
    "KLINIK_AUTO_CREATE_SCHEMA": "0",
    "KLINIK_PATHOS_WORKSHOP": "0",
})
for _name in ("KLINIK_PUBLIC_INDEX", "KLINIK_REFERENCE_PROJECTION",
              "KLINIK_CORPUS_BRIDGE_ROOT", "KLINIK_KRISTAL_WORKSPACE",
              "KLINIK_KRISTAL_RECEIPT_SHA256", "KLINIK_INITIAL_CONFIGURATION"):
    os.environ.pop(_name, None)


from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url
from klinik.app import app
from klinik.db import Base, engine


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
    sig = _b64(hmac.new(os.environ["KLINIK_AUTH_SECRET"].encode(), pb.encode(), hashlib.sha256).digest())
    return pb + "." + sig


def _require_disposable_target(url):
    """Fail closed if a cached import bound the engine to a different database."""
    if (url != make_url(_TEST_URL)
            or _TEST_ROOT.resolve(strict=True) != _TEST_ROOT
            or not os.path.samestat(_TEST_ROOT.stat(), _TEST_ROOT_ID)):
        raise RuntimeError("Refusing a non-temporary Klinik test database")
    try:
        target = _DB_FILE.lstat()
    except FileNotFoundError:
        return  # First setup creates the file.
    if (not stat.S_ISREG(target.st_mode) or target.st_nlink != 1
            or _DB_FILE.resolve(strict=True) != _DB_FILE):
        raise RuntimeError("Refusing a linked or non-regular Klinik test database")


@pytest.fixture
def verify_test_database():
    return _require_disposable_target


@pytest.fixture(scope="session", autouse=True)
def release_test_database():
    """Explicit Windows-safe finalization of the test-only SQLite pool."""
    _require_disposable_target(engine.url)
    yield
    engine.dispose()
    _TEST_DIR.cleanup()


@pytest.fixture(autouse=True)
def clean_db():
    _require_disposable_target(engine.url)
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
