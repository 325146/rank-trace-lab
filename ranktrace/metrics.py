"""Macro averaging happens after scoring each query independently."""

from collections.abc import Mapping, Sequence
import math
from statistics import fmean


def score(
    ranking: Sequence[str], grades: Mapping[str, int], k: int
) -> dict[str, float]:
    if k <= 0:
        raise ValueError("k must be positive")
    if any(type(g) is not int or g not in (0, 1, 2) for g in grades.values()):
        raise ValueError("grades must be integers in {0, 1, 2}")
    relevant = sum(g > 0 for g in grades.values())
    if not relevant:
        raise ValueError("at least one positive grade is required")
    if len(set(ranking)) != len(ranking):
        raise ValueError("duplicate document in ranking")

    top = [grades.get(doc_id, 0) for doc_id in ranking[:k]]
    ideal = sorted(grades.values(), reverse=True)[:k]

    def dcg(values: list[int]) -> float:
        return sum((2**g - 1) / math.log2(i + 2) for i, g in enumerate(values))

    return {
        "mrr": next((1 / i for i, g in enumerate(top, start=1) if g), 0.0),
        "ndcg": dcg(top) / dcg(ideal),
        "recall": sum(g > 0 for g in top) / relevant,
    }


def macro_average(
    per_query: Sequence[dict[str, dict[str, float]]],
) -> dict[str, dict[str, float]]:
    if not per_query:
        raise ValueError("at least one query is required")
    return {
        channel: {
            name: fmean(row[channel][name] for row in per_query)
            for name in per_query[0][channel]
        }
        for channel in per_query[0]
    }
