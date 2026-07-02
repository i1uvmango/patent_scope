# H200 SBERT Hard-Negative Training Guide

## Purpose

최종 추론 파이프라인의 SBERT는 사용자가 입력한 심사대상 문헌과 의미적으로 가까운
선행문헌 top2를 검색하는 모델입니다. 최종 모델은 단순 positive-pair 학습이 아니라
hard negative stage2까지 적용된 `sbert_patent_h200_hardneg_stage2`입니다.

## Input Text Format

target과 prior 모두 같은 형식으로 구성합니다.

```text
[발명의 명칭]
...
[초록]
...
[청구항]
claim 1
```

## Stage 1: Positive Pair Training

```yaml
model: jhgan/ko-sroberta-multitask
loss: MultipleNegativesRankingLoss
max_seq_length: 512
batch_size: 256
epochs: 3
learning_rate: 2e-5
warmup_ratio: 0.1
output_dir: models/sbert_patent_h200
```

```bash
bash scripts/run_train_sbert_h200.sh
```

## Hard Negative Mining

Stage 1 모델로 corpus 전체를 검색한 뒤, 각 query마다 정답 선행문헌을 제외하고
rank 20~200 구간에서 hard negative 3개를 선택합니다.

```yaml
model_dir: models/sbert_patent_h200
corpus: data/corpus_unique.jsonl
rank_start: 20
rank_end: 200
num_hard_negatives: 3
output: data/train_pairs_hardneg_stage2.jsonl
```

```bash
bash scripts/run_mine_hardneg_stage2.sh
```

## Stage 2: Hard-Negative Training

Stage 2 입력은 `(query, positive, hard_negative1, hard_negative2, hard_negative3)`입니다.

```yaml
base_model: models/sbert_patent_h200
loss: CachedMultipleNegativesRankingLoss
max_seq_length: 512
batch_size: 256
mini_batch_size: 32
epochs: 2
learning_rate: 1e-5
warmup_ratio: 0.1
output_dir: models/sbert_patent_h200_hardneg_stage2
```

```bash
bash scripts/run_train_sbert_hardneg_stage2.sh
```

## Final Index

```bash
python scripts/build_sbert_index.py \
  --model_dir models/sbert_patent_h200_hardneg_stage2 \
  --corpus data/corpus_unique.jsonl \
  --output_dir index/sbert_patent_h200_hardneg_stage2
```

최종 추론은 이 index의 `corpus_meta.jsonl`과 `corpus_embeddings.npy`를 사용합니다.
