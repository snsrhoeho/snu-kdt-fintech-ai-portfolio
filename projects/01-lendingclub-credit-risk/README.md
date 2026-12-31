[← 전체 프로젝트 목록](../../README.md)

# LendingClub 대출 투자 전략 비교

| 항목 | 내용 |
|---|---|
| **과목 / 구분** | 통계·데이터사이언스 · 팀 프로젝트(2조) · 2026.07 |
| **핵심 비교** | 부도 예측(`LogisticRegression_L2`) vs 수익률 예측(`XGBRegressor`) Strict OOS 투자 성과 |
| **주요 결과** | 외부 테스트 744,608건 기준 Sharpe `0.1211` vs `0.0442`, 승인 대출 부도율 `10.56%` vs `5.46%` |
| **기술 스택** | `Python` `pandas` `scikit-learn` `XGBoost` `matplotlib` |

---

## 비교 설계 및 검증 파이프라인

동일한 대출 표본과 설명변수를 사용해 <b>부도 예측 전략(Classification)</b>과 <b>수익률 예측 전략(Regression)</b>의 실제 투자 성과를 비교했습니다.

```mermaid
flowchart LR
    DATA["개발 데이터"] --> S1["11개 후보 모델 (5-seed 비교)"]
    S1 -->|"대표 2종 선정"| S2["50-seed 반복 검증 (Validation Sharpe 최대 임계값)"]
    S2 -->|"50회 임계값 중앙값 고정"| FROZEN["고정 기준: LogReg 0.0890 / XGB 0.0205"]
    FROZEN -->|"개발 미사용 외부 테스트 1회 적용"| EXT["외부 테스트 (744,608건)"]
    EXT --> METRIC["실현 HPR vs 국채 수익률 → 횡단면 Sharpe"]
```

- **부도 예측 전략**: 예측 부도확률이 임계값 이하인 대출 승인 (`LogisticRegression_L2`)
- **수익률 예측 전략**: 예측 연율화 HPR이 임계값 이상인 대출 승인 (`XGBRegressor`)
- **성과 계산**: 승인 대출은 실현 HPR, 거절 대출은 동일 발행 시점·만기 미국 국채 수익률을 적용해 초과수익률(전략 − 국채)의 횡단면 Sharpe Ratio 산출

---

## 결과

![11 Candidate Models Validation Sharpe](figures/candidate_validation_sharpe.png)

![Strategy Comparison Summary](figures/strategy_comparison_summary.png)

| 전략 (대표 모델) | 임계값 | 승인율 | 승인 건수 | 승인 대출 부도율 | 평균 초과수익률 | 외부 테스트 Sharpe | 보조 지표 |
|---|---:|---:|---:|---:|---:|---:|---|
| 부도 예측 (`LogisticRegression_L2`) | `0.0890` | 19.84% | 147,708건 | **5.46%** | +0.13% | 0.0442 | ROC-AUC 0.7190 / PR-AUC 0.3798 |
| 수익률 예측 (`XGBRegressor`) | `0.0205` | 23.02% | 171,428건 | 10.56% | **+0.44%** | **0.1211** | R² 0.0712 / RMSE 0.1061 |

- **승인 대출만 비교**: 국채 배분 가정을 제외해도 수익률 예측 전략의 Sharpe가 더 높음
- **동일 승인율(10% / 20% / 30%) 비교**: 모든 구간에서 수익률 예측 전략 우세, 두 전략 모두 20% 부근 정점
- **낮은 R²(`0.0712`) 해석**: 절대 수익률 예측보다 상대 순위 정렬(Spearman 약 `0.24`) 효과로 초과수익 발생

---

## 구성 및 실행

```text
├── notebooks/
│   ├── 01_preprocessing.ipynb         # 데이터 전처리
│   └── 02_strict_oos_modeling.ipynb   # 후보 비교, 50-seed 임계값 확정, 외부 테스트
├── results/                           # 실험 요약 CSV (5-seed, 50-seed, 임계값, 외부 테스트)
└── figures/                           # 결과 비교 차트
```

로컬 실행 시 `LENDINGCLUB_PROJECT_DIR` 환경변수에 데이터 폴더 경로를 지정합니다.
