import multiprocessing
import time
import unittest

from satbench.measure import fingerprint, instance, measure


def blocked(channel, formula):
    channel.send("ready")
    channel.recv()
    time.sleep(20)


def failed(channel, formula):
    channel.close()


class Measurements(unittest.TestCase):
    def test_seed(self):
        a = instance(12, 35, "test")
        self.assertEqual(a, instance(12, 35, "test"))
        self.assertNotEqual(a, instance(12, 35, "different"))
        self.assertEqual(len(a), 35)
        for clause in a:
            self.assertEqual(len(set(map(abs, clause))), 3)
            self.assertTrue(all(1 <= abs(v) <= 12 for v in clause))

    def test_order_independent_hash(self):
        self.assertEqual(fingerprint([[1, 2], [-1]]), fingerprint([[-1], [2, 1]]))

    def test_true_and_false(self):
        for formula, expected in [([[1]], "SAT"), ([[1], [-1]], "UNSAT")]:
            status, ms = measure(formula, 500)
            self.assertEqual(status, expected)
            self.assertGreater(ms, 0)

    def test_blocked_worker_is_reaped(self):
        before = set(multiprocessing.active_children())
        start = time.monotonic()
        self.assertEqual(measure([], 30, blocked), ("TIMEOUT", None))
        self.assertLess(time.monotonic() - start, 10)
        self.assertEqual(set(multiprocessing.active_children()), before)

    def test_failed_worker_is_not_timeout(self):
        with self.assertRaises(RuntimeError):
            measure([], 100, failed)

    def test_bad_budget(self):
        with self.assertRaises(ValueError):
            measure([], 0)
