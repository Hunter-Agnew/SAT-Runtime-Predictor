"""Predict capped wall-clock cost from formula dimensions only."""

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

from .measure import FEATURES

HOLDOUT = {90, 130}


def cost(row):
    budget = float(row["budget_ms"])
    if not math.isfinite(budget) or budget <= 0:
        raise ValueError("invalid budget")
    if row["status"] == "TIMEOUT" and row["solve_ms"] == "":
        return budget
    if row["status"] not in ("SAT", "UNSAT"):
        raise ValueError("invalid status or timeout duration")
    ms = float(row["solve_ms"])
    if not 0 < ms < budget:
        raise ValueError("invalid elapsed time")
    return ms


def split(rows):
    train, test = [], []
    seen = set()
    if len({float(r["budget_ms"]) for r in rows}) != 1:
        raise ValueError("expected one common time budget")
    for row in rows:
        if row["formula_id"] in seen:
            raise ValueError("duplicate formula")
        seen.add(row["formula_id"])
        n, m = int(row["variables"]), int(row["clauses"])
        if n < 3 or m < 1 or not math.isclose(float(row["density"]), m / n):
            raise ValueError("invalid formula dimensions")
        (test if n in HOLDOUT else train).append(row)
    if not train or not test:
        raise ValueError("both splits must contain records")
    return train, test


def arrays(rows):
    return (
        np.array([[float(r[k]) for k in FEATURES] for r in rows]),
        np.array([cost(r) for r in rows]),
    )


def metrics(y, pred):
    error = np.abs(np.log2(y / pred))
    return {
        "median_factor": round(float(2 ** np.median(error)), 4),
        "within_2x_pct": round(float(np.mean(error <= 1) * 100), 2),
        "p90_factor": round(float(2 ** np.quantile(error, 0.9)), 4),
        "mae_ms": round(float(np.mean(abs(y - pred))), 5),
    }


def evaluate(rows):
    train, test = split(rows)
    x, y = arrays(train)
    xt, yt = arrays(test)
    cap = float(rows[0]["budget_ms"])
    scores = {}
    for name, model in [
        ("median", DummyRegressor(strategy="median")),
        ("linear", LinearRegression()),
        (
            "forest",
            RandomForestRegressor(
                n_estimators=200, min_samples_leaf=5, random_state=42, n_jobs=1
            ),
        ),
    ]:
        model.fit(x, np.log(y))
        pred = np.minimum(np.exp(model.predict(xt)), cap)
        scores[name] = metrics(yt, pred)
    return {
        "training": len(y),
        "holdout": len(yt),
        "holdout_sizes": sorted({int(r["variables"]) for r in test}),
        "budget_ms": cap,
        "timeouts": sum(r["status"] == "TIMEOUT" for r in rows),
        "holdout_timeouts": sum(r["status"] == "TIMEOUT" for r in test),
        "models": scores,
    }


def read(path):
    with Path(path).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    print(json.dumps(evaluate(read(parser.parse_args().path)), indent=2))
