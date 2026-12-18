> **QUALIFICATION CANDIDATE (2.9.1rc1)** — [release qualification and limitations](docs/QUALIFICATION_2_9_1.md).

> **CONSOLIDATION CANDIDATE (2.9.0rc1, historical)** — [decision, integration scope, validation and retirement gates](docs/CONSOLIDATION.md). Historical reports do not qualify this merged candidate.

# Klinik

A clinical reasoning application based on cumulative hypothesis pruning. Technical baseline: MediKristal 2.4 — Constellation, renamed Klinik. **Engineering prototype, not clinically validated and not authorized for patient care.**

## Quick start

On Windows, with Docker Desktop and PowerShell 7, run `Lancer-Klinik.cmd` or `pwsh -NoProfile -ExecutionPolicy Bypass -File ./Start-Klinik.ps1`. The `klinik` Compose project is separate from legacy projects. The launcher opens `http://127.0.0.1:8005/pathology-demo` for the fictional cumulative overlay, or `/episodes` for the existing intake workflow.

- [Klinik architecture and actual delivery scope](docs/KLINIK.md)
- [Optimization: decisions, measurements and limitations](docs/KLINIK_OPTIMISATION.md)
- [Legacy Konstellation demonstration](docs/CONSTELLATION_PARCOURS.md)
- [Documentation and existing contracts](docs/README.md)
- [English localization scope](docs/LOCALIZATION.md)

## Architecture

Pathos (formerly Kristal Pathologie) is the external medical knowledge reference intended for the public Kristal collection. The installed private candidate releases, Pathos Staging 01 and Medical 02, can be read through the opt-in [Pathos integration adapter](docs/PATHOS_INTEGRATION.md). The pinned Kristal Integration Pack supplies the v11 derived read-view; candidate identities are not admitted mappings. Klinik owns private observations and reversible reasoning projections. Konstellation visualizes the fictional cumulative prototype, which still uses six fictional conditions. A separate opt-in [Pathos evidence workshop](docs/PATHOS_WORKSHOP.md) now connects the real private candidate reference to Klinik’s cumulative documentary projection and the existing Konstellation layout. The [Konstellation semantic navigation rehearsal](docs/PATHOS_KONSTELLATION.md) adds source-classification browsing, bounded family aggregates and native comparison/trace perspectives. No live clinical reasoning or public Pathos release is enabled.

```sh
# Core demonstration without a network or database
PYTHONPATH=backend python scripts/demo/pathology_overlay.py --observe a=present --observe b=present --threshold 0.01
```

The technical names `medikristal`, `MEDIKRISTAL_*`, URNs, routes and legacy API version remain stable during this transition. The documentation below describes the historical baseline and its limitations; it does not constitute validation of Klinik.

## Legacy reference

### MediKristal 2.0

The [Episodes workspace](docs/LIVRAISON_2.0.md) starts on Windows with `pwsh -NoProfile -ExecutionPolicy Bypass -File .\Start-MediKristal.ps1`. It opens the synthetic workflow at `http://127.0.0.1:8001/episodes`. The scenario includes intake, investigation comparison, simulated laboratory results and a decision awaiting signature.

### Cumulative intake and unified workflow 2.4

See the [technical delivery and Windows startup guide](docs/LIVRAISON_UNIFIEE.md).

### Possibility constellation (local extension)

The fictional workspace provides an orbital projection of the workflow, calculated from existing rules. See [scope, provenance and verification](docs/CONSTELLATION_PARCOURS.md).

## Start here

- [Developer-agent instructions](AGENTS.md)
- [Documentation index](docs/README.md) — structured project reference
- [Vision and requirements](docs/01-vision.md), [architecture](docs/02-architecture.md), [data model](docs/03-data.md)
- [Delivery plan](docs/19-delivery.md), [API contracts](docs/13-api.md), [error invariants](docs/24-errors.md), [testing criteria](docs/18-tests.md)
- [Implementation status](IMPLEMENTATION.md), [software validation](APP_VALIDATION.md), [documentation validation](VALIDATION.md)
- [Final-system medical/diagnostic boundary](docs/FINAL_SYSTEM_ENGINEERING_BOUNDARY.md) and [read-only delivery integrity verification](tools/check_delivery_integrity.py)

## Repository layout

| Path | Responsibility |
| --- | --- |
| `contracts/` | Schemas and API definitions |
| `examples/` | Synthetic JSON examples |
| `backend/` | FastAPI, persistence, migrations and worker |
| `frontend/` | Reference web interface |
| `deploy/` | Docker Compose topology |
| `tests/` | Synthetic application tests |
| `tools/` | Contract generation and documentary checks |
| `source-snapshots.json` | Source provenance |
| `manifest.json` | Delivered-file fingerprints |

## Run the reference implementation

From the repository root:

```sh
cp deploy/.env.example deploy/.env
# Set a new application secret and PostgreSQL password in deploy/.env.
cd deploy
docker compose up --build
```

The reference API and interface use `http://localhost:8000`. See [implementation notes](IMPLEMENTATION.md) for authentication setup and security/environment limits. Avoid using synthetic demonstration data to make clinical decisions.

## Source and contract authority

Requirements/decisions and the project's structured contracts are authoritative for intended software behavior; examples and visualizations are illustrative. External native formats remain owned by their respective standards. Separate semantic knowledge, probabilistic inference and resource planning rather than treating them as interchangeable.

The documented implementation can be described as engineering-software implemented; the labels `qualified_software`, `clinically_validated` and `authorized_for_use` require **additional independent evidence**.

## Verification

```sh
python tools/build_contracts.py
python tools/validate_reference.py
```

These validate selected documents, links, examples and a supported schema subset; they are not a replacement for full schema checks, application test suites or clinical validation. See [validation report](VALIDATION.md). `make validate` or `make manifest` regenerates the delivered-file manifest after configured checks.

Read the [changelog](CHANGELOG.md), [functional coverage](docs/26-coverage.md) and [acceptance scenarios](docs/33-acceptance.md) for the specification 1.1 scope, including 107 schema definitions and 80 operations.

## Satellite integration verification (October 27, 2026)

See the [compatibility review and qualification limitations](docs/Integration-Verification-2026-10-27.md). External versions and status must be verified before any deployment.
