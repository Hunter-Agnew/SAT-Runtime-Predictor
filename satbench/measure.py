"""Time an unmodified MiniSat22 call in a disposable child process."""

import argparse
import csv
import hashlib
import json
import random
import time
from multiprocessing import get_context
from pathlib import Path

SIZES = (50, 70, 90, 110, 130, 150)
RATIOS = (3.0, 3.6, 4.0, 4.25, 4.5, 5.0, 6.0)
FEATURES = ("variables", "clauses", "density")


def instance(size, count, seed):
    rng = random.Random(seed)
    return [
        [v if rng.getrandbits(1) else -v for v in rng.sample(range(1, size + 1), 3)]
        for _ in range(count)
    ]


def fingerprint(formula):
    canonical = sorted(sorted(clause) for clause in formula)
    return hashlib.sha256(json.dumps(canonical).encode()).hexdigest()


def solve_child(channel, formula):
    from pysat.solvers import Minisat22

    with channel, Minisat22(bootstrap_with=formula) as solver:
        channel.send("ready")
        channel.recv()
        start = time.perf_counter_ns()
        result = solver.solve()
        elapsed = time.perf_counter_ns() - start
        channel.send(("SAT" if result else "UNSAT", elapsed / 1e6))


def measure(formula, budget_ms, worker=solve_child):
    """Separate process startup from the solve budget. Always reap the child."""
    if not 0 < budget_ms <= 60000:
        raise ValueError("Choose a budget in (0, 60000] milliseconds")
    ctx = get_context("spawn")
    parent, child = ctx.Pipe()
    process = ctx.Process(target=worker, args=(child, formula))
    with parent, child:
        process.start()
        child.close()
        try:
            if not parent.poll(30) or parent.recv() != "ready":
                raise RuntimeError("Worker failed to initialize")
            parent.send("start")
            if not parent.poll(budget_ms / 1000):
                return "TIMEOUT", None
            status, ms = parent.recv()
            if ms >= budget_ms:
                return "TIMEOUT", None
            return status, ms
        except EOFError as exc:
            raise RuntimeError("Worker exited without a result") from exc
        finally:
            if process.is_alive():
                process.kill()
            process.join()
            process.close()


def run(path, repeats, budget_ms, seed):
    if repeats < 1:
        raise ValueError("repeats must be positive")
    plan = [(n, round(n * r), i) for n in SIZES for r in RATIOS for i in range(repeats)]
    random.Random(seed).shuffle(plan)
    with path.open("x", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            ["formula_id", "seed", *FEATURES, "status", "solve_ms", "budget_ms"]
        )
        for n, m, i in plan:
            key = f"{seed}:{n}:{m}:{i}"
            formula = instance(n, m, key)
            status, ms = measure(formula, budget_ms)
            writer.writerow(
                [fingerprint(formula), key, n, m, m / n, status, ms, budget_ms]
            )
            out.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--repeats", type=int, default=20)
    parser.add_argument("--budget-ms", type=int, default=250)
    parser.add_argument("--seed", type=int, default=42)
    run(**vars(parser.parse_args()))
