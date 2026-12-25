"""The optional moving picture of the key condition: blend, spiral, grain (explain.py)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import build  # noqa: E402
import build_b  # noqa: E402
import build_c  # noqa: E402
import build_def  # noqa: E402
import build_ghi  # noqa: E402
import build_j  # noqa: E402
import build_k  # noqa: E402
import captions  # noqa: E402
import explain  # noqa: E402
import explain_js  # noqa: E402
import fit916  # noqa: E402
import narration  # noqa: E402

REGISTERED = (build_ghi, build_j, build_k)  # importing them adds G to K to TEMPLATES
CLAIM = "1. 콩 분말 100 중량부에 물 140~180 중량부, 소금 0.8~1.2 중량부를 섞고 3~7℃에서 4~6시간 숙성하며, 비율이 18~77%에서 90~95%가 되는 방법."


def num(n, lo, hi, **kw):
    return {"n": n, "lo": lo, "hi": hi, **kw}


BLEND = {"type": "blend", "claim": 1, "u": "중량부", "result": "반죽", "items": [num("콩 분말", 100, 100), num("물", 140, 180), num("소금", 0.8, 1.2)]}
SPIRAL = {"type": "spiral", "claim": 1, "stages": [num("숙성", 4, 6, u="시간"), num("건조", 90, 95, u="시간")]}
GRAIN = {"type": "grain", "claim": 1, "stages": [num("찌기", 18, 77, d="3~7℃"), num("뜸", 90, 95)]}


def content(scene, **kw):
    return {"appno": "1020220000001", "regno": "10-0000001", "title": "콩 반죽", "sub": "콩 반죽", "name": "SOY |MIX", "palette": "green", "hero": "bowl",
            "process": {"steps": []}, "scene": scene, **kw}


class ExplainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = os.path.join(self.tmp.name, "data", "patents", "1020220000001")
        os.makedirs(d)
        with open(os.path.join(d, "biblio.json"), "w", encoding="utf-8") as fh:
            json.dump({"claims": [CLAIM]}, fh, ensure_ascii=False)

    def check(self, scene, tpl="D", **kw):
        return explain.problems(content(scene, **kw), tpl, self.tmp.name)

    def test_checks(self):
        for s in (BLEND, SPIRAL, GRAIN):
            self.assertEqual(self.check(s), ([], []))
        self.assertEqual(explain.problems({}), ([], []))
        self.assertIn("청구항 1에 없는 수(150)", self.check({**BLEND, "items": [num("콩 분말", 100, 100), num("물", 140, 150)]})[0][0])
        self.assertIn("없는 수(9)", self.check({**GRAIN, "stages": [num("찌기", 18, 77, d="9분")]})[0][0])
        for bad in ({"type": "pie"}, {**BLEND, "items": [num("물", 140, 180)]}, {**BLEND, "items": [num("물", 180, 140), num("소금", 0.8, 1.2)]}, {**BLEND, "items": [num("물", 140, 180), "소금"]},
                    {**BLEND, "claim": "1"}, {**BLEND, "title": 3}, {**SPIRAL, "stages": [num("숙성", 4, 6), num("건조", 90, 95, u="시간")]},
                    {**SPIRAL, "stages": [num("숙성", 4, 6, u="주"), num("건조", 90, 95, u="일")]}, {**GRAIN, "stages": [num("뜸", 90, 95), num("찌기", 18, 77)]},
                    {**GRAIN, "stages": [num("찌기", 0.8, 77)]}, {**BLEND, "items": [num("물", True, 180), num("소금", 0.8, 1.2)]}, {**BLEND, "result": "아주 아주 길고 긴 이름을 가진 콩 소시지 반죽"}):
            self.assertTrue(self.check(bad)[0], bad)
            self.assertFalse(explain.on(content(bad)))
        self.assertTrue(explain.problems(content("blend"))[0])
        self.assertEqual(self.check(BLEND, "A", signature={"type": "claim"}), ([], []))  # one more scene among the signature ones

    def test_slots(self):
        """It stands where the drawings stood; the scenes after it move back by what it needs more; no scene: nothing changes."""
        for slots, total in ((build.SLOTS, build.TOTAL), (build_b.SLOTS, build_b.TOTAL), *((build_def.TEMPLATES[t][3], build_def.TEMPLATES[t][2]) for t in "DEFGHIJ")):
            self.assertEqual(explain.swap({}, total, slots), (total, slots))
            new, out = explain.swap(content(BLEND), total, slots)
            self.assertEqual(len(out), len(slots))
            self.assertEqual([f for _, f, _, _ in out].count(explain.FILE), 1)
            self.assertFalse(any(f.endswith("-figures") for _, f, _, _ in out))
            self.assertAlmostEqual(out[-1][2] + out[-1][3], new, places=1)
            self.assertGreaterEqual(new, total)
            for a, b, x, y in zip(out, out[1:], slots, slots[1:]):
                self.assertAlmostEqual(b[2] - a[2] - a[3], y[2] - x[2] - x[3], places=1)  # the overlaps stay

    def test_every_template_draws_it(self):
        pal = build.PALETTES["green"]
        for tpl in "ABCDEFGHIJK":
            for s in (BLEND, SPIRAL, GRAIN):
                html = explain.scene(tpl, content(s), pal, explain.length(s))
                self.assertIn('data-composition-id="xs"', html)
                self.assertIn("콩 분말" if s is BLEND else s["stages"][0]["n"], html)
                self.assertIn("청구항 1", html)
                self.assertLess(html.count("\n"), 1200, tpl)  # J takes its lines as a list: a string went in letter by letter

    @unittest.skipUnless(shutil.which("node"), "node")
    def test_the_script_parses(self):
        for s in (BLEND, SPIRAL, GRAIN):
            p = os.path.join(self.tmp.name, "x.js")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(explain_js.js(s["type"]))
            r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    @unittest.skipUnless(shutil.which("node"), "node")
    def test_a_short_last_step_is_seen(self):
        """Its arc is shorter than the round end of the line, which therefore takes its colour (and lies under the arcs)."""
        s = {"type": "spiral", "claim": 1, "stages": [num("발효", 4, 4, u="일"), num("증숙", 1, 1, u="시간")]}
        svg, _, js, _ = explain._spiral_art(s, {"ink": "#000000"}, (0, 0, 880, 850))
        self.assertLess(svg.index('id="xs-head"'), svg.index('id="xs-arc0"'))
        page = """const E = {}; const document = { getElementById: (id) => E[id] = E[id] || { a: {}, setAttribute(k, v) { this.a[k] = v; } } };
""" + explain_js.js("spiral") + "\n".join(js[:2]) + """
draw(P.t0 + 0.5); const first = E["xs-head"].a.fill; draw(P.t0 + P.D); console.log(first, E["xs-head"].a.fill);"""
        r = subprocess.run(["node", "-e", page], capture_output=True, text=True)
        self.assertEqual(r.stdout.split(), list(explain.HUES[:2]), r.stderr)

    def test_the_picture_moves_with_its_labels(self):
        """fit916 moves F's content but not its decorations: the picture stayed behind and the dial's hours lay beside the ring."""
        html = fit916._wrap(explain.scene("F", content(SPIRAL), build.PALETTES["green"], 9), "xs-in", 1.0, 0.0, 75.0)
        runs = html.split('<div class="fit916"')
        self.assertEqual(len(runs), 2)
        for part in ('id="xs-art"', 'id="xs-lap"', 'id="xs-t"'):
            self.assertIn(part, runs[1])

    def test_template_i_keeps_its_masthead(self):
        """With captions I's scenes are scaled, not moved up: this one was moved, and its masthead left the frame."""
        host = '<div id="{0}" data-composition-id="{0}" data-composition-src="compositions/{0}-{1}.html" style="z-index: 1"></div>'
        news = captions.shift_scenes(host.format("i1", "front") + host.format("xs", "explain"), 64, 1920, 1080)
        self.assertEqual((news.count("scale("), news.count("translateY(")), (2, 0))
        other = captions.shift_scenes(host.format("k1", "hook") + host.format("xs", "explain"), 64, 1920, 1080)
        self.assertEqual((other.count("scale("), other.count("translateY(")), (0, 2))

    def test_the_shares_stay_large(self):
        """Three steps with their conditions came out at 14 px in the tall templates."""
        s = {**GRAIN, "stages": [num(n, lo, hi, d="110~120℃ · 1~10분") for n, lo, hi in (("증기 처리", 18, 77), ("숙성", 60, 80), ("증숙", 90, 95))]}
        for tpl in "ABCDEFGHIJK":
            for k in (1, 2, 3):
                html = explain.scene(tpl, content({**s, "stages": s["stages"][:k]}), build.PALETTES["green"], 9)
                sizes = [int(v) for v in re.findall(r'<em style="[^"]*font-size: (-?\d+)px', html)]
                self.assertEqual(len(sizes), k)
                self.assertGreaterEqual(min(sizes), 44, (tpl, k))

    def test_laps(self):
        lap = lambda *st: explain.lap_of({"stages": [num("가", v, v, u=u) for v, u in st]})  # noqa: E731
        self.assertEqual([lap((10, "분"), (40, "분")), lap((9, "시간"), (2, "시간")), lap((24, "시간"), (50, "시간")), lap((20, "일"), (1, "주")), lap((9, "주"))], [1, 12, 24, 168, None])

    def test_names_give_colour_and_form(self):
        self.assertEqual([explain._liquid(num(n, 1, 1)) for n in ("물", "올리고당 시럽", "두유 분말", "콩 분말", "간장")], [True, True, False, False, True])
        cols = []
        for i in range(8):  # never the same colour twice
            cols.append(explain._tint(num("콩 분말", 1, 1), i, cols))
        self.assertEqual(len(set(cols)), 8)

    def test_narration(self):
        self.assertEqual(narration.section_of("xs-explain.html"), "scene")
        slots = [("d4", "d4-results.html", 0, 5), ("xs", "xs-explain.html", 5, 5)]
        self.assertEqual(set(narration.assign(slots, {"proof": "가.", "figures": "나.", "scene": "다."})), {"proof", "scene"})
        self.assertEqual(set(narration.assign(slots[:1], {"proof": "가.", "scene": "다."})), {"proof"})
        self.assertEqual(explain.spoken(content(BLEND)), "콩 분말, 물, 소금을 정해진 비율로 섞습니다.")
        self.assertEqual(explain.spoken(content(SPIRAL)), "가장 오래 걸리는 단계는 건조, 90~95시간입니다.")
        self.assertEqual(explain.spoken(content(GRAIN)), "뜸 뒤에는 익은 전분이 90~95%에 이릅니다.")

    def test_c_keeps_its_own_lengths(self):
        c = content(BLEND)
        self.assertEqual([s[0] for s in build_c.slots(c)[1]][4], "xs")


if __name__ == "__main__":
    unittest.main()
