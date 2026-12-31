[← 전체 프로젝트 목록](../../../README.md) · [← 04. 패션 포토리뷰 유용성 예측](../README.md)

# 양자 전이학습 — 리뷰 유용성 분류의 IBM QPU 실측

| 항목 | 내용 |
|---|---|
| **구분** | 04 패션 포토리뷰 유용성 예측의 후속 실험 · 2026.09 |
| **데이터** | 04와 같은 106,673건 분할의 층화 고정 표본 — 학습 2,000 · 튜닝 500 · 모델 선택 1,000 · Final 128건 |
| **핵심 비교** | 동결 DeBERTa 텍스트 모델(고전) vs 같은 표현을 4차원으로 줄여 넣은 4큐비트 VQC (시뮬레이터 학습 → IBM QPU 측정) |
| **주요 결과** | 같은 Final 128건에서 고전 AP `0.6471` vs IBM QPU 48회 AP 평균 `0.6457`, counts 통합 AP `0.6384` — 우위·동등성 미확정 |
| **기술 스택** | `Python` `Qiskit` `qiskit-ibm-runtime (Sampler)` `PyTorch` `Transformers (DeBERTa-v3)` `scikit-learn` |

---

## 실험 설계

04 프로젝트의 텍스트 모델(동결 `DeBERTa-v3-small` + 학습된 MLP 헤드)이 만든 표현을 작은 양자 회로에 연결하고, **로컬 시뮬레이터에서 학습한 회로를 재학습 없이 실제 IBM 양자 프로세서(`ibm_kingston`)에 옮겨 측정**한 양자 전이학습 실험입니다. 학습은 고전 컴퓨터에서 수행했고, 실기기에서는 고정한 회로의 추론 측정만 수행했습니다.

```mermaid
flowchart LR
    TXT["리뷰 제목 · 본문"] --> DEB["DeBERTa-v3-small (동결) + 학습된 MLP 헤드"]
    DEB -->|"257차원 표현"| PCA["StandardScaler → PCA 4차원 (train 2,000건에만 fit)"]
    PCA -->|"RY 회전각 4개"| VQC["4큐비트 VQC (reps 2 · 학습 파라미터 17개)"]
    VQC -->|"COBYLA 로컬 학습"| SIM["시뮬레이터 비교 (Exact · Ideal · Noisy)"]
    SIM -->|"회로 · 파라미터 · 전처리 고정"| QPU["IBM QPU ibm_kingston (128건 × 1,024 shots × 48회)"]
```

- **입력**: CLS 768차원 → 학습된 `Linear 768→256` 표현 + 길이 특징(`log1p`) = 257차원 → `StandardScaler` → `PCA(4)` *(누적 분산 설명 97.60%)* → `tanh`로 제한한 RY 회전각 4개
- **회로**: RY 인코딩 뒤 회전층 3회 · CX 얽힘 2회(`reps=2`), 큐비트별 Z 기대값 4개를 선형층과 sigmoid로 읽는 출력 — 학습 파라미터 17개(회전 12 + 가중치 4 + bias 1), COBYLA(최대 1,000회 평가)로 BCE 최소화
- **시뮬레이터 단계**: Exact(상태벡터) → Ideal 1,024 shots → Noisy 1,024 shots(`FakeGuadalupeV2` 저장 보정값 기반 오류 모형)
- **실기기 단계**: `ibm_kingston`의 물리 큐비트 4개 사용 *(변환 후 RZ 44 · SX 28 · CZ 6 · 측정 4, depth 31)*, 같은 Final 128건을 1,024 shots씩 48회 측정 *(Job 14개 · 총 6,291,456 shots)*

---

## 결과

![QPU Repeat AP Comparison](figures/qpu_repeat_ap_comparison.png)

| 평가 표본 | 모델 · 집계 | AP | Accuracy | 비고 |
|---|---|---:|---:|---|
| Final Test (128건) | 고전 텍스트 모델 (동결 DeBERTa + MLP 헤드) | 0.6471 | 60.94% | Recall 0.9595 · 128건 중 78건 정답 |
| Final Test (128건) | IBM QPU 최초 1회 | 0.6194 | 50.78% | 회로 고정 뒤 첫 실행 |
| **Final Test (128건)** | **IBM QPU 48회 AP 평균** | **0.6457** | — | 회차 SD 0.0162 · 범위 0.6161~0.6801 · 48회 중 20회가 고전 AP 초과 |
| Final Test (128건) | IBM QPU 48회 counts 통합 | 0.6384 | 57.81% | Recall 0.6757 · 128건 중 74건 정답 |
| Model Selection (1,000건) | 고전 텍스트 모델 | 0.6690 | 58.50% | 시뮬레이터 비교의 기준 |
| Model Selection (1,000건) | 로지스틱 회귀 (같은 4차원 입력) | 0.6681 | 58.60% | 차원 축소 뒤 고전 대조군 |
| Model Selection (1,000건) | VQC Exact | 0.6716 | 59.70% | 상태벡터 계산 |
| Model Selection (1,000건) | VQC Ideal 1,024 shots | 0.6717 | 59.90% | 10회 평균 · SD 0.0016 |
| Model Selection (1,000건) | VQC Noisy 1,024 shots | 0.6733 | 59.94% | 10회 평균 · SD 0.0015 |

| 고전 대비 AP 차이 (Final 128건) | 차이 | 95% 구간 *(상품 단위 paired bootstrap, B = 4,000)* |
|---|---:|---|
| IBM QPU 최초 1회 − 고전 | −0.0276 | −0.0709 ~ +0.0171 |
| IBM QPU 48회 AP 평균 − 고전 | −0.0014 | −0.0226 ~ +0.0186 |
| IBM QPU 48회 counts 통합 − 고전 | −0.0086 | −0.0269 ~ +0.0111 |

- **실기기 이전 확인**: 시뮬레이터에서 학습한 파라미터 17개를 그대로 QPU에 옮겨, 같은 128건에서 고전 기준과 가까운 AP 평균(차이 −0.0014) 관측
- **집계 정의에 따른 차이**: 회차별 AP의 평균 `0.6457` · 리뷰별 확률 평균의 AP `0.6387` · counts 통합의 AP `0.6384` — 반복한 성능의 평균과 반복을 합친 분류기의 성능을 구분해 보고
- **결론의 범위**: 세 구간 모두 0을 포함하지만 동등성 검정은 아님. 작은 Final 표본(128건), 최초 1회 뒤 사후에 추가한 47회, 실제 장비와 다른 노이즈 모형 때문에 **양자 우위나 동등성은 주장하지 않음**
- **고전 대조군**: 같은 4차원 입력의 로지스틱 회귀가 이미 고전 텍스트 모델과 비슷한 AP(`0.6681` vs `0.6690`) — 관측한 성능을 양자 회로 고유의 효과로 해석하지 않음

---

## 구성

```text
├── figures/
│   └── qpu_repeat_ap_comparison.png        # Final 128건: 고전 기준 vs IBM QPU 48회
└── results/
    ├── final128_metrics.csv                # 고전 · QPU 집계별 지표와 혼동행렬
    ├── qpu_repeat_ap.csv                   # QPU 48회 회차별 AP
    ├── qpu_repeat_summary.csv              # 반복 측정 요약 (shots, 평균, SD, 범위)
    ├── selection1000_metrics.csv           # 시뮬레이터 비교 (Exact · Ideal · Noisy)
    └── paired_bootstrap_ap_difference.csv  # 고전 대비 AP 차이의 95% 구간
```

공개 범위는 집계 지표와 회차별 AP까지입니다. 실험 코드, 리뷰 식별 키·정답 배열, 원시 측정값(counts)은 포함하지 않았습니다.
