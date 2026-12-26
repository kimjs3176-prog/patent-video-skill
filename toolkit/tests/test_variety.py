import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build
import build_def
import build_ghi
import build_j
import build_k
import build_sig
import illust
import iso
import narration
import optscenes
import variety

REGISTERED = (build_ghi, build_j, build_k)  # importing them adds G to K to TEMPLATES
HERE = os.path.dirname(os.path.abspath(__file__))


def content():
    with open(os.path.join(HERE, "..", "..", "plugin", "skills", "patent-tech-video", "references", "examples", "146-1020210079188.json"), encoding="utf-8") as fh:
        return json.load(fh)


class VarietyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.object(variety, "_ROOT", self.tmp.name)
        p.start()
        self.addCleanup(p.stop)

    def test_pick(self):
        c = {"appno": "1020200000001"}
        for a in variety.AXES:
            self.assertEqual(variety.pick(c, a), variety.pick(dict(c), a))
        seen = {tuple(variety.pick({"appno": f"10202000000{i:02d}"}, a) for a in variety.AXES) for i in range(30)}
        self.assertEqual(len(seen), 30)  # thirty patents, thirty looks
        self.assertEqual(variety.pick({**c, "look": {"k-base": "tiles"}}, "k-base"), "tiles")

    def test_renew(self):
        c = {"appno": "1020200000001"}
        before = {a: variety.pick(c, a) for a in variety.AXES}
        self.assertEqual(variety.renew(c["appno"]), 1)
        self.assertTrue(all(variety.pick(c, a) != before[a] for a in variety.AXES))
        variety.renew(c["appno"], 0)
        self.assertEqual({a: variety.pick(c, a) for a in variety.AXES}, before)

    def test_problems(self):
        self.assertEqual(variety.problems({}), ([], []))
        self.assertEqual(variety.problems({"look": {"seed": 2, "flow": "points-first"}}), ([], []))
        for bad in ("x", {"seed": -1}, {"seed": True}, {"k-base": "triangle"}, {"colour": "red"}):
            self.assertTrue(variety.problems({"look": bad})[0], bad)

    def test_reorder(self):
        for tpl in "JK":
            _, _, total, slots, _, _ = build_def.TEMPLATES[tpl]
            for how in variety.AXES["flow"]:
                got = variety.reorder(slots, how)
                self.assertEqual(sorted(s[1] for s in got), sorted(s[1] for s in slots))
                self.assertAlmostEqual(got[-1][2] + got[-1][3], total, 2)
                self.assertEqual((got[0][0], got[-1][0]), (slots[0][0], slots[-1][0]))
                for a, b in zip(got, got[1:]):
                    self.assertAlmostEqual(a[2] + a[3] - b[2], slots[0][2] + slots[0][3] - slots[1][2], 2)

    def test_every_form_builds(self):
        """No option leaves a scene without its words, gives two things one id, or moves something that is not there."""
        base = content()
        pal = build.PALETTES["blue"]
        for tpl, axes in (("J", "j-"), ("K", "k-")):
            most = max(len(v) for a, v in variety.AXES.items() if a.startswith(axes))
            for i in range(max(most, 3)):
                look = {a: v[i % len(v)] for a, v in variety.AXES.items()}
                c = {**base, "look": look, "quote": None}
                _, _, _, slots, scenes, _ = build_def.plan_for(tpl, c)
                for _, f, _, du in slots:
                    html = scenes[f](c, pal, du)
                    ids = re.findall(r'\bid="([^"]+)"', html)
                    self.assertEqual(len(ids), len(set(ids)), (f, look, sorted(x for x in ids if ids.count(x) > 1)))
                    for sel in re.findall(r'tl\.\w+\("#([\w-]+)["\s.]', html):
                        self.assertIn(sel, ids, (f, look))
                    self.assertNotIn("nan", html)

    def test_iso_things(self):
        for place in ("field", "lab", "factory", "barn", "greenhouse"):
            things = iso.cast_of(place, "rice", ["leaf", "flask", "box", "drop", "unknown"])
            self.assertTrue(things)

    def test_stage(self):
        c = {"appno": "1"}
        html = build.head("s5", build.PALETTES["blue"]) + '<div id="s5-title"><span class="tm">가</span></div>\n    tl.fromTo("#s5-title .tm", {}, {}, 0);'
        for how in variety.AXES["s-stage"]:
            got = variety.stage({**c, "look": {"s-stage": how, "underline": "none"}}, build.PALETTES["blue"], html)
            self.assertEqual(got == html, how == "black", how)
        got = variety.stage({**c, "look": {"s-stage": "black", "underline": "line"}}, build.PALETTES["blue"], html)
        self.assertEqual(got.count('id="s5-ul"'), 1)
        self.assertIn('tl.fromTo("#s5-ul"', got)

    def test_quote_in_every_template(self):
        c = {**content(), "quote": {"claim": 1, "text": "물을 뿌리고 볕에 말리는 방법", "marks": [{"t": "물을 뿌리고", "n": "적시기"}, {"t": "볕에 말리는", "n": "말리기"}]}}
        for tpl in "IJK":
            _, _, _, slots, scenes, _ = build_def.plan_for(tpl, c)
            sid, f, _, du = next(s for s in slots if s[1].endswith("-quote"))
            self.assertIn("적시기", scenes[f](c, build.PALETTES["blue"], du))
            self.assertFalse(any(s[1].endswith("-figures") for s in slots))
        c["signature"] = {"type": "journey", "stages": []}
        self.assertEqual(optscenes.problems({**c, "appno": "0"}, "A")[0], [])

    def test_signature_takes_extra_scenes(self):
        with open(os.path.join(HERE, "..", "..", "plugin", "skills", "patent-tech-video", "references", "examples", "137-1020190145266.json"), encoding="utf-8") as fh:
            c = {**json.load(fh), "look": {"flow": "figures-last"}}
        plain = [m[0] for m in build_sig.narrative(c)]
        c["scene"] = {"type": "grain", "claim": 0, "source": "실시예 1", "title": "속이 |익습니다", "stages": [{"n": "발효", "lo": 74.85, "hi": 74.85}]}
        slots = build_sig.narrative(c)
        self.assertEqual([m[0] for m in slots if m[0] != "xs"], plain)
        self.assertEqual(len(slots), len(plain) + 1)
        self.assertLessEqual(sum(m[2] - 0.5 for m in slots), 70)
        self.assertTrue(narration.sig_script(c)["explain"])  # the generated line
        c["narration"] = {**(c.get("narration") or {}), "scene": "발효하면 속이 익습니다."}
        self.assertEqual(narration.sig_script(c)["explain"], "발효하면 속이 익습니다.")
        c["look"]["flow"] = "figures-first"
        self.assertEqual(build_sig.narrative(c)[2][0], "xs")

    def test_grain_of_a_dry_field(self):
        for title, want in (("신규한 보리 계통 및 이의 용도", "wheat"), ("잡곡 혼합물", "wheat"), ("새로운 벼 품종", "rice"), ("쌀 유산 발효물", "rice")):
            c = {"appno": "1", "hero": "rice", "title": title}
            self.assertEqual(illust.cast(c)[1], want, title)
        self.assertNotIn("paddy", str(iso.cast_of("field", "wheat", ["rice", "leaf", "rice"])))


class HarvestArt(unittest.TestCase):
    """The harvest step of a signature journey shows the patent's own crop; it used to show red fruit for wheat and mushrooms."""

    def test_kind(self):
        import stage_art
        for text, kind in (("아리흑 원료 흑밀과 신미찰의 교배", "grain"), ("균주 선발 고목의 자실체 일부를 채취", "mushroom"), ("도라지 뿌리", "root"),
                           ("토마토 수확", "fruit"), ("찻잎 채취", "leaf"), ("밀폐 용기", "leaf"), ("쌀 수확", "grain")):
            self.assertEqual(stage_art.picked(text), kind, text)
            self.assertEqual(stage_art._harvest("#aaa", "#bbb", "#cccccc", text).count('class="hf"'), 4)  # the motion moves four things


class ShowStage(unittest.TestCase):
    """The signature's show room: every room and column form builds, ids are unique, and columns are as high as their values say."""

    def test_scenes(self):
        import re
        import build
        import showstage as show
        c, pal = content(), build.PALETTES["green"]
        c["proof"] = {"kind": "stats", "items": [{"big": "50", "u": "%", "l": "가", "bars": [{"l": "전", "v": 25, "t": "25"}, {"l": "후", "v": 50, "t": "50", "hi": True}], "max": 100},
                                                 {"big": "2배", "l": "나", "icon": "leaf"}]}
        for room in variety.AXES["s-room"]:
            for form in variety.AXES["s-column"]:
                c["look"] = {"s-room": room, "s-column": form}
                for scene, d in ((show.s1, 6), (show.s4, 12), (show.s5, 7), (show.s6, 6.5), (show.s7, 6.5)):
                    html = scene(c, pal, d)
                    ids = re.findall(r'\bid="([^"]+)"', html)
                    self.assertEqual(len(ids), len(set(ids)), [x for x in ids if ids.count(x) > 1][:4])
                    self.assertFalse(re.findall(r"\b(?:nan|None)\b", re.sub(r'"none"', "", html))[:3])
                    for sel in set(re.findall(r'fromTo\("#([\w-]+)"', html)):
                        self.assertIn(sel, ids)
        tops = [int(x) for x in re.findall(r'class="s4-val[^>]*top: (\d+)px', show.s4(c, pal, 12))]
        self.assertAlmostEqual(tops[0] - tops[1], 0.25 * 390 + 12, delta=2)  # 12: the larger letters of this technology's value

    def test_room_for_the_caption_lift(self):
        """captions.py moves a scene up: its first line stays in the frame and the floor goes on below."""
        import re
        import build
        import captions
        import showstage as show
        html = show.s7(content(), build.PALETTES["green"], 6.5)
        first = show.s1(content(), build.PALETTES["green"], 6)
        self.assertNotIn("s1-rm", first)  # the opening is the name alone
        lift = captions.BAND["wide"]
        self.assertGreaterEqual(int(re.search(r"#s1-eyebrow {[^}]*top: (\d+)px", first)[1]) - lift, 40)
        self.assertGreaterEqual(show.DEEP, 1080 + lift)
        self.assertIn(f'viewBox="-40 0 2000 {show.DEEP}"', html)

    def test_wide_charts_fall_back(self):
        import showstage as show
        self.assertFalse(show._fits({"bars": [{"l": "가", "v": 1}] * 5}, 0))
        self.assertFalse(show._fits({"bars": [{"l": "가", "v": -1}, {"l": "나", "v": 1}]}, 0))
        self.assertTrue(show._fits({}, 0))


if __name__ == "__main__":
    unittest.main()
