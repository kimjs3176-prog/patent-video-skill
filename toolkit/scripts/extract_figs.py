"""Extract 1-bit patent drawings (CCITT fax / Flate bilevel) from data/raw/<appno>.pdf as PNG.

The PDF fetcher only kept JPEG figures; most mechanical drawings are CCITT G4 or 1-bit Flate.
This wraps them in TIFF / PBM containers and lets ffmpeg decode them, so no extra Python packages.
kipris.py runs this by itself after every download; run it by hand for PDFs fetched with an older version.
Usage: python -I tools/extract_figs.py <appno> [...]   (or --all)
"""
import os
import re
import shutil
import struct
import subprocess
import sys
import zlib

import pypdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_RAW = 64 * 2**20  # a 1-bit A4 page at 600 dpi is ~4 MB; a larger Flate stream is a decompression bomb, not a drawing


def tiff_ccitt(data, w, h, k, black_is_1):
    comp = 4 if k < 0 else 3
    photometric = 1 if black_is_1 else 0  # matches poppler: PDF BlackIs1 false (the default) -> TIFF 0 (WhiteIsZero)
    entries = [(256, 4, 1, w), (257, 4, 1, h), (258, 3, 1, 1), (259, 3, 1, comp), (262, 3, 1, photometric),
               (273, 4, 1, 0), (277, 3, 1, 1), (278, 4, 1, h), (279, 4, 1, len(data))]
    if comp == 3:
        entries.append((292, 4, 1, 1 if k > 0 else 0))  # T4Options bit 0: 2-D coding (Group 3, K > 0)
    entries.sort()
    ifd_off = 8
    data_off = ifd_off + 2 + 12 * len(entries) + 4
    out = bytearray(b"II*\x00" + struct.pack("<I", ifd_off) + struct.pack("<H", len(entries)))
    for tag, typ, cnt, val in entries:
        if tag == 273:
            val = data_off
        out += struct.pack("<HHI", tag, typ, cnt) + (struct.pack("<HH", val, 0) if typ == 3 else struct.pack("<I", val))
    out += struct.pack("<I", 0) + data
    return bytes(out)


def png_unpredict(raw, row, bpp=1):
    """Undo PNG predictors (/Predictor >= 10): every row of `row` bytes is preceded by its filter type."""
    out, prev = bytearray(), bytearray(row)
    for i in range(0, len(raw) - row, row + 1):
        ft, cur = raw[i], bytearray(raw[i + 1:i + 1 + row])
        for x in range(row) if ft else ():
            a = cur[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if ft == 1:
                cur[x] = (cur[x] + a) & 255
            elif ft == 2:
                cur[x] = (cur[x] + b) & 255
            elif ft == 3:
                cur[x] = (cur[x] + (a + b) // 2) & 255
            elif ft == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                cur[x] = (cur[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out += cur
        prev = cur
    return bytes(out)


def pbm(raw, w, h, invert):
    row = (w + 7) // 8
    body = raw[: row * h]
    if invert:
        body = bytes(255 - b for b in body)
    return f"P4\n{w} {h}\n".encode() + body


def white_first(cs):
    """True for a palette that starts with the paper: index 0 white, 1 black. Newer gazettes store every drawing that way,
    and read as plain gray it came out white on black."""
    cs = cs.get_object() if hasattr(cs, "get_object") else cs
    if not isinstance(cs, list) or len(cs) < 4 or cs[0] != "/Indexed":
        return False
    base, table = cs[1].get_object() if hasattr(cs[1], "get_object") else cs[1], cs[3]
    table = table.get_object() if hasattr(table, "get_object") else table
    table = table.get_data() if hasattr(table, "get_data") else getattr(table, "original_bytes", table)
    table = table.encode("latin-1") if isinstance(table, str) else bytes(table)
    n = len(table) // 2 if int(cs[2]) == 1 else 0
    light = sum(table[:n]) > sum(table[n:2 * n])
    return bool(n) and light != (base == "/DeviceCMYK")  # CMYK counts ink, not light


def _gray(path, vf, n=48):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-vf", f"{vf}scale={n}:{n}:flags=area,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    return r.stdout if len(r.stdout) == n * n else b""


def _alike(a, b):
    """Correlation of two small gray pictures, -1..1."""
    if not a or not b:
        return 0
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va, vb = sum((x - ma) ** 2 for x in a), sum((y - mb) ** 2 for y in b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb) ** 0.5 if va and vb else 0


def upright(outdir):
    """A wide drawing is often printed on its side on its own page, while the front page has it upright: turn it the same way.
    The larger, turned file replaces both, so they stay one drawing under two names."""
    figs = sorted(f for f in os.listdir(outdir) if re.match(r"fig-p\d+-.*\.(?:png|jpg)$", f))
    front = [f for f in figs if f.startswith("fig-p1-")]
    if len(front) != 1:
        return None

    def ratio(f):
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                            os.path.join(outdir, f)], capture_output=True, text=True).stdout.strip().split(",")
        return int(r[0]) / int(r[1]) if len(r) >= 2 and r[0].isdigit() and r[1].isdigit() and int(r[1]) else 0
    want, best = ratio(front[0]), (0.6, None, None)
    if not want or abs(want - 1) < 0.1:
        return None
    face = _gray(os.path.join(outdir, front[0]), "")
    for f in figs:
        if f in front or f.rsplit(".", 1)[1] != front[0].rsplit(".", 1)[1] or not (r := ratio(f)):
            continue
        if abs(r / want - 1) < 0.02 and _alike(face, _gray(os.path.join(outdir, f), "")) > 0.9:
            return None  # it is upright on its own page too
        if abs(r * want - 1) < 0.02:
            for turn in (1, 2):
                if (s := _alike(face, _gray(os.path.join(outdir, f), f"transpose={turn},"))) > best[0]:
                    best = (s, f, turn)
    if not best[1]:
        return None
    src, tmp = os.path.join(outdir, best[1]), os.path.join(outdir, "turned." + best[1].rsplit(".", 1)[1])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", f"transpose={best[2]}", "-q:v", "2", tmp], check=True)
    shutil.copyfile(tmp, os.path.join(outdir, front[0]))
    os.replace(tmp, src)
    return best[1]


def extract(appno, pdf=None, outdir=None):
    pdf = pdf or os.path.join(ROOT, "data", "raw", appno + ".pdf")
    outdir = outdir or os.path.join(ROOT, "data", "patents", appno)
    if not os.path.exists(pdf):
        return []
    os.makedirs(outdir, exist_ok=True)  # the PDF may have been placed by hand, without kipris.py --pdf
    made = []
    reader = pypdf.PdfReader(pdf)
    for i, page in enumerate(reader.pages):
        xo = (page.get("/Resources") or {}).get("/XObject")
        if not xo:
            continue
        for name, ref in xo.get_object().items():
            v = ref.get_object()
            w, h = int(v.get("/Width", 0)), int(v.get("/Height", 0))
            bpc = 1 if v.get("/ImageMask") == True else int(v.get("/BitsPerComponent", 8))  # image masks are 1-bit, BPC optional
            if w < 300 or bpc != 1:
                continue
            filt = v.get("/Filter")
            filt = filt[0] if isinstance(filt, list) else filt
            decode = [float(x) for x in v.get("/Decode", [0, 1])]
            inverted = (decode[0] == 1) != white_first(v.get("/ColorSpace"))
            png = os.path.join(outdir, f"fig-p{i + 1}-{re.sub(r'[^A-Za-z0-9_-]', '_', name[1:])}.png")
            tmp = png[:-4] + (".tif" if filt == "/CCITTFaxDecode" else ".pbm")
            try:
                if filt == "/CCITTFaxDecode":
                    p = v.get("/DecodeParms") or {}
                    p = p[0] if isinstance(p, list) else p
                    k = int(p.get("/K", 0))
                    black1 = (p.get("/BlackIs1", False) == True) != inverted  # a pypdf BooleanObject(False) is truthy
                    open(tmp, "wb").write(tiff_ccitt(v._data, int(p.get("/Columns", w)), int(p.get("/Rows", h)), k, black1))
                elif filt == "/FlateDecode":
                    z = zlib.decompressobj()
                    raw = z.decompress(v._data, MAX_RAW + 1)
                    if len(raw) > MAX_RAW:
                        raise ValueError(f"Flate image larger than {MAX_RAW // 2**20} MB")
                    p = v.get("/DecodeParms") or {}
                    p = p[0] if isinstance(p, list) else p
                    if int(p.get("/Predictor", 1)) >= 10:
                        colors, pbpc = int(p.get("/Colors", 1)), int(p.get("/BitsPerComponent", 8))
                        raw = png_unpredict(raw, (int(p.get("/Columns", 1)) * colors * pbpc + 7) // 8, max(1, colors * pbpc // 8))
                    # PDF 1-bit gray: 0 = black; PBM: 1 = black
                    open(tmp, "wb").write(pbm(raw, w, h, invert=not inverted))
                else:
                    continue
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-vf", "format=gray", png], check=True)
                made.append(os.path.basename(png))
            except Exception as e:
                print(appno, name, "failed:", e)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
    try:
        if turned := upright(outdir):
            print(appno, turned, "was printed on its side: turned upright")
    except Exception as e:
        print(appno, "drawings left as printed:", e)
    return made


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--all"]:
        raw = os.path.join(ROOT, "data", "raw")
        args = sorted(f[:-4] for f in (os.listdir(raw) if os.path.isdir(raw) else ()) if f.endswith(".pdf"))
    for a in args:
        figs = extract(re.sub(r"\D", "", a))  # digits only, as kipris.py names data/raw/<appno>.pdf
        if figs:
            print(a, len(figs), "drawings")
