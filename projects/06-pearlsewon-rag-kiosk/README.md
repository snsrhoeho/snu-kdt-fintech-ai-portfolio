# 펄세권 버블티 키오스크 (RAG 고도화)

AI 응용 · 팀 프로젝트 · 2026.10 · [전체 코드](https://github.com/gimini1016/pearlsewon-kiosk) · [시연 사이트](https://pearlsewon-kiosk.vercel.app)

맛 지도 탐색, 추천 조합, AI 채팅으로 버블티 메뉴와 옵션을 고르는 키오스크 웹 프로토타입입니다.

---

## 맡아서 구현한 부분 (`RAG_고도화`, 15개 파일 +1,295 / -84줄)

팀 프로젝트에서 **RAG 검색·제약 조건 검증 엔진과 회귀 테스트 체계**를 맡아 구현했습니다.

- **조건·극성 기반 RAG 검색 (`backend/rag.py`)**
  - "우유 빼고", "치즈폼 제외" 같은 부정 표현을 단순 키워드 매칭으로 오인하지 않도록 극성(polarity) 파서 구현
  - `"3,000원 이하"`, `"5천원 미만"` 같은 한 잔 기준 예산 조건을 사이즈·유료 옵션 가격까지 포함해 계산하고, 조건에 맞지 않으면 예산을 임의로 풀어 추천하지 않도록 고정 (`amount_won`, `price_bounds`)
  - 상황별 표현 확장과 메뉴 조건 검사를 결합해 검색 정확도 개선
- **지식 베이스 및 주문 견적 연동 (`data/knowledge.json`, `scripts/build_rag_docs.py`, `backend/server.py`)**
  - 펄 신선도·컵 용량·얼음 예외·좌석 안내 등 운영 지식과 미확인 정보 응답 기준을 구조화해 RAG 문서 생성 파이프라인에 반영
  - 가격·컵 용량·카페인 수치를 LLM 기억에 맡기지 않고 원본 데이터와 현재 주문 견적(`current_order_quote`)으로 검증해 안내하도록 보강
- **회귀 테스트 (`tests/`)**
  - `answer_checks.py`, `test_answer_completeness.py`, `test_constraints.py`, `test_rag_improvements.py` 작성으로 예산·우유 제외·변형 표현·답변 완결성 자동 점검

## 사용 기술

`Python` · `OpenAI API` · `JSONL RAG` · `unittest` · `HTML/CSS/JS` · `Vercel`

## 한계와 메모

- 우유 제외 필터는 메뉴 표기 기준으로 밀크폼·치즈폼 등을 제외하며, 실제 알레르기 안전을 의학적으로 보장하지는 않습니다.
- 규칙 기반 조건 파서는 정의된 표현 중심으로 동작하므로 모든 자연어 변형을 포괄하지는 못하며, 결제·직원 호출은 시연 기능입니다.
