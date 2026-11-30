# CDA 5106 Project 2 - Optional CPU-only starter

Choose **one** track. For Tracks A and B, use Python 3.9+ standard library only; no GPU or paid API.

**Track A - Multi-replica request routing** (all required lectures completed by Oct 21):
```
cd router_track
python -m unittest test_router.py
python run.py
```
Modify `student_router` in `policies.py`. Compare to round-robin and least-backlog across `balanced`, `hot_prefix`, and `bursty` traces.

The custom routing idea and experiment plan are documented in [router_track/DESIGN.md](router_track/DESIGN.md).
The implemented rule prefers idle replicas, then matching prefixes within a backlog threshold (default 25 ms).
To select a threshold and preserve its results, run `python3 run.py --threshold-ms 25 --output router_results_x25.csv` from `router_track/`.

Model assumptions: each replica executes one request at a time (FIFO), no preemption; prefix caching reduces the simulated prefill time, and the `projected_prefixes` field includes earlier queued requests that will complete before this request starts. It is an estimate of future reuse, not an observation of physical KV residency. This model has no GPU concurrency, distributed KV movement, or network latency.

**Track B - Tool-execution/agent-sandbox scheduler** (self-contained model; relevant lecture occurs Nov 18):
```
cd tool_track
python -m unittest test_tools.py
python run.py
```
Modify `student_tool_policy`. Compare to FCFS and shortest execution across `repeated_tools`, `mixed_tools`, and `bursty_tools`.

Model assumptions: each request is one independent tool invocation; workers are non-preemptive, and switching tool families incurs `setup_ms`. When the same worker repeats the same tool type, it is warm with zero setup. No model inference, multi-turn correctness, actual sandbox provisioning, or security behavior is represented.

**Track C - Post-training system extension** (optional): reuse Lab 3 after Nov 4, but change a NEW mechanism or workload dimension beyond Lab 3. No dedicated Project 2 code is provided for Track C.

For any track, define your OWN systems hypothesis, mechanism, two baselines, at least three controlled workload conditions, one ablation/sensitivity, and a specific limitation. The supplied default `student_*` functions are baselines, NOT novel contributions.

**REPORT ONLY**: submit one PDF to Webcourses, with sufficient pseudocode/experiment settings/results to reproduce. No code upload, proposal, or presentation is required.
