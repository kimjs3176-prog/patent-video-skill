"""The gazette's own numbers and titles for the drawing files (figtext), and which drawings a film shows."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import figtext  # noqa: E402
import visuals  # noqa: E402

FRONT = "(54) 선별장치\n대 표 도 - 도4\n등록특허 10-1234567\n- 1 -"
SPEC = """도면의 간단한 설명
도 1은 본 발명의 일 실시예에 따른 선별장치의 개략적인 사시도이다.[0019]
도 2는 선별기의 당도 측정 결과를 보인 그래
프이다.
등록특허 10-1234567
- 2 -
=====PAGE=====
도 3은 액화과정을 포함한 기존의 쌀맥주 제조공정의 흐름도이다.
도 4는 광검출기의 확대사시도이다.
발명을 실시하기 위한 구체적인 내용
도 1은 이하에서 설명하는 그래프이다.
"""


class Names(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.join(self.tmp.name, "data", "patents", "1020200000001")
        os.makedirs(self.dir)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, pages, files):
        with open(os.path.join(self.dir, "fulltext.txt"), "w", encoding="utf-8") as f:
            f.write("\n=====PAGE=====\n".join(pages))
        for name, data in files.items():
            with open(os.path.join(self.dir, name), "wb") as f:
                f.write(data)

    def test_front_page_drawing_finds_its_place(self):
        """IM6 is the front page's name of 도 4: it sorts first on its page but is the last drawing there."""
        self.write([FRONT, SPEC, "도면\n    도면1\n    도면2\n- 4 -", "    도면3\n    도면4\n- 5 -"],
                   {"fig-p1-IM6.jpg": b"d", "fig-p4-IM30.jpg": b"a", "fig-p4-IM31.jpg": b"b", "fig-p5-IM6.jpg": b"d", "fig-p5-IM40.jpg": b"c"})
        got = {f: v["no"] for f, v in figtext.names("1020200000001", self.tmp.name).items()}
        self.assertEqual(got, {"fig-p4-IM30.jpg": "1", "fig-p4-IM31.jpg": "2", "fig-p5-IM40.jpg": "3", "fig-p5-IM6.jpg": "4", "fig-p1-IM6.jpg": "4"})

    def test_no_number_when_a_drawing_is_missing(self):
        self.write([FRONT, SPEC, "    도면1\n    도면2\n"], {"fig-p4-IM30.jpg": b"a"})
        self.assertEqual(figtext.names("1020200000001", self.tmp.name), {})
        self.assertEqual(figtext.caption({"page": 9}, 1), ("도면 2", "명세서 9쪽"))

    def test_descriptions(self):
        d = figtext.descriptions(FRONT + "\n=====PAGE=====\n" + SPEC)
        self.assertEqual(sorted(d), ["1", "2", "3", "4"])
        self.assertIn("사시도", d["1"])
        self.assertIn("그래프", d["2"])
        self.assertEqual([figtext.rank(d[n]) for n in "1234"], [3, 1, 2, 3])


class Titles(unittest.TestCase):
    def test_short_and_true(self):
        for desc, room, want in (
                ("본 발명의 일 실시예에 따른 공기정화용 실내정원 시스템의 개략적인 구성도이다.", 22, "공기정화용 실내정원 시스템 구성도"),
                ("본 발명의 방법에 의해 제조된 떡을 보여주는 사진으로, 3일이 경과된 후에도 굳지 않음을 보여준다.", 22, "떡 사진"),
                ("실험동물의 혈청 중에 포함된 AST(aspartate) 수준을 각각 4주, 6주에 측정한 결과를 나타내는 그래프이다.", 22, "실험동물의 혈청 중에 포함된 AST 수준 그래프"),
                ("광검출기를 이루는 수,발광센서의 설치상태도,", 14, "수,발광센서의 설치상태도"),
                ("본 발명에 의한 포도 비파괴 당도 선별장치의 사시도,", 13, "당도 선별장치의 사시도"),
                ("도 1에서의 공기 유도관을 생략 도시한 평면도이다.", 12, "평면도"),
                ("액화과정을 포함한 기존의 쌀맥즙 및 쌀맥주 제조공정의 흐름도이다.", 12, "기존 제조공정의 흐름도"),
                ("StMyb(C)이다((A) RB: 우측면; (B) V: 벡터)", 22, "StMyb")):
            self.assertEqual(figtext.title(desc, room), want, desc)

    def test_older_wording(self):
        for desc, want in (("본 발명의 제어부를 설명하기 위해 나타낸 블럭 구성도,", "제어부의 블럭 구성도"), ("본 발명을 설명하기 위해 개략적으로 나타낸 시스템 구성도,", "시스템 구성도"),
                           ("본 발명 실시예인 제설수단의 사시도.", "제설수단의 사시도"), ("본 발명에 의해 실시되는 구성부들의 제어 흐름도.", "구성부들의 제어 흐름도"),
                           ("본 발명에 따라 제조된 나노 실크 담체의 입자사진이다.", "나노 실크 담체의 입자사진"), ("도 1의 체온측정 장치를 구체적으로 도시한 분해 사시도이다.", "체온측정 장치 분해 사시도"),
                           ("본 발명에 따른 발전기의 열교환기를 도시한 개략적인 도면이다.", "발전기의 열교환기")):
            self.assertEqual(figtext.title(desc), want, desc)

    def test_one_text_for_several_drawings(self):
        d = figtext.descriptions("도면의 간단한 설명\n도 1은 구성도, 도 2a 및 도 2b는 센서의 배치를 보인 평면도,\n도 3a-3c는 농도 변화를 확인한 결과이다.\n도 4는 제설수단의 평면도로서,\na)는 전진, b)는 후진이다.\n도면\n")
        self.assertEqual(d["1"], "구성도,")
        self.assertTrue(d["2a"] == d["2b"] and "평면도" in d["2a"])
        self.assertTrue(d["3a"] == d["3b"] == d["3c"] and figtext.rank(d["3b"]) == 1)
        self.assertEqual(figtext._of(d, "4b"), "제설수단의 평면도")

    def test_whole_numbers_share_a_text(self):
        d = figtext.descriptions("도면의 간단한 설명\n도 6은 설치예를 도시한 도면이다.도 7 내지 도 9는 잎들깨의 광가역성을 실험하기 위한 시설 및 생육 상황을 도시한 사진 및 그래프이다.\n도 10은 화면 예시도.도 11 및 도 12는 번역 흐름도이다.\n도면\n")
        self.assertEqual([d["6"], d["10"], d["11"]], ["설치예를 도시한 도면이다.", "화면 예시도.", "번역 흐름도이다."])
        self.assertTrue(d["7"] == d["8"] == d["9"] and d["11"] == d["12"])
        self.assertEqual(figtext.title(d["8"]), "시설 및 생육 상황 사진 및 그래프")
        self.assertEqual(figtext.title("본 발명에 따른 곤충트랩의 사시도를 도시하고 있다."), "곤충트랩의 사시도")
        leaf = "본 발명의 미생물 발효 유채박 시료의 시비량에 따른 토마토 엽의 질소 함량을 측정하여 나타낸 그래프이다."
        self.assertEqual(figtext.title(leaf), "시료의 시비량별 질소 함량 그래프")  # not 나타낸 그래프, and of what
        self.assertEqual(figtext.title(leaf, 12), "엽의 질소 함량 그래프")
        self.assertEqual(figtext.title("본 발명에 따른 광질제어장치의 또 다른 실시예를 도시한 도면이다."), "광질제어장치")

    def test_newer_wording(self):
        for desc, want in ((", 본 발명에 따른 유인 모듈의 사시도이다.", "유인 모듈의 사시도"), ("본 발명의 일 구성인 선별부를 나타내는 평면도.", "선별부 평면도"),
                           ("본 발명에 따른 수집형 감자 수확기의 일 실시 예를 나타내는 사시도.", "수집형 감자 수확기 사시도"), ("도 2는 종래의 이음 클램핑을 나타낸 사시도,", "종래의 이음 클램핑 사시도"),
                           ("본 발명에 따른 하나의 실시예로, 접철식 송아지 고정장치를 펼친 형태를 나타낸 것이다.", "접철식 송아지 고정장치를 펼친 형태"),
                           ("본 발명에 사용되는 열탕조의 평면도.", "열탕조의 평면도"), ("도 1의 온실 내부 구조를 상측에서 바라본 평면도이다.", "온실 내부 평면도"), ("본 발명의 실시 예에 의해 완성된 글립톡의 사시도.", "글립톡의 사시도"),
                           ("본 발명에 따른 실시예 3의 수행 과정으로, 나무에 균주를 처리하는 과정의 사진이다.", "나무에 균주를 처리하는 과정의 사진"), ("카네이션이 용기에 수용되는 것을 나타낸 사시도.", "카네이션이 용기에 수용되는 모습 사시도"),
                           ("도 2에서 일부 구성을 발췌하여 확대 도시한 도면,", "일부 구성 확대도"),
                           ("양액 냉각 장치의 동작 방법을 나타낸 순서도이다.", "양액 냉각 장치의 동작 방법 순서도")):
            self.assertEqual(figtext.title(desc), want, desc)
        self.assertEqual(figtext.title("글루텐(gluten) 첨가량에 따른 콩 소시지의 외관을 비교한 것이다.", 14), "글루텐 첨가량별 외관")

    def test_bracketed_numbers(self):
        d = figtext.descriptions("도면의 간단한 설명\n[도 1]은 수경 재배 장치를 도시한 예시도,\n[도 2]는 [도 1]에서의 구성을 결합한 상태의 단면도이다.\n발명을 실시하기 위한 구체적인 내용\n")
        self.assertEqual([figtext.title(d["1"]), figtext.title(d["2"])], ["수경 재배 장치 예시도", "구성을 결합한 상태의 단면도"])

    def test_no_broken_phrase(self):
        for desc in ("판형 냉각부의 면적을 가변되는 실시예를 설명하기 위한 도면이다.", "세포 생존율 감소가 회복됨을 확인한 결과이다."):
            self.assertEqual(figtext.title(desc), "", desc)


class Choice(unittest.TestCase):
    """visuals.pick_figures: the thing itself, then what the results are taken from, then the rest."""
    def test_tiers(self):
        kinds = {"1": 1, "2": 1, "3": 1, "4": 3, "5": 1, "6": 2}
        with tempfile.TemporaryDirectory() as root:
            d = os.path.join(root, "data", "patents", "1")
            os.makedirs(d)
            for n in kinds:
                with open(os.path.join(d, f"fig-p{int(n) + 1}-IM{n}.jpg"), "wb") as f:
                    f.write(n.encode() * 7000)
            named = {f"fig-p{int(n) + 1}-IM{n}.jpg": {"no": n, "desc": "", "rank": r} for n, r in kinds.items()}
            c = {"appno": "1", "proof": {"kind": "stats"}, "source": "자료: 등록특허 제10-1000000호 명세서 (도 2·도 5)"}
            with mock.patch.object(visuals, "ROOT", root), mock.patch.object(visuals, "_dims", lambda p: (800, 600)), \
                    mock.patch.object(visuals, "_paper_crop", lambda p: None), mock.patch.object(figtext, "names", lambda *a: named):
                got = {n: [f["no"] for f in visuals.pick_figures(c, n)] for n in (1, 2, 4, 6)}
        self.assertEqual(got, {1: ["4"], 2: ["4", "6"], 4: ["2", "4", "5", "6"], 6: list("123456")})

    def test_no_block_diagram_for_a_cover(self):
        kinds = {"3": "수분 측정기의 제어블록도", "1": "수분 측정기의 외관 사시도", "2": "수분 측정기의 분해 사시도"}
        with tempfile.TemporaryDirectory() as root:
            d = os.path.join(root, "data", "patents", "1")
            os.makedirs(d)
            named = {f"fig-p{p}-IM{n}.jpg": {"no": n, "desc": kinds[n], "rank": figtext.rank(kinds[n])} for p, n in ((1, "3"), (7, "1"), (8, "2"))}
            for f in named:
                with open(os.path.join(d, f), "wb") as fh:
                    fh.write(f.encode() * 700)
            c = {"appno": "1", "proof": {"kind": "stats"}}
            with mock.patch.object(visuals, "ROOT", root), mock.patch.object(visuals, "_dims", lambda p: (800, 600)), \
                    mock.patch.object(visuals, "_paper_crop", lambda p: None), mock.patch.object(figtext, "names", lambda *a: named):
                self.assertEqual([[f["no"] for f in g] for g in (visuals.pick_figures(c, 1), visuals.pick_figures(c, 2), visuals.pick_figures(c, 3), visuals.lead_first(c))],
                                 [["1"], ["1", "2"], ["3", "1", "2"], ["1", "3", "2"]])


if __name__ == "__main__":
    unittest.main()
