# Rank Trace

[中文](README.md) · [MIT](LICENSE) · [Contributing](CONTRIBUTING.md)

Inspect Chinese and English search results offline. Two BM25 indexes rank the same documents using identifier tokens and character fragments. Reciprocal rank fusion combines the lists. Each hit exposes its matched terms, ranks and score.

Use Python 3.10+ from the repository root. No packages, API keys or model downloads are required.

```sh
python -m ranktrace search "HTTP 429 retry-after" --json -k 1
python -m ranktrace evaluate
python -m unittest discover -s tests -v
python -m http.server 8000 --bind 127.0.0.1
```

Open [query 14](http://127.0.0.1:8000/#q14) in the Chinese-language viewer. A cache article outranks the correct SQLite answer because both channels match fragments of unrelated words. Compare [query 12](http://127.0.0.1:8000/#q12), where fusion lifts the correct answer from third to first.

## Evaluate your own corpus

Use UTF-8 JSON arrays with unique, nonempty string IDs. Each query must reference at least one relevant document. Grades are 2 for direct answers, 1 for partial answers and 0 for irrelevant documents. Missing labels count as 0.

```json
[{"id":"d1","title":"HTTP 429","text":"Check Retry-After before retrying."}]
```

```json
[{"id":"q1","query":"retry-after","grades":{"d1":2}}]
```

Save the arrays as docs.json and queries.json outside the repository. Adjust paths as needed.

```sh
python -m ranktrace evaluate --docs ../docs.json --queries ../queries.json -k 3
python -m ranktrace export --docs ../docs.json --queries ../queries.json -o ../report.json
```

Exports include the complete input text. Keep private reports outside version control. The bundled example has only 16 documents and 15 queries. Its scores describe this fixture alone.
