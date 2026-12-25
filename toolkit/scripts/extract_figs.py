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


def unwrap(v):
    """(filter, parms, data) of an image after undoing an outer Flate: gazettes of the 2000s deflate their fax images once more."""
    def entries(value):
        # Both the array and its members may be indirect references.
        value = value.get_object() if hasattr(value, "get_object") else value
        values = value if isinstance(value, list) else [value]
        return [x.get_object() if hasattr(x, "get_object") else x for x in values]

    filt = entries(v.get("/Filter"))
    parms = entries(v.get("/DecodeParms"))
    data = v._data
    while len(filt) > 1 and filt[0] == "/FlateDecode":
        data = zlib.decompressobj().decompress(data, MAX_RAW + 1)
        if len(data) > MAX_RAW:
            raise ValueError(f"Flate image larger than {MAX_RAW // 2**20} MB")
        filt, parms = filt[1:], parms[1:]
    if len(filt) != 1:
        return None, {}, data  # unsupported chain: never treat partially decoded bytes as pixels
    return filt[0], parms[0] if parms and isinstance(parms[0], dict) else {}, data


_OPS = re.compile(rb"(?<![\w.])(q|Q)(?![\w.])|((?:[-+]?[\d.]+\s+){6})cm(?!\w)|/([^\s/<>\[\]()]+)\s+Do(?!\w)")


def painted(reader):
    """For each page the image names it paints, or None to take them all. Gazettes around 2000 list every image of the file on every
    page: 11 drawings on 14 pages came out as 154. An image no page paints by name (drawn some other way) is kept everywhere."""
    use = []
    for page in reader.pages:
        try:
            content = page.get_contents()
            use.append({"/" + m[3].decode("latin-1") for m in _OPS.finditer(content.get_data() if content is not None else b"") if m[3]})
        except Exception:  # an unreadable content stream: no telling, so everything
            return [None] * len(reader.pages)
    known = set().union(*use) if use else set()
    return [lambda n, u=u: n in u or n not in known for u in use]


def strips(page, names):
    """Runs of images that stand right under one another at the same width: one drawing the gazette stored in slices."""
    def times(a, b):
        return (a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3],
                a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5])
    at, saved, placed = (1, 0, 0, 1, 0, 0), [], []
    content = page.get_contents()
    for m in _OPS.finditer(content.get_data() if content is not None else b""):
        if m[1] == b"q":
            saved.append(at)
        elif m[1] == b"Q":
            at = saved.pop() if saved else at
        elif m[2]:
            at = times([float(x) for x in m[2].split()], at)
        elif (n := "/" + m[3].decode("latin-1")) in names and not at[1] and not at[2] and at[3] > 0:
            placed.append((n, at[4], at[5], at[0], at[3]))
    runs = []
    for p in placed:
        last = runs[-1][-1] if runs else None
        if last and abs(p[1] - last[1]) < 0.5 and abs(p[3] - last[3]) < 0.5 and abs(p[2] + p[4] - last[2]) < 0.5:
            runs[-1].append(p)
        else:
            runs.append([p])
    return [[p[0] for p in r] for r in runs if len(r) > 1]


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


def drop_blank(outdir):
    """Remove pictures of one flat colour: recent gazettes carry an empty white one on the front page, which could be
    taken for a drawing and hides that the front page has a single real one (see upright)."""
    gone = []
    for f in sorted(os.listdir(outdir)):
        if re.match(r"fig-p\d+-.*\.(?:png|jpg)$", f):
            g = _gray(os.path.join(outdir, f), "")
            if g and max(g) - min(g) <= 3:
                os.remove(os.path.join(outdir, f))
                gone.append(f)
    return gone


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


_DIGITS = {"2": ("7cc60303030604081060c0ff", "3c66c30303060c183060c0ff"), "3": ("7c860606063c0603038386fc", "3c66c303021c1e0303c3673e"), "4": ("060e0e1636264686ff060606", "060e1e16362646c6ff060606"),
           "5": ("fec08080807e0303038386fc", "7e40c0c0dcfe030303c3e67c"), "7": ("ff838206040c081810302060", "ff0302060c08181810303030")}


def _marks(b):
    """The separate small marks of a black-and-white picture: (top, left, bottom, right) boxes with the pixels of each."""
    import numpy as np
    h, w = b.shape
    e = np.diff(np.pad(b.astype(np.int8), ((0, 0), (1, 1))), axis=1)
    ys, xs = np.nonzero(e == 1)
    xe = np.nonzero(e == -1)[1]  # run i is [xs, xe) on row ys
    n = len(ys)
    if not n or n > 600000:
        return
    up = list(range(n))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    row = np.searchsorted(ys, np.arange(h + 1)).tolist()
    s, t = xs.tolist(), xe.tolist()
    for y in range(1, h):
        i, j, i1, j1 = row[y - 1], row[y], row[y], row[y + 1]
        while i < i1 and j < j1:
            if s[i] <= t[j] and s[j] <= t[i]:
                a, c = root(i), root(j)
                if a != c:
                    up[max(a, c)] = min(a, c)
            if t[i] < t[j]:
                i += 1
            else:
                j += 1
    lab = np.array([root(i) for i in range(n)])
    order = np.argsort(lab, kind="stable")
    cut = np.nonzero(np.diff(lab[order]))[0] + 1
    for g in np.split(order, cut):
        y0, y1, x0, x1 = ys[g[0]], ys[g].max() + 1, xs[g].min(), xe[g].max()
        if 9 <= max(y1 - y0, x1 - x0) <= 110 and min(y1 - y0, x1 - x0) >= 5:
            m = np.zeros((y1 - y0, x1 - x0), bool)
            for k in g:
                m[ys[k] - y0, xs[k] - x0:xe[k] - x0] = True
            yield m


def votes(path):
    """How many marks read as a digit when the picture is left as it is, turned clockwise, turned the other way."""
    import numpy as np
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", path], capture_output=True, text=True).stdout.strip().split("x")[:2])
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-frames:v", "1", "-vf", "format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    g = np.frombuffer(raw, np.uint8).reshape(h, w)
    ref = np.array([[int(c) for c in f"{int(x, 16):096b}"] for v in _DIGITS.values() for x in v], float)
    ref = (ref - ref.mean(1, keepdims=True)) / ref.std(1, keepdims=True)
    got = [0, 0, 0]
    for m in _marks(g < 128):
        for r, t in enumerate((m, np.rot90(m, -1), np.rot90(m))):
            a, b = t.shape
            if not 1.25 <= a / b <= 2.3:
                continue
            c = np.pad(t.astype(float).cumsum(0).cumsum(1), ((1, 0), (1, 0)))  # area means on 12 x 8 cells
            yy, xx = np.linspace(0, a, 13), np.linspace(0, b, 9)
            fy, fx = np.floor(yy).astype(int), np.floor(xx).astype(int)
            ny, nx = np.minimum(fy + 1, a), np.minimum(fx + 1, b)
            py, px = (yy - fy)[:, None], (xx - fx)[None]
            i = c[fy][:, fx] * (1 - py) * (1 - px) + c[ny][:, fx] * py * (1 - px) + c[fy][:, nx] * (1 - py) * px + c[ny][:, nx] * py * px
            cell = np.diff(np.diff(i, axis=0), axis=1).ravel()
            if cell.std() < 1e-6:
                continue
            if (ref @ ((cell - cell.mean()) / cell.std())).max() / 96 > 0.72:
                got[r] += 1
    return got


def stand_up(outdir):
    """Turn every drawing whose reference numerals lie on their side. A wide drawing is printed that way on its own page, and
    the front page helps only with the one it repeats; the numerals are in nearly all of them. A copy under another
    name (the front page's) gives the same votes, so both are turned alike."""
    seen, done = {}, []
    for f in sorted(f for f in os.listdir(outdir) if re.match(r"fig-p\d+-.*\.(?:png|jpg)$", f)):
        p = os.path.join(outdir, f)
        if os.path.getsize(p) < 6000:
            continue
        try:
            seen[f] = votes(p)
        except (ValueError, ImportError):  # an unreadable picture, or no numpy: as printed
            continue
    sure = {i for v in seen.values() for i in (1, 2) if v[i] >= 3 and v[i] > 4 * (v[0] + v[3 - i])}
    for f, v in seen.items():
        turn = max((1, 2), key=lambda i: v[i])
        # one or two numerals are enough on a sheet of a gazette that prints others the same way round
        if turn not in sure or not v[turn] or v[turn] <= 4 * (v[0] + v[3 - turn]):
            continue
        p = os.path.join(outdir, f)
        tmp = os.path.join(outdir, "turned." + f.rsplit(".", 1)[1])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-vf", f"transpose={turn}", "-q:v", "2", tmp], check=True)
        os.replace(tmp, p)
        done.append(f)
    return done


def extract(appno, pdf=None, outdir=None):
    pdf = pdf or os.path.join(ROOT, "data", "raw", appno + ".pdf")
    outdir = outdir or os.path.join(ROOT, "data", "patents", appno)
    if not os.path.exists(pdf):
        return []
    os.makedirs(outdir, exist_ok=True)  # the PDF may have been placed by hand, without kipris.py --pdf
    made = []
    reader = pypdf.PdfReader(pdf)
    on_page = painted(reader)
    for i, page in enumerate(reader.pages):
        xo = (page.get("/Resources") or {}).get("/XObject")
        if not xo:
            continue
        here = {}  # image name -> its file, on this page
        for name, ref in xo.get_object().items():
            if on_page[i] and not on_page[i](name):
                continue
            v = ref.get_object()
            w, h = int(v.get("/Width", 0)), int(v.get("/Height", 0))
            bpc = 1 if v.get("/ImageMask") == True else int(v.get("/BitsPerComponent", 8))  # image masks are 1-bit, BPC optional
            if w < 300 or bpc != 1:
                continue
            try:
                filt, p, data = unwrap(v)
            except (zlib.error, ValueError) as e:
                print(appno, name, "failed:", e)
                continue
            decode = [float(x) for x in v.get("/Decode", [0, 1])]
            inverted = (decode[0] == 1) != white_first(v.get("/ColorSpace"))
            png = os.path.join(outdir, f"fig-p{i + 1}-{re.sub(r'[^A-Za-z0-9_-]', '_', name[1:])}.png")
            tmp = png[:-4] + (".tif" if filt == "/CCITTFaxDecode" else ".pbm")
            try:
                if filt == "/CCITTFaxDecode":
                    k = int(p.get("/K", 0))
                    black1 = (p.get("/BlackIs1", False) == True) != inverted  # a pypdf BooleanObject(False) is truthy
                    # Zero dimensions in the fax parameters mean we need the image dimensions.
                    with open(tmp, "wb") as fh:
                        fh.write(tiff_ccitt(data, int(p.get("/Columns") or w), int(p.get("/Rows") or h), k, black1))
                elif filt == "/FlateDecode":
                    z = zlib.decompressobj()
                    raw = z.decompress(data, MAX_RAW + 1)
                    if len(raw) > MAX_RAW:
                        raise ValueError(f"Flate image larger than {MAX_RAW // 2**20} MB")
                    if int(p.get("/Predictor", 1)) >= 10:
                        colors, pbpc = int(p.get("/Colors", 1)), int(p.get("/BitsPerComponent", 8))
                        raw = png_unpredict(raw, (int(p.get("/Columns", 1)) * colors * pbpc + 7) // 8, max(1, colors * pbpc // 8))
                    # PDF 1-bit gray: 0 = black; PBM: 1 = black
                    open(tmp, "wb").write(pbm(raw, w, h, invert=not inverted))
                else:
                    continue
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-vf", "format=gray", png], check=True)
                made.append(os.path.basename(png))
                here[name] = png
            except Exception as e:
                print(appno, name, "failed:", e)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
        for run in strips(page, here):
            whole, parts = here[run[0]], [here[n] for n in run]
            out = whole[:-4] + ".whole.png"
            r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *sum((["-i", f] for f in parts), []), "-filter_complex", f"vstack=inputs={len(parts)}", "-frames:v", "1", out],
                               capture_output=True, text=True)
            if r.returncode:
                print(appno, os.path.basename(whole), "strips not joined:", r.stderr.strip()[:120])
                continue
            for f in parts:
                os.remove(f)
                made.remove(os.path.basename(f))
            os.replace(out, whole)
            made.append(os.path.basename(whole))
    try:
        gone = drop_blank(outdir)
        made = [f for f in made if f not in gone]
        if turned := upright(outdir):
            print(appno, turned, "was printed on its side: turned upright")
        if turned := stand_up(outdir):
            print(appno, ", ".join(turned), "printed on the side: turned upright by the reference numerals")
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
