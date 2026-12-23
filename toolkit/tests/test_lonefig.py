"""A lone drawing that is not wide gets a plate of its own width, with the key figures beside it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import visuals  # noqa: E402


class LoneFigureTest(unittest.TestCase):
    def test_plate_width(self):
        tall, wide = {"w": 600, "h": 900}, {"w": 1600, "h": 900}
        self.assertEqual(visuals.lone_tall([tall], 584, 16), 400)
        self.assertEqual(visuals.lone_tall([{"w": 100, "h": 900}], 584, 16), 380)  # never narrower than its caption
        self.assertIsNone(visuals.lone_tall([wide], 584, 16))
        self.assertIsNone(visuals.lone_tall([tall, tall], 584, 16))
        self.assertIsNone(visuals.lone_tall([], 584, 16))

    def test_key_facts(self):
        c = {"chips": [{"k": "온도 <A>", "v": "110~120", "u": "℃"}, {"k": "시간", "v": "1~10"}, {"k": "가", "v": "나"}, {"k": "다", "v": "라"}]}
        html, css = visuals.key_facts(c, (100, 300, 900, 560), "#ccc", "#555", "gr")
        self.assertEqual(html.count('class="kf"'), 4)
        self.assertIn("온도 &lt;A&gt;", html)
        self.assertIn("110~120<em>℃</em>", html)
        self.assertIn(".kf {", css)


if __name__ == "__main__":
    unittest.main()
