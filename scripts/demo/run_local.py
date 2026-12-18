#!/usr/bin/env python3
"""Isolated loopback-only engineering demo using a fresh local SQLite store."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import secrets
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8010)
    parser.add_argument("--data", type=Path, default=ROOT / ".local" / "consolidation-demo")
    parser.add_argument("--index", type=Path, help="Existing read-only public reference index (optional)")
    parser.add_argument("--projection", type=Path, help="Derived read-only reference projection")
    parser.add_argument("--corpus-bridge-root",type=Path,help="Local read-only bridge observations")
    parser.add_argument("--kristal-workspace", type=Path, help="New local engineering Kristal workspace (optional)")
    parser.add_argument("--kristal-receipt-sha256", help="Pinned SHA-256 from the explicit Kit build")
    parser.add_argument("--pathos-medical", type=Path)
    parser.add_argument("--pathos-staging", type=Path)
    args = parser.parse_args()
    if bool(args.pathos_medical) != bool(args.pathos_staging):
        parser.error("Supply both pinned Pathos release directories or neither.")
    if args.pathos_medical and not (args.pathos_medical.is_dir() and args.pathos_staging.is_dir()):
        parser.error("Pathos release directory missing.")
    if not 1024 <= args.port <= 65535:
        parser.error("Port 1024–65535 requis.")
    data = args.data.resolve()
    data.mkdir(parents=True, exist_ok=True)
    if args.index and not args.index.is_file():
        parser.error("Index introuvable.")
    if args.projection and (not args.index or not args.projection.is_file()):
        parser.error("Projection ou index introuvable.")
    if bool(args.kristal_workspace)!=bool(args.kristal_receipt_sha256):
        parser.error("Workspace et empreinte du reçu Kristal requis ensemble.")
    env = os.environ.copy()
    env.update({
        "PYTHONPATH": str(ROOT / "backend"),
        "MEDIKRISTAL_DATABASE_URL":"sqlite+pysqlite:///"+str(data / "synthetic.sqlite").replace("\\","/"),
        "MEDIKRISTAL_AUTH_SECRET":secrets.token_urlsafe(48),
        "MEDIKRISTAL_ENV":"development",
        "MEDIKRISTAL_LOCAL_EPISODE_DEMO":"1",
        "MEDIKRISTAL_AUTO_CREATE_SCHEMA":"1",
        "MEDIKRISTAL_ALLOW_TEST_TOKEN":"0",
        "MEDIKRISTAL_BLOB_DIR":str(data / "blobs"),
        "MEDIKRISTAL_CORPUS_BRIDGE_ROOT":str(args.corpus_bridge_root.resolve()) if args.corpus_bridge_root else "",
        "MEDIKRISTAL_KRISTAL_WORKSPACE":str(args.kristal_workspace.resolve()) if args.kristal_workspace else "",
        "MEDIKRISTAL_KRISTAL_RECEIPT_SHA256":args.kristal_receipt_sha256 or "",
        "MEDIKRISTAL_REFERENCE_PROJECTION":str(args.projection.resolve()) if args.projection else "",
        "MEDIKRISTAL_PUBLIC_INDEX":str(args.index.resolve()) if args.index else "",
    })
    # Never inherit the optional Pathos feature flag or roots implicitly.
    env.update({"KLINIK_PATHOS_WORKSHOP":"0", "PATHOS_MEDICAL_ROOT":"", "PATHOS_STAGING_ROOT":""})
    if args.pathos_medical:
        env.update({"KLINIK_PATHOS_WORKSHOP":"1", "PATHOS_MEDICAL_ROOT":str(args.pathos_medical.resolve()), "PATHOS_STAGING_ROOT":str(args.pathos_staging.resolve())})
        subprocess.run([sys.executable,"-c","from medikristal.pathos_workshop import get_port; get_port(); print('Pinned Pathos inputs verified')"],env=env,cwd=ROOT,check=True)
        print("Pathos: http://127.0.0.1:%s/pathos-workshop" % args.port,flush=True)
        print("Temporary local review token (do not share; expires in one hour):",flush=True)
        subprocess.run([sys.executable,"-m","medikristal.token_cli","--tenant","00000000-0000-4000-8000-000000000001","--principal","pathos-local-review","--permission","pathos:review","--ttl","3600"],env=env,cwd=ROOT,check=True)
    # Do not carry arbitrary deployment config into the demo.
    for name in ("MEDIKRISTAL_INITIAL_CONFIGURATION","MEDIKRISTAL_CONTRACT_DIR","MEDIKRISTAL_FRONTEND_DIR"):
        env.pop(name,None)
    print(f"Klinik : http://127.0.0.1:{args.port}/studio",flush=True)
    print("Simulation uniquement; ne saisir aucune donnée personnelle.",flush=True)
    subprocess.run([sys.executable,"-c","from medikristal.db import Base,engine; Base.metadata.create_all(engine)"],
                   env=env,cwd=ROOT,check=True)
    worker = subprocess.Popen([sys.executable,"-m","medikristal.worker"],env=env,cwd=ROOT)
    try:
        return subprocess.call([sys.executable,"-m","uvicorn","medikristal.app:app",
                      "--host","127.0.0.1","--port",str(args.port),"--no-proxy-headers"],env=env,cwd=ROOT)
    finally:
        worker.terminate()
        try: worker.wait(timeout=5)
        except subprocess.TimeoutExpired: worker.kill();worker.wait()


if __name__ == "__main__":
    try: sys.exit(main())
    except KeyboardInterrupt: sys.exit(130)
