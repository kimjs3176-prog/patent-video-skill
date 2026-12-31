"""Motion helpers shared by the templates: the chart that stays between results, the gap mark, the process camera."""
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build  # noqa: E402
import build_b  # noqa: E402
import build_c  # noqa: E402
import build_def  # noqa: E402
import build_ghi  # noqa: E402
import build_j  # noqa: E402
import build_k  # noqa: E402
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


class DeltaLabel(unittest.TestCase):
    """The stated change is seen once in every template: on the bars where it fits, else as a badge beside the label."""
    def scenes(self, items):
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        c["proof"] = {"items": items}
        pal = build.PALETTES["amber"]
        return {"A": build.s4_stats(c, pal), "B": build_b.b4(c, pal, 12), "C": build_c.c4(c, pal, 12), "D": build_def.d4(c, pal, 13),
                "F": build_def.f4(c, pal, 12), "G": build_ghi.g4(c, pal, 13), "H": build_ghi.h3(c, pal, 13), "I": build_ghi.i3(c, pal, 13),
                "J": build_j.j4(c, pal, 12), "K": build_k.k4(c, pal, 12)}

    def test_said_once(self):
        far = [{"l": "대조군", "v": 100, "t": "100"}, {"l": "본 특허", "v": 20, "t": "20", "hi": True}]
        near = [{"l": "대조군", "v": 100, "t": "100"}, {"l": "본 특허", "v": 97, "t": "97", "hi": True}]
        for bars in (far, near, None):
            it = {"l": "점도", "big": "20", "u": "%", "delta": "80% 감소"}
            for name, html in self.scenes([dict(it, bars=bars) if bars else it]).items():
                self.assertEqual(html.count(">80% 감소</"), 1, (name, bars))

    def test_no_badge_when_nothing_is_stated(self):
        for name, html in self.scenes([{"l": "점도", "big": "20", "u": "%"}]).items():
            self.assertNotIn('class="dlt"', html, name)

    def test_long_label_leaves_room(self):
        size, html = v.delta_label({"l": "저장 후 최종 점도 유지율", "delta": "50.5% 감소"}, "", 64, 760, "#123")
        self.assertLessEqual(build.em_width("저장 후 최종 점도 유지율") * size + build.em_width("50.5% 감소") * 32 + 58, 760)
        self.assertGreaterEqual(size, 28)
        self.assertIn("&lt;b&gt;", v.delta_label({"l": "<b>", "delta": "x"}, "", 64, 760, "#123")[1])


class StatedBars(unittest.TestCase):
    """A result that states a multiple or a rate against something it names is drawn as two bars; nothing else is."""

    def test_a_stated_multiple_or_rate_gets_two_bars(self):
        two = v.stated_bars({"big": "약 2배", "u": "", "l": "잎 질소 함량", "s": "30 g 처리<br />토마토, 복비 대비"})
        self.assertEqual([(b["l"], b["v"], b["t"]) for b in two], [("복비", 1.0, "기준"), ("이 기술", 2.0, "약 2배")])
        self.assertTrue(two[1]["hi"])
        self.assertEqual(v.stated_bars({"big": "약 20", "u": "%", "l": "ADH 발현 증가", "s": "대조군 대비 증가율"})[1]["v"], 1.2)
        self.assertEqual(v.stated_bars({"big": "36", "u": "%", "l": "아밀린 감소", "s": "대조군 대비"})[1]["v"], 0.64)

    def test_nothing_is_drawn_the_content_does_not_say(self):
        for it in ({"big": "36", "u": "%", "l": "아밀린 감소", "s": "당뇨 마우스 시험"},  # against what?
                   {"big": "98.76", "u": "%", "l": "평균 회수율", "s": "대조군 대비"},  # up or down?
                   {"big": "30", "u": "%", "l": "체중 증가 억제", "s": "대조군 대비"},  # both words
                   {"big": "2", "u": "배", "l": "체중 감소", "s": "대조군 대비"},  # twice less has no one meaning
                   {"big": "1.5~2배", "u": "", "l": "함량", "s": "대조군 대비"}, {"big": "10", "u": "주", "l": "급여", "s": "대조군 대비"}, {}):
            self.assertEqual(v.stated_bars(it), [], it)


class HeadLines(unittest.TestCase):
    def test_the_accent_starts_its_own_line_and_leaves_no_word_alone(self):
        px, html = build_def.head_lines("기름 짜고 남은 유채박, |작물을 키우다", 104, 760)
        self.assertEqual((px, html), (104, '기름 짜고 남은 유채박,<br /><span class="gr">작물을 키우다</span>'))
        px, html = build_def.head_lines("제조사가 달라도 |한 번에 제어하는 온실", 104, 760)
        self.assertIn('달라도<br /><span class="gr">한 번에', html)
        self.assertEqual(build.line_count("한 번에 제어하는 온실", px, 760), 1)  # not 온실 on a third line

    def test_a_headline_without_an_accent_is_kept(self):
        self.assertEqual(build_def.head_lines("찌고 말려 발효한 흑삼", 104, 760)[1], "찌고 말려 발효한 흑삼")


class SharpText(unittest.TestCase):
    def test_no_blur_tween(self):
        folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")
        for f in sorted(os.listdir(folder)):
            if f.endswith(".py"):
                with open(os.path.join(folder, f), encoding="utf-8") as fh:
                    self.assertNotIn('filter: "blur(', fh.read(), f)

    def test_last_frame_holds_every_result(self):
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        self.assertGreaterEqual(len(c["proof"]["items"]), 2)
        self.assertIn('class="s4-tiles"', build.s4_stats(c, build.PALETTES["amber"]))

    def test_round_cover_keeps_the_corners(self):
        with mock.patch.object(v, "cover_file", return_value="fig-p1-IM1.jpg"):
            self.assertIn("max-width: 68%", v.cover_figure({}, 540))
            self.assertIn("max-width: 78%", v.cover_figure({}, 540, "40px"))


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
    def test_a_bar_gets_its_figure(self):
        c = {"proof": {"items": [{"big": "86", "u": "%", "bars": [{"l": "7", "v": 86}, {"l": "14", "v": 72.5}, {"l": "20", "v": 60, "t": "60 %"}]}]}}
        b = v.clean_steps(c)["proof"]["items"][0]["bars"]
        self.assertEqual([x["t"] for x in b], ["86%", "72.5%", "60 %"])
        self.assertEqual([bool(x.get("hi")) for x in b], [True, False, False])
        v.clean_steps({"proof": {"kind": "anatomy"}})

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

    def test_a_sausage_made_without_meat_has_no_leg_of_meat(self):
        for title, hero in (("콩 분말을 첨가한 고품질 소시지", "sausage"), ("한우 고기의 숙성 방법", "meat")):
            self.assertEqual(v.clean_steps({"title": title, "hero": "meat"})["hero"], hero)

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


class VoiceByResult(unittest.TestCase):
    def voiced(self, seconds, items=(("수확량", "2배"), ("비용", "30%"))):
        c = {"proof": {"items": [{"l": a, "big": b} for a, b in items]}}
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "p4-proof.html"), "w", encoding="utf-8") as f:
                f.write("<!-- proof-beats: 0.40 5.00 -->")
            with mock.patch.object(narration, "synth", lambda t, v, r: ("x.mp3", seconds)):
                return narration.by_result(d, "p4-proof.html", 20.0, 20.6, 30.0, "수확량은 2배입니다. 비용은 30%입니다.", c, "v")

    def test_each_sentence_starts_with_its_result(self):
        got = self.voiced(3.0)
        self.assertEqual([round(p[0], 1) for p in got], [20.6, 25.1])

    def test_a_process_line_is_voiced_step_by_step(self):
        c = {"process": {"steps": [{"n": "촬영"}, {"n": "분석"}, {"n": "안내"}]}, "signature": {}}
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "d3-process.html"), "w", encoding="utf-8") as f:
                f.write("<!-- process-beats: 0.60 3.00 5.40 -->")
            with mock.patch.object(narration, "synth", lambda t, v, r: ("x.mp3", 2.0)):
                got = narration.by_result(d, "d3-process.html", 10.0, 10.6, 18.0, "먼저 촬영합니다. 이어서 분석합니다. 마지막으로 안내합니다.", c, "v")
        self.assertEqual([round(p[0], 1) for p in got], [10.7, 13.1, 15.5])

    def test_a_line_about_the_first_result_keeps_it_on_screen(self):  # 95% was said over the next result's 88%
        def starts(line):
            c = v.clean_steps({"proof": {"items": [{"big": "95", "u": "%", "l": "수집량"}, {"big": "88", "u": "%", "l": "경사각 80°"}, {"big": "3", "l": "단계"}]},
                               "narration": {"proof": line}})
            return build.reading_starts(0.4, 11.4, c["proof"]["items"])
        even = starts(None)
        held = starts("수직 벽에서는 30%만 모였습니다. 경사각 40°에서는 95%가 모입니다.")
        self.assertGreater(held[1], even[1] + 2)
        self.assertGreaterEqual(min(round(b - a, 2) for a, b in zip(held[1:], held[2:] + [11.8])), 2.6)
        self.assertEqual(starts("소비자 75명 평가에서 점수가 비교예보다 높았습니다."), even)  # a line about all of them
        self.assertEqual(starts("수집량은 95%입니다. 경사각 80°에서도 88%입니다."), even)  # told one by one

    def test_a_figure_with_a_closing_zero_and_results_told_together(self):
        items = [{"l": "전체 기호도", "big": "5.30"}, {"l": "식감", "big": "5.25"}, {"l": "맛", "big": "5.15"}]
        line = "유지를 20 g 넣었을 때 전체 기호도가 7점 만점에 5.3점으로 가장 높았습니다. 식감과 맛도 가장 좋았습니다."
        self.assertEqual(list(narration.told_items(line, items)), [0, 1])
        self.assertGreater(narration.first_item_hold(line, items), 5)
        self.assertEqual([narration._same_value(x) for x in ("5.30", "4.0", "10", "0.05", "1.050%", "100.0")], ["5.3", "4", "10", "0.05", "1.05%", "100"])
        self.assertNotIn("전체 기호도가 7점", captions.chunks(line, 20))

    def test_a_late_figure_is_told_with_its_result(self):
        c = {"proof": {"items": [{"l": "멜라닌 억제", "big": "84.3", "u": "%"}, {"l": "효소 저해", "big": "43.1", "u": "%"}]}}
        line = "농도를 높일수록 멜라닌 생성이 줄었습니다. 최대 84.3%까지 억제했습니다."
        with tempfile.TemporaryDirectory() as d:
            def told(second, text=line):
                with open(os.path.join(d, "c4-proof.html"), "w", encoding="utf-8") as f:
                    f.write(f"<!-- proof-beats: 0.30 {second} -->")
                return narration.told_in_time(d, "c4-proof.html", 18.0, 18.6, 27.0, text, c)
            now = told(4.0)
            self.assertTrue(now.startswith("최대 84.3%까지 억제했습니다. 효소 저해") and "43.1" in now, now)
            self.assertEqual(narration._value_line({"l": "경사각 80°에서도", "big": "88", "u": "%"}), "경사각 80°에서도 88%입니다.")
            self.assertIsNone(told(6.6))  # a wide scene holds the first result long enough
            self.assertIsNone(told(4.0, "멜라닌은 84.3% 줄었습니다. 효소는 43.1% 줄었습니다."))

    def test_too_long_for_its_result_is_voiced_whole(self):
        self.assertIsNone(self.voiced(7.0))


class ComparedLines(unittest.TestCase):
    def test_the_direction_is_said(self):
        self.assertTrue(narration.changed("경도", 30, 18, "", "대조군 ").endswith("18로 낮아졌습니다."))
        self.assertTrue(narration.changed("응축수량", 10, 18, "mL").endswith("늘었습니다."))
        self.assertTrue(narration.changed("등급", "B", "A", "").endswith("달라졌습니다."))

    def test_a_trait_is_set_against_the_check_variety(self):
        t = {"l": "수량", "new": 560, "check": 510, "unit": "kg"}
        self.assertEqual(narration.against(t, "대비품종"), "수량은 대비품종 510kg보다 많은 560kg입니다.")
        self.assertEqual(narration.against(dict(t, check=560), "대비품종"), "수량은 560kg입니다.")


class OneResultUpright(unittest.TestCase):
    def test_a_lone_result_without_bars_has_a_picture_and_its_title_may_leave_the_card(self):
        c = {"proof": {"items": [{"l": "수확량", "big": "2", "u": "배", "s": "기존 대비"}]}, "source": "명세서"}
        html = build_def.f4(c, ("#4f7dff", "#9b6bff", "#ffffff"), 7.0)
        self.assertIn("<svg", html)
        self.assertRegex(html, r'id="f4-l0"><div class="t" data-layout-allow-overflow')


class OneCharacterUnits(unittest.TestCase):
    def test_gazette_units_are_read(self):
        for a, b in (("5~10㎝ 간격", "5에서 10 센티미터 간격."), ("20㎏", "20 킬로그램."), ("5㎖", "5 밀리리터."), ("5㎕", "5 마이크로리터."), ("2㎥", "2 세제곱미터."),
                     ("10㎎/ℓ", "리터당 10 밀리그램."), ("5㎾h", "5 킬로와트시."), ("15 brix", "15 브릭스."), ("4~8 km/h", "시속 4에서 8 킬로미터."), ("120 mg/dL", "데시리터당 120 밀리그램.")):
            self.assertEqual(narration.speak(a), b)


class FirstScenes(unittest.TestCase):
    """The opening scenes carry the patent's own words and pictures: H's nodes, I's key figures, S's product."""

    def setUp(self):
        with open(EXAMPLE, encoding="utf-8") as f:
            self.c = json.load(f)
        v.clean_steps(self.c)

    def test_the_nodes_of_h_are_pictograms_not_dots(self):
        nodes = re.findall(r'<div class="nd"[^>]*>(.*?)</div>', build_ghi.h1(self.c, build.PALETTES["amber"], 9.0), re.S)
        self.assertTrue(5 <= len(nodes) <= 8, len(nodes))
        self.assertTrue(all("<svg" in n for n in nodes))

    def test_the_front_page_shows_the_key_figures_only_under_a_short_headline(self):
        self.c["headline"] = "짧은 |제목"
        html = build_ghi.i1(self.c, build.PALETTES["amber"], 9.0)
        self.assertIn('id="i1-fx"', html)
        self.assertIn(self.c["chips"][0]["v"], html.split('id="i1-fx"')[1])
        self.c["headline"] = "아주 길어서 세 줄을 넘기는 제목을 적어 둔 특허 기술의 첫 장면을 시험하는 |문장입니다 그리고 더 길게"
        self.assertNotIn('<div id="i1-fx"', build_ghi.i1(self.c, build.PALETTES["amber"], 9.0))


class TileIcons(unittest.TestCase):
    def test_spraying_and_discharge_have_pictures_of_their_own(self):
        self.assertEqual(v.step_icon("용액 분사"), "spray")
        self.assertEqual(v.step_icon("쌀겨 배출"), "flow")  # not the rice of its name

    def test_a_tile_takes_a_pictogram_only_when_its_own_words_say_which(self):
        tiles = [dict(v="5m", l="장애물 감지", s="즉시 정지"), dict(v="6개월", l="긴 면역", s="출하까지 유지"), dict(v="UV", l="살균 공급", s=""), dict(v="72종", l="넓은 대상", s="과수·채소"),
                 dict(v="1.8초", l="빠른 진단", s="")]
        import visuals
        self.assertEqual(visuals.tile_icons({}, tiles), ["ruler", "clock", "sun", None, "sensor"])
        got = [x for x in visuals.tile_icons({}, tiles) if x]
        self.assertEqual(len(got), len(set(got)))


class IconPaths(unittest.TestCase):
    def test_no_icon_carries_the_set_s_invisible_bounding_box(self):
        import icons
        self.assertEqual([n for n, (_, ds) in icons.SOURCE.items() if any(re.sub(r"\s", "", d).lower() == "m00h24v24h0z" for d in ds)], [])


class KeptAndNone(unittest.TestCase):
    def test_kept_times_and_none(self):
        self.assertEqual(narration._value_line(dict(l="경도 유지", big="1.6", u="배")), "경도 유지 효과는 1.6배입니다.")
        self.assertEqual(narration._value_line(dict(l="경도 유지", big="92", u="%")), "경도는 92%로 유지됐습니다.")
        self.assertEqual(narration._value_line(dict(l="독성 반응", big="0", u="건")), "독성 반응은 없었습니다.")


class StepLine(unittest.TestCase):
    def test_only_a_complete_measurement_is_redundant(self):
        for big, unit, note in [
            ("30", "% 미만", "외피 착색률 30% 미만"),
            ("50", "% 미만", "착색률 50 %미만일 때"),
            ("50", "% 이상", "착색률: 50% 이상"),
            ("5", "% w/v", "농도 5% w/v 유지"),
            ("0.50", "mg/L 이상", "농도 0.50 mg/L 이상 유지"),
            ("30~50", "%", "착색률 30 ~ 50%"),
            ("1:5", "w/v", "시료를 1:5 w/v로 혼합"),
            ("1:5", "", "1:5 비율로 혼합"),
            ("50", "% 미만", "30~50% 중 50% 미만"),
        ]:
            with self.subTest(note=note):
                self.assertEqual(build_def.step_line({"big": big, "u": unit, "d": note}), note)

    def test_keep_missing_or_different_conditions_and_units(self):
        for big, unit, note in [
            ("50", "% 미만", "착색률 30~50%"),
            ("50", "% 미만", "착색률 50%"),
            ("50", "% 미만", "착색률 50% 이하"),
            ("60", "% 이상", "수분 함량 60%"),
            ("60", "% 이상", "수분 함량 60% 초과"),
            ("5", "% w/v", "농도 5% v/v 유지"),
            ("5", "mg/L 이상", "5 mg/L 미만"),
            ("1:5", "w/v", "80% 에탄올을 1:5 비율로"),
            ("1:5", "w/v", "1:5 v/v로 혼합"),
            ("1:5", "w/v", "1:5 w/w로 혼합"),
            ("20~28", "시간", "20~25℃ 물에 불림"),
            ("40~60", "시간", "40~60℃에서 말려 가루로"),
            ("3", "회", "같은 과정을 되풀이"),
        ]:
            with self.subTest(note=note):
                self.assertEqual(build_def.step_line({"big": big, "u": unit, "d": note}), f"{big}{unit} · {note}")

    def test_never_match_part_of_a_number_range_ratio_or_unit(self):
        for big, unit, note in [
            ("50", "%", "착색률 30~50%"),
            ("50", "% 미만", "30 – 50% 미만"),
            ("30", "%", "30% ~ 50%"),
            ("5", "℃", "−5℃에서 보관"),
            ("5", "mg", "0.5 mg 첨가"),
            ("50", "%", "150% 증가"),
            ("50", "%", "5 0%"),
            ("500", "g", "1,500 g 첨가"),
            ("1:5", "w/v", "2:1:5 w/v"),
            ("1:5", "", "1:5:2 혼합"),
            ("1:5", "", "1:5.5 혼합"),
            ("1:5", "w/v", "1:50 w/v"),
            ("5", "mg", "5 mg / L"),
            ("5", "m", "5 mm"),
            ("5", "m", "5 m²"),
        ]:
            with self.subTest(note=note):
                self.assertEqual(build_def.step_line({"big": big, "u": unit, "d": note}), f"{big}{unit} · {note}")

    def test_template_f_keeps_conditions_in_its_step_rows(self):
        steps = [
            dict(n="선별", big="50", u="% 미만", d="착색률 30~50%"),
            dict(n="혼합", big="1:5", u="w/v", d="1:5 비율로 혼합"),
            dict(n="건조", big="30", u="℃ 이상", d="30℃ 이상 유지"),
        ]
        c = v.clean_steps(dict(hero="apple", process=dict(title="공정", steps=steps)))
        scene = build_def.f3(c, build.PALETTES["blue"], 6.5)
        rows = re.findall(r'<span style="font-size: \d+px">([^<]*)</span>', scene)
        self.assertEqual(rows, [build.E(s) for s in ("50% 미만 · 착색률 30~50%", "1:5w/v · 1:5 비율로 혼합", "30℃ 이상 유지")])

    def test_missing_fields(self):
        line = build_def.step_line
        self.assertEqual(line({"big": "", "d": "체로 거름"}), "체로 거름")
        self.assertEqual(line({"big": "0", "u": "℃ 이하"}), "0℃ 이하")
        self.assertEqual(line({"big": "3", "d": "3분 가열"}), "3 · 3분 가열")
        self.assertEqual(line({}), "")


class StepPictures(unittest.TestCase):
    def test_a_trap_does_not_show_its_insect_at_every_step(self):
        steps = [{"n": n} for n in ("페로몬 확산", "해충 유인", "낙하", "거름체 통과", "하부용기 포획")]
        self.assertEqual(v.process_icons({"hero": "bee", "process": {"steps": steps}}), ["spray", "target", "down", "filter", "basket"])

    def test_the_first_of_two_names_and_vents(self):
        import visuals
        c = dict(hero="bee", process=dict(steps=[dict(n="세척·탈수", d="물기 빼기"), dict(n="환기구 개폐", d="결로 방지"), dict(n="물 세정", d="먼지·암모니아 용해")]))
        self.assertEqual(visuals.process_icons(c), ["water", "fan", "water"])
        steps = [dict(n=n, d="") for n in ("상자 이송", "이물질 집진", "벡터 제작", "시료 담기", "온도 보정")]
        self.assertEqual(visuals.process_icons(dict(hero="fan", process=dict(steps=steps))), ["flow", "filter", "dna", "basket", "thermo"])
        steps = [dict(n=f"{i}단계", d="") for i in (1, 2, 3)]
        self.assertEqual(visuals.process_icons(dict(hero="apple", process=dict(steps=steps))), ["apple"] * 3)

    def test_units_do_not_inherit_tight_spacing(self):
        """letter-spacing in em reaches a small unit as the big number's pixels: R² ran into itself."""
        import glob
        import re
        for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "build*.py")):
            with open(f, encoding="utf-8") as fh:
                for i, line in enumerate(fh, 1):
                    if re.search(r"\.(v|tv|bg|y|big|bn|wv)\)? small \{", line):
                        self.assertIn("letter-spacing", line, f"{os.path.basename(f)}:{i}")

    def test_numerals_on_a_drawing_do_not_cover_each_other(self):
        w = [76, 76, 76]
        pts = [(497, 330), (436, 330), (100, 600)]
        out = v.spread_markers(pts, w, 676, 676)
        self.assertGreaterEqual(out[0][0] - out[1][0], 79)
        self.assertEqual(tuple(out[2]), pts[2])  # alone: stays on its part
        same = v.spread_markers([(5, 5), (5, 5), (5, 5)], w, 676, 676)
        for i in range(3):
            self.assertTrue(38 <= same[i][0] <= 638 and 24 <= same[i][1] <= 652)
            for j in range(i):
                self.assertTrue(abs(same[i][0] - same[j][0]) >= 76 or abs(same[i][1] - same[j][1]) >= 48, same)


class RoundTicks(unittest.TestCase):
    def test_axis_labels_are_round_and_sit_where_they_say(self):
        import build_ghi
        for mx, want in ((575, ["0", "200", "400"]), (0.207, ["0.0", "0.1", "0.2"]), (86.2, ["0", "25", "50", "75"]), (1.61, ["0.0", "0.5", "1.0", "1.5"]), (11500, ["0", "5,000", "10,000"])):
            got = build_ghi._ticks(mx)
            self.assertEqual([t for _, t in got], want)
            for f, t in got:
                self.assertAlmostEqual(f * mx, float(t.replace(",", "")))


class ProofIcon(unittest.TestCase):
    def test_unit_comes_before_the_label_and_none_repeats(self):
        items = [{"l": "평균 진단 시간", "big": "1.8", "u": "초"}, {"l": "건조 시간", "big": "3", "u": "시간"}]
        self.assertEqual(v.proof_icon(items, 0), "clock")
        self.assertNotEqual(v.proof_icon(items, 1), "clock")

    def test_the_label_pictures_the_outcome(self):
        for l, want in (("난방 에너지 절감", "bolt"), ("수확량", "sprout"), ("생산 비용", "coins"), ("이름 없는 값", "chart")):
            self.assertEqual(v.proof_icon([{"l": l, "big": "30", "u": "%"}], 0), want, l)


class SceneEntersCovered(unittest.TestCase):
    def test_every_covering_style_moves_the_scene_entry(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "compositions"))
            slots = [("d1", "d1-a", 0, 6), ("d2", "d2-b", 5.5, 6)]
            for sid, f, _, _ in slots:
                with open(os.path.join(d, "compositions", f + ".html"), "w", encoding="utf-8") as fh:
                    fh.write(build_def.scene(sid, 1920, 1080, "", "", "", "dark"))
            with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fh:
                fh.write("")
            v.add_transitions(d, "D", slots, 11.5, 1920, 1080)
            first, second = (open(os.path.join(d, "compositions", f + ".html"), encoding="utf-8").read() for _, f, _, _ in slots)
            self.assertIn("duration: 0.4", first)
            self.assertIn(f'ease: "none" }}, {v.COVERED["D"]});', second)


class SpokenMarks(unittest.TestCase):
    def test_marks_a_voice_cannot_read(self):
        for written, said in (("ＬＥＤ 조명", "LED 조명."), ("φ20 mm 관", "지름 20 밀리미터 관."), ("12V/5A 전원", "12 볼트, 5 암페어 전원."), ("Wi-Fi 연결", "와이파이 연결.")):
            self.assertEqual(narration.speak(written), said)


class ValueLines(unittest.TestCase):
    def line(self, label, big, unit=""):
        return narration._value_line({"l": label, "big": big, "u": unit})

    def test_word_values_end_as_speech(self):
        self.assertEqual(self.line("세포 독성", "없음"), "세포 독성은 없습니다.")
        self.assertEqual(self.line("접종 부위 이상 없음", "안전"), "접종 부위 이상이 없고 안전합니다.")
        self.assertEqual(self.line("이취", "불검출"), "이취는 검출되지 않았습니다.")

    def test_label_that_says_the_change(self):
        self.assertEqual(self.line("농약 사용량 절감", "38", "%"), "농약 사용량은 38% 절감됐습니다.")
        self.assertEqual(self.line("알코올 함량 유지", "5.4", "%"), "알코올 함량은 5.4%로 유지됐습니다.")
        self.assertEqual(self.line("작업 시간", "1/3"), "작업 시간은 1/3 수준입니다.")


if __name__ == "__main__":
    unittest.main()
