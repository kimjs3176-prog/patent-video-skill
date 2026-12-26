import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import build_def  # noqa: E402
import build_j  # noqa: E402,F401
import build_k  # noqa: E402,F401
import build_sig  # noqa: E402
import narration  # noqa: E402
import versus  # noqa: E402

TEXT = "배경기술 종래에는 볏짚을 분쇄하고 유기용매로 전처리한 뒤 당화하였다. 그러나 유[0005] 기용매는 환경오염 문제를 야기\n등록특허 10-0000001\n- 3 -\n=====PAGE=====\n시킬 수 있다. 본 발명은 공융용매로 전처리한다."
PAL = build_def.PALETTES["green"] if hasattr(build_def, "PALETTES") else ("#36c98f", "#2fae7c", "#1c7f9c")


def content(**kw):
    v = {"old": ["볏짚 분쇄", "유기용매 전처리", "당화"], "new": ["볏짚 분쇄", "공융용매 전처리", "당화"], "basis": "유기용매는 환경오염 문제를 야기시킬 수 있다", **kw}
    return {"appno": "1020220000001", "regno": "10-0000001", "title": "당 생산 방법", "name": "당", "hero": "flask", "apps": [{"icon": "flask", "n": "가", "s": "나"}],
            "process": {"steps": [{"n": "볏짚 분쇄", "d": ""}, {"n": "공융용매 전처리", "d": ""}, {"n": "당화", "d": ""}]}, "versus": v}


class VersusTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = os.path.join(self.tmp.name, "data", "patents", "1020220000001")
        os.makedirs(d)
        with open(os.path.join(d, "fulltext.txt"), "w", encoding="utf-8") as fh:
            fh.write(TEXT)
        with open(os.path.join(d, "biblio.json"), "w", encoding="utf-8") as fh:
            json.dump({"claims": ["1. 공융용매"]}, fh)

    def check(self, c, tpl="J"):
        return versus.problems(c, tpl, self.tmp.name)

    def test_the_specifications_own_words(self):
        self.assertEqual(self.check(content()), ([], []))  # over a page break and a paragraph number
        self.assertEqual(self.check(content(basis="유기용매는 … 야기시킬 수 있다"))[0], [])
        self.assertIn("공보 글과 다름", self.check(content(basis="유기용매는 매우 위험하다"))[0][0])
        self.assertTrue(any("없는 말(세척)" in w for w in self.check(content(old=["볏짚 세척", "당화"], new=["당화", "볏짚 분쇄"]))[1]))

    def test_no_trouble_named_or_nothing_dropped_no_scene(self):
        for kw in ({"basis": ""}, {"basis": None}, {"old": ["볏짚 분쇄", "당화"]}, {"old": ["당화"]}, {"old": "당화"}, {"new": [1, 2]}, {"new": ["당화", "당화"]}, {"title": 3}):
            c = content(**kw)
            self.assertTrue(self.check(c)[0], kw)
            self.assertFalse(versus.on(c), kw)
        self.assertTrue(self.check({"versus": []})[0])
        self.assertEqual(self.check({}), ([], []))
        self.assertTrue(self.check(content(basis="유기용매는 " * 20))[0])

    def test_where_it_goes(self):
        self.assertTrue(self.check(content(), "D")[1])
        self.assertTrue(self.check(content(), "A")[1])
        c = content()
        c["signature"] = {"type": "claim"}
        self.assertEqual(self.check(c, "A"), ([], []))
        c["signature"] = {"type": "journey", "removed": "당화"}
        self.assertTrue(self.check(c, "A")[1])  # its own route scene says it
        self.assertTrue(versus.told(c))
        plain = build_def.TEMPLATES["J"]
        for tpl, there in (("J", True), ("K", True), ("D", False)):
            _, _, total, slots, scenes, _ = build_def.plan_for(tpl, content())
            self.assertEqual(versus.FILE in scenes, there)
            self.assertEqual(versus.FILE in [s[1] for s in slots], there)
            self.assertAlmostEqual(slots[-1][2] + slots[-1][3], total)
        self.assertNotIn(versus.FILE, plain[4])

    def test_signature_gets_one_scene_before_the_way_itself(self):
        c = content()
        c["signature"] = {"type": "formula", "components": [{"n": "가"}] * 3, "effects": [{}] * 2}
        ids = [m[0] for m in build_sig.narrative(c)]
        self.assertEqual(ids[:2], ["s1", "vs"])

    def test_scene(self):
        for tpl in "JKA":
            c = content()
            d = versus.length(c)
            html = (versus.SCENES.get(tpl) or versus.scene_a)(c, PAL, d)
            self.assertEqual(html.count('class="vl va"'), 1)  # what is new
            self.assertEqual(set(re.findall(r'class="vs-x(\d)', html)), {"1"})  # what is crossed out
            self.assertTrue(all(float(t) <= d for t in re.findall(r"\}, ([\d.]+)\);", html)), tpl)
            self.assertIn("<b>개선</b>", html)
            self.assertNotIn("line-through", html)  # the usual way is not wrong
            self.assertNotIn("NaN", html)

    def test_a_row_of_gaps_keeps_its_things(self):
        c = content(old=["유기용매 전처리", "환경오염"], new=["볏짚 분쇄", "당화"])
        c["look"] = {"cut": "fall"}
        self.assertNotIn("y: 70, opacity: 0,", versus.scene_j(c, PAL, 9.0))
        c["versus"] = content()["versus"]
        self.assertIn("y: 70, opacity: 0,", versus.scene_j(c, PAL, 9.0))

    def test_things_fit_the_step(self):
        c = content()
        v = c["versus"]
        pics = versus._pictures(c, v["new"], v["old"])
        self.assertEqual((pics["유기용매 전처리"], pics["공융용매 전처리"]), ("flask", "flask"))
        self.assertEqual(versus._pictures(c, ["PCR 증폭"], ["병원균 분리", "인공접종"])["병원균 분리"], "cell")

    def test_line(self):
        self.assertEqual(narration.section_of("compositions/vs-versus.html"), "versus")
        self.assertEqual(versus.spoken(content()), "기존의 유기용매 전처리 단계를 공융용매 전처리로 개선했습니다.")
        self.assertEqual(versus.spoken(content(new=["볏짚 분쇄", "당화"])), "기존의 유기용매 전처리 단계를 줄여 개선했습니다.")


if __name__ == "__main__":
    unittest.main()
