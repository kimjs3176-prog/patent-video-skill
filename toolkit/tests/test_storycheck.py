"""storycheck: figures and strong words against the specification, the caption script against its scenes."""
import copy
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import storycheck  # noqa: E402

EX = os.path.join(HERE, "..", "..", "plugin", "skills", "patent-tech-video", "references", "examples")


def load(name):
    with open(os.path.join(EX, name), encoding="utf-8") as fh:
        return json.load(fh)


def levels(found, level):
    return [(at, msg) for lv, at, msg in found if lv == level]


class StoryTest(unittest.TestCase):
    def root_with(self, c, text):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "data", "patents", c["appno"])
        os.makedirs(p)
        with open(os.path.join(p, "fulltext.txt"), "w", encoding="utf-8") as fh:
            fh.write(text)
        return d

    def test_examples_have_no_errors(self):
        for fn in sorted(os.listdir(EX)):
            self.assertEqual(levels(storycheck.check(load(fn)), "오류"), [], fn)

    def test_numbers_against_specification(self):
        c = load("137-1020190145266.json")
        root = self.root_with(c, "쓴맛 지수 14.6, 대조구 23.6, 탁도 0.024 및 0.030, 알코올 5.4 %, 0.6 내지 1.1 MPa, 1,200 rpm")
        found = storycheck.check(c, root)
        asked = " ".join(msg for _, msg in levels(found, "확인"))
        self.assertNotIn(" 14.6 ", asked)   # stated
        self.assertNotIn(" 0.024 ", asked)
        self.assertIn("15.4", asked)        # shown in the video, absent from this text
        self.assertTrue(storycheck._in("1200", storycheck._norm("1,200 rpm")))
        self.assertFalse(storycheck._in("14.6", "114.65"))

    def test_calculated_claim_and_hype_need_the_specification(self):
        c = load("137-1020190145266.json")
        c["narration"]["proof"] = "쓴맛은 38% 감소했습니다. 획기적인 결과입니다."
        text = "쓴맛 지수 14.6 23.6 0.024 0.030 5.4 15.4"
        errs = levels(storycheck.check(c, self.root_with(c, text)), "오류")
        self.assertTrue(any("38% 감소" in m for _, m in errs))
        self.assertTrue(any("획기적" in m for _, m in errs))
        ok = levels(storycheck.check(c, self.root_with(c, text + " 쓴맛이 38 % 감소하는 획기적 효과")), "오류")
        self.assertEqual(ok, [])
        # without the specification text nothing can be called an error: it is asked about instead
        self.assertEqual(levels(storycheck.check(c), "오류"), [])
        self.assertTrue(any("획기적" in m for _, m in levels(storycheck.check(c), "확인")))

    def test_script_craft(self):
        c = load("137-1020190145266.json")
        c["narration"]["process"] = "팽화, 당화, 가열, 발효, 숙성"
        c["narration"]["apps"] = "여러 곳에 쓰입니다."
        c["narration"]["features"] = c["narration"]["hook"]
        notes = levels(storycheck.check(c), "주의")
        text = " ".join(f"{at} {m}" for at, m in notes)
        self.assertIn("문장으로 끝나지 않음", text)
        self.assertIn("나열식", text)
        self.assertIn("narration.apps 이 장면 화면", text)
        self.assertIn("같은 문장", text)

    def test_storyboard_repeats(self):
        c = load("146-1020210079188.json")
        c2 = copy.deepcopy(c)
        c2["apps"][1]["n"] = c2["apps"][0]["n"]
        for a in c2["apps"][:4]:
            a["claim"] = True
        found = storycheck.check(c2)
        self.assertTrue(any("최대 3개" in m for _, m in levels(found, "오류")))
        self.assertTrue(any(at == "apps[].n" for at, _ in levels(found, "주의")))

    def test_uneven_hand_broken_lines(self):
        c = load("137-1020190145266.json")
        c["apps"][0]["s"] = "쌀 소비를 늘리는 새 원료<br />맥주"
        self.assertTrue(any("줄 길이 불균형" in m for _, m in levels(storycheck.check(c), "주의")))
        c["apps"][0]["s"] = "쌀 소비 확대<br />새 원료 활용"
        self.assertFalse(any("줄 길이 불균형" in m and at.startswith("apps[0]") for at, m in levels(storycheck.check(c), "주의")))

    def test_misshapen_content_does_not_raise(self):
        self.assertTrue(storycheck.check({"appno": "1"}))
        self.assertTrue(storycheck.check({"process": 3, "features": [], "proof": None}))

    def test_chemical_commas_and_korean_percent_claims(self):
        self.assertEqual(storycheck.numbers("2,4-D 처리와 1,2,3단계, 총 1,200원"), ["2", "4", "1", "2", "3", "1200"])
        c = load("137-1020190145266.json")
        c["narration"]["proof"] = "쓴맛이 25퍼센트 감소했습니다."
        with tempfile.TemporaryDirectory() as root:
            d = os.path.join(root, "data", "patents", c["appno"])
            os.makedirs(d)
            with open(os.path.join(d, "fulltext.txt"), "w", encoding="utf-8") as f:
                f.write("쓴맛이 25% 감소하였으며 2,4-D 조건에서 확인하였다.")
            found = storycheck.check(c, root)
            self.assertFalse(any("25퍼센트" in m for _, m in levels(found, "오류")))


if __name__ == "__main__":
    unittest.main()
