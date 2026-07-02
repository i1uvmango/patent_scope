# Patent Scope 🔍

**S-BERT, Qwen 기반 특허 심사 보조 AI 시스템**

청구항을 입력하면 선행기술 검색 → 등록/거절 판단 → 거절 사유 분류 → 자연어 설명 생성까지 End-to-end로 자동 수행합니다.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.10+-green.svg)
![PyTorch](https://img.shields.io/badge/PyTorch-2.0+-red.svg)

---

## 📌 프로젝트 개요

### 문제 정의
- 한국 특허 연간 출원 약 24만 건, 심사 기간 12-15개월
- 청구항 작성 후 등록 가능성 사전 판단 어려움
- 선행기술 검색에 수시간~수일 소요
- 거절 사유 분석의 변리사 간 의견 차이

### 시스템 목표
```
청구항 입력 → 등록/거절 예측 + 거절 사유 분류 + 한국어 설명 생성
```

---

## 🎯 주요 성능

| 지표 | 성능 | 비고 |
|------|------|------|
| **최종 등록/거절 정확도** | **87.5%** | 1,000건 End-to-end |
| 타이트 정확도 | 86.3% | 서브라벨까지 정확 |
| 신규성 어댑터 | 84.0% | 32B LoRA |
| 진보성 어댑터 | 91.0% | 32B LoRA |
| SBERT Soft Hit@2 | 85.1% | random p99.5 기준 |
| 서브라벨 Hit@2 | 92.7% | 4-class multi-label |

### Ablation 비교
| 모델 | 최종 정확도 | 타이트 정확도 |
|------|-------------|---------------|
| ChatGPT 5.5 | 58.6% | 41.7% |
| Qwen 3.7-Plus | 57.3% | 46.6% |
| **Finetuned Qwen32B (Ours)** | **87.5%** | **86.3%** |

---

## 🏗️ 시스템 아키텍처

```
[사용자 입력]
      ↓
  청구항 + 초록 + 발명의 명칭
      ↓
┌─────────────────────────────────┐
│  1. SBERT 검색                  │
│  ko-sroberta-multitask          │
│  → Top-2 선행기술 (29K corpus)  │
└─────────────────────────────────┘
      ↓
┌─────────────────────────────────┐
│  2. 신규성 판단 (32B LoRA)      │
│  3. 진보성 판단 (32B LoRA)      │
│  → AND 결합                     │
└─────────────────────────────────┘
      ↓ (진보성 부족 시)
┌─────────────────────────────────┐
│  4. 서브라벨 분류 (7B LoRA)     │
│  결합류·차이류·설계변경·공지기술│
└─────────────────────────────────┘
      ↓
┌─────────────────────────────────┐
│  5. 설명 생성 (32B Base)        │
│  한국어 자연어 설명             │
└─────────────────────────────────┘
      ↓
  최종 결과 (등록/거절 + 사유 + 설명)
```

---

## 📁 프로젝트 구조

```
patent-scope/
├── README.md                       # 프로젝트 소개
├── requirements.txt                # Python 의존성
├── LICENSE                         # 코드 라이선스 (MIT)
├── MODEL_LICENSE                   # 가중치 라이선스 (연구 전용)
├── .env.example                    # 환경변수 템플릿 (KIPRIS API 키)
│
├── data/                           # 데이터
│   ├── README.md                   # KIPRIS 다운로드 안내
│   ├── sample/                     # 샘플 데이터 (준비 중)
│   └── preprocessing/
│       └── fetch_apps_by_ipc.py    # KIPRIS IPC 기반 출원번호 수집
│
├── sbert/                          # SBERT 검색 모델 학습/평가
│   └── scripts/
│       ├── train_sbert_h200.py
│       ├── train_sbert_hardneg_stage2_h200.py
│       ├── mine_hard_negatives_h200.py
│       ├── build_sbert_index.py
│       ├── evaluate_recall.py
│       └── retrieve_top2.py
│
├── adapters/                       # LoRA 어댑터 학습
│   ├── novelty_inventive/          # 신규성/진보성 (32B)
│   │   └── scripts/
│   └── subtype/                    # 서브라벨 (7B)
│       └── scripts/
│
├── pipeline/                       # 통합 추론 파이프라인
│   ├── final_patent_inferencer.py
│   ├── final_patent_web_server.py
│   └── evaluate_and_registration.py
│
├── weights/                        # 가중치 (git 미포함, 이메일 신청)
│   └── README.md
│
└── docs/                           # 상세 문서 및 발표자료
    ├── README_BUNDLE.md
    ├── rejection_parsing.md
    └── patent_scope_presentation.pptx
```

---

## 🚀 빠른 시작

### 1. 환경 설정

```bash
git clone https://github.com/i1uvmango/patent_scope.git
cd patent_scope

python -m venv venv
source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
# .env 파일에 KIPRIS_API_KEY 입력
```

### 2. 학습 가중치 신청

가중치는 저장소에 포함되어 있지 않습니다. [weights/README.md](weights/README.md)의
안내에 따라 이메일로 신청 후 받은 파일을 `weights/` 아래 배치하세요.

### 3. 추론 실행

```bash
python pipeline/final_patent_inferencer.py
```

### 4. 웹 서버 실행

```bash
python pipeline/final_patent_web_server.py
```

---

## 📊 학습 데이터

| 라벨 | 원천 데이터 | 테스트셋 |
|------|-------------|----------|
| 등록 | 10,000 | 500 |
| 거절 (신규성) | 10,000 | 250 |
| 거절 (진보성) | 10,000 | 250 |
| **합계** | **30,000** | **1,000** |

- **출처**: KIPRIS Plus
- **선행기술 corpus**: 약 29,794건

---

## 🔒 학습 가중치 접근

학습된 모델 가중치는 **연구 목적으로만** 제공됩니다.

### 접근 방법

아래 정보와 함께 이메일로 요청해주세요.

- **이름 / 소속**
- **이메일**
- **사용 목적** (연구 주제 등)
- **상업적 이용 여부** (연구 전용만 승인)

📧 **문의 이메일**: xcruisermk@gmail.com

승인 후 Google Drive 링크를 개별 공유해드립니다. 평균 처리 기간은 1-2일입니다.

### 제공 파일

- SBERT 검색 모델 (~440MB)
- 신규성/진보성 32B LoRA 어댑터 (~1.1GB)
- 서브라벨 7B 분류 어댑터 (~155MB)

### 사용 조건

- ✅ 학술 연구 목적
- ✅ 논문 인용 시 이 프로젝트 참조
- ❌ 상업적 이용 금지
- ❌ 무단 재배포 금지
- ❌ 특허 심사 자동화 서비스에 무단 사용 금지

자세한 조건은 [MODEL_LICENSE](MODEL_LICENSE)를 참고하세요. 상업 라이선스 문의도 위 이메일로 받습니다.

---

## ⚠️ 한계

1. **LLM 라벨러 검수 부재** - 서브라벨은 Qwen3-14B 생성, 변리사 검수 X
2. **50:50 균형 테스트셋** - 실제 분포와 일부 차이
3. **보정본 vs 원본 텍스트 분포** - 표면 특징 학습 가능성

### 향후 과제
- [ ] 변리사 100-200건 라벨 검수
- [ ] as-filed 청구항 통일
- [ ] 3-8B 경량 모델 검증
- [ ] Confusion matrix 오류 분석

---

## 🛠️ 기술 스택

- **Language**: Python 3.10+
- **Deep Learning**: PyTorch 2.0+
- **Models**: Qwen2.5-32B/7B, ko-sroberta-multitask
- **Frameworks**: Transformers, PEFT (LoRA), Sentence Transformers
- **Hardware**: NVIDIA H200 (학습), RTX 4090+ (추론)
- **UI**: Streamlit

---

## 👥 팀

**광운대학교 3조** (텍스트 마이닝, 2026 Spring)

정만교 · 정영서 · 허재원 · 강준모 · 강동욱

---

## 📄 라이선스

MIT License - [LICENSE](LICENSE)

---

## 📚 참고

- 특허법 제29조, 특허청 심사기준 (2019)
- Reimers & Gurevych (2019). Sentence-BERT
- Hu et al. (2021). LoRA
- Qwen Technical Report
