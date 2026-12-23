"""Command line interface for Rank Trace."""

import argparse
import json
import sys
from pathlib import Path

from .report import evaluate, explain, load_docs
from .search import Search

DATA = Path(__file__).resolve().parent.parent / "data"


def main() -> None:
    # Pipes on Windows otherwise inherit the local ANSI code page.
    if not sys.stdout.isatty() and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(prog="python -m ranktrace")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("search", "evaluate", "export"):
        sub = commands.add_parser(name)
        sub.add_argument("--docs", type=Path, default=DATA / "docs.json")
        sub.add_argument("-k", type=int, default=5, help="result or metric cutoff")
        sub.add_argument("--rrf-k", type=int, default=10, help="rank fusion offset")
        if name == "search":
            sub.add_argument("query")
            sub.add_argument("--json", action="store_true", help="show matched terms")
        else:
            sub.add_argument("--queries", type=Path, default=DATA / "queries.json")
        if name == "export":
            sub.add_argument("-o", "--output", type=Path, help="default: stdout")

    args = parser.parse_args()
    if args.k < 1 or args.rrf_k < 0:
        parser.error("expected k >= 1 and rrf-k >= 0")
    try:
        engine = Search(load_docs(args.docs), rrf_k=args.rrf_k)
        if args.command == "search":
            rows = explain(engine, engine.search(args.query))[:args.k]
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2))
            else:
                print("Word Char   Fusion    ID  Title")
                for row in rows:
                    word = row["word"]["rank"] or "-"
                    char = row["char"]["rank"] or "-"
                    score = row["fusion"]["score"]
                    print(f"{word:>4} {char:>4} {score:8.5f}   {row['id']}  {row['title']}")
            return
        report = evaluate(engine, args.queries, args.k)
        if args.command == "evaluate":
            print(f"{len(report['queries'])} queries, k={args.k}, RRF offset={args.rrf_k}")
            print("Channel      MRR    nDCG  Recall")
            for name, values in report["metrics"].items():
                print(
                    f"{name:8} {values['mrr']:7.4f} "
                    f"{values['ndcg']:7.4f} {values['recall']:7.4f}"
                )
        else:
            payload = json.dumps(report, ensure_ascii=False, separators=(",", ":"))
            if args.output:
                for source in (args.docs, args.queries):
                    if args.output.exists() and args.output.samefile(source):
                        parser.error("output would overwrite an input dataset")
                args.output.write_text(payload + "\n", encoding="utf-8", newline="\n")
            else:
                print(payload)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
