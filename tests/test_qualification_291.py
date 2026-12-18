"""Regression tests of engineering boundaries; all fixtures are artificial."""
import copy
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from medikristal import adapters, config, episode_routing, pathos_adapter, planning, reference_projection
from medikristal.errors import DomainError

ROOT = Path(__file__).resolve().parents[1]
PATHWAY = ROOT / "backend/medikristal/episode_pathway.json"


class QualificationBoundaries(unittest.TestCase):
    def test_pathway_rejects_unsafe_or_unreachable_graphs(self):
        original = json.loads(PATHWAY.read_bytes())
        def validate(value):
            with patch.object(episode_routing.Path, "read_text", return_value=json.dumps(value)):
                return episode_routing.load_pathway(
                    {"alarm", "discomfort", "itch"}, {"screen", "confirm", "direct"},
                    {"positive", "negative", "indeterminate", "unusable", "not_performed"})
        self.assertEqual(validate(original), original)
        for mutate in (
            lambda p: p.update(namespace="real-data"),
            lambda p: p["procedure"]["documentary_reference"].update(source_url="file:///local"),
            lambda p: p["nodes"]["alarm"].update(code="unregistered"),
            lambda p: p["nodes"]["confirmation"].update(test="unknown"),
            lambda p: p["nodes"]["urgent"].update(phase="unknown"),
            lambda p: p["nodes"]["investigate"]["options"][0].update(confirmation="yes"),
            lambda p: p["nodes"]["alarm"].update(kind="unknown"),
            lambda p: p["nodes"]["alarm"]["branches"].update(present="missing"),
            lambda p: p["nodes"]["alarm"]["branches"].update(present="alarm"),
            lambda p: p["nodes"].update(unreachable={"kind": "outcome", "phase": "review"}),
        ):
            changed = copy.deepcopy(original)
            mutate(changed)
            with self.subTest(changed=changed != original), self.assertRaises(ValueError):
                validate(changed)

    def test_pathway_keeps_incomplete_and_uncovered_distinct(self):
        p = json.loads(PATHWAY.read_bytes())
        run = lambda reason, answers, results: episode_routing.evaluate_pathway(p, reason, answers, results)
        self.assertEqual(run(None, {}, {})["phase"], "collect")
        self.assertEqual(run("not-covered", {"alarm": "absent"}, {})["review_kind"], "unresolved")
        self.assertEqual(run("general", {"alarm": "absent", "discomfort": "present"},
                             {"confirm": "unusable"})["review_kind"], "unresolved")
        cyclic = {"entry": "x", "nodes": {"x": {"kind": "result", "test": "screen",
                   "missing": "x", "branches": {}, "fallback": "x"}}}
        with self.assertRaisesRegex(ValueError, "did not reach"):
            episode_routing.evaluate_pathway(cyclic, None, {}, {})

    def test_cost_rejects_invalid_probability_overlapping_branches_and_costs(self):
        B = planning.BranchCost
        for initial, branches in ((-1, []), (0, [B(-0.1, 2)]), (0, [B(0.2, -2)]),
                                  (0, [B(0.8, 2), B(0.4, 2)])):
            with self.subTest(initial=initial, branches=branches), self.assertRaises(DomainError):
                planning.expected_cost(initial, branches)
        self.assertEqual(planning.expected_cost(10, [B(0.5, 20)]), 20)

    def test_pareto_never_treats_unknown_as_zero(self):
        rows = [{"key": "a", "cost": 10, "duration": 5}, {"key": "b", "cost": 20, "duration": 5},
                {"key": "c", "cost": 5, "duration": 10}, {"key": "d", "cost": None, "duration": 0}]
        self.assertEqual([r["key"] for r in planning.pareto_front(rows, ["cost", "duration"])], ["a", "c", "d"])

    def test_production_requires_secret_and_forbids_local_episode_demo(self):
        with patch.dict(os.environ, {"MEDIKRISTAL_ENV": "production", "MEDIKRISTAL_AUTH_SECRET": "",
                                    "MEDIKRISTAL_LOCAL_EPISODE_DEMO": "0"}, clear=False):
            with self.assertRaisesRegex(RuntimeError, "AUTH_SECRET"):
                config.load_settings()
            os.environ["MEDIKRISTAL_AUTH_SECRET"] = "x" * 64
            os.environ["MEDIKRISTAL_LOCAL_EPISODE_DEMO"] = "1"
            with self.assertRaisesRegex(RuntimeError, "limited to"):
                config.load_settings()
            os.environ["MEDIKRISTAL_LOCAL_EPISODE_DEMO"] = "0"
            self.assertEqual(config.load_settings().environment, "production")

    def test_explicit_configuration_does_not_silently_fallback(self):
        with patch.dict(os.environ, {"MEDIKRISTAL_INITIAL_CONFIGURATION": '{"mode":"offline_free"}'}):
            self.assertEqual(config.Settings().configuration_default, {"mode": "offline_free"})
        with patch.dict(os.environ, {"MEDIKRISTAL_INITIAL_CONFIGURATION": "invalid"}):
            with self.assertRaises(json.JSONDecodeError):
                _ = config.Settings().configuration_default

    def test_missing_facility_adapter_has_no_external_receipts(self):
        remote = adapters.facility_adapter("unconfigured-owner")
        for action in ("hold", "confirm", "cancel", "reconcile", "availability", "list_capabilities"):
            with self.subTest(action=action), self.assertRaises(DomainError) as exc:
                getattr(remote, action)({"fixture": True})
            self.assertEqual(exc.exception.code, "capability_unavailable")
        with self.assertRaises(ValueError):
            adapters.LocalSyntheticFacilityAdapter("external-owner")

    def test_pathos_readonly_rejects_sidecars_and_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "fixture.sqlite"
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute("CREATE TABLE fixture(id INTEGER)")
            actual = pathos_adapter.sha256(db)
            pathos_adapter.verify(db, actual)
            with self.assertRaises(pathos_adapter.PathosUnavailable):
                pathos_adapter.verify(db, "0" * 64)
            with self.assertRaises(pathos_adapter.PathosUnavailable):
                with pathos_adapter.readonly(db) as conn:
                    conn.execute("INSERT INTO fixture VALUES(1)")
            self.assertEqual(pathos_adapter.sha256(db), actual)
            for suffix in ("-wal", "-journal", "-shm"):
                sidecar = Path(str(db) + suffix); sidecar.write_bytes(b"fixture")
                try:
                    with self.assertRaises(pathos_adapter.PathosUnavailable):
                        with pathos_adapter.readonly(db):
                            self.fail("Mutable evidence should not open")
                finally:
                    sidecar.unlink()
            with self.assertRaises(pathos_adapter.PathosUnavailable):
                with pathos_adapter.readonly(Path(d) / "missing.sqlite"):
                    self.fail("Missing database should not open")

    def test_pathos_bounded_queries_reject_invalid_keys_before_opening_store(self):
        adapter = object.__new__(pathos_adapter.PathosMedicalAdapter)
        adapter.db = Path("nonexistent-fixture.sqlite")
        adapter.base = adapter.db
        self.assertEqual(adapter.evidence_slice([], []), [])
        self.assertEqual(adapter.english_labels([]), {})
        keys = [f"fixture:{i}" for i in range(65)]
        for call in (lambda: adapter.evidence_slice(keys, ["HP:0000001"]),
                     lambda: adapter.english_labels(keys),
                     lambda: adapter.qid("not-qid"),
                     lambda: adapter.profile("free text"),
                     lambda: adapter.evaluate([{"not": "an observation"}]),
                     lambda: adapter.evaluate([pathos_adapter.Observation(f"HP:{i:07}", "unknown") for i in range(257)])):
            with self.assertRaises(ValueError):
                call()

    def test_reference_qualifiers_and_unprojected_occurrences(self):
        cases = [
            ("hpo-terme", "HP:1", {"is_a": ["bad parent", "HP:2 ! fixture"], "is_obsolete": ["true"]}, "hpo_is_a"),
            ("hpo-annotation", "fixture", {"database_id":"ORPHA:1", "hpo_id":"HP:1", "qualifier":"NOT", "aspect":"I"}, "hpo_annotation"),
            ("dpd-ingredient", "fixture", {"drug_code":"a", "active_ingredient_code":"b", "ingredient_fr":"fixture"}, "dpd_ingredient_record"),
            ("dpd-statut", "fixture", {"drug_code":"a", "status":"historical", "current_status_flag":"N"}, "dpd_status_record"),
            ("rxnrel", "fixture", {"RXCUI1":"a", "RXCUI2":"b", "STYPE1":"CUI", "STYPE2":"CUI", "SUPPRESS":"Y"}, "rxnorm_rel_record"),
        ]
        for kind, code, data, predicate in cases:
            with self.subTest(kind=kind):
                rows = list(reference_projection.extract(kind, code, "fixture", data))
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0][1], predicate)
        self.assertEqual(list(reference_projection.extract("rxnrel", "x", "", {"STYPE1":"AUI", "STYPE2":"AUI"})), [])
        self.assertEqual(list(reference_projection.extract("hpo-annotation", "x", "", {})), [])

    def test_projection_refuses_corrupt_inputs_and_unsafe_selection(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / "source.sqlite"; source.write_bytes(b"fixture-not-sqlite")
            destination = Path(d) / "projection.sqlite"
            with self.assertRaises(ValueError):
                reference_projection.build(source, destination, "0" * 64)
            self.assertFalse(destination.exists())
            with self.assertRaises(sqlite3.DatabaseError):
                reference_projection.build(source, destination, hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertFalse(destination.exists())
            self.assertFalse(destination.with_name(destination.name + ".partial").exists())
            for ids in ([], [1, 1], list(range(41))):
                with self.assertRaises(DomainError) as exc:
                    reference_projection.selected_occurrences(ids, "0"*64)
                self.assertEqual(exc.exception.code, "invalid_request")

    def test_reference_fail_closed_without_config_or_with_corrupt_sqlite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "invalid.sqlite"; p.write_bytes(b"fixture")
            with patch.dict(os.environ, {"MEDIKRISTAL_PUBLIC_INDEX": "", "MEDIKRISTAL_REFERENCE_PROJECTION": ""}):
                with self.assertRaises(DomainError):
                    reference_projection.status()
            with patch.dict(os.environ, {"MEDIKRISTAL_PUBLIC_INDEX": str(p), "MEDIKRISTAL_REFERENCE_PROJECTION": str(p)}):
                for call in (reference_projection.status, lambda: reference_projection.neighbors("HP:1"),
                             lambda: reference_projection.identity_profile("HP:1"),
                             lambda: reference_projection.selected_occurrences([1], "0"*64)):
                    with self.assertRaises(DomainError) as exc:
                        call()
                    self.assertEqual(exc.exception.code, "capability_unavailable")

    def test_reference_keys_are_source_qualified(self):
        for source, kind, expected in (
            ("hpo", "hpo-terme", "x"), ("hpo", "hpo-annotation", "x"),
            ("orphadata", "orphadata-maladie", "ORPHA:x"), ("cim-11", "cim-11", "ICD11:x"),
            ("dpd", "dpd-produit", "DIN:x"), ("dpd", "dpd-ingredient", "DPD-DRUG:x"),
            ("dpd", "dpd-statut", "DPD-DRUG:x"), ("rxnorm", "rxnconso", "RXCUI:x"),
            ("unknown", "rxnconso", None)):
            self.assertEqual(reference_projection.key(source, kind, "x"), expected)

    def test_knowledge_corpus_rejects_structural_and_scope_corruption(self):
        from medikristal import knowledge
        original = knowledge.corpus()
        self.assertEqual(knowledge.validate_corpus(original), original)
        mutations = [
            lambda p: p.update(patient_id="must-not-enter-export"),
            lambda p: p.update(synthetic=False),
            lambda p: p["source"].update(id="unknown"),
            lambda p: p["concepts"].append(copy.deepcopy(p["concepts"][0])),
            lambda p: p["concepts"][0].update(labels={"xx": "fixture"}),
            lambda p: p["concepts"][0]["concept"].update(system="urn:external:fixture"),
            lambda p: p["assertions"][0]["subject"].update(code="UNKNOWN-FIXTURE"),
            lambda p: p["assertions"][0]["source_refs"][0].update(source_id="other-fixture"),
            lambda p: p["evidence"][0].update(population_ref="other-fixture"),
            lambda p: p["episode"]["legacy_package"].update(namespace="urn:other"),
            lambda p: p["episode"]["fixtures"]["headache"]["questions"][0].update(after_present="nonexistent"),
            lambda p: p["episode"]["aliases"][0].update(motif="unknown"),
            lambda p: p["parameters"]["synthetic-binary"].update(prior=float("nan")),
            lambda p: p["parameters"]["synthetic-score"].update(score=2),
        ]
        for mutate in mutations:
            broken = copy.deepcopy(original); mutate(broken)
            with self.subTest(mutation=mutations.index(mutate)), self.assertRaises(DomainError):
                knowledge.validate_corpus(broken)
        self.assertEqual(knowledge.corpus(), original)

    def test_knowledge_exports_only_exact_selected_synthetic_subset(self):
        from medikristal import knowledge
        original = knowledge.corpus()
        with self.assertRaises(DomainError):
            knowledge.select_release([], original["protocols"])
        content = knowledge.select_release(original["models"], original["protocols"])
        exported = knowledge.local_exchange(content)
        self.assertEqual(exported["file"], knowledge.file_descriptor(content))
        exported["content"]["source"]["id"] = "changed"
        self.assertEqual(content["source"]["id"], "synthetic-fixture")
        for patch_data in ({"patient_id":"fixture"}, {"synthetic":False}, {"parameters":{}}):
            changed = {**content, **patch_data}
            with self.assertRaises(DomainError):
                knowledge.local_exchange(changed)
        with self.assertRaises(ValueError):
            knowledge.section("patient_data")
        with self.assertRaises(ValueError):
            knowledge.concepts(locale="xx")
        fallback = copy.deepcopy(content); fallback["concepts"][0]["labels"] = {"en-CA":"Fixture"}
        selected = knowledge.concepts("Fixture", "fr-CA", content=fallback)
        self.assertTrue(any(row["fallback_locale"] == "en-CA" for row in selected))

    def test_native_bridge_status_requires_exact_reference_generation(self):
        from medikristal import corpus_bridges
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with patch.dict(os.environ, {"MEDIKRISTAL_CORPUS_BRIDGE_ROOT": ""}):
                with self.assertRaises(DomainError):
                    corpus_bridges.status()
            with patch.dict(os.environ, {"MEDIKRISTAL_CORPUS_BRIDGE_ROOT": str(root)}):
                status = root / "status.json"
                with self.assertRaises(DomainError):
                    corpus_bridges.status()
                status.write_text(json.dumps({"format":corpus_bridges.FORMAT,"clinical_admission":True,
                                              "publication":"not_authorized"}), encoding="utf-8")
                with self.assertRaises(DomainError):
                    corpus_bridges.status()
                row = {"format":corpus_bridges.FORMAT,"clinical_admission":False,"publication":"not_authorized",
                       "index_sha256":"a"*64,"phase":"prepared","families":[],"duplicate_groups":0,
                       "identity_lookup_sha256":"0"*64}
                status.write_text(json.dumps(row),encoding="utf-8")
                with patch.object(reference_projection,"status",return_value={"source_sha256":"b"*64}):
                    with self.assertRaises(DomainError):
                        corpus_bridges.status()
                with patch.object(reference_projection,"status",return_value={"source_sha256":"a"*64}):
                    self.assertFalse(corpus_bridges.status()["clinical_admission"])
                    with self.assertRaises(DomainError):
                        corpus_bridges.attributions("fixture")

    def test_native_reader_rejects_wrong_locale_and_receipt_digest(self):
        from medikristal import kristal_reader
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); receipt = root / kristal_reader.PROOF / "receipt.json"
            receipt.parent.mkdir(parents=True); receipt.write_bytes(b"{}")
            with patch.dict(os.environ, {"MEDIKRISTAL_KRISTAL_WORKSPACE":str(root),
                                         "MEDIKRISTAL_KRISTAL_RECEIPT_SHA256":"0"*64}):
                for locale in ("xx", "fr-CA"):
                    with self.assertRaises(DomainError) as exc:
                        kristal_reader.read(locale)
                    self.assertEqual(exc.exception.code, "artifact_integrity_failed")

    def test_token_cli_signature_expiry_and_permission_scope(self):
        from contextlib import redirect_stdout
        import io
        import sys
        from medikristal import security, token_cli
        secret = "s" * 64
        with patch.dict(os.environ, {"MEDIKRISTAL_AUTH_SECRET":secret}), patch.object(security, "settings", config.Settings()):
            def issue(ttl):
                output = io.StringIO()
                with patch.object(sys,"argv",["token_cli","--tenant","test-tenant","--principal","test-principal",
                                               "--permission","cases:read","--case-grant","fixture-case","--ttl",str(ttl)]), redirect_stdout(output):
                    token_cli.main()
                return output.getvalue().strip()
            ctx = security.decode_token(issue(3600))
            self.assertTrue(ctx.permits("cases:read"))
            self.assertFalse(ctx.permits("cases:write"))
            self.assertEqual(ctx.case_grants, frozenset({"fixture-case"}))
            token = issue(3600)
            payload, signature = token.split(".")
            tampered = payload + "." + ("A" if signature[0] != "A" else "B") + signature[1:]
            for value in (issue(-100), tampered, "malformed"):
                with self.assertRaises(DomainError) as exc:
                    security.decode_token(value)
                self.assertEqual(exc.exception.status,401)
