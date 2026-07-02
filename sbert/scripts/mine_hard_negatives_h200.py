#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def text_value(row, *keys):
    for key in keys:
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def id_value(row, *keys):
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def positive_ids(row):
    ids = set()
    for key in ("positive_id", "prior_id", "d1_id", "d2_id"):
        value = row.get(key)
        if value is not None and str(value).strip():
            ids.add(str(value).strip())
    for key in ("positive_ids", "prior_ids", "gold_prior_ids"):
        values = row.get(key)
        if isinstance(values, list):
            ids.update(str(v).strip() for v in values if str(v).strip())
    return ids


def corpus_id(row, index):
    return id_value(
        row,
        "prior_id",
        "prior_uid",
        "id",
        "document_id",
        "resolved_application_number",
        "prior_document_number",
    ) or f"corpus:{index}"


def parse_args():
    p = argparse.ArgumentParser(
        description="Mine rank 20~200 hard negatives for SBERT hard-negative stage2 training."
    )
    p.add_argument("--model_dir", default="models/sbert_patent_h200")
    p.add_argument("--train_pairs", default="data/train_pairs.jsonl")
    p.add_argument("--corpus", default="data/corpus_unique.jsonl")
    p.add_argument("--output", default="data/train_pairs_hardneg_stage2.jsonl")
    p.add_argument("--rank_start", type=int, default=20)
    p.add_argument("--rank_end", type=int, default=200)
    p.add_argument("--num_hard_negatives", type=int, default=3)
    p.add_argument("--corpus_batch_size", type=int, default=512)
    p.add_argument("--query_batch_size", type=int, default=128)
    return p.parse_args()


def main():
    args = parse_args()
    if args.rank_start < 1 or args.rank_end < args.rank_start:
        raise SystemExit("--rank_start must be >= 1 and --rank_end must be >= rank_start")

    train_rows = list(read_jsonl(args.train_pairs))
    corpus_rows = list(read_jsonl(args.corpus))
    corpus_ids = np.array([corpus_id(row, i) for i, row in enumerate(corpus_rows)], dtype=object)
    corpus_texts = [text_value(row, "text", "prior_text", "document", "content") for row in corpus_rows]
    if any(not text for text in corpus_texts):
        raise SystemExit("Every corpus row must contain a non-empty text field.")

    model = SentenceTransformer(args.model_dir)
    corpus_emb = model.encode(
        corpus_texts,
        batch_size=args.corpus_batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True,
    ).astype("float32")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    skipped = 0
    top_n = min(args.rank_end, len(corpus_rows))

    with output.open("w", encoding="utf-8") as f:
        for start in range(0, len(train_rows), args.query_batch_size):
            batch = train_rows[start : start + args.query_batch_size]
            queries = [text_value(row, "query_text", "anchor", "target_text", "target") for row in batch]
            if any(not query for query in queries):
                raise SystemExit("Every train pair row must contain query_text.")

            query_emb = model.encode(
                queries,
                batch_size=args.query_batch_size,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            ).astype("float32")
            scores = query_emb @ corpus_emb.T
            candidate = np.argpartition(-scores, kth=top_n - 1, axis=1)[:, :top_n]
            candidate_scores = np.take_along_axis(scores, candidate, axis=1)
            order = np.argsort(-candidate_scores, axis=1)
            candidate = np.take_along_axis(candidate, order, axis=1)

            for row, ranked_idx, row_scores in zip(batch, candidate, scores):
                pos_text = text_value(row, "positive_text", "prior_text", "document")
                exclude_ids = positive_ids(row)
                hard_ids = []
                hard_texts = []
                hard_scores = []

                for idx in ranked_idx[args.rank_start - 1 : args.rank_end]:
                    pid = str(corpus_ids[int(idx)])
                    text = corpus_texts[int(idx)]
                    if pid in exclude_ids or (pos_text and text == pos_text):
                        continue
                    hard_ids.append(pid)
                    hard_texts.append(text)
                    hard_scores.append(float(row_scores[int(idx)]))
                    if len(hard_texts) >= args.num_hard_negatives:
                        break

                if len(hard_texts) < args.num_hard_negatives:
                    skipped += 1
                    continue

                out = dict(row)
                out["query_text"] = text_value(row, "query_text", "anchor", "target_text", "target")
                out["positive_text"] = pos_text
                out["hard_negative_ids"] = hard_ids
                out["hard_negative_texts"] = hard_texts
                out["hard_negative_scores"] = hard_scores
                f.write(json.dumps(out, ensure_ascii=False) + "\n")
                written += 1

    print(
        json.dumps(
            {
                "train_rows": len(train_rows),
                "corpus_rows": len(corpus_rows),
                "written": written,
                "skipped": skipped,
                "rank_start": args.rank_start,
                "rank_end": args.rank_end,
                "num_hard_negatives": args.num_hard_negatives,
                "output": str(output),
            },
            ensure_ascii=False,
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
