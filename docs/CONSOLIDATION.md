# Klinik — consolidation candidate 2.9.0rc1 — 2026-12-17

**Decision:** Klinik is the successor and sole active clinical-application codebase. The name, repository, launcher, Pathos adapter and Konstellation are retained. Technical medikristal identifiers stay stable; this is not a database migration, a publication or clinical qualification.

## Evidence

Klinik's supplied README explicitly says "Technical baseline: MediKristal 2.4 — Constellation, renamed Klinik." Its CHANGELOG announces "Klinik — rename and cumulative prototype." docs/KLINIK.md describes the unchanged legacy API identifiers and separate Compose project. Actual remote history was inspected: [first Klinik commit on December 2](https://github.com/Rejean-McCormick/Klinik/commit/dc129058e2aeaedd630b43c5ee8c5c021c031662), [full code commit](https://github.com/Rejean-McCormick/Klinik/commit/875ffa7ede704092fbbf96cecf97221754716176), [Pathos integration commit](https://github.com/Rejean-McCormick/Klinik/commit/7d47ae4137ca41a805c6b018dc050d5b7b52527f), and [parallel MediKristal update](https://github.com/Rejean-McCormick/MediKristal/commit/a23d119eb7a32f15665d5bdb350aec06061c7097). The snapshots do not contain .git history; the remote tips and local snapshots have not been proven byte-identical. Audit detail: [relative-path/digest inventory](consolidation-lineage.json).

## Code consolidation performed in this candidate

| Scope | Disposition | Qualification |
|---|---|---|
| Klinik pathology overlay, episode constellation, Pathos adapter, family/evidence/visual workshop | Retained; no replacement by old application | Run original tests |
| MK 2.5 engineering content, synthetic release, immutable content storage and contribution workflow | Transferred with corresponding v1 runtime, existing transport definitions and tests | Engineering only; old releases without frozen content fail closed |
| MK 2.6 projection and exact reference search | Transferred | Read-only; no clinical meaning |
| MK 2.7–2.8 native reader, bilingual fixture, review and governed release lifecycle | Transferred | Existing synthetic receipts pin exact fixture bytes |
| MK 2.9 massive bridge tooling and read-only status/attribution | Transferred; consume already-built workspaces; do not rebuild | Candidate reference only, not approved identity mappings |
| Enhanced booking receipt reconciliation, local peer checks and claim expiry | Transferred | Test ambiguous outcomes, no repeated mutation |
| Extra headache/backpain fictional plans | Adopted from the delivered engineering corpus; old Klinik package digests and two original plan texts unchanged | Fixtures only |
| Facet style | Studio only, with Klinik name and workspace navigation; keep existing Klinik English interfaces and Konstellation | Browser review pending |
| Contracts v1, migrations, old technical identifiers | Retained, no schema migration | No real patient database migration |
| Diagnostic test harness | Original tests plus five suites; temporary SQLite isolated explicitly from inherited DB settings | Full suite on owner's Windows environment required |
| Hospital Ops | External documentary reference remains separate | No automated operational or clinical rule |
| LevelUpDiag-MediKristal | Independent diagnostic repository remains outside this candidate | Port/rename diagnostic profile, don't treat historical PASS as present |

Retained the pinned dependency lock from 2.9; the exact dependency environment is checked locally. preuves-2.5–preuves-2.9, older documentation, APP_VALIDATION and validation records refer to historical deliveries, not the merged candidate. VALIDATION.md is the new documentary-only report. No completion/clinical performance claim is inferred from its result. All actual medical data and large native workspaces remain on the owner's drive.

## Single source ownership

- Klinik owns private observations, episodes, synthetic model execution, operational receipts and UI.
- Pathos owns candidate medical knowledge and evidence, including its compiled Medical 02 derived read store. Preserve all identity and evidence limits. No clinical probability is inferred from documentary annotations.
- Kristal native corpus bridge candidates retain their original provenance and namespaces. No new authority or automatic equivalence, no merge of overlapping HPO/Orphanet proof.
- Hospital Ops owns versioned documentary process maps.
- Framework/Kit/Integration Pack are external pinned tooling. LevelUpDiag is independent verification.
- The common 56-source reconciliation inventory is in tools/reconciliation.json; tools/audit_reconciliation.py is read-only.

## Validate before switching the existing checkout

This is an isolated **candidate source tree**, not a released installation. Place it beside the original Klinik checkout (under C:/mycode/Klinik/, not inside the existing checkout). Check the exact delivery with python tools/check_delivery_integrity.py; run python tools/check_consolidation_core.py, then all Python tests in the existing compatible environment with PYTHONPATH=backend and explicit Pathos roots, and optional Node test node --test tests/test_pathos_visual_projection.mjs. Run the local native fixture/bridge/Pathos demo. The full HTTP/SQLAlchemy test suite was not executable in the packaging environment (dependencies missing); no installed DB, real clinical data, Docker, PostgreSQL, browser or remote publication was qualified. All tests use fictitious episodes and an isolated temporary SQLite database.

The legacy source folder still contains important data:
- C:/mycode/Kristal/MediKristal/MediKristal-Donnees: original sources and 2.4 GB source index. Both Klinik and Pathos depend on its exact content; some scripts/docs still name this location.
- C:/mycode/Kristal/MediKristal/HospitalOps-Donnees: source documents may reside here.
- C:/Users/rejea/Documents/MediKristal-2.6/.local/reference-projection.sqlite
- C:/Users/rejea/Documents/MediKristal-2.9/.local/corpus-bridges: status, five candidate build receipts, lookup, original outputs.
- C:/Users/rejea/Documents/MediKristal-2.8/.local/Kristal-MediKristal-Synthetic: pinned native simulation workspace.
- C:/Users/rejea/Documents/MediKristal-2.5-20261217-092452/MediKristal-2.5/.local/venv25: currently usable Python environment. It is temporary for qualification only; provision independent Klinik runtime before deleting it.
- Original application and wiki Git histories, uncommitted changes, private data/SQLite episodes, local configuration, independent LevelUpDiag files and user assets.

**Retirement gates:** (1) verify all local source generations and bridge receipts, (2) full independent acceptance on isolated candidate, (3) reconcile live local Klinik modifications with candidate (Git status / hash comparison), commit validated code through Klinik Git, (4) move data to owner-approved non-application location; verify original bytes, record absolute locator changes separately, do not rewrite pinned receipts; update references in Pathos, Hospital Ops, acquisition/import launcher and LevelUpDiag, (5) prove the new Klinik environment runs without any legacy executable/data path, (6) preserve Git history and wiki in a verified archive including any uncommitted content, and (7) retire the legacy application and archive its remote repo. Actual permanent deletion of the GitHub repo is separate, only after owner confirms backups and links. Do not recursively delete the directory containing medical sources. Nothing in this bundle removes, relocates or overwrites originals. No GitHub mutation or publication was performed.
