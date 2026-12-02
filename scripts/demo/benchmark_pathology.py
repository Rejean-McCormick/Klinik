"""Measure the synthetic compiled projection (not clinical or end-to-end performance)."""
import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from medikristal.pathology_overlay import compile_reference, project_compiled

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--conditions', type=int, default=20_000)
    parser.add_argument('--repetitions', type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.conditions <= 100_000 or not 1 <= args.repetitions <= 20:
        parser.error('conditions 1..100000; repetitions 1..20')
    ref = json.loads((Path(__file__).resolve().parents[2] / 'examples/pathology-synthetic.json').read_text())
    base = ref['conditions']
    ref['conditions'] = [{**base[i % len(base)], 'id': str(i), 'branch': str(i // 20)} for i in range(args.conditions)]
    start = perf_counter()
    frozen = compile_reference(ref)
    compilation = (perf_counter() - start) * 1000
    timings = []
    for _ in range(args.repetitions):
        start = perf_counter()
        result = project_compiled(frozen, {'a':'present','b':'present'})
        timings.append((perf_counter()-start)*1000)
    print(json.dumps({'scope':'synthetic_only', 'conditions': args.conditions, 'branches':len(result['branches']), 'compilation_ms':compilation,'median_projection_ms':median(timings), 'counts':result['counts']}, indent=2))
