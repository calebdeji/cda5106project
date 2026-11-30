"""A synthetic, non-preemptive, 2-worker tool-execution scheduling model."""
import math


def pct(xs, p):
    return sorted(xs)[max(0, math.ceil(p*len(xs)/100)-1)]


def run_tools(jobs, selection_fn, *, workers=2):
    if not jobs or workers<1: raise ValueError('nonempty trace, workers >= 1 required')
    arrivals=sorted(enumerate(jobs),key=lambda p:(p[1]['arrival_ms'],p[0]))
    ready=[{'available_ms':0,'tool':None,'busy_ms':0} for _ in range(workers)]
    waiting=[]; idx=0; finish_times=[]; cold=0; setup_time=0; completion=[]
    for _ in range(len(arrivals)):
        worker=min(range(workers),key=lambda k:(ready[k]['available_ms'],k))
        now=ready[worker]['available_ms']
        while idx<len(arrivals) and arrivals[idx][1]['arrival_ms']<=now:
            waiting.append(dict(arrivals[idx][1])); idx+=1
        if not waiting:
            now=max(now,arrivals[idx][1]['arrival_ms'])
            while idx<len(arrivals) and arrivals[idx][1]['arrival_ms']<=now:
                waiting.append(dict(arrivals[idx][1]));idx+=1
        # A policy chooses from jobs arrived by the next worker dispatch.
        chosen=selection_fn(tuple(waiting), ready[worker]['tool'], now)
        identifiers=[x['id'] for x in waiting]
        if chosen not in identifiers: raise ValueError('policy must select waiting job ID')
        job=waiting.pop(identifiers.index(chosen))
        is_cold=ready[worker]['tool']!=job['tool_type']
        setup=(job['setup_ms'] if is_cold else 0)
        cold+=int(is_cold);setup_time+=setup
        duration=setup+job['execute_ms']
        finish=now+duration
        ready[worker]['available_ms']=finish
        ready[worker]['busy_ms']+=duration
        ready[worker]['tool']=job['tool_type']
        finish_times.append(finish)
        completion.append(finish-job['arrival_ms'])
    start=min(r['arrival_ms'] for r in jobs)
    span=max(finish_times)-start
    return {'completed':len(jobs), 'throughput_jobs_s':round(1000*len(jobs)/span,4),
            'p95_completion_ms':pct(completion,95),'mean_completion_ms':round(sum(completion)/len(completion),3),
            'cold_start_count':cold, 'total_setup_ms':setup_time,
            'worker_utilization':round(sum(x['busy_ms'] for x in ready)/(workers*span),4),
            'makespan_ms':span}
