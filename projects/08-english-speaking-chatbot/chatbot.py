"""Notebook companion: API conversation and export, with no calls on import."""

from datetime import datetime
from pathlib import Path
import hashlib
import json
import os
import re
from zoneinfo import ZoneInfo

from dotenv import dotenv_values
from openai import OpenAI, APIConnectionError, APIStatusError


def safe_error(error):
    # Do not expose request details, headers, credentials, or raw exception text.
    if isinstance(error, APIConnectionError):
        return "네트워크 연결 또는 요청 시간 초과입니다. 입력은 보존됩니다. 다시 시도하세요."
    if isinstance(error, APIStatusError):
        status = error.status_code
        descriptions = {
            401: "API 키 인증 실패입니다. .env의 키를 확인하세요.",
            403: "이 프로젝트에서 해당 모델/API 접근이 허용되지 않습니다.",
            404: "모델을 찾을 수 없습니다. OPENAI_MODEL 설정을 확인하세요.",
            429: "사용량·잔액·요청 한도 문제입니다. 계정 상태를 확인하세요.",
        }
        return descriptions.get(status, f"API 요청 실패(HTTP {status})입니다.")
    if isinstance(error, ValueError):
        return str(error)
    return "실행 오류입니다. 환경과 설정을 확인하세요."


class ChatSession:
    def __init__(self, project_root, model=None, client=None, prompt_path=None):
        self.root = Path(project_root).resolve()
        settings = dotenv_values(self.root / ".env")
        self.model = model or settings.get("OPENAI_MODEL") or "gpt-4.1-mini"
        self.prompt_path = Path(prompt_path or self.root / "prompts" / "v2.txt")
        self.prompt = self.prompt_path.read_text(encoding="utf-8")
        self.prompt_hash = hashlib.sha256(self.prompt.encode()).hexdigest()
        key = settings.get("OPENAI_API_KEY") or os.environ.get("OPENAI_API_KEY")
        if client is None:
            if not key:
                raise ValueError("프로젝트 .env에 OPENAI_API_KEY가 없습니다.")
            client = OpenAI(api_key=key, timeout=45.0, max_retries=0)
        self.client = client
        self.history = []
        self.messages = []
        self.request_count = 0
        self.usage = {"input_tokens": 0, "output_tokens": 0}
        self.session_id = datetime.now(ZoneInfo("Asia/Seoul")).strftime("%Y%m%d_%H%M%S_%f")
        self.last_saved = None

    def send(self, message):
        message = message.strip()
        if not message:
            raise ValueError("대화 내용을 입력하세요.")
        if len(message) > 4000:
            raise ValueError("한 번에 4,000자 이하로 입력하세요.")
        if self.request_count >= 60:
            raise ValueError("대화당 60회 호출 제한입니다. 기록을 저장하고 새 대화를 시작하세요.")
        # Work on a candidate so failed requests do not pollute conversation state.
        candidate = self.history + [{"role": "user", "content": message}]
        response = self.client.responses.create(
            model=self.model,
            reasoning={"effort": "low"},
            instructions=self.prompt,
            input=candidate,
            max_output_tokens=1200,
            store=False,
        )
        if response.status != "completed" or not response.output_text.strip():
            raise ValueError("응답이 완성되지 않았습니다. 입력은 보존됩니다. 다시 시도하세요.")
        answer = response.output_text.strip()
        self.history = candidate + list(response.output)
        stamp = datetime.now(ZoneInfo("Asia/Seoul")).isoformat()
        self.messages.extend([
            {"role": "user", "content": message, "time": stamp},
            {"role": "assistant", "content": answer, "time": stamp},
        ])
        self.request_count += 1
        if response.usage:
            self.usage["input_tokens"] += response.usage.input_tokens
            self.usage["output_tokens"] += response.usage.output_tokens
        return answer

    def save(self):
        if not self.messages:
            raise ValueError("아직 저장할 대화가 없습니다.")
        folder = self.root / "conversations"
        folder.mkdir(exist_ok=True)
        stem = folder / f"session_{self.session_id}"
        # Store only visible conversation and metadata; never store credentials/client.
        data = {
            "session_id": self.session_id,
            "environment": "OpenAI API notebook (ChatGPT submission needs separate verification)",
            "model": self.model,
            "prompt_version": self.prompt_path.name,
            "prompt_sha256": self.prompt_hash,
            "prompt": self.prompt,
            "request_count": self.request_count,
            "usage": self.usage,
            "messages": self.messages,
        }
        markdown = [
            "# 영어 회화 대화 기록", "", f"모델: {self.model}",
            f"세션: {self.session_id}", f"프롬프트: {self.prompt_path.name}",
            f"프롬프트 SHA256: {self.prompt_hash}",
            "환경: API 노트북. ChatGPT 제출 예시는 별도로 확인하세요.", "",
        ]
        for item in self.messages:
            label = "사용자" if item["role"] == "user" else "챗봇"
            markdown += [f"## {label}", "", item["content"], ""]
        self._atomic_write(stem.with_suffix(".json"), json.dumps(data, ensure_ascii=False, indent=2))
        self._atomic_write(stem.with_suffix(".md"), "\n".join(markdown))
        self.last_saved = stem
        return stem.with_suffix(".md"), stem.with_suffix(".json")

    def _atomic_write(self, target, text):
        text = re.sub(r"sk-(?:proj-)?[A-Za-z0-9_-]{10,}", "[API_KEY_REDACTED]", text)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(target)
