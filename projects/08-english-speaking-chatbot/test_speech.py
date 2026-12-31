import unittest
from unittest.mock import MagicMock
from speech import SpeechPlayer, english_speech_text


class SpeechTests(unittest.TestCase):
    def test_english_only_and_no_assessment(self):
        answer = ('진행: 연습 | 영어 답변: 3\n잠정 CEFR: C2\n'
                  '근거: “complex argument”를 표현했습니다.\n'
                  '교정: “I student” → “I am a student.”\n'
                  '문체 대안: “very good” → “excellent”\n'
                  'What would you like to practise today?')
        self.assertEqual(english_speech_text(answer),
                         'I am a student.\nexcellent\nWhat would you like to practise today?')

    def test_korean_only_empty(self):
        self.assertEqual(english_speech_text('종료합니다.\n잠정 CEFR: A1'), '')

    def test_cache_no_extra_calls(self):
        client = MagicMock()
        client.audio.speech.create.return_value.read.return_value = b'mp3'
        player = SpeechPlayer(client)
        self.assertEqual(player.generate('Hello there.'), (b'mp3', False))
        self.assertEqual(player.generate('Hello there.'), (b'mp3', True))
        self.assertEqual(player.request_count, 1)
        client.audio.speech.create.assert_called_once()

    def test_failure_not_cached(self):
        client = MagicMock()
        client.audio.speech.create.side_effect = RuntimeError('failure')
        player = SpeechPlayer(client)
        with self.assertRaises(RuntimeError):
            player.generate('Hello there.')
        self.assertEqual(player.request_count, 0)
        self.assertEqual(player.cache, {})

    def test_validation_and_cap(self):
        player = SpeechPlayer(MagicMock())
        for text in ('', '한국어', 'x' * 2001, 'sk-proj-' + 'x' * 30):
            with self.assertRaises(ValueError):
                player.generate(text)
        player.request_count = 20
        with self.assertRaises(ValueError):
            player.generate('A new sentence.')
        player.cache['An old sentence.'] = b'mp3'
        self.assertEqual(player.generate('An old sentence.'), (b'mp3', True))


if __name__ == '__main__':
    unittest.main()
