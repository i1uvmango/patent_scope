#!/usr/bin/env bash
set -euo pipefail
python scripts/mine_hard_negatives_h200.py \
  --model_dir models/sbert_patent_h200 \
  --train_pairs data/train_pairs.jsonl \
  --corpus data/corpus_unique.jsonl \
  --output data/train_pairs_hardneg_stage2.jsonl \
  --rank_start 20 \
  --rank_end 200 \
  --num_hard_negatives 3 \
  --corpus_batch_size 512 \
  --query_batch_size 128
