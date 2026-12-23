"""Compare retrieval, not generated answers. All modes share the same SKU/field filters."""
import argparse
import json
from pathlib import Path

from cases import CASES
from qa import Index
from retrieval import MODEL


def run(args):
    root = Path(__file__).parent
    idx = Index(root / "docs", xlsx=root / "specs.xlsx", mode="hybrid",
                encoder=args.encoder, threshold=args.threshold)
    cases = CASES
    if args.cases:
        cases = json.loads(args.cases.read_text(encoding="utf-8-sig"))
    questions = [q for q, _ in cases]
    if not all(isinstance(q, str) and q.strip() for q in questions) or len(set(questions)) != len(questions):
        raise ValueError("empty or duplicate question")
    negative = sum(label is None for _, label in cases)
    positive = len(cases) - negative
    if not positive or not negative:
        raise ValueError("need both answerable and unanswerable questions")
    titles = [t for _, t, _ in idx.docs]
    if any(t is not None and titles.count(t) != 1 for _, t in cases):
        raise ValueError("unknown or ambiguous label")
    dense = idx.dense.rank(questions, args.threshold)
    output = []
    for mode in ("bm25", "dense", "hybrid"):
        hits = rejected = missed = 0
        rr = 0.
        for (q, label), ranking in zip(cases, dense):
            predictions = [titles[i] for i in idx.ranking(q, mode, ranking)]
            if label is None:
                rejected += not predictions
            else:
                missed += not predictions
                hits += predictions[:1] == [label]
                if label in predictions:
                    rr += 1 / (predictions.index(label) + 1)
            output.append(dict(mode=mode, query=q, target=label, ranking=predictions))
        print(f"{mode}: Recall@1={hits}/{positive} MRR={rr/positive:.4f} reject={rejected}/{negative} false_reject={missed}/{positive}")
    if args.details:
        args.details.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--encoder", default=MODEL)
    parser.add_argument("--threshold", type=float, default=.50)
    parser.add_argument("--cases", type=Path, help="JSON array of [question, target title or null]")
    parser.add_argument("--details", type=Path)
    run(parser.parse_args())
