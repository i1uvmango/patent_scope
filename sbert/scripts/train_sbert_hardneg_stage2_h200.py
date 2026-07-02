#!/usr/bin/env python3
import argparse
import json
import math

from torch.utils.data import DataLoader
from sentence_transformers import SentenceTransformer, InputExample, losses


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


def hard_negative_texts(row):
    values = row.get("hard_negative_texts") or row.get("hard_negatives")
    if isinstance(values, list):
        texts = [str(v).strip() for v in values if str(v).strip()]
        if texts:
            return texts

    texts = []
    for key in ("hard_negative1", "hard_negative2", "hard_negative3", "negative1", "negative2", "negative3"):
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            texts.append(value.strip())
    return texts


def parse_args():
    p = argparse.ArgumentParser(description="Train SBERT hard-negative stage2 model.")
    p.add_argument("--train_pairs", default="data/train_pairs_hardneg_stage2.jsonl")
    p.add_argument("--base_model", default="models/sbert_patent_h200")
    p.add_argument("--output_dir", default="models/sbert_patent_h200_hardneg_stage2")
    p.add_argument("--max_seq_length", type=int, default=512)
    p.add_argument("--batch_size", type=int, default=256)
    p.add_argument("--mini_batch_size", type=int, default=32)
    p.add_argument("--epochs", type=int, default=2)
    p.add_argument("--lr", type=float, default=1e-5)
    p.add_argument("--warmup_ratio", type=float, default=0.1)
    p.add_argument("--num_workers", type=int, default=4)
    p.add_argument("--checkpoint_path", default="")
    p.add_argument("--checkpoint_save_steps", type=int, default=0)
    return p.parse_args()


def main():
    args = parse_args()
    examples = []
    for row in read_jsonl(args.train_pairs):
        query = text_value(row, "query_text", "anchor", "target_text", "target")
        positive = text_value(row, "positive_text", "prior_text", "document")
        hard_negs = hard_negative_texts(row)[:3]
        if not query or not positive or len(hard_negs) < 3:
            continue
        examples.append(InputExample(texts=[query, positive, *hard_negs]))

    if not examples:
        raise SystemExit("No valid hard-negative training examples were loaded.")

    model = SentenceTransformer(args.base_model)
    model.max_seq_length = args.max_seq_length

    loader = DataLoader(
        examples,
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=args.num_workers,
        drop_last=True,
    )

    loss_cls = getattr(losses, "CachedMultipleNegativesRankingLoss", None)
    if loss_cls is None:
        print("CachedMultipleNegativesRankingLoss is unavailable; falling back to MultipleNegativesRankingLoss.", flush=True)
        train_loss = losses.MultipleNegativesRankingLoss(model)
    else:
        train_loss = loss_cls(model, mini_batch_size=args.mini_batch_size)

    warmup_steps = math.ceil(len(loader) * args.epochs * args.warmup_ratio)
    print(
        {
            "train_examples": len(examples),
            "batch_size": args.batch_size,
            "mini_batch_size": args.mini_batch_size,
            "steps_per_epoch": len(loader),
            "epochs": args.epochs,
            "total_steps": len(loader) * args.epochs,
            "warmup_steps": warmup_steps,
            "max_seq_length": args.max_seq_length,
            "base_model": args.base_model,
            "loss": type(train_loss).__name__,
        },
        flush=True,
    )

    fit_kwargs = {
        "train_objectives": [(loader, train_loss)],
        "epochs": args.epochs,
        "warmup_steps": warmup_steps,
        "optimizer_params": {"lr": args.lr},
        "output_path": args.output_dir,
        "show_progress_bar": True,
    }
    if args.checkpoint_path and args.checkpoint_save_steps > 0:
        fit_kwargs["checkpoint_path"] = args.checkpoint_path
        fit_kwargs["checkpoint_save_steps"] = args.checkpoint_save_steps

    model.fit(**fit_kwargs)
    model.save(args.output_dir)


if __name__ == "__main__":
    main()
