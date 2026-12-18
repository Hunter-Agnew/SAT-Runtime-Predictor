# SAT Runtime Predictor

[![Benchmark checks](https://github.com/Hunter-Agnew/SAT-Runtime-Predictor/actions/workflows/checks.yml/badge.svg)](https://github.com/Hunter-Agnew/SAT-Runtime-Predictor/actions/workflows/checks.yml) · [Raw timings](results/runs.csv) · [Metrics](results/metrics.json) · [Tests](tests/)

**How much can you tell about solver runtime before you start the solver?** I measured MiniSat22 on 840 synthetic Boolean satisfiability problems and tested three estimators using only variable count, clause count and their ratio.

At 150 variables, the median runtime rose from **0.12 ms** at a ratio of 3 to **23.96 ms** near 4.25, then fell to **3.63 ms** at 6. Adding clauses sometimes made the problem easier. The chart shows 20 independently generated formulas per cell.

![Median runtime by variable count and target clause density. The longest median is near 4.25 clauses per variable at 150 variables.](results/runtime.svg)

## Predicting unseen sizes

I trained on 560 formulas with 50, 70, 110 or 150 variables and held out all 280 formulas with 90 or 130 variables. This tests interpolation within one family of random 3-SAT formulas. All three estimators used the same split.

| Estimator | Median error factor ↓ | Within 2× ↑ | 90th percentile factor ↓ | Mean absolute error ↓ |
| --- | ---: | ---: | ---: | ---: |
| Constant median | 4.73× | 22.86% | 24.37× | 2.84 ms |
| Linear regression | 3.03× | 32.14% | 7.46× | 2.81 ms |
| Random forest | **2.16×** | **45.00%** | **5.39×** | **2.20 ms** |

Predicting half or twice the measured time gives the same 2× error factor. The forest performed best, yet **55% of its predictions missed by more than a factor of two**. Every formula within a cell has identical inputs to the model. It cannot distinguish a slow instance from a fast one in that cell.

## Reproduce the analysis

Use Python 3.12 on Linux. The first four commands create an isolated environment, install pinned packages and run the tests. The last command fits the estimators to the included timings without repeating the timing experiment.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements.txt
python -m unittest -v
python -m satbench.evaluate results/runs.csv
```

To collect a separate sample, choose a fresh file path. For a quick check use two repeats per cell. The published run used 20 repeats and seed 42.

```bash
python -m satbench.measure local.csv --repeats 2 --seed 42 --budget-ms 250
python -m satbench.evaluate local.csv
python -m satbench.chart local.csv > local.svg
```

## Design decisions

- **Sampling.** The [runner](satbench/measure.py) samples three distinct variable indices per clause and chooses each sign independently. Clause count is the target density times the number of variables, rounded to an integer. The grid runs in shuffled order. Each row includes the generation seed and a digest of the sorted formula.
- **Measurement.** Each formula gets a fresh process. Timing starts after the formula is loaded, immediately before the solver call. A parent process waits for the result and kills and reaps a stalled worker. The parent deadline includes message delivery and scheduling overhead. Startup has a separate 30-second limit. Worker errors abort the run.
- **Timeouts.** A timed-out row has a blank duration. The [evaluation](satbench/evaluate.py) assigns it the budget as a capped cost. A timeout does not determine satisfiability. The published run had 439 SAT, 401 UNSAT and zero timeouts. A separate [blocked-worker test](tests/test_measure.py) checks the deadline.
- **Modeling.** The estimators fit natural-log cost in milliseconds. Predictions are transformed back and capped at the budget. The forest uses 200 trees, at least five training rows per leaf and seed 42. Formula IDs, seeds, status and elapsed time are excluded from the features.
- **Limits.** Timings came from a Linux x86-64 environment with Python 3.12.16 and a reported Intel Xeon Platinum 8573C CPU. Short measurements are sensitive to scheduling and hardware. Only one timing per formula was collected. A different machine, solver or industrial verification workload could give different results.

## Project history

I started this work in Columbia University's E6863 Formal Verification course. The original notebook included the eventual SAT result in some regressions and checked elapsed time after a solver call returned. This independent rewrite removes that information leak, enforces the deadline outside the solver and reports a new benchmark. The original class notebook and course materials are excluded.

[Hunter Agnew](https://github.com/Hunter-Agnew) · [PySAT](https://pysathq.github.io/) · [scikit-learn](https://scikit-learn.org/)
