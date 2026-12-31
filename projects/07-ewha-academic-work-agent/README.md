[← 전체 프로젝트 목록](../../README.md)

# 이화여대 학사행정 AI Work Agent (자료 수집·RAG 정제)

| 항목 | 내용 |
|---|---|
| **과목 / 구분** | 빅데이터·핀테크 응용사례 특강 · 팀 프로젝트 · 2026.10 |
| **원본 저장소** | [snu-sng/ai-work-agent](https://github.com/snu-sng/ai-work-agent) |
| **담당 영역** | 공개 학사 문서 크롤러(`collect.py`) 및 RAG 선별·품질 게이트 파이프라인 |
| **주요 결과** | 재조립 문서 8,449건 중 규칙 통과 7,163건(84.8%) / 보류 분리 1,286건(15.2%), 표본 25문서(325청크) 검사 통과 |
| **기술 스택** | `Python` `lxml` `SQLite` `Jupyter` `BGE-M3` `Qdrant` *(전체: React/Vite · FastAPI · Supabase · OpenAI)* |

---

## 데이터 수집·정제 파이프라인

학생 문의에 맞는 근거 문서를 검색해 담당자 판단 기반 답변 초안을 생성하는 Work Agent에서, RAG 코퍼스 수집과 품질 검수 단계를 담당했습니다.

```mermaid
flowchart LR
    WEB["공개 학사 웹·문서"] --> CRAWL["collect.py (robots.txt · SQLite 프런티어)"]
    CRAWL -->|"URL 정규화 · 비학사 배제 · 중복 제거"| RAW["재조립 코퍼스 (8,449건)"]
    RAW --> GATE["학사자료_RAG_통합.ipynb (문맥 분류 · 품질 게이트)"]
    GATE -->|"통과 7,163건 (84.8%)"| PASS["documents.jsonl · chunks.jsonl · qdrant_spec.json"]
    GATE -->|"보류 1,286건 (15.2%)"| QUAR["quarantined_documents.jsonl"]
```

---

## 품질 게이트 결과

![RAG Corpus Quality Gate Results](figures/corpus_quality_gate.png)

## 담당 구현

- **공개 학사 문서 크롤러 (`이화여대_학사행정_RAG/수집도구/collect.py`)**
  - `robots.txt` 준수, 호스트별 요청 간격 제어, 재개 가능한 SQLite 프런티어 큐 구현
  - 로그인·포털·개인 교수 페이지·채용/입찰/홍보 등 비학사 경로 사전 배제
  - URL 정규화(트래킹 쿼리 제거), SHA-256 중복 제거, 수집 대장 기록
- **RAG 문서 선별·품질 게이트 (`선별도구/학사자료_RAG_통합.ipynb`)**
  - 학술지 투고 규정·외부 민간자격 안내는 제외하되, 장학 공고 내 자격증 평가표 등 학사 업무 목적 문서는 문서 문맥 기준으로 유지
  - FAQ 질의응답 쌍, 표 행·열, 조문·예외·부칙, 짧은 신청 단계 보존

## 인계 데이터 계약 (Handoff Artifacts)

| 산출물 | 용도 |
|---|---|
| `documents.jsonl` / `chunks.jsonl` | 품질 게이트를 통과한 최종 문서·청크(표본 25문서 → 325청크 검증) |
| `schema.json` / `qdrant_spec.json` / `query_example.py` | 메타데이터 스키마 및 Qdrant·BGE-M3 적재/조회 명세 |
| `quarantined_documents.jsonl` / `quality_gate.json` | 부분 본문·문자 손상·미확정 참조 문서 격리 목록 및 보류 사유 |
| `extraction_failures.jsonl` / `unresolved_references.jsonl` | 파싱 실패 및 미해결 참조 추적 로그 |
