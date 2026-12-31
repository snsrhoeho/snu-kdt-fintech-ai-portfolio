# 08. 영어회화 AI 챗봇 프로토타입 & 프롬프트 상태 검증

> **과목**: AI 응용 (3조 팀 과제) · **시기**: 2026.10  
> **상태**: Python 모듈, 오프라인 단위 테스트, 프롬프트 v1/v2, 노트북 및 `.env.example` 수록 *(실제 `.env` 및 대화 기록 제외)*

## 1. 프로젝트 개요

OpenAI Responses API와 TTS(`gpt-4o-mini-tts`)를 활용해 Jupyter 환경에서 영어 회화를 연습하고, 주기적으로 CEFR 수준 평가와 한국어 피드백을 제공하는 대화형 챗봇 프로토타입입니다.  
단순 구현에 그치지 않고, **프롬프트만으로 대화 횟수 카운팅과 정기 평가 상태를 안정적으로 유지할 수 있는지**를 모의 시나리오로 검증했습니다.

## 2. 주요 구현 내용

- **안전한 대화 세션 관리 (`chatbot.py`)**:
  - `.env`에서 `OPENAI_API_KEY` 로드, 예외 발생 시 헤더·인증정보·원시 에러를 노출하지 않는 `safe_error()` 처리
  - 요청 실패 시 기존 대화 히스토리를 오염시키지 않도록 후보 리스트(`candidate`) 기반 상태 갱신
  - 호출 횟수(세션당 60회)·입력 길이(4,000자) 가드레일 및 저장 시 API 키 패턴 자동 마스킹(`_atomic_write`)
  - 프롬프트 버전(`v1.txt`, `v2.txt`) 전환 및 SHA-256 해시 기록으로 실험 추적성 확보
- **영어 전용 TTS 모듈 (`speech.py`)**:
  - 한국어 해설·평가 메타데이터를 제외하고 영어 질문·교정 예문만 보수적으로 추출(`english_speech_text`)
  - 동일 문장 메모리 캐싱, 세션당 신규 음성 생성 20회 제한, API 키 패턴 입력 차단
- **오프라인 단위 테스트 (`test_chatbot.py`, `test_speech.py`)**:
  - 실제 API를 호출하지 않는 모킹 테스트 10종 (대화 히스토리 유지, 실패 시 상태 보존, 키 마스킹, 입력 제한, TTS 추출·캐싱)

## 3. 프롬프트-only 상태 유지 검증 결과 및 한계

프롬프트 `v2.txt`로 초급·고급·수준 변화·한국어 도움 요청 등 모의 시나리오(총 5회 실행, 168회 API 호출)를 검증한 결과:

- **확인된 동작**: 초급 시나리오에서는 3번째(A1)·8번째(A2) 평가와 `A1 → A2` 변경 알림이 정상 통과
- **확인된 한계**:
  - 첫 평가 시 `미평가 → B2`를 등급 변경으로 잘못 안내하거나, 정기 평가 시점 외에 새 등급을 출력하는 불일치 발생
  - 한국어 도움 요청을 영어 답변 횟수로 잘못 합산해 8·13번째 평가 시점이 밀리는 현상 확인
- **결론**: 프롬프트 지시만으로는 카운팅·평가 주기 같은 결정적 상태(deterministic state)를 항상 정확히 보장하기 어렵고, 안정적인 서비스화를 위해서는 **답변 횟수와 직전 등급 상태는 코드에서 관리하고 언어 평가·피드백만 LLM에 위임하는 하이브리드 구조**가 필요함을 확인했습니다.

## 4. 실행 및 오프라인 테스트

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 1) 오프라인 단위 테스트 (API 키 불필요)
python -m unittest -v test_chatbot.py test_speech.py

# 2) 실제 대화 실행 시: .env.example을 .env로 복사해 OPENAI_API_KEY 입력 후 노트북 실행
cp .env.example .env
```

## 5. 수록 파일

```text
08-english-speaking-chatbot/
├── chatbot.py                     # OpenAI Responses API 세션·저장·키 마스킹 모듈
├── speech.py                      # 영어 발화 추출 및 TTS 캐시 모듈
├── test_chatbot.py                # 챗봇 오프라인 단위 테스트
├── test_speech.py                 # TTS 오프라인 단위 테스트
├── english_speaking_chatbot.ipynb # ipywidgets 기반 대화 UI 노트북
├── prompts/
│   ├── v1.txt                     # 초기 시스템 프롬프트
│   └── v2.txt                     # 평가 주기·출력 형식 보완 프롬프트
├── .env.example                   # 환경변수 템플릿 (실제 키 미포함)
└── requirements.txt
```
