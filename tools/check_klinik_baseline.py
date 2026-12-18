"""Read-only comparison of installed Klinik with the exact owner-provided snapshot.
Reports only known source members; Git status separately covers untracked changes.
"""
from pathlib import Path
import sys,argparse,json,hashlib

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    data=json.loads((Path(__file__).resolve().parents[1]/"docs/consolidation-lineage.json").read_text(encoding="utf-8"))
    states=[]
    for r in data["entries"]:
        h=r["klinik_sha256"]
        if h is None:continue
        path=a.root/r["path"]
        # Check specifically known source files; never enumerate or read patient content.
        if not path.is_file():s="missing"
        else:
            with path.open("rb") as f:s="unchanged" if hashlib.file_digest(f,"sha256").hexdigest()==h else "changed"
        states.append({"path":r["path"],"status":s})
    from collections import Counter
    counts=dict(Counter(x["status"] for x in states))
    with a.output.open("x",encoding="utf-8") as f:json.dump({"counts":counts,"differences":[x for x in states if x["status"]!="unchanged"],"scope":"known snapshot source only; Git check separately"},f,indent=2)
    print(counts)
