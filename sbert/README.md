# SBERT H200 Training Code

이 폴더는 최종 검색 모델 `sbert_patent_h200_hardneg_stage2`를 재현하기 위한
SBERT 학습 코드입니다.

## Pipeline

1. Stage 1 positive-pair SBERT 학습
2. Stage 1 모델로 corpus 전체 검색 후 rank 20~200 hard negative mining
3. Stage 2 hard-negative SBERT 학습
4. Stage 2 모델로 최종 corpus index 생성

## Commands

```bash
bash scripts/run_train_sbert_h200.sh
bash scripts/run_mine_hardneg_stage2.sh
bash scripts/run_train_sbert_hardneg_stage2.sh
python scripts/build_sbert_index.py \
  --model_dir models/sbert_patent_h200_hardneg_stage2 \
  --corpus data/corpus_unique.jsonl \
  --output_dir index/sbert_patent_h200_hardneg_stage2
```

## Key Settings

```yaml
stage1:
  base_model: jhgan/ko-sroberta-multitask
  loss: MultipleNegativesRankingLoss
  batch_size: 256
  epochs: 3
  learning_rate: 2e-5
  output_dir: models/sbert_patent_h200

hard_negative_mining:
  rank_start: 20
  rank_end: 200
  num_hard_negatives: 3
  output: data/train_pairs_hardneg_stage2.jsonl

stage2:
  base_model: models/sbert_patent_h200
  loss: CachedMultipleNegativesRankingLoss
  batch_size: 256
  mini_batch_size: 32
  epochs: 2
  learning_rate: 1e-5
  output_dir: models/sbert_patent_h200_hardneg_stage2
```

## Data Files

```text
data/train_pairs.jsonl
data/eval_pairs.jsonl
data/corpus_unique.jsonl
data/train_pairs_hardneg_stage2.jsonl
```

`train_pairs_hardneg_stage2.jsonl`은 `scripts/mine_hard_negatives_h200.py`가 생성합니다.
