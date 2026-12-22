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
        self.assertEqual(illust.cast({"hero": "bee", "title": "해충 포획 장치"})[1], "trap")
        self.assertEqual(illust.cast({"hero": "bee", "title": "수분용 화분 매개 기술"})[1], "plant")

    def test_the_product_or_the_crop_the_title_names(self):
        for hero, title, want in (("bowl", "유산균을 이용한 저염 김치의 제조방법", ("kitchen", "kimchi")), ("cookpot", "저염 된장 제조방법", ("kitchen", "jar")),
                                  ("cup", "발효 녹차의 제조방법", ("kitchen", "tea")), ("cup", "배 과즙 음료", ("kitchen", "juice")), ("beer", "쌀맥주 제조방법", ("brewery", "beer")),
                                  ("beer", "막걸리 제조방법", ("brewery", "jar")), ("bread", "쌀빵용 반죽", ("kitchen", "bread")), ("bowl", "굳지 않는 떡", ("kitchen", "tteok")),
                                  ("bowl", "즉석밥 포장 용기", ("kitchen", "bowl")), ("sprout", "딸기 온실 제어 방법", ("greenhouse", "strawberry")), ("sensor", "토마토 양액 공급 장치", ("smartfarm", "tomato")),
                                  ("leaf", "고추 탄저병 저항성 품종", ("greenhouse", "pepper")), ("sprout", "절임배추용 배추 품종", ("greenhouse", "cabbage")),
                                  ("fan", "축사 악취 저감 장치", ("farm", "cow")), ("fan", "돈사 환기 장치", ("farm", "pig")), ("sensor", "상추 재배 장치", ("smartfarm", "plant")),
                                  ("phone", "자동차 정비 앱", ("smartfarm", "plant")), ("flask", "배추 뿌리혹병 진단 방법", ("lab", "flask"))):
            self.assertEqual(illust.cast({"hero": hero, "title": title})[:2], want, title)
        for hero, title, want in (("apple", "포도 비파괴 당도 선별장치", ("field", "grape")), ("apple", "감귤로부터 플라보노이드 성분의 추출방법", ("field", "citrus")), ("apple", "후지 사과의 숙도 판정 방법", ("field", "fruit")),
                                  ("apple", "참외 포장 필름", ("greenhouse", "melon")), ("apple", "딸기 저장 방법", ("greenhouse", "strawberry")), ("apple", "배 저장 방법", ("field", "pear")), ("apple", "배지 조성물", ("field", "fruit")),
                                  ("apple", "과일용 공기세척장치", ("field", "fruit")), ("sprout", "청정수삼 및 인삼 엽 생산방법", ("greenhouse", "ginseng")), ("leaf", "씨감자 생산 방법", ("greenhouse", "potato")),
                                  ("bee", "동애등에 유충을 이용한 유기성 폐기물 처리 장치", ("farm", "larva")), ("bee", "복숭아순나방 유인용 유인제", ("field", "trap")), ("bee", "네눈쑥가지나방 유충 사육용 인공사료", ("farm", "larva")),
                                  ("bee", "봉독을 포함하는 약학 조성물", ("forest", "bee")), ("camera", "과수 해충의 예찰 관리 방법", ("field", "trap")), ("animal", "동물 포획장의 개폐문 개폐장치", ("forest", "boar")),
                                  ("animal", "소 해충 퇴치 장치", ("farm", "cow")), ("sensor", "발정 개시 표시기", ("farm", "cow")), ("sensor", "포도 비파괴 당도 선별장치", ("field", "grape")), ("gear", "양송이버섯 이물질 제거장치", ("forest", "mushroom")), ("seed", "자두 과원 관리기", ("field", "plum"))):
            self.assertEqual(illust.cast({"hero": hero, "title": title})[:2], want, title)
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

    def test_instruments(self):
        for hero, title, want in (("gauge", "휴대용 유채 수분 측정기", ("field", "meter")), ("chip", "우유 항생제 검출키트", ("smartfarm", "meter")),
                                  ("sensor", "포도 비파괴 당도 선별장치", ("field", "grape")), ("flask", "로즈마린산 대량생산 방법", ("lab", "flask")),
                                  ("gauge", "혼합 사료 급이기", ("factory", "machine")), ("flask", "토양 분석기", ("field", "meter"))):
            self.assertEqual(illust.cast({"hero": hero, "title": title})[:2], want, title)

    def test_the_product_itself(self):
        """A snow remover was shown as a potted plant, a waste digester as a box of jars, a skin cream as a potted plant."""
        for hero, title, want in (("snow", "비닐하우스 눈 제거장치", ("winter", "snowtunnel")), ("fan", "비닐하우스 측창 개폐 장치", ("field", "tunnel")), ("recycle", "동애등에 유충을 이용한 유기성 폐기물 처리 장치", ("farm", "larva")),
                                  ("drop", "꽈리 추출물을 함유하는 미백 조성물", ("lab", "cream")), ("capsule", "인지 기능 증진용 조성물", ("lab", "pills")), ("leaf", "잎채소 수경재배 전용비료 조성물", ("field", "sack")),
                                  ("capsule", "육계용 사료 조성물", ("farm", "chicken")), ("capsule", "젖소 유방염 치료용 조성물", ("farm", "dairy")), ("factory", "순환식 유채건조기", ("factory", "machine")),
                                  ("dna", "인삼 품종 판별용 프라이머", ("lab", "dna")), ("dna", "DNA 마커를 이용한 누에 품종의 식별 시스템", ("lab", "dna")), ("flask", "악취 저감 효과를 갖는 바실러스 균주", ("lab", "petri")),
                                  ("sensor", "식중독균 검출용 바이오 센서", ("lab", "petri")), ("shield", "방출조절형 농약 조성물", ("greenhouse", "sprayer")), ("bottle", "주방용 세정제 조성물", ("lab", "sprayer")),
                                  ("truck", "축냉식 컨테이너", ("field", "truck")), ("spray", "솔수염하늘소 방제용 조성물", ("forest", "tree")), ("fish", "해상풍력 발전기용 해양보호생물 음향회피장치", ("sea", "turbine")),
                                  ("meat", "콩 분말을 첨가한 고품질 소시지의 제조방법", ("kitchen", "sausage")), ("meat", "수비드 스테이크의 제조방법", ("kitchen", "meat")), ("meat", "육질 개선용 한우 사료 조성물", ("farm", "cow")), ("camera", "한우 성장 검사 촬영장비의 폴대 원터치 연결 블록", ("farm", "cow")), ("bulb", "잎들깨와 국화의 개화조절용 광질제어장치", ("smartfarm", "flower")), ("box", "농산물 저장용 컨테이너", ("factory", "box")), ("leaf", "온실가스 저감 재배 방법", ("greenhouse", "plant")), ("sprout", "토마토 온실 환경 제어 장치", ("greenhouse", "tomato"))):
            self.assertEqual(illust.cast({"hero": hero, "title": title})[:2], want, title)
        import build_j
        for s in illust.SUBJECTS[-11:]:
            self.assertTrue(s in build_j.HERO_H and s in illust.FOCUS and s in illust.WIDTH, s)

    def test_no_id_is_used_twice(self):
        """The clods of snow took the ids of the clouds, and both moved together."""
        import re
        pal = ("#ffd36e", "#ff9f43", "#ff6b6b")
        ids = lambda s: re.findall(r'\bid="t-([^"]+)"', s)  # noqa: E731
        rest = set()
        for w in illust.WORLDS:
            rest |= set(ids(illust.world(w, "t", 3)[0] + illust.FG["t"]))
        for p in illust.PEOPLE:
            rest |= set(ids(illust.person(p, "t", pal, 400, 900)[0]))
        with open(os.path.join(os.path.dirname(illust.__file__), "build_j.py"), encoding="utf-8") as f:
            stage = {re.sub(r"\{[^}]*\}", "0", x) for x in re.findall(r'id="\{p\}-([^"]+)"', f.read())}
        for s in illust.SUBJECTS:
            own = ids(illust.subject(s, "t", pal, 900, 900, 400)[0])
            self.assertEqual(len(own), len(set(own)), s)
            self.assertEqual(set(own) & (rest | (stage - {"sub"})), set(), s)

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
            js = rig(0, 6)
            self.assertTrue(js)
            for j in js:
                self.assertIn('id="' + j.split('"#')[1].split('"')[0] + '"', svg, s)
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
