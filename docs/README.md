> **Current decision:** [Klinik consolidation and retirement of legacy application](CONSOLIDATION.md). Older architecture pages and reports retain their historical context.

# Klinik documentation — legacy MediKristal baseline

[Current Klinik architecture and status](KLINIK.md) · [Optimization](KLINIK_OPTIMISATION.md) · [English localization scope](LOCALIZATION.md)

[Repository home](../README.md) · [Coding instructions](../AGENTS.md) · [Current Pathos integration](PATHOS_INTEGRATION.md)

The [final-system documentation](SYSTEME_FINAL.md) describes the target architecture, workflows, optimization decisions and expected evidence. The [observed status of November 27, 2026](ETAT_2026-11-27.md) explains what the snapshot can verify. The chapters below detail requirements; `contracts/` contains the delivered version's contracts. Most legacy specifications are retained in their original French; see the localization scope above.

[Unified workflow and local startup](LIVRAISON_UNIFIEE.md) covers the newer intake, fictional questions, task and results in the same record.

## Use this version

[Installation, workflow and delivered scope](LIVRAISON_2.0.md)

## Start coding

1. [AI onboarding](DEMARRAGE_IA.md) — reading order, code entry points and repository commands.
2. [Final-system backlog](BACKLOG_SYSTEME_FINAL.md) — dependencies, deliverables and evidence per ticket. Start with MK-SF-01.
3. [Selected architecture patterns](PATTERNS_ARCHITECTURE.md) — monolith boundaries, recovery and interface.
4. [Qualification profile](PROFIL_QUALIFICATION.md) — standalone scenario, concurrency, load and recovery.

This directory belongs at the root of the checkout. Paths to code, contracts and `AGENTS.md` resolve within it.

## Local references

- [Download references](TELECHARGER_SOURCES_MEDICALES.md) — location, public batch and publisher access.
- [Import and search](IMPORTER_REFERENTIELS_PUBLICS.md) — offline SQLite index and search command.
- [Windows results](ETAT_2026-11-27.md#vérification-des-référentiels-sur-le-poste-windows) — files, volumes and search evidence.

## Reading paths

- **Development AI:** AGENTS, chapters 01–04, then 19, the relevant module, 13, 18 and 24–25.
- **Architecture and integration:** 02–06, 12–14, 16–17 and 20.
- **Clinical reasoning and methods:** 04–11, 18 and 21–23.
- **Interfaces and operations:** 09, 12, 15–17 and 22.

## Foundations

- [01 — Vision and requirements](01-vision.md)
- [02 — Architecture and technical decisions](02-architecture.md)
- [03 — Data dictionary and persistence](03-data.md)

## Functional modules

- [04 — Case lifecycle and observations](04-case.md)
- [05 — Sources, terminologies and rights](05-sources.md)
- [06 — Knowledge, evidence and publications](06-knowledge.md)
- [07 — Probabilistic inference](07-inference.md)
- [08 — Protocols and investigations](08-pathways.md)
- [09 — Resources, costs and scheduling](09-resources.md)
- [10 — Treatment options](10-treatment.md)
- [11 — Scientific contributions and governance](11-contributions.md)
- [12 — Modes, providers and synchronization](12-modes.md)

## Contracts and integrations

- [13 — API, events and adapters](13-api.md)
- [14 — FHIR, Kristal and ecosystem](14-integrations.md)

## Interfaces, security and operations

- [15 — Interfaces and workflows](15-interfaces.md)
- [16 — Security, privacy and authorizations](16-security.md)
- [17 — Installation and operations](17-operations.md)

## Testing and implementation

- [18 — Qualification and tests](18-tests.md)
- [19 — Executable development plan](19-delivery.md)
- [20 — Architecture decisions and unresolved issues](20-decisions.md)

## Detailed references

- [21 — Diagnostic procedure taxonomy](21-diagnostics.md)
- [22 — End-to-end scenarios](22-scenarios.md)
- [23 — Sources and documentation provenance](23-sources.md)
- [24 — Errors and invariants](24-errors.md)
- [25 — Implementation details](25-implementation-details.md)

## Executable appendices

- [Contracts and schemas](../contracts/README.md)
- [Synthetic examples](../examples/README.md)
- [Documentation validation report](../VALIDATION.md)

## Maintain this reference

Update the relevant chapter, contracts, examples and acceptance criteria together. Record structural decisions in chapter 20. Do not claim a feature is implemented solely because it is present in these documents.

## Operational specifications v1.1

- [26 — Functional coverage and completeness rules](26-coverage.md)
- [27 — Connectors and source integration](27-connectors.md)
- [28 — Optimization policy and strategy comparison](28-optimization.md)
- [29 — Authorized workflow automation](29-automation.md)
- [30 — Additional operational contracts](30-operational-contracts.md)
- [31 — Interface contracts and visible states](31-ui-acceptance.md)
- [32 — Implementation order and technical decisions](32-build-order.md)
- [33 — Acceptance scenarios and implementation evidence](33-acceptance.md)

- [Release history](../CHANGELOG.md)
- [Structured traceability matrix](../contracts/traceability.json)

## Final-system interoperability and independent evidence

- [Engineering-only qualification boundary (FC-20 / FC-18)](FINAL_SYSTEM_ENGINEERING_BOUNDARY.md) — English owner/diagnostic agreement, without claiming clinical certification.

## Satellite repository verification

- [Contracts, versions and qualification limitations (October 27, 2026)](Integration-Verification-2026-10-27.md)
