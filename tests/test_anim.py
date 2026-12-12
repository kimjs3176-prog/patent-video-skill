"""Template M (명세서 애니메이션): the `anim` storyboard checker and the scene compiler.

Run from the repository root:  python -I -X utf8 -m unittest discover -s tests
No network, no rendering: animcheck.problems() on the example and on broken copies of it, and build_m on the example's
storyboard and on its auto storyboard (HTML strings only).
"""
import copy
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import animcheck  # noqa: E402
import build_m  # noqa: E402

EXAMPLE = os.path.join(HERE, "..", "references", "examples", "137-1020190145266.json")


def example():
    with open(EXAMPLE, encoding="utf-8") as f:
        return json.load(f)


class AnimCheck(unittest.TestCase):
    def test_example_is_clean(self):
        self.assertEqual(animcheck.problems(example()), [])

    def test_no_block_is_clean(self):
        c = example()
        del c["anim"]
        self.assertEqual(animcheck.problems(c), [])

    def broken(self, edit):
        c = copy.deepcopy(example())
        edit(c["anim"]["steps"])
        return animcheck.problems(c)

    def test_errors(self):
        cases = {
            "unknown actor": lambda s: s[0]["do"].append({"t": 1, "a": "pulse", "id": "nobody"}),
            "fill on a box": lambda s: s[0]["do"].append({"t": 1, "a": "fill", "id": "raw", "level": 0.5}),
            "unknown icon": lambda s: s[5]["actors"][0].update(icon="no-such-icon"),
            "unknown art": lambda s: s[1]["actors"][0].update(art="no-such-art"),
            "off stage": lambda s: s[0]["actors"][0].update(x=2000),
            "late action": lambda s: s[0]["do"].append({"t": s[0]["dur"], "a": "in", "id": "raw"}),
            "say too long": lambda s: s[0].update(say="가" * 200),
            "too long overall": lambda s: [st.update(dur=16) for st in s],
            "small text": lambda s: s[3]["actors"][3].update(size=16),
            "small label": lambda s: s[0]["actors"][0].update(ls=18),
            "bar over max": lambda s: s[4]["actors"][1].update(v=99),
            "duplicate id": lambda s: s[0]["actors"].append(dict(s[0]["actors"][0])),
            "one step": lambda s: s[1:] and s.__delitem__(slice(1, None)),
        }
        for name, edit in cases.items():
            with self.subTest(name):
                self.assertTrue(self.broken(edit), name)

    def test_total(self):
        durs = [st["dur"] for st in example()["anim"]["steps"]]
        self.assertEqual(animcheck.total(durs), 58.5)
        self.assertLessEqual(animcheck.total(durs), animcheck.MAX_TOTAL)


class BuildM(unittest.TestCase):
    def scenes(self, c):
        pal = build_m.PALETTES.get(c.get("palette", "blue"), build_m.PALETTES["blue"])
        steps = build_m.storyboard(c)
        return steps, [build_m.step_scene(c, pal, steps, i, st["dur"]) for i, st in enumerate(steps)]

    def test_slots(self):
        slots, total, steps = build_m.slots_for(example())
        self.assertEqual(len(steps), 6)
        self.assertAlmostEqual(total, 58.5)
        self.assertEqual([f for _, f, _, _ in slots], ["m0-cover"] + [f"m{i}-st{i}" for i in range(1, 7)] + ["m9-outro"])
        self.assertEqual(slots[1][2], 6.0)  # each scene starts 0.5 s before the one before it ends

    def test_authored_scenes(self):
        c = example()
        steps, html = self.scenes(c)
        for st, h in zip(steps, html):
            sid = st["_sid"]
            self.assertIn(f'data-composition-id="{sid}"', h)
            self.assertIn(f'window.__timelines["{sid}"]', h)
            self.assertNotIn("<!--A:", h)  # morph/cross markers are consumed
            self.assertNotIn('id="jj-', h)  # process illustrations get scene-unique ids
            ids = re.findall(r'\sid="([^"]+)"', h)
            self.assertEqual(len(ids), len(set(ids)), f"duplicate ids in {sid}")
        self.assertIn("출처 · 명세서 표 2 (실시예 4)", html[4])

    def test_auto_scenes(self):
        c = example()
        del c["anim"]
        steps, html = self.scenes(c)
        want = ["해결 수단", "실시예", "도면", "발명의 효과", "산업 이용"]  # 도면 only when the gazette figures are on disk
        self.assertEqual([s["g"] for s in steps], [g for g in want if g != "도면" or any(s["g"] == "도면" for s in steps)])
        for st, h in zip(steps, html):
            self.assertIn(f'window.__timelines["{st["_sid"]}"]', h)
            self.assertNotIn("<!--A:", h)


if __name__ == "__main__":
    unittest.main()
