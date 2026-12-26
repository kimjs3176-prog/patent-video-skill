"""Content an author can easily write that used to pass validation and then crash a build, or be read wrong."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import unittest.mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build  # noqa: E402
import build_def  # noqa: E402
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
        with mock.patch.object(build_j, "row_figures", lambda c: photo):  # one square photo sat on a 1580 px wide board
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
        self.assertEqual(build.E("2,4-D 0.05 mg/L"), "2,4-\u2060D 0.05\u00a0mg/L")
        self.assertEqual(build.E("72.7 × 60.6 cm 크기, 5 % 이하"), "72.7\u00a0×\u00a060.6\u00a0cm 크기, 5\u00a0% 이하")
        self.assertEqual(build.E("2 Main, 3 types, 100 grams"), "2 Main, 3 types, 100 grams")  # words, not units
        self.assertEqual(build.E("GC-MS"), "GC-\u2060MS")
        self.assertEqual(build.E("40~60℃에서 5%"), "40~60℃\u2060에서 5%")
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

    def test_every_proof_scene_tells_and_shows_all_results(self):  # F once showed the first result alone
        c = json.load(open(EXAMPLE, encoding="utf-8"))
        c.pop("narration", None)
        c["proof"] = {"items": [{"l": "수율", "big": "50", "u": "배"}, {"l": "회복률", "big": "73.74", "u": "%"}]}
        slot = lambda sid: [(sid, f"compositions/{sid}-proof.html", 10.0, 9.5)]
        self.assertIn("proof", narration.plan(c, slot("d4"))[3])
        self.assertIn("proof", narration.plan(c, slot("f4"))[3])
        html = build_def.f4(c, ("#ff9f43", "#ffd36e", "#ff6b6b"), 9.5)
        self.assertIn("73.74", html)
        self.assertIn("proof-beats", html)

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
        self.assertEqual(kipris.holders_from_text("(71) 출원인\n대한민국(관리부서:농촌진흥청)\n경기 수원시 권선구 서둔동 250번지\n주식회사 지원하이텍\n"
                                                  "서울특별시 구로구 구로동 170-5 우림이비지센터\n3층 310\n(72)"), (["대한민국(관리부서:농촌진흥청)", "주식회사 지원하이텍"], "71"))
        self.assertEqual(kipris.holders_from_text("(73) 특허권자\n대한민국(관리부서:농촌진흥청)\n경기 수원시 권선구 서둔동 250번지\n홍길동\n경기 수원시 권선구 구운동 엘지아파\n트 111동 803호\n(72)")[0],
                         ["대한민국(관리부서:농촌진흥청)", "홍길동"])  # a wrapped flat number is no holder

        # an address wrapped inside its bracket or before "호": 성자이) was read as another holder
        self.assertEqual(kipris.holders_from_text("(73) 특허권자\n홍길동\n대전시 유성구 계룡로 55 102동 1804호(봉명동,유\n성자이)\n대한민국(농촌진흥청장)\n전라북도 전주시 덕진구 농생명로 300 (중동)\n(72)")[0],
                         ["홍길동", "대한민국(농촌진흥청장)"])
        self.assertEqual(kipris.holders_from_text("(73) 특허권자\n가나다 주식회사\n경기도 안양시 동안구 엘에스로116번길 118, 401\n호 402호 403호 407호(호계동,\n안양2차센터)\n홍길동\n부산광역시 사하구 낙조2길 100, 101동 1406\n호 (다대동, 아파트)\n"
                                                  "제주대학교 산학협력단\n제주특별자치도 제주시 제주대학로 102 (\n아라일동, 제주대학교)\n(72)")[0], ["가나다 주식회사", "홍길동", "제주대학교 산학협력단"])

    def test_the_check_says_what_is_wrong(self):
        """An unknown proof.kind came out as "KeyError 'big'", and an icon called "cow" without a word on what to use."""
        c = {"order": 1, "appno": "1020190145266", "regno": "", "title": "t", "name": "n", "sub": "s", "institute": "i", "palette": "green", "hero": "leaf", "headline": "h", "chips": [],
             "process": {}, "features": {}, "source": "", "apps": [{"icon": "cow"}, {"icon": "feed"}], "proof": {}}
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.json")
            for proof, word in (({"kind": "bars", "items": [{}]}, "stats"), ({"kind": "stats", "items": [{"l": "수율"}]}, "proof.items[0]에 big 없음"), ({"kind": "anatomy"}, "proof.parts 없음"),
                                ({"kind": "stats", "items": [{"big": "1", "l": "수율", "bars": [{"n": "가", "v": 1}]}]}, "proof.items[0].bars[0]에 l 없음"),
                                ({"kind": "stats", "items": [{"big": "1", "l": "수율"}]}, None)):
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(c | {"proof": proof}, f)
                errs = validate.check(path)
                self.assertTrue(errs)
                self.assertEqual(any("proof." in e for e in errs), word is not None, errs)
                self.assertTrue(word is None or word in errs[0], errs)
        self.assertEqual([k for k, v in validate.MEANS.items() if k in validate.ICONS or not set(v.split()) <= set(validate.ICONS)], [])

    def test_numbers_that_need_a_lookup(self):
        for s, want in (("10-0893207", ("registerNumber", "100893207")), ("1008932070000", ("registerNumber", "100893207")), ("10-2387406", ("registerNumber", "102387406")),
                        ("공개 10-2009-0111364", ("openNumber", "1020090111364")), ("10-2019-0145266", None), ("1020190145266", None), ("1020190010000", None)):
            self.assertEqual(kipris.other_number(s), want, s)

    def test_find_takes_only_the_very_number(self):
        import io
        from unittest import mock
        body = "<response><header><successYN>Y</successYN></header><body><items><item><applicationNumber>1020070124842</applicationNumber><registerNumber>{}</registerNumber>" \
               "<inventionTitle>비닐하우스 눈 제거장치</inventionTitle></item></items></body></response>"
        for reg, want in (("1008932070000", ("1020070124842", "비닐하우스 눈 제거장치")), ("1008932080000", None)):
            with mock.patch.object(kipris, "service_key", lambda: "k"), mock.patch.object(kipris.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(body.format(reg).encode())):
                self.assertEqual(kipris.find("10-0893207"), want)

    def test_list_rows_with_only_a_registration_number(self):
        """They keep their place in the order; without a key they are reported, not dropped."""
        import subprocess
        scripts = os.path.dirname(os.path.abspath(kipris.__file__))
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "tools"))
            shutil.copy(os.path.join(scripts, "master_list.py"), os.path.join(root, "tools"))
            with open(os.path.join(root, "tools", "kipris.py"), "w", encoding="utf-8") as f:
                f.write("def find(s):\n    if '0893207' in s:\n        return '1020070124842', '눈 제거장치'\n    raise SystemExit('KIPRIS_API_KEY not set')\n")
            lst = os.path.join(root, "l.txt")
            with open(lst, "w", encoding="utf-8") as f:
                f.write("10-2019-0145266\n등록 10-0893207\n10-2019-0166418, 10-2387406\n제외 10-0464658\n공개특허 제10-2009-0111364호\n")
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(root, "tools", "master_list.py"), lst], capture_output=True, text=True, encoding="utf-8")
            with open(os.path.join(root, "data", "master.json"), encoding="utf-8") as f:
                self.assertEqual([m["appno"] for m in json.load(f)], ["1020190145266", "1020070124842", "1020190166418"], r.stdout)
            self.assertIn("could not be looked up", r.stdout)
            self.assertIn("only a 공개번호", r.stdout)


class Story(unittest.TestCase):
    def test_a_result_note_too_long_to_read_is_named(self):
        c = {"proof": {"items": [{"l": f"결과{i}", "s": "가 " * n} for i, n in enumerate((12, 11, 3))]}, "process": {"steps": []}, "features": {"big": {}}}
        at = [w for _, w, m in storycheck.check(c) if "읽기 어려움" in m]
        self.assertEqual(at, ["proof.items[0].s"])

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

    def test_template_c_holds_a_line_until_it_is_read(self):
        import build_c
        items, needs = [{"n": "가"}] * 3, [build_c.need("가"), build_c.need("버섯·유지·글루텐·전분 혼합"), build_c.need("가")]
        self.assertGreater(needs[1], 1.5)
        self.assertGreater(build_c.need("40~60℃에서 말려 가루로"), 1.5)
        T = build_c.starts(0.35, 4.3, items, needs)
        self.assertGreaterEqual(round(T[2] - T[1], 2), round(needs[1], 2) - 0.01)
        self.assertEqual(build_c.starts(0.35, 9, items, needs), build_c.reading_starts(0.35, 9, items))  # enough time: unchanged
        c = {"proof": {}, "process": {"steps": [{"n": "섞기", "d": "버섯·유지·글루텐·전분·소금·물 혼합"}] * 6}}
        with unittest.mock.patch.object(build_c, "pick_figures", return_value=[]):
            total, plan = build_c.slots(c)
        self.assertAlmostEqual(total - build_c.TOTAL, plan[2][3] - build_c.SLOTS[2][3], 2)
        self.assertAlmostEqual(plan[-1][2] + plan[-1][3], total, 2)


class HighAuditFixes(unittest.TestCase):
    def test_html_escape_preserves_br_only(self):
        self.assertEqual(build.E_br("pH < 5.0<br/>R&D<br>OK"), "pH &lt; 5.0<br />R&amp;D<br />OK")
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        c["proof"]["items"][0]["s"] = "pH < 5.0<br />R&D 기준"
        c["apps"][0]["s"] = "농업 &<br />식품 <유통>"
        html_a = build.s4_stats(c, build.PALETTES["amber"])
        self.assertIn("pH &lt; 5.0<br />R&amp;D 기준", html_a)
        html_s6 = build.s6(c, build.PALETTES["amber"])
        self.assertIn("식품 &lt;유통&gt;", html_s6)
        html_g6 = build_ghi.g6(c, build.PALETTES["amber"], 6.0)
        self.assertIn("식품 &lt;유통&gt;", html_g6)

        import build_k
        import showstage
        for scene in (build_k.k4, showstage.s4, build_k.k6, showstage.s6):
            html = scene(c, build.PALETTES["amber"], 10.0)
            self.assertTrue("R&amp;D 기준" in html or "&lt;유통&gt;" in html, scene.__name__)
        self.assertEqual(build.E_br('<br class="x"><i>'), "&lt;br class=&quot;x&quot;&gt;&lt;i&gt;")

    def test_cover_file_is_an_attribute(self):
        import visuals
        with unittest.mock.patch.object(visuals, "cover_file", return_value='fig-1"&.jpg'):
            self.assertIn('src="assets/fig/fig-1&quot;&amp;.jpg"', visuals.cover_figure({}, 300))

    def test_invalid_and_truncated_jpeg_segments(self):
        import visuals
        sof = b"\xff\xc0\x00\x0b\x08\x00\x10\x00\x20\x01\x01\x11\x00"
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "image.jpg")
            for body in (b"\xff\xe0\x00\x00" + sof, b"\xff\xe0\x00\x01" + sof, b"\xff\xe0\x00",
                         b"\xff\xc0\x00\x02" + sof, sof[:7], b"\xff\xd9" + sof):
                with open(path, "wb") as f:
                    f.write(b"\xff\xd8" + body)
                self.assertIsNone(visuals._dims_of(path))
            with open(path, "wb") as f:
                f.write(b"\xff\xd8\xff\xe0\x00\x04ok" + sof)
            self.assertEqual(visuals._dims_of(path), (32, 16))

    def test_c2_without_bar_omits_empty_band(self):
        import build_c
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        c["headline"] = "강조 구분 없는 제목"
        html = build_c.c2(c, build.PALETTES["amber"], 4.4)
        self.assertNotIn("c2-band", html)
        self.assertNotIn("data-hidden", html)
        c["headline"] = "첫째|둘째"
        self.assertIn('id="c2-band"', build_c.c2(c, build.PALETTES["amber"], 4.4))

    def test_j6_pins_start_offscreen_and_hidden(self):
        import build_j
        with open(EXAMPLE, encoding="utf-8") as f:
            c = json.load(f)
        html = build_j.j6(c, build.PALETTES["amber"], 6.0)
        self.assertIn("{ y: -1000, opacity: 0 }", html)
        self.assertNotIn("y: -500", html)
        self.assertIn('y: 0, opacity: 1, duration: 0.7, ease: "bounce.out"', html)

    def test_validate_allows_signature_ct_null(self):
        def add_ct_null(c):
            c["signature"] = {"type": "sequence", "result": {
                "kind": "ct", "sensitivity": [{"l": "NTC", "ct": None}], "specificity": [{"l": "NTC", "ct": None}]}
            }
        self.assertEqual([e for e in errors(add_ct_null) if ".ct:" in e], [])

        def wrong_path(c):
            add_ct_null(c)
            c["signature"]["result"]["other"] = [{"ct": None}]
        self.assertTrue(any("other[0].ct:" in e for e in errors(wrong_path)))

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
        c["proof"]["items"].append({"l": "절감률", "big": "17", "u": "%"})
        self.assertIn("17%", narration.auto_extra(c)["proof"])


if __name__ == "__main__":
    unittest.main()
