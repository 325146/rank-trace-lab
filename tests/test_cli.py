import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ranktrace.report import evaluate, explain
from ranktrace.search import Document, Search

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run(
        [sys.executable, "-m", "ranktrace", *args],
        cwd=ROOT,
        capture_output=True,
        encoding="utf-8",
    )


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.engine = Search([Document("a", "cache", "miss")])

    def test_unretrieved_relevant_docs_remain_visible(self):
        ranking = self.engine.search("absent")
        rows = explain(self.engine, ranking, {"a": 2})
        self.assertIsNone(rows[0]["fusion"]["rank"])
        self.assertEqual(rows[0]["grade"], 2)
        self.assertEqual(rows[0]["word"]["terms"], [])

    def test_unknown_document_id_in_grades(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / "queries.json"
            path.write_text('[{"id":"q","query":"test","grades":{"b":1}}]', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown document"):
                evaluate(self.engine, path, 5)


class CliTests(unittest.TestCase):
    def test_json_search(self):
        result = run("search", "服务限流后隔多久才能再发", "--json", "-k", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        (hit,) = json.loads(result.stdout)
        self.assertEqual(hit["id"], "d01")
        self.assertEqual(hit["char"]["terms"], ["限流"])
        self.assertEqual(hit["word"]["rank"], 3)
        self.assertAlmostEqual(hit["fusion"]["score"], 1 / 11 + 1 / 13)

    def test_export_matches_published_fixture(self):
        result = run("export")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (ROOT / "demo.json").read_text(encoding="utf-8"))

    def test_custom_data_and_utf8_export(self):
        with tempfile.TemporaryDirectory() as folder:
            docs = Path(folder) / "docs.json"
            queries = Path(folder) / "queries.json"
            out = Path(folder) / "out.json"
            docs.write_text('[{"id":"a","title":"中文","text":"cache"}]', encoding="utf-8")
            queries.write_text('[{"id":"例 1","query":"中文","grades":{"a":2}}]', encoding="utf-8")
            result = run("export", "--docs", docs, "--queries", queries,
                         "-k", "1", "--rrf-k", "0", "-o", out)
            self.assertEqual(result.returncode, 0, result.stderr)
            raw = out.read_bytes()
            self.assertTrue(raw.endswith(b"\n") and b"\r" not in raw)
            report = json.loads(raw)
            self.assertEqual(report["queries"][0]["id"], "例 1")
            self.assertEqual(report["queries"][0]["results"][0]["fusion"]["score"], 2)
            self.assertEqual(report["metrics"]["fusion"]["recall"], 1)

    def test_protect_input_files(self):
        with tempfile.TemporaryDirectory() as folder:
            docs = Path(folder) / "docs.json"
            queries = Path(folder) / "queries.json"
            for path in (docs, queries):
                path.write_bytes((ROOT / "data" / path.name).read_bytes())
            for path in (docs, queries):
                original = path.read_bytes()
                result = run("export", "--docs", docs, "--queries", queries, "-o", path)
                self.assertEqual(result.returncode, 2)
                self.assertIn("overwrite", result.stderr)
                self.assertEqual(path.read_bytes(), original)

    def test_invalid_cutoff_is_cli_error(self):
        result = run("evaluate", "-k", "0")
        self.assertEqual(result.returncode, 2)
        self.assertIn("expected k", result.stderr)


if __name__ == "__main__":
    unittest.main()
