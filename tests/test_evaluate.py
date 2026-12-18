import unittest

import numpy as np

from satbench.evaluate import arrays, cost, evaluate, metrics, split


def row(n):
    return dict(
        variables=n,
        clauses=4 * n,
        density=4,
        formula_id=str(n),
        status="SAT",
        budget_ms=250,
        solve_ms=1,
    )


class Evaluation(unittest.TestCase):
    def test_outcomes_do_not_enter_features(self):
        r = row(90)
        x, _ = arrays([r])
        r.update(status="UNSAT", solve_ms=22)
        np.testing.assert_array_equal(x, arrays([r])[0])
        self.assertEqual(x.tolist(), [[90, 360, 4]])

    def test_groups_are_disjoint(self):
        a, b = split([row(i) for i in [50, 70, 90, 110, 130, 150]])
        self.assertEqual([r["variables"] for r in b], [90, 130])
        self.assertEqual(len(a), 4)

    def test_timeout_weight(self):
        self.assertEqual(cost(dict(row(50), status="TIMEOUT", solve_ms="")), 250)
        with self.assertRaises(ValueError):
            cost(dict(row(50), status="TIMEOUT"))

    def test_invalid_rows(self):
        for bad in [row(90), dict(row(70), density=3), dict(row(70), budget_ms=500)]:
            with self.assertRaises(ValueError):
                split([row(90), row(50), bad])
        with self.assertRaises(ValueError):
            cost(dict(row(50), solve_ms="nan"))

    def test_symmetric_factor(self):
        m = metrics(np.array([1, 2]), np.array([2, 1]))
        self.assertEqual(m["median_factor"], 2)
        self.assertEqual(m["within_2x_pct"], 100)

    def test_constant_target(self):
        results = evaluate([row(50), row(70), row(90)])
        for result in results["models"].values():
            self.assertEqual(result["median_factor"], 1)
