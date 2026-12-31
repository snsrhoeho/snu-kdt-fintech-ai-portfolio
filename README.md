# 서울대학교 KDT 빅데이터·핀테크 AI 13기

[![Portfolio CI](https://github.com/snsrhoeho/snu-kdt-fintech-ai-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/snsrhoeho/snu-kdt-fintech-ai-portfolio/actions/workflows/ci.yml)

서울대학교 **KDT 빅데이터·핀테크 AI 고급 전문가 과정 13기** *(2026.06.30 ~ 2027.01.29 예정)* 프로젝트 포트폴리오입니다.  
금융 데이터 분석, 멀티모달 딥러닝, 웹 시각화, LLM·RAG, 블록체인, 기업 연계 데스크톱 시스템까지 직접 문제를 정의하고 구현·검증한 작업을 정리했습니다.

[핵심 프로젝트](#핵심-프로젝트) · [결과 미리보기](#주요-실험-결과-미리보기) · [영역별 전체 목록 (9)](#영역별-전체-목록) · [기술 스택](#기술-스택) · [과정 연결](docs/curriculum-overview.md)

<details>
<summary>English Overview</summary>

A consolidated portfolio of 9 projects completed during the **Seoul National University KDT Big Data & Fintech AI Program (13th Cohort, Jun 2026 – Jan 2027)**, covering quantitative credit-risk modeling, multimodal deep learning (`DeBERTa-v3` + `DINOv2` GMU), FastAPI web visualizations, constraint-aware RAG & web-crawling pipelines, an EVM provenance PoC (`Solidity`), and an anonymized enterprise Windows desktop capstone (`WebView2` + `PyInstaller`). Automated CI validates Python syntax, notebook JSON integrity, offline unit tests, Markdown links, and secret/path hygiene on every push.

</details>

---

## 핵심 프로젝트

| 프로젝트 | 문제와 접근 | 검증 결과 / 핵심 산출물 | 상세 |
|---|---|---|---|
| **기업 캡스톤 — 콘텐츠 기획 지원 데스크톱 앱** *(2026.11~진행 중)* | 사내 보안·오프라인 환경에서 트렌드 탐색·콘티 작성·시안 확인·PPTX 점검을 묶는 Windows 설치형 앱 설계·구현 | WebView2 셸 · PyInstaller 패키징 · 서명(`.pack`/`.sig`) 검증 · `git worktree` 멀티 레포 병합 · PNG IPTC 출처 기록 · 합성 데이터 자동 테스트 | [케이스 스터디](projects/09-enterprise-capstone-summary/) |
| **LendingClub 대출 투자 전략 비교** *(2026.07)* | 동일 대출 표본에서 부도 예측(`Logistic L2`)과 수익률 예측(`XGBRegressor`)의 Strict OOS 투자 성과 비교 | 11개 후보 5-seed → 대표 2종 50-seed 임계값 고정 → 외부 테스트 **744,608건** Sharpe `0.1211` vs `0.0442`, 부도율 `10.56%` vs `5.46%` | [분석 · 코드](projects/01-lendingclub-credit-risk/) |
| **패션 포토리뷰 유용성 예측** *(2026.09)* | 신규 포토리뷰 106,673건을 `parent_asin` 기준 6:2:1:1 분리 후 TF-IDF vs DeBERTa+DINOv2 멀티모달(GMU/Concat/BLIP) 공정 비교 | Model Selection AP `0.6915`(GMU 선정) → Final Test AP **`0.6989`**, Accuracy `62.60%` *(HF revision 고정 · 파라미터 매칭)* | [실험 · 코드](projects/04-fashion-review-helpfulness/) |
| **나혼자산다 in 시흥** *(2026.08)* | 시흥시 생활 인프라·법정동 전월세 실거래가·청년 공공임대·러닝코스·AI 도우미를 통합한 동네 추천 웹 서비스 | FastAPI 백엔드 · 실거래가/인프라 정제 파이프라인 · Naver Maps/보행 동선 지도 · Docker/Cloudtype 배포 | [요약](projects/02-siheung-youth-housing-map/) · [코드](https://github.com/snsrhoeho/SNU_-visualization) |

---

## 주요 실험 결과 미리보기

| LendingClub 외부 테스트 (744,608건) | Amazon Fashion 포토리뷰 모델 비교 (n = 10,667) | 양자 전이학습 IBM QPU 실측 (n = 128, 48회) |
| :---: | :---: | :---: |
| [![LendingClub Strategy Comparison](projects/01-lendingclub-credit-risk/figures/strategy_comparison_summary.png)](projects/01-lendingclub-credit-risk/) | [![Fashion Model AP Comparison](projects/04-fashion-review-helpfulness/figures/model_comparison_ap.png)](projects/04-fashion-review-helpfulness/) | [![Quantum Transfer Learning QPU AP](projects/04-fashion-review-helpfulness/quantum-transfer-learning/figures/qpu_repeat_ap_comparison.png)](projects/04-fashion-review-helpfulness/quantum-transfer-learning/) |
| [01. 상세 분석 및 노트북 →](projects/01-lendingclub-credit-risk/) | [04. 상세 실험 및 학습 모듈 →](projects/04-fashion-review-helpfulness/) | [04-Q. 상세 실험 및 QPU 측정 결과 →](projects/04-fashion-review-helpfulness/quantum-transfer-learning/) |

---

## 영역별 전체 목록

### 1. 금융 · 데이터 분석 · 딥러닝

| # | 프로젝트 | 시기 | 구분 | 핵심 기술 | 링크 |
|---|---|---|---|---|---|
| 01 | **LendingClub 대출 투자 전략 비교** — 부도 예측 vs 수익률 예측 | 2026.07 | 팀 (2조) | `scikit-learn` `XGBoost` `Strict OOS` | [폴더 보기](projects/01-lendingclub-credit-risk/) |
| 04 | **패션 포토리뷰 유용성 예측** — DeBERTa + DINOv2 멀티모달 비교 | 2026.09 | 팀 (2조) | `PyTorch` `Transformers` `GMU` `Optuna` | [폴더 보기](projects/04-fashion-review-helpfulness/) |

### 2. LLM · RAG · AI Agent

| # | 프로젝트 | 시기 | 구분 | 핵심 기술 | 링크 |
|---|---|---|---|---|---|
| 06 | **펄세권 버블티 키오스크** — 극성·예산 제약 RAG 검색 & 회귀 테스트 | 2026.10 | 팀 | `OpenAI API` `JSONL RAG` `unittest` | [요약](projects/06-pearlsewon-rag-kiosk/) · [코드](https://github.com/gimini1016/pearlsewon-kiosk) · [시연](https://pearlsewon-kiosk.vercel.app) |
| 07 | **이화여대 학사행정 AI Work Agent** — 공개 문서 크롤러 & RAG 품질 게이트 | 2026.10 | 팀 | `lxml` `SQLite` `BGE-M3` `Qdrant` | [요약](projects/07-ewha-academic-work-agent/) · [코드](https://github.com/snu-sng/ai-work-agent) |
| 08 | **영어회화 AI 챗봇 & 프롬프트 검증** — Responses API·TTS·상태 유지 실험 | 2026.10 | 팀 (3조) | `OpenAI Responses API` `TTS` `unittest` | [폴더 보기](projects/08-english-speaking-chatbot/) |

### 3. 웹 시각화 · 백엔드 서비스

| # | 프로젝트 | 시기 | 구분 | 핵심 기술 | 링크 |
|---|---|---|---|---|---|
| 02 | **나혼자산다 in 시흥** — 생활 조건 기반 동네 탐색·주거 비교 웹앱 | 2026.08 | 팀 (2조) | `FastAPI` `Naver Maps` `GeoJSON` `Cloudtype` | [요약](projects/02-siheung-youth-housing-map/) · [코드](https://github.com/snsrhoeho/SNU_-visualization) |
| 03 | **SK하이닉스 뉴스·주가 변동 분석** — 거래일 정렬·상관분석·오프라인 폴백 | 2026.08 | 개인 | `FastAPI` `TF-IDF` `SciPy` `SQLite` `pytest` | [요약](projects/03-skhynix-news-analytics/) · [코드](https://github.com/snsrhoeho/private) |

### 4. 시스템 엔지니어링 · 블록체인

| # | 프로젝트 | 시기 | 구분 | 핵심 기술 | 링크 |
|---|---|---|---|---|---|
| 05 | **OriginChain — AI 콘텐츠 이력 검증 PoC** — 허가형 레지스트리 & 로컬 EVM | 2026.09 | 팀 (2조) | `Solidity` `web3.py` `eth-tester` | [폴더 보기](projects/05-originchain-ai-provenance/) |
| 09 | **기업 캡스톤 — 콘텐츠 기획 지원 데스크톱 앱** *(비공개 케이스 스터디)* | 2026.11~진행 중 | 팀 | `WebView2` `PyInstaller` `IPTC` `pytest` | [케이스 스터디](projects/09-enterprise-capstone-summary/) |

---

## 기술 스택

| 영역 | 기술 |
|---|---|
| 데이터 · ML / DL | `Python` `pandas` `scikit-learn` `XGBoost` `PyTorch` `Transformers (DeBERTa-v3, DINOv2)` `Optuna` |
| LLM · RAG · 수집 | `OpenAI API` `BGE-M3` `Qdrant` `규칙 기반 조건 검증` `lxml` `SQLite` |
| 웹 · 백엔드 · 배포 | `FastAPI` `HTML/CSS/JS` `Naver Maps API` `Docker` `Cloudtype` `Vercel` |
| 블록체인 · 데스크톱 | `Solidity` `web3.py` `eth-tester` `Windows WebView2` `PyInstaller` |
| 품질 · 자동화 | `pytest` `unittest` `node --test` `GitHub Actions` |

---

## 자동 검증 (CI)

[Portfolio CI](.github/workflows/ci.yml)가 푸시·PR마다 아래 5개 항목을 자동 점검합니다.
- 전체 Python 파일 문법 검사 (`py_compile`)
- 전체 Jupyter 노트북 JSON / `nbformat` 무결성 검증
- 오프라인 단위 테스트 (`projects/08-english-speaking-chatbot`, 10 tests)
- 전체 상대 Markdown 링크 정합성 검사
- 비밀키·`.env`·로컬 개인 경로 유입 차단 가드

```bash
# 로컬 오프라인 테스트 실행 예시 (API 키 불필요)
cd projects/08-english-speaking-chatbot
python -m unittest -v test_chatbot.py test_speech.py
```

- 과정 교과목과 프로젝트 연결: [docs/curriculum-overview.md](docs/curriculum-overview.md)
