"""Pronunciation check comparisons, without the recogniser: what counts as heard right and what is reported.

Run from the repository root:  python -I -X utf8 -m unittest discover -s tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))

from pronounce import _compare, _differ, _numbers  # noqa: E402


class Compare(unittest.TestCase):
    def test_numbers_read_either_way(self):
        self.assertEqual(_numbers("기존 일곱 단계 가운데, 90도"), ["7", "90"])
        self.assertEqual(_numbers("오십 배"), ["50"])
        self.assertEqual(_numbers("십 명, 백 배 증가, 천 배 확대, 만 개"), ["10", "100", "1000", "10000"])
        self.assertEqual(_numbers("이 단계"), [])
        self.assertNotIn("310000", _numbers("3만 개"))  # never append the digits of 10000
        self.assertEqual(_compare("백 배 높습니다.", "100배 높습니다.")[1], [])
        self.assertEqual(_numbers("이것만 남습니다"), [])  # particle 만 without counter is not 10000

    def test_same_line(self):
        self.assertEqual(_compare("수율이 50퍼센트 오릅니다.", "수율이 50% 오릅니다")[1], [])

    def test_wrong_number(self):
        self.assertIn("numbers", _compare("생산성이 50배 높아집니다.", "생산성이 5배 높아집니다.")[1][0])

    def test_one_swapped_word_passes_similarity(self):  # why the hinted pass needs an exact match
        self.assertEqual(_compare("액화 공정 없이 완성하는 쌀맥주.", "액화 공정 없이 완성하는 쌀국수.")[1], [])
        self.assertEqual(_differ("액화 공정 없이 완성하는 쌀맥주.", "액화 공정 없이 완성하는 쌀국수."), "'국수' for '맥주'")

    def test_counted_number_written_either_way_is_one_clip(self):  # 세 번 heard as 3번 was reported as a wrong reading
        from pronounce import _digits, _letters
        self.assertEqual(_letters(_digits("세 번 되풀이해 모아 농축합니다.")), _letters(_digits("3번 되풀이해 모아 농축합니다.")))
        self.assertNotEqual(_letters(_digits("세 번 되풀이해 모아 농축합니다.")), _letters(_digits("네 번 되풀이해 모아 농축합니다.")))
        self.assertEqual(_digits("세척한 뒤"), "세척한 뒤")


if __name__ == "__main__":
    unittest.main()
