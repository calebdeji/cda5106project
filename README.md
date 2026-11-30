# CDA 5106 Project 2 Replica Routing

A CPU-only study of how to route incoming requests across three copies of a model, called replicas. The project investigates a tradeoff: a replica with a shorter queue can start sooner, while a replica with a matching cached prompt prefix can reuse saved processing work.

This implementation follows **Track A** of the [Project 2 assignment](Project2_Final_AI_Infrastructure_Research.docx). It compares a custom routing rule with round robin and least backlog using the supplied Python simulator.

## Routing rule

The custom policy is implemented in [`student_router`](starter/router_track/policies.py). It uses a configurable threshold, **X**, measured in milliseconds:

1. If any replicas are idle, consider only those replicas.
2. If all replicas are busy, find the shortest backlog and consider replicas whose backlog is at most X milliseconds longer.
3. Among the eligible replicas, prefer one with the request's matching cached prefix.
4. If several eligible replicas match, choose the one with the shortest backlog. If none matches, choose the shortest backlog overall.
5. Break remaining ties using the lowest replica index.

For example, suppose one replica has 100 ms of queued work without a matching prefix, and another has 120 ms with a match. With X = 25 ms, the router accepts the extra 20 ms and chooses the matching replica. With X = 10 ms, it chooses the shorter queue. An idle replica always takes priority over a busy replica.

The initial threshold is **25 ms**. The threshold limits extra queue delay at the routing decision; it does not guarantee a maximum response time. See the [design notes](starter/router_track/DESIGN.md) for the hypothesis and pseudocode.

## Run the experiments

Use Python **3.9 or newer**. The simulator needs only Python's standard library; no GPU, paid API, or model download is required.

From the repository root, run the correctness checks and a single threshold:

```bash
cd starter/router_track
python3 -m unittest -v test_router.py
python3 run.py --threshold-ms 25 --output router_results_x25.csv
```

Each run compares the custom policy with both baselines across all three workloads, producing nine result rows.

To run the complete threshold sweep from the repository root:

```bash
bash starter/router_track/run_thresholds.sh
```

The script tests **10, 25, 50, 100, 500, 1000, and 2000 ms**. Results are saved in `starter/router_track/` as `router_results_x10.csv`, `router_results_x25.csv`, and so on. Existing files with those names are overwritten.

## Baselines and workloads

**Round robin** distributes requests cyclically across the replicas. **Least backlog** chooses the replica with the smallest amount of unfinished work in milliseconds.

Each supplied workload contains 72 requests:

| Workload | Request pattern | What it tests |
| --- | --- | --- |
| `balanced` | Regular arrivals every 42 ms, cycling through eight prefixes | Routing under steady traffic with competing cached prefixes |
| `hot_prefix` | Regular arrivals every 42 ms, repeating two prefixes | Frequent opportunities to reuse saved prompt work |
| `bursty` | Six groups of 12 requests, with 10 ms spacing inside each group | Routing when arrivals build up queues |

Every comparison uses three replicas and a cache capacity of three prefixes per replica. Prompt and output length mixes also differ between traces, so differences between workloads cannot be attributed to arrival timing alone. Within each workload, inputs and resources stay fixed across policies and threshold settings.

## Metrics and findings

- **p95 time to first token (TTFT):** the simulated time from arrival until the response begins that approximately 95% of requests meet or beat. Lower is better.
- **p95 completion latency:** the corresponding time until the whole response finishes. Lower is better.
- **Throughput:** completed requests per second over the full simulated run, including the time needed to finish queued requests after the last arrival. Higher is better.
- **Prefix hit rate:** the percentage of requests that reuse a matching cached prefix.

Selected results on the **bursty** workload:

| Policy | Threshold (ms) | p95 TTFT (ms) | Throughput (requests/s) | Prefix hits |
| --- | ---: | ---: | ---: | ---: |
| Round robin | — | 1,438 | 24.5399 | 0.00% |
| Least backlog | — | 1,382 | 25.9553 | 29.17% |
| Custom rule | 25 | 1,320 | 26.5683 | 51.39% |
| Custom rule | 50 | 1,262 | 27.2315 | 69.44% |
| Custom rule | 100 | 1,250 | 27.1698 | 79.17% |
| Custom rule | 1,000 | 1,404 | 24.3079 | 88.89% |

On this trace, **50 ms gives the highest tested throughput**, while **100 ms gives the lowest tested p95 TTFT**. At 1,000 ms, more cache hits come with worse latency and throughput than least backlog: the router accepts too much extra queue delay and distributes processing work less evenly.

On `balanced`, large thresholds increase p95 TTFT with little throughput benefit. On `hot_prefix`, every tested threshold matches least backlog on p95 TTFT, throughput, and prefix hit rate because the baseline already captures most reuse.

The main finding is that **prefix reuse helps when the extra waiting is small enough**. These results come from three fixed traces and do not establish a universally best threshold. The full sensitivity results are in the seven CSV files.

## File guide

| File or directory | Purpose |
| --- | --- |
| [Assignment document](Project2_Final_AI_Infrastructure_Research.docx) | Instructor's project requirements |
| [Starter README](starter/README.md) | Original track descriptions and simulator assumptions |
| [Design notes](starter/router_track/DESIGN.md) | Routing idea, worked example, and experiment plan |
| [policies.py](starter/router_track/policies.py) | Custom routing rule and baseline policies |
| [simulator.py](starter/router_track/simulator.py) | Supplied queue and prefix-cache simulation |
| [run.py](starter/router_track/run.py) | Runs the comparisons and writes a result CSV |
| [run_thresholds.sh](starter/router_track/run_thresholds.sh) | Runs all seven threshold settings |
| [test_router.py](starter/router_track/test_router.py) | Basic simulator and routing-rule checks |
| `starter/router_track/*.json` | Three fixed input traces |
| `starter/router_track/router_results_x*.csv` | Saved experiment results |

The starter also contains Track B tool-scheduling files; this project evaluates Track A.

## Report files

The report is prepared locally in `report/`, with `project2_report.tex` as the editable source, `references.bib` as the bibliography, and `project2_report.pdf` as the compiled report. Include that optional directory separately if the report should also be available on GitHub.

When the report source is present, rebuild it from the repository root with:

```bash
bash report/build_report.sh
```

The build validates the saved results and generates tables and plots before compiling the PDF. It additionally requires a LaTeX installation with `pdflatex`, BibTeX, Latin Modern, Natbib, and PGFPlots. These tools are not required to run the routing experiments.

## Simulation limitations

Each replica processes one request at a time in FIFO order without preemption. Cache information describes the prefixes expected after earlier queued requests finish, rather than instantaneous GPU cache contents. The timing model is synthetic and excludes GPU batching, network delays, cache transfers, and real model output quality.

The custom rule changes routing decisions. The supplied simulator and baseline policies retain their original behavior.
