# SBERT Hard-Negative Stage 2 Reconstruction

이 문서는 최종 SBERT 모델 `sbert_patent_h200_hardneg_stage2`를 재현하기 위해
남아 있는 리포트와 모델 산출물 기준으로 복원한 학습 절차입니다.

원본 Stage 2 학습 서버의 코드는 남아 있지 않지만, 최종 보고서에는 다음 설정이 남아 있습니다.

## Stage 1

```yaml
base_model: jhgan/ko-sroberta-multitask
loss: MultipleNegativesRankingLoss
train_pairs: data/train_pairs.jsonl
batch_size: 256
epochs: 3
learning_rate: 2e-5
output_dir: models/sbert_patent_h200
```

실행:

```bash
bash scripts/run_train_sbert_h200.sh
```

## Hard Negative Mining

Stage 1 모델로 전체 선행문헌 corpus를 검색한 뒤, 정답 선행문헌이 아닌 문헌 중
rank 20~200 구간에서 query당 hard negative 3개를 선택합니다.

```yaml
model_dir: models/sbert_patent_h200
corpus: data/corpus_unique.jsonl
rank_start: 20
rank_end: 200
num_hard_negatives: 3
output: data/train_pairs_hardneg_stage2.jsonl
```

실행:

```bash
bash scripts/run_mine_hardneg_stage2.sh
```

## Stage 2

```yaml
base_model: models/sbert_patent_h200
input_format: [query_text, positive_text, hard_negative_1, hard_negative_2, hard_negative_3]
loss: CachedMultipleNegativesRankingLoss
batch_size: 256
mini_batch_size: 32
epochs: 2
learning_rate: 1e-5
output_dir: models/sbert_patent_h200_hardneg_stage2
```

실행:

```bash
bash scripts/run_train_sbert_hardneg_stage2.sh
```

## Index Build

최종 추론에서는 Stage 2 모델로 선행문헌 corpus embedding을 다시 만들고,
`corpus_meta.jsonl`과 `corpus_embeddings.npy`를 사용합니다.

```bash
python scripts/build_sbert_index.py \
  --model_dir models/sbert_patent_h200_hardneg_stage2 \
  --corpus data/corpus_unique.jsonl \
  --output_dir index/sbert_patent_h200_hardneg_stage2
```

## Expected JSONL Formats

`data/train_pairs.jsonl`

```json
{"query_id":"case_00001","positive_id":"combined:123","query_text":"...","positive_text":"..."}
```

`data/corpus_unique.jsonl`

```json
{"prior_id":"combined:123","text":"..."}
```

`data/train_pairs_hardneg_stage2.jsonl`

```json
{
  "query_id": "case_00001",
  "positive_id": "combined:123",
  "query_text": "...",
  "positive_text": "...",
  "hard_negative_ids": ["combined:456", "combined:789", "combined:101"],
  "hard_negative_texts": ["...", "...", "..."]
}
```
