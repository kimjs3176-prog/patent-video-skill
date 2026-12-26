"""The signature videos' stage: a dark show room with a lit floor, the patent's own crop or product standing on a pedestal in it,
results as glowing solid columns and every point and use as a solid thing. The scenes of build.py (s1 s4 s5 s6 s7) are told with
the same content here; room() is laid behind every other scene of a signature video as well. All drawn in code (iso.py), no picture files.
"""
import re
import time

import build as A
import illust
import variety
from build import (E, E_br, beat_mark, contact, contact_label, count_js, disclaimer, enter, fit, gtext, head, holder_line, line_count,
                   reading_starts, rgba)
from build_def import darken, tint
from icons import ICONS
from iso import CORE, HIGH, THING, Iso, cast_of, prop, subject_of

GREY = "#76839c"
DEEP = 1230  # the room runs on below the frame: while captions are on, captions.py moves the scene up (BAND) and this part comes into view
# the small print of the black stage is brighter here: a grey that was made for pure black sinks into a lit room
BRIGHT = {"#8e8ea3": "#c3c5d6", "#6e6e82": "#aeb1c6", "#9a9aae": "#c8cad9", "#a8a8bc": "#cfd1df", "#b4b4c8": "#d5d7e4", "#b4b4c4": "#d5d7e4"}


# ------------------------------------------------------------------------------------------------------------- the room
def room(c, pal, sid, d, hy=780, strength=1.0):
    """(html, js): back wall, lamps and floor. hy: the height of the line where wall and floor meet."""
    a, b, cc = pal
    how = variety.pick(c, "s-room")
    g = f"{sid}-rm"
    k = strength
    wall = ""
    if how == "slats":  # tall light panels, brighter toward the middle
        for i in range(-6, 7):
            x, o = 960 + i * 158, (0.34 - abs(i) * 0.036) * k
            wall += f'<rect x="{x - 52}" y="{70 + abs(i) * 14}" width="104" height="{hy - 70 - abs(i) * 14}" fill="url(#{g}s)" opacity="{o:.2f}" />'
    elif how == "arches":  # gates of light, one behind the other
        for i, r in enumerate((880, 690, 520, 370)):
            wall += (f'<path d="M{960 - r} {hy}V{hy - r * .42:.0f}A{r} {r * .72:.0f} 0 0 1 {960 + r} {hy - r * .42:.0f}V{hy}" fill="{rgba(b, 0.05 * k)}" stroke="{tint(b, .25)}" '
                     f'stroke-width="{7 - i}" stroke-opacity="{(0.16 + i * 0.07) * k:.2f}" />')
    elif how == "horizon":  # the rim of a planet with the light behind it
        wall += (f'<ellipse cx="960" cy="{hy + 30}" rx="1250" ry="420" fill="url(#{g}h)" opacity="{0.9 * k:.2f}" />'
                 f'<path d="M-300 {hy + 90}Q960 {hy - 150} 2220 {hy + 90}" fill="none" stroke="{tint(b, .45)}" stroke-width="5" stroke-opacity="{0.55 * k:.2f}" />')
    else:  # halo: a ring lamp under the ceiling
        for i, (rx, o) in enumerate(((820, .3), (640, .5), (470, .28))):
            wall += f'<ellipse cx="960" cy="66" rx="{rx}" ry="{rx * .075:.0f}" fill="none" stroke="{tint((a, b, cc)[i], .35)}" stroke-width="{(5, 9, 4)[i]}" stroke-opacity="{o * k:.2f}" />'
        wall += f'<path d="M500 110L1420 110L1840 {hy}L80 {hy}z" fill="url(#{g}s)" opacity="{0.3 * k:.2f}" />'
    floor = "".join(f'<path d="M{960 + i * 60} {hy}L{960 + i * (60 + 270 * (DEEP - hy) / (1080 - hy)):.0f} {DEEP}" />' for i in range(-16, 17))
    y, step = float(hy), 9.0
    while y < DEEP:
        floor += f'<path d="M0 {y:.0f}H1920" />'
        y, step = y + step, step * 1.5
    html = (f'<svg id="{g}" width="2000" height="{DEEP}" viewBox="-40 0 2000 {DEEP}" style="position: absolute; left: -40px; top: 0" data-layout-ignore data-layout-allow-overflow><defs>'
            f'<linearGradient id="{g}w" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{darken(b, .93)}" /><stop offset="1" stop-color="{darken(b, .72)}" /></linearGradient>'
            f'<linearGradient id="{g}f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{darken(b, .66)}" /><stop offset="0.5" stop-color="{darken(b, .87)}" /><stop offset="1" stop-color="#05070b" /></linearGradient>'
            f'<linearGradient id="{g}s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{b}" stop-opacity="0" /><stop offset="0.55" stop-color="{b}" stop-opacity="0.45" /><stop offset="1" stop-color="{tint(b, .2)}" stop-opacity="0.8" /></linearGradient>'
            f'<radialGradient id="{g}h"><stop offset="0" stop-color="{tint(b, .1)}" stop-opacity="0.55" /><stop offset="1" stop-color="{b}" stop-opacity="0" /></radialGradient>'
            f'<radialGradient id="{g}c"><stop offset="0" stop-color="{cc}" stop-opacity="0.32" /><stop offset="1" stop-color="{cc}" stop-opacity="0" /></radialGradient>'
            f'<radialGradient id="{g}v" cx="0.5" cy="0.5" r="0.72"><stop offset="0.45" stop-color="#03050a" stop-opacity="0" /><stop offset="1" stop-color="#03050a" stop-opacity="0.82" /></radialGradient>'
            f'</defs><rect x="-40" width="2000" height="{hy}" fill="url(#{g}w)" /><g id="{g}-w">{wall}</g>'
            f'<rect x="-40" y="{hy}" width="2000" height="{DEEP - hy}" fill="url(#{g}f)" /><g stroke="{tint(b, .3)}" stroke-width="1.6" stroke-opacity="{0.17 * k:.2f}" fill="none">{floor}</g>'
            f'<ellipse cx="1560" cy="250" rx="760" ry="460" fill="url(#{g}c)" opacity="{0.75 * k:.2f}" /><ellipse cx="960" cy="{hy}" rx="900" ry="46" fill="url(#{g}h)" opacity="{0.8 * k:.2f}" /><rect x="-40" width="2000" height="{DEEP}" fill="url(#{g}v)" /></svg>')
    return html, f'    tl.fromTo("#{g}-w", {{ x: -14 }}, {{ x: 14, duration: {d}, ease: "none" }}, 0);'


def dress(c, pal, sid, d, html):
    """Any other signature scene in the room: its black ground gives way to the room, its small print gets brighter."""
    if f'id="{sid}-rm"' not in html and sid != "bf":  # the blueprint sheet is a ground of its own
        back, js = room(c, pal, sid, d, 800, 0.62)
        m = re.search(rf'<div id="{sid}-in"[^>]*>', html)
        if m:
            html = html[:m.end()] + "\n      " + back + html[m.end():]
            html = re.sub(r'(const tl = gsap\.timeline\([^\n]*\n)', lambda q: q[1] + js + "\n", html, count=1)
    for old, new in BRIGHT.items():
        html = html.replace(old, new)
    return html


# ------------------------------------------------------------------------------------------------- what stands in the room
def pedestal(cx, cy, rx, h, pal, gid, glow=1.0, flat=.577):
    """A dark turntable with a lit rim; (cx, cy) is the middle of its top. flat: how round it looks (.577 fits the isometric things)."""
    b, ry = pal[1], rx * flat
    return (f'<defs><linearGradient id="{gid}b"><stop offset="0" stop-color="{darken(b, .82)}" /><stop offset="0.3" stop-color="{darken(b, .42)}" /><stop offset="0.62" stop-color="{darken(b, .8)}" /><stop offset="1" stop-color="#070a10" /></linearGradient>'
            f'<radialGradient id="{gid}t"><stop offset="0" stop-color="{tint(b, .35)}" /><stop offset="0.55" stop-color="{darken(b, .45)}" /><stop offset="1" stop-color="{darken(b, .74)}" /></radialGradient>'
            f'<radialGradient id="{gid}g"><stop offset="0.5" stop-color="{b}" stop-opacity="{0.42 * glow:.2f}" /><stop offset="1" stop-color="{b}" stop-opacity="0" /></radialGradient></defs>'
            f'<ellipse cx="{cx:.0f}" cy="{cy + h:.0f}" rx="{rx * 1.45:.0f}" ry="{ry * 1.45:.0f}" fill="url(#{gid}g)" />'
            f'<path d="M{cx - rx:.1f} {cy:.1f}V{cy + h:.1f}A{rx:.1f} {ry:.1f} 0 0 0 {cx + rx:.1f} {cy + h:.1f}V{cy:.1f}z" fill="url(#{gid}b)" />'
            f'<path d="M{cx - rx:.1f} {cy + h * .62:.1f}A{rx:.1f} {ry:.1f} 0 0 0 {cx + rx:.1f} {cy + h * .62:.1f}" fill="none" stroke="{tint(b, .3)}" stroke-width="{max(3, h * .13):.1f}" stroke-opacity="0.95" />'
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="url(#{gid}t)" stroke="{tint(b, .5)}" stroke-width="2.5" />'
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx * .86:.1f}" ry="{ry * .86:.1f}" fill="none" stroke="#ffffff" stroke-width="1.6" stroke-opacity="0.35" />')


def sign(name, cx, cy, px, pal, gid, deep=None):
    """A pictogram as a solid thing that faces the viewer, its thickness running back to the lower right; (cx, cy) is its middle."""
    fill, line = ICONS.get(name, ICONS["spark"])
    k, deep = px / 24, deep or px * .12
    side, n = darken(pal[1], .5), max(4, round(deep / 1.5))

    def lay(i, tone, fo):
        return (f'<g transform="translate({cx - px / 2 + i * .75 - deep * .35:.1f} {cy - px / 2 + i * .6 - deep * .3:.1f}) scale({k:.4f})" stroke="{tone}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
                + (f'<path d="{fill}" fill="{tone if fo is None else fo}" stroke="none" />' if fill else "") + f'<path d="{line}" fill="none" /></g>')
    grad = f'<defs><linearGradient id="{gid}f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{tint(pal[1], .55)}" /><stop offset="1" stop-color="{darken(pal[1], .12)}" /></linearGradient></defs>'
    return grad + "".join(lay(deep * i / n, side, None) for i in range(n, 0, -1)) + lay(0, "#ffffff", f"url(#{gid}f)")


def stand(kind, cx, cy, wide, high, gid, pal, subject=""):
    """The thing `kind` with the middle of its foot at (cx, cy), as large as wide x high px allow."""
    u = min(wide / 4.5, high / (HIGH[kind] + 1.3))
    return prop(Iso(cx, cy - 1.3 * u, u), kind, 0, 0, 0, gid, pal, subject)


NAMED = (("유채(?!색)|카놀라", "rapeseed"),)  # a crop the cast has no picture of, by the words of the title


def company(c):
    """(the thing in the middle or None, its subject, the four things round it)."""
    from visuals import process_icons
    place, subject = illust.cast(c)[0], subject_of(c)
    icons = [x.get("icon") for x in c["apps"]] + process_icons(c, c["process"]["steps"])
    turn = variety.number(c) % len(icons)
    text = " ".join(str(c.get(k) or "") for k in ("title", "sub"))
    kind = next((v for rule, v in NAMED if re.search(rule, text)), None) or CORE.get(subject)
    around = [("sacks" if k == "bowl" and subject not in ("bowl", "rice", "tteok") else k) for k in cast_of(place, subject, icons[turn:] + icons[:turn])]
    return kind, subject, [k if k != kind and k not in around[:i] else "tree" if "tree" not in around else "machine" for i, k in enumerate(around)]


def core(c, pal, sid, cx, cy, wide, high, rx, h):
    """The hero on its pedestal; ids -ped and -hero for the timeline."""
    kind, subject, _ = company(c)
    body = (stand(kind, cx, cy, wide, high, f"{sid}hc", pal, subject) if kind
            else sign(c.get("hero") or "spark", cx, cy - high * .42, min(wide * .55, high * .7), pal, f"{sid}hc"))
    return f'<g id="{sid}-ped">{pedestal(cx, cy, rx, h, pal, f"{sid}pd")}</g><g id="{sid}-hero">{body}</g>'


def rise(sid, t, d, cx, cy):
    """The pedestal comes up, the hero lands on it, light runs out round it from time to time."""
    js = [f'    tl.fromTo("#{sid}-ped", {{ opacity: 0, y: 90 }}, {{ opacity: 1, y: 0, duration: 0.9, ease: "expo.out" }}, {t:.2f});',
          f'    tl.fromTo("#{sid}-hero", {{ opacity: 0, scale: 0.55, y: -70, svgOrigin: "{cx} {cy}" }}, {{ opacity: 1, scale: 1, y: 0, duration: 0.9, ease: "back.out(1.5)" }}, {t + 0.35:.2f});']
    k = t + 1.1
    while k + 1.6 < d:
        js.append(f'    tl.fromTo("#{sid}-pu", {{ scale: 0.75, opacity: 0.9, svgOrigin: "{cx} {cy}" }}, {{ scale: 1.7, opacity: 0, duration: 1.5, ease: "power2.out", immediateRender: false }}, {k:.2f});')
        k += 1.9
    return js


def ripple(sid, cx, cy, rx, pal):
    return f'<ellipse id="{sid}-pu" cx="{cx}" cy="{cy}" rx="{rx}" ry="{rx * .577:.0f}" fill="none" stroke="{tint(pal[1], .4)}" stroke-width="5" opacity="0" />'


def beams(sid, cx, cy, rx, pal):
    """Two lamps from above on (cx, cy)."""
    b = pal[1]
    return (f'<defs><linearGradient id="{sid}bm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity="0.30" /><stop offset="0.5" stop-color="{tint(b, .5)}" stop-opacity="0.12" /><stop offset="1" stop-color="{b}" stop-opacity="0.02" /></linearGradient></defs>'
            f'<path id="{sid}-b0" d="M{cx - 330} -30L{cx - 270} -30L{cx + rx * .95:.0f} {cy}L{cx - rx * .7:.0f} {cy}z" fill="url(#{sid}bm)" /><path id="{sid}-b1" d="M{cx + 270} -30L{cx + 330} -30L{cx + rx * .7:.0f} {cy}L{cx - rx * .95:.0f} {cy}z" fill="url(#{sid}bm)" />')


def sway(sid, d, cx):
    return [f'    tl.fromTo("#{sid}-b{i}", {{ rotation: {-r}, svgOrigin: "{cx + x} -30" }}, {{ rotation: {r}, duration: {d}, ease: "sine.inOut" }}, 0);' for i, (r, x) in enumerate(((2.2, -300), (-2.2, 300)))]


SVG = '<svg width="1920" height="1080" viewBox="0 0 1920 1080" style="position: absolute; inset: 0" data-layout-ignore data-layout-allow-overflow>'


def scene(sid, c, pal, d, css, body, js, hy=780, hold=""):
    back, bjs = room(c, pal, sid, d, hy)
    nl = "\n"
    html = head(sid, pal) + f"""{css}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="1920" data-height="1080">
    <div id="{sid}-in"{hold}>
      {back}
{body}
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{bjs}
{nl.join(js)}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""
    return dress(c, pal, sid, d, html)


def split(name):
    return (name.split("|", 1) + [""])[:2] if "|" in name else (name, "")


# ------------------------------------------------------------------------------------------------------------- scenes
def s1(c, pal, d):
    """The curtain goes up: the name over the show room, the patent's crop or product in the light, what belongs to it round it."""
    from visuals import motes
    a, b, cc = pal
    na, nb = split(c["name"])
    size = fit(na + nb, 176, 1560)
    chars = "".join(f'<span class="c{g}">{E(ch) if ch != " " else "&nbsp;"}</span>' for part, g in ((na, ""), (nb, " grad")) for ch in part)
    cx, cy, rx = 960, 772, 292
    _, subject, (left, back, low, right, far) = company(c)
    around = ""
    for i, (kind, x, y, wide, high) in enumerate(((back, 545, 690, 210, 200), (far, 1375, 690, 210, 200), (left, 255, 785, 300, 270), (right, 1665, 785, 300, 270))):
        around += f'<g id="s1-w{i}">{pedestal(x, y, wide * .56, 22, pal, f"s1q{i}", .6)}{stand(kind, x, y, wide, high, f"s1w{i}", pal, subject)}</g>'
    mt, mjs = motes("s1", rgba(tint(b, .4), 0.8), d, n=16, seed=11)
    css = f"""    #s1-eyebrow {{ left: 0; right: 0; top: 124px; text-align: center; letter-spacing: 0.42em; font-size: 30px; color: #dfe1ec; }}
    #s1-name {{ position: absolute; left: 0; right: 0; top: {250 - size * 0.55:.0f}px; text-align: center; font-size: {size}px; font-weight: 800; letter-spacing: -0.02em; line-height: 1.1; white-space: nowrap; }}
    #s1-name .c {{ display: inline-block; }}
    #s1-sub {{ position: absolute; left: 0; right: 0; top: 350px; text-align: center; font-size: {fit(c["sub"], 48, 1500)}px; font-weight: 700; letter-spacing: -0.02em; white-space: nowrap; }}
    #s1-meta {{ position: absolute; left: 0; right: 0; top: 416px; text-align: center; font-size: 30px; font-weight: 500; color: #d5d7e4; }}"""
    body = f"""      {SVG}{beams("s1", cx, cy, rx, pal)}{around}{ripple("s1", cx, cy, rx, pal)}{core(c, pal, "s1", cx, cy, 540, 305, rx, 42)}</svg>
      <div id="s1-motes" data-layout-ignore>{mt}</div>
      <div id="s1-eyebrow" class="eyebrow">{time.strftime("%Y")} TECH REVEAL</div>
      <div id="s1-name" aria-label="{E(na + nb)}">{chars}</div>
      <div id="s1-sub">{E(c["sub"])}</div>
      <div id="s1-meta">{E(c["institute"])} · {E(c.get("patlabel", "등록특허"))} 제{E(c["regno"])}호</div>"""
    js = (['    tl.fromTo("#s1-eyebrow", { opacity: 0.3 }, { opacity: 1, duration: 0.6, ease: "power2.out" }, 0);']
          + rise("s1", 0.1, d, cx, cy) + sway("s1", d, cx) + mjs
          + [f'    tl.fromTo("#s1-w{i}", {{ opacity: 0, y: 70 }}, {{ opacity: 1, y: 0, duration: 0.8, ease: "expo.out" }}, {t});' for i, t in enumerate((1.5, 1.65, 1.8, 1.95))]
          + ['    tl.fromTo("#s1-name .c", { opacity: 0, y: 50, scale: 1.2 }, { opacity: 1, y: 0, scale: 1, duration: 0.7, ease: "expo.out", stagger: 0.045 }, 0.7);',
             '    tl.fromTo("#s1-sub", { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }, 1.7);',
             '    tl.fromTo("#s1-meta", { opacity: 0 }, { opacity: 1, duration: 0.7, ease: "power2.out" }, 2.2);',
             f'    tl.fromTo("#s1-in", {{ scale: 1 }}, {{ scale: 1.035, duration: {d}, ease: "none" }}, 0);'])
    return scene("s1", c, pal, d, css, body, js, hy=690)


TOP, SPAN = 165, 1000  # the columns' field: its upper edge, and the x where it starts


def _fits(it, i):
    """Whether the result's bars can stand as columns: few enough, none below zero, labels of two lines at most."""
    bars = it.get("bars") or []
    return len(bars) <= 4 and all(float(x["v"]) >= 0 for x in bars) and all(line_count(str(x["l"]), 28, 840 / len(bars) - 16) <= 2 for x in bars)


def column(gid, form, cx, yb, hw, h, col, hi):
    """A square column, one edge to the front; its foot's front corner at (cx, yb)."""
    dd = hw * .577
    lt, rt, tp = tint(col, .12), darken(col, .3), tint(col, .5)
    op = .5 if form == "glass" else 1
    fade = (f'<defs><linearGradient id="{gid}l" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{tint(col, .3) if hi else lt}" /><stop offset="1" stop-color="{darken(col, .45)}" /></linearGradient>'
            f'<linearGradient id="{gid}r" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{rt}" /><stop offset="1" stop-color="{darken(col, .72)}" /></linearGradient></defs>')
    top = yb - h
    out = fade
    if form == "glass":  # the far edges show through
        out += f'<path d="M{cx} {yb - 2 * dd:.1f}V{top - 2 * dd:.1f}" stroke="#ffffff" stroke-width="2" stroke-opacity="0.3" />'
    out += (f'<path d="M{cx - hw:.1f} {yb - dd:.1f}L{cx} {yb}V{top:.1f}L{cx - hw:.1f} {top - dd:.1f}z" fill="url(#{gid}l)" fill-opacity="{op}" />'
            f'<path d="M{cx + hw:.1f} {yb - dd:.1f}L{cx} {yb}V{top:.1f}L{cx + hw:.1f} {top - dd:.1f}z" fill="url(#{gid}r)" fill-opacity="{op}" />')
    if form == "segments":
        y = top + 34
        while y < yb - 8:
            out += f'<path d="M{cx - hw:.1f} {y - dd:.1f}L{cx} {y:.1f}L{cx + hw:.1f} {y - dd:.1f}" fill="none" stroke="#04060b" stroke-width="6" stroke-opacity="0.55" />'
            y += 34
    out += (f'<path d="M{cx} {top:.1f}L{cx + hw:.1f} {top - dd:.1f}L{cx} {top - 2 * dd:.1f}L{cx - hw:.1f} {top - dd:.1f}z" fill="{tp}" stroke="#ffffff" stroke-width="2.5" stroke-opacity="{0.9 if hi else 0.45}" />'
            f'<path d="M{cx} {top:.1f}V{yb}" stroke="#ffffff" stroke-width="2.5" stroke-opacity="{0.5 if hi else 0.2}" />')
    return out


def s4(c, pal, d):
    """The results: the figure at the left, its bars as lit columns at the right, a tile per result along the bottom."""
    from visuals import ITEM_CSS, bar_max, delta_text, item_swap, proof_icon, same_chart
    a, b, cc = pal
    pr = c["proof"]
    items = pr["items"][:3]
    if not all(_fits(it, i) for i, it in enumerate(items)):
        return A.s4_stats(c, pal, recap=True)
    k = len(items)
    recap = k >= 2
    form = variety.pick(c, "s-column")
    T = reading_starts(0.7, d - 0.9, items)
    yb, tall = (690, 390) if recap else (800, 490)
    body, js, was = [beat_mark(T)], [], None
    for i, it in enumerate(items):
        big, u, dl = it["big"], it.get("u", ""), delta_text(it) if recap else ""
        badge = f'<span class="dl{" same" if dl == "동일" else ""}">{E(dl)}</span>' if dl else ""
        body.append(f'<div class="s4-stat lt" id="s4-l{i}"><div class="big grad" style="font-size: {fit(big + u, 210, 760)}px"><span class="num">{E(big)}</span><small>{E(u)}</small></div>'
                    f'<div class="l">{E(it["l"])}{badge}</div><div class="s">{E_br(it.get("s", ""))}</div></div>')
        bars, keep = it.get("bars") or [], same_chart(items, i, 99)
        end = T[i + 1] if i + 1 < k else d - 0.6
        js += item_swap("s4", i, T, keep)
        js.append(count_js(f"#s4-l{i} .num", big, T[i], 1.1, "expo.out"))
        if dl:
            js.append(f'    tl.fromTo("#s4-l{i} .dl", {{ opacity: 0, scale: 0.5 }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: "back.out(2.2)" }}, {T[i] + 1.5:.2f});')
        if bars:
            n = len(bars)
            slot = 840 / n
            hw = min(112, slot * .33)
            dd = hw * .577
            mx = bar_max(it, bars)
            hs = [max(5, min(1, float(x["v"]) / mx) * tall) for x in bars]
            xs = [round(SPAN + slot * (j + .5)) for j in range(n)]
            svg, over = "", ""
            for j, br in enumerate(bars):
                hi, g = bool(br.get("hi")), f"s4c{i}{j}"
                x, col = xs[j], b if hi else GREY
                pw = hw * 1.42
                svg += (f'<defs><radialGradient id="{g}g"><stop offset="0" stop-color="{b if hi else "#9fb0cc"}" stop-opacity="{0.55 if hi else 0.2}" /><stop offset="1" stop-color="{b}" stop-opacity="0" /></radialGradient>'
                        f'<clipPath id="{g}c"><path d="M{x - hw - 4:.1f} 60H{x + hw + 4:.1f}V{yb - dd:.1f}L{x} {yb + 1}L{x - hw - 4:.1f} {yb - dd:.1f}z" /></clipPath></defs>'
                        f'<ellipse id="s4-g{i}-{j}" cx="{x}" cy="{yb - dd:.0f}" rx="{hw * 2.5:.0f}" ry="{hw * 1.3:.0f}" fill="url(#{g}g)" />'
                        f'<path d="M{x} {yb + (pw - hw) * .577:.1f}L{x + pw:.1f} {yb - dd:.1f}L{x} {yb - dd - pw * .577:.1f}L{x - pw:.1f} {yb - dd:.1f}z" fill="{darken(b, .8)}" stroke="{tint(b, .3) if hi else "#7d8aa3"}" stroke-width="3" stroke-opacity="0.8" />'
                        f'<g clip-path="url(#{g}c)"><g id="s4-b{i}-{j}">{column(g, form, x, yb, hw, hs[j], col, hi)}</g></g>')
                over += (f'<div class="s4-val{" hi" if hi else ""}" id="s4-v{i}-{j}" style="left: {x - slot / 2:.0f}px; width: {slot:.0f}px; top: {yb - hs[j] - 2 * dd - (70 if hi else 58):.0f}px">{E(str(br.get("t", "")))}</div>'
                         f'<div class="s4-lab{" hi" if hi else ""}" style="left: {x - slot / 2 + 8:.0f}px; width: {slot - 16:.0f}px; top: {yb + 22}px">{E(br["l"])}</div>')
                t0 = T[i] + (0.1 if keep else 0.75 if hi else 0.35 + j * .08)
                start = hs[j] - was[j] if keep and was else hs[j] + 2 * dd + 6
                js.append(f'    tl.fromTo("#s4-b{i}-{j}", {{ y: {start:.0f} }}, {{ y: 0, duration: {1.3 if hi else 0.9}, ease: "{"expo.out" if hi else "power3.out"}" }}, {t0:.2f});')
                js.append(f'    tl.fromTo("#s4-v{i}-{j}", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "back.out(1.7)" }}, {t0 + 0.65:.2f});')
                if hi:
                    js.append(f'    tl.fromTo("#s4-g{i}-{j}", {{ opacity: 0.45 }}, {{ opacity: 1, duration: 0.7, ease: "sine.inOut", yoyo: true, repeat: {max(1, int((end - t0 - 1) / .7))} }}, {t0 + 0.6:.2f});')
            hi_at = next((j for j, x in enumerate(bars) if x.get("hi")), None)
            if n == 2 and hi_at is not None and hs[hi_at] > hs[1 - hi_at] + 40:  # how high the other one reaches, drawn over to this technology's column
                y = yb - hs[1 - hi_at] - dd
                x0, x1 = xs[1 - hi_at] + (hw + 8) * (1 if hi_at else -1), xs[hi_at] + (hw + 26) * (1 if hi_at else -1)
                svg += f'<path id="s4-d{i}" d="M{x0:.0f} {y:.0f}H{x1:.0f}" stroke="#ffffff" stroke-width="3" stroke-dasharray="10 10" stroke-opacity="0.75" fill="none" />'
                js.append(f'    tl.fromTo("#s4-d{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5 }}, {T[i] + 1.7:.2f});')
            was = hs
            body.append(f'<div class="s4-pic rt" id="s4-r{i}">{SVG}{svg}</svg>{over}</div>')
        else:
            was = None
            x, y = 1420, yb - 90
            body.append(f'<div class="s4-pic rt" id="s4-r{i}">{SVG}{pedestal(x, y, 225, 40, pal, f"s4p{i}")}<circle cx="{x}" cy="{y - 232}" r="196" fill="{rgba(b, 0.1)}" stroke="rgba(255,255,255,0.18)" stroke-width="2" />'
                        f'<circle id="s4-rg{i}" cx="{x}" cy="{y - 232}" r="196" fill="none" stroke="{tint(b, .3)}" stroke-width="7" stroke-linecap="round" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" transform="rotate(-90 {x} {y - 232})" />'
                        f'<g id="s4-ic{i}">{sign(proof_icon(items, i), x, y - 226, 225, pal, f"s4m{i}")}</g></svg></div>')
            js += [f'    tl.fromTo("#s4-rg{i}", {{ strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 1.4, ease: "power2.inOut" }}, {T[i] + 0.1:.2f});',
                   f'    tl.fromTo("#s4-ic{i}", {{ scale: 0.4, svgOrigin: "{x} {y - 226}" }}, {{ scale: 1, duration: 0.9, ease: "back.out(1.7)" }}, {T[i] + 0.15:.2f});',
                   f'    tl.fromTo("#s4-ic{i}", {{ y: 0 }}, {{ y: -16, duration: 0.95, ease: "sine.inOut", yoyo: true, repeat: {max(1, int((end - T[i] - 1.1) / .95))}, immediateRender: false }}, {T[i] + 1.1:.2f});']
        if recap:
            js.append(f'    tl.fromTo("#s4-t{i}", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }}, {min(T[i] + 2.0, d - 1.2):.2f});')
            if i:
                js.append(f'    tl.to("#s4-t{i - 1}", {{ borderColor: "rgba(255,255,255,0.2)", duration: 0.4 }}, {T[i]:.2f});')
    if recap:
        body.append('<div class="s4-tiles">' + "".join(f'<div class="s4-tile" id="s4-t{i}"><div class="tl">{E(it["l"])}</div><div class="tv"><b>{E(it["big"])}</b><small>{E(it.get("u", ""))}</small></div></div>' for i, it in enumerate(items)) + "</div>")
    css = f"""{ITEM_CSS}
    #s4-eyebrow {{ left: 140px; top: 112px; }}
    .s4-stat {{ position: absolute; left: 140px; top: {188 if recap else 260}px; width: 780px; }}
    .s4-stat .big {{ font-variant-numeric: tabular-nums; font-weight: 700; line-height: 1.08; letter-spacing: -0.04em; white-space: nowrap; }}
    .s4-stat .big small {{ font-size: 64px; letter-spacing: -0.01em; margin-left: 6px; }}
    .s4-stat .l {{ margin-top: 16px; font-size: 54px; font-weight: 700; letter-spacing: -0.03em; }}
    .s4-stat .s {{ margin-top: 12px; font-size: 32px; line-height: 1.5; font-weight: 500; color: #d5d7e4; }}
    .dl {{ display: inline-block; margin-left: 18px; padding: 4px 18px; border-radius: 24px; font-size: 34px; font-weight: 800; letter-spacing: -0.01em; vertical-align: middle; color: #14141c; background: linear-gradient(90deg, {a}, {b}); white-space: nowrap; }}
    .dl.same {{ color: #ffffff; background: rgba(255,255,255,0.2); }}
    .s4-pic {{ position: absolute; inset: 0; }}
    .s4-val, .s4-lab {{ position: absolute; text-align: center; font-weight: 700; }}
    .s4-val {{ font-size: 38px; color: #dfe3ee; white-space: nowrap; }}
    .s4-val.hi {{ font-size: 50px; color: #ffffff; font-weight: 800; }}
    .s4-lab {{ font-size: 28px; line-height: 1.25; color: #d5d7e4; word-break: keep-all; }}
    .s4-lab.hi {{ color: #ffffff; }}
    .s4-tiles {{ position: absolute; left: 140px; width: 1640px; top: 790px; display: flex; gap: 24px; }}
    .s4-tile {{ flex: 1; min-width: 0; height: 128px; border-radius: 22px; padding: 14px 30px; border: 2px solid {tint(b, .2)}; background: linear-gradient(180deg, {rgba(darken(b, .55), 0.92)}, {rgba(darken(b, .8), 0.92)}); box-shadow: 0 14px 30px rgba(0,0,0,0.45); }}
    .s4-tile .tl {{ font-size: 28px; font-weight: 600; color: #dfe1ec; white-space: nowrap; overflow: hidden; }}
    .s4-tile .tv {{ white-space: nowrap; }}
    .s4-tile .tv b {{ font-size: 48px; font-weight: 800; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; }}
    .s4-tile .tv small {{ font-size: 30px; font-weight: 700; margin-left: 4px; color: #dfe1ec; }}
    #s4-src {{ position: absolute; left: 140px; top: 938px; font-size: 28px; font-weight: 500; color: #c3c5d6; }}"""
    lead = [f'    {enter("s4")}', '    tl.fromTo(["#s4-eyebrow", "#s4-src"], { opacity: 0 }, { opacity: 1, duration: 0.6, ease: "expo.out" }, 0.3);']
    html = (f'      <div id="s4-eyebrow" class="eyebrow">{E(pr.get("eyebrow", "PERFORMANCE"))}</div>\n      ' + "\n      ".join(body)
            + f'\n      <div id="s4-src">{E(c.get("source", ""))}</div>')
    return scene("s4", c, pal, d, css, html, lead + js, hy=700 if recap else 800, hold=" data-hold")


def s5(c, pal, d):
    """The strengths: the hero in a tall case, six cases beside it, each with its solid pictogram."""
    from visuals import spotlight, tile_icons
    a, b, cc = pal
    f = c["features"]
    tiles = f["tiles"][:6]
    big = f["big"]
    flip = variety.pick(c, "s-side") == "left"
    x_big, x0 = (1340, 120) if flip else (120, 600)
    icons = [n or "check" for n in tile_icons(c, tiles)]  # never the same picture twice (two funnels); a tick where the words name nothing
    art, th = "", ""
    for i, t in enumerate(tiles):
        x, y = x0 + (i % 3) * 406, 274 if i < 3 else 627
        art += f'<g id="s5-i{i}">{sign(icons[i], x + 84, y + 72, 88, pal, f"s5m{i}")}</g>'
        th += (f'<div class="s5-tile" id="s5-t{i}" style="left: {x}px; top: {y}px"><div class="v grad" style="font-size: {fit(t["v"], 68, 318)}px">{E(t["v"])}</div>'
               f'<div class="l">{E(t["l"])}</div><div class="s">{E(t["s"])}</div></div>')
    hx, hy = x_big + 230, 590
    css = f"""    #s5-eyebrow {{ left: 122px; top: 112px; }}
    #s5-head {{ position: absolute; left: 120px; top: 152px; font-size: 66px; font-weight: 700; letter-spacing: -0.035em; white-space: nowrap; }}
    .s5-tile {{ position: absolute; width: 386px; height: 333px; border-radius: 28px; overflow: hidden; outline: 4px solid rgba(255, 255, 255, 0); border: 1.5px solid {rgba(tint(b, .4), 0.35)};
      background: linear-gradient(160deg, {rgba(darken(b, .45), 0.88)} 0%, {rgba(darken(b, .82), 0.92)} 70%); box-shadow: inset 0 2px 0 rgba(255,255,255,0.14), 0 18px 34px rgba(0,0,0,0.4); }}
    .s5-tile .v {{ position: absolute; left: 34px; bottom: 124px; line-height: 1.15; font-weight: 800; letter-spacing: -0.04em; white-space: nowrap; }}
    .s5-tile .l {{ position: absolute; left: 34px; bottom: 74px; font-size: 38px; font-weight: 700; letter-spacing: -0.025em; white-space: nowrap; }}
    .s5-tile .s {{ position: absolute; left: 34px; bottom: 28px; font-size: 29px; font-weight: 500; color: #d5d7e4; white-space: nowrap; }}
    #s5-big {{ left: {x_big}px; top: 274px; width: 460px; height: 686px; background: radial-gradient(circle at 50% 40%, {rgba(b, 0.42)} 0%, {rgba(darken(b, .8), 0.9)} 72%); }}
    #s5-big .l {{ bottom: 92px; font-size: 46px; white-space: normal; right: 30px; line-height: 1.2; word-break: keep-all; }}
    #s5-big .s {{ bottom: 38px; font-size: 32px; font-weight: 700; color: {tint(b, .45)}; }}"""
    body = f"""      <div id="s5-eyebrow" class="eyebrow">HIGHLIGHTS</div>
      <div id="s5-head">{gtext(f.get("title", "핵심 |특장점"))}</div>
      <div class="s5-tile" id="s5-big"><div class="l">{E(big["l"])}</div><div class="s">{E(big["s"])}</div></div>
      {th}
      {SVG}{ripple("s5", hx, hy, 180, pal)}{core(c, pal, "s5", hx, hy, 350, 300, 185, 30)}{art}</svg>"""
    st = 2.6
    js = ([f'    {enter("s5")}', '    tl.fromTo(["#s5-eyebrow", "#s5-head"], { opacity: 0, x: -24 }, { opacity: 1, x: 0, duration: 0.7, ease: "expo.out", stagger: 0.1 }, 0.3);',
           '    tl.fromTo("#s5-big", { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }, 0.5);'] + rise("s5", 0.7, d, hx, hy))
    for i in range(len(tiles)):
        t = 0.9 + i * 0.16
        ix, iy = x0 + (i % 3) * 406 + 84, (274 if i < 3 else 627) + 72
        js += [f'    tl.fromTo("#s5-t{i}", {{ opacity: 0, y: 36, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.6, ease: "expo.out" }}, {t:.2f});',
               f'    tl.fromTo("#s5-i{i}", {{ opacity: 0, scale: 0.3, svgOrigin: "{ix} {iy}" }}, {{ opacity: 1, scale: 1, duration: 0.6, ease: "back.out(2)" }}, {t + 0.2:.2f});']
    js += spotlight("#s5-t{i}", tiles, st, d - 0.6, f'outlineColor: "{tint(b, .2)}"', 'outlineColor: "rgba(255, 255, 255, 0)"')
    return scene("s5", c, pal, d, css, body, js, hy=800)


AGAIN = {"apple": "tree", "leaf": "cabbages", "sprout": "crops", "flower": "crops", "carrot": "roots", "rice": "grainfield", "flask": "tubes", "capsule": "jar", "bottle": "jar", "cell": "flask", "factory": "tank", "gear": "works"}


def use_thing(ap):
    """What stands for a use: by its words where they name a sack of something, else by its pictogram."""
    return "sacks" if re.search("농자재|비료|퇴비|상토", str(ap.get("n"))) else THING.get(ap["icon"])


def s6(c, pal, d):
    """The uses: a row of cases, in each the thing the use is about on its own turntable."""
    from visuals import spotlight
    a, b, cc = pal
    apps = c["apps"][:5]
    n = len(apps)
    w, gap = 326, 20
    x0 = (1920 - (n * w + (n - 1) * gap)) // 2
    subject, used = subject_of(c), set()
    art, th = "", ""
    for i, ap in enumerate(apps):
        x = x0 + i * (w + gap) + w / 2
        kind = use_thing(ap)
        kind = (k2 if (k2 := AGAIN.get(ap["icon"])) not in used else None) if kind in used else kind  # the second of a kind: a related thing, else its pictogram
        used.add(kind)
        hue = (pal[0], pal[1] if i % 2 == 0 else pal[2], pal[2])
        thing = stand(kind, x, 508, 216, 190, f"s6c{i}", hue, subject) if kind else sign(ap["icon"], x, 422, 130, hue, f"s6c{i}", 16)
        art += f'<g id="s6-p{i}">{pedestal(x, 508, 122, 24, pal, f"s6p{i}", .8)}<g id="s6-o{i}">{thing}</g></g>'
        th += (f'<div class="s6-tile" id="s6-t{i}" style="left: {x0 + i * (w + gap)}px"><div class="n" style="font-size: {fit(ap["n"], 40, w - 36)}px">{E(ap["n"])}</div><div class="s">{E_br(ap["s"])}</div>'
               + ('<div class="tag">특허 청구항</div>' if ap.get("claim") else "") + "</div>")
    css = f"""    #s6-eyebrow {{ left: 0; right: 0; top: 96px; text-align: center; }}
    #s6-title {{ position: absolute; left: 0; right: 0; top: 136px; text-align: center; font-size: 70px; font-weight: 700; letter-spacing: -0.03em; }}
    .s6-tile {{ position: absolute; top: 272px; width: {w}px; height: 610px; border-radius: 28px; outline: 4px solid rgba(255, 255, 255, 0); border: 1.5px solid {rgba(tint(b, .4), 0.35)};
      background: linear-gradient(180deg, {rgba(b, 0.2)} 0%, {rgba(darken(b, .6), 0.88)} 50%, {rgba(darken(b, .84), 0.94)} 100%); box-shadow: inset 0 2px 0 rgba(255,255,255,0.16), 0 20px 36px rgba(0,0,0,0.4); }}
    .s6-tile .n {{ position: absolute; left: 14px; right: 14px; top: 364px; text-align: center; font-weight: 800; letter-spacing: -0.03em; white-space: nowrap; }}
    .s6-tile .s {{ position: absolute; left: 12px; right: 12px; top: 424px; text-align: center; font-size: 30px; line-height: 1.4; font-weight: 500; color: #dfe1ec; }}
    .s6-tile .tag {{ position: absolute; left: 50%; margin-left: -96px; width: 192px; bottom: 30px; padding: 7px 0; border-radius: 24px; text-align: center; font-size: 28px; font-weight: 800; color: #07120d; background: linear-gradient(90deg, {tint(a, .25)}, {tint(b, .25)}); }}"""
    body = f"""      <div id="s6-eyebrow" class="eyebrow">APPLICATIONS</div>
      <div id="s6-title">기술이전 시 <span class="grad">활용분야</span></div>
      {th}
      {SVG}{art}</svg>"""
    js = [f'    {enter("s6")}', '    tl.fromTo(["#s6-eyebrow", "#s6-title"], { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out", stagger: 0.1 }, 0.2);']
    for i in range(n):
        t, x = 0.6 + i * 0.36, x0 + i * (w + gap) + w / 2
        js += [f'    tl.fromTo("#s6-t{i}", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }}, {t:.2f});',
               f'    tl.fromTo("#s6-p{i}", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }}, {t + 0.06:.2f});',
               f'    tl.fromTo("#s6-o{i}", {{ scale: 0.3, y: -60, svgOrigin: "{x} 508" }}, {{ scale: 1, y: 0, duration: 0.7, ease: "back.out(1.7)" }}, {t + 0.2:.2f});']
    js += spotlight("#s6-t{i}", apps, 0.6 + 0.36 * n + 0.6, d - 0.6, f'outlineColor: "{tint(b, .2)}"', 'outlineColor: "rgba(255, 255, 255, 0)"')
    return scene("s6", c, pal, d, css, body, js, hy=800)


def s7(c, pal, d):
    """The last picture: name and contact on one side, the hero in the light on the other."""
    a, b, cc = pal
    na, nb = split(c["name"])
    flip = variety.pick(c, "s-side") == "left"
    x, cx = (860, 440) if flip else (130, 1455)
    size = fit(na + nb, 150, 930)
    cy, rx = 700, 300
    _, subject, (left, back, *_x) = company(c)
    around = "".join(f'<g id="s7-w{i}">{pedestal(px, 560, 105, 20, pal, f"s7q{i}", .5)}{stand(kind, px, 560, 190, 180, f"s7w{i}", pal, subject)}</g>' for i, (kind, px) in enumerate(((left, cx - 270), (back, cx + 270))))
    label, who = contact_label(c), contact(c)
    css = f"""    #s7-name {{ position: absolute; left: {x}px; top: {290 - size * 0.55:.0f}px; font-size: {size}px; font-weight: 800; letter-spacing: -0.02em; line-height: 1.1; white-space: nowrap; }}
    #s7-sub {{ position: absolute; left: {x}px; top: 392px; width: 930px; font-size: {fit(c["sub"], 46, 930)}px; font-weight: 700; letter-spacing: -0.02em; white-space: nowrap; }}
    #s7-card {{ position: absolute; left: {x}px; top: 500px; width: 930px; height: 172px; border-radius: 30px; border: 2px solid {tint(b, .2)}; background: linear-gradient(120deg, {rgba(darken(b, .4), 0.92)}, {rgba(darken(b, .8), 0.94)}); box-shadow: 0 18px 36px rgba(0,0,0,0.4); }}
    #s7-card .k {{ position: absolute; left: 44px; top: 26px; font-size: 32px; font-weight: 600; color: #dfe1ec; white-space: nowrap; }}
    #s7-card .v {{ position: absolute; left: 44px; top: 74px; font-size: {fit(who, 58, 840)}px; font-weight: 800; letter-spacing: -0.02em; white-space: nowrap; }}
    #s7-meta {{ position: absolute; left: {x}px; width: 930px; top: 712px; font-size: 30px; line-height: 1.45; font-weight: 500; color: #dfe1ec; word-break: keep-all; }}
    #s7-disc {{ position: absolute; left: 0; right: 0; top: 965px; text-align: center; font-size: 28px; font-weight: 500; color: #c3c5d6; }}"""
    body = f"""      {SVG}{beams("s7", cx, cy, rx, pal)}{around}{ripple("s7", cx, cy, rx, pal)}{core(c, pal, "s7", cx, cy, 560, 380, rx, 44)}</svg>
      <div id="s7-name">{E(na)}<span class="grad">{E(nb)}</span></div>
      <div id="s7-sub">{E(c["sub"])}</div>
      <div id="s7-card"><div class="k">{E(label)}</div><div class="v grad">{E(who)}</div></div>
      <div id="s7-meta">{E(c.get("patlabel", "등록특허"))} 제{E(c["regno"])}호{" · " + E(holder_line(c)) if holder_line(c) else ""}</div>
      <div id="s7-disc">{E(disclaimer(c))}</div>"""
    js = ([f'    {enter("s7")}'] + rise("s7", 0.3, d - 0.5, cx, cy) + sway("s7", d, cx)
          + [f'    tl.fromTo("#s7-w{i}", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.8, ease: "expo.out" }}, {1.2 + i * .15:.2f});' for i in range(2)]
          + [f'    tl.fromTo("#s7-{k}", {{ opacity: 0, x: -40 }}, {{ opacity: 1, x: 0, duration: 0.7, ease: "expo.out" }}, {t});' for k, t in (("name", 0.6), ("sub", 1.0), ("card", 1.4), ("meta", 1.8))]
          + ['    tl.fromTo("#s7-disc", { opacity: 0 }, { opacity: 1, duration: 0.7, ease: "power2.out" }, 2.1);',
             f'    tl.to("#s7-in", {{ opacity: 0, duration: 0.8, ease: "power2.in" }}, {d - 0.9:.2f});'])
    return scene("s7", c, pal, d, css, body, js, hy=640)
