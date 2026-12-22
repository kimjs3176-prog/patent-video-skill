"""Motion helpers shared by the templates: the chart that stays between results, the gap mark, the process camera."""
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import captions  # noqa: E402
import visuals as v  # noqa: E402

A = {"big": "14.6", "bars": [{"l": "a", "v": 23.6, "t": "23.6"}, {"l": "b", "v": 14.6, "t": "14.6", "hi": True}]}
B = {"big": "0.024", "bars": [{"l": "a", "v": 0.03, "t": "0.030"}, {"l": "b", "v": 0.024, "t": "0.024", "hi": True}]}
WORD = {"big": "무독성"}


class SameChart(unittest.TestCase):
    def test_only_with_as_many_bars(self):
        three = {"bars": A["bars"] + [{"l": "c", "v": 1, "t": "1"}]}
        self.assertTrue(v.same_chart([A, B], 1))
        self.assertFalse(v.same_chart([A, B], 0))
        self.assertFalse(v.same_chart([A, three], 1))
        self.assertFalse(v.same_chart([A, WORD], 1))
        self.assertFalse(v.same_chart([WORD, WORD], 1))

    def test_bars_start_where_they_stood(self):
        self.assertIn("scaleX: 0.5000 }, { scaleX: 0.8000", v.bar_grow("#x", 0.8, 0.5, 3, 2))
        self.assertIn("scaleX: 0 }, { scaleX: 0.8000", v.bar_grow("#x", 0.8, None, 3, 2))


class BarGap(unittest.TestCase):
    def gap(self, it, shares, t=1, until=4):
        return v.bar_gap("g", it, it["bars"], shares, t, until, "#112233")

    def test_drawn_on_the_shorter_bar(self):
        j, html, js = self.gap(A, [0.87, 0.54])
        self.assertEqual(j, 1)
        self.assertIn("left: 54.00%; width: 33.00%", html)
        self.assertEqual(self.gap(A, [0.02, 0.87])[0], 0)
        self.assertEqual(len(js), 2)

    def test_no_words_of_its_own(self):
        self.assertNotIn("<span", self.gap(A, [0.87, 0.54])[1])
        self.assertIn("40% 감소", self.gap(dict(A, delta="40% 감소"), [0.87, 0.44])[1])
        self.assertNotIn("<span", self.gap(dict(A, delta="40% 감소"), [0.87, 0.80])[1])  # too narrow for it

    def test_left_out_when_nothing_to_show(self):
        self.assertIsNone(self.gap(A, [0.87, 0.85])[0])
        self.assertIsNone(self.gap(A, [0.87, 0.54], 1, 1.5)[0])
        self.assertIsNone(v.bar_gap("g", A, [A["bars"][1]], [0.5], 1, 4, "#112233")[0])


class Camera(unittest.TestCase):
    def test_zoom_keeps_the_steps_above_the_caption(self):
        for n in (3, 4, 5, 6):
            z = v.walk_zoom(n, 440, 790)
            self.assertGreater(z, 1)
            self.assertLessEqual(440 + 350 * z, 986)
        self.assertEqual(v.walk_zoom(2, 440, 790), 1)
        self.assertEqual(v.walk_zoom(5, 440, 960), 1)  # no room: no camera

    def test_every_step_is_in_frame_when_told_and_all_at_the_end(self):
        for n in (3, 4, 5, 6):
            span = 1640 / n
            xs = [140 + span * (i + 0.5) for i in range(n)]
            z = v.walk_zoom(n, 440, 790)
            js = v.camera_walk("#c", xs, list(range(n)), z, 440, n + 1)
            pos, at = float(re.search(r"x: (-?\d+)", js[0])[1]), {}
            for i in range(n):
                m = next((re.search(r"x: (-?\d+)", x) for x in js[1:-1] if x.endswith(f"{i - 0.15:.2f});")), None)
                pos = float(m[1]) if m else pos
                at[i] = (z * (xs[i] - span / 2) + pos, z * (xs[i] + span / 2) + pos)
            for lo, hi in at.values():
                self.assertGreaterEqual(lo, 100)
                self.assertLessEqual(hi, 1820)
            self.assertIn("x: 0, y: 0, scale: 1", js[-1])


class Focus(unittest.TestCase):
    TILES = [{"l": "공정 단순화", "v": "액화 생략"}, {"l": "맥즙 당도", "v": "15.4"}, {"l": "쓴맛 감소", "v": "14.6"}, {"l": "알코올 유지", "v": "5.4%"}]

    def test_a_caption_names_its_item(self):
        names = [[t["l"], t["v"]] for t in self.TILES]
        said = lambda text: [i for _, i in captions.named(text, names)]
        self.assertEqual(said("공정은 단순해지고,"), [0])
        self.assertEqual(said("맥즙 당도는 15.4브릭스를 확보합니다."), [1])
        self.assertEqual(said("당도 115.4와 14.62를 보였습니다."), [])  # part of another number is not the value
        self.assertEqual(said("기술이전 문의는 이곳입니다."), [])
        self.assertEqual([i for _, i in captions.named("쌀맥주 생산, 소규모 양조장,", [["농가 소득"], ["소규모 양조장"], ["쌀맥주 제조"]])], [2, 1])

    def test_the_light_follows_the_captions(self):
        """The items the captions name are lit when named; without a match the walk through all of them stays; twice is the same."""
        walk = "\n".join(v.spotlight("#t{i}", self.TILES, 2.0, 6.0, "y: -8", "y: 0"))
        html = '<div data-composition-src="compositions/x.html" data-start="10.0" data-duration="7">'
        for text, lit in (("맥즙 당도는 15.4브릭스, 쓴맛 감소도 강점입니다.", {"#t1", "#t2"}), ("문의는 이곳입니다.", {"#t0", "#t1", "#t2", "#t3"})):
            with tempfile.TemporaryDirectory() as d:
                os.mkdir(os.path.join(d, "compositions"))
                p = os.path.join(d, "compositions", "x.html")
                with open(p, "w", encoding="utf-8") as f:
                    f.write(walk)
                seen = []
                for _ in range(2):
                    captions.link_focus(d, html, [(10.5, 16.0, text)])
                    with open(p, encoding="utf-8") as f:
                        seen.append(f.read())
                self.assertEqual(seen[0], seen[1])
                self.assertEqual(set(re.findall(r'tl\.to\("(#t\d)"', seen[0])), lit)
                self.assertTrue(all(2.0 <= float(t) <= 6.0 for t in re.findall(r"\}, ([\d.]+)\);", seen[0])))


if __name__ == "__main__":
    unittest.main()
