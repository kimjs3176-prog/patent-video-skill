"""rendercheck: a rendered file is checked against its project, its loudness set, and narration lines looked for."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import pronounce  # noqa: E402
import rendercheck  # noqa: E402

FF = shutil.which("ffmpeg") and shutil.which("ffprobe")


def ff(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


@unittest.skipUnless(FF, "ffmpeg not installed")
class RenderCheckTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)
        self.out = os.path.join(self.d, "proj")
        os.makedirs(os.path.join(self.out, "assets", "voice"))
        ff("-f", "lavfi", "-i", "sine=frequency=300:duration=2", os.path.join(self.out, "assets", "voice", "s1.mp3"))
        self.page(True)

    def page(self, voice):
        audio = '<audio id="nar-s1" class="clip" src="assets/voice/s1.mp3" data-start="0.50" data-duration="2.00"></audio>' if voice else ""
        with open(os.path.join(self.out, "index.html"), "w", encoding="utf-8") as f:
            f.write(f'<div id="root" data-composition-id="main" data-start="0" data-duration="3.0" data-width="320" data-height="180">{audio}</div>')

    def video(self, name, size="320x180", dur=3, volume=None):
        mp4 = os.path.join(self.d, name)
        a = ["-f", "lavfi", "-i", f"sine=frequency=300:duration={dur}", "-af", f"volume={volume}dB", "-c:a", "aac"] if volume is not None else []
        ff("-f", "lavfi", "-i", f"testsrc=size={size}:rate=10:duration={dur}", *a, "-pix_fmt", "yuv420p", mp4)
        return mp4

    def test_quiet_voice_over_is_brought_to_target(self):
        mp4 = self.video("a.mp4", volume=-3)
        before = rendercheck.loudness(mp4)[0]
        faults, notes = rendercheck.check(self.out, mp4)
        self.assertEqual(faults, [])
        after = rendercheck.loudness(mp4)[0]
        self.assertLess(before, rendercheck.TARGET_LUFS - 5)
        self.assertAlmostEqual(after, rendercheck.TARGET_LUFS, delta=1.0)
        self.assertTrue(any("-> set to" in n for n in notes))
        self.assertTrue(os.path.exists(mp4[:-4] + ".rendercheck.txt"))
        self.assertEqual(rendercheck.probe(mp4)["video"]["width"], 320)

    def test_no_fix_only_measures(self):
        mp4 = self.video("b.mp4", volume=-3)
        before = rendercheck.loudness(mp4)[0]
        rendercheck.check(self.out, mp4, fix=False)
        self.assertAlmostEqual(rendercheck.loudness(mp4)[0], before, delta=0.2)

    def test_transition_sounds_only_are_left_alone(self):
        os.rename(os.path.join(self.out, "assets", "voice"), os.path.join(self.out, "assets", "sfx"))
        with open(os.path.join(self.out, "index.html"), "w", encoding="utf-8") as f:
            f.write('<div id="root" data-duration="3.0" data-width="320" data-height="180">'
                    '<audio src="assets/sfx/s1.mp3" data-start="0" data-duration="2"></audio></div>')
        mp4 = self.video("c.mp4", volume=-3)
        before = rendercheck.loudness(mp4)[0]
        faults, _ = rendercheck.check(self.out, mp4)
        self.assertEqual(faults, [])
        self.assertAlmostEqual(rendercheck.loudness(mp4)[0], before, delta=0.2)

    def test_wrong_size_length_and_missing_sound_are_faults(self):
        faults, _ = rendercheck.check(self.out, self.video("d.mp4", size="160x90", dur=1))
        text = " | ".join(faults)
        self.assertIn("size 160x90", text)
        self.assertIn("length", text)
        self.assertIn("no audio stream", text)

    def test_silent_project_needs_no_audio(self):
        self.page(False)
        self.assertEqual(rendercheck.check(self.out, self.video("e.mp4"))[0], [])

    def test_cut_file_is_a_fault(self):
        mp4 = self.video("f.mp4", volume=-14)
        with open(mp4, "rb") as f:
            data = f.read()
        with open(mp4, "wb") as f:
            f.write(data[: len(data) * 2 // 3])
        self.assertTrue(rendercheck.check(self.out, mp4)[0])

    def test_line_missing_from_the_video_is_reported(self):
        class Word:
            def __init__(self, a, b, w):
                self.start, self.end, self.word = a, b, w

        class Seg:
            def __init__(self, words):
                self.words = words

        class Model:
            said = "쌀로 만든 맥주입니다"

            def transcribe(self, *a, **k):
                ws = self.said.split()
                return [Seg([Word(0.6 + i * 0.4, 0.9 + i * 0.4, w) for i, w in enumerate(ws)])], None
        with open(os.path.join(self.out, "narration.txt"), "w", encoding="utf-8") as f:
            f.write("voice: test\ns1 [hook] 0.5s +2.0s/3.0s rate +0%: 쌀로 만든 맥주입니다.\n")
        mp4 = self.video("g.mp4", volume=-14)
        old = pronounce._model
        self.addCleanup(setattr, pronounce, "_model", old)
        pronounce._model = Model()
        voice = rendercheck.expected(self.out)[4]
        self.assertEqual(rendercheck.heard(self.out, mp4, voice), [])
        Model.said = "쌀로"
        got = rendercheck.heard(self.out, mp4, voice)
        self.assertEqual([g[0] for g in got], ["s1"])
        self.assertLess(got[0][4], rendercheck.MIN_HEARD)

    def test_one_sound_written_two_ways_is_not_a_misreading(self):
        same = pronounce._letters
        self.assertEqual(same("평균하므로 오차가"), same("평균함으로 오차가"))
        self.assertNotEqual(same("하므로"), same("하무로"))
        self.assertEqual(same("손으로 물로"), "손으로물로")

    def test_word_alignment_failure_falls_back_to_each_lines_stretch(self):
        class Seg:
            def __init__(self, text):
                self.text, self.words = text, None

        class Model:
            said, lengths = "쌀로 만든 맥주입니다", []

            def transcribe(self, pcm, **k):
                if k.get("word_timestamps"):
                    raise IndexError("boolean index did not match indexed array")  # faster-whisper find_alignment
                self.lengths.append(len(pcm))
                return [Seg(self.said)], None
        with open(os.path.join(self.out, "narration.txt"), "w", encoding="utf-8") as f:
            f.write("voice: test\ns1 [hook] 0.5s +2.0s/3.0s rate +0%: 쌀로 만든 맥주입니다.\n")
        mp4 = self.video("h.mp4", volume=-14)
        old = pronounce._model
        self.addCleanup(setattr, pronounce, "_model", old)
        pronounce._model = Model()
        voice = rendercheck.expected(self.out)[4]
        self.assertEqual(rendercheck.heard(self.out, mp4, voice), [])
        self.assertLess(Model.lengths[0], 3 * rendercheck.RATE)  # the line's own stretch (0.1-3.1 s cut at the end), not the film
        Model.said = "쌀로"
        self.assertEqual([g[0] for g in rendercheck.heard(self.out, mp4, voice)], ["s1"])


if __name__ == "__main__":
    unittest.main()
