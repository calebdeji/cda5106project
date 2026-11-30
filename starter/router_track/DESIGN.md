# Replica routing with a backlog threshold

This Track A design sends requests to idle replicas first. When all replicas
are busy, it prefers a replica with a matching saved prefix only if its extra
queue delay is within a configurable threshold. The goal is to balance prefix
reuse against waiting time.

## Problem and hypothesis

Round robin ignores both outstanding work and prefix reuse. Least backlog
chooses the shortest wait but can miss a chance to avoid repeated prompt work.
Always chasing a matching prefix can concentrate requests on a busy replica.

Hypothesis: allowing prefix reuse within a limited amount of extra backlog
will reduce p95 time to first token on workloads with repeated prefixes,
compared with round robin and least backlog. During bursts, a smaller threshold
may protect latency better than a larger threshold. These predictions require
experimental evaluation.

## Inputs and output

The policy receives the incoming request's `prefix` and each replica's
`queued_work_ms` and `projected_prefixes`. It returns an integer index into the
replica state list. Queue size means unfinished work in milliseconds, rather
than the number of requests, because request durations vary.

The knob `threshold_ms`, called X below, is the maximum extra backlog the policy
will accept relative to the shortest backlog at the moment of routing. It must
be finite and nonnegative. The initial default is 25 ms, a starting setting
rather than a measured optimum.

## Decision rule

1. If any replicas have zero queued work, consider only those idle replicas.
2. Otherwise, find the minimum backlog B. Consider only replicas with backlog
   less than or equal to B + X.
3. If any considered replicas have the request's matching projected prefix,
   choose the one with the least backlog.
4. If no considered replica matches, choose the considered replica with the
   least backlog. This also achieves the global minimum backlog.
5. Break any remaining tie using the lowest replica index.

```text
idle = replicas with zero queued work
if idle is not empty:
    candidates = idle
else:
    B = smallest backlog among all replicas
    candidates = replicas with backlog <= B + X

matching = candidates whose projected prefixes contain the request prefix
if matching is not empty:
    return replica in matching with smallest (backlog, index)
return replica in candidates with smallest (backlog, index)
```

The idle preference is strict: a busy replica cannot win against an idle
replica, even if only the busy replica has a matching prefix. Every replica is
compared with the global minimum backlog, avoiding ambiguous pairwise tests.
At X = 0, prefix reuse can still break ties between equally short backlogs, so
this setting is not necessarily identical to the least-backlog baseline.

## Worked example

Assume every replica is busy and the incoming request needs prefix P.

| Replica index | Backlog in ms | Matching prefix P |
| --- | ---: | --- |
| 0 | 100 | No |
| 1 | 120 | Yes |
| 2 | 300 | Yes |

With X = 30 ms, choose replica 1: its extra 20 ms is allowed. With X = 10 ms,
choose replica 0. Replica 2 is outside the allowed range in both cases. These
are illustrative routing decisions, not performance measurements.

## Implementation and verification

`policies.py` implements the rule in `student_router`. Its optional keyword
argument `threshold_ms` preserves the simulator's existing two-argument policy
interface. `run.py` exposes that setting and records it in the student rows of
the result CSV. The simulator and the two baseline policies retain their
existing behavior.

From `starter/router_track`, run:

```bash
python3 -m unittest test_router.py
python3 run.py --threshold-ms 25 --output router_results_x25.csv
```

The tests cover idle preference, prefix preference, threshold boundaries,
fallback selection, deterministic ties, a single replica, and invalid thresholds.
The runner compares all three policies on all three supplied traces.

## Planned evaluation

Compare against round robin and least backlog using identical requests,
three replicas, and three prefix-cache entries per replica. Use `balanced`,
`hot_prefix`, and `bursty`; each supplied trace contains 72 requests. These
fixed traces require no random seed unless additional randomness is introduced.

Measure p95 time to first token in milliseconds and throughput in requests
per second. Use prefix hit rate as supporting evidence for whether reuse
explains the results. The runner also records p95 completion latency and the
number of completed requests. All 72 requests should finish in each run.

For the sensitivity experiment, try X = 0, 10, 25, 50, and 100 ms, keeping all
other settings fixed. Use a separate output filename for each value because
the runner overwrites its destination CSV. Report the sweep rather than only
the best threshold. Keep 25 ms labeled as the initial setting unless a separate
tuning procedure is defined.

Explain whether increasing X raises cache hits, whether those hits improve
latency or throughput, and where extra queue delay outweighs saved prompt work.

## Tradeoffs and limitations

The threshold bounds extra backlog at each routing decision. It does not
guarantee a maximum response time, a p95 improvement, or equal load across
replicas. The policy does not reorder requests inside a replica; the simulator
serves them in FIFO order without preemption.

Always choosing an idle replica can discard useful reuse on a slightly busy
replica. A large threshold can increase queue delay, while a small threshold
can sacrifice cache hits. This fixed threshold also does not adapt to how much
prompt processing a particular cache hit would save.

The cache information is projected after earlier queued jobs finish; it is not
a measurement of instantaneous GPU cache residency. Results describe a CPU
simulation with one request executing at a time per replica. The model excludes
GPU batching, network delays, distributed cache movement, and real model quality.

## Contribution relative to the starter

The starter's student policy was identical to least backlog. This design adds
strict idle preference, prefix preference within a configurable backlog range,
and deterministic tie handling. It is a custom policy for comparison with the
provided baselines; broader research novelty would require a literature review.
