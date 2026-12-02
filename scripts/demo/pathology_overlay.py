"""Run the fictional Klinik overlay without a server or database."""
import argparse
import json
from pathlib import Path
from medikristal.pathology_overlay import project

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observe', action='append', default=[], metavar='FEATURE=STATE')
    parser.add_argument('--threshold', type=float, default=.01)
    args = parser.parse_args()
    reference = json.loads((Path(__file__).resolve().parents[2] / 'examples/pathology-synthetic.json').read_text(encoding='utf-8'))
    print(json.dumps(project(reference, dict(item.split('=', 1) for item in args.observe), args.threshold), ensure_ascii=False, indent=2))
