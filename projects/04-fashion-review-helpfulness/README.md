# 패션 포토리뷰 유용성 예측 (멀티모달 딥러닝 비교)

기계학습과 딥러닝 · 팀 프로젝트(2조) · 2026.09

아직 "도움이 됐어요(Helpful Vote)"가 쌓이지 않은 신규 포토리뷰를 대상으로, **업로드 시점의 글과 사진만으로 구매 유용성(`helpful_vote >= 1`)을 예측**할 수 있는지 비교한 프로젝트입니다.

---

## 데이터와 누수 방지 설계

Hugging Face **Amazon Reviews 2023 (Fashion 카테고리, 약 6,800만 건)**에서 노출 기간과 상품 인기도 영향을 줄이기 위해 단계적으로 필터링해 최종 **106,673건**을 구성했습니다.

- 상품 인기도 통제(`parent_asin`당 리뷰 20~100건), 작성 시점 제한(2018~2023년), 구매 인증 + 단일 이미지 + 유효 이미지/비공백 텍스트 검증
- `create_full_6211_splits.py`로 동일 상품(`parent_asin`)이 분할 간 겹치지 않도록 60% / 20% / 10% / 10% 그룹 분리

| 분할 | 건수 | 고유 상품 수 | 양성 비율(`helpful_vote >= 1`) | 용도 |
|---|---:|---:|---:|---|
| Train | 64,004 | 16,913 | 60.65% | 학습 |
| Tuning Validation | 21,335 | 10,868 | 58.44% | Optuna 튜닝, Early Stopping |
| Model Selection | 10,667 | 7,699 | 56.90% | 후보 모델 최종 비교·선정 |
| Final Test | 10,667 | 7,699 | 57.46% | 선정된 최종 모델 1회 평가 |

---

## 모델 비교 설계

신규 리뷰 우선순위 선별이 목적이라 주 지표로 **Average Precision (AP)**을 두고 Accuracy를 함께 확인했습니다.

1. **ML Baseline**: 제목·본문 TF-IDF(1~2 gram) + `log1p(text_length)` + Logistic Regression
2. **Text-Only**: `microsoft/deberta-v3-small` (동결) + MLP + `log1p(text_length)`
3. **Image-Only**: `facebook/dinov2-small` (동결) + MLP
4. **Multimodal Concat+MLP**: DeBERTa + DINOv2 단순 결합 *(공정 비교를 위해 GMU와 파라미터 수를 동일하게 맞춤)*
5. **Multimodal GMU**: 게이트 `z = sigmoid(W_gate [x_text; x_image] + b_gate)`로 리뷰별 텍스트·이미지 비중을 조절해 결합
6. **Multimodal BLIP**: Cross-Attention 기반 결합 방식과 비교

`training/config.py`에 Hugging Face 모델 커밋 SHA(`revision`)를 고정해 환경별 재현성을 맞췄고, 전 모델에 `BCEWithLogitsLoss`, `batch_size=8`, Optuna(learning rate · dropout) 탐색을 적용했습니다.

---

## 결과

| 평가 표본 | 모델 | AP | Accuracy | 비고 |
|---|---|---:|---:|---|
| Model Selection (10,667건) | ML Baseline (TF-IDF + Length + LogReg) | 0.6812 | 60.42% | Recall 0.875 / Precision 0.605 |
| Model Selection (10,667건) | Image-Only (DINOv2-small) | 0.6568 | — | 사진 단독 예측 한계 확인 |
| Model Selection (10,667건) | BLIP (Cross-Attention) | 0.6898 | — | Validation AP 1위(0.717)였으나 Selection에서 역전 |
| Model Selection (10,667건) | **GMU (DeBERTa + DINOv2)** | **0.6915** | **62.35%** | Model Selection 기준 최종 후보 선정 |
| **Final Test (10,667건)** | **GMU (단일 평가)** | **0.6989** | **62.60%** | 선정 모델 1회 독립 평가 |

- **검증 분리 효과**: 튜닝용 Validation에서는 BLIP이 1위였지만 별도 Model Selection에서 GMU가 앞서며, 튜닝 점수로 바로 모델을 고를 때의 과적합 위험을 확인했습니다.
- **성향 차이**: Text 모델은 Recall(95.6%)이 높은 대신 오탐(4,107건)이 많았고, GMU는 Precision(63.9%)을 높이고 오탐(2,654건)을 줄이는 대신 Recall(77%)이 낮아졌습니다.
- **Subgroup 관찰**: 텍스트가 짧은 리뷰(129자 이하)일수록 사진 정보의 상대적 기여가 더 크게 나타났습니다.

---

## 한계

- Model Selection에서 GMU와 Baseline의 AP 차이(`+0.0103`)는 크지 않고 통계적 유의성 검정까지는 수행하지 않아, 멀티모달 구조의 일반적 우월성을 단정하지 않았습니다.
- Helpful Vote는 노출 기간·인기도 영향을 완전히 제거하기 어렵고, 영문 Amazon 리뷰 데이터라 국내 적용 시 한국어 재검증이 필요합니다.

---

## 구조

```text
├── create_full_6211_splits.py           # parent_asin 기준 6:2:1:1 분할
├── requirements.txt
├── training/                            # config, datasets, models(GMU/Concat), engine, optuna_search, smoke_test
└── notebooks/                           # Baseline, Text-only, Image-only, Concat, GMU 노트북
```

로컬 실행 시 `FASHION_DATA_DIR` 환경변수 또는 `training/config.py` 경로에 분할 Parquet 파일을 두고 실행합니다.
