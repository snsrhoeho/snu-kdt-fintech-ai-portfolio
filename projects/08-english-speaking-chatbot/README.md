# 영어회화 AI 챗봇과 프롬프트 검증

AI 응용 · 팀 과제(3조) · 2026.10

OpenAI Responses API와 TTS(`gpt-4o-mini-tts`)로 Jupyter 환경에서 영어 회화를 연습하고, 주기적으로 CEFR 수준 평가와 한국어 피드백을 받는 챗봇 프로토타입입니다. 구현과 함께 **프롬프트만으로 답변 횟수 카운팅과 평가 주기를 안정적으로 지킬 수 있는지**를 모의 시나리오로 검증했습니다.

---

## 구현 내용

- **세션 관리 (`chatbot.py`)**
  - `.env`에서 `OPENAI_API_KEY`를 읽고, 오류 발생 시 헤더·키·원시 예외를 노출하지 않는 `safe_error()` 처리
  - API 호출이 실패해도 기존 대화 히스토리가 깨지지 않도록 후보 리스트(`candidate`) 방식으로 상태 갱신
  - 세션당 60회 호출·4,000자 입력 제한, 대화 저장 시 API 키 형태 자동 마스킹(`_atomic_write`), 프롬프트 버전(`v1`/`v2`) SHA-256 기록
- **영어 전용 TTS (`speech.py`)**
  - 한국어 해설과 평가 상태 줄을 빼고 영어 질문·교정 예문만 보수적으로 추출(`english_speech_text`)
  - 같은 문장은 세션 메모리에서 캐시해 재호출을 막고, 신규 음성 생성은 세션당 20회로 제한
- **오프라인 단위 테스트 (`test_chatbot.py`, `test_speech.py`)**
  - 실제 API 호출 없이 대화 문맥 유지, 실패 시 상태 보존, 키 마스킹, 입력 제한, TTS 추출·캐싱 등 10개 테스트 검증

---

## 프롬프트 상태 유지 실험 결과

`prompts/v2.txt`로 초급·고급·수준 변화·한국어 도움 요청 시나리오(총 5회 실행, 168회 API 호출)를 점검했습니다.

- 초급 시나리오에서는 3번째(A1)·8번째(A2) 평가와 `A1 → A2` 변경 안내가 의도대로 동작했습니다.
- 반면 첫 평가를 `미평가 → B2` 변경으로 잘못 표시하거나, 정기 평가 시점 밖에서 새 등급을 출력하거나, 한국어 도움 요청을 영어 답변으로 세어 평가 시점이 밀리는 문제가 남았습니다.
- 결론적으로 카운팅과 직전 등급처럼 정확한 상태 관리는 코드에서 맡고, 언어 평가와 피드백 생성만 LLM에 맡기는 구조가 안정적임을 확인했습니다.

---

## 실행 및 테스트

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 오프라인 단위 테스트 (API 키 불필요)
python -m unittest -v test_chatbot.py test_speech.py

# 노트북 대화 실행 시: .env.example을 .env로 복사해 키 입력 후 실행
cp .env.example .env
```

## 구성

```text
├── chatbot.py                     # OpenAI Responses API 세션·저장·키 마스킹
├── speech.py                      # 영어 발화 추출 및 TTS 캐시
├── test_chatbot.py / test_speech.py
├── english_speaking_chatbot.ipynb # ipywidgets 대화 UI 노트북
├── prompts/ (v1.txt, v2.txt)
├── .env.example
└── requirements.txt
```
