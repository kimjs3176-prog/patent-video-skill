"""Content an author can easily write that used to pass validation and then crash a build, or be read wrong."""
import json
import os
import re
import sys
import tempfile
import unittest
import unittest.mock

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

    def test_story_scenes_fill_their_boards(self):
        import build_j
        from unittest import mock
        c = json.load(open(EXAMPLE, encoding="utf-8"))
        pal = build.PALETTES["amber"]
        photo = [{"file": "fig-p14-IM6.jpg", "page": 14, "w": 600, "h": 600}]
        with mock.patch.object(build_j, "pick_figures", lambda c, n: photo):  # one square photo sat on a 1580 px wide board
            html = build_j.jf(c, pal, 6.8)
        self.assertLess(int(re.search(r'id="jf-c0" style="[^"]*width: (\d+)px', html).group(1)), 600)
        self.assertIn('id="jf-nt"', html)
        c["proof"] = {"kind": "stats", "items": [{"big": "무독성", "u": "", "l": "세포 안전성", "s": "", "icon": "shield"}]}
        self.assertIn('class="big-ic"', build_j.j4(c, pal, 11.8))  # a word without bars left half the board empty
        for st in c["process"]["steps"]:
            st["big"] = st["u"] = ""
        self.assertNotIn('class="bg"', build_j.j3(c, pal, 9))
        self.assertGreaterEqual(build_j.J_SLOTS[-1][3], 8.75)  # long enough to read the end card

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

    def test_f4_shows_multiple_proof_items_and_one_item_filter_works(self):
        import build_def
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        c.pop("narration", None)
        c["proof"] = {"items": [{"l": "수율", "big": "50", "u": "배", "delta": "50배 증가"}, {"l": "회복률", "big": "73.74", "u": "%"}]}
        html = build_def.f4(c, build.PALETTES["amber"], 7.5)
        self.assertIn('id="f4-i0"', html)
        self.assertIn('id="f4-i1"', html)
        self.assertIn("50배 증가", html)
        slot = lambda sid: [(sid, f"compositions/{sid}-proof.html", 10.0, 7.5)]
        self.assertIn("proof", narration.plan(c, slot("f4"))[3])
        with unittest.mock.patch.object(narration, "ONE_ITEM_PROOF", {"x4"}):
            self.assertNotIn("proof", narration.plan(c, slot("x4"))[3])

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


class Captions(unittest.TestCase):
    def test_box_floats_and_does_not_blink(self):
        import captions
        for w, h, gap in ((1920, 1080, 54), (1080, 1920, 96)):
            html = captions.composition([(1.0, 3.0, "첫 줄"), (3.0, 5.0, "둘째 줄"), (8.0, 9.0, "셋째 줄")], w, h, 10)
            self.assertIn(f"bottom: {gap}px", html)
            self.assertNotIn("cap-band", html)
            self.assertIn('tl.set("#ncap-0", { opacity: 0 }, 3.00)', html)  # cut from cue to cue
            self.assertIn('tl.set("#ncap-1", { opacity: 1 }, 3.00)', html)
            self.assertIn('tl.fromTo("#ncap-2"', html)

    def test_scene_background_runs_on_and_back(self):
        import captions
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "compositions"))
            p = os.path.join(d, "compositions", "d1-hero.html")
            src = "<template><style>#root { inset: 0; }</style><div id=\"root\"></div></template>"
            open(p, "w", encoding="utf-8").write(src)
            captions.extend_scenes(d, 64)
            captions.extend_scenes(d, 64)  # mounting again (retime) must not stack
            self.assertEqual(open(p, encoding="utf-8").read().count(captions.EXT_MARK), 1)
            captions.extend_scenes(d, 0)
            self.assertEqual(open(p, encoding="utf-8").read(), src)


class StepCards(unittest.TestCase):
    def test_line_passes_behind_the_card(self):
        import build_def
        html = build_def.d3(json.load(open(EXAMPLE, encoding="utf-8")), build.PALETTES["blue"], 9.0)
        body, script = html.split("<script>", 1)
        self.assertLess(body.index("d3-fill"), body.index('id="d3-n0"'))
        line_box = body[body.index('<div class="ln">'):body.index('id="d3-n0"')]
        self.assertIn("</div></div>", line_box)  # the line sits in a layer of its own, below the cards' layer
        self.assertIn("#0c2216;box-shadow", script)  # the card is opaque


class Engine(unittest.TestCase):
    def test_node_minor_version_counts(self):  # hyperframes 0.10 needs 22.19, so "22" alone does not pass
        import hfpin
        for out, ok in (("v22.18.0\n", False), ("v22.19.0\n", True), ("v24.1.0\n", True), ("v20.19.5\n", False)):
            r = hfpin.subprocess.CompletedProcess([], 0, out, "")
            with unittest.mock.patch.object(hfpin.subprocess, "run", return_value=r):
                self.assertEqual(hfpin.node_version() >= hfpin.NODE_MIN, ok, out)

    def test_template_c_hides_a_covered_beat(self):
        import build_c
        _, js = build_c.beats("c3", [{}, {}, {}], 9.0)
        js = "\n".join(js)
        for i in (0, 1):
            self.assertIn(f'tl.set("#c3-b{i}", {{ visibility: "hidden" }}', js)
        self.assertNotIn('tl.set("#c3-b2"', js)  # the last one stays to the end


class HighAuditFixes(unittest.TestCase):
    def test_html_escape_preserves_br_only(self):
        self.assertEqual(build.E_br("pH < 5.0<br/>R&D<br>OK"), "pH &lt; 5.0<br />R&amp;D<br />OK")
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        c["proof"]["items"][0]["s"] = "pH < 5.0<br />R&D 기준"
        c["apps"][0]["s"] = "농업 &amp;<br />식품 <유통>"
        html_a = build.s4_stats(c, build.PALETTES["amber"])
        self.assertIn("pH &lt; 5.0<br />R&amp;D 기준", html_a)
        html_s6 = build.s6(c, build.PALETTES["amber"])
        self.assertIn("식품 &lt;유통&gt;", html_s6)
        import build_ghi
        html_g6 = build_ghi.g6(c, build.PALETTES["amber"], 6.0)
        self.assertIn("식품 &lt;유통&gt;", html_g6)

    def test_bad_jpeg_segment_length_does_not_loop(self):
        import visuals
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(b"\xff\xd8\xff\xe0\x00\x00")  # APP0 with length 0
            p = f.name
        try:
            self.assertIsNone(visuals._dims_of(p))
        finally:
            os.remove(p)

    def test_c2_without_bar_omits_empty_band(self):
        import build_c
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        c["headline"] = "강조 구분 없는 제목"
        html = build_c.c2(c, build.PALETTES["amber"], 4.4)
        self.assertNotIn("c2-band", html)
        self.assertNotIn("data-hidden", html)

    def test_j6_pins_start_offscreen_and_hidden(self):
        import build_j
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        html = build_j.j6(c, build.PALETTES["amber"], 6.0)
        self.assertIn("{ y: -1000, opacity: 0 }", html)
        self.assertNotIn("y: -500", html)

    def test_validate_allows_signature_ct_null(self):
        def add_ct_null(c):
            c["signature"] = {"type": "sequence", "result": {"kind": "ct", "sensitivity": [{"l": "NTC", "ct": None}]}}
        self.assertEqual([e for e in errors(add_ct_null) if ".ct:" in e], [])

    def test_duplicate_signature_stage_keys_use_scoped_selectors(self):
        import build_sig
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        c["signature"] = {
            "type": "journey",
            "title": "공정|비교",
            "stages": [
                {"key": "puff", "n": "1차 팽화", "val": "1 MPa", "cond": "가압"},
                {"key": "puff", "n": "2차 팽화", "val": "2 MPa", "cond": "재가압"},
                {"key": "cold", "n": "1차 숙성", "val": "5℃", "cond": "냉각"},
                {"key": "cold", "n": "2차 숙성", "val": "2℃", "cond": "완성"},
            ],
        }
        html = build_sig.j_journey(c, build.PALETTES["amber"], 16.0)
        self.assertNotIn('id="jj-needle"', html)
        self.assertNotIn('id="jj-glass"', html)
        self.assertIn("#jj-m0 .jj-needle", html)
        self.assertIn("#jj-m1 .jj-needle", html)
        self.assertIn("#jj-m2 .jj-glass", html)
        self.assertIn("#jj-m3 .jj-glass", html)

    def test_auto_extra_skips_unlabelled_proof_item(self):
        c = {
            "proof": {"kind": "stats", "items": [{"l": "수율", "big": "50", "u": "%"}, {"big": "73", "u": "%"}]},
            "process": {"steps": []}, "features": {"tiles": []}, "apps": [],
        }
        self.assertNotIn("proof", narration.auto_extra(c))


class TemplateUpgrades(unittest.TestCase):
    def test_delta_badge_appears_across_all_templates(self):
        import build_b
        import build_c
        import build_def
        import build_ghi
        import build_j
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        c["proof"]["items"][0]["delta"] = "38% 감소"
        pal = build.PALETTES["amber"]
        for name, html in (
            ("A", build.s4_stats(c, pal)),
            ("B", build_b.b4(c, pal, 9.5)),
            ("C", build_c.c4(c, pal, 10.0)),
            ("D", build_def.d4(c, pal, 13.0)),
            ("F", build_def.f4(c, pal, 7.5)),
            ("G", build_ghi.g4(c, pal, 13.0)),
            ("H", build_ghi.h3(c, pal, 13.0)),
            ("I", build_ghi.i3(c, pal, 13.0)),
            ("J", build_j.j4(c, pal, 12.0)),
        ):
            self.assertIn("38% 감소", html, name)
        # Template A defaults to recap tiles when 2+ proof items exist
        self.assertIn("s4-tiles", build.s4_stats(c, pal))

    def test_layout_and_motion_upgrades(self):
        import build_def
        import build_ghi
        import build_j
        import visuals
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        pal = build.PALETTES["amber"]
        # Circular cover_figure uses 68% inscribed-square pad so corners are not clipped
        with unittest.mock.patch.object(visuals, "pick_figures", return_value=[{"file": "fig-p1-IM1.jpg", "page": 1}]):
            self.assertIn("max-width: 68%", visuals.cover_figure(c, 540))
            self.assertIn("max-width: 78%", visuals.cover_figure(c, 540, "40px"))
        # H5 with 4 apps rotates nodes by 45deg so no link sits at 90deg over #h5-name
        c4 = dict(c, apps=c["apps"][:4])
        h5_html = build_ghi.h5(c4, pal, 6.0)
        self.assertNotIn("top: 798px", h5_html)
        # I3 chart reserves right margin for value labels
        i3_html = build_ghi.i3(c, pal, 13.0)
        self.assertIn("left: 1250px; top: 400px; width: 410px", i3_html)
        # J3 long carrier starts far enough off-screen left
        c_long = json.loads(json.dumps(c))
        c_long["process"]["carrier"] = "아주긴재료이름여덟자"
        j3_html = build_j.j3(c_long, pal, 10.0)
        self.assertNotIn("x: -120", j3_html)
        # F4 anatomy clips zoom inside rounded card
        c_anat = json.loads(json.dumps(c))
        c_anat["proof"] = {"kind": "anatomy", "figure": "fig.png", "parts": [{"n": "본체", "d": "설명", "ref": "10"}]}
        self.assertIn("overflow: hidden", build_def.f4(c_anat, pal, 7.5))
        # No CSS blur tweens remain in A, C, D, J builders
        for html in (build.s1(c, pal), build.s2(c, pal), build.s3(c, pal), build.s7(c, pal),
                     build_def.d1(c, pal, 6.5), build_j.j1(c, pal, 7.0)):
            self.assertNotIn('filter: "blur(', html)


if __name__ == "__main__":
    unittest.main()
