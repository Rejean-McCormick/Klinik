"""Synthetic distribution checks only."""
from pathlib import Path, PureWindowsPath
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch
import runpy
import sys
import tempfile
import unittest

tools = Path(__file__).resolve().parents[1]/'tools'
sys.path.insert(0,str(tools))
try:
    checks = runpy.run_path(str(tools/'check_delivery_integrity.py'))
finally:
    sys.path.pop(0)


class Frontends(unittest.TestCase):
    def test_distinct_trees(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/'frontend'
            embedded=root/'backend/klinik/_assets/frontend'
            for folder in (source,embedded):
                (folder/'assets').mkdir(parents=True)
                (folder/'index.html').write_bytes(b'page')
                (folder/'assets/a.png').write_bytes(b'asset')
            self.assertEqual(checks['compare_frontends'](root),[])
            (source/'index.html').write_bytes(b'changed')
            (embedded/'assets/a.png').unlink()
            errors=checks['inspect_delivery'](root)
            self.assertIn('frontend mirror mismatch: index.html',errors)
            self.assertIn('frontend mirror missing resource: assets/a.png',errors)
            self.assertIn('missing required delivery artifact: backend/requirements.lock',errors)

    def test_windows_paths_use_manifest_spelling(self):
        root = PureWindowsPath('C:/test local/Klinik')
        for name in ('backend/requirements.lock', 'backend/klinik/_assets/frontend/index.html'):
            self.assertEqual(checks['display_path'](root / name, root), name)

    def test_incomplete_trees_are_not_equivalent(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            issues = checks['compare_frontends'](root)
            self.assertIn('invalid frontend directory: backend/klinik/_assets/frontend', issues)
            self.assertIn('frontend mirror missing resource: index.html', issues)

    def test_mirror_success_never_silences_full_integrity_errors(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for folder in (root/'frontend', root/'backend/klinik/_assets/frontend'):
                folder.mkdir(parents=True)
                (folder/'index.html').write_bytes(b'identical')
            main = checks['main']
            log = StringIO()
            with patch.dict(main.__globals__, ROOT=root), redirect_stdout(log):
                self.assertEqual(main(['--frontends-only']), 0)
                self.assertIn('no delivery integrity verdict', log.getvalue())
                self.assertEqual(main([]), 1)
                self.assertIn('missing required delivery artifact: manifest.json', log.getvalue())
                (root/'frontend/index.html').write_bytes(b'changed')
                self.assertEqual(main(['--frontends-only']), 1)
            self.assertIn('frontend mirror mismatch: index.html', log.getvalue())
            self.assertIn('missing required delivery artifact: manifest.json',
                          checks['inspect_delivery'](root))

    def test_malformed_artifacts_have_explicit_diagnostics(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'manifest.json').write_text('[]', encoding='utf-8')
            (root/'sbom.cdx.json').write_text('{}', encoding='utf-8')
            self.assertIn('delivery manifest and SBOM must be JSON objects',
                          checks['inspect_delivery'](root))
