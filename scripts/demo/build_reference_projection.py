#!/usr/bin/env python3
"""Build a separate local reference projection without touching the source."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"backend"))
from medikristal.reference_projection import build,metadata,readonly,sha256_file

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--index",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--sha256")
    p.add_argument("--check",action="store_true",help="Verify a previously built projection and its source")
    a=p.parse_args()
    if a.check:
        with closing(readonly(a.out)) as db:
            data=metadata(db,a.index)
            digest=sha256_file(a.index)
            if digest!=data["source_sha256"] or (a.sha256 and digest.casefold()!=a.sha256.casefold()):
                raise ValueError("Empreinte source incorrecte.")
            if db.execute("PRAGMA quick_check").fetchone()[0]!="ok":
                raise ValueError("Projection SQLite invalide.")
    else:
        data=build(a.index,a.out,a.sha256)
    print(json.dumps(data,ensure_ascii=False,indent=2))
