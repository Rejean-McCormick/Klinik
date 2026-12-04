# Pathos evidence workshop — development overlay 01

## Scope and owner boundaries

This is an opt-in engineering consumer of the pinned private Pathos Medical 02 and Staging 01 releases. It is not a diagnostic tool, clinical decision-support service, published Kristal, or new qualified Klinik release. It exercises the real `PathosMedicalAdapter` and the same Konstellation layout used by the synthetic pruning workspace. No patient/episode identifiers, free text, or patient records are accepted. The synthetic likelihood-ratio engine and all existing clinical routes are unchanged. No schema migration, dependency installation, or data rewrite is performed.

The fixed four observation keys are actual HPO keys with English source labels. Their assigned states are fictional. The nine-key technical sample was selected for variation in documentary coverage, mixed positive/negative source evidence and a deliberately uncovered fictional control. It is not a differential diagnosis. The full annotated source-key universe contains 12,880 source identifiers; these are neither unique canonical diseases nor all possible diseases. Wikidata candidates are not merged or admitted. English source preview labels are not an approved diK catalog.

## Contract

The separate engineering transport `POST /api/v2/pathos-workshop/project` is excluded from the existing clinical OpenAPI contract, like the earlier synthetic demo. It accepts a JSON object containing exactly the four fixed feature states (`present`, `absent`, `unknown`, `not_assessed`); optional `universe` (`sample` or `annotated`), `focus_filter` and `page`. Extra fields, patient identifiers and free text are rejected. The returned profile is `klinik.pathos-workshop/1`. Each response includes counts over the entire selected universe, the retained and excluded counts, the page of up to nine source keys in deterministic identifier order, explicit trace states, and source annotation locators, polarity, frequency, modifiers, references and evidence codes for the displayed active pairs. It reports reference coverage of the four fixed unassessed features, not examination recommendations or clinical utility.

A reference group may be positive, negative/zero, mixed, or absent. The focus filter counts groups, regardless of polarity or the observation's present/absent state; it is not an agreement score. Missing or unknown information, reported zero, negative annotations and source-dependent evidence do not exclude a disease. The full candidate universe stays retained; all posterior values are null. Critical-condition status is unknown and unqualified, so no clinical pruning is authorized. Pagination and focus are reversible presentation operations. An empty focus page does not establish that no disease exists. No probability, threshold, prior, likelihood ratio, or calibrated information gain is generated.

The adapter verifies exact release hashes and opens both stores read-only. Only bounded indexed evidence and label slices for the displayed page are returned. The immutable input release is owner-controlled; do not replace it in place. The Integration Pack remains the separate pinned v11 derived-read path; the medical database is not a v11 read-view. No Pack graph generation occurs per observation and no candidate crosswalk is promoted. See [Pathos integration](PATHOS_INTEGRATION.md) for the actual pinned Pack command and lexical status.

## Local execution (PowerShell 7)

From the installed Klinik checkout:

```powershell
& .\Start-Pathos-Workshop.ps1
```

The launcher uses Python 3.12+ with existing Klinik dependencies (FastAPI, Pydantic v2, Uvicorn, jsonschema, orjson). Select another already configured environment with `-Python <absolute-executable-path>` if necessary. No packages are installed. The separate host mounts the very same workshop router as the main Klinik app, but no clinical API, case store, SQL database or patient persistence. It binds only to `127.0.0.1:8016`; choose `-Port` if necessary. Copy the locally printed one-hour review token into the workshop. Do not send the token in logs or store it in the browser. Stop with Ctrl+C. The original `Start-Klinik.ps1` and Compose are unchanged.

The main application also mounts the workshop router, disabled by default. For an explicitly configured development/test host, use `KLINIK_PATHOS_WORKSHOP=1`, `MEDIKRISTAL_LOCAL_EPISODE_DEMO=1`, a configured authentication secret of at least 32 characters, and explicit Pathos roots. Data requests require the existing bearer authorization with `pathos:review` (or the host's explicit wildcard permission). Do not enable in production; do not expose the workshop remotely. The test-all token is refused in development mode. The local launcher generates its own secret and disables test tokens. All workshop pages and data requests are served without caching. Browser history of observation snapshots is memory-only; do not enter actual patient information. The server does not persist observation states.

## Tests and remaining gates

Run `tests/test_pathos_workshop.py` with the real pinned release roots in the normal test harness. The test suite covers disabled routes, permission, input restriction, missing reference, mixed evidence, replay, full annotated universe, pagination and isolated-host access. Tests are engineering evidence only. Native Pack read-view checks remain separate. Windows, browser rendering, the historical dependency lock, Docker/PostgreSQL, patient workflow integration, clinical validation, rights clearance and canonical admission remain outstanding. Existing delivery reports and manifest remain historical; do not claim new release readiness until the complete release is rebuilt and validated.

## Human-facing presentation

The workshop opens on the full annotated reference collection. Active observations focus the view on entries documented for every selected observation; Show all entries reverses this display filter. The retained universe and evidence contract are unchanged. Source identifiers, record locators and release checksums are available in expandable details. An entry without a verified display label is marked as name unavailable. The replay uses the same renderer and recorded data. No clinical ranking, exclusion or diagnostic probability is inferred.

## Unified exploration workspace — December 2026

This section supersedes the fixed-input human presentation above. The old `project` transport is retained for backward compatibility. The new protected `POST /api/v2/pathos-workshop/search` accepts a bounded English search term; `POST /api/v2/pathos-workshop/explore` accepts up to 24 catalogued HPO findings and their observation states, a collection, a documentary filter, a bounded reference-name query and a page number. Both require the existing review permission; the production gate and release pins are unchanged. Search strings are ephemeral and must not contain patient information. The server does not persist them. Search results are lookup suggestions, not clinical recommendations.

The catalog is constructed once per process from the pinned sources: 12,880 annotated source keys have a nonempty English source name, including OMIM names recovered from original HPOA annotations; 11,597 active documented HPO findings are indexed by label and source synonyms. Broader, narrower and related synonyms are search hints, not equivalences. No new identity is admitted and no source keys are merged. Name search is case-insensitive; there is no automatic translation or external network lookup.

The main task is search → add finding → choose state → explore references → inspect a source. The observation list, constellation and evidence matrix share the same projection. Clicking a node or matrix cell selects the corresponding entry and opens its evidence. The matrix distinguishes positive, negative/zero, mixed and missing evidence; these describe the reference, not agreement with the observation. The constellation displays at most the first six entries of the visible table page and is not a clinical ranking. Filters are reversible. Automatic focus uses full documentary coverage if available, otherwise partial coverage, otherwise all entries. A reference-name search allows access to all retained entries even if they lack documentation. History, explicit filters, the small engineering collection, and detailed record locators remain available. Counts refer to source keys, not unique diseases. Evidence frequencies are not diagnostic likelihoods. The old prerecorded Visite Studio pack remains a historical demonstration; the new inspection runner targets this live interface.

Guide alignment: UX-01/05/06/07 (task and object-centred actions), UX-11/12 (context and progressive disclosure), UX-14–18 (scenario checks, one dominant workspace, real status, preserved controls). No changes to clinical workflows, source releases, identity admission, Integration Pack pins, or other screens are implied.

Run the existing `Start-Pathos-Workshop.cmd` for interactive use. The separately bundled screenshot runner starts its own authenticated loopback instance, performs fictional scenarios, and writes a ZIP of screenshots plus a sanitized inspection report to Downloads. It never includes the temporary credential, patient records, source databases or network traces. Windows capture remains the local acceptance check.

## Adaptive presentation integration rehearsal

See [Pathos adaptive presentation](PATHOS_KONSTELLATION.md) for the native Konstellation renderer integration, its precise limits and reproduction steps. The existing engine and data routes are unchanged.
