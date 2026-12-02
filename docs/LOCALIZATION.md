# English localization scope

This is a partial English localization of Klinik-Optimise, not a complete translation of every historical source. It preserves the original specification and safety boundaries. The application remains an engineering prototype, not clinically validated or authorized for patient care.

## Translated in this revision

- `README.md`, `AGENTS.md`, `CHANGELOG.md`, `IMPLEMENTATION.md`, `contracts/README.md`, `examples/README.md`, `docs/README.md`, `docs/KLINIK.md`, `docs/KLINIK_OPTIMISATION.md`, `docs/CONSTELLATION_PARCOURS.md`.
- Primary pathology overlay workspace and its fictional condition labels.
- Main HTML surfaces, selected interface messages, legacy intake/symptom catalog labels and selected episode scenario labels.
- The packaged copies of frontend assets were synchronized from the repository sources.

## Preserved or not fully translated

- The 33 numbered legacy MediKristal specification chapters, historical release documents, integration and qualification reports, generated contract descriptions and traceability descriptions. They are kept in place to preserve their meaning and links, rather than replaced with summaries.
- Some legacy dynamic messages, scenario metadata, scripts, comments, examples and previously stored display strings may remain French.
- The official public Kristal name and slug (`Kristal Pathologie`, `pathologie`), historical package names, URLs, URNs, schema identifiers and data keys are preserved. The original Konstellation layout module is unchanged.
- No clinical rules, probability weights, diagnostic thresholds, migrations or storage contracts are intentionally changed. Display-label changes alter the bytes and digests of synthetic reference packages; stored historical snapshots are not migrated.

## Verification

The full existing Python test suite passed locally (111 tests). Two assertions for translated presentation labels were updated. The synthetic engine remains isolated from real clinical data. Browser rendering, Docker and PostgreSQL are not requalified in this localization.
