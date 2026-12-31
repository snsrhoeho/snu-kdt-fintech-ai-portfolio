# 06. 펄세권 버블티 키오스크 — AI RAG 추천·질의응답 고도화

> **과목**: AI 응용 (팀 프로젝트) · **시기**: 2026.10  
> **원본 GitHub 저장소**: [gimini1016/pearlsewon-kiosk](https://github.com/gimini1016/pearlsewon-kiosk) · **시연 사이트**: [pearlsewon-kiosk.vercel.app](https://pearlsewon-kiosk.vercel.app) *(기존 팀 저장소 유지, 본 문서는 본인 기여 중심 요약)*

## 1. 프로젝트 개요

사용자가 취향(맛 지도·추천 조합)을 탐색하고 AI 채팅으로 음료 추천과 옵션 상담을 진행할 수 있는 버블티 키오스크 웹 프로토타입입니다. 메뉴·옵션·매장 운영 안내 데이터를 바탕으로 RAG 검색과 주문 조건 검증을 결합해 답변합니다.

## 2. 본인 담당 역할 (`RAG_고도화`, 15개 파일 +1,295 / -84줄)

팀 프로젝트에서 **RAG 검색·제약 조건 검증 엔진 및 자동 회귀 테스트 체계 구축**을 담당했습니다.

- **조건·극성 기반 RAG 검색 모듈 구현 (`backend/rag.py`)**:
  - 부정 표현을 구분하는 극성(polarity) 파서 구현 (예: "우유 빼고", "치즈폼 제외"를 단순 키워드 매칭으로 오인하지 않도록 처리)
  - `"3,000원 이하"`, `"5천원 미만"` 등 한 잔 기준 금액 조건 파싱(`amount_won`, `price_bounds`) — 사이즈·유료 옵션 가격까지 합산해 예산을 넘는 메뉴를 임의로 추천하지 않도록 제약 유지
  - 상황별 표현 확장(우유 제외, 운동 직전 등)과 메뉴 조건 검사를 결합해 검색 정합성 개선
- **지식 베이스 및 주문 상태 연동 (`data/knowledge.json`, `scripts/build_rag_docs.py`, `backend/server.py`)**:
  - 펄 신선도·컵 용량·얼음 예외·좌석 안내 등 추가 운영 안내와 미확인 정보 응답 기준을 구조화해 RAG 문서 생성기에 반영
  - 가격·컵 용량·카페인 수치 안내 시 모델 기억이 아닌 정규화된 원본 데이터와 현재 주문 견적(`current_order_quote`)을 참조하도록 서버 로직 보강
- **자동 회귀 테스트 구축 (`tests/`)**:
  - `answer_checks.py`, `test_answer_completeness.py`, `test_constraints.py`, `test_rag_improvements.py` 작성으로 예산·우유 제외·변형 표현·답변 완결성 회귀 검증 자동화

## 3. 기술 스택

| 구분 | 기술 |
|---|---|
| 백엔드 / RAG | Python, 규칙 기반 조건 파서 + JSONL RAG 문서 생성, OpenAI API |
| 프런트엔드 | HTML, CSS, JavaScript (키오스크 UI·맛 지도·채팅 UI) |
| 테스트 / 배포 | Python `unittest`, Vercel Serverless Functions |

## 4. 유의사항 및 한계

- 우유 제외 조건은 메뉴 표기 기준으로 밀크폼·치즈폼 등을 제외하지만, 실제 식품 알레르기 안전을 법적·의학적으로 보장하지는 않습니다.
- 규칙 기반 조건 해석은 사전 정의된 패턴 중심으로 동작하므로 모든 자연어 변형을 포괄하지는 못하며, 결제·직원 호출은 시연 기능입니다.
- 전체 소스코드와 실행 방법은 [gimini1016/pearlsewon-kiosk](https://github.com/gimini1016/pearlsewon-kiosk)에서 확인할 수 있습니다.
