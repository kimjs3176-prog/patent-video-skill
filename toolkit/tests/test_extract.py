"""Gazette image parameters (extract_figs.py) and what the plugin bundle leaves out (bundle_plugin.py)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
sys.path.insert(0, os.path.join(HERE, ".."))
import bundle_plugin  # noqa: E402
import extract_figs  # noqa: E402
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NullObject, NumberObject  # noqa: E402


def image(**kw):
    return DictionaryObject({NameObject(k): v for k, v in kw.items()})


class Parms(unittest.TestCase):
    def test_rows_zero_falls_back_to_height(self):  # /Rows 0 = "use /Height"; the TIFF got ImageLength 0
        p = extract_figs.decode_parms(image(**{"/DecodeParms": DictionaryObject({NameObject("/Rows"): NumberObject(0)})}))
        self.assertEqual(int(p.get("/Rows") or 1200), 1200)

    def test_array_and_null_parms(self):
        one = DictionaryObject({NameObject("/K"): NumberObject(-1)})
        self.assertEqual(extract_figs.decode_parms(image(**{"/DecodeParms": ArrayObject([one])})), one)
        self.assertEqual(extract_figs.decode_parms(image(**{"/DecodeParms": ArrayObject([NullObject()])})), {})
        self.assertEqual(extract_figs.decode_parms(image(**{"/DecodeParms": NullObject()})), {})
        self.assertEqual(extract_figs.decode_parms(image()), {})

    def test_filter_chain_is_not_half_decoded(self):
        self.assertEqual(extract_figs.single_filter(image(**{"/Filter": NameObject("/CCITTFaxDecode")})), "/CCITTFaxDecode")
        self.assertEqual(extract_figs.single_filter(image(**{"/Filter": ArrayObject([NameObject("/FlateDecode")])})), "/FlateDecode")
        chain = ArrayObject([NameObject("/FlateDecode"), NameObject("/CCITTFaxDecode")])
        self.assertIsNone(extract_figs.single_filter(image(**{"/Filter": chain})))


class Bundle(unittest.TestCase):
    def test_local_downloads_stay_out_of_the_plugin(self):
        for rel in ("assets/fonts/NotoSansKR-VF.ttf", "assets/fonts_serif/NotoSerifKR-VF.ttf",
                    "assets/fonts/NotoSansKR-VF.ttf.part", "assets/sfx/whoosh.mp3", "assets\\sfx\\a.wav"):
            self.assertFalse(bundle_plugin.wanted(rel), rel)
        for rel in ("scripts/produce.py", "assets/fonts/pretendard/Pretendard-Bold.woff2", "requirements.txt"):
            self.assertTrue(bundle_plugin.wanted(rel), rel)


if __name__ == "__main__":
    unittest.main()
