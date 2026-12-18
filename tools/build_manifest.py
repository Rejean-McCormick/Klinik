#!/usr/bin/env python3
"""Build a reproducible SHA-256 manifest for the deliverable source tree.

The manifest deliberately excludes itself, caches, VCS metadata and generated binary
artifacts. Run it after contract/document validation so the hashes describe the exact
files being shipped.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {'.local', '.git', '.levelupdiag', '.pytest_cache', '__pycache__', '.venv', 'venv', 'dist', 'build', 'levelupdiag_zip_runs'}
EXCLUDED_FILES = {'manifest.json', '.coverage', 'SMARTDUMP_INDEX.txt', 'Launch_MULTiSmartDump.lnk'}
EXCLUDED_SUFFIXES = {'.pyc', '.pyo', '.zip', '.whl'}


def included(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    # Local maintenance utilities already excluded from Git; not shipped.
    if rel.as_posix() in {"GitSink.bat", "ZmartZnap.pyw"}:
        return False
    if (len(rel.parts)==5 and rel.parts[0] in {"preuves-2.7","preuves-2.8"}
        and rel.parts[1:4]==("native-workspace-observation","build","v9")
        and rel.name in {"state-snapshot.json","build-receipt.json"}):
        return path.is_file()
    if any(part in EXCLUDED_DIRS or part.endswith('.egg-info') for part in rel.parts[:-1]):
        return False
    if rel.name in EXCLUDED_FILES or rel.suffix in EXCLUDED_SUFFIXES:
        return False
    return path.is_file()


def main() -> None:
    files = []
    for path in sorted(ROOT.rglob('*'), key=lambda p: p.relative_to(ROOT).as_posix()):
        if not included(path):
            continue
        data = path.read_bytes()
        files.append({
            'path': path.relative_to(ROOT).as_posix(),
            'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest(),
        })
    payload = {
        'format': 'medikristal.delivery-manifest/2',
        'document_version': '2.9.1-qualification-candidate',
        'api_version': '2.9.1rc1',
        'files': files,
    }
    (ROOT / 'manifest.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({'files': len(files)}))


if __name__ == '__main__':
    main()
