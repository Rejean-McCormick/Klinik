# Pathos integration — current engineering boundary

**Status (2026-12-03):** local, opt-in candidate-evidence adapter and [engineering workshop](PATHOS_WORKSHOP.md); not a clinical system, public release, or canonical admission. This document supersedes incompatible statements about the current Pathos integration status in earlier Klinik documentation, without rewriting historical evidence or release records.

## Ownership and architecture

| Component | Responsibility |
| --- | --- |
| Pathos | Reference knowledge, sources, qualified assertions and provenance; eventual public Kristal, not yet cleared for publication |
| Klinik | Private patient/episode observations, reasoning and diagnostic review; no writes to Pathos |
| Framework v11 draft.4 | Canonical registry, graph, crosswalk, catalog contracts |
| Authoring Kit draft.4 | Owner-approved registration, catalog selection, recovery and publication |
| Integration Pack 0.3.0-alpha.1 | Pinned read-only validation and derived presentation, not semantic authority |
| diK | Lexical resolution; English-first build, later global multilingual pass |
| Skope / Kristalizer | Candidate discovery / qualification; neither automatically admits identities |

Wikidata Q/P alignment is the ecosystem identity target. Numeric KQ/KP proposals do not change the current Framework rule: the logical key is `(namespace_id, id)`. Only accepted `exactMatch` crosswalk entries are approved external identities; `candidate`, `closeMatch`, lexical matches and numeric agreement are not approval. Never merge source profiles on a proposed QID. The rehearsal namespace is not a published medical identity namespace.

The installed Pathos Staging 01 contains 44,749 candidate entities and 88,728 candidate assertions under `design/rehearsal-v11`, not an activated canonical graph. Medical 02 contains 403,315 indexed source annotations. The latter is a private derived evidence store, not the Pack's v11 read-view format. Both remain read-only, separate from patient records. A count of assertions or source identifiers is not a count of distinct diseases or independent proofs.

## Two independent read ports

`backend/medikristal/pathos_adapter.py` provides a Python `MedicalKnowledgePort` implementation and an explicit `PackReadAdapter`. The adapter itself is not an HTTP endpoint, a substitute for the legacy catalog or a database migration. The separate development-only workshop mounts an authenticated consumer in Klinik and in an isolated local host. Klinik's host must explicitly construct it and enforce authorization and tenant separation before exposing any data. Do not give the adapter free-text clinical notes or patient IDs; it accepts structured reference keys and ephemeral observation states. No data is uploaded or persisted by the adapter. No patient observations belong in a Pathos cache, graph, dictionary, log, or public projection.

Use trusted owner-controlled immutable local release directories. Verify release hashes at adapter initialization; do not replace a live release in place. Instantiate once per process to avoid repeatedly hashing the large databases. SQLite uses `mode=ro` and `query_only`; mutable sidecars are refused. Digest pinning detects release drift, not malicious replacement between verification and use. Host access controls and immutable storage are still required.

```python
from pathlib import Path
from medikristal.pathos_adapter import PathosMedicalAdapter, Observation

# Run with backend on PYTHONPATH or the existing medikristal package installed.
root = Path(r'C:\mycode\Klinik')
port = PathosMedicalAdapter(root/'Pathos-Medical-02', root/'Pathos-Staging-01')
profile = port.profile('ORPHA:586', original=True)
reverse = port.feature('HP:0000246')
identities = port.qid('Q178194')
result = port.evaluate([Observation('HP:0000246', 'present'),
                        Observation('HP:0000365', 'absent')],
                       universe=['ORPHA:586', 'ORPHA:999999999'])
```

`profile` preserves annotation rows, source locators and optional raw annotation/document evidence. `feature` returns exact phenotype groups, not diagnoses. `qid` returns separate source keys without merging them. `evaluate` retrieves indexed phenotype groups for cumulative explicit `present`, `absent`, and `unknown` observations. Conflicting states require resolution in the private episode overlay. Duplicate states are idempotent. Default universe is annotated source keys only, not all possible diseases. Provide explicit source keys when Klinik has an existing differential. Non-phenotype HPO annotations remain available in profiles; they are not silently treated as clinical manifestations in this evaluator.

All candidates are retained, posterior values are null, and excluded count is zero. Missing evidence is unknown; unavailable data is an error, not negative evidence. Explicit NOT, observed zero, reported zero, positive/negative evidence coexistence, frequency categories, source-dependent evidence and reported diagnostic criteria are not formal exclusion rules. No sensitivity, specificity, likelihood ratio, prior or posterior is fabricated. No independent multiplication of duplicate HPO/Orphanet evidence. Critical-condition protection, formal rules, calibrated inference, exam ranking and clinical validation remain the responsibility of a separately qualified Klinik reasoning layer. The workshop uses only documentary focus; the qualified clinical reasoning layer is not connected.

## Integration Pack contract

Use the actual Integration Pack reader `tools/v11_integration.py view`, not a reimplemented v11 exporter. `PackReadAdapter` pins the tool and its Framework pin file from the supplied 2026-12-03 snapshot and invokes the reader using the explicitly supplied Framework checkout. The Pack verifies Framework 11.0.0-draft.4 and its 13 pinned files. `jsonschema` is required in the selected Python environment. The reader checks registry, graph, crosswalk, catalog and lexical layers. The adapter checks the exact Staging 01 rehearsal artifact hashes and preserves the returned assertions; it wraps the `kristal.integration.read-view/v11.0-draft.1` result as private rehearsal, `derived_only: true`. It rejects an accepted external mapping in this rehearsal. It does not register, select, activate or publish. The historical Kompiler v6 projection and Konstellation installer are not used. A derived view is for presentation, not identity admission or a clinical evidence authority. Generate once per immutable release and locale when integrating a future host cache, not per observation.

Reference documents in Integration Pack: `README.md`, `docs/ALIGNMENT_V11.md`, `docs/BRANCH04_FINAL_READ_CHAIN.md`, `docs/DIK_KIT_HANDOFF_V11.md`, `docs/LOT1_KIT_ALIGNMENT.md`, `docs/MULTILINGUE_ARCHITECTURE.md`, `docs/SECURITE.md`, `contracts/v11-framework-pin.json`. Pack handoff is a separate read-only preflight. Real import/selection requires owner approval in the Authoring Kit; no conversion is performed here. The new adapter does not edit the Pack or its release manifest.

## Language and presentation

Language is representation, not identity. Keep UI locale, knowledge terms, source-language documents and grammatical realization separate. For an approved future catalog, preserve exact preferred terms, authorized variants, English fallback (italic in non-English presentation), or explicit missing status; do not store fallback as a translation. A resource not compiled, access denied, I/O failure and true lexical absence differ. Preserve namespace, revisions, language requested/effective, provenance and rights. The Pack-derived view supplies direct/fallback/missing statuses; it does not itself implement every target multilingual policy. The present rehearsal only declares English and has no trusted lexical layer; its English preview is not an approved diK catalog. No translation or lexical approval is carried out in this overlay.

## Local smoke commands (PowerShell 7)

From the Klinik repository root (Python 3.12+; existing Klinik dependencies remain unchanged):

```powershell
$Root = 'C:\mycode\Klinik'
$env:PATHOS_MEDICAL_ROOT = "$Root\Pathos-Medical-02"
$env:PATHOS_STAGING_ROOT = "$Root\Pathos-Staging-01"
python -B tests/test_pathos_adapter_overlay.py -v
python -B backend/medikristal/pathos_adapter.py --medical-root $env:PATHOS_MEDICAL_ROOT --staging-root $env:PATHOS_STAGING_ROOT profile ORPHA:586
```

For optional Pack tests, set `PATHOS_PACK_ROOT` and `PATHOS_FRAMEWORK_ROOT` to the exact approved local checkout roots and rerun the tests. The Pack view is large; use it only for explicit development inspection. Tests are skipped when their explicitly required roots are absent. Do not interpret a skip as success. Use only synthetic observations; never run the CLI with a real patient record.

## Remaining work

The overlay targets the actual 2026-12-03 Klinik snapshot: the application is named Klinik but the existing Python distribution and package remain `medikristal`. The workshop overlay adds separately gated engineering routes and bounded evidence/label reads to this adapter, preserving existing clinical routes, configuration defaults, migrations, historical validation evidence and release manifests. The delivery manifest is historical until the owner regenerates and independently validates the full release (the supplied snapshot omits `backend/requirements.lock`). This is a development overlay, not a new qualified release. The development workshop has HTTP boundary tests; full clinical host-level integration, clinical API/contract and authorization review, Windows/browser and Docker/PostgreSQL qualification, clinical qualification, rights clearance, and canon activation remain outstanding. Review the local repository's own manifest/delivery policy before a new release. No new publication or clinical readiness claim is made.
