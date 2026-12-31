# 서울대학교 KDT 빅데이터·핀테크 AI 13기 포트폴리오

서울대학교 **K-Digital Training 빅데이터·핀테크 AI 고급 전문가 과정 13기** *(2026.06.30 ~ 2027.01.29 예정, 수강 중)* 에서 진행한 팀·개인 프로젝트를 한곳에 정리한 통합 포트폴리오 저장소입니다.

- 이미 공개 저장소로 관리 중인 프로젝트는 기존 저장소를 수정하지 않고, 핵심 내용·본인 담당 역할·원본 링크를 정리해 연결했습니다.
- Google Drive에만 보관되어 있던 프로젝트는 실행 가능한 코드·노트북·요약 결과를 선별·정제해 본 저장소에 수록했습니다.
- 모든 프로젝트에서 API 키, `.env`, 인증 토큰, 대용량 원본 데이터, 강의 교안, 기업 비공개 자료는 제외했습니다.

---

## 프로젝트 한눈에 보기

| # | 프로젝트 | 영역 / 시기 | 형태 | 핵심 내용 | 상세 / 코드 |
|---|---|---|---|---|---|
| 01 | **LendingClub 대출 투자 전략 비교** | 통계·데이터사이언스 (2026.07) | 팀 (2조) | 부도 예측(Logistic L2) vs 수익률 예측(XGBRegressor)의 Strict OOS 투자 성과(Sharpe Ratio) 비교 | [프로젝트 보기](projects/01-lendingclub-credit-risk/) |
| 02 | **나혼자산다 in 시흥** | 시각화·웹개발 (2026.08) | 팀 (2조, 주도) | 시흥시 생활 인프라·법정동 전월세 실거래가·러닝코스·AI 도우미를 결합한 FastAPI 웹 대시보드 | [요약](projects/02-siheung-youth-housing-map/) · [원본 Repo](https://github.com/snsrhoeho/SNU_-visualization) |
| 03 | **SK하이닉스 뉴스 신호·주가 분석** | 시각화·웹개발 (2026.08) | 개인 | 일별 주가와 뉴스 키워드·감성의 거래일 정렬 및 탐색적 상관분석 FastAPI 대시보드 | [요약](projects/03-skhynix-news-analytics/) · [원본 Repo](https://github.com/snsrhoeho/private) |
| 04 | **패션 포토리뷰 유용성 예측** | 기계학습·딥러닝 (2026.09) | 팀 (2조) | Amazon Fashion 리뷰 106,673건 대상 TF-IDF 베이스라인 및 DeBERTa+DINOv2 멀티모달(GMU/Concat) 비교 | [프로젝트 보기](projects/04-fashion-review-helpfulness/) |
| 05 | **OriginChain — AI 콘텐츠 출처 검증 PoC** | 블록체인 (2026.08~09) | 팀 (2조) | 플랫폼 간 C2PA 인증 상태 불일치 완화를 위한 허가형 레지스트리 스마트 컨트랙트(Solidity) 및 로컬 EVM PoC | [프로젝트 보기](projects/05-originchain-ai-provenance/) |
| 06 | **펄세권 버블티 키오스크 (AI RAG)** | AI 응용 (2026.10) | 팀 | 버블티 주문 프로토타입의 **RAG 고도화**(예산·제외 조건 파싱, 상황 확장, 답변 완결성 회귀 테스트) 담당 | [요약](projects/06-pearlsewon-rag-kiosk/) · [원본 Repo](https://github.com/gimini1016/pearlsewon-kiosk) |
| 07 | **이화여대 학사행정 AI Work Agent** | 응용사례 특강 (2026.10) | 팀 | 학사 문의 처리 Agent의 **공공 학사 자료 웹 크롤링 및 RAG 문서 선별·품질 게이트 파이프라인** 담당 | [요약](projects/07-ewha-academic-work-agent/) · [원본 Repo](https://github.com/snu-sng/ai-work-agent) |
| 08 | **영어회화 AI 챗봇 프로토타입** | AI 응용 (2026.10) | 팀 (3조) | OpenAI Responses API·TTS 기반 CEFR 회화 연습 노트북, 키 마스킹·오류 처리 및 프롬프트 검증 실험 | [프로젝트 보기](projects/08-english-speaking-chatbot/) |
| 09 | **기업 캡스톤 — 캐릭터 IP 기획 지원 데스크톱 앱** *(익명화)* | 기업 캡스톤 (2026.11~진행 중) | 팀 | Windows 데스크톱 앱 셸·로컬 AI 엔진 패키징·서명 배포·콘티/슬라이드 검증 워크플로 *(코드·기업 데이터 비공개, 요약만 수록)* | [케이스 스터디](projects/09-enterprise-capstone-summary/) |

---

## 주요 기술 스택

- **데이터 분석 · 머신러닝 · 딥러닝**: Python, pandas, scikit-learn, XGBoost, PyTorch, Hugging Face Transformers (`DeBERTa-v3`, `DINOv2`), Optuna
- **LLM · RAG · 데이터 수집**: OpenAI API, BGE-M3, Qdrant, 규칙 기반 제약 검증, `lxml` · SQLite 기반 웹 크롤링 및 문서 품질 게이트
- **백엔드 · 웹 시각화 · 배포**: FastAPI, HTML/CSS/JavaScript, Naver Maps API, Docker, Cloudtype, Vercel
- **블록체인 · 데스크톱 패키징**: Solidity, `web3.py`, `eth-tester`, PyInstaller, WebView2

---

## 과정 및 디렉터리 안내

- 전체 수강 과목과 프로젝트 연계 흐름은 [docs/curriculum-overview.md](docs/curriculum-overview.md)에서 확인할 수 있습니다.
- 본 저장소의 모든 코드 실행 시 외부 API 키가 필요한 경우 각 프로젝트의 `.env.example`을 참고해 로컬 `.env`에만 설정합니다.
