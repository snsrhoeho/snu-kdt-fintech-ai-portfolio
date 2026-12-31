# 이화여대 학사행정 AI Work Agent (자료 수집·RAG 정제)

빅데이터·핀테크 응용사례 특강 · 팀 프로젝트 · 2026.10 · [코드 보기](https://github.com/snu-sng/ai-work-agent)

학생의 학사 문의에 대해 학과·입학연도·전공 구분·적용 시점에 맞는 근거 문서를 검색하고, 담당자 판단(예/아니요/추가 확인 + 메모)을 반영해 승인 후 답변 초안을 생성하는 업무 보조 Agent 시스템입니다.

## 담당 구현

- **공개 학사 문서 크롤러 (`이화여대_학사행정_RAG/수집도구/collect.py`)**
  - `robots.txt` 준수, 호스트별 요청 간격 제어, 재개 가능한 SQLite 프런티어 큐 구현
  - 로그인·포털·개인 교수 페이지·채용/입찰/홍보 등 비학사 경로 사전 배제
  - URL 정규화(트래킹 쿼리 제거), SHA-256 중복 제거, 수집 대장 기록
- **RAG 문서 선별·품질 게이트 (`선별도구/학사자료_RAG_통합.ipynb`)**
  - 학술지 투고 규정·외부 민간자격 안내 등 비학사 자료는 제외하되, 장학 공고 내 자격증 평가표처럼 학사 업무 목적 문서는 문서 문맥 기준으로 유지
  - FAQ 질의응답 쌍, 표 행·열, 조문·예외·부칙, 짧은 신청 단계 보존
  - 부분 본문·문자 깨짐·미확정 참조 문서는 중단 없이 `quarantined_documents.jsonl`로 분리
  - 인계용 표준 산출물(`documents.jsonl`, `chunks.jsonl`, `schema.json`, `qdrant_spec.json`, `quality_gate.json`) 정의

## 검증 결과

- 재조립 문서 **8,449건** 중 규칙 통과 **7,163건**, 결함·보류 분리 **1,286건**
- 표본 25개 문서(규정·안내·FAQ·공지·교육과정 5종, 표 8개) → 325개 청크 생성, 자동 검사 9종 및 출력 검사 25건 통과

## 기술 스택

- **담당 파트**: `Python` · `lxml` · `SQLite` · `Jupyter` · `BGE-M3` · `Qdrant 스펙 설계`
- **전체 시스템**: `React/Vite (Vercel)` · `FastAPI (HF Spaces)` · `Supabase` · `Qdrant Cloud` · `OpenAI API`
