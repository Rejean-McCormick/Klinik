# Klinik — Architecture and scope

**Optimization revision:** see [KLINIK_OPTIMISATION.md](KLINIK_OPTIMISATION.md) for the compiled core, primary workspace and updated validation results (111 tests). The figures at the end of this page describe the earlier delivery.

## Decisions

- **Pathos** (formerly Kristal Pathologie) is an external Kristal intended for the public collection, not a Klinik subproject. Private Staging 01 and Medical 02 releases are available separately. Their opt-in [read-only integration](PATHOS_INTEGRATION.md) is not canonical admission, rights clearance or clinical qualification.
- **Klinik** is the clinical application. It owns private observations and revisions, and consumes the public reference read-only. Projections are recalculated from the active snapshot without modifying the public Kristal.
- **Konstellation** is the visual engine. `frontend/konstellation-layout.mjs` preserves the original orbital layout code, with provenance and licensing limitations documented in [CONSTELLATION_PARCOURS.md](CONSTELLATION_PARCOURS.md).
- The historical identifiers `medikristal`, `MEDIKRISTAL_*` variables, URNs, contract identifiers and version 2.4.0 are preserved; this is not a database or contract migration. The new Compose launcher uses a separate `klinik` project; legacy volumes are not migrated automatically.

## Implemented in this repository

| File | Purpose |
|---|---|
| `backend/medikristal/pathology_overlay.py` | Pure cumulative projection without reference mutation |
| `examples/pathology-synthetic.json` | Source of six fictional conditions, observation groups, rules and provenance |
| `frontend/pathology-demo.*` | Konstellation visualization workspace with threshold and unknown states |
| `backend/medikristal/app.py` | Demonstration routes disabled outside explicit local mode |
| `scripts/demo/pathology_overlay.py` | Database-free CLI demonstration |
| `tests/test_pathology_overlay.py` | Core and HTTP boundary tests |

The workspace is available at `/pathology-demo` when `MEDIKRISTAL_LOCAL_EPISODE_DEMO=1` in development/test environments. It has no identity form, patient writes or access to clinical records. Legacy episode workflows and cumulative intake remain available.

## Pruning semantics

1. Formal exclusion: an explicit rule per condition and active observation. A branch is formally excluded if all its members in the package are formally excluded. No exclusion propagates automatically merely because of taxonomic ancestry.
2. Statistical inference: prior odds multiplied by declared likelihood ratios. Ratios are strictly positive; an estimated zero is never a logical exclusion. Probabilities are marginal per condition; multiple conditions can coexist.
3. If a rule, prior or dependency model is missing, the probability remains unquantified. Correlated observations are not multiplied. Unknown and not assessed are not negative.
4. The threshold is a display filter, never a change to the probability. Critical and unquantifiable hypotheses remain visible. Any correction replays the calculation from the reference and active snapshot.
5. The output ranks quantifiable hypotheses without declaring a clinical diagnosis. Unknowns and exclusions retain their trace.

The synthetic model assumes conditional independence of declared groups. It has no joint model, calibration interval, population distribution, open-world coverage or real medical rules. Displayed probabilities are entirely invented for fixtures and concern no real disease.

## Target scope not implemented

- Host-level integration with a published, admitted Pathos release: rights, approved identity mappings, coverage, authorization and clinical qualification. The private candidate-evidence adapter is connected to the development-only [Pathos evidence workshop](PATHOS_WORKSHOP.md); clinical diagnostic routes remain unchanged.
- Persistent patient overlay connected to versioned domain observations, with audit and correction; do not confuse the isolated prototype with this integration.
- Validated contextual exclusion rules, population-specific prevalence, test performance, joint models and calibration, comorbidity tracking and coverage-gap risks.
- Workflow for selecting discriminating information, validated clinical thresholds, preliminary diagnosis with abstention and surveillance of serious conditions.
- Clinical, security and regulatory qualification and complete deployment testing before real use.

## Dependencies and delivery

The source lockfile was absent from the earlier snapshot. `backend/requirements.lock` is reconstructed from the eight direct dependencies of the supplied SBOM, using Pydantic 2.13.5 (the version available for testing) instead of 2.13.4. Psycopg[binary] 3.3.6 comes from the historical SBOM and is not installed in the test environment. This is not a complete transitive lockfile or evidence of package availability. Local tests use Python 3.13.5, SQLite and installed dependencies; Docker, PostgreSQL, Python 3.12 and browser rendering still require qualification. Historical MediKristal reports do not establish qualification of this delivery.

## Local results of this delivery

- Full Python suite: 105 tests passed, SQLite, Python 3.13.5.
- Documentation validation: 218 checks passed, 0 failures.
- Python compilation and JavaScript syntax checks (workspace, episodes, Konstellation engine) passed.
- CLI demonstration: 2 formal exclusions, 2 below threshold, 1 unquantified and 1 retained (6 fictional conditions).
- Source/SBOM verification only, without browser, Docker or PostgreSQL qualification.
