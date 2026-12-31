# 01. LendingClub 대출 투자 전략 비교: 부도 예측 vs. 수익률 예측

> **과목**: 통계·데이터사이언스 (2조 팀 프로젝트) · **시기**: 2026.07  
> **상태**: Google Drive 프로젝트 코드·결과 요약 정제 수록 *(대용량 CSV 및 모델 바이너리 제외)*

## 1. 문제 정의

P2P 대출 투자에서는 부도 가능성이 낮은 대출을 고르는 것도 중요하지만, 투자자 입장에서는 동일 만기 국채 대비 충분한 초과수익을 얻을 수 있는지도 함께 고려해야 합니다.

본 프로젝트는 **동일한 대출 표본·설명변수·데이터 분할** 조건에서 예측 목표만 달리했을 때 실제 투자 의사결정과 성과가 어떻게 달라지는지 비교했습니다.

- **부도 예측 전략 (Classification)**: 예측 부도확률이 임계값 이하인 대출 승인 → 부도위험 최소화
- **수익률 예측 전략 (Regression)**: 예측 연율화 HPR(Holding Period Return)이 임계값 이상인 대출 승인 → 예상 수익 극대화

## 2. 평가 설계 (Strict Out-of-Sample)

예측값은 **승인/거절 결정**에만 사용하고, 실제 투자 성과는 각 대출의 **실현 HPR**로 계산했습니다.

- **승인 대출**: 실제 연율화 HPR 적용
- **거절 대출**: 동일 발행 시점·만기의 미국 국채 수익률 적용
- **초과수익률**: 전략 수익률 − 대응 국채 수익률
- **평가지표**: 대출별 초과수익률의 횡단면 평균 ÷ 표준편차(횡단면 Sharpe Ratio)

### 검증 절차
1. 11개 후보 모델(회귀 5종, 분류 6종)을 5개 시드로 비교해 대표 모델 2종 선정 (`XGBRegressor`, `LogisticRegression_L2`)
2. 대표 모델 2종을 50개 랜덤 시드로 반복 실험해 각 시드의 Validation 최적 임계값 도출
3. 50회 Validation 임계값의 **중앙값**을 최종 투자 기준으로 고정 (`XGBRegressor: 0.0205`, `LogisticRegression_L2: 0.0890`)
4. 개발 과정에 사용하지 않은 **외부 테스트 데이터(744,608건)**에 고정 임계값을 1회만 적용해 최종 평가

## 3. 주요 결과

### 후보 모델 비교 (5-Seed Validation Sharpe)

![11 Candidate Models Validation Sharpe](figures/candidate_validation_sharpe.png)

### 대표 모델 최종 비교 (Internal 50-Seed vs. External Test)

![Strategy Comparison Summary](figures/strategy_comparison_summary.png)

| 전략 (대표 모델) | 고정 임계값 | 외부 테스트 승인율 | 승인 대출 수 | 승인 대출 부도율 | 평균 초과수익률 | 외부 테스트 Sharpe | 보조 지표 |
|---|---:|---:|---:|---:|---:|---:|---|
| 부도 예측 (`LogisticRegression_L2`) | `0.0890` | 19.84% | 147,708건 | **5.46%** | +0.13% | 0.0442 | ROC-AUC 0.7190 / PR-AUC 0.3798 |
| 수익률 예측 (`XGBRegressor`) | `0.0205` | 23.02% | 171,428건 | 10.56% | **+0.44%** | **0.1211** | R² 0.0712 / RMSE 0.1061 |

### 추가 분석에서 확인한 점
- **승인 대출만 비교**: 거절 자금의 국채 투자 가정을 제외하고 승인 대출군만 비교해도 수익률 예측 전략의 위험조정성과가 더 높게 유지되었습니다.
- **동일 승인율(10% / 20% / 30%) 통제**: 두 전략의 승인 규모를 동일하게 맞춰도 모든 구간에서 수익률 예측 전략의 Sharpe Ratio가 높았으며, 두 전략 모두 20% 부근에서 정점을 보였습니다.
- **낮은 R²의 해석**: 외부 테스트 R²는 `0.0712`로 개별 대출의 절대 수익률을 정밀하게 맞추진 못하지만, 예측 HPR과 실제 HPR 간 양의 순위 상관(보고서 기준 Spearman 약 `0.24`)이 있어 상대적으로 수익성이 높은 대출을 상위에 배치하는 효과가 나타났습니다.

## 4. 해석 시 유의사항 및 한계

- 대표 모델이 서로 다른 알고리즘 계열(`LogisticRegression_L2` vs `XGBRegressor`)이므로, 성과 차이를 목표변수만의 순수 효과로 100% 분리해 해석할 수는 없습니다.
- 본 지표는 시계열 포트폴리오 Sharpe가 아닌 대출별 초과수익률의 횡단면 비교 지표입니다.
- 향후에는 부도확률 예측과 정상상환/부도 조건부 수익률 예측을 결합한 하이브리드 전략으로 확장하는 방향을 도출했습니다.

## 5. 수록 파일

```text
01-lendingclub-credit-risk/
├── notebooks/
│   ├── 01_preprocessing.ipynb           # LendingClub 데이터 전처리 파이프라인
│   └── 02_strict_oos_modeling.ipynb     # 후보 모델 비교, 50-seed 임계값 확정 및 외부 테스트 평가
├── results/
│   ├── 02_candidate_5seed_summary.csv   # 11개 후보 모델 5-seed 요약
│   ├── 03_logistic_regularization_table.csv
│   ├── 05_representative_50seed_summary.csv
│   ├── 06_final_thresholds.csv          # 확정된 중앙값 임계값
│   └── 07_external_test_summary.csv     # 외부 테스트(744,608건) 최종 지표
└── figures/
    ├── candidate_validation_sharpe.png
    └── strategy_comparison_summary.png
```

> 대용량 원본/전처리 CSV(`500MB~1.2GB`)와 `.joblib` 모델 파일은 저장소 용량 및 배포 정책상 제외했습니다. 노트북 실행 시 환경변수 `LENDINGCLUB_PROJECT_DIR`로 로컬 데이터 폴더를 지정할 수 있습니다.
