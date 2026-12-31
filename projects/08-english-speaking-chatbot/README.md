[← 전체 프로젝트 목록](../../README.md)

# 영어회화 AI 챗봇과 프롬프트 검증

| 항목 | 내용 |
|---|---|
| **과목 / 구분** | AI 응용 · 팀 과제(3조) · 2026.10 |
| **핵심 내용** | OpenAI Responses API·TTS 기반 CEFR 회화 연습 노트북 및 프롬프트 상태 유지 검증 |
| **검증 결과** | 오프라인 단위 테스트 10/10 통과(CI 자동 검증), 모의 API 168회 시나리오 검증 |
| **기술 스택** | `Python` `OpenAI Responses API` `gpt-4o-mini-tts` `ipywidgets` `unittest` |

---

## 세션 · 안전장치 구조

```mermaid
flowchart LR
    IN["사용자 입력 (최대 4,000자)"] --> GUARD["입력·호출 가드 (60회/세션)"]
    GUARD --> API["OpenAI Responses API (prompts/v2.txt · store=False)"]
    API -->|"성공 시에만 반영"| HIST["대화 히스토리 갱신 (실패 시 원복)"]
    HIST --> SAVE["원자적 저장 (키 패턴 자동 마스킹)"]
    HIST --> TTS["영어 문장·교정문 추출 → TTS (20회 제한 · 메모리 캐시)"]
```

- **세션 관리 (`chatbot.py`)**: `.env` 기반 키 로드, 원시 예외 미노출(`safe_error`), 실패 시 상태 보존(`candidate` 갱신), 저장 시 키 패턴 자동 마스킹(`_atomic_write`), 프롬프트 SHA-256 기록
- **영어 전용 TTS (`speech.py`)**: 한국어 해설·평가 상태 줄을 제외한 영어 문장·교정 예문만 추출(`english_speech_text`), 세션 메모리 캐싱, 신규 생성 20회 제한

---

## 프롬프트 상태 유지 검증 (`prompts/v2.txt`, 5회 · 168회 API 호출)

| 검증 시나리오 | 확인 결과 | 구조적 시사점 |
|---|---|---|
| 초급 대화 (3·8회 평가) | 3번째 `A1`, 8번째 `A2` 및 `A1 → A2` 변경 알림 통과 | 단순 직선 흐름에서는 규칙 준수 |
| 고급 대화 (첫 평가) | 3번째 `B2` 출력했으나 `미평가 → B2`를 등급 변경으로 오표시 | 초기 상태 판별 오류 |
| 수준 변화 대화 | 정기 평가 시점 외 구간에서 `B2` 조기 출력 | 이후 변경 비교 기준 어긋남 |
| 한국어 도움 요청 포함 | 한국어 요청을 영어 답변 횟수로 합산해 8·13회 시점 밀림 | 카운팅·직전 등급 상태는 코드에서 관리하고 언어 평가·피드백만 LLM에 위임 필요 |

---

## 구성 및 실행

```text
├── chatbot.py / speech.py
├── test_chatbot.py / test_speech.py   # 오프라인 단위 테스트 10종
├── english_speaking_chatbot.ipynb     # ipywidgets 대화 UI 노트북
├── prompts/ (v1.txt, v2.txt)
├── .env.example
└── requirements.txt
```

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 오프라인 단위 테스트 (API 키 불필요 · 10 tests OK)
python -m unittest -v test_chatbot.py test_speech.py

# 대화 실행 시 .env.example을 .env로 복사해 키 입력 후 노트북 실행
cp .env.example .env
```
