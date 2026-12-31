"""Templates L, M and N: what the words of a content choose, the scenes' plan, and the files a built video carries."""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build_3d  # noqa: E402
import build_def  # noqa: E402
import narration  # noqa: E402
import pick  # noqa: E402
import produce  # noqa: E402
import validate  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "..", "..", "plugin", "skills", "patent-tech-video", "references", "examples")
EXAMPLE = os.path.join(EXAMPLES, "137-1020190145266.json")
VENDOR = os.path.join(HERE, "..", "assets", "vendor")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def content(**more):
    with open(EXAMPLE, encoding="utf-8") as f:
        return dict(json.load(f), **more)


def anatomy(n=4):
    return dict(kind="anatomy", title="구성", figure="fig.png", parts=[dict(n=f"부품{i}", d="설명", ref=str(10 * i), x=0.2 * i, y=0.3) for i in range(1, n + 1)])


class Words(unittest.TestCase):
    def test_parts_zones_and_sites_follow_the_words(self):
        for text, kind in (("모터 구동", "motor"), ("컨베이어 이송", "conveyor"), ("분무 노즐", "nozzle"), ("이름 없는 것", "box")):
            self.assertEqual(build_3d.kind_of(text, build_3d.KINDS, "box"), kind, text)
        for text, kind in (("활성탄 여과", "carbon"), ("열풍 건조", "heat"), ("그냥 지나감", "open")):
            self.assertEqual(build_3d.kind_of(text, build_3d.ZONES, "open"), kind, text)
        for title, site in (("비닐하우스 눈 제거장치", "greenhouse"), ("젖소 사료 급이기", "barn"), ("이름 모를 조성물", "plant")):
            self.assertEqual(build_3d.site_of(dict(title=title)), site, title)

    def test_every_chosen_kind_is_drawn(self):
        """A kind the tables can choose that s3d.js has no drawing for would leave a hole in the model."""
        js = read(os.path.join(VENDOR, "s3d.js"))
        for table, name in ((build_3d.KINDS, "KIT"), (build_3d.ZONES, "ZONE"), (build_3d.SITES, "SITES")):
            body = js[js.index(f"const {name} = "):]
            for k, _ in table:
                self.assertRegex(body, rf"\b{k}\b\s*[:(]", f"{name}.{k}")

    def test_snow_words_only(self):
        self.assertTrue(build_3d.WINTER.search("지붕의 눈 제거"))
        self.assertFalse(build_3d.WINTER.search("눈금 표시"))  # 눈금 is a scale mark, not snow

    def test_model_of_l(self):
        self.assertEqual(build_3d.units(content())[0], "line")
        lay, us = build_3d.units(content(proof=anatomy()))
        self.assertEqual((lay, len(us)), ("figure", 4))
        self.assertEqual(build_3d.units(content(proof=anatomy(2)))[0], "line")  # two parts are not a machine
        self.assertLessEqual(len(build_3d.units(content(proof=anatomy(9)))[1]), 6)


class Plan(unittest.TestCase):
    def test_sixty_seconds_and_sections(self):
        for t in "LMN":
            w, h, total, slots, scenes, _ = build_def.plan_for(t, content())
            self.assertEqual((w, h, total), (1920, 1080, 60.0))
            self.assertEqual({s[1] for s in slots}, set(scenes))
            self.assertAlmostEqual(max(s[2] + s[3] for s in slots), 60.0)
            for _, name, _, _ in slots:  # every scene has a narration section
                self.assertIsNotNone(narration.section_of(name + ".html"), name)

    def test_l_names_the_parts_where_the_drawing_has_them(self):
        names = [s[1] for s in build_def.plan_for("L", content(proof=anatomy()))[3]]
        self.assertIn("l4-proof", names)
        self.assertNotIn("d4-results", names)
        self.assertIn("d4-results", [s[1] for s in build_def.plan_for("L", content())[3]])

    def test_on_request_only(self):
        for t in "LMN":
            self.assertIn(t, produce.BUILDERS)
            self.assertIn(t, validate.TEMPLATES)
            self.assertIn(t, pick.NAMES)
            self.assertNotIn(t, pick.WIDE + pick.TALL)  # AUTO does not choose a 3D template


class Built(unittest.TestCase):
    def test_scenes_draw_a_model_and_say_what_it_is(self):
        pal = build_def.PALETTES["green"]
        for tpl in "LMN":
            c = content(proof=anatomy()) if tpl == "L" else content()
            _, _, _, slots, scenes, _ = build_def.plan_for(tpl, c)
            for _, name, _, dur in slots:
                if name[0] != tpl.lower():
                    continue  # D's scenes
                html = scenes[name](c, pal, dur)
                self.assertIn(build_3d.NOTE, html, name)  # a concept model is always said to be one
                self.assertRegex(html, r"try \{ S3D\.(exploded|cutaway|diorama)\(tl", name)
                self.assertNotIn("Math.random", html, name)

    def test_scripts_and_data_beside_the_video(self):
        for tpl, data in (("L", []), ("M", ["flow.js"]), ("N", ["props.js"])):
            with tempfile.TemporaryDirectory() as out:
                with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
                    f.write('<head>\n    <script src="assets/vendor/gsap.min.js"></script>\n</head>')
                build_3d.install(out, tpl)
                build_3d.install(out, tpl)  # a second build adds nothing
                index = read(os.path.join(out, "index.html"))
                order = [index.index(x) for x in ("gsap", "three.iife.min.js", "s3d.js")]
                self.assertEqual(order, sorted(order), tpl)  # the stage code needs GSAP and three before it
                for f in ("three.iife.min.js", "s3d.js", *data):
                    self.assertTrue(os.path.exists(os.path.join(out, "assets", "vendor", f)), f"{tpl} {f}")
                    self.assertEqual(index.count(f), 1, f"{tpl} {f}")

    def test_changed_three_is_refused(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "assets", "vendor"))
        for f in ("three.iife.min.js", "s3d.js"):
            with open(os.path.join(d, "assets", "vendor", f), "w") as fh:
                fh.write("// not the file")
        with open(os.path.join(d, "index.html"), "w") as fh:
            fh.write('<script src="assets/vendor/gsap.min.js"></script>')
        with mock.patch.object(build_3d, "ROOT", d), self.assertRaises(SystemExit):
            build_3d.install(d, "L")


class Vendor(unittest.TestCase):
    def test_stage_code_is_valid_and_timeless(self):
        js = os.path.join(VENDOR, "s3d.js")
        src = open(js, encoding="utf-8").read()
        for banned in ("Math.random(", "Date.now", "performance.now", "requestAnimationFrame"):
            self.assertNotIn(banned, src)  # a frame is a function of the timeline's time only
        try:
            r = subprocess.run(["node", "--check", js], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            self.skipTest("node not available")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_baked_data_matches_its_reader(self):
        flow = read(os.path.join(VENDOR, "flow.js"))
        m = re.search(r"n:(\d+),k:(\d+),scale:(\d+),data:\"([A-Za-z0-9+/=]+)\"", flow)
        self.assertTrue(m)
        import base64
        self.assertEqual(len(base64.b64decode(m.group(4))), int(m.group(1)) * int(m.group(2)) * 3 * 2)
        props = read(os.path.join(VENDOR, "props.js"))
        s3d = read(os.path.join(VENDOR, "s3d.js"))
        sites = s3d[s3d.index("const SITES = "):s3d.index("function baked")]
        for name in set(re.findall(r'\["([a-z]+)",', sites)):
            self.assertIn(f'"{name}"', props, name)  # every prop a site places was baked

    def test_sources_are_in_the_repository(self):
        src = os.path.join(HERE, "..", "3d-src")
        self.assertTrue(glob.glob(os.path.join(src, "blender", "props.py")) and glob.glob(os.path.join(src, "cpp", "flow.cpp")))


if __name__ == "__main__":
    unittest.main()
