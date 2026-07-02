#!/usr/bin/env bash
set -euo pipefail
python scripts/train_sbert_hardneg_stage2_h200.py \
  --train_pairs data/train_pairs_hardneg_stage2.jsonl \
  --base_model models/sbert_patent_h200 \
  --output_dir models/sbert_patent_h200_hardneg_stage2 \
  --max_seq_length 512 \
  --batch_size 256 \
  --mini_batch_size 32 \
  --epochs 2 \
  --lr 1e-5 \
  --warmup_ratio 0.1 \
  --num_workers 4
