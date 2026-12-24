"""The two optional scenes: the blueprint look of the anatomy scene and the highlighted claim (optscenes.py)."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import build  # noqa: E402
import build_def  # noqa: E402
import build_ghi  # noqa: E402  (adds G, H and I to TEMPLATES)
import narration  # noqa: E402
import optscenes  # noqa: E402

CLAIM = ("1. 풍력발전기(1)로 접근하는 생물이 기피하는 음파를 발생시키는 장치(10)에 있어서, 음파발생기(12)는 3개로 나뉘어 "
         "일정한 간격을 두고 설치되는 것을 특징으로 하는 음향회피장치.")


def quote(**kw):
    q = {"claim": 1, "text": "…생물이 기피하는 음파를 발생시키는 장치에 있어서,… 일정한 간격을 두고 설치되는 것을 특징으로 하는…",
         "marks": [{"t": "기피하는 음파를 발생시키는", "n": "싫어하는 소리를 냅니다", "s": "꺼리는 음파"},
                   {"t": "일정한 간격을 두고", "n": "고르게 늘어섭니다"}]}
    q.update(kw)
    return {"appno": "1020220000001", "regno": "10-0000001", "title": "음향회피장치", "name": "A |B", "proof": {"kind": "stats", "items": []}, "quote": q}


class QuoteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = os.path.join(self.tmp.name, "data", "patents", "1020220000001")
        os.makedirs(self.d)
        self.write("biblio.json", json.dumps({"claims": [CLAIM, "2. 삭제"]}, ensure_ascii=False))

    def write(self, name, text):
        with open(os.path.join(self.d, name), "w", encoding="utf-8") as fh:
            fh.write(text)

    def check(self, c, tpl="I"):
        return optscenes.problems(c, tpl, self.tmp.name)

    def test_the_claims_own_words(self):
        self.assertEqual(self.check(quote()), ([], []))
        errs, _ = self.check(quote(text="…생물이 싫어하고 기피하는 음파를 발생시키는 장치… 일정한 간격을 두고 설치되는…"))
        self.assertIn("quote.text가 청구항 1과 다름", errs[0])
        # the stretches keep the claim's order
        errs, _ = self.check(quote(text="…일정한 간격을 두고 설치되는… 기피하는 음파를 발생시키는…",
                                   marks=[{"t": "일정한 간격을 두고", "n": "고르게"}, {"t": "기피하는 음파를", "n": "싫은 소리"}]))
        self.assertTrue(any("다름" in e for e in errs))
        self.assertTrue(self.check(quote(claim=2))[0])  # a claim that was struck out

    def test_marks(self):
        self.assertTrue(any("그대로" in e for e in self.check(quote(marks=[{"t": "없는 말", "n": "가"}, {"t": "일정한 간격을 두고", "n": "나"}]))[0]))
        self.assertTrue(self.check(quote(marks=[{"t": "일정한 간격을 두고", "n": "나"}]))[0])
        errs, warn = self.check(quote(marks=[{"t": "기피하는 음파를 발생시키는", "n": "5가지 소리"}, {"t": "일정한 간격을 두고", "n": "항상 고르게"}]))
        self.assertIn("청구항에 없는 수(5)", errs[0])
        self.assertTrue(any("항상" in w for w in warn))

    def test_misshapen(self):
        for q in ("x", [], {}, {"claim": True, "text": "a", "marks": [1, 2]}, {"claim": 1, "text": 3, "marks": None}, {"claim": 1, "text": "a", "marks": [{}, {}]}):
            c = quote()
            c["quote"] = q
            self.assertTrue(self.check(c)[0], q)
            self.assertFalse(optscenes.quote_on(c), q)

    def test_gazette_text_with_a_page_break(self):
        self.write("biblio.json", json.dumps({"claims": []}))
        self.write("fulltext.txt", CLAIM.replace("간격을", "간\n등록특허 10-0000001\n- 3 -\n격을"))
        self.assertEqual(self.check(quote()), ([], []))
        os.remove(os.path.join(self.d, "fulltext.txt"))
        self.assertTrue(self.check(quote())[1])  # nothing to compare with: said, not blocked

    def test_where_it_goes(self):
        self.assertTrue(self.check(quote(), "A")[1])  # A without the claim flow has no such scene
        c = quote()
        c["signature"] = {"type": "claim"}
        self.assertEqual(self.check(c, "A"), ([], []))

    def test_slots_of_i(self):
        plain = build_ghi.build_def.TEMPLATES["I"]
        self.assertEqual(build_def.plan_for("I", {}), plain)
        c = quote()
        _, _, total, slots, scenes, _ = build_def.plan_for("I", c)
        self.assertEqual([s[1] for s in slots], ["iq-quote" if s[1] == "if-figures" else s[1] for s in plain[3]])
        self.assertTrue(all(abs(a[2] + a[3] - 0.5 - b[2]) < 0.01 for a, b in zip(slots[1:], slots[2:])))
        self.assertAlmostEqual(slots[-1][2] + slots[-1][3], total)
        c["quote"]["marks"].append({"t": "설치되는", "n": "놓입니다"})
        self.assertLessEqual(build_def.plan_for("I", c)[2], 60)
        self.assertEqual(build_def.plan_for("H", c), build_def.TEMPLATES["H"])

    def test_page(self):
        c = quote()
        _, html, js = optscenes.quote_core("iq", c, 8.1, 120, 262)
        self.assertEqual(html.count('class="q-h"'), 2)
        self.assertLess(html.index('id="iq-h0"'), html.index('id="iq-k0"'))
        shown = re.sub(r"<b class=\"q-k\".*?</b>|<h6>.*?</h6>", "", html.split("</p>")[0])
        self.assertEqual(re.sub(r"<[^>]+>|\u2060", "", shown), c["quote"]["text"])  # nothing lost between the marks
        self.assertEqual(sum("backgroundSize" in x for x in js), 2)

    def test_line(self):
        self.assertEqual(narration.quote_line(quote()), "청구항 1, 쉬운 말로 풀면 이렇습니다. 싫어하는 소리를 냅니다. 고르게 늘어섭니다.")
        c = quote(marks=[{"t": "기피하는 음파를", "n": "싫어하는 소리"}, {"t": "일정한 간격을 두고", "n": "고른 배치"}])
        self.assertEqual(narration.quote_line(c), "청구항 1의 핵심은 싫어하는 소리, 고른 배치입니다.")
        slots = [("i3", "i3-chart.html", 0, 5), ("iq", "iq-quote.html", 5, 5)]
        self.assertEqual(set(narration.assign(slots, {"proof": "가.", "figures": "나.", "quote": "다."})), {"proof", "quote"})
        self.assertNotIn("quote", narration.assign([("i3", "i3-chart.html", 0, 5)], {"proof": "가.", "quote": "다."}))


class BlueprintTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = os.path.join(self.tmp.name, "data", "patents", "1020220000002")
        os.makedirs(d)
        for name, vf in (("fig-p1-IM1.png", "color=white:s=900x600,drawbox=x=200:y=150:w=500:h=300:color=black:t=4,format=gray"),
                         ("fig-p2-IM2.png", "color=gray:s=900x600,format=gray")):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", vf, "-frames:v", "1", os.path.join(d, name)], check=True)
        p = mock.patch.object(optscenes, "ROOT", self.tmp.name)
        p.start()
        self.addCleanup(p.stop)

    def content(self, fig="fig-p1-IM1.png", **kw):
        pr = {"kind": "anatomy", "look": "blueprint", "figure": fig, "figcap": "도 3 측단면도", "title": "장치 |구성",
              "parts": [{"n": "가", "d": "나", "ref": 10, "x": 0.3, "y": 0.3}, {"n": "다", "d": "라", "x": 0.7, "y": 0.7}, {"n": "마", "d": "바"}]}
        pr.update(kw)
        return {"appno": "1020220000002", "regno": "10-0000002", "title": "시험 <장치>", "proof": pr}

    def test_when(self):
        self.assertTrue(optscenes.blueprint_on(self.content()))
        self.assertFalse(optscenes.blueprint_on(self.content(look=None)))
        for c, why in ((self.content("fig-p2-IM2.png"), "선으로"), (self.content(parts=[{"n": "가", "x": 0.1, "y": 0.1}]), "2개 이상"),
                       (self.content(kind="stats"), "anatomy"), (self.content("fig-p9-IM9.png"), "선으로")):
            self.assertFalse(optscenes.blueprint_on(c))
            self.assertIn(why, optscenes.problems(c, "A")[1][0])
        self.assertTrue(optscenes.problems(self.content(look="blue"), "A")[0])
        self.assertTrue(optscenes.problems(self.content(), "F")[1])
        self.assertEqual(optscenes.problems(self.content(), "K"), ([], []))
        self.assertEqual(optscenes.problems(self.content(), "E"), ([], []))

    def test_scene(self):
        c = self.content()
        for enter in (None, build.enter("s4")):
            html = optscenes.blueprint("s4", c, 12.0, enter)
            self.assertIn("FIG. 3 /", html)
            self.assertIn("시험 &lt;장치&gt;", html)
            self.assertEqual(html.count('class="bp-row"'), 3)
            self.assertEqual(html.count('class="bp-dot"'), 2)  # a part without a position is listed, not pointed at
            times = [float(t) for t in re.findall(r", ([\d.]+)\);", html)]
            self.assertLessEqual(max(times), 12.0)
        self.assertIn("polygon", html)

    def test_ink(self):
        out = os.path.join(self.tmp.name, "out")
        os.makedirs(os.path.join(out, "assets", "fig"))
        optscenes.write_ink(self.content(look=None), out)
        self.assertEqual(os.listdir(os.path.join(out, "assets", "fig")), [])
        optscenes.write_ink(self.content(), out)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(out, "assets", "fig", "ink-fig-p1-IM1.png"), "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
                             capture_output=True, check=True).stdout
        alpha = raw[3::4]
        self.assertGreater(max(alpha), 230)  # the ink
        self.assertEqual(sorted(alpha)[len(alpha) // 2], 0)  # the paper is gone

    def test_long_claim_is_held_and_notes_keep_the_margin(self):
        ms = [{"t": "가", "n": "나"}] * 3
        self.assertEqual(optscenes.quote_len({"quote": {"text": "가 나 다", "marks": ms}}), 10.7)
        long = optscenes.quote_len({"quote": {"text": "가 " * 44, "marks": ms}})
        self.assertGreaterEqual(long - 0.5, 0.75 * (0.5 + 0.3 * 50))
        self.assertEqual(optscenes._note_size(["짧은 말", "더 짧게"], 432), 42)
        size = optscenes._note_size(["짧은 말", "밥에 엿기름을 섞어 푹 삭힙니다"], 432)
        self.assertLessEqual(optscenes.fit("밥에 엿기름을 섞어 푹 삭힙니다", size, 432 * 1.8), size)


if __name__ == "__main__":
    unittest.main()
