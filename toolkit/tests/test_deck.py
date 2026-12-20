"""deck.py: content JSON → html-deck slides (기술이전 설명회 발표자료)."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import deck  # noqa: E402

EX = os.path.join(HERE, "..", "..", "plugin", "skills", "patent-tech-video", "references", "examples")


def load(name):
    return json.load(open(os.path.join(EX, name), encoding="utf-8"))


class Slides(unittest.TestCase):
    def test_stats_patent_makes_the_full_story(self):
        c = load("137-1020190145266.json")
        S = deck.slides_for(c)
        lays = [s["layout"] for s in S]
        self.assertEqual(lays[0], "cover")
        self.assertEqual(lays[-1], "ending")
        for want in ("stats", "steps", "infographic", "cards", "network"):
            self.assertIn(want, lays)
        # numbers are copied as written, never re-formatted
        spec = S[1]["items"]
        self.assertEqual([x["value"] for x in spec], [str(x["v"]) for x in c["chips"][:4]])
        # the caption script becomes the speaker notes
        self.assertEqual(S[0]["notes"], c["narration"]["hook"])

    def test_text_markup(self):
        self.assertEqual(deck.text("액화 공정 없이 |쌀맥주"), "액화 공정 없이\n쌀맥주")
        self.assertEqual(deck.text("a<br />b <i>c</i>"), "a\nb c")
        self.assertEqual(deck.accent_last_line("가 |나"), "가\n==나==")

    def test_same_pair_comparisons_become_one_versus(self):
        S = deck.slides_for(load("137-1020190145266.json"))
        vs = [s for s in S if s.get("type") == "versus"]
        self.assertEqual(len(vs), 1)
        self.assertEqual(vs[0]["left"]["name"], "맥아 100% 맥주")
        self.assertEqual(vs[0]["right"]["name"], "팽화미 30% 쌀맥주")
        self.assertEqual([r["right"] for r in vs[0]["rows"]], [14.6, 0.024, 5.4])  # copied as written
        self.assertNotIn("chart", [s["layout"] for s in S])

    def test_comparison_bars_keep_highlight(self):
        S = deck.slides_for(load("146-1020210079188.json"))
        ch = [s for s in S if s["layout"] == "chart"][0]["chart"]
        self.assertEqual(ch["type"], "hbar")
        self.assertEqual(len(ch["labels"]), len(ch["series"][0]["data"]))
        self.assertIn("highlight", ch)

    def test_anatomy_patent(self):
        S = deck.slides_for(load("007-1020190166418.json"))
        photo = [s for s in S if s["layout"] == "photos"][0]
        self.assertTrue(photo["points"])
        self.assertLessEqual(len(photo["points"]), 5)

    def test_no_empty_fields(self):
        for f in os.listdir(EX):
            for s in deck.slides_for(load(f)):
                for k, v in s.items():
                    self.assertNotIn(v, (None, "", [], {}), f"{f} {s['layout']}.{k}")

    def test_cards_and_steps_stay_in_layout_limits(self):
        for f in os.listdir(EX):
            for s in deck.slides_for(load(f)):
                if s["layout"] == "cards":
                    self.assertLessEqual(len(s["cards"]), 6)
                if s["layout"] == "steps":
                    self.assertTrue(2 <= len(s["items"]) <= 6)
                if s["layout"] == "stats":
                    self.assertLessEqual(len(s["items"]), 4)


if __name__ == "__main__":
    unittest.main()
