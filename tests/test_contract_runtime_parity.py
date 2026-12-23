from __future__ import annotations

from fastapi import APIRouter, FastAPI, routing

from klinik.app import app
from klinik.contracts import openapi_schema


def _contract_routes() -> set[tuple[str, str]]:
    routes: set[tuple[str, str]] = set()
    for path, item in openapi_schema()["paths"].items():
        for method in item:
            if method.lower() in {"get", "post", "put", "patch", "delete"}:
                routes.add((method.upper(), "/api/v1" + path))
    return routes


def _effective_routes(routes):
    contexts = getattr(routing, "iter_route_contexts", None)
    if callable(contexts):
        yield from contexts(routes)
        return
    for route in routes:
        expand = getattr(route, "effective_route_contexts", None)
        if callable(expand):
            yield from expand()
        else:
            yield route


def _runtime_routes(application: FastAPI = app) -> set[tuple[str, str]]:
    # The application serves its checked-in schema, so deriving this set from
    # app.openapi() would compare the contract to itself. Read effective routes.
    routes: set[tuple[str, str]] = set()
    for route in _effective_routes(application.routes):
        path = getattr(route, "path", None)
        if not isinstance(path, str):
            raise AssertionError(f"Unresolved route in parity check: {type(route).__name__}")
        if path != "/api/v1" and not path.startswith("/api/v1/"):
            continue
        for method in route.methods or set():
            if method in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
                routes.add((method, path))
    return routes


def test_runtime_route_set_matches_contract_exactly():
    actual = _runtime_routes()
    assert actual == _contract_routes()
    assert len(actual) == 80


def test_nested_inclusions_use_the_effective_path_even_for_hidden_operations():
    probe = FastAPI()
    inner = APIRouter()
    outer = APIRouter()

    @inner.get("/items/{item_id}", include_in_schema=False)
    def read_item(item_id: str):
        return item_id

    outer.include_router(inner, prefix="/left")
    outer.include_router(inner, prefix="/right")
    probe.include_router(outer, prefix="/api/v1")
    probe.include_router(outer, prefix="/api/v10")
    assert _runtime_routes(probe) == {
        ("GET", "/api/v1/left/items/{item_id}"),
        ("GET", "/api/v1/right/items/{item_id}"),
    }

    @probe.post("/api/v1/extra")
    def extra():
        return None

    assert ("POST", "/api/v1/extra") in _runtime_routes(probe)


def test_served_openapi_is_checked_in_contract(client):
    assert client.get("/openapi.json").json() == openapi_schema()


def test_domain_errors_use_problem_json_and_correlation_id(client, all_headers):
    response = client.get("/api/v1/cases/00000000-0000-4000-8000-000000000404", headers=all_headers)
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.headers.get("x-correlation-id")
    body = response.json()
    assert body["status"] == 404 and body["code"] == "not_found"
    assert body["correlation_id"] == response.headers["x-correlation-id"]


def test_packaged_runtime_assets_match_repository_sources():
    from pathlib import Path
    from klinik.config import PACKAGE_ROOT

    root = Path(__file__).resolve().parents[1]
    for name in ('domain.schema.json', 'openapi.json', 'traceability.json'):
        assert (PACKAGE_ROOT / '_assets' / 'contracts' / name).read_bytes() == (root / 'contracts' / name).read_bytes()
    for source in (root / 'frontend').rglob('*'):
        if source.is_file():
            name = source.relative_to(root / 'frontend')
            assert (PACKAGE_ROOT / '_assets' / 'frontend' / name).read_bytes() == source.read_bytes(), name
