import argparse
import csv
import json
import math
from functools import partial
from pathlib import Path

from simulator import run_router
from policies import DEFAULT_THRESHOLD_MS, round_robin, least_backlog, student_router


def main():
    parser = argparse.ArgumentParser(description='Compare replica routing policies.')
    parser.add_argument('--threshold-ms', type=float, default=DEFAULT_THRESHOLD_MS,
                        help='Maximum extra backlog allowed for prefix reuse (default: 25).')
    parser.add_argument('--output', default='router_results.csv',
                        help='Destination CSV (default: router_results.csv).')
    args = parser.parse_args()
    if not math.isfinite(args.threshold_ms) or args.threshold_ms < 0:
        parser.error('--threshold-ms must be finite and nonnegative')

    student = partial(student_router, threshold_ms=args.threshold_ms)
    rows = []
    for trace in ('balanced', 'hot_prefix', 'bursty'):
        with Path(__file__).with_name(f'{trace}.json').open(encoding='utf8') as f:
            jobs = json.load(f)
        for name, fn in [('round_robin', round_robin),
                         ('least_backlog', least_backlog), ('student', student)]:
            row = {'trace': trace, 'policy': name,
                   'threshold_ms': args.threshold_ms if name == 'student' else '',
                   **run_router(jobs, fn)}
            rows.append(row)
            print(trace, name, 'p95_ttft_ms=', row['p95_ttft_ms'],
                  'throughput_req_s=', row['throughput_req_s'],
                  'prefix_hit_rate=', row['prefix_hit_rate'])
    with open(args.output, 'w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print('Wrote', args.output)


if __name__ == '__main__':
    main()
