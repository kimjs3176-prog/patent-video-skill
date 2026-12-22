"""Content an author can easily write that used to pass validation and then crash a build, or be read wrong."""
import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build  # noqa: E402
import build_ghi  # noqa: E402
import illust  # noqa: E402
import kipris  # noqa: E402
import narration  # noqa: E402
import storycheck  # noqa: E402
import validate  # noqa: E402
from visuals import bar_max  # noqa: E402

EXAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugin", "skills", "patent-tech-video",
                       "references", "examples", "137-1020190145266.json")


def errors(mutate):
    c = json.load(open(EXAMPLE, encoding="utf-8"))
    mutate(c)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False)
    try:
        return validate.check(f.name, "A")
    finally:
        os.remove(f.name)


class Builders(unittest.TestCase):
    def test_portrait_text_sizes_fit_their_boxes(self):  # the 9:16 layouts enlarge text up to what its box holds
        self.assertEqual(build.wrap_fit("짧은 제목", 112, 840, 2), 112)
        px = build.wrap_fit("고온 스트레스 저항성 벼 품종 조기 선별 방법", 112, 840, 2)
        self.assertLess(px, 112)
        self.assertGreater(px, 48)
        self.assertEqual(build.wrap_fit("오이녹반모자이크바이러스저항성유전자표지", 112, 840, 2), 48)  # one long word
        self.assertEqual(build.fit_lines("짧음<br />짧음", 40, 830), 40)
        self.assertLess(build.fit_lines("짧음<br />" + "가" * 24, 40, 830), 40)  # the longest line decides
        self.assertEqual(build.fit_lines(None, 40, 830), 40)

    def test_portrait_rows_stay_inside_the_card(self):
        import build_b
        c = json.load(open(EXAMPLE, encoding="utf-8"))
        for n in (3, 4, 5, 6):
            c["process"]["steps"] = (c["process"]["steps"] * 6)[:n]
            tops = [int(t) for t in re.findall(r'id="b3-r\d" style="top: (\d+)px', build_b.b3(c, build.PALETTES["blue"], 10))]
            self.assertEqual(len(tops), n)
            self.assertLessEqual(tops[-1] + 120, build_b.CARD_H)
            self.assertGreater(tops[-1], build_b.CARD_H * 0.6)  # and reach down the card

    def test_kinetic_ghost_words_state_their_colour(self):  # they took the transparent text colour and never showed
        import build_c
        c = json.load(open(EXAMPLE, encoding="utf-8"))
        for html in (build_c.c3(c, build.PALETTES["blue"], 9), build_c.c5(c, build.PALETTES["blue"], 9)):
            self.assertIn('class="ghost" style="color: #', html)
            self.assertNotIn('class="ghost" data-layout-ignore', html)

    def test_text_helpers_take_numbers(self):
        self.assertEqual(build.E(2019), "2019")
        self.assertEqual(build.E(None), "")
        self.assertEqual(build.gtext(23.6), "23.6")
        self.assertGreater(build.em_width(1922.31), 0)

    def test_hyphenated_names_stay_on_one_line(self):  # H's step card wrapped '2,4-' / 'D'
        self.assertEqual(build.E("2,4-D 0.05 mg/L"), "2,4-\u2060D 0.05 mg/L")
        self.assertEqual(build.E("GC-MS"), "GC-\u2060MS")
        self.assertEqual(build.E("국내-해외 a - b"), "국내-해외 a - b")  # Korean words and spaced dashes may still break
        self.assertEqual(build.E("fig-p9-IM1.jpg"), "fig-p9-IM1.jpg")  # a figure file in src="assets/fig/…" keeps its name

    def test_i_table_drops_an_empty_condition_column(self):  # I's process table showed a column of dashes
        c = json.load(open(EXAMPLE, encoding="utf-8"))
        for st in c["process"]["steps"]:
            st["big"], st["u"] = "", ""
        html = build_ghi.i2(c, None, 7)
        self.assertNotIn("조건", html)
        self.assertNotIn('class="cv', html)
        c["process"]["steps"][0]["big"] = "25"
        self.assertIn("<span>조건</span>", build_ghi.i2(c, None, 7))

    def test_one_item_proof_scene_gets_no_line_about_the_rest(self):  # F said 73.74% and 무독성 over the 50배 card alone
        c = json.load(open(EXAMPLE, encoding="utf-8"))
        c.pop("narration", None)
        c["proof"] = {"items": [{"l": "수율", "big": "50", "u": "배"}, {"l": "회복률", "big": "73.74", "u": "%"}]}
        slot = lambda sid: [(sid, f"compositions/{sid}-proof.html", 10.0, 7.5)]
        self.assertIn("proof", narration.plan(c, slot("d4"))[3])
        self.assertNotIn("proof", narration.plan(c, slot("f4"))[3])

    def test_bar_scale_is_never_zero(self):
        self.assertEqual(bar_max({}, [{"v": 0}, {"v": 0}]), 1.0)
        self.assertEqual(bar_max({"max": 0}, [{"v": 10}]), 10 * 1.15)
        self.assertEqual(bar_max({"max": 50}, [{"v": 10}]), 50)

    def test_illust_not_an_object_falls_back(self):
        self.assertEqual(illust.cast({"hero": "bowl", "illust": "kitchen"}), ("kitchen", "bowl", "researcher"))

    def test_subject_and_person_ids_differ(self):
        """j1 and j7 draw the person and the subject in one SVG: no id may be in both (the cow's head took the person's rig)."""
        pal = ("#ff9f43", "#ffd36e", "#ff6b6b")
        people = set()
        for who in illust.PEOPLE:
            svg, _ = illust.person(who, "p", pal, 0, 0)
            people |= set(re.findall(r'id="([^"]+)"', svg))
        for kind in illust.SUBJECTS:
            svg, _, _ = illust.subject(kind, "p", pal, 0, 0, 300)
            self.assertFalse(set(re.findall(r'id="([^"]+)"', svg)) & people, kind)


class Validate(unittest.TestCase):
    def test_example_passes(self):
        self.assertEqual(errors(lambda c: None), [])

    def test_null_text_is_an_error(self):
        self.assertTrue(errors(lambda c: c["process"].__setitem__("note", None)))
        self.assertTrue(errors(lambda c: c["proof"].__setitem__("eyebrow", None)))

    def test_null_narration_line_is_allowed(self):
        self.assertEqual(errors(lambda c: c["narration"].__setitem__("figures", None)), [])

    def test_bar_value_text_and_scale(self):
        self.assertTrue(errors(lambda c: c["proof"]["items"][0]["bars"][0].__setitem__("t", 23.6)))
        self.assertTrue(errors(lambda c: c["proof"]["items"][0].__setitem__("max", "26")))

    def test_illust_values(self):
        self.assertTrue(errors(lambda c: c.__setitem__("illust", "kitchen")))
        self.assertTrue(errors(lambda c: c.__setitem__("illust", {"subject": "teok"})))
        self.assertEqual(errors(lambda c: c.__setitem__("illust", {"subject": "tteok"})), [])

    def test_malformed_signature_only_warns(self):
        """A misshapen signature block is S data: A falls back to its eight scenes, other templates never read it."""
        self.assertEqual(errors(lambda c: c["signature"]["stages"].__setitem__(1, "건조")), [])


class Readings(unittest.TestCase):
    def test_counter_word_is_whole(self):
        said = narration.st_text(narration.speak("유통기한이 6개월 늘고 사과 3개를 15 대비로"))
        self.assertIn("육", said)
        self.assertIn("세 개를", said)
        self.assertIn("십오 대비", said)

    def test_holders_without_address_parts(self):
        self.assertEqual(kipris.holders_from_text("(73) 특허권자\n구글 엘엘씨\n미국 캘리포니아 94043 마운틴 뷰\n(72) 발명자"),
                         (["구글 엘엘씨"], "73"))
        self.assertEqual(kipris.holders_from_text("(73) 특허권자\n충청남도 농업기술원\n충청남도 예산군 신암면 추사로 167\n(72)"),
                         (["충청남도 농업기술원"], "73"))


class Story(unittest.TestCase):
    def test_table_cells_stay_apart(self):
        src = storycheck._norm("48 1922.31±81.91 650.50±35.96")
        self.assertTrue(storycheck._in("650.50", src))
        self.assertTrue(storycheck._in("650.5", src))

    def test_thousands_before_hangul(self):
        self.assertTrue(storycheck._in("1200", storycheck._norm("총 1,200원의 비용")))


if __name__ == "__main__":
    unittest.main()
