[← 전체 프로젝트 목록](../../README.md)

# 펄세권 버블티 키오스크 (RAG 고도화)

| 항목 | 내용 |
|---|---|
| **과목 / 구분** | AI 응용 · 팀 프로젝트 · 2026.10 |
| **링크** | [원본 저장소](https://github.com/gimini1016/pearlsewon-kiosk) · [시연 사이트](https://pearlsewon-kiosk.vercel.app) |
| **담당 영역** | 조건·극성 기반 RAG 검색 엔진, 지식 베이스·주문 견적 연동, 자동 회귀 테스트 |
| **기술 스택** | `Python` `OpenAI API` `JSONL RAG` `unittest` `HTML/CSS/JS` `Vercel` |

---

## 담당 구현

맛 지도 탐색, 추천 조합, AI 채팅으로 버블티 메뉴와 옵션을 선택하는 키오스크 웹 프로토타입에서 **RAG 검색·제약 조건 검증과 회귀 테스트 체계**를 구현했습니다.

- **조건·극성 기반 RAG 검색 (`backend/rag.py`)**
  - "우유 빼고", "치즈폼 제외" 같은 부정 표현을 구분하는 극성(polarity) 파서 구현
  - `"3,000원 이하"`, `"5천원 미만"` 등 한 잔 기준 예산 조건을 사이즈·유료 옵션 가격까지 합산해 검증(`amount_won`, `price_bounds`)
  - 상황별 표현 확장과 메뉴 조건 필터링 결합
- **지식 베이스 및 주문 견적 연동 (`data/knowledge.json`, `scripts/build_rag_docs.py`, `backend/server.py`)**
  - 펄 신선도·컵 용량·얼음 예외·좌석 안내 등 운영 지식과 미확인 정보 응답 기준을 구조화해 RAG 문서 생성기에 반영
  - 가격·컵 용량·카페인 수치 안내 시 정규화된 원본 데이터와 현재 주문 견적(`current_order_quote`) 참조
- **회귀 테스트 (`tests/`)**
  - `answer_checks.py`, `test_answer_completeness.py`, `test_constraints.py`, `test_rag_improvements.py` 작성으로 예산·제외 조건·답변 완결성 자동 검증
