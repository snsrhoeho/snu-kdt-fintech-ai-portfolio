[← 전체 프로젝트 목록](../../README.md)

# 패션 포토리뷰 유용성 예측

| 항목 | 내용 |
|---|---|
| **과목 / 구분** | 기계학습과 딥러닝 · 팀 프로젝트(2조) · 2026.09 |
| **데이터** | Amazon Reviews 2023 (Fashion) 정제본 106,673건 (`parent_asin` 그룹 분리 6:2:1:1) |
| **주요 결과** | Model Selection AP `0.6915` (GMU 선정) → Final Test AP `0.6989`, Accuracy `62.60%` |
| **기술 스택** | `Python` `PyTorch` `Transformers (DeBERTa-v3, DINOv2)` `Optuna` `scikit-learn` |

---

## 문제 정의 및 데이터 설계

아직 Helpful Vote가 쌓이지 않은 신규 포토리뷰를 대상으로, **업로드 시점의 글과 사진만으로 구매 유용성(`helpful_vote >= 1`)을 예측**하는 멀티모달 딥러닝 비교 프로젝트입니다.

Hugging Face <b>Amazon Reviews 2023 (Fashion, 약 6,800만 건)</b>에서 상품 인기도(`parent_asin`당 20\~100건), 작성 기간(2018\~2023년), 구매 인증, 단일·유효 이미지 조건을 적용해 **106,673건**을 구축하고, 동일 상품이 분할 간 겹치지 않도록 6:2:1:1로 분리했습니다.

| 분할 | 건수 | 고유 상품 수 | 양성 비율(`helpful_vote >= 1`) | 용도 |
|---|---:|---:|---:|---|
| Train | 64,004 | 16,913 | 60.65% | 학습 |
| Tuning Validation | 21,335 | 10,868 | 58.44% | Optuna 튜닝, Early Stopping |
| Model Selection | 10,667 | 7,699 | 56.90% | 후보 모델 비교·선정 |
| Final Test | 10,667 | 7,699 | 57.46% | 최종 선정 모델 1회 평가 |

---

## 모델 구조 및 비교 설계

```mermaid
flowchart LR
    TXT["리뷰 제목 · 본문"] --> DEB["DeBERTa-v3-small (동결)"]
    IMG["리뷰 사진 (단일)"] --> DINO["DINOv2-small (동결)"]
    DEB -->|"x_text"| GMU["GMU Gate (z · h_text + (1-z) · h_image)"]
    DINO -->|"x_image"| GMU
    LEN["log1p(text_length)"] --> CLS["분류층 (BCEWithLogitsLoss)"]
    GMU --> CLS
    CLS --> OUT["Helpful 확률 예측"]
```

- **비교군**: ML Baseline(TF-IDF + Length + LogReg), Text-Only(DeBERTa), Image-Only(DINOv2), Multimodal Concat+MLP *(GMU와 파라미터 수 동일 매칭)*, Multimodal GMU, Multimodal BLIP(Cross-Attention)
- **공정·재현 설정**: Hugging Face 모델 커밋 SHA(`revision`) 고정, `batch_size=8`, Optuna(lr · dropout) 튜닝, 주 평가지표 **Average Precision (AP)**

---

## 결과

![Model Comparison AP](figures/model_comparison_ap.png)

| 평가 표본 | 모델 | AP | Accuracy | 비고 |
|---|---|---:|---:|---|
| Model Selection (10,667건) | ML Baseline (TF-IDF + Length + LogReg) | 0.6812 | 60.42% | Recall 0.875 / Precision 0.605 |
| Model Selection (10,667건) | Image-Only (DINOv2-small) | 0.6568 | — | 사진 단독 기준선 |
| Model Selection (10,667건) | BLIP (Cross-Attention) | 0.6898 | — | Validation AP 1위(0.717) → Selection 역전 |
| Model Selection (10,667건) | **GMU (DeBERTa + DINOv2)** | **0.6915** | **62.35%** | Model Selection 기준 선정 |
| **Final Test (10,667건)** | **GMU (단일 평가)** | **0.6989** | **62.60%** | 최종 선정 모델 1회 평가 |

- **검증·선정 분리 효과**: 튜닝 Validation에서는 BLIP이 1위였으나 별도 Model Selection에서 GMU가 앞서며 튜닝 과적합 위험 확인
- **성향 차이**: Text 모델은 높은 Recall(95.6% · 오탐 4,107건), GMU는 높은 Precision(63.9% · 오탐 2,654건 · Recall 77%) 특성 확인
- **길이별 관찰**: 텍스트가 짧은 리뷰(129자 이하)일수록 시각 정보의 상대적 기여 증가

---

## 후속 실험 — 양자 전이학습 (IBM QPU)

같은 데이터 분할에서 동결 DeBERTa 텍스트 표현을 4차원으로 줄여 **4큐비트 변분 양자 분류기**(VQC)에 넣고, 시뮬레이터에서 학습한 회로를 실제 IBM 양자 프로세서(`ibm_kingston`)에서 같은 Final 128건으로 48회 측정했습니다. 고전 텍스트 모델 AP `0.6471` 대비 QPU 48회 AP 평균 `0.6457`로 가까웠지만, 우위나 동등성은 확정하지 않았습니다. → [상세 결과](quantum-transfer-learning/)

---

## 구성 및 실행

```text
├── create_full_6211_splits.py           # parent_asin 기준 6:2:1:1 분할
├── requirements.txt
├── training/                            # config, datasets, models(GMU/Concat), engine, optuna_search, smoke_test
├── notebooks/                           # Baseline, Text-only, Image-only, Concat, GMU 노트북
├── figures/                             # 모델별 AP 비교 차트
└── quantum-transfer-learning/           # 후속 실험: 4큐비트 VQC의 IBM QPU 측정 결과
```

로컬 실행 시 `FASHION_DATA_DIR` 환경변수 또는 `training/config.py` 경로에 분할 Parquet 파일을 배치합니다.
