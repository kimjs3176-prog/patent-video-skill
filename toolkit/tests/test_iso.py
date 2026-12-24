"""Template K: the isometric drawing and its scenes."""
import json
import os
import re
import sys
import tempfile
import unittest
import xml.dom.minidom
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build  # noqa: E402
import build_def  # noqa: E402
import build_j  # noqa: E402
import build_k  # noqa: E402
import illust  # noqa: E402
import iso  # noqa: E402
import pick  # noqa: E402
import produce  # noqa: E402
import validate  # noqa: E402

EXAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugin", "skills", "patent-tech-video",
                       "references", "examples", "137-1020190145266.json")
PAL = build.PALETTES["green"]
REGISTERED = (build_j, build_k)  # importing them adds J and K to TEMPLATES


def content(**more):
    return dict(json.load(open(EXAMPLE, encoding="utf-8")), **more)


def scenes(c):
    slots, makers = build_def.TEMPLATES["K"][3:5]
    return {f: makers[f](c, PAL, d) for _, f, _, d in slots}


class Drawing(unittest.TestCase):
    def test_axes(self):
        w = iso.Iso(100, 50, 10)
        self.assertEqual(w.p(0, 0, 0), (100, 50))
        self.assertGreater(w.p(1, 0)[0], 100)  # x to the lower right, y to the lower left, z up
        self.assertLess(w.p(0, 1)[0], 100)
        self.assertAlmostEqual(w.p(1, 0)[1], w.p(0, 1)[1])
        self.assertAlmostEqual(w.p(0, 0, 1)[1], 40)

    def test_every_thing_is_drawn_for_every_world(self):
        worlds = {v[0] for _, v in illust._CAST} | {v[0] for v in illust._BY_TYPE.values()} | {"winter", "forest", "sea"}
        for world in worlds:
            self.assertTrue(world in iso.SETS or world in iso.ALIAS, world)
            for i, kind in enumerate(iso.set_of(world)):
                svg = iso.prop(iso.Iso(0, 0, 40), kind, 0, 0, 0, f"g{i}", PAL)
                xml.dom.minidom.parseString(f"<svg>{svg}</svg>")
                self.assertNotIn("nan", svg)


class Scenes(unittest.TestCase):
    def test_registered_everywhere(self):
        self.assertIn("K", validate.TEMPLATES)
        self.assertIn("K", produce.BUILDERS)
        self.assertIn("K", pick.NAMES)
        self.assertIn("K", pick.WIDE)

    def test_no_two_things_share_an_id(self):  # the back tree and the headline were both k1-b once: the headline fell from the sky
        c = content()
        bare = json.loads(json.dumps(c))
        for it in bare["proof"]["items"]:
            it.pop("bars", None)
        for one in (c, bare):
            for name, page in scenes(one).items():
                ids = re.findall(r'\sid="([^"]+)"', page)
                self.assertEqual(len(ids), len(set(ids)), (name, {x for x in ids if ids.count(x) > 1}))
                for x in set(re.findall(r'(?:url\(|href=")#([\w-]+)', page)):
                    self.assertIn(x, ids, name)
                for x in set(re.findall(r'tl\.\w+\("#([\w-]+)"', page)):
                    self.assertIn(x, ids, name)
                self.assertNotRegex(page, r"\bnan\b|\bNone\b")

    def test_columns_stand_as_high_as_their_values(self):
        c = content()
        it = c["proof"]["items"][0]
        it["bars"], it["max"] = [{"l": "대조", "v": 50, "t": "50"}, {"l": "본 발명", "v": 100, "t": "100", "hi": True}], 200
        page = build_k.k4(c, PAL, 11.8)
        rise = {j: 520 - float(re.search(rf'"#k4-f0-{j}", "#k4-v0-{j}"\], {{ y: 520\.0 }}, {{ y: ([\d.]+)', page)[1]) for j in (0, 1)}
        self.assertAlmostEqual(rise[1] / rise[0], 2, places=2)
        self.assertAlmostEqual(rise[1], 260, delta=1)

    def test_parts_say_what_they_do_where_there_is_room(self):  # 863 showed five names beside an empty half of the board
        def k4(n, d, wh):
            parts = [{"n": "축냉재", "d": d, "ref": 34, "x": 0.4, "y": 0.4}] * n
            c = content(proof={"kind": "anatomy", "title": "축냉기 |구성", "figure": "fig.png", "parts": parts})
            with mock.patch.object(build_k, "_dims", lambda p: wh):
                return build_k.k4(c, PAL, 11).count("축냉재를 식힌다")
        self.assertEqual(k4(6, "축냉재를 식힌다", (500, 600)), 6)
        self.assertEqual(k4(6, "축냉재를 식힌다", (1600, 400)), 6)
        self.assertEqual(k4(6, "축냉재를 식힌다 " + "찬 공기로 빠르게 " * 3, (1600, 400)), 0)  # two lines do not fit in a row beneath a long figure

    def test_button_mushrooms_have_white_caps(self):
        white, brown = (scenes(content(hero="mushroom", title=t))["k1-hook"] for t in ("양송이버섯 이물질 제거장치", "표고버섯 재배 방법"))
        self.assertIn(iso.CROP["button"], white)
        self.assertNotIn("#c98a5a", white)
        self.assertIn("#c98a5a", brown)

    def test_six_steps_fit_beside_the_line(self):
        c = content()
        c["process"]["steps"] = (c["process"]["steps"] * 2)[:6]
        page = build_k.k3(c, PAL, 9.5)
        top = float(re.search(r'class="ls" style="top: ([\d.]+)px', page)[1])
        rows = [float(h) for h in re.findall(r'class="rw" id="k3-r\d" style="height: ([\d.]+)px', page)]
        self.assertEqual(len(rows), 6)
        self.assertLessEqual(top + sum(rows), 1000)

    def test_pictograms_stand_in_for_missing_figures(self):
        with mock.patch.object(build_k, "row_figures", lambda c: []):
            page = build_k.kf(content(), PAL, 6.6)
        self.assertIn('id="kf-ar0"', page)
        self.assertNotIn("<img", page)


class Source(unittest.TestCase):
    def test_parts_scene_names_its_source(self):
        """K and J left the source line out where the result scene shows the drawing and its parts."""
        src = "자료: 등록특허 제10-1002656호 도 1a"
        parts = [{"n": "광검출기", "ref": "20"}, {"n": "컴퓨터", "ref": "30"}]
        for key in "KJ":
            slots, makers = build_def.TEMPLATES[key][3:5]
            f, d = next((x[1], x[3]) for x in slots if x[1].endswith("proof"))
            mod = sys.modules[makers[f].__module__]
            for dims in ((1510, 1232), (1780, 1003)):  # beside the parts, and across the whole board
                c = content(source=src, proof={"kind": "anatomy", "title": "선별장치 |구성", "figure": "a.jpg", "parts": parts})
                with mock.patch.object(mod, "_dims", return_value=dims):
                    self.assertIn(src, makers[f](c, PAL, d).replace("\u2060", ""), (key, dims))
                    self.assertNotIn("-src", makers[f](dict(c, source=""), PAL, d), (key, dims))

    def test_unknown_tile_icon_is_reported(self):
        """A name outside the icon list was drawn as a spark without a word."""
        c = content()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, os.path.basename(EXAMPLE))
            for name, found in (("gauge", False), ("no-such-icon", True)):
                c["features"]["tiles"][0]["icon"] = name
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(c, fh, ensure_ascii=False)
                self.assertEqual("없는 아이콘" in str(validate.check(path)), found, name)

    def test_crate_holds_the_patents_fruit(self):
        w = iso.Iso(0, 0, 50)
        grape = iso.prop(w, "crate", 0, 0, 0, "g", PAL, "grape")
        self.assertNotEqual(grape, iso.prop(w, "crate", 0, 0, 0, "g", PAL))
        self.assertEqual(iso.prop(w, "crate", 0, 0, 0, "g", PAL, "box"), iso.prop(w, "crate", 0, 0, 0, "g", PAL))  # no fruit: the palette


if __name__ == "__main__":
    unittest.main()
