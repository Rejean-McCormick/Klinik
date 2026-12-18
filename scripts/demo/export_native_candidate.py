#!/usr/bin/env python3
"""Export the built-in synthetic graph candidate, not a registered release."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"backend"))
from medikristal import knowledge, synthetic as syn
from medikristal.native_candidate import candidate
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    files=candidate(knowledge.select_release(syn.models(),syn.protocols()))
    a.out.mkdir(parents=True,exist_ok=False)
    for name,data in files.items():
        (a.out/name).write_bytes(data)
    print(a.out)
