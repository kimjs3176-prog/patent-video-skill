"""Motion helpers shared by the templates: the chart that stays between results, the gap mark, the process camera."""
import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build  # noqa: E402
import build_b  # noqa: E402
import build_c  # noqa: E402
import build_def  # noqa: E402
import build_ghi  # noqa: E402
import build_j  # noqa: E402
import captions  # noqa: E402
import icons  # noqa: E402
import illust  # noqa: E402
import narration  # noqa: E402
import validate  # noqa: E402
import visuals as v  # noqa: E402

EXAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugin", "skills", "patent-tech-video",
                       "references", "examples", "137-1020190145266.json")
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


class StepCaptions(unittest.TestCase):
    def test_a_step_is_named_when_it_is_reached(self):
        """Every process scene leaves its step times in its HTML, and the parts of the line come with the steps they name."""
        with open(EXAMPLE, encoding="utf-8") as f:
            c = v.clean_steps(json.load(f))
        c["process"]["steps"] = [{"n": n, "d": "", "big": "", "u": ""} for n in ("줄기세포 획득", "고체배양", "액체배양", "추출·정량")]
        pal = ("#ff9f43", "#ffd36e", "#ff6b6b")
        line = "공정은 줄기세포 획득에서 시작해, 고체배양과 액체배양을 거쳐, 추출·정량까지 이어집니다."
        made = {"b3": build_b.b3(c, pal, 10.0), "c3": build_c.c3(c, pal, 9.0), "d3": build_def.d3(c, pal, 9.5), "f3": build_def.f3(c, pal, 6.5),
                "g3": build_ghi.g3(c, pal, 9.5), "h2": build_ghi.h2(c, pal, 9.5), "i2": build_ghi.i2(c, pal, 9.5), "j3": build_j.j3(c, pal, 10.0), "s3": build.s3(c, pal)}
        for sid, html in made.items():
            with self.subTest(sid), tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "x.html"), "w", encoding="utf-8") as f:
                    f.write(html)
                beats = [float(x) for x in re.search(r"process-beats: ([\d. ]+)", html)[1].split()]
                self.assertEqual(len(beats), 4)
                told = narration.on_steps(d, "x.html", 0.0, 0.3, 9.2 if sid != "f3" else 6.2, line, c)
                self.assertEqual(len(told), 3)
                for (at, _, _), k in zip(told, (0, 1, 3)):
                    self.assertLessEqual(abs(at - beats[k]), 1.0)

    def test_a_one_syllable_step_name_counts_with_its_particle(self):
        """'홉을 넣어 끓인 다음 …' tells the step '홉 첨가·가열', in the signature journey too (its steps are the stages)."""
        c = {"signature": {"stages": [{"n": n} for n in ("팽화미 준비", "당화", "홉 첨가·가열", "발효", "숙성")]}}
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "jj-journey.html"), "w", encoding="utf-8") as f:
                f.write("<!-- process-beats: 0.90 3.60 6.30 9.00 11.70 -->")
            told = narration.on_steps(d, "jj-journey.html", 0.0, 0.6, 14.5, "먼저 쌀을 튀겨 팽화미를 만들고, 맥아와 함께 바로 당화합니다. "
                                      "홉을 넣어 끓인 다음 효모로 발효하고, 낮은 온도에서 숙성하면 쌀맥주가 완성됩니다.", c)
        self.assertEqual([round(a - b, 1) for (a, _, _), b in zip(told, (0.9, 3.6, 6.3, 11.7))], [0.1] * 4)


class TileStory(unittest.TestCase):
    """C shows one feature tile at a time: the tiles the line names come first, each while the caption names it."""
    TILES = [{"v": "40.4", "l": "로즈마린산"}, {"v": "보라", "l": "국내 고유 품종"}, {"v": "약 50배", "l": "품종 대비 함량"},
             {"v": "73.74%", "l": "산화 손상 회복"}, {"v": "무독성", "l": "세포 안전성"}, {"v": "대량생산", "l": "안정 배양"}]

    def test_named_tiles_first_and_captioned_while_shown(self):
        with open(EXAMPLE, encoding="utf-8") as f:
            c = v.clean_steps(json.load(f))
        c["features"]["tiles"] = self.TILES
        line = "국내 고유 품종, 그리고 산화 손상 회복이 이 기술의 강점입니다. 세포 안전성과 안정 배양도 장점입니다."
        c["narration"] = {"features": line}
        order, starts, _ = narration.tile_story(c, self.TILES, 7.3)
        self.assertEqual(order, [1, 3, 4, 5, 0, 2])
        self.assertTrue(all(b - a >= 0.8 for a, b in zip(starts, starts[1:])))
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "c5-features.html"), "w", encoding="utf-8") as f:
                f.write(build_c.c5(c, ("#ff9f43", "#ffd36e", "#ff6b6b"), 8.0))
            told = narration.on_tiles(d, "c5-features.html", 30.0, 30.6, 37.0, line, c)
        self.assertEqual(len(told), 3)
        for (a, b, _), first, last in zip(told, (0, 1, 2), (1, 2, 4)):
            self.assertAlmostEqual(a, 30.4 + starts[first], places=1)
            self.assertLessEqual(b, 30.3 + starts[last])

    def test_a_line_that_names_no_tile_keeps_the_order(self):
        with open(EXAMPLE, encoding="utf-8") as f:
            c = v.clean_steps(json.load(f))
        c["narration"] = {"features": "현장에서 바로 쓸 수 있습니다."}
        self.assertIsNone(narration.tile_story(c, self.TILES, 7.3))


class IconNames(unittest.TestCase):
    """Every pictogram the skill can name exists, the content guide lists them all, and a slip in a content file is located."""

    def test_guide_and_rules_agree_with_the_set(self):
        guide = os.path.join(os.path.dirname(EXAMPLE), "..", "CONTENT_SPEC.md")
        with open(guide, encoding="utf-8") as f:
            part = f.read().split("아래 이름 중에서만")[1].split("- template")[0]
        self.assertEqual(set(re.findall(r"[a-z]+", part)), set(icons.ICONS))
        self.assertLessEqual({n for _, n in v.STEP_ICONS} | {n for _, n in v.UNIT_ICONS} | {n for keys, _ in illust._CAST for n in keys}, set(icons.ICONS))

    def test_a_missing_field_names_its_section(self):
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        del c["features"]["big"]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, os.path.basename(EXAMPLE))
            with open(p, "w", encoding="utf-8") as f:
                json.dump(c, f)
            self.assertIn("features", validate.check(p)[0])


class Overview(unittest.TestCase):
    def test_spec_chips_have_different_pictograms(self):
        import visuals
        for ks in (("팽화 압력", "팽화미 : 맥아", "당화 조건", "액화 공정"), ("온도", "온도", "온도", "온도"), ("발효", "발효", "발효", "발효")):
            icons = visuals.chip_icons([{"k": k, "v": "1"} for k in ks])
            self.assertEqual(len(set(icons)), 4, icons)

    def test_no_line_begins_with_a_separating_dot(self):
        self.assertEqual(build.E("팽화미 + 맥아 · 50~90분"), "팽화미 + 맥아\u00a0· 50~90분")
        self.assertEqual(build.E("홉 첨가·가열"), "홉 첨가·가열")


class SpokenRanges(unittest.TestCase):
    def test_range_before_a_place_particle_is_closed(self):
        self.assertEqual(narration.speak("30~50℃에서 건조한다"), "30에서 50도 사이에서 건조한다.")
        self.assertEqual(narration.speak("23.6→14.6으로"), "23.6에서 14.6으로.")

    def test_unit_before_dang_without_a_figure(self):
        self.assertEqual(narration.speak("kg당 15 mg"), "킬로그램당 15 밀리그램.")


if __name__ == "__main__":
    unittest.main()
