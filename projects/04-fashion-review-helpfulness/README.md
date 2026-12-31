# 04. 패션 포토리뷰 유용성(Helpfulness) 예측 — 멀티모달 딥러닝 비교

> **과목**: 기계학습과 딥러닝 (2조 팀 프로젝트) · **시기**: 2026.09  
> **상태**: Google Drive 핵심 학습 패키지·노트북·분할 스크립트 정제 수록 *(Parquet 데이터셋 및 체크포인트 제외)*

## 1. 문제 정의

온라인 쇼핑몰의 신규 리뷰는 아직 "도움이 됐어요(Helpful Vote)" 반응이 쌓이지 않아, 유용한 정보가 담긴 리뷰라도 초기에 노출되기 어렵습니다.  
본 프로젝트는 **업로드 시점의 리뷰 텍스트와 사진만으로 구매 판단에 도움이 될 가능성(`helpful_vote >= 1`)을 예측**해 초기 노출 후보를 선별할 수 있는지 검증했습니다.

## 2. 데이터 설계 및 누수 방지

Hugging Face 공개 데이터셋 **Amazon Reviews 2023 (Fashion 관련 카테고리, 약 6,800만 건)**에서 노출 기간·상품 인기도 편향을 완화하기 위한 단계적 필터링을 적용해 최종 **106,673건**의 포토리뷰 데이터셋을 구축했습니다.

- **상품 인기도 통제**: `parent_asin`별 리뷰 수 20~100건 구간 선택
- **시간 효과 완화**: 2018~2023년 작성 리뷰 한정
- **품질 확보**: 구매 인증(`verified_purchase`), 단일 이미지(해석 명확성), 유효 이미지·비공백 텍스트 검증
- **그룹 분리 분할 (`create_full_6211_splits.py`)**: 동일 상품(`parent_asin`)이 서로 다른 분할에 겹치지 않도록 **60% / 20% / 10% / 10%**로 분리

| 분할 | 건수 | 고유 상품 수(`parent_asin`) | 양성 비율(`helpful_vote >= 1`) | 용도 |
|---|---:|---:|---:|---|
| Train | 64,004 | 16,913 | 60.65% | 모델 학습 |
| Tuning Validation | 21,335 | 10,868 | 58.44% | Optuna 튜닝 및 Early Stopping |
| Model Selection | 10,667 | 7,699 | 56.90% | 후보 모델 최종 비교·선정 |
| Final Test | 10,667 | 7,699 | 57.46% | 선정된 최종 모델 1회 평가 |

## 3. 모델 구성 및 실험 설계

주 평가지표는 신규 리뷰 순위화 목적에 맞춰 **Average Precision (AP)**을 사용했고, Accuracy를 보조 지표로 확인했습니다.

1. **ML Baseline**: 제목·본문 TF-IDF(1~2 gram) + `log1p(text_length)` + Logistic Regression
2. **Text-Only**: `microsoft/deberta-v3-small` (동결 인코더) + MLP + `log1p(text_length)`
3. **Image-Only**: `facebook/dinov2-small` (동결 인코더) + MLP
4. **Multimodal Concat+MLP**: DeBERTa + DINOv2 특징 단순 결합 (GMU와 **파라미터 수를 동일하게 맞춘** 공정 비교 기준선)
5. **Multimodal GMU (Gated Multimodal Unit)**: 리뷰별로 텍스트·이미지 반영 비중 게이트 `z = sigmoid(W_gate [x_text; x_image] + b_gate)`를 학습해 동적 결합
6. **Multimodal BLIP**: Cross-Attention 기반 조기/중간 결합 비교 모델 (발표 비교군)

- **재현성 확보 (`training/config.py`, `training/models.py`)**: Hugging Face 모델 커밋 SHA(`revision`)를 고정하고, 모든 후보에 동일한 `BCEWithLogitsLoss`, `batch_size=8`, Optuna(learning rate · dropout) 탐색 및 Early Stopping을 적용했습니다.

## 4. 주요 결과 및 관찰

| 평가 표본 | 모델 | AP | Accuracy | 비고 |
|---|---|---:|---:|---|
| Model Selection (10,667건) | ML Baseline (TF-IDF + Length + LogReg) | 0.6812 | 60.42% | Recall 0.875 / Precision 0.605 |
| Model Selection (10,667건) | Image-Only (DINOv2-small) | 0.6568 | — | 사진 단독 예측 한계 확인 |
| Model Selection (10,667건) | BLIP (Cross-Attention) | 0.6898 | — | Validation AP 1위(0.717)였으나 Selection에서 역전 |
| Model Selection (10,667건) | **GMU (DeBERTa + DINOv2)** | **0.6915** | **62.35%** | Model Selection 기준 최종 후보 선정 |
| **Final Test (10,667건)** | **GMU (단일 최종 평가)** | **0.6989** | **62.60%** | 선정 모델 1회 독립 평가 |

- **검증 분리(Validation vs. Model Selection)의 효과**: 튜닝용 Validation에서는 BLIP이 가장 높았으나, 별도의 Model Selection 표본에서는 GMU가 앞서며 튜닝 과적합 위험을 실증적으로 확인했습니다.
- **텍스트 vs. 멀티모달 트레이드오프**: Text 모델은 높은 Recall(95.6%) 대신 오탐(4,107건)이 많았고, GMU는 Precision(63.9%)을 높이고 오탐(2,654건)을 줄이는 대신 Recall(77%)이 낮아지는 성향 차이를 보였습니다.
- **Subgroup 관찰**: 텍스트 길이가 짧은 리뷰(129자 이하)일수록 시각 정보의 상대적 기여가 크게 나타났습니다.

## 5. 한계 및 유의사항

- GMU와 Baseline 간 Model Selection AP 차이(`+0.0103`)는 크지 않으며, 통계적 유의성 검정까지 완료된 것은 아니므로 멀티모달 구조의 일반적 우월성을 단정하지 않습니다.
- `helpful_vote`는 리뷰 내용 외 노출량·시점의 영향을 완전히 제거하기 어려우며, 영문 중심 Amazon 데이터이므로 국내 서비스 적용 전 한국어 재검증이 필요합니다.

## 6. 수록 파일

```text
04-fashion-review-helpfulness/
├── create_full_6211_splits.py           # parent_asin 그룹 분리 6:2:1:1 분할 스크립트
├── requirements.txt                     # 학습 패키지 의존성
├── training/                            # 재사용 가능한 PyTorch/Optuna 학습 모듈
│   ├── config.py                        # 분할 명세, HF revision 고정, 탐색 범위 설정
│   ├── datasets.py                      # 텍스트/이미지/멀티모달 Dataset 및 collate 함수
│   ├── models.py                        # TextOnly, ImageOnly, ConcatMLPFusion(파라미터 매칭), GMUFusion
│   ├── engine.py                        # 학습·검증 루프, Early Stopping, AP/Accuracy 계산
│   ├── optuna_search.py                 # Optuna 하이퍼파라미터 탐색 실행기
│   ├── image_cache.py / prefetch_images.py
│   └── smoke_test.py                    # 파이프라인 동작 스모크 테스트
└── notebooks/
    ├── Fashion_TFIDF_TextLength_LogReg_Baseline.ipynb
    ├── text_only_Astra.ipynb
    ├── image_only_Astra.ipynb
    ├── multimodal_concat_Astra.ipynb
    └── multimodal_gmu_Astra.ipynb
```

> 원본 Parquet 데이터셋과 이미지 캐시는 용량 및 라이선스 관리상 제외했습니다. 환경변수 `FASHION_DATA_DIR` 또는 `training/config.py` 경로에 분할 파일을 배치해 실행합니다.
