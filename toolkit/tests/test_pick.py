"""pick.py: the template follows the patent's content; produce.py uses it when no template is given."""
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import pick  # noqa: E402
import produce  # noqa: E402
import validate  # noqa: E402


def content(title, hero="gear", palette="amber", kind="stats", values=("1", "2", "3"), bars=2, **more):
    proof = {"kind": kind}
    if kind == "stats":
        proof["items"] = [{"bars": [{}] * bars}]
    return dict({"title": title, "hero": hero, "palette": palette, "proof": proof,
                 "process": {"steps": [{"big": v} for v in values]}}, **more)


class Pick(unittest.TestCase):
    def test_kind_of_patent_decides(self):
        for want, c in (
                ("A", content("자급 관수형 화분용 응축수 공급장치", "pot", "aqua", "anatomy", ("SENSE", "COOL"))),
                ("A", content("벼 품종 판별용 프라이머 세트 및 이를 이용한 판별 방법", "dna", "violet")),
                ("A", content("돈사용 분뇨 배출 장치", "animal", "rose", "anatomy", ())),
                ("A", content("포도 비파괴 당도 선별장치", "sensor", "violet", values=("1", ""))),
                ("J", content("굳지 않는 떡의 제조방법", "rice")),
                ("H", content("봉독을 포함하는 간경변 치료용 약학 조성물", "bee")),
                ("J", content("비육돈용 사료 조성물", "animal", "rose")),
                ("J", content("표고버섯 배지 및 이를 이용한 생산방법", "mushroom", "green")),
                ("H", content("병풀 추출물을 포함하는 피부 주름 개선용 화장료 조성물", "leaf", "violet")),
                ("H", content("쌀겨 추출물을 함유하는 항비만용 조성물", "rice", "rose")),
                ("H", content("들깨 줄기세포를 이용한 로즈마린산 대량생산 방법", "cell", "violet")),
                ("H", content("누에 유래 실크 단백질을 포함하는 치과용 차폐막", "shield", "rose", values=())),
                ("D", content("감귤 착색 증진 방법", "sun", values=())),
                ("E", content("드론 영상을 이용한 작물 생육 예측 방법", "chip", "blue", values=())),
                ("D", content("토양 염류 제거용 미생물 비료", "sprout", "green", values=())),
                ("G", content("탄화 왕겨 성형체의 제조방법", "factory")),
                ("K", content("축냉식 컨테이너를 이용한 신선 농산물 유통 방법", "truck", "aqua", values=())),
                ("I", content("내한성이 우수한 신품종 유채", "flower", "blue", values=()))):
            with self.subTest(c["title"]):
                self.assertEqual(pick.pick(c)[0], want, pick.scores(c))

    def test_choices_already_made_win(self):
        c = content("굳지 않는 떡의 제조방법", "rice")
        self.assertEqual(pick.pick(dict(c, signature={"type": "journey"}))[0], "A")
        self.assertEqual(pick.pick(dict(c, signature={"type": "journey"}, template="g"))[0], "G")
        self.assertEqual(pick.pick(dict(c, template="S"))[0], "A")
        self.assertEqual(pick.pick(dict(c, template="G"), vertical=True)[0], "C")  # a 16:9 choice does not fit a 9:16 run
        self.assertEqual(pick.pick({"title": "무엇"})[0], "A")

    def test_vertical(self):
        self.assertEqual(pick.pick(content("장치", kind="anatomy"), True)[0], "B")
        self.assertEqual(pick.pick(content("제조방법"), True)[0], "C")
        self.assertEqual(pick.pick(content("방법", values=("MIX", "DRY")), True)[0], "F")

    def test_produce_defaults_to_auto(self):
        with patch.object(produce, "brief", lambda: {}):
            self.assertEqual(produce.options([])["template"], "AUTO")
            self.assertEqual(produce.options(["--template", "g"])["template"], "G")
            with self.assertRaises(SystemExit):
                produce.options(["--template", "G", "--vertical"])
        with patch.object(produce, "brief", lambda: {"templates": ["S"]}):
            self.assertEqual(produce.options([])["template"], "S")
        with patch.object(produce, "brief", lambda: {"format": "9:16"}):
            self.assertIn("--vertical", produce.options([])["flags"])
            self.assertEqual(produce.options(["--template", "G"])["template"], "G")

    def test_each_file_gets_its_own_target(self):
        with tempfile.TemporaryDirectory() as d, patch.multiple(produce, ROOT=d, AUTO=True, VERTICAL=False, NARRATE=False, TEMPLATE="A"):
            for slug, c, tail in (("001-1020100000001", content("굳지 않는 떡", "rice"), "renders_j/001-1020100000001_j.mp4"),
                                  ("002-1020100000002", content("관수 장치", kind="anatomy"), "renders/002-1020100000002.mp4")):
                p = os.path.join(d, slug + ".json")
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(c, f)
                self.assertTrue(produce.use(p))
                self.assertEqual(produce.target(slug).replace(os.sep, "/"), d.replace(os.sep, "/") + "/" + tail)
            with open(p, "w", encoding="utf-8") as f:
                f.write("{")
            produce.use(p)
            self.assertEqual(produce.TEMPLATE, "A")

    def test_validate_refuses_an_unknown_template(self):
        self.assertIn("J", validate.TEMPLATES)
        ex = os.path.join(os.path.dirname(HERE), "..", "plugin", "skills", "patent-tech-video", "references", "examples", "137-1020190145266.json")
        with open(ex, encoding="utf-8") as f:
            c = json.load(f)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, os.path.basename(ex))
            for t, bad in (("Z", True), ("G", False)):
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(dict(c, template=t), f)
                self.assertEqual(any(e.startswith("template") for e in validate.check(p, "G")), bad)


if __name__ == "__main__":
    unittest.main()
