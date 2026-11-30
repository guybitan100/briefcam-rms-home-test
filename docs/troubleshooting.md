# Nightly regression: intermittent failure in 20% of executions

## Collect and classify
Start by preserving the first failure rather than rerunning blindly. Correlate run ID, Git SHA, image digest, test ID, seed, environment and agent ID, deployment version, timestamps, attempts, JUnit, stack traces, screenshots, API status and latency, CPU, memory, disk, network, DNS and browser/driver versions. Compare failed and successful runs from the same revision; check if failures cluster by time, runner, environment or resource saturation.

* Product defect: reproducible with the same inputs outside the test framework or supported by application traces, invariant violations or incorrect API data.
* Automation defect: incorrect assertions, brittle selectors, timing races, shared fixtures or cleanup problems; reproduce under controlled conditions and inspect test code.
* Infrastructure defect: correlated failures across unrelated tests, agent eviction, connection errors, DNS failures, OOM or saturated resources; compare a clean runner and resource telemetry.
* Unknown: label as unknown rather than guessing. Assign owner and collect more evidence.

## Prioritize hypotheses
1. Compare failed runs against healthy runs, including concurrency and agent pressure. Reproduce with the same commit, dataset and seed, then vary one dimension at a time.
2. Inspect synchronization and shared state; run failing tests serially and independently, then at normal parallelism. Compare with resource metrics.
3. Examine recent changes and dependency versions. Use controlled fault injection locally only to test hypotheses. Rank by impact, frequency and evidence; document causal proof and verify the fix over multiple comparable nights.

## Operational metrics
First-attempt run success rate = successful first attempts / completed first attempts. Track rerun recovery rate, per-test flaky failure rate (fail then pass on same revision/environment), infrastructure-error rate, p95 pipeline and test duration, queue wait, agent availability, resource saturation, and MTTR. Segment by runner/environment, revision and test suite. Track canceled runs separately and preserve denominators.

## Two alerts (initial proposed thresholds; tune with baseline)
1. **Nightly reliability:** first-attempt run failure rate >10% over the latest 20 comparable completed runs (minimum 20). Notify RMS; inspect top failure clusters and recent changes, open incident/owner. Do not treat rerun as original success.
2. **Runner saturation:** memory utilization >90% for 10 consecutive minutes on a CI worker executing tests, or OOM kill detected. Notify on-call RMS; preserve logs, inspect competing workloads, reduce concurrency or replace runner. Tune per runner and avoid paging on short spikes.

## Improvements
Short term: preserve first-attempt artifacts, isolate test data, explicit waits, cap concurrency, quarantine only with owner and expiry, retry transient transport failures only, and report retries transparently. Long term: reproducible immutable images, ephemeral environments, resource budgets, contract checks, trace correlation, flake ownership and SLOs; automated TTL cleanup with safeguards; measure reliability weekly and remove quarantines after fixes. No dashboard required by assignment.
