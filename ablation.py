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
    questions = [q for q, _ in CASES]
    assert len(set(questions)) == len(questions) == 100
    assert sum(label is None for _, label in CASES) == 20
    titles = [t for _, t, _ in idx.docs]
    assert all(t is None or titles.count(t) == 1 for _, t in CASES)
    dense = idx.dense.rank(questions, args.threshold)
    output = []
    for mode in ("bm25", "dense", "hybrid"):
        hits = rejected = missed = 0
        rr = 0.
        for (q, label), ranking in zip(CASES, dense):
            predictions = [titles[i] for i in idx.ranking(q, mode, ranking)]
            if label is None:
                rejected += not predictions
            else:
                missed += not predictions
                hits += predictions[:1] == [label]
                if label in predictions:
                    rr += 1 / (predictions.index(label) + 1)
            output.append(dict(mode=mode, query=q, target=label, ranking=predictions))
        print(f"{mode}: Recall@1={hits}/80 MRR={rr/80:.4f} reject={rejected}/20 false_reject={missed}/80")
    if args.details:
        args.details.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--encoder", default=MODEL)
    parser.add_argument("--threshold", type=float, default=.50)
    parser.add_argument("--details", type=Path)
    run(parser.parse_args())
