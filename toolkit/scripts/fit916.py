"""9:16 layout fit: enlarge each scene's content and centre it in the frame, so a short-form video does not leave the lower
half of the screen empty. Used for template F; B (one tall card) and C (colour fields with a big word at the bottom) lay out
to the full height themselves (they were fitted too until 2026-12).

Each scene is captured at its end twice with `hyperframes snapshot`: as built, and with its text and icons made
transparent. The pixels that differ are exactly the scene's content (text, numbers, icons, figures), whatever the
background does. That box, with a margin for the cards around it, is scaled by up to MAX_SCALE and centred in the part
of the frame the captions leave free; the move is written into the scene file as a fixed transform on a wrapper around the
scene's content (its background stays full frame), so renders stay deterministic. A scene that cannot be measured keeps
its layout. 16:9 projects are left alone.

Usage: called by produce.py after a build; python -I tools/fit916.py videos_b/<slug>/ fits one built project.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from captions import BAND  # noqa: E402
from framecheck import scenes  # noqa: E402

MAX_SCALE = 1.3
MARGIN = 60  # px kept free around the content box
SIDE = 40  # px kept free left and right
EDGE = 40  # px kept between content shown early in a scene and the top of the frame
# two measuring copies: text, icons and pictures gone; and those plus the cards' fills, borders and shadows inside the
# scene's full-frame wrapper (#<scene>-in). The wrapper's own background and the decorations the templates mark
# data-layout-ignore (B's glow blobs, C's ghost words) stay, so what differs is the scene's content. Where a scene paints
# its colour field with a child element (C), hiding fills empties the whole frame: then the text-and-icons box is used.
_SEL = ":not([data-layout-ignore], [data-layout-ignore] *)"
HIDE_TEXT = (f"#root *{_SEL} {{ color: transparent !important; -webkit-text-fill-color: transparent !important; "
             f"text-shadow: none !important; }} #root svg{_SEL}, #root img{_SEL}, #root canvas{_SEL} {{ visibility: hidden !important; }}")
HIDE_FILLS = (f"#root [id$='-in'] *{_SEL} {{ background: transparent !important; border-color: transparent !important; "
              "box-shadow: none !important; outline: none !important; }")
MARK = "fit916"


def _grey(png, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", png, "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return raw


def content_box(a, b, w, h, step=2):
    """(x0, y0, x1, y1) of the pixels that differ between frames a and b (grey bytes, w x h), or None."""
    xs, ys = [], []
    for y in range(0, h, step):
        row = y * w
        for x in range(0, w, step):
            if abs(a[row + x] - b[row + x]) > 6:  # a white card on a near-white page differs by ~10
                xs.append(x)
                ys.append(y)
    if len(xs) < 20:
        return None
    return min(xs), min(ys), max(xs) + step, max(ys) + step


def transform(box, w, h, top, centre_line=False):
    """(scale, tx, ty) that brings box to the middle of [top, h] at up to MAX_SCALE, or None when it would not help.
    centre_line: scale sideways about the frame's centre line instead of centring the box (F, whose titles are centred:
    a centred title over a left-aligned list gives a box left of centre, and centring that box put the title ~170 px right
    of the middle). B and C lay out from the left, and their box is centred as before."""
    x0, y0, x1, y1 = box
    x0, y0, x1, y1 = max(0, x0 - MARGIN), max(0, y0 - MARGIN), min(w, x1 + MARGIN), min(h, y1 + MARGIN)
    bw, bh = x1 - x0, y1 - y0
    if centre_line:
        half = max(w / 2 - x0, x1 - w / 2, 1)
        s = max(1.0, min(MAX_SCALE, (h - top) / bh, (w / 2 - SIDE) / half))
        tx = w / 2 * (1 - s)
    else:
        s = max(1.0, min(MAX_SCALE, (h - top) / bh, (w - 2 * SIDE) / bw))
        tx = w / 2 - s * (x0 + x1) / 2
    ty = (top + h) / 2 - s * (y0 + y1) / 2
    if s < 1.02 and abs(ty) < 40:
        return None
    return round(s, 3), round(tx, 1), round(ty, 1)


_TAG = re.compile(r"<(/?)([A-Za-z][A-Za-z0-9-]*)\b([^>]*?)(/?)>")
_VOID = {"img", "br", "hr", "input", "meta", "link", "source", "wbr", "path", "circle", "rect", "line", "polyline",
         "polygon", "ellipse", "stop", "use"}  # svg shapes are usually written as <path ... /> but not always closed


def _children(html, start, end):
    """[(open start, close end, open tag)] of the elements directly inside html[start:end]."""
    out, depth, cur = [], 0, None
    for t in _TAG.finditer(html, start, end):
        closing, selfclose = t.group(1), t.group(4) or t.group(2).lower() in _VOID
        if closing and t.group(2).lower() in _VOID:  # </path> after a <path ...> already counted as closed
            continue
        if closing:
            depth -= 1
            if depth == 0 and cur is not None:
                out.append((cur[0], t.end(), cur[1]))
                cur = None
        elif selfclose:
            if depth == 0:
                out.append((t.start(), t.end(), t.group(0)))
        else:
            if depth == 0:
                cur = (t.start(), t.group(0))
            depth += 1
    return out


def _full_frame(tag, full_classes):
    """An element that covers the whole frame (C's .beat panels): its content is fitted, not the panel."""
    if re.search(r"style=\"[^\"]*\binset:\s*0", tag):
        return True
    m = re.search(r'class="([^"]*)"', tag)
    return bool(m and set(m.group(1).split()) & full_classes)


def _wrap(html, inner, s, tx, ty):
    """Put the content inside <div id="inner"> into wrappers carrying the transform: runs of its children, descending into
    full-frame panels (whose own fill must keep covering the frame) and leaving data-layout-ignore decorations in place."""
    m = re.search(rf'<div id="{re.escape(inner)}"[^>]*>', html)
    if not m or MARK in html:
        return None
    full = {c for c in re.findall(r"\.([A-Za-z][\w-]*)\s*\{[^}]*\binset:\s*0", html)}
    style = f"position: absolute; inset: 0; transform-origin: 0 0; transform: translate({tx}px, {ty}px) scale({s})"
    opener = f'<div class="{MARK}" style="{style}">'
    inserts = []  # (position, text), applied from the end

    def close_of(open_end):
        depth = 1
        for t in _TAG.finditer(html, open_end):
            name = t.group(2).lower()
            if t.group(4) or name in _VOID:
                continue
            depth += -1 if t.group(1) else 1
            if depth == 0:
                return t.start()
        return None

    def wrap_inside(start, end, level=0):
        run = None
        for a, b, tag in _children(html, start, end):
            keep = "data-layout-ignore" in tag and "data-with-content" not in tag  # a picture its labels lie on moves with them (explain.py)
            panel = level < 3 and _full_frame(tag, full) and not keep
            if keep or panel:
                if run:
                    inserts.extend([(run[0], opener), (run[1], "</div>")])
                    run = None
                if panel:
                    o = html.index(">", a) + 1
                    c = close_of(o)
                    if c is not None:
                        wrap_inside(o, c, level + 1)
                continue
            run = (run[0], b) if run else (a, b)
        if run:
            inserts.extend([(run[0], opener), (run[1], "</div>")])

    end = close_of(m.end())
    if end is None:
        return None
    wrap_inside(m.end(), end)
    if not inserts:
        return None
    for pos, text in sorted(inserts, key=lambda x: x[0], reverse=True):
        html = html[:pos] + text + html[pos:]
    return html


def keep_top(tr, early, top):
    """tr with its upward move limited so content shown earlier in the scene (box `early`) stays EDGE px inside the
    frame once the captions lift the scene by `top`."""
    if not early:
        return tr
    s, tx, ty = tr
    return s, tx, round(max(ty, top + EDGE - s * early[1]), 1)


def fit(out, snapshot, captions=True, centre_line=False):
    """Fit the scenes of a built 9:16 project; snapshot(dir, times, outdir) captures frames. Returns {scene: (s, tx, ty)}.
    centre_line: see transform() (template F)."""
    ip = os.path.join(out, "index.html")
    index = open(ip, encoding="utf-8").read()
    m = re.search(r'data-composition-id="main"[^>]*data-width="(\d+)" data-height="(\d+)"', index)
    if not m:
        return {}
    w, h = int(m.group(1)), int(m.group(2))
    if h <= w:
        return {}
    files = dict(re.findall(r'<div id="([^"]+)" data-composition-id="[^"]+" data-composition-src="(compositions/[^"]+)"', index))
    sc = [(sid, start, dur) for sid, start, dur in scenes(index) if sid in files]
    times = [round(start + dur - 0.75, 2) for _, start, dur in sc]
    # content shown early and faded before the end (C's hook: TECH REVEAL and the title before the cover) is not in the
    # end frame; it is measured too, so the move does not push it above the frame
    early = [round(start + min(1.0, dur / 3), 2) for _, start, dur in sc]
    # a scene that shows panels one after another (C's performance beats) ends on its last panel; one measured at the
    # middle as well keeps a wider earlier panel (bars with their values at the right edge) inside the frame
    mid = [round(start + dur / 2, 2) for _, start, dur in sc]
    if not sc:
        return {}
    done = {}
    with tempfile.TemporaryDirectory() as tmp:
        copies = {}
        for name, css in (("text", HIDE_TEXT), ("all", HIDE_TEXT + " " + HIDE_FILLS)):
            d = copies[name] = os.path.join(tmp, name)
            shutil.copytree(out, d, ignore=shutil.ignore_patterns(".hyperframes", "*.mp3", "*.mp4"))
            for sid, _, _ in sc:
                p = os.path.join(d, files[sid])
                html = open(p, encoding="utf-8").read()
                open(p, "w", encoding="utf-8").write(html.replace("<template>", f"<template><style>{css}</style>", 1))
        both = sorted(set(times + early + mid))
        a = snapshot(out, both, os.path.join(tmp, "a"))
        b = snapshot(copies["all"], both, os.path.join(tmp, "b"))
        c = snapshot(copies["text"], both, os.path.join(tmp, "c"))
        sw, sh = 270, 480  # measured at a quarter size; boxes are scaled back
        k = w / sw
        top = BAND["tall"] if captions else 0
        def measure(t):
            if t not in a or t not in b:
                return None
            ga = _grey(a[t], sw, sh)
            box = content_box(ga, _grey(b[t], sw, sh), sw, sh)
            if box and (box[2] - box[0]) * (box[3] - box[1]) > 0.85 * sw * sh and t in c:  # the fills were the background
                box = content_box(ga, _grey(c[t], sw, sh), sw, sh)
            return tuple(v * k for v in box) if box else None

        for (sid, _, _), t, e, mt in zip(sc, times, early, mid):
            box = measure(t)
            if not box:
                continue
            wide = measure(mt)
            if wide:  # sideways only: the end frame still sets the height and the centring
                box = (min(box[0], wide[0]), box[1], max(box[2], wide[2]), box[3])
            tr = transform(box, w, h, top, centre_line)
            if not tr:
                continue
            tr = keep_top(tr, measure(e), top)
            p = os.path.join(out, files[sid])
            html = open(p, encoding="utf-8").read()
            comp = re.search(r'data-composition-id="([^"]+)"', html)
            new = _wrap(html, f"{comp.group(1) if comp else sid}-in", *tr)
            if new:
                open(p, "w", encoding="utf-8").write(new)
                done[sid] = tr
    return done


def snapshot_with(cmd, env=None, timeout=600):
    """A snapshot(dir, times, outdir) that runs `hyperframes snapshot` (cmd: the npx command list) and returns {time: png}."""
    def run(d, times, outdir):
        from hfpin import run_tree  # on a timeout the whole npx → node → Chrome tree goes, not only npx
        r = run_tree(cmd + ["snapshot", "--at", ",".join(f"{t:g}" for t in times), "--no-end", "--keep", "--output",
                            outdir, "--json"], timeout, cwd=d, env=env)
        try:
            got = json.loads(r.stdout[r.stdout.index("{"):])
        except ValueError:
            return {}
        return {round(f["time"], 2): f["path"] for f in got.get("frames", []) if os.path.exists(f.get("path", ""))}
    return run


if __name__ == "__main__":
    from hfpin import HF, NPX
    snap = snapshot_with([NPX, "--yes", HF], dict(os.environ, HYPERFRAMES_SKIP_SKILLS="1"))
    for d in sys.argv[1:]:
        print(d, fit(d, snap, centre_line=os.path.basename(os.path.dirname(os.path.abspath(d))) == "videos_f"))  # F: see transform()
