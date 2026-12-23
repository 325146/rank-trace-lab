"""Parse JSON datasets and turn the same live rankings into a static report."""

import json
from pathlib import Path

from .metrics import macro_average, score
from .search import Document, Ranking, Search


def _records(path: Path, required: tuple[str, ...]) -> list[dict]:
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list) or not records:
        raise ValueError(f"{path}: expected a nonempty array")
    seen = set()
    for i, row in enumerate(records):
        if not isinstance(row, dict):
            raise ValueError(f"{path}[{i}]: expected an object")
        for key in required:
            value = row.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{path}[{i}]: expected a nonempty string for {key}")
        if row["id"] in seen:
            raise ValueError(f"{path}[{i}]: duplicate id {row['id']!r}")
        seen.add(row["id"])
    return records


def load_docs(path: Path) -> list[Document]:
    return [
        Document(row["id"], row["title"], row["text"])
        for row in _records(path, ("id", "title", "text"))
    ]


def explain(
    engine: Search, rankings: dict[str, Ranking], grades: dict[str, int] | None = None
) -> list[dict]:
    docs = {doc.id: doc for doc in engine.documents}
    rows = []
    # Keep relevant misses visible even if both channels missed them.
    misses = sorted(set(grades or {}) - rankings["fusion"].keys())
    ids = list(rankings["fusion"]) + misses
    for doc_id in ids:
        row = {"id": doc_id, "title": docs[doc_id].title}
        if grades is not None:
            row["grade"] = grades.get(doc_id, 0)
        for channel, ranking in rankings.items():
            hit = ranking.get(doc_id)
            entry = {
                "rank": hit.rank if hit else None,
                "score": round(hit.score, 8) if hit else 0,
            }
            if channel != "fusion":
                entry["terms"] = list(hit.terms) if hit else []
            row[channel] = entry
        rows.append(row)
    return rows


def evaluate(engine: Search, path: Path, k: int) -> dict:
    queries = []
    ids = {doc.id for doc in engine.documents}
    for row in _records(path, ("id", "query")):
        grades = row.get("grades")
        if not isinstance(grades, dict):
            raise ValueError(f"{row['id']}: expected a grades object")
        if unknown := sorted(grades.keys() - ids):
            raise ValueError(f"{row['id']}: unknown document ids {unknown}")
        ranks = engine.search(row["query"])
        metrics = {name: score(list(ranking), grades, k) for name, ranking in ranks.items()}
        queries.append(
            {
                "id": row["id"],
                "query": row["query"],
                "metrics": metrics,
                "results": explain(engine, ranks, grades),
            }
        )
    averages = macro_average([query["metrics"] for query in queries])
    # Avoid platform-specific last-bit differences in the published JSON.
    for metrics in [averages, *(query["metrics"] for query in queries)]:
        for values in metrics.values():
            for key, value in values.items():
                values[key] = round(value, 8)
    return {
        "k": k,
        "rrf_k": engine.rrf_k,
        "documents": [vars(doc) for doc in engine.documents],
        "metrics": averages,
        "queries": queries,
    }
