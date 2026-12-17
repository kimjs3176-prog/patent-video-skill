"""Template J's cast and loop arithmetic (tools/illust.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import illust  # noqa: E402


class CastTest(unittest.TestCase):
    def test_hero_picks_cast(self):
        self.assertEqual(illust.cast({"hero": "animal"}), ("farm", "cow", "farmer"))
        self.assertEqual(illust.cast({"hero": "beer"}), ("brewery", "beer", "researcher"))
        self.assertEqual(illust.cast({"hero": "pot"}), ("home", "plant", "researcher"))
        self.assertEqual(illust.cast({"hero": "cell"}), ("lab", "flask", "researcher"))
        self.assertEqual(illust.cast({"hero": "fish"}), ("sea", "fish", "farmer"))
        self.assertEqual(illust.cast({"hero": "mushroom"})[:2], ("forest", "mushroom"))
        self.assertEqual(illust.cast({"hero": "sensor"})[0], "smartfarm")
        self.assertEqual(illust.cast({"hero": "box"})[:2], ("factory", "box"))
        self.assertEqual(illust.cast({"hero": "zzz", "signature": {"type": "lineage"}})[0], "greenhouse")

    def test_seed_varies_world(self):
        self.assertEqual(illust.seed({"appno": "10-2019-0145266"}), 190145266)
        skies = {illust.world("field", "t", n)[0] for n in range(12)}
        self.assertGreater(len(skies), 3)
        self.assertEqual(illust.world("lab", "t", 5)[0], illust.world("lab", "t", 5)[0])

    def test_override_and_bad_values(self):
        self.assertEqual(illust.cast({"hero": "cell", "illust": {"world": "farm", "subject": "cow"}}), ("farm", "cow", "researcher"))
        self.assertEqual(illust.cast({"hero": "cell", "illust": {"world": "moon"}}), ("lab", "flask", "researcher"))

    def test_loops_end_at_rest(self):
        for d in (0.5, 1.0, 3.3, 6.5, 13.0):
            for per in (0.55, 0.9, 1.3):
                self.assertEqual(illust.rep(d, per) % 2, 1)
        self.assertEqual(illust.loop("#x", "rotation: 4", "0 0", 1.0, 0, 1.5), "")

    def test_every_cast_draws(self):
        pal = ("#ffd36e", "#ff9f43", "#ff6b6b")
        for w in illust.WORLDS:
            svg, amb = illust.world(w, "t", 3)
            self.assertIn("<rect", svg)
            for j in amb(0, 6):  # every ambient tween targets something drawn
                self.assertTrue(j.startswith("    tl."))
                self.assertIn('id="' + j.split('"#')[1].split('"')[0] + '"', svg + illust.FG["t"])
        for s in illust.SUBJECTS:
            svg, rig, _ = illust.subject(s, "t", pal, 900, 900, 400)
            self.assertTrue(rig(0, 6))
        for p in illust.PEOPLE:
            svg, act = illust.person(p, "t", pal, 400, 900)
            self.assertTrue(act.wave(1) and act.idle(0, 6))


class DeltaTest(unittest.TestCase):
    def test_delta_text(self):
        """Never computed from the bars (no '−38%', '2.7배' the specification does not state): the content's own delta,
        or '동일' when both bars print the same value."""
        from visuals import delta_text
        self.assertEqual(delta_text({"bars": [{"v": 23.6, "t": "23.6"}, {"v": 14.6, "t": "14.6", "hi": True}]}), "")
        self.assertEqual(delta_text({"bars": [{"v": 1}, {"v": 50, "hi": True}]}), "")
        self.assertEqual(delta_text({"bars": [{"v": 5.4, "t": "5.4%"}, {"v": 5.4, "t": "5.4%", "hi": True}]}), "동일")
        self.assertEqual(delta_text({"delta": "50% 감소", "bars": [{"v": 2}, {"v": 1, "hi": True}]}), "50% 감소")
        self.assertEqual(delta_text({"bars": [{"v": 5, "hi": True}]}), "")
        self.assertEqual(delta_text({}), "")


if __name__ == "__main__":
    unittest.main()
