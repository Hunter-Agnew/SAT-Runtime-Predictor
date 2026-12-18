import unittest
from pathlib import Path

from satbench.chart import chart
from satbench.evaluate import evaluate, read
from satbench.measure import RATIOS, SIZES, fingerprint, instance


class Release(unittest.TestCase):
    def test_benchmark(self):
        data = read("results/runs.csv")
        expected = {
            f"42:{n}:{round(n * r)}:{i}"
            for n in SIZES
            for r in RATIOS
            for i in range(20)
        }
        self.assertEqual(len(data), 840)
        self.assertEqual({r["seed"] for r in data}, expected)
        for r in data:
            n, m = map(int, r["seed"].split(":")[1:3])
            self.assertEqual((n, m), (int(r["variables"]), int(r["clauses"])))
            self.assertEqual(fingerprint(instance(n, m, r["seed"])), r["formula_id"])
        self.assertEqual(evaluate(data)["holdout"], 280)
        self.assertEqual(chart(data), Path("results/runtime.svg").read_text().strip())
