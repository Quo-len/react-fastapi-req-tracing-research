"""Checks for the independent research protocol (no API fixtures or database)."""

import unittest
from types import SimpleNamespace
import numpy as np

try:
    from server.experiments.research_audit import evaluate, best
except ModuleNotFoundError:
    from experiments.research_audit import evaluate, best


class ResearchMetricTests(unittest.TestCase):
    def setUp(self):
        self.reqs = [SimpleNamespace(id=x) for x in ["a", "b", "c", "d"]]
        self.scores = np.array(
            [
                [1, 0.8, 0.7, 0.1],
                [0.8, 1, 0.2, 0.1],
                [0.7, 0.2, 1, 0.1],
                [0.1, 0.1, 0.1, 1],
            ]
        )

    def test_confusion_counts_and_undirected_duplicates(self):
        r = evaluate(self.scores, self.reqs, [("a", "b"), ("b", "a"), ("b", "c")], 0.5)
        self.assertEqual((r["tp"], r["fp"], r["fn"], r["tn"]), (1, 1, 1, 3))
        self.assertEqual(
            (r["precision"], r["recall"], r["f1"], r["fdr"]), (0.5, 0.5, 0.5, 0.5)
        )

    def test_empty_prediction_has_undefined_fdr(self):
        r = evaluate(self.scores, self.reqs, [("a", "b")], 0.9)
        self.assertEqual(r["candidates"], 0)
        self.assertIsNone(r["fdr"])
        self.assertEqual(r["fn"], 1)

    def test_invalid_ground_truth_is_rejected(self):
        with self.assertRaises(AssertionError):
            evaluate(self.scores, self.reqs, [("a", "missing")], 0.5)

    def test_threshold_tie_uses_lower_threshold(self):
        self.assertEqual(
            best([dict(f1=0.5, tau=0.6), dict(f1=0.5, tau=0.4)])["tau"], 0.4
        )


if __name__ == "__main__":
    unittest.main()
