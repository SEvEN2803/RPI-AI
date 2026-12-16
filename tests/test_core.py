import struct
import unittest

from app.audio_io import _trim_silence
from app.pipeline import Pipeline
from app.tts import _split


class AudioHelpersTest(unittest.TestCase):
    def test_trim_silence_keeps_signal_and_requested_margin(self):
        samples = [0] * 300 + [1200] * 800 + [0] * 300
        raw = struct.pack("<" + "h" * len(samples), *samples)
        result = _trim_silence(raw, threshold=500, keep_ms=0)
        self.assertEqual(len(result), 800 * 2)

    def test_trim_silence_handles_empty_and_odd_byte_input(self):
        self.assertEqual(_trim_silence(b""), b"")
        self.assertEqual(_trim_silence(b"\x00\x00\x00"), b"")

    def test_tts_splits_at_sentence_boundaries(self):
        text = "Erster Satz. Zweiter Satz! Dritter Satz?"
        self.assertEqual(_split(text, 20), ["Erster Satz.", "Zweiter Satz!", "Dritter Satz?"])

    def test_tts_splits_long_sentences_and_words(self):
        chunks = _split("eins zwei drei vier fünf", 8)
        self.assertTrue(all(len(chunk) <= 8 for chunk in chunks))
        self.assertEqual(" ".join(chunks), "eins zwei drei vier fünf")
        self.assertEqual(_split("abcdefghijk", 4), ["abcd", "efgh", "ijk"])

    def test_pipeline_clear_history_resets_conversation(self):
        pipeline = Pipeline()
        pipeline.history = [{"role": "user", "content": "Hallo"}]
        pipeline.last_reply = "Antwort"
        pipeline.last_user_text = "Hallo"
        pipeline.clear_history()
        self.assertEqual(pipeline.history, [])
        self.assertEqual(pipeline.last_reply, "")
        self.assertEqual(pipeline.last_user_text, "")


if __name__ == "__main__":
    unittest.main()
