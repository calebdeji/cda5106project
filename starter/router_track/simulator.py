"""Simple sequential-per-replica discrete-event routing model (not a real GPU)."""
import math
from collections import OrderedDict


def pct(vals, p):
    return sorted(vals)[max(0, math.ceil(p * len(vals) / 100) - 1)]


def run_router(requests, choice_fn, *, replicas=3, cache_entries=3):
    """Each replica has a FIFO server; only a request's arrival selects a replica.

    State exposed at each arrival includes projected cache prefixes after all
    requests already queued on that replica. This makes projected cache-aware
    routing easy to study, but differs from actual instantaneous hardware cache.
    """
    if not requests or replicas < 1:
        raise ValueError('nonempty trace and positive replica count required')
    servers = [{'available_ms': 0, 'planned_cache': OrderedDict(), 'jobs': []}
               for _ in range(replicas)]
    ttfts = []; latencies = []; hits = 0; jobs = []
    first = min(r['arrival_ms'] for r in requests)
    for index, r in sorted(enumerate(requests), key=lambda x:(x[1]['arrival_ms'], x[0])):
        now = r['arrival_ms']
        states = [{'replica':i,
                   'queued_work_ms': max(0, s['available_ms'] - now),
                   'projected_prefixes': tuple(s['planned_cache']),
                   'pending_jobs': sum(int(f > now) for f in s['jobs'])}
                  for i, s in enumerate(servers)]
        selected = choice_fn(dict(r), states)
        if type(selected) is not int or not (0 <= selected < replicas):
            raise ValueError('policy must return an integer replica index in range')
        s = servers[selected]
        hit = r['prefix'] in s['planned_cache']
        hits += int(hit)
        if hit: s['planned_cache'].move_to_end(r['prefix'])
        effective_prompt = r['prompt_tokens'] - (r['prefix_tokens'] if hit else 0)
        prefill = 10 + math.ceil(effective_prompt/64) * 12
        decode = r['output_tokens'] * 8
        start = max(now, s['available_ms'])
        finish = start + prefill + decode
        s['available_ms'] = finish
        s['jobs'].append(finish)
        ttfts.append(start + prefill - now)
        latencies.append(finish - now)
        if cache_entries:
            s['planned_cache'][r['prefix']] = True
            s['planned_cache'].move_to_end(r['prefix'])
            while len(s['planned_cache']) > cache_entries:
                s['planned_cache'].popitem(last=False)
        jobs.append({'id':r['id'], 'replica':selected, 'start_ms':start, 'finish_ms':finish, 'prefix_hit':hit})
    last = max(s['available_ms'] for s in servers)
    return {'completed':len(requests), 'throughput_req_s':round(1000*len(requests)/(last-first),4),
            'p95_ttft_ms':pct(ttfts,95),'p95_latency_ms':pct(latencies,95),
            'prefix_hit_rate':round(hits/len(requests),4),
            'max_replica_jobs':max(len(s['jobs']) for s in servers),
            'makespan_ms':last-first}
