# 서울대학교 KDT 빅데이터·핀테크 AI 13기

서울대학교 **KDT 빅데이터·핀테크 AI 고급 전문가 과정 13기** *(2026.06.30 ~ 2027.01.29 예정)* 에서 진행한 프로젝트 모음입니다.

금융 데이터 분석, 웹 시각화, 멀티모달 딥러닝, 블록체인, LLM·RAG, 기업 캡스톤까지 직접 문제를 정의하고 구현·검증한 작업을 정리했습니다.

---

## 프로젝트 목록

| # | 프로젝트 | 시기 | 구분 | 핵심 내용 | 링크 |
|---|---|---|---|---|---|
| 01 | **LendingClub 대출 투자 전략 비교** | 2026.07 | 팀 (2조) | 부도 예측(Logistic L2) vs 수익률 예측(XGBRegressor)의 외부 테스트 투자 성과(Sharpe Ratio) 비교 | [상세 · 코드](projects/01-lendingclub-credit-risk/) |
| 02 | **나혼자산다 in 시흥** | 2026.08 | 팀 (2조) | 시흥시 생활 인프라·전월세 실거래가·러닝코스·AI 도우미를 묶은 동네 추천 FastAPI 웹앱 | [요약](projects/02-siheung-youth-housing-map/) · [코드](https://github.com/snsrhoeho/SNU_-visualization) |
| 03 | **SK하이닉스 뉴스·주가 변동 분석** | 2026.08 | 개인 | 일별 주가와 뉴스 키워드·감성을 거래일 기준으로 정렬해 상관관계를 탐색하는 FastAPI 대시보드 | [요약](projects/03-skhynix-news-analytics/) · [코드](https://github.com/snsrhoeho/private) |
| 04 | **패션 포토리뷰 유용성 예측** | 2026.09 | 팀 (2조) | Amazon Fashion 리뷰 106,673건 대상 TF-IDF 베이스라인과 DeBERTa+DINOv2 멀티모달(GMU/Concat) 비교 | [상세 · 코드](projects/04-fashion-review-helpfulness/) |
| 05 | **OriginChain — AI 콘텐츠 이력 검증** | 2026.09 | 팀 (2조) | 플랫폼 간 C2PA 상태 불일치 완화를 위한 허가형 레지스트리(Solidity)와 로컬 EVM PoC | [상세 · 코드](projects/05-originchain-ai-provenance/) |
| 06 | **펄세권 버블티 키오스크** | 2026.10 | 팀 | 버블티 주문 키오스크의 RAG 검색·조건 검증(예산·제외 옵션) 고도화 및 회귀 테스트 구현 | [요약](projects/06-pearlsewon-rag-kiosk/) · [코드](https://github.com/gimini1016/pearlsewon-kiosk) |
| 07 | **이화여대 학사행정 AI Work Agent** | 2026.10 | 팀 | 학사 문의 Agent용 공개 학사 문서 크롤러와 RAG 선별·품질 검사 파이프라인 구축 | [요약](projects/07-ewha-academic-work-agent/) · [코드](https://github.com/snu-sng/ai-work-agent) |
| 08 | **영어회화 AI 챗봇 & 프롬프트 검증** | 2026.10 | 팀 (3조) | OpenAI API·TTS 기반 CEFR 회화 연습 노트북 구현 및 프롬프트 상태 유지 한계 검증 | [상세 · 코드](projects/08-english-speaking-chatbot/) |
| 09 | **기업 캡스톤 — 콘텐츠 기획 지원 데스크톱 앱** | 2026.11~진행 중 | 팀 | Windows 데스크톱 앱 셸, 로컬 AI 엔진 패키징, 서명 업데이트, 콘티·PPTX 검증 기능 개발 | [요약](projects/09-enterprise-capstone-summary/) |

---

## 기술 스택

- **데이터 · ML/DL**: Python, pandas, scikit-learn, XGBoost, PyTorch, Hugging Face Transformers (`DeBERTa-v3`, `DINOv2`), Optuna
- **LLM · RAG · 수집**: OpenAI API, BGE-M3, Qdrant, 규칙 기반 제약 검증, `lxml` · SQLite 웹 크롤링
- **웹 · 백엔드 · 배포**: FastAPI, HTML/CSS/JavaScript, Naver Maps API, Docker, Cloudtype, Vercel
- **블록체인 · 데스크톱**: Solidity, `web3.py`, `eth-tester`, WebView2, PyInstaller

---

- 과정 교과목과 프로젝트 연결 흐름: [docs/curriculum-overview.md](docs/curriculum-overview.md)
