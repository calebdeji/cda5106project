"""One required custom decision function; baselines provided."""

import math


DEFAULT_THRESHOLD_MS = 25

def round_robin(request, states):
    # Deterministic request ID ends in a decimal index.
    return int(request['id'].split('_')[-1]) % len(states)

def least_backlog(request, states):
    return min(range(len(states)), key=lambda i:(states[i]['queued_work_ms'], i))

def student_router(request, states, *, threshold_ms=DEFAULT_THRESHOLD_MS):
    """Choose an integer replica index [0, len(states)-1].

    Each state has: replica, queued_work_ms, pending_jobs,
    projected_prefixes (prefixes expected after queued jobs finish).
    Prefer idle replicas, then matching prefixes within threshold_ms of the
    shortest backlog. Break ties by backlog, then replica index.

    threshold_ms bounds extra queued work at the moment of routing; it does
    not bound total latency. See DESIGN.md for the hypothesis and algorithm.
    """
    if not math.isfinite(threshold_ms) or threshold_ms < 0:
        raise ValueError('threshold_ms must be finite and nonnegative')

    idle = [i for i, state in enumerate(states)
            if state['queued_work_ms'] == 0]
    if idle:
        candidates = idle
    else:
        shortest_backlog = min(state['queued_work_ms'] for state in states)
        candidates = [i for i, state in enumerate(states)
                      if state['queued_work_ms'] - shortest_backlog <= threshold_ms]

    matching = [i for i in candidates
                if request['prefix'] in states[i]['projected_prefixes']]
    return min(matching or candidates,
               key=lambda i: (states[i]['queued_work_ms'], i))
