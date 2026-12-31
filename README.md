# 서울대학교 KDT 빅데이터·핀테크 AI 13기

서울대학교 **KDT 빅데이터·핀테크 AI 고급 전문가 과정 13기** *(2026.06.30 ~ 2027.01.29 예정)* 프로젝트 모음입니다.  
금융 데이터 분석, 웹 시각화, 멀티모달 딥러닝, 블록체인, LLM·RAG, 기업 캡스톤까지 실제 문제를 정의하고 구현·검증한 작업을 정리했습니다.

---

## 주요 프로젝트

| 프로젝트 | 핵심 문제와 접근 | 주요 결과 / 산출물 | 링크 |
|---|---|---|---|
| **기업 캡스톤 — 콘텐츠 기획 지원 데스크톱 앱** *(2026.11~진행 중)* | 사내 보안 환경에서 트렌드 탐색·콘티 작성·시안 확인·PPTX 점검을 묶는 Windows 설치형 앱 구축 | WebView2 셸·PyInstaller 패키징, 서명(`.pack`/`.sig`) 검증, IPTC 출처 기록, 합성 데이터 자동 테스트 | [케이스 스터디](projects/09-enterprise-capstone-summary/) |
| **LendingClub 대출 투자 전략 비교** *(2026.07)* | 동일 대출 표본에서 부도 예측(`Logistic L2`)과 수익률 예측(`XGBRegressor`)의 실제 투자 성과 비교 | 외부 테스트 744,608건 기준 Sharpe `0.1211` vs `0.0442`, 부도율 `10.56%` vs `5.46%` | [상세 · 코드](projects/01-lendingclub-credit-risk/) |
| **패션 포토리뷰 유용성 예측** *(2026.09)* | 신규 포토리뷰 106,673건 대상 `parent_asin` 분리 분할 후 TF-IDF vs DeBERTa+DINOv2 멀티모달(GMU/Concat/BLIP) 비교 | Model Selection AP `0.6915` (GMU 선정) → Final Test AP `0.6989`, Accuracy `62.60%` | [상세 · 코드](projects/04-fashion-review-helpfulness/) |
| **나혼자산다 in 시흥** *(2026.08)* | 시흥시 생활 인프라·전월세 실거래가·청년 공공임대·러닝코스·AI 도우미를 통합한 동네 추천 웹앱 | FastAPI 백엔드, 공공·인프라 정제 파이프라인, Naver Maps·보행 동선 지도, Cloudtype 배포 | [요약](projects/02-siheung-youth-housing-map/) · [코드](https://github.com/snsrhoeho/SNU_-visualization) |

---

## 전체 프로젝트 목록

| # | 프로젝트 | 시기 | 구분 | 핵심 내용 | 링크 |
|---|---|---|---|---|---|
| 01 | **LendingClub 대출 투자 전략 비교** | 2026.07 | 팀 (2조) | 부도 예측 vs 수익률 예측 Strict OOS 비교 (외부 테스트 744,608건) | [상세 · 코드](projects/01-lendingclub-credit-risk/) |
| 02 | **나혼자산다 in 시흥** | 2026.08 | 팀 (2조) | 시흥시 생활 인프라·전월세 실거래가·러닝코스·AI 도우미 FastAPI 웹앱 | [요약](projects/02-siheung-youth-housing-map/) · [코드](https://github.com/snsrhoeho/SNU_-visualization) |
| 03 | **SK하이닉스 뉴스·주가 변동 분석** | 2026.08 | 개인 | 거래일 정렬·TF-IDF/PCA/KMeans·Spearman 상관분석 FastAPI 대시보드 | [요약](projects/03-skhynix-news-analytics/) · [코드](https://github.com/snsrhoeho/private) |
| 04 | **패션 포토리뷰 유용성 예측** | 2026.09 | 팀 (2조) | Amazon Fashion 106,673건 멀티모달(DeBERTa+DINOv2 GMU/Concat) 비교 | [상세 · 코드](projects/04-fashion-review-helpfulness/) |
| 05 | **OriginChain — AI 콘텐츠 이력 검증** | 2026.09 | 팀 (2조) | C2PA 상태 불일치 완화용 Solidity 허가형 레지스트리 및 로컬 EVM PoC | [상세 · 코드](projects/05-originchain-ai-provenance/) |
| 06 | **펄세권 버블티 키오스크** | 2026.10 | 팀 | RAG 조건·극성 파서, 예산·제외 옵션 검증 및 회귀 테스트 고도화 | [요약](projects/06-pearlsewon-rag-kiosk/) · [코드](https://github.com/gimini1016/pearlsewon-kiosk) · [시연](https://pearlsewon-kiosk.vercel.app) |
| 07 | **이화여대 학사행정 AI Work Agent** | 2026.10 | 팀 | `robots.txt` 준수 SQLite 크롤러 및 RAG 문서 선별·품질 게이트(8,449건) | [요약](projects/07-ewha-academic-work-agent/) · [코드](https://github.com/snu-sng/ai-work-agent) |
| 08 | **영어회화 AI 챗봇 & 프롬프트 검증** | 2026.10 | 팀 (3조) | OpenAI Responses API·TTS 노트북, 오프라인 테스트 10종, 프롬프트 상태 검증 | [상세 · 코드](projects/08-english-speaking-chatbot/) |
| 09 | **기업 캡스톤 — 콘텐츠 기획 지원 데스크톱 앱** | 2026.11~진행 중 | 팀 | Windows WebView2 앱 셸, 로컬 AI 엔진 패키징, 서명 업데이트, 콘티·PPTX 점검 | [케이스 스터디](projects/09-enterprise-capstone-summary/) |

---

## 기술 스택

| 영역 | 기술 |
|---|---|
| 데이터 · ML / DL | `Python` `pandas` `scikit-learn` `XGBoost` `PyTorch` `Transformers (DeBERTa-v3, DINOv2)` `Optuna` |
| LLM · RAG · 수집 | `OpenAI API` `BGE-M3` `Qdrant` `규칙 기반 조건 검증` `lxml` `SQLite` |
| 웹 · 백엔드 · 배포 | `FastAPI` `HTML/CSS/JS` `Naver Maps API` `Docker` `Cloudtype` `Vercel` |
| 블록체인 · 데스크톱 | `Solidity` `web3.py` `eth-tester` `Windows WebView2` `PyInstaller` |

---

- 과정 교과목과 프로젝트 연결: [docs/curriculum-overview.md](docs/curriculum-overview.md)
