# Klinik — English localization

- English primary application workspace, interface controls and synthetic pathology labels.
- English README, coding instructions, documentation index and core Klinik architecture and optimization documentation.
- English intake and symptom catalogs, selected legacy workflow labels and messages; machine-readable identifiers remain stable.
- Legacy French documentation, contract descriptions, some server messages and historical artifacts remain; see [localization scope](docs/LOCALIZATION.md).

# Klinik — cumulative optimization

- Compiled, immutable synthetic reference with bounded cache and SHA-256 provenance.
- Single-pass branch aggregation, complete rule validation and separate reference errors.
- Primary demonstration workspace, stable positions, session history, filters and error recovery.
- 111 Python tests and 218 documentation checks; browser not qualified. See [report](docs/KLINIK_OPTIMISATION.md).

# Klinik — rename and cumulative prototype

- Klinik branding and dedicated launcher; historical identifier compatibility.
- Fictional pruning core and visualization workspace. See [docs/KLINIK.md](docs/KLINIK.md).

# History

## 2.4.0

- Cumulative intake by body area and general symptoms, selection shortcut and editing without removal.
- Perceived intensity from 1 to 4, retained per symptom in the private record.
- Two combinable fictional scenarios, shared question and conditional details.
- Local Playwright report with screenshots. Isolated installation by default on port 8005.

## 2.0.0 — Episode workflow

- Local record and deterministic synthetic engine, with prioritization and branching plans.
- Simulated laboratory, versioned results, correction, reassessment and signed decision in the episode record.
- Consented analytical projection, read-only local references and Windows launcher.
- Episode API under `/api/v2`. The v1 surface retains its contracts.

## Documentation 1.1 — Contracts 0.2.0

- Eight chapters added: coverage, connectors, optimization, automation, operational contracts, interfaces, implementation and acceptance.
- 32 requirements linked to their contracts, objects, interfaces, events, batches and acceptance scenarios.
- Expanded to 107 schema definitions and 80 API operations; 12 synthetic examples.
- Revisable catalogs, durable workflows, atomic result intake, care plans and follow-up.
- Clarified economic choices: conditional strategies, clinical constraints, unknown costs and absent models.
- LOINC/HPO/RxNorm formats and FHIR exchange documented with official sources; no real import qualification claimed.
- Clarified completeness, documentation tests and implementation order.

The API contract remains under `/api/v1`; version 0.2.0 denotes the development contract. `Capabilities.api_version` changes to 0.2.0. Existing schemas remain unchanged except for this constant; new definitions and routes are additive. Consumers must regenerate their types and review permissions. The 0.1.0 synthetic artifact examples retain their own version.

## Documentation 1.0 — Contracts 0.1.0

First modular reference: 25 chapters, 24 requirements, 80 definitions, 47 operations and 8 examples. No clinical software implemented in that directory.

## Reference implementation 0.2.0 — 2026-09-22

- FastAPI runtime aligned with the 80 contract operations.
- Append-only revision history, case grants, atomic booking claims and deduplicated inbox/outbox.
- Quarantined local CSV import, versioned synthetic releases, revocation with impact analysis and provider/budget policies.
- Web interface corrected to use real artifact digests instead of placeholder references.
- Alembic migration made replayable in SQLite batch mode for the test harness.
- Application suite expanded to 73 tests with measured overall coverage of 91%; external Kristal/FHIR integrations remain explicitly unconfigured.
- Worker hardened through transactional inbox claims, exact result replay, case grants, booking claims and Problem JSON HTTP errors.
- Compose without a hardcoded PostgreSQL password and Docker application processes running as a non-root user.
