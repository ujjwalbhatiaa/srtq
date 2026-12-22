import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import srtq

SAMPLE = """1
00:00:01,000 --> 00:00:03,500
Hello <i>world</i>.

2
00:00:04,000 --> 00:00:06,000
Second line
continues here.

3
00:01:00,250 --> 00:01:02,750
Last cue.
"""


class TestSrtq(unittest.TestCase):
    def setUp(self):
        self.cues = srtq.parse(SAMPLE)

    def test_parse_count(self):
        self.assertEqual(len(self.cues), 3)

    def test_parse_times(self):
        self.assertEqual(self.cues[0].start, 1.0)
        self.assertEqual(self.cues[2].start, 60.25)

    def test_parse_multiline(self):
        self.assertIn("continues here", self.cues[1].text)

    def test_malformed_skipped(self):
        self.assertEqual(srtq.parse("not subtitles\nat all"), [])

    def test_fmt(self):
        self.assertEqual(srtq.fmt(3661.5), "01:01:01,500")
        self.assertEqual(srtq.fmt(1.25, "."), "00:00:01.250")

    def test_shift_forward(self):
        shifted = srtq.shift(self.cues, 1.5)
        self.assertEqual(shifted[0].start, 2.5)

    def test_shift_drops_before_zero(self):
        shifted = srtq.shift(self.cues, -7.0)
        self.assertEqual(len(shifted), 1)  # only the 60s cue survives
        self.assertEqual(shifted[0].start, 53.25)

    def test_shift_clamps_start(self):
        shifted = srtq.shift(self.cues, -2.0)
        self.assertEqual(shifted[0].start, 0.0)
        self.assertEqual(shifted[0].end, 1.5)

    def test_plain_text_strips_tags(self):
        text = srtq.plain_text(self.cues)
        self.assertIn("Hello world.", text)
        self.assertNotIn("<i>", text)

    def test_vtt_header_and_dot(self):
        vtt = srtq.render_vtt(self.cues)
        self.assertTrue(vtt.startswith("WEBVTT"))
        self.assertIn("00:00:01.000 --> 00:00:03.500", vtt)

    def test_srt_roundtrip(self):
        again = srtq.parse(srtq.render_srt(self.cues))
        self.assertEqual(len(again), 3)
        self.assertAlmostEqual(again[2].end, 62.75)

    def test_stats(self):
        s = srtq.stats(self.cues)
        self.assertEqual(s["cues"], 3)
        self.assertEqual(s["overlapping_cues"], 0)
        self.assertGreater(s["words"], 5)


if __name__ == "__main__":
    unittest.main()
