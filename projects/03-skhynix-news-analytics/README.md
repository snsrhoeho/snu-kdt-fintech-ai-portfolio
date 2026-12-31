# 03. 뉴스 신호와 SK하이닉스 주가 변동 분석 대시보드

> **과목**: 시각화 및 웹개발 (개인 프로젝트) · **시기**: 2026.08  
> **원본 GitHub 저장소**: [snsrhoeho/private](https://github.com/snsrhoeho/private) *(브랜치: `agent/sk-hynix-dashboard`, 기존 공개 저장소 유지)*

## 1. 프로젝트 개요

SK하이닉스(`000660`)의 일별 주가 데이터와 뉴스 제목·요약(snippet)을 거래일 기준으로 정렬해, 뉴스 키워드 출현량·기사량·감성과 주가 수익률 간의 **탐색적 상관관계**를 시각화하는 FastAPI 웹 대시보드입니다.

외부 API 키 없이도 고정 시드의 합성 데모 데이터(90거래일, 100건 이상 뉴스)로 즉시 동작하도록 설계했으며, CSV 업로드와 NewsAPI / 한국투자증권(KIS) Open API 연동을 함께 지원합니다.

## 2. 주요 구현 내용

- **거래일 기준 뉴스 정렬 (`app/services/analysis_service.py`)**:
  - 정규장 마감(15:30 KST) 이후 및 주말 뉴스를 다음 실제 거래일에 배정해 시점 누수를 방지
- **텍스트 처리 및 폴백(Fallback) 아키텍처 (`app/services/nlp_service.py`, `vector_store.py`)**:
  - `kiwipiepy`, `sentence-transformers`, `ChromaDB`가 설치된 로컬 환경에서는 형태소 분석·벡터 저장을 사용
  - 무료 티어 배포 환경(`requirements.cloudtype.txt`)처럼 무거운 의존성이 없는 경우에도 앱이 중단되지 않고 **TF-IDF + 정규식 기반 오프라인 경로**로 자동 전환
- **통계적 탐색 분석**:
  - TF-IDF, PCA, KMeans 기반 토픽 군집화
  - 거래일별 키워드 출현량과 lag 0/1/2 수익률의 **Spearman 상관계수**, **Bootstrap 95% 신뢰구간**, **FDR 다중검정 보정** 계산 (40거래일 미만 시 표본 부족 경고 표시)
- **보안 및 테스트 (`tests/`)**:
  - KIS 인증 토큰을 서버 메모리에서만 만료 전까지 캐시하고 프런트엔드·응답·로그에 노출하지 않음
  - `pytest` 기반 뉴스 정렬·API 모킹·분석 로직·헬스체크 단위 테스트 작성

## 3. 기술 스택

| 구분 | 기술 |
|---|---|
| 백엔드 / 웹 | Python, FastAPI, Jinja2, SQLite |
| NLP / 분석 | scikit-learn (TF-IDF, PCA, KMeans), SciPy (Spearman, Bootstrap, FDR), Kiwi / ChromaDB (선택) |
| 외부 연동 | NewsAPI, 한국투자증권(KIS) Open API, CSV 업로드 |
| 테스트 / 배포 | pytest, Docker, Cloudtype |

## 4. 해석 범위

- 본 프로젝트는 뉴스와 주가 변동 간 **탐색적 상관관계**를 확인하기 위한 학습용 대시보드이며, 인과관계 주장이나 투자 판단 자료가 아닙니다.
- 전체 소스코드 및 로컬 실행·테스트 방법은 [snsrhoeho/private](https://github.com/snsrhoeho/private)에서 확인할 수 있습니다.
