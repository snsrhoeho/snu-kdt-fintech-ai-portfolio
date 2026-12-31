"""Optional English-only TTS; never changes conversation or CEFR state."""
import re


def english_speech_text(answer):
    """Conservatively extract English-only lines and correction alternatives."""
    chunks = []
    for line in answer.splitlines():
        line = line.strip()
        if not line or line.startswith(("진행:", "잠정 CEFR:", "근거:", "등급")):
            continue
        if re.search(r"[가-힣]", line):
            if "→" in line and line.startswith(("교정:", "표현 대안:", "문체 대안:")):
                match = re.search(r'[“\"]([^”\"]+)[”\"]', line.split("→", 1)[1])
                if match and not re.search(r"[가-힣]", match[1]):
                    chunks.append(match[1])
            continue
        if re.search(r"[A-Za-z]", line) and not re.fullmatch(r"[*\s]*(?:A1|A2|B1|B2|C1|C2)[*\s]*", line):
            chunks.append(re.sub(r"^[\s>*#\-]+", "", line).replace("**", ""))
    return "\n".join(dict.fromkeys(chunks)).strip()


class SpeechPlayer:
    MODEL = "gpt-4o-mini-tts"
    VOICE = "coral"

    def __init__(self, client):
        self.client = client
        self.cache = {}
        self.request_count = 0

    def generate(self, text):
        text = text.strip()
        if not text:
            raise ValueError("읽을 영어 질문이나 예문이 없습니다.")
        if len(text) > 2000:
            raise ValueError("음성 텍스트를 2,000자 이하로 줄여 주세요.")
        if re.search(r"[가-힣]", text):
            raise ValueError("음성 텍스트에는 영어만 입력하세요.")
        if re.search(r"sk-(?:proj-)?[A-Za-z0-9_-]{10,}", text):
            raise ValueError("인증 정보로 보이는 텍스트는 음성 변환하지 않습니다.")
        if text in self.cache:
            return self.cache[text], True
        if self.request_count >= 20:
            raise ValueError("대화당 새 음성 생성은 최대 20회입니다. 기존 음성은 다시 들을 수 있습니다.")
        response = self.client.audio.speech.create(
            model=self.MODEL, voice=self.VOICE, input=text,
            instructions="Speak clearly in natural conversational English at a moderate pace for an English learner.",
            response_format="mp3",
        )
        try:
            audio = response.read()
        finally:
            response.close()
        if not audio:
            raise ValueError("음성 응답이 비어 있습니다. 다시 시도하세요.")
        self.cache[text] = audio
        self.request_count += 1
        return audio, False
