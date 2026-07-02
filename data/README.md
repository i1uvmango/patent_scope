# 데이터 안내

## 원본 데이터

**KIPRIS Plus 지식재산정보 활용 서비스**
- URL: https://plus.kipris.or.kr
- 저작권: 특허청

저작권상 원본 데이터는 GitHub에 포함하지 않습니다. `fetch_apps_by_ipc.py`로 직접 수집하거나
KIPRIS Plus에서 다운로드한 뒤 `data/raw/` 폴더에 배치하세요 (이 폴더는 git에 포함되지 않습니다).

## 샘플 데이터

`data/sample/`에는 구조 이해 및 파이프라인 테스트용 샘플 데이터를 추가할 예정입니다.
(현재 비어 있음 — 공개 가능한 샘플 준비 후 추가)

## 데이터 구성

| 라벨 | 원천 데이터 | 테스트셋 |
|------|-------------|----------|
| 등록 | 10,000 | 500 |
| 거절 (신규성) | 10,000 | 250 |
| 거절 (진보성) | 10,000 | 250 |
| **합계** | **30,000** | **1,000** |

- 선행기술 corpus: 약 29,794건

## 전처리

```bash
python data/preprocessing/fetch_apps_by_ipc.py --ipc G06N --from 20230101 --to 20231231 --out apps_G06N_2023.csv
```

`KIPRIS_API_KEY` 환경변수가 필요합니다. `.env.example`을 참고해 `.env` 파일을 만드세요.
