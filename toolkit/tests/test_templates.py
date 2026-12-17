"""Merged templates: E is D in a navy colour theme; S is an alias of A (produce.ALIAS)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build_def  # noqa: E402


class Themes(unittest.TestCase):
    def test_e_is_d_with_another_ground(self):
        d, e = build_def.TEMPLATES["D"], build_def.TEMPLATES["E"]
        self.assertEqual(d[:5], e[:5])  # size, length, slots, scenes
        self.assertNotEqual(d[5], e[5])

    def test_theme_swaps_colours_once(self):
        html = "a #08190f b #5d6862 c rgba(20, 60, 30, 0.10) d #ff9f43"
        self.assertEqual(build_def.themed(html, "D"), html)
        out = build_def.themed(html, "E")
        self.assertEqual(out, "a #0b1326 b #5b6272 c rgba(20, 30, 60, 0.10) d #ff9f43")
        # no navy colour is itself a mint key: a themed page is not changed by a second pass
        self.assertEqual(build_def.themed(out, "E"), out)


if __name__ == "__main__":
    unittest.main()
