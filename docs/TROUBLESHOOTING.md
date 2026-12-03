# B8 · Troubleshooting & Observability: the 20% nightly failure

> *The nightly regression pipeline fails in about 20% of executions. Different tests fail each time, and a rerun usually passes. The team is losing confidence in the results.*

**Working hypothesis.** When *different* tests fail and a *rerun of the same commit* passes, a product defect is the least likely cause. A product regression fails the same tests on every run of that commit. The pattern points to a shared, time-dependent cause: the environment, infrastructure or a dependency, or automation that is not isolated (ordering, shared state, timing). The goal is to prove which, with data, before changing anything.

## 1. What I collect first

For the **last 30-60 nightly runs, red and green alike**, so that failures can be compared with a baseline:

| Evidence | Why | Where it comes from in this repo |
|---|---|---|
| JUnit per run: test, status, duration, failure message | Which tests fail, how often, and with what error | `junit.xml` in every `rms-results-*` artifact |
| Run metadata: commit SHA, image digest, seed, agent or runner, start time, duration | Did the code, image, data or host change between a red run and its green rerun? | `workflow-summary.json`, `PIPELINE_RUN_ID`, `SOURCE_REVISION`, image digest in the step summary |
| Application and test logs, browser screenshots on failure | The actual error, not only the assertion | `application.log`, `pytest.log`, `test-console.log`, `screenshots/*-failure.png` |
| Agent resources during the run: CPU, memory, `/dev/shm`, disk, network errors | Chrome crashes and timeouts under resource pressure | Runner or ACI metrics (Azure Monitor), `docker stats` |
| Dependency health at run time: API latency and status codes (429/5xx), DNS | External services that fail intermittently | Request logging in `rms.api`, retry counters |
| What else runs at that hour: backups, other pipelines on the same agents, deployments | Nightly contention is the classic cause | CI schedule, infrastructure calendar |

The first concrete step: run `python -m rms.flaky history/*/junit.xml`, or the **RMS reliability report** workflow, which downloads the JUnit files of recent runs automatically. It gives the red-run rate, flaky tests ranked by failure rate, and **failure signatures**: messages with timestamps, ports, IDs and URLs removed, grouped together. If one signature such as `ReadTimeout ... after <n>s` or `chrome not reachable` spans many different tests, there is one shared cause, not twenty flaky tests.

## 2. Product, automation or infrastructure?

| Signal | Product defect | Automation defect | Infrastructure / environment |
|---|---|---|---|
| Rerun of the **same commit and image** | Fails again | Often passes | Often passes |
| Which tests | Same test(s), related to a change | Same few tests, intermittently | Different tests, at random |
| Correlates with | A commit (bisectable) | Test order, seed, parallelism, a test's own timing | Time of day, agent, host load, dependency latency |
| Typical error | Wrong value or status from the product | `StaleElement`, fixed `sleep`, element-not-found, shared state, order dependency | Timeouts, connection reset, DNS, 429/503, OOM, `chrome not reachable`, disk full |
| Reproduces locally | Yes, deterministically | Under stress or with `pytest -p random-order` / `--count` | Only on the CI agent or at that hour |

Discriminating experiments, cheapest first:
1. **Rerun the same image digest** with the same seed: the result changes only if the environment does, because code and data are fixed.
2. **Run the suite N times in a loop on one agent** with no code change (`pytest --count=20` or a matrix job). Any failure there is automation or environment, never product.
3. **Pin variables one at a time:** the same agent, a different hour, the suite alone (no parallel jobs), random test order. Whatever changes the failure rate is the cause.
4. **Correlate failures with agent and time** from the run metadata. Clustering on one agent or one time window points to infrastructure.

## 3. Investigating and prioritising root causes

I rank candidates by **(share of red runs explained) × (cost of confirming)**, starting from the largest signature group:

1. **Resource contention on the agent:** Chrome needs shared memory (`--shm-size`; the default 64 MB crashes tabs), and the nightly window competes with other jobs. *Confirm:* failures correlate with load or agent; *fix:* dedicated or ephemeral agents, resource requests, `--shm-size=1g` (already used).
2. **External dependency instability:** rate limits (429), slow responses, DNS. *Confirm:* status codes and latency in logs; *fix:* bounded retries with backoff for idempotent calls only (`rms.api` does this), explicit timeouts, a stub or recorded responses for tests that are not about the dependency.
3. **Synchronisation in UI tests:** implicit waits or `sleep`, checking "page loaded" instead of the state you need. *Confirm:* failures cluster in UI tests with timeouts; *fix:* explicit waits for the exact condition (`ImagePage` waits for `complete && naturalWidth > 0`).
4. **Test isolation and data:** shared accounts or records, ordering assumptions, random data. *Confirm:* random-order runs; *fix:* per-test data, fixtures that clean up, a recorded seed (`RANDOM_SEED`) so a failure can be replayed exactly.
5. **Environment drift:** a different image or browser version on some agents. *Confirm:* compare the image digest and Chrome version in run metadata; *fix:* run one digest-pinned image everywhere (the pipeline pulls by digest).

A **product defect** found on the way jumps the queue: it is the one finding that blocks a release.

## 4. Metrics to monitor

| Metric | Definition | Target |
|---|---|---|
| **Pipeline red-run rate** | Red nightly runs ÷ all nightly runs, 7-day window | < 5% |
| **Flaky-test rate** | Tests that both passed and failed on the same commit ÷ tests executed (`rms.flaky`) | < 1% of tests |
| **Rerun pass rate** | Red runs that pass on rerun without a code change | Trending to 0; each one is a hidden flake |
| **Infrastructure failure share** | Failures whose signature is a timeout, connection, OOM or browser crash ÷ all failures | Tracked, trending down |
| **Duration p50/p95** per run and per test | Execution time distribution | p95 stable; spikes precede timeouts |
| **Agent health** | CPU, memory, `/dev/shm`, disk, queue wait time | No saturation during the nightly window |
| **Dependency health** | API error rate (4xx/5xx/429) and latency p95 during runs | Within the dependency's SLO |
| **MTTR for a red nightly** | Time from failure until classified (product, automation or infrastructure) | < 1 working day |

## 5. Two alerts

| Alert | Threshold | Recommended action |
|---|---|---|
| **Nightly reliability breach** | Red-run rate > **10% over the last 10 nightly runs** (that is, ≥ 2 red), or any **consistently failing** test over 3 consecutive runs. This is what `rms.flaky --max-run-failure-rate` returns as exit 1. | Owner on duty runs the reliability report and opens a ticket with the top signature. A consistent failure goes to the product team with the commit range; a flaky signature goes to automation or infrastructure. A test that stays flaky after 48 h is quarantined (non-blocking, still reported) so the gate keeps meaning something. |
| **Infrastructure failure spike** | **≥ 3 failures with the same infrastructure signature** (timeout, connection refused or reset, 429/503, OOM, `chrome not reachable`) in one run, **or** agent memory > 90% or `/dev/shm` > 80% for 5 minutes during the nightly window. | Do not file product bugs for that run; mark it *infrastructure*. Check agent health and dependency status, drain the bad agent or reschedule the window, and rerun on a healthy agent. If it happens 3 nights in a row, it becomes a capacity or dependency ticket with an owner and a due date. |

## 6. Improvements

**Short term (this week): restore trust**
- Classify every red nightly (product, automation or infrastructure) and publish the classification next to the result.
- Run the reliability report after every nightly; quarantine tests above a 5% flake rate into a non-blocking job with an owner and a deadline.
- Retry only *infrastructure-signature* failures once, and record the retry: retries are a metric, never hidden.
- Capture full evidence on failure: logs, screenshot, browser console, run metadata (already published per run).

**Long term: make flakiness structurally hard**
- Ephemeral, identically built runners (one digest-pinned image, per-run Azure environment from `infra/`) so no state carries between nights.
- Isolate tests from external dependencies by default: contract-tested stubs for the third-party API, and a small dedicated live smoke suite.
- Keep flakiness history in a time series (JUnit to a dashboard: Grafana or Azure Monitor workbook) with the metrics above, reviewed weekly.
- A team flaky-test policy: a definition of done that includes waits and isolation, review of new UI tests for synchronisation, and a budget (< 1% flaky) enforced by the alert.
