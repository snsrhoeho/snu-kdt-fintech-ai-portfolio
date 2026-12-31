# 패션 포토리뷰 유용성 예측

기계학습과 딥러닝 · 팀 프로젝트(2조) · 2026.09

아직 Helpful Vote가 쌓이지 않은 신규 포토리뷰를 대상으로, **리뷰 텍스트와 사진만으로 구매 유용성(`helpful_vote >= 1`)을 예측**하는 멀티모달 딥러닝 비교 프로젝트입니다.

## 데이터 설계

Hugging Face **Amazon Reviews 2023 (Fashion, 약 6,800만 건)**에서 상품 인기도(`parent_asin`당 20~100건), 작성 기간(2018~2023년), 구매 인증, 단일·유효 이미지 조건을 적용해 **106,673건**을 구축하고, `parent_asin` 그룹이 겹치지 않도록 6:2:1:1로 분할했습니다.

| 분할 | 건수 | 고유 상품 수 | 양성 비율(`helpful_vote >= 1`) | 용도 |
|---|---:|---:|---:|---|
| Train | 64,004 | 16,913 | 60.65% | 학습 |
| Tuning Validation | 21,335 | 10,868 | 58.44% | Optuna 튜닝, Early Stopping |
| Model Selection | 10,667 | 7,699 | 56.90% | 후보 모델 비교·선정 |
| Final Test | 10,667 | 7,699 | 57.46% | 최종 모델 1회 평가 |

## 모델 비교

주 평가지표는 **Average Precision (AP)**, 보조 지표는 Accuracy를 사용했습니다. Hugging Face 모델 커밋 SHA(`revision`) 고정, `BCEWithLogitsLoss`, `batch_size=8`, Optuna(lr · dropout) 탐색을 전 모델에 동일 적용했습니다.

- **ML Baseline**: 제목·본문 TF-IDF(1~2 gram) + `log1p(text_length)` + Logistic Regression
- **Text-Only**: `microsoft/deberta-v3-small` (동결) + MLP + `log1p(text_length)`
- **Image-Only**: `facebook/dinov2-small` (동결) + MLP
- **Multimodal Concat+MLP**: DeBERTa + DINOv2 단순 결합 *(GMU와 파라미터 수 동일 매칭)*
- **Multimodal GMU**: 게이트 `z = sigmoid(W_gate [x_text; x_image] + b_gate)` 기반 동적 결합
- **Multimodal BLIP**: Cross-Attention 결합 비교군

## 결과

| 평가 표본 | 모델 | AP | Accuracy | 비고 |
|---|---|---:|---:|---|
| Model Selection (10,667건) | ML Baseline (TF-IDF + Length + LogReg) | 0.6812 | 60.42% | Recall 0.875 / Precision 0.605 |
| Model Selection (10,667건) | Image-Only (DINOv2-small) | 0.6568 | — | 사진 단독 기준선 |
| Model Selection (10,667건) | BLIP (Cross-Attention) | 0.6898 | — | Validation AP 1위(0.717) → Selection 역전 |
| Model Selection (10,667건) | **GMU (DeBERTa + DINOv2)** | **0.6915** | **62.35%** | Model Selection 기준 선정 |
| **Final Test (10,667건)** | **GMU (단일 평가)** | **0.6989** | **62.60%** | 최종 선정 모델 1회 평가 |

- Validation 1위였던 BLIP과 Model Selection 1위(GMU)가 갈리며 검증·선정 분리 필요성 확인
- Text 모델은 높은 Recall(95.6% · 오탐 4,107건), GMU는 높은 Precision(63.9% · 오탐 2,654건 · Recall 77%) 특성 확인
- 텍스트가 짧은 리뷰(129자 이하)일수록 시각 정보의 상대적 기여 증가

## 기술 스택

`Python` · `PyTorch` · `Hugging Face Transformers` · `DeBERTa-v3` · `DINOv2` · `Optuna` · `scikit-learn`

## 구성 및 실행

```text
├── create_full_6211_splits.py           # parent_asin 기준 6:2:1:1 분할
├── requirements.txt
├── training/                            # config, datasets, models(GMU/Concat), engine, optuna_search, smoke_test
└── notebooks/                           # Baseline, Text-only, Image-only, Concat, GMU 노트북
```

로컬 실행 시 `FASHION_DATA_DIR` 환경변수 또는 `training/config.py` 경로에 분할 Parquet 파일을 배치합니다.
