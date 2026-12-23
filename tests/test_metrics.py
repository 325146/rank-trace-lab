import math
import unittest

from ranktrace.metrics import macro_average, score


class MetricTests(unittest.TestCase):
    def test_binary_and_graded_relevance(self):
        result = score(["wrong", "partial", "full"], {"full": 2, "partial": 1}, k=2)
        self.assertEqual(result["mrr"], 0.5)
        self.assertEqual(result["recall"], 0.5)
        discount = 1 / math.log2(3)
        self.assertAlmostEqual(result["ndcg"], discount / (3 + discount))

    def test_reversing_grades_changes_only_ndcg(self):
        grades = {"full": 2, "partial": 1}
        perfect = score(["full", "partial"], grades, k=5)
        reversed_order = score(["partial", "full"], grades, k=5)
        self.assertEqual(perfect, {"mrr": 1, "ndcg": 1, "recall": 1})
        self.assertEqual(reversed_order["mrr"], 1)
        self.assertEqual(reversed_order["recall"], 1)
        self.assertLess(reversed_order["ndcg"], 1)

    def test_no_hit_inside_cutoff(self):
        for ranking in ([], ["wrong", "correct"]):
            result = score(ranking, {"correct": 1}, k=1)
            self.assertEqual(result, {"mrr": 0, "ndcg": 0, "recall": 0})

    def test_invalid_judgments_and_duplicate_ranks(self):
        for grades in ({}, {"a": 0}, {"a": -1}, {"a": True}, {"a": 3}):
            with self.subTest(grades=grades), self.assertRaises(ValueError):
                score(["a"], grades, 2)
        with self.assertRaises(ValueError):
            score(["a", "a"], {"a": 2}, 2)
        with self.assertRaises(ValueError):
            score(["a"], {"a": 2}, 0)

    def test_equal_weight_per_query_even_with_different_relevant_counts(self):
        rows = [
            {"word": score(["a"], {"a": 1}, 5)},
            {"word": score([], {"a": 1, "b": 2}, 5)},
        ]
        self.assertEqual(macro_average(rows)["word"]["recall"], 0.5)
        with self.assertRaises(ValueError):
            macro_average([])


if __name__ == "__main__":
    unittest.main()
