"""Two inverted indexes, one deterministic tie-breaker and rank fusion."""

from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
import math
import re
import unicodedata

_RUN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+|[A-Za-z0-9]+")
_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def words(text: str) -> Iterator[str]:
    """Split code identifiers; index individual Han characters."""
    for run in _RUN.findall(unicodedata.normalize("NFKC", text)):
        if run.isascii():
            yield run.lower()
            parts = _BOUNDARY.split(run)
            if len(parts) > 1:
                yield from (part.lower() for part in parts)
        else:
            yield from run


def grams(text: str) -> Iterator[str]:
    """Overlapping trigrams for ASCII and bigrams for Han, within runs."""
    for run in _RUN.findall(unicodedata.normalize("NFKC", text).lower()):
        width = min(len(run), 3 if run.isascii() else 2)
        for i in range(len(run) - width + 1):
            yield run[i : i + width]


@dataclass(frozen=True)
class Document:
    id: str
    title: str
    text: str


@dataclass(frozen=True)
class Hit:
    rank: int
    score: float
    terms: tuple[str, ...] = ()


Ranking = dict[str, Hit]


def _rank(
    scores: Mapping[str, float],
    terms: Mapping[str, list[str]] | None = None,
) -> Ranking:
    ids = sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))
    return {
        doc_id: Hit(rank, scores[doc_id], tuple(terms[doc_id]) if terms else ())
        for rank, doc_id in enumerate(ids, start=1)
    }


class BM25:
    """Small in-memory index. Repeated query terms count only once."""

    def __init__(
        self,
        documents: Iterable[Document],
        tokenize: Callable[[str], Iterable[str]],
        *,
        k1: float = 1.2,
        b: float = 0.75,
    ) -> None:
        if not math.isfinite(k1) or k1 <= 0 or not 0 <= b <= 1:
            raise ValueError("expected k1 > 0 and 0 <= b <= 1")
        self.tokenize = tokenize
        self.k1 = k1
        self.postings: dict[str, dict[str, int]] = defaultdict(dict)
        lengths: dict[str, int] = {}
        for doc in documents:
            if not doc.id or doc.id in lengths:
                raise ValueError(f"missing or duplicate document id: {doc.id!r}")
            counts = Counter(tokenize(f"{doc.title} {doc.text}"))
            lengths[doc.id] = sum(counts.values())
            for term, tf in counts.items():
                self.postings[term][doc.id] = tf

        size = len(lengths)
        if not self.postings:
            raise ValueError("at least one indexable document is required")
        avg_len = sum(lengths.values()) / size
        self.norm = {
            doc_id: k1 * (1 - b + b * length / avg_len)
            for doc_id, length in lengths.items()
        }
        self.idf = {
            term: math.log1p((size - len(rows) + 0.5) / (len(rows) + 0.5))
            for term, rows in self.postings.items()
        }

    def search(self, query: str) -> Ranking:
        scores: dict[str, float] = defaultdict(float)
        matched: dict[str, list[str]] = defaultdict(list)
        for term in sorted(set(self.tokenize(query))):
            for doc_id, tf in self.postings.get(term, {}).items():
                weight = tf * (self.k1 + 1) / (tf + self.norm[doc_id])
                scores[doc_id] += self.idf[term] * weight
                matched[doc_id].append(term)
        return _rank(scores, matched)


def fuse(rankings: Iterable[Ranking], rrf_k: int = 10) -> Ranking:
    """Each matched list contributes 1 / (rrf_k + one-based rank)."""
    if rrf_k < 0:
        raise ValueError("rrf_k must be nonnegative")
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for doc_id, hit in ranking.items():
            scores[doc_id] += 1 / (rrf_k + hit.rank)
    return _rank(scores)


class Search:
    def __init__(self, documents: Iterable[Document], rrf_k: int = 10) -> None:
        self.documents = tuple(documents)
        self.word = BM25(self.documents, words)
        self.char = BM25(self.documents, grams)
        self.rrf_k = rrf_k

    def search(self, query: str) -> dict[str, Ranking]:
        word = self.word.search(query)
        char = self.char.search(query)
        return {"word": word, "char": char, "fusion": fuse([word, char], self.rrf_k)}
