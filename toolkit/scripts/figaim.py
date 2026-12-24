"""Where a part of a line drawing really is, when its x·y points at the sign's number instead.

A gazette's drawing writes the number (110) beside the part and joins them with a thin leader. A point put on the number makes the
magnifier of the blueprint scene show the number, not the part. aim() follows the leader from the number to the part; in a block
diagram the part is the box the leader ends at (or the box the point already is in).

Usage: python -I -X utf8 tools/figaim.py data/content/<file>.json   (prints the points that sit on a number, and where the part is)
"""
import functools
import json
import os
import sys
from collections import deque

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_N8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def _runs(m, least):
    """[(row, from, to)] of the straight dark runs of a mask's rows, one a line however thick it is."""
    out = []
    for y in range(m.shape[0]):
        e = np.flatnonzero(np.diff(np.concatenate(([0], m[y].astype(np.int8), [0]))))
        out += [(y, a, b - 1) for a, b in zip(e[::2], e[1::2]) if b - a >= least]
    kept = []
    for r in out:
        if not any(0 < r[0] - q[0] <= 4 and abs(r[1] - q[1]) <= 6 and abs(r[2] - q[2]) <= 6 for q in kept[-60:]):
            kept.append(r)
    return kept


def _boxes(m):
    """[(x0, y0, x1, y1)] of the closed rectangles, small ones first."""
    H, W = m.shape
    hs, vs = _runs(m, max(24, W * .035)), _runs(m.T, max(12, H * .015))
    out = []
    rows = np.array(hs or [(0, 0, 0)])
    for i, (y0, a0, b0) in enumerate(hs):
        fits = np.flatnonzero((rows[:, 0] - y0 >= 12) & (abs(rows[:, 1] - a0) <= 6) & (abs(rows[:, 2] - b0) <= 6))
        for y1 in rows[fits, 0].tolist():
            if y1 > y0:
                sides = [any(abs(x - e) <= 6 and p <= y0 + 6 and q >= y1 - 6 for x, p, q in vs) for e in (a0, b0)]
                if all(sides):
                    out.append((a0, y0, b0, y1))
                    break
    return sorted(out, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))


def _blob(m, seed, limit):
    """(pixels joined to seed, whether that is all of them): stops at limit."""
    seen, todo = {seed}, deque([seed])
    while todo:
        y, x = todo.popleft()
        for dy, dx in _N8:
            q = (y + dy, x + dx)
            if q not in seen and 0 <= q[0] < m.shape[0] and 0 <= q[1] < m.shape[1] and m[q]:
                seen.add(q)
                todo.append(q)
        if len(seen) > limit:
            return seen, False
    return seen, True


def _number_at(m, x, y):
    """(x0, y0, x1, y1) of the 1 to 5 small signs in a row the point lies on, or None."""
    H, W = m.shape
    r = max(6, round(W * .02))
    tall = max(14, H * .045)
    glyphs, seen = [], set()
    ya, xa = max(0, y - r), max(0, x - 3 * r)
    for dy, dx in np.argwhere(m[ya:y + r + 1, xa:x + 3 * r + 1]):
        q = (int(dy) + ya, int(dx) + xa)
        if q in seen:
            continue
        b, whole = _blob(m, q, 900)
        seen |= b
        if not whole:
            continue
        ys, xs = [p[0] for p in b], [p[1] for p in b]
        g = (min(xs), min(ys), max(xs), max(ys))
        if 6 <= g[3] - g[1] <= tall and g[2] - g[0] <= (g[3] - g[1]) * 1.1:
            glyphs.append(g)
    if not glyphs:
        return None
    first = min(glyphs, key=lambda g: abs((g[0] + g[2]) / 2 - x) + abs((g[1] + g[3]) / 2 - y))
    h = first[3] - first[1]
    row, grew = [first], True
    while grew:
        grew = False
        for g in glyphs:
            if g not in row and abs(g[1] - first[1]) <= h * .25 and abs(g[3] - first[3]) <= h * .25 and any(max(g[0] - q[2], q[0] - g[2]) <= h * .7 for q in row):
                row.append(g)
                grew = True
    box = min(g[0] for g in row), min(g[1] for g in row), max(g[2] for g in row), max(g[3] for g in row)
    on = box[0] - h * .5 <= x <= box[2] + h * .5 and box[1] - h * .5 <= y <= box[3] + h * .5
    return box if on and len(row) <= 5 else None


def _way(trail, h):
    """(dy, dx) of the last stretch of the line, one pixel long."""
    b, c = trail[-1], trail[max(0, len(trail) - 1 - max(6, h // 2))]
    dy, dx = b[0] - c[0], b[1] - c[1]
    k = max(1e-6, (dy * dy + dx * dx) ** .5)
    return dy / k, dx / k


def _beyond(m, trail, h):
    """(the pixel where the leader goes on behind the line it has met, the pixels left behind), or None when it ends there."""
    if len(trail) < 5:
        return None
    dy, dx = _way(trail, h)
    y, x = trail[-1]
    wide, side, last = max(6, round(h * .6)), [], None
    for k in range(10, 14):  # a leader may bend where it crosses: one thin line, wherever it runs
        hit = []
        for o in range(-wide, wide + 1):
            q = round(y + dy * k + dx * o), round(x + dx * k - dy * o)
            if 0 <= q[0] < m.shape[0] and 0 <= q[1] < m.shape[1] and m[q]:
                hit.append((o, q))
        if not hit or hit[-1][0] - hit[0][0] > 6:  # white: it ended; wide: a line across, not one along
            return None
        mid = hit[len(hit) // 2]
        if last is not None and abs(mid[0] - last) > 4:
            return None
        last = mid[0]
        side.append(mid[1])
    back = {(round(y + dy * k + dx * o), round(x + dx * k - dy * o) + e) for k in np.arange(0, 9.6, .5) for o in np.arange(-wide, wide + 1, .5) for e in (0, 1)}
    return side[0], back - set(side)


def _follow(m, box):
    """(x, y) where the leader that starts at the number ends at the part, or None when no thin line starts there."""
    H, W = m.shape
    x0, y0, x1, y1 = box
    h = y1 - y0
    pad = max(5, round(h * .9))
    ya, xa = max(0, y0 - pad), max(0, x0 - pad)
    near = [(int(y) + ya, int(x) + xa) for y, x in np.argwhere(m[ya:y1 + pad + 1, xa:x1 + pad + 1])]
    near = [(y, x) for y, x in near if not (x0 <= x <= x1 and y0 <= y <= y1)]
    near.sort(key=lambda p: max(x0 - p[1], p[1] - x1, 0) ** 2 + max(y0 - p[0], p[0] - y1, 0) ** 2)
    tried = set()
    for s in near:
        if s in tried:
            continue
        front, seen, trail = [s], {s}, [s]
        while front:
            step = []
            for y, x in front:
                for dy, dx in _N8:
                    q = (y + dy, x + dx)
                    if q not in seen and 0 <= q[0] < H and 0 <= q[1] < W and m[q] and not (x0 <= q[1] <= x1 and y0 <= q[0] <= y1):
                        seen.add(q)
                        step.append(q)
            if not step:
                break
            if max(np.ptp([q[0] for q in step]), np.ptp([q[1] for q in step])) > max(7, h * .45):
                trail = trail[:-round(max(7, h * .45) / 2)] or trail  # the last steps already ran along the line it met
                over = _beyond(m, trail, h)  # the line meets another and the way forks: on across a frame, or here at the part
                if over is None:
                    break
                seen |= over[1] | {over[0]}  # only onwards
                step = [over[0]]
            front = step
            trail.append(front[len(front) // 2])
        tried |= seen
        a, b = trail[0], trail[-1]
        if ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5 >= h * .6 and len(trail) >= h * .6:
            dy, dx = _way(trail, h)
            k = h * .5 + 4  # a little further: into the part, not on its edge
            return min(W - 1, max(0, round(b[1] + dx * k))), min(H - 1, max(0, round(b[0] + dy * k)))
    return None


@functools.lru_cache(maxsize=32)
def _mask(path, stamp):
    from figtrace import load_gray
    m = load_gray(path) < 150
    return m, _boxes(m)  # about a second


def aim(path, x, y):
    """(x, y, box, moved): the part's own place as shares of the drawing. box: its rectangle in a block diagram, or None.
    moved: the point given sat on the sign's number. Anything unclear leaves the point as it was."""
    m, boxes = _mask(path, os.path.getmtime(path))
    H, W = m.shape
    px, py = min(W - 1, max(0, round(x * W))), min(H - 1, max(0, round(y * H)))
    no = _number_at(m, px, py)
    end = _follow(m, no) if no else None

    def around(qx, qy):
        return next((tuple(int(v) for v in b) for b in boxes if b[0] - 3 <= qx <= b[2] + 3 and b[1] - 3 <= qy <= b[3] + 3), None)
    here, held = around(px, py), around(*end) if end else None
    if end and here and (held == here or here[3] - here[1] <= 4 * (no[3] - no[1])):  # letters in the part's own box, not a number beside it
        end = None
    if end:
        px, py = end
        near = 6 + no[3] - no[1]
        if held and min(px - held[0], held[2] - px, py - held[1], held[3] - py) > near:  # a leader that ends deep inside: a thing in the box, not the box
            held = None
    else:
        held = here
    if held and (held[2] - held[0] > W * .4 or held[3] - held[1] > H * .2):  # a frame round everything
        held = None
    if held:
        x0, y0, x1, y1 = held
        return (x0 + x1) / 2 / W, (y0 + y1) / 2 / H, (x0 / W, y0 / H, x1 / W, y1 / H), bool(end)
    return (px / W, py / H, None, True) if end else (x, y, None, False)


def on_numbers(c, root=None):
    """[(where, name, x, y)] of the points of a content that sit on a sign's number, with the part's own place."""
    d = os.path.join(root or ROOT, "data", "patents", str(c.get("appno", "")))
    pr, sg = (c.get(k) if isinstance(c.get(k), dict) else {} for k in ("proof", "signature"))
    way = sg.get("path") if isinstance(sg.get("path"), dict) else {}
    out = []
    for where, fig, items in (("proof.parts", pr.get("figure"), pr.get("parts")), ("signature.callouts", sg.get("figure"), sg.get("callouts")),
                              ("signature.path.points", way.get("figure"), way.get("points"))):
        path = os.path.join(d, os.path.basename(str(fig or "")))
        if not (fig and os.path.isfile(path) and isinstance(items, list)):
            continue
        from figtrace import is_line_art, load_gray
        if not is_line_art(load_gray(path)):
            continue
        for p in items:
            if isinstance(p, dict) and p.get("ref") not in (None, "") and all(isinstance(p.get(k), (int, float)) for k in "xy"):
                x, y, _, moved = aim(path, p["x"], p["y"])
                if moved:
                    out.append((where, p.get("n", ""), round(x, 3), round(y, 3)))
    return out


if __name__ == "__main__":
    for f in sys.argv[1:]:
        with open(f, encoding="utf-8") as fh:
            got = on_numbers(json.load(fh))
        print(os.path.basename(f), "OK" if not got else "")
        for where, n, x, y in got:
            print(f"  {where} {n}: 점이 부호 숫자 위에 있음 → 부품은 x {x}, y {y}")
