"""Template M — 명세서 애니메이션: the specification told chapter by chapter as a step-by-step animated explainer.

The video follows the order a specification is written in (배경기술 → 해결 수단 → 실시예 → 도면 → 발명의 효과 → 활용).
Every scene has the same frame: a step bar grouped by those chapters at the top (the current step fills, a hairline runs
with the scene's time), the chapter and step number, a one-line title and its key point, a stage where the patent's own
objects move, and the source of what the stage shows (청구항·명세서 문단·도면·표) in its corner.

The frame and the grammar follow the animation-html skill of wmzspace/claude-motion-skills (MIT, see NOTICE.md): one
thing per step, grouped steps with a progress bar, a stage drawn from the subject's own objects instead of boxes and
arrows, narration per step, and the details and sources of every number. The player of that skill (pause, scrub, keys)
has no place in a rendered film and is not used; the stage here is GSAP on SVG so HyperFrames can seek any frame.

The stage comes from the content's `anim` block (CONTENT_SPEC "명세서 애니메이션"): steps of actors (icon, art = the
journey's process illustrations, figure = a spec drawing inked stroke by stroke with its reference numerals, box, vessel,
dots, text, num, bar, line) and timed actions (in, out, move, flow, morph, fill, pulse, cross, link, mark, zoom), checked
by animcheck.py. A content without the block gets a storyboard made from its own fields (auto_steps), so any content
renders as M.

Usage: python -I tools/build_m.py data/content/<order>-<appno>.json [...]
"""
import json
import math
import os
import random
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsapjs  # noqa: E402
import build as A  # noqa: E402
from build import E, PALETTES, ROOT, em_width, fit, gtext, rgba  # noqa: E402
from build import contact, contact_label, disclaimer, holder_line  # noqa: E402
from icons import ICONS, icon  # noqa: E402
import build_sig as S  # noqa: E402  material illustrations, their animations, flow colours
from visuals import _dims, clean_steps, copy_figures, is_value, pick_figures, process_icons  # noqa: E402
from animcheck import COVER, OUTRO, OVERLAP, VH, VW, problems as anim_problems  # noqa: E402

PX, PY, PW, PH = 120, 362, 1680, 640  # the stage panel on the 1920×1080 frame
KS = PH / VH  # px per stage unit (1.28)
VBW = PW / KS  # stage units across the panel; 0..960 sits in the middle
VX0 = -(VBW - VW) / 2
BG, PANEL, INK, MUTED, DIM = "#0d111b", "#141a28", "#eef1f7", "#8a93a8", "#4a5266"
MIN_U = 22  # smallest stage text in units: 22 × 1.28 ≈ 28 px, the phone-readable floor
BAR_Y, BAR_X0, BAR_X1, BAR_FS = 126, 120, 1800, 28  # step pills (top edge); group labels sit above them
GREEN, RED, TEAL = "#7ee787", "#ff7b72", "#56d4dd"


def tones(pal):
    a, b, c = pal
    return {"a": a, "b": b, "c": c, "accent": b, "new": TEAL, "good": GREEN, "bad": RED, "muted": MUTED, "ink": INK, **S.FLOW}


def J(v):
    return S.J(v)


def f1(v):
    return f"{v:.1f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


# ====================================================================== frame
def head(sid, pal, extra_css=""):
    a, b, c = pal
    return f"""<template>
  <style>
    @font-face {{ font-family: "NotoKR"; src: url("assets/fonts/NotoSansKR-VF.ttf") format("truetype"); font-weight: 100 900; }}
    {S.MONO}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: "NotoKR", sans-serif; color: {INK}; }}
    #{sid}-in {{ position: absolute; inset: 0; background: {BG}; }}
    .grad {{ background: linear-gradient(100deg, {a} 0%, {b} 55%, {c} 100%); -webkit-background-clip: text; background-clip: text; color: transparent; }}
    .mglow {{ position: absolute; width: 1200px; height: 1200px; border-radius: 50%; }}
    .mgl {{ position: absolute; top: {BAR_Y - 44}px; font-size: {BAR_FS}px; font-weight: 700; letter-spacing: 0.06em; color: {MUTED}; white-space: nowrap; }}
    .mgr {{ position: absolute; top: {BAR_Y - 8}px; height: 2px; background: rgba(255, 255, 255, 0.12); }}
    .mpl {{ position: absolute; top: {BAR_Y}px; height: 48px; border-radius: 24px; overflow: hidden; }}
    .mpl i {{ position: absolute; inset: 0; border-radius: 24px; }}
    .mpl b {{ position: relative; display: block; text-align: center; line-height: 48px; font-size: {BAR_FS}px; font-weight: 700; white-space: nowrap; }}
    .mpl.done i {{ background: {rgba(b, 0.24)}; }}
    .mpl.done b {{ color: #dfe4ee; }}
    .mpl.todo i {{ border: 1.5px solid rgba(255, 255, 255, 0.16); }}
    .mpl.todo b {{ color: {MUTED}; }}
    .mpl.now i {{ border: 1.5px solid rgba(255, 255, 255, 0.16); }}
    .mpl.now .mf {{ border: none; background: linear-gradient(100deg, {a} 0%, {b} 100%); }}
    .mpl.now b {{ color: {BG}; font-weight: 800; }}
    .mtrack {{ position: absolute; top: {BAR_Y + 60}px; height: 3px; border-radius: 2px; }}
{extra_css}
  </style>
"""


def glows(sid, pal, d):
    a, b, c = pal
    html = (f'      <div class="mglow" id="{sid}-g1" style="left: -260px; top: -420px; background: radial-gradient(circle, {rgba(b, 0.16)} 0%, {rgba(b, 0)} 62%)" data-layout-ignore></div>\n'
            f'      <div class="mglow" id="{sid}-g2" style="left: 1100px; top: 300px; background: radial-gradient(circle, {rgba(c, 0.12)} 0%, {rgba(c, 0)} 62%)" data-layout-ignore></div>')
    js = [f'    tl.fromTo("#{sid}-g1", {{ x: -60, y: 0 }}, {{ x: 120, y: 40, duration: {d:.2f}, ease: "sine.inOut" }}, 0);',
          f'    tl.fromTo("#{sid}-g2", {{ x: 60, y: 0 }}, {{ x: -140, y: -30, duration: {d:.2f}, ease: "sine.inOut" }}, 0);']
    return html, js


def bar_layout(steps):
    """Pill boxes (x, w) and group spans for the step bar, scaled to fit between BAR_X0 and BAR_X1."""
    fs, pad, gap, ggap = BAR_FS, 40, 10, 40
    ws = [em_width(s["nm"]) * fs + pad for s in steps]
    groups = []
    for i, s in enumerate(steps):
        if groups and groups[-1][0] == s["g"]:
            groups[-1][1].append(i)
        else:
            groups.append((s["g"], [i]))
    for g, idx in groups:  # a chapter name wider than its pills widens them
        need = em_width(g) * fs * 1.06 + 8 - (sum(ws[i] for i in idx) + gap * (len(idx) - 1))
        for i in idx:
            ws[i] += max(0.0, need) / len(idx)
    raw = sum(ws) + gap * (len(steps) - len(groups)) + ggap * (len(groups) - 1)
    k = min(1.0, (BAR_X1 - BAR_X0) / raw)
    xs, x = [], BAR_X0
    for gi, (_, idx) in enumerate(groups):
        if gi:
            x += ggap * k
        for j, i in enumerate(idx):
            if j:
                x += gap * k
            xs.append((x, ws[i] * k))
            x += ws[i] * k
    spans = [(g, xs[idx[0]][0], xs[idx[-1]][0] + xs[idx[-1]][1]) for g, idx in groups]
    return xs, spans, k


def step_bar(sid, steps, cur, d):
    """The chapter-grouped step bar: steps before `cur` done, `cur` filling in, the rest to come. cur = len(steps): all done."""
    xs, spans, k = bar_layout(steps)
    html = ['      <div class="mbar" data-layout-allow-overlap>']
    for g, x0, x1 in spans:
        html.append(f'      <div class="mgl" style="left: {x0:.0f}px">{E(g)}</div><div class="mgr" style="left: {x0:.0f}px; width: {x1 - x0:.0f}px"></div>')
    for i, (s, (x, w)) in enumerate(zip(steps, xs)):
        cls = "done" if i < cur else "now" if i == cur else "todo"
        fill = '<i class="mf"></i>' if i == cur else ""
        fs = f' style="font-size: {BAR_FS * min(1.0, k + 0.08):.0f}px"' if k < 0.92 else ""
        html.append(f'      <div class="mpl {cls}" id="{sid}-p{i}" style="left: {x:.0f}px; width: {w:.0f}px"><i></i>{fill}<b{fs}>{E(s["nm"])}</b></div>')
    js = []
    if 0 <= cur < len(steps):
        x, w = xs[cur]
        html.append(f'      <div class="mtrack" style="left: {BAR_X0}px; width: {BAR_X1 - BAR_X0}px; background: rgba(255, 255, 255, 0.07)"></div>')
        html.append(f'      <div class="mtrack" id="{sid}-prog" style="left: {BAR_X0}px; width: {x + w - BAR_X0:.0f}px; background: linear-gradient(90deg, rgba(255,255,255,0.15), rgba(255,255,255,0.75)); transform-origin: 0 50%"></div>')
        js += [f'    tl.fromTo("#{sid}-p{cur} .mf", {{ scaleX: 0, transformOrigin: "0% 50%" }}, {{ scaleX: 1, duration: 0.55, ease: "power3.out" }}, 0.15);',
               f'    tl.fromTo("#{sid}-p{cur} b", {{ color: "{MUTED}" }}, {{ color: "{BG}", duration: 0.3, ease: "none" }}, 0.25);',
               f'    tl.fromTo("#{sid}-prog", {{ scaleX: {(x - BAR_X0) / (x + w - BAR_X0):.4f} }}, {{ scaleX: 1, duration: {d - 0.4:.2f}, ease: "none" }}, 0.2);']
    html.append("      </div>")
    return "\n".join(html), js


def scene(sid, pal, d, body, js, css=""):
    gl, gjs = glows(sid, pal, d)
    # every scene fades in over the one before it, except the first: frame 0 is the thumbnail
    fade = "" if sid == "m0" else f'    tl.fromTo("#{sid}-in", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45, ease: "power1.out" }}, 0);'
    return head(sid, pal, css) + f"""  <div id="root" data-composition-id="{sid}" data-width="1920" data-height="1080">
    <div id="{sid}-in">
{gl}
{body}
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true, defaults: {{ ease: "power3.out" }} }});
{fade}
{chr(10).join(gjs)}
{chr(10).join(js)}
    tl.set({{}}, {{}}, {d});
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


# ====================================================================== stage compiler
class Stage:
    """Compiles one step's actors and actions into SVG and GSAP lines. Ids are prefixed by the scene id; every timeline
    value is computed here, so the page holds no content-written code."""

    def __init__(self, sid, pal, c, d):
        self.sid, self.pal, self.c, self.d = sid, pal, c, d
        self.T = tones(pal)
        self.defs, self.back, self.body, self.front, self.js = [], [], [], [], []
        self.actors, self.pos, self.state, self.cam = {}, {}, {}, (0.0, 0.0, 1.0)
        self.n = 0  # running number for generated ids
        self.marks_done = set()

    # ---------------------------------------------------------------- helpers
    def uid(self, kind):
        self.n += 1
        return f"{self.sid}-{kind}{self.n}"

    def aid(self, a):
        return f"{self.sid}-a-{a['id']}"

    def col(self, tone, default="b"):
        return self.T.get(tone or default, self.T[default])

    def paint(self, a, default="grad"):
        """Stroke/fill paint of an actor: its tone, else the palette gradient."""
        if a.get("tone"):
            return self.col(a["tone"])
        return f"url(#{self.sid}-lg)" if default == "grad" else self.col(default)

    def label(self, text, y, size=24, fill=INK, weight=700, cls="lb", anchor="middle", x=0, maxw=None):
        """One line of text centred on (x, y); with maxw, a line too wide breaks once at the space nearest its middle and the
        size shrinks to fit the wider half (bar names under narrow bars)."""
        if not text:
            return ""
        lines = [text]
        if maxw and em_width(text) * size > maxw and " " in text.strip():
            sp = [i for i, ch in enumerate(text) if ch == " "]
            cut = min(sp, key=lambda i: abs(em_width(text[:i]) - em_width(text[i + 1:])))
            lines = [text[:cut], text[cut + 1:]]
        if maxw:
            size = min(size, maxw / max(em_width(ln) for ln in lines))
        if len(lines) == 1:
            return (f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" dominant-baseline="central" font-size="{size:.1f}" '
                    f'font-weight="{weight}" fill="{fill}">{E(text)}</text>')
        return (f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" dominant-baseline="central" font-size="{size:.1f}" '
                f'font-weight="{weight}" fill="{fill}"><tspan x="{x:.1f}" dy="0">{E(lines[0])}</tspan>'
                f'<tspan x="{x:.1f}" dy="{size * 1.15:.1f}">{E(lines[1])}</tspan></text>')

    def box_of(self, a):
        """Centre and half-size of an actor (stage units), for link ends and rings."""
        k, x, y = a["k"], a.get("x", 0), a.get("y", 0)
        if k == "icon":
            s = a.get("s", 110)
            return x, y, s / 2, s / 2
        if k == "art":
            s = a.get("s", 260)
            return x, y, s * 0.42, s * 0.36
        if k in ("figure", "box", "vessel", "dots"):
            return x, y, a.get("w", 200) / 2, a.get("h", 120) / 2
        if k == "text":
            return x, y, em_width(a.get("text", "")) * a.get("size", 30) / 2, a.get("size", 30) * 0.6
        if k == "num":
            s = a.get("size", 64)
            return x, y, em_width(str(a.get("v", "")) + a.get("u", "")) * s * 0.55, s * 0.6
        if k == "bar":
            hv = self.bar_h(a)
            return x, y - hv / 2, a.get("w", 64) / 2, max(20, hv / 2)
        if k == "line":
            xs, ys = [p[0] for p in a["pts"]], [p[1] for p in a["pts"]]
            return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
        return x, y, 40, 40

    def bar_h(self, a):
        return a.get("h", 260) * max(0.0, min(1.0, float(a.get("v", 0)) / float(a.get("max", 1) or 1)))

    def where(self, a):
        """Current centre of an actor: its place plus the moves made so far."""
        cx, cy, hw, hh = self.box_of(a)
        dx, dy = self.pos.get(a["id"], (0, 0))
        return cx + dx, cy + dy, hw, hh

    # ---------------------------------------------------------------- actors
    def actor(self, a):
        k, aid = a["k"], self.aid(a)
        self.actors[a["id"]] = a
        self.pos[a["id"]] = (0.0, 0.0)
        inner = getattr(self, "draw_" + k)(a, aid)
        cx, cy = (0, 0) if k == "line" else (a.get("x", 0), a.get("y", 0))
        cx0, cy0, hw, hh = self.box_of(a)
        ring = (f'<ellipse id="{aid}-ring" cx="{cx0 - cx:.1f}" cy="{cy0 - cy:.1f}" rx="{hw + 12:.1f}" ry="{hh + 12:.1f}" fill="none" '
                f'stroke="{self.col(a.get("tone"), "b")}" stroke-width="3" opacity="0" />')
        layer = self.back if k in ("figure", "line", "vessel") else self.body
        layer.append(f'<g transform="translate({cx:.1f} {cy:.1f})"><g id="{aid}-mv" transform="translate(0 0)">{ring}'
                     f'<g id="{aid}" opacity="0">{inner}<!--A:{aid}--></g><!--M:{aid}--></g></g>')

    def draw_icon(self, a, aid):
        s = a.get("s", 110)
        st = self.icon_state(a.get("icon", "spark"), s, a, a.get("label"), 0)
        self.state[a["id"]] = 0
        return st

    def icon_state(self, name, s, a, lab, i):
        op = "1" if i == 0 else "0"
        return (f'<g class="s{i}" opacity="{op}"><g transform="translate({-s / 2:.1f} {-s / 2:.1f})">{icon(name, s, self.paint(a), 4)}</g>'
                f'{self.label(lab, s / 2 + 26, a.get("ls", 24))}</g>')

    def draw_art(self, a, aid):
        self.state[a["id"]] = 0
        return self.art_state(a.get("art", "mix"), a, a.get("label"), 0)

    def art_state(self, key, a, lab, i):
        s = a.get("s", 260)
        k = s / 560
        p = f"{a['id'].replace('_', '')}{i}{self.sid}"  # unique per illustration: its ids and the timeline's selectors
        b, cc = self.pal[1], self.pal[2]
        svg = S.material(key, self.pal[0], b, cc, a.get("label", ""))
        svg = svg.replace("url(#jj-lg)", f"url(#{self.sid}-lg)").replace('id="jj-', f'id="{p}-')
        op = "1" if i == 0 else "0"
        return (f'<g class="s{i}" opacity="{op}"><g transform="translate({-s / 2:.1f} {-220 * k:.1f}) scale({k:.4f})"><g id="{p}-m0">{svg}</g></g>'
                f'{self.label(lab, 220 * k + 28, a.get("ls", 24))}</g>')

    def art_js(self, a, key, i, t):
        p = f"{a['id'].replace('_', '')}{i}{self.sid}"
        return [ln.replace('"#jj-', f'"#{p}-') for ln in S.material_js(key, 0, t)]

    def draw_figure(self, a, aid):
        w, h, fn = a["w"], a["h"], a["fn"]
        dims = _dims(os.path.join(ROOT, "data", "patents", self.c["appno"], fn)) or (4, 3)
        pad = 12
        sc = min((w - 2 * pad) / dims[0], (h - 2 * pad) / dims[1])
        iw, ih = dims[0] * sc, dims[1] * sc
        ix, iy = -iw / 2, -ih / 2
        a["_img"] = (ix, iy, iw, ih)
        out = [f'<rect x="{-w / 2:.1f}" y="{-h / 2:.1f}" width="{w}" height="{h}" rx="14" fill="#fbfbf8" />',
               f'<image class="im" href="assets/fig/{E(fn)}" x="{ix:.1f}" y="{iy:.1f}" width="{iw:.1f}" height="{ih:.1f}" preserveAspectRatio="xMidYMid meet" />']
        try:
            import figtrace
            tr = figtrace.cached(self.c["appno"], fn)
        except Exception:
            tr = None
        a["_trace"] = bool(tr and tr.get("paths"))
        if a["_trace"]:
            paths = []
            for pl in tr["paths"]:
                pts = [(ix + x * iw, iy + y * ih) for x, y in pl]
                L = sum(math.hypot(pts[q][0] - pts[q - 1][0], pts[q][1] - pts[q - 1][1]) for q in range(1, len(pts)))
                dd = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
                paths.append(f'<path d="{dd}" stroke-dasharray="{L:.1f} {L:.1f}" stroke-dashoffset="{L:.1f}" />')
            out.append(f'<g class="tr" fill="none" stroke="#2b2f3a" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">{"".join(paths)}</g>')
        col = self.pal[1]
        for mi, m in enumerate(a.get("marks") or []):
            mx, my = ix + m["x"] * iw, iy + m["y"] * ih
            ref = str(m.get("ref", mi + 1))
            rw = max(40, 15 * len(ref) + 18)
            tag = ""
            if m.get("n"):
                tw = em_width(m["n"]) * MIN_U + 20
                tx = mx + rw / 2 + 6 if mx + rw / 2 + 6 + tw < w / 2 else mx - rw / 2 - 6 - tw
                tag = (f'<rect x="{tx:.1f}" y="{my - 17:.1f}" width="{tw:.1f}" height="34" rx="9" fill="rgba(13,17,27,0.86)" />'
                       f'<text x="{tx + tw / 2:.1f}" y="{my:.1f}" text-anchor="middle" dominant-baseline="central" font-size="{MIN_U}" font-weight="700" fill="#fff">{E(m["n"])}</text>')
            out.append(f'<circle class="mr{mi}" cx="{mx:.1f}" cy="{my:.1f}" r="21" fill="none" stroke="{col}" stroke-width="3" opacity="0" />'
                       f'<g class="mk{mi}" opacity="0"><rect x="{mx - rw / 2:.1f}" y="{my - 20:.1f}" width="{rw}" height="40" rx="20" fill="{col}" stroke="#fff" stroke-width="2.5" />'
                       f'<text x="{mx:.1f}" y="{my:.1f}" text-anchor="middle" dominant-baseline="central" font-size="{MIN_U}" font-weight="800" fill="#fff">{E(ref)}</text>{tag}</g>')
        if a.get("label"):
            out.append(self.label(a["label"], h / 2 + 26, a.get("ls", 22), MUTED, 600))
        return "".join(out)

    def draw_box(self, a, aid):
        w, h, col = a["w"], a["h"], self.col(a.get("tone"), "b")
        out = [f'<rect x="{-w / 2:.1f}" y="{-h / 2:.1f}" width="{w}" height="{h}" rx="16" fill="{rgba(col, 0.13)}" stroke="{col}" stroke-width="2.5" />']
        x0 = 0.0
        if a.get("icon"):
            s = min(h * 0.62, 64)
            out.append(f'<g transform="translate({-w / 2 + 14:.1f} {-s / 2:.1f})">{icon(a["icon"], s, col, 4)}</g>')
            x0 = s / 2 + 7
        fs = min(a.get("ls", 24), (w - 24 - 2 * x0) / max(1.0, em_width(a.get("label", ""))))
        if a.get("sub"):
            out.append(self.label(a["label"], -h * 0.16, fs, INK, 800, x=x0))
            fs2 = min(MIN_U, (w - 24 - 2 * x0) / max(1.0, em_width(a["sub"])))
            out.append(self.label(a["sub"], h * 0.2, fs2, "#c3c9d6", 600, x=x0))
        else:
            out.append(self.label(a["label"], 0, fs, INK, 800, x=x0))
        return "".join(out)

    def draw_vessel(self, a, aid):
        w, h = a["w"], a["h"]
        r = min(28, w * 0.2)
        x0, x1, y0, y1 = -w / 2, w / 2, -h / 2, h / 2
        shape = f"M{x0:.1f} {y0:.1f} L{x0:.1f} {y1 - r:.1f} Q{x0:.1f} {y1:.1f} {x0 + r:.1f} {y1:.1f} L{x1 - r:.1f} {y1:.1f} Q{x1:.1f} {y1:.1f} {x1:.1f} {y1 - r:.1f} L{x1:.1f} {y0:.1f}"
        clip = f"{aid}-clip"
        self.defs.append(f'<clipPath id="{clip}"><path d="{shape} Z" /></clipPath>')
        col = self.col(a.get("tone"), "water")
        return (f'<path d="{shape} Z" fill="rgba(255,255,255,0.04)" />'
                f'<g clip-path="url(#{clip})"><rect class="lq" x="{x0:.1f}" y="{y1:.1f}" width="{w}" height="0" fill="{rgba(col, 0.62)}" /></g>'
                f'<path class="ves" d="{shape}" fill="none" stroke="rgba(255,255,255,0.62)" stroke-width="4" stroke-linecap="butt" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" />'
                f'<line x1="{x0 - 10:.1f}" y1="{y0:.1f}" x2="{x0 + 8:.1f}" y2="{y0:.1f}" stroke="rgba(255,255,255,0.62)" stroke-width="4" stroke-linecap="round" />'
                f'<line x1="{x1 - 8:.1f}" y1="{y0:.1f}" x2="{x1 + 10:.1f}" y2="{y0:.1f}" stroke="rgba(255,255,255,0.62)" stroke-width="4" stroke-linecap="round" />'
                + self.label(a.get("label"), y1 + 28, a.get("ls", 24)))

    def draw_dots(self, a, aid):
        w, h, n, r = a["w"], a["h"], int(a.get("n", 14)), a.get("r", 7)
        rnd = random.Random(f'{self.c["appno"]}-{a["id"]}')
        col = self.col(a.get("tone"), "a")
        dots = []
        for _ in range(n):
            for _try in range(30):  # inside the ellipse
                x, y = rnd.uniform(-1, 1), rnd.uniform(-1, 1)
                if x * x + y * y <= 1:
                    break
            dots.append(f'<circle class="d" cx="{x * (w / 2 - r):.1f}" cy="{y * (h / 2 - r):.1f}" r="{r * rnd.uniform(0.75, 1.15):.1f}" fill="{col}" fill-opacity="0.9" />')
        return "".join(dots) + self.label(a.get("label"), h / 2 + 26, a.get("ls", 24))

    def draw_text(self, a, aid):
        anchor = a.get("anchor", "middle")
        return self.label(a["text"], 0, a.get("size", 30), self.col(a.get("tone"), "ink"), a.get("weight", 700), anchor=anchor)

    def draw_num(self, a, aid):
        s = a.get("size", 64)
        u = f'<tspan font-size="{s * 0.5:.1f}" dx="4">{E(a["u"])}</tspan>' if a.get("u") else ""
        return (f'<text x="0" y="0" text-anchor="middle" dominant-baseline="central" font-family="PlexMono, NotoKR" font-size="{s}" font-weight="700" '
                f'fill="{self.col(a.get("tone"), "a")}"><tspan class="nv">{E(str(a["v"]))}</tspan>{u}</text>'
                + self.label(a.get("label"), s * 0.62 + 18, a.get("ls", 22), "#c3c9d6", 600))

    def draw_bar(self, a, aid):
        w, hv = a.get("w", 64), self.bar_h(a)
        col = self.paint(a) if a.get("hi") or a.get("tone") else "#5b6478"
        val = a.get("t") or f1(a["v"])
        return (f'<line x1="{-w / 2 - 16:.1f}" y1="0" x2="{w / 2 + 16:.1f}" y2="0" stroke="rgba(255,255,255,0.25)" stroke-width="2" />'
                f'<rect class="br" x="{-w / 2:.1f}" y="0" width="{w}" height="0" rx="6" fill="{col}" data-h="{hv:.1f}" />'
                f'<text class="bv" x="0" y="{-hv - 18:.1f}" text-anchor="middle" dominant-baseline="central" font-family="PlexMono, NotoKR" font-size="24" '
                f'font-weight="700" fill="{INK if a.get("hi") else "#c3c9d6"}" opacity="0">{E(val)}</text>'
                + self.label(a.get("label"), 28, a.get("ls", MIN_U), "#c3c9d6", 600, maxw=a.get("lw", w + 56)))

    def draw_line(self, a, aid):
        pts = a["pts"]
        col = self.col(a.get("tone"), "muted")
        dd = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        dash = ' stroke-dasharray="8 10"' if a.get("dash") else ' pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1"'
        cap = "round" if a.get("dash") else "butt"
        out = [f'<path class="ln" d="{dd}" fill="none" stroke="{col}" stroke-width="{a.get("w", 4)}" stroke-linecap="{cap}" stroke-linejoin="round"{dash} />']
        if a.get("arrow"):
            out.append(self.arrowhead(pts[-2], pts[-1], col, "ah"))
        if a.get("label"):
            mx, my = self.midpoint(pts)
            out.append(self.label(a["label"], my - 20, a.get("ls", MIN_U), "#c3c9d6", 600, x=mx))
        return "".join(out)

    def arrowhead(self, p0, p1, col, cls):
        ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
        return (f'<path class="{cls}" d="M0 0 L-16 -9 L-16 9 Z" fill="{col}" opacity="0" '
                f'transform="translate({p1[0]:.1f} {p1[1]:.1f}) rotate({ang:.1f})" />')

    @staticmethod
    def midpoint(pts):
        L = [math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]) for i in range(1, len(pts))]
        half, acc = sum(L) / 2, 0.0
        for i, l in enumerate(L):
            if acc + l >= half and l:
                r = (half - acc) / l
                return pts[i][0] + (pts[i + 1][0] - pts[i][0]) * r, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * r
            acc += l
        return pts[0]

    # ---------------------------------------------------------------- actions
    def act(self, x):
        getattr(self, "do_" + x["a"])(x, float(x["t"]))

    def do_in(self, x, t):
        a = self.actors[x["id"]]
        aid, k = self.aid(a), a["k"]
        js = self.js
        if k in ("icon", "art", "dots", "box"):
            js.append(f'    tl.fromTo("#{aid}", {{ opacity: 0, scale: 0.7, transformOrigin: "50% 50%" }}, {{ opacity: 1, scale: 1, duration: 0.55, ease: "back.out(1.6)" }}, {t:.2f});')
        else:
            js.append(f'    tl.fromTo("#{aid}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45, ease: "power2.out" }}, {t:.2f});')
        if k == "icon":
            js.append(f'    tl.fromTo("#{aid} .s0 .ic", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 1.0, ease: "power2.inOut" }}, {t + 0.05:.2f});')
            if ICONS.get(a.get("icon"), ICONS["spark"])[0]:  # some icons are line only
                js.append(f'    tl.fromTo("#{aid} .s0 .icf", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.6 }}, {t + 0.7:.2f});')
        elif k == "art":
            js += self.art_js(a, a.get("art", "mix"), 0, t)
        elif k == "figure":
            if a.get("_trace"):
                js += [f'    tl.set("#{aid} .im", {{ opacity: 0 }}, 0);',
                       f'    tl.to("#{aid} .tr path", {{ strokeDashoffset: 0, duration: 0.6, ease: "power1.inOut", stagger: {{ amount: 1.6 }} }}, {t + 0.2:.2f});',
                       f'    tl.to("#{aid} .im", {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, {t + 1.65:.2f});',
                       f'    tl.to("#{aid} .tr", {{ opacity: 0, duration: 0.5, ease: "power2.in" }}, {t + 1.95:.2f});']
            else:
                js.append(f'    tl.fromTo("#{aid} .im", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.7, ease: "power2.out" }}, {t + 0.15:.2f});')
            if not any(y["a"] == "mark" and y["id"] == a["id"] for y in a.get("_do", [])):
                for mi in range(len(a.get("marks") or [])):
                    self.do_mark({"id": a["id"], "i": mi}, t + 2.0 + 0.45 * mi)
        elif k == "box":
            pass
        elif k == "vessel":
            lv = a.get("level", 0) * a["h"]  # empty unless the actor says how full it starts; "fill" pours the rest
            js.append(f'    tl.fromTo("#{aid} .ves", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.8, ease: "power2.inOut" }}, {t:.2f});')
            if lv:
                js.append(f'    tl.fromTo("#{aid} .lq", {{ attr: {{ y: {a["h"] / 2:.1f}, height: 0 }} }}, {{ attr: {{ y: {a["h"] / 2 - lv:.1f}, height: {lv:.1f} }}, duration: 1.1, ease: "power2.out" }}, {t + 0.5:.2f});')
            self.state[a["id"]] = a.get("level", 0)
        elif k == "dots":
            js.append(f'    tl.fromTo("#{aid} .d", {{ scale: 0, transformOrigin: "50% 50%" }}, {{ scale: 1, duration: 0.4, ease: "back.out(2)", stagger: {{ amount: 0.6 }} }}, {t:.2f});')
        elif k == "text":
            js.append(f'    tl.fromTo("#{aid}", {{ y: 16 }}, {{ y: 0, duration: 0.6, ease: "expo.out", immediateRender: false }}, {t:.2f});')
        elif k == "num":
            cj = A.count_js(f"#{aid} .nv", str(a["v"]), t + 0.1, 1.0, "expo.out")
            if cj:
                js.append(cj)
        elif k == "bar":
            hv = self.bar_h(a)
            js += [f'    tl.fromTo("#{aid} .br", {{ attr: {{ y: 0, height: 0 }} }}, {{ attr: {{ y: {-hv:.1f}, height: {hv:.1f} }}, duration: {1.0 if a.get("hi") else 0.7}, ease: "power2.out" }}, {t + 0.1:.2f});',
                   f'    tl.fromTo("#{aid} .bv", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.4 }}, {t + 0.7:.2f});']
        elif k == "line":
            if not a.get("dash"):
                js.append(f'    tl.fromTo("#{aid} .ln", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: {x.get("dur", 0.9)}, ease: "power2.inOut" }}, {t:.2f});')
            if a.get("arrow"):
                js.append(f'    tl.fromTo("#{aid} .ah", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25 }}, {t + x.get("dur", 0.9) - 0.1:.2f});')

    def do_out(self, x, t):
        aid = self.aid(self.actors[x["id"]])
        self.js.append(f'    tl.to("#{aid}", {{ opacity: 0, duration: {x.get("dur", 0.45)}, ease: "power2.in" }}, {t:.2f});')

    def do_move(self, x, t):
        a = self.actors[x["id"]]
        aid = self.aid(a)
        dx0, dy0 = self.pos[a["id"]]
        cx, cy = (0, 0) if a["k"] == "line" else (a.get("x", 0), a.get("y", 0))
        if a["k"] == "bar":
            cy = a.get("y", 0)
        dx, dy = x["to"][0] - cx, x["to"][1] - cy
        self.pos[a["id"]] = (dx, dy)
        self.js.append(f'    tl.fromTo("#{aid}-mv", {{ attr: {{ transform: "translate({dx0:.1f} {dy0:.1f})" }} }}, '
                       f'{{ attr: {{ transform: "translate({dx:.1f} {dy:.1f})" }}, duration: {x.get("dur", 1.2)}, ease: "power2.inOut", immediateRender: false }}, {t:.2f});')

    def do_flow(self, x, t):
        pts = x["path"]
        col = self.col(x.get("tone"), "air")
        n = int(x.get("n", 9))
        L = [math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]) for i in range(1, len(pts))]
        tot = max(1.0, sum(L))
        dur = x.get("dur") or max(1.2, self.d - t - 0.3)
        travel = max(0.9, tot / 230)  # one particle crosses the path in ~travel s
        loops = max(1.0, dur / travel)
        fid = self.uid("f")
        dd = "M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in pts)
        dots = "".join(f'<circle cx="{pts[0][0]:.1f}" cy="{pts[0][1]:.1f}" r="{x.get("r", 6)}" fill="{col}" opacity="0" />' for _ in range(n))
        lab = ""
        if x.get("label"):
            lab = self.label(x["label"], pts[0][1] - 22, 19, col, 700, x=pts[0][0])
        self.back.append(f'<g id="{fid}" opacity="0"><path d="{dd}" fill="none" stroke="{col}" stroke-opacity="0.28" stroke-width="3" stroke-dasharray="6 9" stroke-linecap="round" />{lab}</g>')
        self.front.append(f'<g id="{fid}-p">{dots}</g>')
        self.js += [f'    tl.to("#{fid}", {{ opacity: 1, duration: 0.4 }}, {t:.2f});',
                    f'    (() => {{ const P = {json.dumps([[round(p[0], 1), round(p[1], 1)] for p in pts])}; const L = {json.dumps([round(v, 2) for v in L])}; const tot = {tot:.2f}; '
                    f'const els = document.querySelectorAll("#{fid}-p circle"); const n = els.length; const o = {{ p: 0 }}; '
                    f'const put = () => {{ els.forEach((el, i) => {{ let q = o.p * {loops:.3f} - i / n; '
                    f'if (q < 0 || o.p <= 0) {{ el.setAttribute("opacity", "0"); return; }} q = q % 1; let s = q * tot, k = 0; '
                    f'while (k < L.length - 1 && s > L[k]) {{ s -= L[k]; k += 1; }} const r = L[k] ? Math.min(1, s / L[k]) : 0; '
                    f'el.setAttribute("cx", (P[k][0] + (P[k + 1][0] - P[k][0]) * r).toFixed(1)); el.setAttribute("cy", (P[k][1] + (P[k + 1][1] - P[k][1]) * r).toFixed(1)); '
                    f'el.setAttribute("opacity", Math.min(1, q * 8, (1 - q) * 8).toFixed(2)); }}); }}; '
                    f'tl.fromTo(o, {{ p: 0 }}, {{ p: 1, duration: {dur:.2f}, ease: "none", immediateRender: false, onUpdate: put }}, {t:.2f}); }})();']

    def do_morph(self, x, t):
        a = self.actors[x["id"]]
        aid = self.aid(a)
        i0 = self.state[a["id"]]
        i1 = i0 + 1
        self.state[a["id"]] = i1
        lab = x.get("label", a.get("label"))
        a["label"] = lab
        if a["k"] == "icon":
            self.inject(f"<!--A:{aid}-->", self.icon_state(x["icon"], a.get("s", 110), a, lab, i1))
        else:
            self.inject(f"<!--A:{aid}-->", self.art_state(x["art"], a, lab, i1))
        self.js += [f'    tl.to("#{aid} .s{i0}", {{ opacity: 0, scale: 0.6, transformOrigin: "50% 50%", duration: 0.35, ease: "power3.in" }}, {t:.2f});',
                    f'    tl.fromTo("#{aid} .s{i1}", {{ opacity: 0, scale: 0.6, transformOrigin: "50% 50%" }}, {{ opacity: 1, scale: 1, duration: 0.55, ease: "back.out(1.6)" }}, {t + 0.3:.2f});']
        if a["k"] == "icon":
            self.js.append(f'    tl.fromTo("#{aid} .s{i1} .ic", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.9, ease: "power2.inOut" }}, {t + 0.3:.2f});')
        else:
            self.js += self.art_js(a, x["art"], i1, t + 0.3)

    def inject(self, mark, html):
        """Put html at a marker left in an actor's markup: A (inside the actor) or M (inside its mover, unscaled)."""
        for layer in (self.body, self.back):
            for i, s in enumerate(layer):
                if mark in s:
                    layer[i] = s.replace(mark, html + mark, 1)
                    return

    def do_fill(self, x, t):
        a = self.actors[x["id"]]
        aid = self.aid(a)
        lv = x["level"] * a["h"]
        self.state[a["id"]] = x["level"]
        self.js.append(f'    tl.to("#{aid} .lq", {{ attr: {{ y: {a["h"] / 2 - lv:.1f}, height: {lv:.1f} }}, duration: {x.get("dur", 1.4)}, ease: "power1.inOut" }}, {t:.2f});')

    def do_pulse(self, x, t):
        aid = self.aid(self.actors[x["id"]])
        self.js += [f'    tl.fromTo("#{aid}-ring", {{ opacity: 0.9, scale: 0.92, transformOrigin: "50% 50%" }}, {{ opacity: 0, scale: 1.35, duration: 0.8, ease: "power2.out", immediateRender: false }}, {t:.2f});',
                    f'    tl.fromTo("#{aid}", {{ scale: 1 }}, {{ scale: 1.08, duration: 0.25, ease: "power2.out", yoyo: true, repeat: 1, transformOrigin: "50% 50%", immediateRender: false }}, {t:.2f});']

    def do_cross(self, x, t):
        a = self.actors[x["id"]]
        aid = self.aid(a)
        cx, cy, hw, hh = self.box_of(a)
        ox, oy = (cx, cy) if a["k"] == "line" else (cx - a.get("x", 0), cy - a.get("y", 0))
        r = min(hw, hh, 90) * 0.9 + 10
        cid = self.uid("x")
        lab = self.label(x.get("label"), oy + hh + 30, 22, RED, 800, x=ox) if x.get("label") else ""
        self.inject(f"<!--M:{aid}-->", (
                        f'<g id="{cid}"><path class="xl" d="M{ox - r:.1f} {oy - r:.1f} L{ox + r:.1f} {oy + r:.1f}" stroke="{RED}" stroke-width="9" stroke-linecap="butt" fill="none" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" />'
                        f'<path class="xl" d="M{ox + r:.1f} {oy - r:.1f} L{ox - r:.1f} {oy + r:.1f}" stroke="{RED}" stroke-width="9" stroke-linecap="butt" fill="none" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" />'
                        f'<g class="xt" opacity="0">{lab}</g></g>'))
        self.js += [f'    tl.to("#{aid}", {{ opacity: 0.35, duration: 0.4 }}, {t:.2f});',
                    f'    tl.fromTo("#{cid} .xl", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.5, ease: "power2.inOut" }}, {t + 0.1:.2f});',
                    f'    tl.fromTo("#{cid} .xt", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, {t + 0.5:.2f});']

    def do_link(self, x, t):
        fa, ta = self.actors[x["from"]], self.actors[x["to"]]
        x0, y0, hw0, hh0 = self.where(fa)
        x1, y1, hw1, hh1 = self.where(ta)
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy) or 1

        def trim(hw, hh):  # distance from a box's centre to its edge along the link, plus a margin
            ux, uy = abs(dx) / dist, abs(dy) / dist
            return min(hw / ux if ux else 1e9, hh / uy if uy else 1e9) + 10

        def drop(a):  # the name under an icon or drawing: a link leaving downwards starts below it
            return 44 if a.get("label") and a["k"] in ("icon", "art", "dots", "vessel") else 0
        a0 = trim(hw0, hh0 + (drop(fa) if dy > 0 else 0))
        a1 = trim(hw1, hh1 + (drop(ta) if dy < 0 else 0))
        if a0 + a1 >= dist - 12:
            a0 = a1 = max(0.0, (dist - 12) / 2)
        p0 = (x0 + dx / dist * a0, y0 + dy / dist * a0)
        p1 = (x1 - dx / dist * a1, y1 - dy / dist * a1)
        col = self.col(x.get("tone"), "muted")
        lid = self.uid("l")
        lab = ""
        if x.get("label"):
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            lab = f'<g class="lt" opacity="0">{self.label(x["label"], my - 18, MIN_U, "#c3c9d6", 600, x=mx)}</g>'
        self.back.append(f'<g id="{lid}"><path class="lk" d="M{p0[0]:.1f} {p0[1]:.1f} L{p1[0]:.1f} {p1[1]:.1f}" stroke="{col}" stroke-width="3" fill="none" '
                         f'stroke-linecap="butt" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" />{self.arrowhead(p0, p1, col, "ah")}{lab}</g>')
        d = x.get("dur", 0.6)
        self.js += [f'    tl.fromTo("#{lid} .lk", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: {d}, ease: "power2.inOut" }}, {t:.2f});',
                    f'    tl.fromTo("#{lid} .ah", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.2 }}, {t + d - 0.1:.2f});']
        if lab:
            self.js.append(f'    tl.fromTo("#{lid} .lt", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, {t + d * 0.6:.2f});')

    def do_mark(self, x, t):
        a = self.actors[x["id"]]
        aid, i = self.aid(a), int(x["i"])
        if (a["id"], i) in self.marks_done:
            return
        self.marks_done.add((a["id"], i))
        self.js += [f'    tl.fromTo("#{aid} .mk{i}", {{ opacity: 0, scale: 0.3, transformOrigin: "50% 50%" }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.7)" }}, {t:.2f});',
                    f'    tl.fromTo("#{aid} .mr{i}", {{ opacity: 0.9, scale: 1, transformOrigin: "50% 50%" }}, {{ opacity: 0, scale: 2.4, duration: 0.7, ease: "power2.out", immediateRender: false }}, {t + 0.1:.2f});']

    def do_zoom(self, x, t):
        tx0, ty0, s0 = self.cam
        if x.get("reset"):
            tx, ty, s = 0.0, 0.0, 1.0
        else:
            bx, by, bw, bh = x["box"]
            s = min(VW / bw, VH / bh, 2.4) * 0.94
            tx, ty = VW / 2 - s * (bx + bw / 2), VH / 2 - s * (by + bh / 2)
        self.cam = (tx, ty, s)
        self.js.append(f'    tl.fromTo("#{self.sid}-cam", {{ attr: {{ transform: "translate({tx0:.1f} {ty0:.1f}) scale({s0:.4f})" }} }}, '
                       f'{{ attr: {{ transform: "translate({tx:.1f} {ty:.1f}) scale({s:.4f})" }}, duration: {x.get("dur", 1.3)}, ease: "power2.inOut", immediateRender: false }}, {t:.2f});')

    # ---------------------------------------------------------------- compile
    def compile(self, step):
        actors, dos = step["actors"], sorted(step.get("do") or [], key=lambda y: y["t"])
        for a in actors:
            a = dict(a)
            a["_do"] = dos
            self.actor(a)
        named = {y["id"] for y in dos if y["a"] == "in"}
        auto = [a["id"] for a in actors if a["id"] not in named]
        span = min(self.d * 0.55, 0.45 * max(1, len(auto)))
        for j, aid in enumerate(auto):  # actors with no 'in' of their own come on in order, early
            self.do_in({"a": "in", "id": aid}, 0.8 + (span * j / max(1, len(auto) - 1) if len(auto) > 1 else 0))
        for y in dos:
            self.act(y)
        grad = (f'<linearGradient id="{self.sid}-lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{self.pal[0]}" />'
                f'<stop offset="0.55" stop-color="{self.pal[1]}" /><stop offset="1" stop-color="{self.pal[2]}" /></linearGradient>')
        grid = (f'<pattern id="{self.sid}-grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0 L0 0 L0 40" fill="none" '
                f'stroke="rgba(255,255,255,0.045)" stroke-width="1" /></pattern>')
        svg = (f'<svg id="{self.sid}-svg" viewBox="{VX0:.2f} 0 {VBW:.2f} {VH}" width="{PW}" height="{PH}" style="position: absolute; left: 0; top: 0; '
               f'font-family: NotoKR, sans-serif; overflow: hidden">'
               f'<defs>{grad}{grid}{"".join(self.defs)}</defs>'
               f'<rect x="{VX0:.2f}" y="0" width="{VBW:.2f}" height="{VH}" fill="url(#{self.sid}-grid)" />'
               f'<g id="{self.sid}-cam" transform="translate(0 0) scale(1)">{"".join(self.back)}{"".join(self.body)}{"".join(self.front)}</g></svg>')
        return svg, self.js


# ====================================================================== scenes
def step_scene(c, pal, steps, i, d):
    st = steps[i]
    sid = st["_sid"]
    bar, bjs = step_bar(sid, steps, i, d)
    stage = Stage(sid, pal, c, d)
    svg, sjs = stage.compile(st)
    svg = re.sub(r"<!--[AM]:[^>]*-->", "", svg)  # the compiler's insertion points
    title = st["title"]
    tsize = fit(title.replace("|", ""), 54, 1680)
    key = st.get("key") or ""
    ksize = fit(key, 29, 1680)
    schematic = not any(a["k"] == "figure" for a in st["actors"])
    src = st.get("src") or ""
    while src and em_width(src) > 34:  # the credit line stays one short chip
        src = src[:-2].rstrip() + "…" if not src.endswith("…") else src[:-3].rstrip() + "…"
    css = f"""    #{sid}-eye {{ position: absolute; left: 120px; top: 200px; font-size: 28px; font-weight: 700; letter-spacing: 0.04em; color: {pal[0]}; white-space: nowrap; }}
    #{sid}-eye .no {{ font-family: "PlexMono", "NotoKR"; color: {MUTED}; margin-left: 14px; }}
    #{sid}-title {{ position: absolute; left: 118px; top: 238px; font-size: {tsize}px; font-weight: 800; letter-spacing: -0.03em; white-space: nowrap; overflow: hidden; padding-bottom: 0.1em; line-height: 1.2; }}
    #{sid}-title .tm {{ display: inline-block; }}
    #{sid}-key {{ position: absolute; left: 120px; top: {238 + tsize * 1.22 + 2:.0f}px; font-size: {ksize}px; font-weight: 500; color: #c3c9d6; white-space: nowrap; }}
    #{sid}-panel {{ position: absolute; left: {PX}px; top: {PY}px; width: {PW}px; height: {PH}px; border-radius: 26px; overflow: hidden;
      background: {PANEL}; border: 1px solid rgba(255, 255, 255, 0.07); }}
    #{sid}-meta {{ position: absolute; right: 120px; top: 198px; display: flex; gap: 12px; white-space: nowrap; }}
    #{sid}-meta span {{ padding: 0 14px; border-radius: 16px; font-size: 28px; font-weight: 600; color: #aeb5c4; border: 1px solid rgba(255, 255, 255, 0.16); }}
"""
    no = f"{i + 1:02d} / {len(steps):02d}"
    body = f"""{bar}
      <div id="{sid}-eye">{E(st["g"])}<span class="no">{no}</span></div>
      <div id="{sid}-title"><span class="tm">{gtext(title)}</span></div>
      <div id="{sid}-key">{E(key)}</div>
      <div id="{sid}-panel">{svg}</div>
      <div id="{sid}-meta">{'<span>모식도</span>' if schematic else ''}{f'<span>출처 · {E(src)}</span>' if src else ''}</div>"""
    js = bjs + [f'    tl.fromTo("#{sid}-eye", {{ opacity: 0, x: -14 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }}, 0.15);',
                f'    tl.fromTo("#{sid}-title .tm", {{ yPercent: 105 }}, {{ yPercent: 0, duration: 0.75, ease: "expo.out" }}, 0.22);',
                f'    tl.fromTo("#{sid}-key", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }}, 0.5);',
                f'    tl.fromTo("#{sid}-panel", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }}, 0.3);']
    if schematic or src:
        js.append(f'    tl.fromTo("#{sid}-meta", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5 }}, 0.9);')
    return scene(sid, pal, d, body, js + sjs, css)


SPEC_HEADS = ["기술분야", "배경기술", "해결하려는 과제", "과제의 해결 수단", "발명의 효과", "발명을 실시하기 위한 구체적인 내용"]


def cover(c, pal, steps, d=COVER):
    sid = "m0"
    a, b, cc = pal
    name = c["name"]
    na, nb = (name.split("|", 1) + [""])[:2] if "|" in name else (name, "")
    nsize = fit(na + nb, 128, 880)
    title = c["title"]
    tsize = 28 if len(title) <= 48 else 24
    groups = []
    for s in steps:
        if s["g"] not in groups:
            groups.append(s["g"])
    chip_w = [em_width(g) * 28 + 44 for g in groups]
    k = min(1.0, 920 / (sum(chip_w) + 34 * (len(groups) - 1)))
    chips, x = [], 900
    for gi, (g, w) in enumerate(zip(groups, chip_w)):
        chips.append((g, x, w * k))
        x += w * k + 34 * k
    heads = "".join(
        f'<div class="mh" id="m0-h{i}" data-layout-ignore><b>【{E(h)}】</b><i style="width: {300 + (i * 67) % 140}px"></i><i style="width: {220 + (i * 41) % 180}px"></i></div>'
        for i, h in enumerate(SPEC_HEADS))
    chip_html = "".join(
        f'<div class="mc" id="m0-c{i}" style="left: {x:.0f}px; width: {w:.0f}px; font-size: {28 * k:.0f}px">{E(g)}</div>'
        + (f'<div class="ma" id="m0-a{i}" style="left: {x + w + 6 * k:.0f}px">›</div>' if i < len(chips) - 1 else "")
        for i, (g, x, w) in enumerate(chips))
    css = f"""    #m0-paper {{ position: absolute; left: 200px; top: 150px; width: 580px; height: 790px; border-radius: 12px; background: #f3f1ea;
      box-shadow: 0 40px 120px rgba(0, 0, 0, 0.55); padding: 44px 46px; color: #1b1f29; overflow: hidden; }}
    #m0-no {{ font-size: 19px; font-weight: 600; color: #6b6f7a; letter-spacing: 0.02em; white-space: nowrap; }}
    #m0-ti {{ margin-top: 14px; font-size: {tsize}px; font-weight: 800; line-height: 1.4; letter-spacing: -0.02em; word-break: keep-all; max-height: {tsize * 1.4 * 3:.0f}px; overflow: hidden; }}
    #m0-rule {{ margin: 22px 0 10px; height: 2px; background: #1b1f29; opacity: 0.8; transform-origin: 0 50%; }}
    .mh {{ margin-top: 18px; }}
    .mh b {{ display: block; font-size: 20px; font-weight: 800; color: #1b1f29; white-space: nowrap; }}
    .mh i {{ display: block; height: 9px; margin-top: 10px; border-radius: 5px; background: #cfccc2; transform-origin: 0 50%; }}
    #m0-eye {{ position: absolute; left: 900px; top: 252px; font-size: 28px; font-weight: 700; letter-spacing: 0.14em; color: {a}; white-space: nowrap; }}
    #m0-name {{ position: absolute; left: 896px; top: 312px; font-size: {nsize}px; font-weight: 800; letter-spacing: -0.02em; white-space: nowrap; line-height: 1.15; }}
    #m0-sub {{ position: absolute; left: 900px; top: {312 + nsize * 1.2 + 20:.0f}px; font-size: 40px; font-weight: 700; letter-spacing: -0.02em; white-space: nowrap; }}
    #m0-inst {{ position: absolute; left: 900px; top: {312 + nsize * 1.2 + 86:.0f}px; font-size: 28px; font-weight: 500; color: {MUTED}; white-space: nowrap; }}
    #m0-lead {{ position: absolute; left: 900px; top: 714px; font-size: 28px; font-weight: 600; color: {MUTED}; white-space: nowrap; }}
    .mc {{ position: absolute; top: 770px; height: 52px; line-height: 50px; text-align: center; border-radius: 26px; font-weight: 700; white-space: nowrap;
      color: #dfe4ee; background: {rgba(b, 0.2)}; border: 1px solid {rgba(b, 0.55)}; }}
    .ma {{ position: absolute; top: 770px; line-height: 50px; font-size: 30px; color: {MUTED}; }}
"""
    body = f"""      <div id="m0-paper">
        <div id="m0-no" data-layout-ignore>{E(c.get("patlabel", "등록특허"))} 제{E(c["regno"])}호 · 명세서</div>
        <div id="m0-ti">{E(title)}</div>
        <div id="m0-rule"></div>
        {heads}
      </div>
      <div id="m0-eye">명세서 애니메이션</div>
      <div id="m0-name">{E(na)}<span class="grad">{E(nb)}</span></div>
      <div id="m0-sub">{E(c["sub"])}</div>
      <div id="m0-inst">{E(c["institute"])}</div>
      <div id="m0-lead">명세서 순서대로 {len(steps)}단계로 봅니다</div>
      {chip_html}"""
    # the paper and its title are on screen from frame 0 (the thumbnail); the rest writes itself in
    js = ['    tl.fromTo("#m0-paper", { y: 36, rotation: -2 }, { y: 0, rotation: 0, duration: 1.0, ease: "expo.out" }, 0);',
          '    tl.fromTo("#m0-rule", { scaleX: 0 }, { scaleX: 1, duration: 0.6, ease: "power2.inOut" }, 0.8);',
          '    tl.fromTo("#m0-in .mh b", { opacity: 0, x: -10 }, { opacity: 1, x: 0, duration: 0.4, ease: "expo.out", stagger: 0.16 }, 1.0);',
          '    tl.fromTo("#m0-in .mh i", { scaleX: 0 }, { scaleX: 1, duration: 0.5, ease: "power2.out", stagger: 0.08 }, 1.1);',
          f'    tl.to("#m0-in .mh b", {{ color: "{b}", duration: 0.25, stagger: 0.14 }}, 2.3);',
          '    tl.fromTo("#m0-eye", { opacity: 0, x: -16 }, { opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }, 0.9);',
          '    tl.fromTo("#m0-name", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.8, ease: "expo.out" }, 1.1);',
          '    tl.fromTo(["#m0-sub", "#m0-inst"], { opacity: 0, y: 14 }, { opacity: 1, y: 0, duration: 0.6, ease: "expo.out", stagger: 0.15 }, 1.5);',
          '    tl.fromTo("#m0-lead", { opacity: 0 }, { opacity: 1, duration: 0.5 }, 3.0);']
    for i, (g, x, w) in enumerate(chips):  # each chapter chip flies out of the paper into the row
        hy = 150 + 44 + 70 + 18 + i % len(SPEC_HEADS) * 46
        t = 3.1 + 0.18 * i  # it shows only once clear of the paper: light on light would not read
        js += [f'    tl.fromTo("#m0-c{i}", {{ x: {300 - x:.0f}, y: {hy - 770:.0f}, scale: 0.6 }}, {{ x: 0, y: 0, scale: 1, duration: 0.75, ease: "power3.out" }}, {t:.2f});',
               f'    tl.fromTo("#m0-c{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3, ease: "none" }}, {t + 0.4:.2f});']
        if i < len(chips) - 1:
            js.append(f'    tl.fromTo("#m0-a{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, {3.7 + 0.18 * i:.2f});')
    js.append(f'    tl.to("#m0-paper", {{ x: -12, y: 6, rotation: -1, duration: {d - 1.2:.2f}, ease: "sine.inOut" }}, 1.1);')
    return scene(sid, pal, d, body, js, css)


def outro(c, pal, steps, d=OUTRO):
    sid = "m9"
    name = c["name"]
    na, nb = (name.split("|", 1) + [""])[:2] if "|" in name else (name, "")
    size = fit(na + nb, 150, 1500)
    bar, bjs = step_bar(sid, steps, len(steps), d)
    css = f"""    #m9-name {{ position: absolute; left: 0; right: 0; top: {300 - size * 0.4:.0f}px; text-align: center; font-size: {size}px; font-weight: 800; letter-spacing: -0.02em; white-space: nowrap; }}
    #m9-sub {{ position: absolute; left: 0; right: 0; top: 452px; text-align: center; font-size: 42px; font-weight: 700; letter-spacing: -0.02em; color: #e6e9f0; }}
    #m9-card {{ position: absolute; left: 460px; top: 580px; width: 1000px; height: 100px; border-radius: 30px; background: rgba(255, 255, 255, 0.06);
      border: 1px solid rgba(255, 255, 255, 0.14); display: flex; align-items: center; justify-content: space-between; padding: 0 60px; }}
    #m9-card .k {{ font-size: 32px; font-weight: 600; color: {MUTED}; white-space: nowrap; }}
    #m9-card .v {{ font-size: {fit(contact(c), 44, 860 - em_width(contact_label(c)) * 32 - 40)}px; font-weight: 800; letter-spacing: -0.02em; white-space: nowrap; }}
    #m9-meta {{ position: absolute; left: 0; right: 0; top: 760px; text-align: center; font-size: 28px; font-weight: 500; color: {MUTED}; }}
    #m9-disc {{ position: absolute; left: 0; right: 0; top: 840px; text-align: center; font-size: 28px; font-weight: 500; color: #6e7384; }}
"""
    meta = f'{E(c.get("patlabel", "등록특허"))} 제{E(c["regno"])}호' + (" · " + E(holder_line(c)) if holder_line(c) else "")
    body = f"""{bar}
      <div id="m9-name">{E(na)}<span class="grad">{E(nb)}</span></div>
      <div id="m9-sub">{E(c["sub"])}</div>
      <div id="m9-card"><span class="k">{E(contact_label(c))}</span><span class="v grad">{E(contact(c))}</span></div>
      <div id="m9-meta">{meta}</div>
      <div id="m9-disc">{E(disclaimer(c))}</div>"""
    js = bjs + ['    tl.fromTo("#m9-in .mpl", { opacity: 0.4 }, { opacity: 1, duration: 0.4, stagger: 0.05 }, 0.2);',
                '    tl.fromTo("#m9-name", { opacity: 0, scale: 1.08 }, { opacity: 1, scale: 1, duration: 0.9, ease: "expo.out" }, 0.6);',
                '    tl.fromTo("#m9-sub", { opacity: 0, y: 14 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }, 1.0);',
                '    tl.fromTo("#m9-card", { opacity: 0, scale: 0.94 }, { opacity: 1, scale: 1, duration: 0.7, ease: "expo.out" }, 1.4);',
                '    tl.fromTo(["#m9-meta", "#m9-disc"], { opacity: 0 }, { opacity: 1, duration: 0.7, stagger: 0.2 }, 1.7);',
                f'    tl.to("#m9-in", {{ opacity: 0, duration: 0.8, ease: "power2.in" }}, {d - 0.9:.2f});']
    return scene(sid, pal, d, body, js, css)


# ====================================================================== storyboard from the content's own fields
def clamp(v, lo, hi):
    return round(max(lo, min(hi, v)), 1)


def ring_xy(n, cx=480, cy=250, rx=350, ry=175, start=-90):
    return [(cx + rx * math.cos(math.radians(start + 360 * i / n)), cy + ry * math.sin(math.radians(start + 360 * i / n))) for i in range(n)]


def auto_steps(c):
    """The storyboard of a content without an `anim` block, in the same schema (and through the same compiler).
    Each step's file name ends in a narration section word, so its line comes from the content's `narration`."""
    steps = []
    anatomy = c["proof"].get("kind") == "anatomy"
    # 1 — the means: the patent's hero in the middle, its four key specs around it
    chips = c["chips"][:4]
    acts = [{"id": "hero", "k": "icon", "icon": c.get("hero", "spark"), "x": 480, "y": 245, "s": 160}]
    spots = [(175, 130), (175, 370), (785, 130), (785, 370)]
    dos = [{"t": 0.8, "a": "in", "id": "hero"}]
    for j, (ch, (x, y)) in enumerate(zip(chips, spots)):
        acts.append({"id": f"c{j}", "k": "box", "x": x, "y": y, "w": 270, "h": 100, "label": ch["k"], "sub": (ch["v"] + " " + ch.get("u", "")).strip(), "tone": "b"})
        dos += [{"t": 1.7 + 0.55 * j, "a": "in", "id": f"c{j}"}, {"t": 1.75 + 0.55 * j, "a": "link", "from": "hero", "to": f"c{j}"}]
    dos.append({"t": 4.3, "a": "pulse", "id": "hero"})
    steps.append({"g": "해결 수단", "nm": "핵심 구성", "title": c["headline"], "key": c["sub"], "src": "청구범위 · 발명의 설명",
                  "dur": 8.0, "actors": acts, "do": dos, "_file": "summary"})
    # 2 — the embodiment: the process (journey illustrations when the signature has them), a material flowing through
    sg = c.get("signature") or {}
    if sg.get("type") == "journey" and sg.get("stages"):
        items = [{"art": s["key"], "n": s["n"],
                  "v": (f'{s["t"][0]}–{s["t"][1]}°C' if s.get("t") else s.get("label", ""))} for s in sg["stages"]]
    else:
        ics = process_icons(c)
        items = [{"icon": ic, "n": s["n"], "v": (s["big"] + s.get("u", "")) if is_value(s.get("big", "")) else ""}
                 for ic, s in zip(ics, c["process"]["steps"])]
    n = len(items)
    xs = [80 + 800 * i / (n - 1) for i in range(n)] if n > 1 else [480]
    gap = xs[1] - xs[0] if n > 1 else 400
    acts = [{"id": "track", "k": "line", "pts": [[xs[0], 410], [xs[-1], 410]], "tone": "muted", "w": 3}]
    dur = clamp(3.6 + 1.6 * n, 9, 13)
    dos = [{"t": 0.7, "a": "in", "id": "track", "dur": 1.0}]
    for i, (it, x) in enumerate(zip(items, xs)):
        ls = min(24, gap * 0.94 / max(1.0, em_width(it["n"])))
        if "art" in it:
            acts.append({"id": f"s{i}", "k": "art", "art": it["art"], "x": x, "y": 215, "s": min(230, gap * 1.05), "label": it["n"], "ls": ls})
        else:
            acts.append({"id": f"s{i}", "k": "icon", "icon": it["icon"], "x": x, "y": 205, "s": min(120, gap * 0.62), "label": it["n"], "ls": ls})
        acts.append({"id": f"n{i}", "k": "dots", "x": x, "y": 410, "w": 22, "h": 22, "n": 1, "r": 8, "tone": "b"})
        t = 1.1 + (dur - 3.4) * i / max(1, n - 1) if n > 1 else 1.2
        dos += [{"t": round(t, 2), "a": "in", "id": f"s{i}"}, {"t": round(t + 0.1, 2), "a": "in", "id": f"n{i}"}]
        if it["v"]:
            vs = min(26, gap * 0.9 / max(1.0, em_width(it["v"])))
            acts.append({"id": f"v{i}", "k": "text", "text": it["v"], "x": x, "y": 52, "size": vs, "tone": "a"})
            dos.append({"t": round(t + 0.35, 2), "a": "in", "id": f"v{i}"})
    if n > 1:
        dos.append({"t": 1.3, "a": "flow", "path": [[xs[0], 410], [xs[-1], 410]], "tone": "a", "n": 6, "r": 5})
    steps.append({"g": "실시예", "nm": "작동 순서" if anatomy else "공정 단계", "title": c["process"]["title"], "key": c["process"].get("note", ""),
                  "src": "발명을 실시하기 위한 구체적인 내용", "dur": dur, "actors": acts, "do": dos, "_file": "process"})
    # 3 — the drawing: the anatomy figure with its numerals and the parts list, else up to two figures inked in
    if anatomy:
        pr = c["proof"]
        parts = pr.get("parts", [])[:6]
        marks = [{"x": p["x"], "y": p["y"], "ref": str(p.get("ref", i + 1))} for i, p in enumerate(parts) if "x" in p and "y" in p]
        acts = [{"id": "fig", "k": "figure", "fn": pr["figure"], "x": 290, "y": 245, "w": 540, "h": 460, "marks": marks}]
        dos = [{"t": 0.7, "a": "in", "id": "fig"}]
        mi = 0
        for i, p in enumerate(parts):
            ref = str(p.get("ref", ""))
            acts.append({"id": f"p{i}", "k": "box", "x": 790, "y": 56 + i * (388 / max(1, len(parts) - 1) if len(parts) > 1 else 0) + (194 if len(parts) == 1 else 0),
                         "w": 330, "h": 62, "label": (ref + "  " if ref else "") + p["n"], "tone": "b", "ls": 22})
            t = 2.6 + 0.75 * i
            dos.append({"t": round(t, 2), "a": "in", "id": f"p{i}"})
            if "x" in p and "y" in p:
                dos.append({"t": round(t, 2), "a": "mark", "id": "fig", "i": mi})
                mi += 1
        steps.append({"g": "도면", "nm": "구성", "title": pr.get("title") or "장치의 |구성", "key": pr.get("figcap", ""),
                      "src": (c.get("source") or "명세서 도면").replace("자료: ", ""),
                      "dur": clamp(3.4 + 0.8 * len(parts), 8, 9.5), "actors": acts, "do": dos, "_file": "proof"})
    else:
        figs = pick_figures(c, 2)
        if figs:
            boxes = [(480, 245, 660, 450)] if len(figs) == 1 else [(245, 245, 430, 440), (715, 245, 430, 440)]
            acts = [{"id": f"f{i}", "k": "figure", "fn": f["file"], "x": x, "y": y, "w": w, "h": h} for i, (f, (x, y, w, h)) in enumerate(zip(figs, boxes))]
            dos = [{"t": 0.7 + 1.2 * i, "a": "in", "id": f"f{i}"} for i in range(len(figs))]
            steps.append({"g": "도면", "nm": "도면", "title": "명세서 |도면", "key": "", "src": "명세서 도면",
                          "dur": 7.0, "actors": acts, "do": dos, "_file": "figures"})
    # 4 — the effect: the embodiment's numbers as bars (control first, this patent last and slower), else the features
    if not anatomy:
        its = c["proof"].get("items", [])[:3]
        cols = [480] if len(its) == 1 else [240, 720] if len(its) == 2 else [160, 480, 800]
        cw = 300 if len(its) > 1 else 420
        acts, dos = [], []
        dur = clamp(3.4 + 2.6 * len(its), 8, 11.5)
        for j, (it, cx) in enumerate(zip(its, cols)):
            t = 0.9 + (dur - 3.2) * j / max(1, len(its))
            acts.append({"id": f"l{j}", "k": "text", "text": it["l"], "x": cx, "y": 30, "size": min(26, cw * 0.9 / max(1.0, em_width(it["l"]))), "tone": "ink"})
            acts.append({"id": f"b{j}", "k": "num", "v": it["big"], "u": it.get("u", ""), "x": cx, "y": 92, "size": 54, "tone": "a"})
            dos += [{"t": round(t, 2), "a": "in", "id": f"l{j}"}, {"t": round(t + 0.15, 2), "a": "in", "id": f"b{j}"}]
            bars = (it.get("bars") or [])[:3]
            if bars:
                m = it.get("max") or max(float(b["v"]) for b in bars) * 1.1 or 1
                bw = min(78, (cw - 30) / len(bars) - 18)
                pitch = max(bw + 26, cw / len(bars))  # each bar's name gets the whole of its share of the column
                bx = [cx + (k - (len(bars) - 1) / 2) * pitch for k in range(len(bars))]
                for k, (bb, x) in enumerate(zip(bars, bx)):
                    acts.append({"id": f"r{j}_{k}", "k": "bar", "x": x, "y": 410, "w": bw, "h": 220, "v": float(bb["v"]), "max": float(m),
                                 "t": bb.get("t") or f1(bb["v"]), "label": bb["l"], "hi": bool(bb.get("hi")),
                                 "ls": MIN_U, "lw": pitch - 14})
                    dos.append({"t": round(t + 0.5 + 0.25 * k + (0.3 if bb.get("hi") else 0), 2), "a": "in", "id": f"r{j}_{k}"})
            else:
                acts.append({"id": f"i{j}", "k": "icon", "icon": it.get("icon") or "chart", "x": cx, "y": 290, "s": 130})
                dos.append({"t": round(t + 0.5, 2), "a": "in", "id": f"i{j}"})
        steps.append({"g": "발명의 효과", "nm": "실험 결과", "title": "실시예로 확인한 |효과", "key": " · ".join(i["l"] for i in its),
                      "src": (c.get("source") or "명세서 실시예").replace("자료: ", ""), "dur": dur, "actors": acts, "do": dos, "_file": "proof"})
    else:
        f = c["features"]
        acts, dos = [], []
        for j, tl in enumerate(f["tiles"][:6]):
            x, y = 170 + (j % 3) * 310, 140 + (j // 3) * 200
            acts.append({"id": f"t{j}", "k": "box", "x": x, "y": y, "w": 280, "h": 150, "label": tl["v"], "sub": tl["l"], "tone": "b" if j % 2 else "a", "ls": 30})
            dos.append({"t": round(0.9 + 0.45 * j, 2), "a": "in", "id": f"t{j}"})
        steps.append({"g": "발명의 효과", "nm": "효과", "title": f.get("title") or "발명의 |효과", "key": f"{f['big']['l']} · {f['big']['s']}",
                      "src": "발명의 효과", "dur": 7.5, "actors": acts, "do": dos, "_file": "features"})
    # 5 — the use: the hero in the middle, the five applications around it, the ones in the claims pulsing last
    apps = c["apps"][:5]
    acts = [{"id": "hub", "k": "icon", "icon": c.get("hero", "spark"), "x": 480, "y": 240, "s": 120}]
    dos = [{"t": 0.8, "a": "in", "id": "hub"}]
    for j, ((x, y), ap) in enumerate(zip(ring_xy(len(apps), 480, 236, 350, 160, -90 + 180 / max(1, len(apps))), apps)):
        acts.append({"id": f"a{j}", "k": "icon", "icon": ap["icon"], "x": x, "y": y, "s": 84, "label": ap["n"], "ls": min(24, 220 / max(1.0, em_width(ap["n"])))})
        dos += [{"t": round(1.5 + 0.5 * j, 2), "a": "in", "id": f"a{j}"}, {"t": round(1.55 + 0.5 * j, 2), "a": "link", "from": "hub", "to": f"a{j}"}]
    claim = [j for j, ap in enumerate(apps) if ap.get("claim")]
    for k, j in enumerate(claim):
        dos.append({"t": round(4.4 + 0.3 * k, 2), "a": "pulse", "id": f"a{j}"})
    steps.append({"g": "산업 이용", "nm": "활용 분야", "title": "활용 |분야", "key": " · ".join(ap["n"] for ap in apps),
                  "src": "청구범위 · 발명의 효과" if claim else "발명의 효과", "dur": 7.5, "actors": acts, "do": dos, "_file": "apps"})
    return steps


def storyboard(c):
    """The steps of this video: the authored `anim` block, else auto_steps. Each gets its scene id and file name."""
    if c.get("anim"):
        steps = [dict(s) for s in c["anim"]["steps"]]
        for i, s in enumerate(steps):
            s.setdefault("dur", 8.0)
            s["_file"] = f"st{i + 1}"
    else:
        steps = auto_steps(c)
    for i, s in enumerate(steps):
        s["_sid"] = f"m{i + 1}"
    return steps


def slots_for(c):
    """(sid, file, start, duration) of every scene and the total: cover, the steps, the ending, 0.5 s overlaps."""
    steps = storyboard(c)
    seq = [("m0", "m0-cover", COVER)] + [(s["_sid"], f'{s["_sid"]}-{s["_file"]}', float(s["dur"])) for s in steps] + [("m9", "m9-outro", OUTRO)]
    out, t = [], 0.0
    for sid, f, du in seq:
        out.append((sid, f, round(t, 2), du))
        t += du - OVERLAP
    return out, round(t + OVERLAP, 2), steps


def build(path):
    c = clean_steps(json.load(open(path, encoding="utf-8")))
    errs = anim_problems(c)
    if errs:
        raise ValueError("anim: " + " / ".join(errs[:3]))
    pal = PALETTES.get(c.get("palette", "blue"), PALETTES["blue"])
    slug = f'{int(c["order"]):03d}-{c["appno"]}'
    out = os.path.join(ROOT, "videos_m", slug)
    if os.path.isdir(os.path.join(out, "compositions")):  # a storyboard with fewer steps must not leave old scenes behind
        for f in os.listdir(os.path.join(out, "compositions")):
            os.remove(os.path.join(out, "compositions", f))
    os.makedirs(os.path.join(out, "compositions"), exist_ok=True)
    os.makedirs(os.path.join(out, "assets", "fig"), exist_ok=True)
    for sub in ("fonts", "sfx"):
        dst = os.path.join(out, "assets", sub)
        if os.path.isdir(os.path.join(ROOT, "assets", sub)) and (sub != "fonts" or not os.path.exists(dst)):
            shutil.copytree(os.path.join(ROOT, "assets", sub), dst, dirs_exist_ok=True)
    slots, total, steps = slots_for(c)
    figs = {a["fn"] for s in steps for a in s["actors"] if a["k"] == "figure"}
    for fn in figs:
        shutil.copy(os.path.join(ROOT, "data", "patents", c["appno"], fn), os.path.join(out, "assets", "fig", fn))
    copy_figures(c, out)
    for fn in ("package.json", "hyperframes.json"):
        s = open(os.path.join(ROOT, "template", fn), encoding="utf-8").read().replace("__SLUG__", slug + "-m")
        open(os.path.join(out, fn), "w", encoding="utf-8").write(s)
    scenes = {"m0": lambda: cover(c, pal, steps), "m9": lambda: outro(c, pal, steps)}
    for i, s in enumerate(steps):
        scenes[s["_sid"]] = (lambda i=i, s=s: step_scene(c, pal, steps, i, float(s["dur"])))
    for sid, f, st, du in slots:
        open(os.path.join(out, "compositions", f + ".html"), "w", encoding="utf-8").write(scenes[sid]())
    keep = (A.SLOTS, A.TOTAL)
    A.SLOTS, A.TOTAL = slots, total
    try:
        open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(A.index(c))
    finally:
        A.SLOTS, A.TOTAL = keep
    gsapjs.install(out, ROOT)
    print(slug, f"built (M · {'anim' if c.get('anim') else 'auto'} · {len(steps)} steps · {total}s)")
    return out


if __name__ == "__main__":
    import postprocess
    for p in sys.argv[1:]:
        postprocess.run(build(p))
