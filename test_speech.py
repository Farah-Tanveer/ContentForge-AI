from unittest import TestCase
from unittest.mock import patch, Mock
from types import SimpleNamespace
from speech import transcribe, QuotaExceeded, timestamp


class Speech(TestCase):
    def test_times(self):
        self.assertEqual(timestamp(3599.9999), "01:00:00.000")

    @patch("speech.model")
    @patch("speech.samples", return_value=range(160000))
    def test_quota_fallback(self, samples, model):
        model.return_value.transcribe.return_value = ([SimpleNamespace(start=2.4, end=5.13, text="Hi")], None)
        result = transcribe(b"fixture", approved_free=Mock(side_effect=QuotaExceeded))
        self.assertEqual(result["cues"], [dict(start="00:00:02.400",end="00:00:05.130",text="Hi")])
        self.assertEqual(result["provider"], "Faster Whisper")
        samples.return_value = range(48000)
        self.assertEqual(transcribe(b"short")["cues"][0]["end"], "00:00:03.000")

    @patch("speech.local")
    def test_unavailable(self, local):
        local.side_effect = ImportError()
        with self.assertRaisesRegex(ValueError, "upload captions"):
            transcribe(b"fixture")
        local.side_effect = None
        local.return_value = []
        with self.assertRaisesRegex(ValueError, "No speech"):
            transcribe(b"fixture")
