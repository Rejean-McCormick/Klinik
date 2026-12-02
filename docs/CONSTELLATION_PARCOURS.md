# Possibility constellation — 2.4 extension

## Scope

Read-only projection of the fictional workspace (MK-006, MK-027). The intake interface and authorized episode commands remain the owners of input, investigations and signatures. No migration, new service or new dependency. Real medical hypotheses, their calibration and clinical rules remain out of scope.

## Local presentation contract

Episode representations from `/api/v2/episodes/{id}` and its commands include an additional `constellation` field (`format: medikristal.constellation/1`). It is derived from the immutable package and observations/results of the returned revision by the same `assessment` evaluator. `initial_count` counts distinct outcomes reachable initially; `remaining_count` counts those reachable with current observations and results. `outcomes` provides their identifier, label and `remaining` or `pruned` state. `branches` describes possible answers, investigations or results at the current step, their reachable outcome identifiers, any availability constraints and the `retry` marker for revisiting a historical question. `closed` prohibits exposing new branches in this model. This is not a disease count, probability or certainty measure. A corrected result can change or reopen outcomes; domain history remains unchanged. Uncertainty is a review outcome or a retry according to the package; absence of a measurement is not a negative answer. Unavailability of an investigation does not eliminate an outcome.

The graphical workflow is recalculated after the authorized answer; opening a branch in the graph triggers no command. Outcomes pruned from the current scenario leave the orbit, remain listed and are not deleted from the record. Existing result corrections and signatures retain their rules.

## Layout engine provenance

`frontend/konstellation-layout.mjs` is a byte-for-byte copy of `src/lib/constellation/layout.js` in `znapshot_Konstellation_12012056.zip` (Konstellation 1.0.0-rc.2). SHA-256: `de5b91bb77a97c5d94befa9889a84225c87b300cc5058b6ccc4b730c952e6d54`. The MediKristal interface uses `layoutConstellation` and `splitLabel` directly. No Konstellation server calls, episode transmission or Svelte dependency. This is the layout engine, not its semantic engine or Koreograph. The supplied source does not include a licensing decision applicable to this reuse; confirm before external distribution.

## Verification

- Existing targeted tests: `PYTHONPATH=backend pytest -q tests/test_unified_episode.py tests/test_episode_workflow.py tests/test_intake.py`: 19 passed.
- Added tests: `PYTHONPATH=backend pytest -q tests/test_episode_constellation.py`: 3 passed.
- Node syntax check of both JavaScript modules: passed.
- The environment's Chromium browser blocked navigation to the local server (`ERR_BLOCKED_BY_ADMINISTRATOR`); these results do not qualify end-to-end interactive rendering.
- The supplied snapshot does not contain `backend/requirements.lock`; complete delivery qualification and lockfile/SBOM verification remain blocked for this historical extension. Historical reports are not evidence for this extension.
