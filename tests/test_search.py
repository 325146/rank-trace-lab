import math
import unittest

from ranktrace.search import BM25, Document, Hit, Search, fuse, grams, words


class TokenTests(unittest.TestCase):
    def test_identifiers_and_width(self):
        self.assertEqual(
            list(words("ＴraceId / HTTPServer-２００ 追踪")),
            ["traceid", "trace", "id", "httpserver", "http", "server", "200", "追", "踪"],
        )

    def test_grams_stay_inside_runs(self):
        self.assertEqual(
            list(grams("缓存失效_Trace-ID 5")),
            ["缓存", "存失", "失效", "tra", "rac", "ace", "id", "5"],
        )

    def test_nonword_input(self):
        for tokenize in (words, grams):
            self.assertEqual(list(tokenize("  - / + ! ")), [])


class BM25Tests(unittest.TestCase):
    def setUp(self):
        self.docs = [
            Document("a", "cache", "cache key"),
            Document("b", "cache", "miss"),
            Document("c", "disk", "cache miss"),
        ]
        self.index = BM25(self.docs, words)

    def test_exact_term_frequency_and_length_normalization(self):
        ranking = self.index.search("cache")
        idf = math.log1p(0.5 / 3.5)
        norm = 1.2 * (0.25 + 0.75 * 3 / (8 / 3))
        self.assertAlmostEqual(ranking["a"].score, idf * 2 * 2.2 / (2 + norm))
        self.assertEqual(list(ranking), ["a", "b", "c"])

    def test_query_terms_are_unique_and_order_independent(self):
        ranking = self.index.search("miss key")
        self.assertEqual(ranking, self.index.search("key key miss"))
        self.assertEqual(ranking["a"].terms, ("key",))
        self.assertEqual(ranking["b"].terms, ("miss",))

    def test_unknown_term_does_not_mutate_index(self):
        size = len(self.index.postings)
        self.assertEqual(self.index.search("absent"), {})
        self.assertEqual(len(self.index.postings), size)

    def test_ties_use_id_not_insertion_order(self):
        docs = [Document(key, "same", "text") for key in ("c", "a", "b")]
        self.assertEqual(list(BM25(docs, words).search("same")), ["a", "b", "c"])

    def test_invalid_corpus_and_parameters(self):
        for docs in ([], self.docs * 2, [Document("x", "-", "...")]):
            with self.subTest(docs=docs), self.assertRaises(ValueError):
                BM25(docs, words)
        for kwargs in ({"b": 1.1}, {"k1": 0}, {"k1": float("nan")}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                BM25(self.docs, words, **kwargs)


class FusionTests(unittest.TestCase):
    def test_only_ranks_matter(self):
        first = {"a": Hit(1, 90), "b": Hit(2, 1)}
        second = {"b": Hit(1, 0.1)}
        ranking = fuse([first, second], rrf_k=10)
        self.assertEqual(list(ranking), ["b", "a"])
        self.assertAlmostEqual(ranking["a"].score, 1 / 11)
        self.assertAlmostEqual(ranking["b"].score, 1 / 12 + 1 / 11)

    def test_no_matches_and_invalid_offset(self):
        self.assertEqual(fuse([{}, {}]), {})
        with self.assertRaises(ValueError):
            fuse([], -1)

    def test_input_iterable_consumed_only_once(self):
        index = Search(iter([Document("a", "dead_letter_queue", "消息")]))
        result = index.search("deadletterqueue")
        self.assertFalse(result["word"])
        self.assertEqual(result["char"]["a"].rank, 1)
        self.assertEqual(result["fusion"]["a"].rank, 1)


if __name__ == "__main__":
    unittest.main()
