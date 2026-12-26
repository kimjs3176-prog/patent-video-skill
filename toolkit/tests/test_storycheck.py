"""storycheck: figures and strong words against the specification, the caption script against its scenes."""
import copy
import json
import os
import subprocess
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
    def test_runs_as_documented(self):
        """python -I tools/storycheck.py leaves the script's folder out of the path: a content with a drawing's parts stopped it."""
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(HERE, "..", "scripts", "storycheck.py"), os.path.join(EX, "007-1020190166418.json")],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("007-1020190166418", r.stdout)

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

    def test_numbers_are_written_as_digits(self):
        for s, hit in (("최대 팔십사 점 삼 퍼센트까지 억제했습니다.", True), ("상온에서 사십팔 시간 추출합니다.", True), ("경사각이 구십 도일 때 줄었습니다.", True), ("구십오 퍼센트가 모입니다.", True),
                       ("백도 복숭아를 씁니다.", False), ("천연 소재를 이용합니다.", False), ("이 도면은 구조입니다.", False), ("48시간 추출합니다.", False), ("일정한 온도를 유지합니다.", False), ("백 년 가게입니다.", False)):
            self.assertEqual(bool(storycheck._SPELLED.search(s)), hit, s)

    def test_the_same_change_in_other_words(self):
        """The specification's "60~86% 줄여" is not a figure made up for "86% 절감"."""
        n = storycheck._norm
        for claim, src, ok in (("86% 절감", "전기요금을 종래에 비해 60~86% 줄여 생산비를", True), ("92% 절감", "소비전력 절감율은 각각 92%, 83%, 76%이다", True), ("83% 감소", "소비전력 절감율은 각각 92%, 83%, 76%이다", True),
                               ("86% 증가", "전기요금을 60~86% 줄여", False), ("6% 절감", "전기요금을 60~86% 줄여", False), ("40% 절감", "수분 함량 40%에서 건조", False)):
            self.assertEqual(storycheck._same_change(n(claim), n(src)), ok, claim)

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

    def test_marks_that_overlap(self):
        def at(y):
            c = dict(load("137-1020190145266.json"), proof= {"kind": "anatomy", "figure": "none.png", "parts": [{"n": "카메라", "ref": 13, "x": 0.5, "y": 0.3}, {"n": "케이싱", "ref": 11, "x": 0.52, "y": y}]})
            return [m for _, w, m in storycheck.check(c) if w == "proof.parts"]
        self.assertEqual(len(at(0.33)), 1)
        self.assertEqual(at(0.5), [])

    def test_a_medicine_says_where_it_was_tested(self):
        c = dict(load("137-1020190145266.json"), title="봉독을 포함하는 간경변 치료용 약학 조성물")
        c["proof"] = {"kind": "stats", "items": [{"big": "감소", "l": "간 손상 수치", "s": "저농도 투여군"}]}
        c["narration"] = {"proof": "봉독은 간 손상 수치를 줄였습니다."}
        said = lambda c: [m for _, m in levels(storycheck.check(c), "주의") if "시험 대상" in m]  # noqa: E731
        self.assertTrue(said(c))
        self.assertFalse(said(dict(c, narration={"proof": "동물실험에서 간 손상 수치를 줄였습니다."})))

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
            self.assertEqual(levels(found, "오류"), [])
            for claim in ("25퍼센트 상승", "5% 감소", "5퍼센트 저감"):
                c["narration"]["proof"] = claim
                self.assertTrue(any(claim in m for _, m in levels(storycheck.check(c, root), "오류")), claim)
            self.assertEqual(storycheck.numbers("1,234,567.8과 12,3456"), ["1234567.8", "12", "3456"])


class Rights(unittest.TestCase):
    """The film's patent number is the gazette's, called what it is."""

    def found(self, bib, front, **c):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            d = os.path.join(root, "data", "patents", "1")
            os.makedirs(d)
            with open(os.path.join(d, "biblio.json"), "w", encoding="utf-8") as fh:
                json.dump(bib, fh)
            with open(os.path.join(d, "fulltext.txt"), "w", encoding="utf-8") as fh:
                fh.write(front)
            return [(lv, at) for lv, at, _ in storycheck.rights(dict(c, appno="1"), root)]

    def test_number_and_label(self):
        reg = {"registerNumber": "10-1015999-0000", "openNumber": "10-2009-0109728", "registerStatus": "등록"}
        self.assertEqual(self.found(reg, "", regno="10-1015999", patlabel="등록특허"), [])
        self.assertEqual(self.found(reg, "", regno="10-1015998", patlabel="등록특허"), [("오류", "regno")])
        self.assertEqual(self.found(reg, "", regno="10-1015999", patlabel="공개특허"), [("오류", "patlabel")])
        self.assertEqual(self.found(reg, "", regno="10-2009-0109728", patlabel="공개특허"), [("주의", "regno")])
        self.assertEqual(self.found(reg, "", regno="10-2009-0109728", patlabel="등록특허"), [("오류", "patlabel")])

    def test_front_page_and_refused(self):
        front = "(11) 공개번호   10-2009-0106917\n=====PAGE====="
        self.assertEqual(self.found({}, front, regno="10-2009-0106917", patlabel="공개특허"), [])
        self.assertEqual(self.found({"registerStatus": "거절"}, front, regno="10-2009-0106928", patlabel="공개특허"), [("오류", "regno"), ("확인", "-")])
        self.assertEqual(self.found({}, "", regno="10-1", patlabel="등록특허"), [])


if __name__ == "__main__":
    unittest.main()
