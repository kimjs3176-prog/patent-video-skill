"""extract_figs.py: line drawings come out black on white and the right way up."""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import extract_figs  # noqa: E402

try:
    import pypdf
    from pypdf.generic import ArrayObject, ByteStringObject, NameObject, NumberObject, StreamObject
except ImportError:
    pypdf = None


def gray(path):
    """(width, height, average brightness) of a picture."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True)
    w, h = map(int, r.stdout.strip().split(",")[:2])
    px = extract_figs._gray(path, "")
    return w, h, sum(px) / len(px)


def drawing(w, h):
    """1-bit rows (1 = ink) of a picture with no symmetry: a thick L and a block in one corner."""
    rows = bytearray()
    for y in range(h):
        bits = [x < w // 12 or y > h - h // 8 or (x > w * 3 // 4 and y < h // 4) for x in range(w)]
        rows += bytes(sum(b << (7 - k) for k, b in enumerate(bits[i:i + 8])) for i in range(0, w, 8))
    return bytes(rows)


def turned(bits, w, h):
    """The same picture printed on its side (a quarter turn)."""
    at = lambda x, y: bits[y * ((w + 7) // 8) + x // 8] >> (7 - x % 8) & 1  # noqa: E731
    rows = bytearray()
    for y in range(w):
        line = [at(w - 1 - y, x) for x in range(h)]
        rows += bytes(sum(b << (7 - k) for k, b in enumerate(line[i:i + 8])) for i in range(0, h, 8))
    return bytes(rows)


@unittest.skipUnless(pypdf, "pypdf not installed")
class Extract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.tmp.name, "out")

    def tearDown(self):
        self.tmp.cleanup()

    def pdf(self, *pages):
        """One image a page: (bits, w, h, palette or None)."""
        w = pypdf.PdfWriter()
        for bits, iw, ih, palette in pages:
            page = w.add_blank_page(600, 800)
            im = StreamObject()
            im.set_data(bits)
            im = im.flate_encode()
            cs = NameObject("/DeviceGray") if palette is None else ArrayObject(
                [NameObject("/Indexed"), NameObject("/DeviceRGB"), NumberObject(1), ByteStringObject(palette)])
            im.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Image"), NameObject("/Width"): NumberObject(iw),
                       NameObject("/Height"): NumberObject(ih), NameObject("/BitsPerComponent"): NumberObject(1), NameObject("/ColorSpace"): cs})
            page[NameObject("/Resources")] = pypdf.generic.DictionaryObject(
                {NameObject("/XObject"): pypdf.generic.DictionaryObject({NameObject("/IM6"): w._add_object(im)})})
        path = os.path.join(self.tmp.name, "a.pdf")
        with open(path, "wb") as f:
            w.write(f)
        return path

    def test_paper_is_white_whatever_the_palette(self):
        """Gazettes whose palette starts with white gave every drawing white on black."""
        ink = drawing(480, 320)
        paper = bytes(255 - b for b in ink)
        for bits, pal in ((ink, b"\xff\xff\xff\x00\x00\x00"), (paper, b"\x00\x00\x00\xff\xff\xff"), (paper, None)):
            made = extract_figs.extract("1", self.pdf((bits, 480, 320, pal)), self.out)
            self.assertEqual(made, ["fig-p1-IM6.png"])
            self.assertGreater(gray(os.path.join(self.out, made[0]))[2], 150, pal)

    def test_a_drawing_printed_on_its_side_is_turned(self):
        pal, face = b"\xff\xff\xff\x00\x00\x00", drawing(480, 320)
        extract_figs.extract("1", self.pdf((face, 480, 320, pal), (turned(drawing(960, 640), 960, 640), 640, 960, pal)), self.out)
        big, front = (os.path.join(self.out, f"fig-p{n}-IM6.png") for n in (2, 1))
        self.assertEqual(gray(big)[:2], (960, 640))
        with open(big, "rb") as a, open(front, "rb") as b:
            self.assertEqual(a.read(), b.read())
        self.assertGreater(extract_figs._alike(extract_figs._gray(big, ""), b"".join(bytes([0 if x < 4 or y > 41 or x > 36 and y < 12 else 255]) for y in range(48) for x in range(48))), 0.8)

    def test_an_upright_drawing_stays(self):
        pal, face = b"\xff\xff\xff\x00\x00\x00", drawing(480, 320)
        extract_figs.extract("1", self.pdf((face, 480, 320, pal), (drawing(960, 640), 960, 640, pal), (turned(face, 480, 320), 320, 480, pal)), self.out)
        self.assertEqual([gray(os.path.join(self.out, f"fig-p{n}-IM6.png"))[:2] for n in (1, 2, 3)], [(480, 320), (960, 640), (320, 480)])


if __name__ == "__main__":
    unittest.main()
