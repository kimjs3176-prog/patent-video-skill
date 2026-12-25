"""extract_figs.py: line drawings come out black on white and the right way up."""
import os
import subprocess
import sys
import tempfile
import unittest
import zlib
from unittest.mock import patch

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

    def test_indirect_filter_chain_and_null_parameters(self):
        w = pypdf.PdfWriter()
        im = StreamObject()
        im.set_data(zlib.compress(b"fax data"))
        params = pypdf.generic.DictionaryObject({NameObject("/K"): NumberObject(-1)})
        filters = ArrayObject([NameObject("/FlateDecode"), w._add_object(NameObject("/CCITTFaxDecode"))])
        im[NameObject("/Filter")] = w._add_object(filters)
        im[NameObject("/DecodeParms")] = w._add_object(ArrayObject([pypdf.generic.NullObject(), w._add_object(params)]))
        self.assertEqual(extract_figs.unwrap(im), ("/CCITTFaxDecode", params, b"fax data"))
        im[NameObject("/Filter")] = ArrayObject([NameObject("/FlateDecode")])
        for value in (pypdf.generic.NullObject(), ArrayObject(), ArrayObject([pypdf.generic.NullObject()])):
            im[NameObject("/DecodeParms")] = value
            self.assertEqual(extract_figs.unwrap(im)[1], {})
        for value in (ArrayObject(), ArrayObject([NameObject("/DCTDecode"), NameObject("/FlateDecode")])):
            im[NameObject("/Filter")] = value
            self.assertIsNone(extract_figs.unwrap(im)[0])

    def test_zero_fax_dimensions_use_the_image_size(self):
        path = self.pdf((drawing(320, 160), 320, 160, None))
        reader = pypdf.PdfReader(path)
        im = reader.pages[0]["/Resources"]["/XObject"]["/IM6"]
        im[NameObject("/Filter")] = NameObject("/CCITTFaxDecode")
        im[NameObject("/DecodeParms")] = pypdf.generic.DictionaryObject({
            NameObject("/Columns"): NumberObject(0), NameObject("/Rows"): NumberObject(0)})
        # Only exercise the image metadata and TIFF header. The fixture does not contain fax pixels.
        with patch.object(pypdf, "PdfReader", return_value=reader), patch.object(subprocess, "run"), \
                patch.object(extract_figs, "tiff_ccitt", wraps=extract_figs.tiff_ccitt) as wrap:
            extract_figs.extract("1", path, self.out)
        self.assertEqual(wrap.call_args.args[1:3], (320, 160))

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

    def test_an_empty_picture_is_dropped(self):
        """Recent gazettes carry an empty white picture on the front page; the sheet printed on its side is still turned."""
        pal, face = b"\xff\xff\xff\x00\x00\x00", drawing(480, 320)
        os.makedirs(self.out, exist_ok=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=white:s=203x42", "-frames:v", "1", os.path.join(self.out, "fig-p1-Im131.jpg")], check=True)
        extract_figs.extract("1", self.pdf((face, 480, 320, pal), (turned(drawing(960, 640), 960, 640), 640, 960, pal)), self.out)
        self.assertEqual(sorted(os.listdir(self.out)), ["fig-p1-IM6.png", "fig-p2-IM6.png"])
        self.assertEqual(gray(os.path.join(self.out, "fig-p2-IM6.png"))[:2], (960, 640))

    def test_an_upright_drawing_stays(self):
        pal, face = b"\xff\xff\xff\x00\x00\x00", drawing(480, 320)
        extract_figs.extract("1", self.pdf((face, 480, 320, pal), (drawing(960, 640), 960, 640, pal), (turned(face, 480, 320), 320, 480, pal)), self.out)
        self.assertEqual([gray(os.path.join(self.out, f"fig-p{n}-IM6.png"))[:2] for n in (1, 2, 3)], [(480, 320), (960, 640), (320, 480)])


    def gazette(self, images, pages):
        """Every page lists all images (as the gazettes around 2000 do) and paints those of its content stream."""
        w = pypdf.PdfWriter()
        xo = pypdf.generic.DictionaryObject()
        for name, (bits, iw, ih) in images.items():
            im = StreamObject()
            im.set_data(bytes(255 - b for b in bits))
            im = im.flate_encode()
            im.update({NameObject("/Subtype"): NameObject("/Image"), NameObject("/Width"): NumberObject(iw), NameObject("/Height"): NumberObject(ih),
                       NameObject("/BitsPerComponent"): NumberObject(1), NameObject("/ColorSpace"): NameObject("/DeviceGray")})
            xo[NameObject("/" + name)] = w._add_object(im)
        for content in pages:
            page = w.add_blank_page(600, 800)
            c = StreamObject()
            c.set_data(content)
            page[NameObject("/Contents")] = w._add_object(c)
            page[NameObject("/Resources")] = pypdf.generic.DictionaryObject({NameObject("/XObject"): xo})
        path = os.path.join(self.tmp.name, "g.pdf")
        with open(path, "wb") as f:
            w.write(f)
        return path

    def test_only_what_the_page_paints(self):
        ink = drawing(480, 320)
        at = b"q 1 0 0 1 100 %d cm 240 0 0 160 0 0 cm /%s Do Q\n"
        pdf = self.gazette({"img1": (ink, 480, 320), "img2": (ink, 480, 320)}, [b"BT (text) Tj ET", at % (500, b"img1"), at % (100, b"img2")])
        self.assertEqual(sorted(extract_figs.extract("1", pdf, self.out)), ["fig-p2-img1.png", "fig-p3-img2.png"])

    def test_slices_are_joined(self):
        ink, row = drawing(480, 320), 60
        cut = lambda y: ink[y * row:(y + 80) * row]  # noqa: E731
        images = {f"IMcox{i}": (cut(80 * i), 480, 80) for i in range(4)} | {"IMcox4": (ink, 480, 320)}
        content = b"".join(b"q\n1 0 0 1 100 %d cm\n240 0 0 40 0 0 cm\n/IMcox%d Do\nQ\n" % (700 - 40 * i, i) for i in range(4)) + b"q 240 0 0 160 100 100 cm /IMcox4 Do Q"
        self.assertEqual(sorted(extract_figs.extract("1", self.gazette(images, [content]), self.out)), ["fig-p1-IMcox0.png", "fig-p1-IMcox4.png"])
        joined, whole = (extract_figs._gray(os.path.join(self.out, f"fig-p1-IMcox{i}.png"), "") for i in (0, 4))
        self.assertEqual(gray(os.path.join(self.out, "fig-p1-IMcox0.png"))[:2], (480, 320))
        self.assertGreater(extract_figs._alike(joined, whole), 0.99)


class StandUpTest(unittest.TestCase):
    """A drawing whose reference numerals lie on their side is turned by them; one that stands stays."""
    def picture(self, path, turn):
        import numpy as np
        g = np.full((600, 900), 255, np.uint8)
        for i, d in enumerate("2345723457"):
            bits = np.array([int(c) for c in f"{int(extract_figs._DIGITS[d][1], 16):096b}"]).reshape(12, 8)
            y, x = 60 + 90 * (i // 5), 80 + 150 * (i % 5)
            g[y:y + 36, x:x + 24][np.kron(bits, np.ones((3, 3))) > 0] = 0
        g[400:408, 100:800] = 0
        g = np.rot90(g, turn)
        with open(path + ".pgm", "wb") as f:
            f.write(b"P5\n%d %d\n255\n" % (g.shape[1], g.shape[0]) + g.tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path + ".pgm", "-compression_level", "0", path], check=True)
        os.remove(path + ".pgm")

    def test_turned_by_the_numerals(self):
        with tempfile.TemporaryDirectory() as d:
            for name, turn in (("fig-p3-IM30.png", 0), ("fig-p4-IM31.png", 1), ("fig-p5-IM32.png", -1)):
                self.picture(os.path.join(d, name), turn)
            size, extract_figs.os.path.getsize = extract_figs.os.path.getsize, lambda p: 9999
            try:
                self.assertEqual(extract_figs.stand_up(d), ["fig-p4-IM31.png", "fig-p5-IM32.png"])
                self.assertEqual(extract_figs.stand_up(d), [])  # a second run changes nothing
            finally:
                extract_figs.os.path.getsize = size
            for name in os.listdir(d):
                self.assertEqual(gray(os.path.join(d, name))[:2], (900, 600), name)


if __name__ == "__main__":
    unittest.main()
