# Klinik — Core and workspace optimization

## Scope and decisions

This revision applies the supplied `senior-architecture-patterns` and `senior-interface-ux-patterns-v2` guides to the existing cumulative workspace without rewriting episode workflows or intake. The demonstration API remains outside the clinical contract and accepts only the local synthetic package. The legacy API and persisted data are unchanged. No new service, runtime dependency, patient storage or migration.

| Guide principle | Implementation |
|---|---|
| Hexagonal architecture / ACL (08, 10) | `pathology_reference.py` isolates reading, JSON validation and compilation. `pathology_overlay.py` is pure and accepts an immutable internal snapshot. It is not yet an adapter to the native Kristal format. |
| Cache-aside (18) | Local cache bounded to four exact contents, for the reference only. Bytes are reread (8 MiB limit), so no previous version is returned after a change, even at identical size. Caching avoids repeated JSON parsing, validation and logarithm precomputation, not disk reads. No patient cache. |
| Graceful degradation (04), timeout budget (06) | 503 when the package is missing or invalid, 422 when the requested projection is invalid. The interface cancels the preceding request, imposes a 5-second client timeout and hides unverified projections. No guaranteed cancellation of server computation or distributed deadline. |
| UX-01, 05, 06, 07, 15, 16 | One primary demonstration workspace: observations → projection → justification. Contextual links to intake, episodes and console, without a redundant dashboard. |
| UX-10, 11, 12, 13 | Orbital positions determined by identifiers; states displayed with text and symbols; expandable details; branch and status filters; local history bounded to 100 revisions with undo/redo; responsive layout. |
| UX-17, 18 | Distinct computing/result/unavailable states, explicit retry; previous result hidden on failure; legacy routes preserved. |
| UX-14 | Core tests, legacy contracts, combinatorial coverage and error scenarios; browser check attempted but blocked by environment policy. |

## Complexity and measurement

Before: for B branches and N conditions, aggregation filtered N rows for each branch (O(B × N)). After: one O(N) aggregation pass, followed by sorting B branches in O(B log B). Rule computation remains proportional to conditions × active observations, and ranking is O(N log N). The reference is fully validated before projection, including inactive rules. Probabilities strictly between 0 and 1 are bounded to the nearest representable floating-point values to avoid treating numerical saturation as logical certainty; they remain fictional and uncalibrated.

Local measurement, Python 3.13.5, 20,000 cloned fictional conditions, 1,000 branches, two active observations, five repetitions: previous core median 989.32 ms, compiled core 179.31 ms (5.52×, 81.9% reduction). The compiled core is measured after compilation; this is neither a cold-import comparison nor an HTTP, memory, rendering or medical corpus benchmark. The same status distribution was observed. Reproduce the new measurement: `PYTHONPATH=backend python scripts/demo/benchmark_pathology.py`. For a before/after comparison, retain the original Klinik ZIP and use the same corpus, observations and machine.

## Validation and limitations

- 111 Python tests passed (6 added), 218 documentation checks passed. One test traverses the 256 fixture state/threshold combinations; these are not counted as 256 independent tests.
- JavaScript syntax checked with Node. Chromium launched, navigation blocked (`ERR_BLOCKED_BY_ADMINISTRATOR`); no visual or interactive browser validation is claimed. Scenarios to execute locally: initial view, A present, B present, branch I filter, undo/redo, threshold, HTTP 503, retry, reset, mobile layout and legacy navigation.
- History is local in memory and does not persist after reload. It does not replace a durable clinical audit. The threshold is strictly visual; critical and unquantifiable conditions remain visible. Withdrawn nodes remain identifiable without destroying branches.
- Actual public Kristal Pathologie, evidence mapping, probability calibration, coverage assessment, clinical persistence, Docker/PostgreSQL deployment, browser tests and clinical qualification remain to be completed. The six-condition SVG demonstration is not a performant 20,000-node viewer: a progressively loaded hierarchical aggregate projection will be needed for the real corpus.
- Microservices, sharding, message queues, distributed circuit breakers, full event sourcing and Redis are not introduced without a measured need. Historical documents remain references, not attestations of this delivery.
