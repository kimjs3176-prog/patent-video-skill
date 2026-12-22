"""Drawing and timing rules shared by the templates: journey stage time follows what the card has to read, and the
pen-drawn figure lines keep one width on screen.

Run from the repository root:  python -I -X utf8 -m unittest discover -s toolkit/tests
"""
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))

import sigcheck  # noqa: E402


def stages(*letters):
    return [{"n": "단계", "cond": "가" * k, "label": "60분"} for k in letters]


class StageSpans(unittest.TestCase):
    def test_equal_while_every_condition_fits(self):
        st = stages(8, 12, 10, 9, 11)
        d = sigcheck.journey_len(len(st))
        self.assertEqual(sigcheck.stage_spans(st, d), [(d - 2.6) / 5] * 5)

    def test_a_long_condition_takes_time_from_the_others(self):
        st = stages(24, 8, 8, 8, 8)
        d = sigcheck.journey_len(len(st))
        sp = sigcheck.stage_spans(st, d)
        self.assertAlmostEqual(sum(sp), d - 2.6)  # the scene keeps its length
        self.assertAlmostEqual(sp[0], sigcheck.stage_need(st[0]))  # the long card can be read
        self.assertTrue(all(sigcheck.STAGE_MIN <= s < (d - 2.6) / 5 for s in sp[1:]))
        self.assertEqual(sigcheck.slow_stages({"signature": {"type": "journey", "stages": st}}), [])

    def test_never_below_the_minimum_and_warns_when_short(self):
        st = stages(24, 24, 24, 24, 24)
        d = sigcheck.journey_len(len(st))
        sp = sigcheck.stage_spans(st, d)
        self.assertAlmostEqual(sum(sp), d - 2.6)
        self.assertTrue(all(s >= sigcheck.STAGE_MIN for s in sp))
        slow = sigcheck.slow_stages({"signature": {"type": "journey", "stages": st}})
        self.assertEqual([i for i, _, _ in slow], [0, 1, 2, 3])  # the last card stays to the end of the scene

    def test_only_the_condition_counts(self):  # name and value stay on the rail under the graph
        self.assertEqual(sigcheck.stage_letters({"n": "긴 단계 이름", "t": [80, 100], "cond": "쌀 가열 팽화"}), 5)


class PenWidth(unittest.TestCase):
    def test_traced_figure_lines_are_one_width_on_screen(self):
        import figtrace
        import visuals
        saved = figtrace.cached
        try:
            for w, h, iw in ((900, 540, 800), (540, 900, 249), (600, 500, 490)):
                figtrace.cached = lambda appno, fn, w=w, h=h: {"w": w, "h": h, "paths": [[[0.1, 0.1], [0.9, 0.9]]]}
                html, _ = visuals.fig_drawing({"appno": "1"}, {"figure": "f.png"}, "b4", 0, 0, iw, iw * h / w, 1.0)
                sw = float(re.search(r'stroke-width="([\d.]+)"', html).group(1))
                self.assertAlmostEqual(sw * iw / w, visuals.PEN_PX, delta=0.01)  # two decimals in the markup
        finally:
            figtrace.cached = saved


class SignTest(unittest.TestCase):
    def test_signs_the_list_leaves_out(self):
        """The list at the end named 채집부 only; the text names the rest, each beside its sign."""
        import figmap
        t = ("상기 채집부(100)의 하측에 이송바퀴(215)가 있고, 제 1이송장치(130)는 상기 이송바퀴(215)와 이어진다. 도(1) 참조. 상기 제 1이송장치(130)와 커팅날(122)이 있다.\n"
             "부호의 설명\n100 : 채집부\n")
        self.assertEqual(figmap.spoken_signs(t), {"130": "제 1이송장치", "215": "이송바퀴"})  # 커팅날 is said once: not sure enough
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "data", "patents", "1020200000001"))
            with open(os.path.join(d, "data", "patents", "1020200000001", "fulltext.txt"), "w", encoding="utf-8") as f:
                f.write(t)
            root, figmap.ROOT = figmap.ROOT, d
            try:
                self.assertEqual(figmap.ref_table("1020200000001"), {"100": "채집부", "130": "제 1이송장치", "215": "이송바퀴"})
            finally:
                figmap.ROOT = root


if __name__ == "__main__":
    unittest.main()
