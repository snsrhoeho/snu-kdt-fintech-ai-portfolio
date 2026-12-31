[← 전체 프로젝트 목록](../../README.md)

# 영어회화 AI 챗봇과 프롬프트 검증

| 항목 | 내용 |
|---|---|
| **과목 / 구분** | AI 응용 · 팀 과제(3조) · 2026.10 |
| **핵심 내용** | OpenAI Responses API·TTS 기반 CEFR 회화 연습 노트북 및 프롬프트 상태 유지 검증 |
| **검증 결과** | 오프라인 단위 테스트 10/10 통과, 모의 API 168회 검증으로 프롬프트-only 상태 유지 한계 확인 |
| **기술 스택** | `Python` `OpenAI Responses API` `gpt-4o-mini-tts` `ipywidgets` `unittest` |

---

## 주요 구현

- **세션 관리 (`chatbot.py`)**: `.env` 기반 키 로드, 원시 예외 미노출(`safe_error`), 실패 시 대화 상태 보존(`candidate` 갱신), 60회/4,000자 제한, 저장 시 키 패턴 자동 마스킹(`_atomic_write`), 프롬프트 SHA-256 기록
- **영어 전용 TTS (`speech.py`)**: 한국어 해설·평가 상태 줄을 제외한 영어 문장·교정 예문만 추출(`english_speech_text`), 세션 메모리 캐싱, 신규 생성 20회 제한
- **오프라인 테스트 (`test_chatbot.py`, `test_speech.py`)**: 실제 API 호출 없이 문맥 유지·실패 격리·키 마스킹·입력 제한·TTS 캐싱 등 10개 단위 테스트 통과

---

## 프롬프트 검증 결과

`prompts/v2.txt` 기준 5회 모의 시나리오(총 168회 API 호출) 검증 결과:
- 초급 시나리오의 3번째(A1)·8번째(A2) 평가 및 `A1 → A2` 변경 알림 정상 동작
- 고급·수준 변화·한국어 도움 요청 시나리오에서 첫 평가 오표시, 비정기 등급 출력, 영어 답변 카운트 밀림 발생 → 카운팅·직전 등급 상태는 코드에서 관리하고 평가·피드백만 LLM에 위임하는 구조가 필요함 확인

---

## 구성 및 실행

```text
├── chatbot.py / speech.py
├── test_chatbot.py / test_speech.py
├── english_speaking_chatbot.ipynb
├── prompts/ (v1.txt, v2.txt)
├── .env.example
└── requirements.txt
```

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 오프라인 단위 테스트 (API 키 불필요)
python -m unittest -v test_chatbot.py test_speech.py

# 대화 실행 시 .env.example을 .env로 복사해 키 입력 후 노트북 실행
cp .env.example .env
```
