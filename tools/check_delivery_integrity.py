#!/usr/bin/env python3
"""Read-only verification of shipped Klinik source hashes and pinned SBOM.

No application imports, database, network access, generated output writes, or
medical-domain validation. This verifies source-package integrity only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePath

from build_manifest import ROOT, included
from build_sbom import _parse_lock, build_payload


def display_path(path: PurePath, root: PurePath) -> str:
    """Diagnostics use the same slash-separated names as the delivery manifest."""
    return path.relative_to(root).as_posix()


def compare_frontends(root: Path) -> list[str]:
    """Check the standalone and embedded distributions before reporting missing prerequisites."""
    first = root / 'frontend'
    second = root / 'backend/klinik/_assets/frontend'
    errors = []
    def inventory(folder):
        found = {}
        if not folder.is_dir() or folder.is_symlink() or getattr(folder, 'is_junction', lambda: False)():
            errors.append(f'invalid frontend directory: {display_path(folder, root)}')
            return found
        for member in sorted(folder.rglob('*'), key=lambda item: item.as_posix()):
            if member.is_symlink() or getattr(member, 'is_junction', lambda: False)():
                errors.append(f'linked frontend resource: {display_path(member, root)}')
            elif member.is_file() and not member.name.startswith('.'):
                found[member.relative_to(folder).as_posix()] = member
        return found
    a, b = inventory(first), inventory(second)
    for rel in sorted(a.keys() | b.keys() | {'index.html'}):
        if rel not in a or rel not in b:
            errors.append(f'frontend mirror missing resource: {rel}')
        elif a[rel].read_bytes() != b[rel].read_bytes():
            errors.append(f'frontend mirror mismatch: {rel}')
    return errors


def inspect_delivery(root: Path = ROOT) -> list[str]:
    issues = compare_frontends(root)
    manifest_path = root / 'manifest.json'
    sbom_path = root / 'sbom.cdx.json'
    lock_path = root / 'backend/requirements.lock'
    for path in (manifest_path, sbom_path, lock_path):
        if not path.is_file():
            issues.append(f'missing required delivery artifact: {display_path(path, root)}')
    if not manifest_path.is_file() or not sbom_path.is_file():
        return issues
    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        sbom = json.loads(sbom_path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        return issues + [f'invalid delivery JSON: {exc}']
    if not isinstance(manifest, dict) or not isinstance(sbom, dict):
        return issues + ['delivery manifest and SBOM must be JSON objects']
    if root.resolve() != ROOT.resolve():
        return issues + ['cannot attest an alternate source root with the canonical delivery builders']
    if manifest.get('format') != 'klinik.delivery-manifest/2':
        issues.append('unsupported delivery-manifest format')
    metadata = sbom.get('metadata')
    component = metadata.get('component') if isinstance(metadata, dict) else None
    if not isinstance(component, dict) or not component.get('version') or manifest.get('api_version') != component['version']:
        issues.append('API version and SBOM application version disagree')
    actual = {
        p.relative_to(root).as_posix(): {
            'path': p.relative_to(root).as_posix(),
            'bytes': p.stat().st_size,
            'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
        }
        for p in root.rglob('*') if included(p)
    }
    entries = manifest.get('files', [])
    if not isinstance(entries, list):
        issues.append('manifest files must be an array')
        entries = []
    declared: dict[str, dict] = {}
    for record in entries:
        if not isinstance(record, dict) or not isinstance(record.get('path'), str):
            issues.append('manifest contains an invalid member')
            continue
        rel = record['path']
        path = Path(rel)
        if path.is_absolute() or '..' in path.parts or not (root / path).resolve().is_relative_to(root.resolve()):
            issues.append(f'unsafe manifest path: {rel}')
            continue
        if rel in declared:
            issues.append(f'duplicate manifest entry: {rel}')
        else:
            declared[rel] = record
    for extra in sorted(set(declared) - set(actual)):
        issues.append(f'manifest declares missing or excluded source: {extra}')
    for missing in sorted(set(actual) - set(declared)):
        issues.append(f'unlisted source file: {missing}')
    for key in sorted(set(actual) & set(declared)):
        if actual[key] != declared[key]:
            issues.append(f'hash or size mismatch: {key}')
    if not lock_path.is_file():
        return issues
    try:
        # The canonical builder defines exactly the lock syntax and SBOM layout.
        # Both derive only from owner source files: no dependency installation.
        # Its fixed ROOT is equal to this checkout when running from this repo.
        expected = build_payload(_parse_lock())
        if expected != sbom:
            issues.append('CycloneDX SBOM differs from exact dependency lock metadata')
    except (OSError, ValueError, SystemExit) as exc:
        issues.append(f'unable to verify dependency lock and SBOM: {exc}')
    return issues


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--frontends-only', action='store_true',
                        help='Only compare the two present frontend trees. No manifest, lock or SBOM verdict.')
    args = parser.parse_args(argv)
    problems = compare_frontends(ROOT) if args.frontends_only else inspect_delivery(ROOT)
    for item in problems:
        print('FAIL:', item)
    if problems:
        return 1
    if args.frontends_only:
        print('PASS: frontend mirrors match on the files present (no delivery integrity verdict)')
    else:
        print('PASS: full delivery source set, SHA-256 manifest and pinned SBOM agree (engineering evidence only)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
