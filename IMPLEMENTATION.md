# MediKristal reference implementation

## Status

This repository contains an **engineering reference software implementation** of the MediKristal 0.2.0 contract. It is designed to execute the repository's synthetic scenarios and serve as a foundation for real integrations.

It is **not a clinically validated database**, is not an authorized medical device and must not be used to generate real clinical recommendations. The calculations provided use only the `urn:medikristal:synthetic` namespace and `engineering` intended_use.

## Implemented scope

- FastAPI under `/api/v1`, with all **80 method/route pairs from the OpenAPI contract** mounted in the runtime.
- OpenAPI contract delivered through `contracts/openapi.json` as the source of authority.
- HMAC bearer authentication, per-operation permissions, case grants and tenant isolation.
- Revisions, append-only history, `ETag`, `If-Match` guard, persistent idempotency and conflicting-request detection.
- Cases, observations, corrections, evaluations, proposals, plans and guarded orders.
- Reproducible synthetic inference engine and strict score/probability distinction.
- Resources, costs, availability, atomic capacity claims, bookings and conditional cost computation.
- Sources, artifacts, releases, activation/revocation, synthetic models, protocols and optimization policies.
- Contributions, workflows, results, follow-ups and care plans.
- Provider and tenant budgets with reservation/reconciliation and transactional locking on databases supporting `FOR UPDATE`.
- Transactional outbox, deduplicated inbox and idempotent recovery worker.
- PostgreSQL and Alembic for reference deployment.
- Lightweight accessible web interface covering patient, professional, administration, scientific and operations surfaces.
- Quarantined local CSV import with immutable digest/version; preview/confirmation CLI validates a diff but does not implicitly publish the active catalog.
- Docker Compose for PostgreSQL, migrations, API and worker.

## Intentional limitations

The source documents prohibit inventing absent external contracts or content. Accordingly:

- Native Kristal/FHIR/partner profiles not provided are represented by adapter ports and expose `capability_unavailable` until a real contract is connected.
- The source import API does not simulate a binary upload with unspecified transport; documented local processing is available through `scripts/import_local_catalog.py`.
- No dosage, prescription, prevalence or real clinical knowledge is fabricated.
- No contribution or release is automatically promoted.
- No external success is simulated when a provider is unavailable.

## Docker startup

From the root:

```sh
cp deploy/.env.example deploy/.env
# Change MEDIKRISTAL_AUTH_SECRET and MEDIKRISTAL_DB_PASSWORD in deploy/.env.
cd deploy
docker compose up --build
```

The interface and API are then exposed at `http://localhost:8000`. FastAPI developer documentation is available at `/developer/docs`; the returned schema remains `contracts/openapi.json`.

## Local startup

With PostgreSQL available:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.lock
export MEDIKRISTAL_DATABASE_URL='postgresql+psycopg://medikristal:motdepasse@localhost:5432/medikristal'
export MEDIKRISTAL_AUTH_SECRET='une-cle-secrete-de-developpement-longue-de-plus-de-32-caracteres'
cd backend
alembic upgrade head
cd ..
PYTHONPATH=backend uvicorn medikristal.app:app --host 127.0.0.1 --port 8000
```

Create an explicit development token:

```sh
MEDIKRISTAL_AUTH_SECRET="$MEDIKRISTAL_AUTH_SECRET" \
PYTHONPATH=backend python -m medikristal.token_cli \
  --tenant 00000000-0000-4000-8000-000000000001 \
  --principal dev \
  --permission '*'
```

The special test token `test-all` is accepted only if `MEDIKRISTAL_ALLOW_TEST_TOKEN=1`; it is never enabled by the Docker production configuration.

## Tests and validation

```sh
make test
make validate
```

Measurements updated on the November 9, 2026 snapshot (synthetic software evidence only):

- application tests: **73/73 passed**;
- repository documentation/contract checks: **208/208 passed** (local rerun on November 9, 2026);
- routing parity verified: **80/80 contract operations present, 0 missing contract routes**.

Tests use SQLite solely as an isolated and fast harness. Reference deployment storage remains PostgreSQL.

## Added structure

| Path | Role |
| --- | --- |
| `backend/medikristal/` | API, domain, persistence, auth, synthetic engine, worker |
| `backend/alembic/` | PostgreSQL migrations |
| `frontend/` | Web interface without a build chain |
| `deploy/` | Docker Compose |
| `scripts/import_local_catalog.py` | Two-phase local import |
| `tests/` | Software acceptance tests |
| `IMPLEMENTATION.md` | Implementation status, execution and limitations |
