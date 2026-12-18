# SAT Runtime Predictor

**Can you predict how long a computer will take to solve a logic puzzle before it starts?**

I timed a program solving **840 puzzles** and compared three ways to predict its runtime. A reliable estimate could help engineers schedule a batch of tests and decide how much computing time to reserve.

Two puzzles had exactly the same number of switches and rules. One took **0.57 milliseconds** to solve. The other took **10.53 milliseconds**, nearly 20 times as long. A model that sees only the counts has to give both puzzles the same estimate.

[View the timing chart](results/runtime.svg) · [Compare the three methods](#which-method-worked-best) · [Reproduce the analysis](#reproduce-the-analysis)

## What I learned

For a puzzle that took 10 milliseconds, I counted predictions between 5 and 20 milliseconds as close. The best model met that standard for **45% of 280 unseen puzzles**. Always guessing the middle time from the training data scored **23%**. Even the best model missed too often to set reliable deadlines.

## What is SAT?

Imagine three switches, A, B and C. Each can be on or off. You have two rules.

1. At least one of A, B or C must be on.
2. At least one of A, B or C must be off.

A on, B off and C off satisfies both rules. That makes the puzzle **satisfiable**, or **SAT**. If every possible setting breaks at least one rule, the puzzle is **unsatisfiable**, or **UNSAT**.

In the code, each switch is a *variable*, each rule is a *clause*, and all the rules together form a *formula*. Every clause in this experiment mentions three switches, so these are called **3-SAT** problems.

## What does the predictor see?

[MiniSat22](https://pysathq.github.io/) solves the puzzle. The predictor estimates the time in milliseconds.

The predictor sees only three numbers. For example, a formula with **90 variables** and **405 clauses** has a **density of 4.5** because 405 ÷ 90 = 4.5. It can’t see which switches are connected by each rule.

Here are two real examples from the [recorded runs](results/runs.csv). Both have those exact dimensions.

| Formula seed | Random forest prediction | Measured time |
| --- | ---: | ---: |
| `42:90:405:2` | 0.52 ms | 0.57 ms |
| `42:90:405:16` | 0.52 ms | 10.53 ms |

The model has to make the same prediction for both. One estimate was close and the other was off by about 20 times. **Size alone misses important differences between individual problems.**

## How the experiment works

[![Benchmark checks](https://github.com/Hunter-Agnew/SAT-Runtime-Predictor/actions/workflows/checks.yml/badge.svg)](https://github.com/Hunter-Agnew/SAT-Runtime-Predictor/actions/workflows/checks.yml) · [Raw timings](results/runs.csv) · [Metrics](results/metrics.json) · [Tests](tests/)

1. Generate 840 random puzzles across six sizes and seven target densities. Each combination gets 20 different puzzles.
2. Run MiniSat once on each puzzle and record the elapsed time. All 840 finished within the 250 ms budget.
3. Train on 560 puzzles with 50, 70, 110 or 150 variables. Set aside every puzzle with 90 or 130 variables.
4. Predict the times for those 280 unseen puzzles and compare the predictions with the recorded times.

Holding back two entire sizes tests whether the models can estimate times **between** sizes they have seen. It leaves open how well they would handle much larger problems or real chip designs.

## Which method worked best?

If a puzzle took 10 ms, any prediction from 5 to 20 ms counts as **within 2×**. A higher percentage is better.

| Method | How it makes a prediction | Within 2× | Typical error factor |
| --- | --- | ---: | ---: |
| Median | Always guess the middle training time. | 22.86% | 4.73× |
| Linear regression | Fit one equation relating the three inputs to log runtime. | 32.14% | 3.03× |
| Random forest | Average the log runtime estimates of 200 decision trees. | **45.00%** | **2.16×** |

The forest got **126 of 280** predictions within a factor of two. The median got **64 of 280**. Even the best method missed that range more than half the time. I’d want stronger evidence before using it to set deadlines.

The models use log runtime to handle times that span a wide range. A doubling and a halving count as equally large changes on this scale. “Typical” means the median of the error factors. For each prediction, divide the larger of the actual and predicted times by the smaller. A perfect prediction scores 1×. The [full metrics](results/metrics.json) include average error in milliseconds and the 90th percentile error factor.

## Why adding rules can change runtime in either direction

Read across the bottom row. At 150 variables, the median runtime rose from **0.12 ms** at a density of 3 to **23.96 ms** near 4.25, then fell to **3.63 ms** at 6. More rules sometimes made the puzzle easier. A decision tree can learn different patterns in different ranges.

![Median time in milliseconds. Each row fixes the number of variables. The slowest cell is at 150 variables and about 4.25 clauses per variable.](results/runtime.svg)

## What changed since Columbia?

I started this project in Columbia University's E6863 Formal Verification course. The original notebook generated puzzles, timed MiniSat and tried regression models. The public rewrite fixes two issues.

- **Knowing the answer too early.** Some early models received the SAT or UNSAT result as an input. In practice, you wouldn't have that result when making the estimate. The current [evaluation](satbench/evaluate.py) keeps it out of the features.
- **Stopping a stalled run.** The notebook checked the time after the solver returned. The current [runner](satbench/measure.py) puts the solver in a separate process, so a supervisor can stop it even if it never returns. A [test](tests/test_measure.py) deliberately blocks a worker to check this behavior.

The measurements above come from the public rewrite. The course notebook and assignments remain private.

## Design decisions & FAQ

<details>
<summary>Why estimate runtime before solving a puzzle?</summary>

Imagine a queue of chip verification jobs and a short window before the next build. A reliable estimate could help decide which jobs to run first. With 55% of the forest’s estimates outside the factor-of-two range, I’d still use a separate time limit for each job.

</details>

<details>
<summary>Why try a random forest?</summary>

At 150 variables, adding rules first made the median solve time rise and then fall. A tree can split the data into ranges and learn a different estimate in each. Averaging many trees makes the prediction less sensitive to the particular examples used to build any one tree.

</details>

<details>
<summary>How did you prevent data leakage?</summary>

Data leakage happens when a predictor gets clues it wouldn’t have when making a real prediction. The solver’s final SAT or UNSAT answer is one such clue. The [evaluation code](satbench/evaluate.py) uses only counts and their ratio. It also reserves two entire puzzle sizes for testing.

</details>

<details>
<summary>Why count predictions within a factor of two?</summary>

A 1 ms error doubles a 1 ms runtime but barely changes a 100 ms estimate. A factor gives both jobs the same relative tolerance. It’s a rough planning measure. For a strict deadline, I’d also track how often the solver runs longer than predicted and by how much.

</details>

<details>
<summary>Why can two puzzles of the same size take different amounts of time?</summary>

The counts hide which switches appear together. In one puzzle, a choice might quickly force several other switches into place. In another, the solver might explore many choices before finding a conflict. Each puzzle was timed once, so the measurements alone can’t tell us how much of the gap came from timing noise.

</details>

<details>
<summary>What would you try next?</summary>

I’d time each puzzle several times, then add a feature that measures how unevenly switches appear across rules. I’d compare that model with the current forest on the same held-out sizes and measure how long the extra counting takes. For a sub-millisecond solve, computing the prediction could cost more than solving the puzzle.

</details>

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

<details>
<summary>Technical details about sampling, timing and model settings</summary>

- **Sampling.** The [runner](satbench/measure.py) samples three distinct variable indices per clause and chooses each sign independently. Clause count is the target density times the number of variables, rounded to an integer. The grid runs in shuffled order. Each row includes the generation seed and a digest of the sorted formula.
- **Measurement.** Each formula gets a fresh process. Timing starts after the formula is loaded, immediately before the solver call. A parent process waits for the result and kills and reaps a stalled worker. The parent deadline includes message delivery and scheduling overhead. Startup has a separate 30-second limit. Worker errors abort the run.
- **Timeouts.** A timed-out row has a blank duration. The [evaluation](satbench/evaluate.py) assigns it the budget as a capped cost. A timeout does not determine satisfiability. The published run had 439 SAT, 401 UNSAT and zero timeouts. A separate [blocked-worker test](tests/test_measure.py) checks the deadline.
- **Modeling.** The estimators fit natural-log cost in milliseconds. Predictions are transformed back and capped at the budget. The forest uses 200 trees, at least five training rows per leaf and seed 42. Formula IDs, seeds, status and elapsed time are excluded from the features.
- **Limits.** Timings came from a Linux x86-64 environment with Python 3.12.16 and a reported Intel Xeon Platinum 8573C CPU. Short measurements are sensitive to scheduling and hardware. Only one timing per formula was collected. A different machine, solver or industrial verification workload could give different results.

</details>

[Hunter Agnew](https://github.com/Hunter-Agnew) · [PySAT](https://pysathq.github.io/) · [scikit-learn](https://scikit-learn.org/)
