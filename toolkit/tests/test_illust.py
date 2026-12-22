"""Template J's cast and loop arithmetic (tools/illust.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import illust  # noqa: E402


class CastTest(unittest.TestCase):
    def test_field_work_shows_the_machine_or_the_tree_not_always_rice(self):
        for c, want in ((dict(hero="drone", title="무인 비행체를 이용한 방제"), "drone"), (dict(hero="spray", title="드론 방제 장치"), "drone"), (dict(hero="spray", title="벼 병해 방제용 조성물"), "rice"),
                        (dict(hero="tractor", title="트랙터 자율주행"), "tractor"), (dict(hero="water", title="과수원 관수 장치"), "fruit"), (dict(hero="apple", title="사과 저장 방법"), "fruit")):
            self.assertEqual(illust.cast(c)[1], want, c)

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

    def test_species_from_title(self):
        for title, want in (("육계 사료 첨가제", "chicken"), ("양돈 농가용 분뇨 처리 장치", "pig"), ("오리 사육 방법", "duck"), ("흑염소 사료 조성물", "goat"),
                            ("젖소의 유방염 진단 키트", "dairy"), ("한우 및 돼지용 사료", "cow"), ("돼지 및 소용 사료", "pig"), ("경주마의 운동 능력 예측", "horse"),
                            ("반려견용 간식", "dog"), ("고양이 사료", "cat"), ("누에 사육 장치", "silkworm"), ("양봉용 벌통", "bee")):
            self.assertEqual(illust.cast({"hero": "animal", "title": title})[1], want, title)
        # words that only contain a species' name keep the default
        for title in ("오리피스를 갖는 급수기", "한 개의 급이 통", "분말 사료", "산소 공급 장치", "사료 배합기를 고치는 방법", None):
            self.assertEqual(illust.cast({"hero": "animal", "title": title})[1], "cow", title)
        self.assertEqual(illust.cast({"hero": "bee", "title": "해충 포획 장치"})[1], "plant")
        self.assertEqual(illust.cast({"hero": "bowl", "title": "닭 가슴살 가공품"})[1], "bowl")  # food: only a livestock hero asks
        self.assertEqual(illust.cast({"hero": "animal", "title": "육계 사료", "illust": {"subject": "duck"}})[1], "duck")

    def test_animals_fit_their_room(self):
        import build_j
        for a in illust.ANIMALS:
            self.assertIn(a, build_j.HERO_H)
            self.assertIn(a, illust.FOCUS)
            h = illust.fit_height(a, 9999, 400)
            self.assertAlmostEqual(h / illust.SUBJECT_FN[a]("_", ("#000000",) * 3)[2] * illust.WIDTH[a], 400)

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
