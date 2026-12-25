"""Template K — isometric, 16:9, 60 s: the technology as a small world of blocks seen from above at a slant, all of it drawn in
code (iso.py), told with the same content JSON as A–J. What stands in the world follows the patent's subject, uses and steps
(iso.cast_of); the shapes of the platform, the facts, the columns, the tiles and the isles differ from patent to patent (variety.py).

k1 hook     blocks drop onto a platform one by one, the technology's cube last; the title at the left
k2 summary  a stack opens into layers, each layer tied to one key fact
k3 process  a production line: the camera follows the product from machine to machine, the steps listed at the left
k4 proof    the values rise out of the floor as columns (anatomy: figure + parts)
kf figures  the specification's figures on thick boards (step pictograms without figures)
k5 points   the strengths as raised pictograms on tiles
k6 uses     the uses as islands joined by bridges
k7 end      the world again, complete, with contact and holder

Usage: python -I tools/build_k.py data/content/<order>-<appno>.json [...]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_def  # noqa: E402
import illust  # noqa: E402
import variety  # noqa: E402
from build import beat_mark, step_mark, reading_starts, contact, contact_label, disclaimer, even_wrap, holder_line, E, E_br, fit, fit_lines, line_count, wrap_fit  # noqa: E402
from build_def import count, darken, grad_text, plain, scene, tint, up  # noqa: E402
from figtext import fig_cap  # noqa: E402
from icons import icon  # noqa: E402
from iso import CORE, HIGH, INK, RIGS, THING, C, Iso, cast_of, prop, subject_of  # noqa: E402
from visuals import ROOT, _dims, ITEM_CSS, call_ring, spotlight, item_swap, same_chart, bar_max, delta_text, fit_bars, fig_markers, bar_at, add_transitions, copy_figures, fig_boxes, row_figures, process_icons, chip_icons, clean_steps, tile_art  # noqa: E402

MUTED = "#55617a"
GREY = "#b9c4d2"
K_SLOTS = [("k1", "k1-hook", 0.0, 8.0), ("k2", "k2-summary", 7.5, 6.5), ("k3", "k3-process", 13.5, 9.5),
           ("k4", "k4-proof", 22.5, 11.8), ("kf", "kf-figures", 33.8, 6.6), ("k5", "k5-points", 39.9, 6.4),
           ("k6", "k6-uses", 45.8, 6.2), ("k7", "k7-end", 51.5, 8.5)]


# what rides the line, by the patent's subject; else a box
WARE = {**dict.fromkeys(("flask", "pills", "juice", "beer", "tea", "cream", "jar", "kimchi", "ginseng", "petri", "dairy"), "can"),
        **dict.fromkeys(("strawberry", "cabbage", "tomato", "pepper", "plant", "fruit", "citrus", "pear", "peach", "persimmon", "plum", "grape", "potato", "mushroom", "button", "rice", "wheat", "tteok", "larva", "fish"), "tray")}


def acc(pal):
    return darken(pal[1], 0.4)


def edge(col, n=7):
    """The thickness of a board: its shadow stepped to the lower right."""
    return ", ".join(f"{i * 1.7:.1f}px {i:.0f}px 0 {col}" for i in range(1, n + 1))


def k_css(pal):
    a = acc(pal)
    return f"""    .bgk {{ position: absolute; inset: 0 0 -90px; background: linear-gradient(160deg, {tint(pal[1], 0.93)} 0%, {tint(pal[1], 0.8)} 100%); }}
    .stg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; overflow: visible; }}
    .cd {{ background: #ffffff; border-radius: 22px; box-shadow: {edge(tint(pal[1], 0.5))}, 26px 34px 60px rgba(20, 40, 70, 0.14); }}
    .h {{ font-weight: 800; letter-spacing: -0.035em; line-height: 1.18; color: {INK}; }}
    .ac {{ color: {a}; }}
    .ey {{ display: inline-block; padding: 8px 20px; border-radius: 10px; background: {a}; color: #fff; font-size: 28px; font-weight: 700; white-space: nowrap; }}
    .sub {{ font-size: 34px; font-weight: 500; color: {MUTED}; line-height: 1.5; letter-spacing: -0.02em; }}
    .ttl {{ position: absolute; left: 110px; top: 96px; width: 1700px; }}
    .ttl .h {{ margin-top: 18px; }}"""


PATTERNS = {"rhombs": '<path d="M0 40L69.28 0L138.56 40L69.28 80z" fill="none" stroke="{g}" stroke-width="1.5" />',
            "dots": '<g fill="{g}"><ellipse cx="69.28" cy="40" rx="7" ry="4" /><ellipse cx="0" cy="0" rx="7" ry="4" /><ellipse cx="138.56" cy="0" rx="7" ry="4" /><ellipse cx="0" cy="80" rx="7" ry="4" /><ellipse cx="138.56" cy="80" rx="7" ry="4" /></g>',
            "stripes": '<path d="M0 0L138.56 80M-69.28 40L69.28 120M69.28 -40L207.84 40" fill="none" stroke="{g}" stroke-width="13" opacity="0.4" />',
            "plus": '<path d="M52 30L86.56 50M52 50L86.56 30M-17.28 -10L17.28 10M121.28 70L155.84 90M121.28 10L155.84 -10M-17.28 90L17.28 70" fill="none" stroke="{g}" stroke-width="3" />'}


def ground(p, pal, c=None):
    """The page: a pale field with a slanted pattern that drifts one cell in a scene."""
    g = tint(pal[1], 0.7)
    art = PATTERNS[variety.pick(c, "k-ground") if c else "rhombs"].replace("{g}", g)
    return (f'<div class="bgk" data-layout-ignore></div><svg class="stg" viewBox="0 0 1920 1080" data-layout-ignore data-layout-allow-overflow><defs>'
            f'<pattern id="{p}-gp" width="138.56" height="80" patternUnits="userSpaceOnUse">{art}</pattern></defs>'
            f'<rect id="{p}-gr" x="-140" y="-80" width="2200" height="1340" fill="url(#{p}-gp)" opacity="0.55" /></svg>')


def drift(p, d):
    return f'    tl.fromTo("#{p}-gr", {{ x: 0, y: 0 }}, {{ x: 69.28, y: 40, duration: {d:.2f}, ease: "none" }}, 0);'


def stage(p, inner, defs=""):
    return (f'<svg class="stg" viewBox="0 0 1920 1080" data-layout-ignore data-layout-allow-overflow>{f"<defs>{defs}</defs>" if defs else ""}'
            f'<g id="{p}-cam">{inner}</g></svg>')


def cam(p, d, s0, s1, origin):
    return f'    tl.fromTo("#{p}-cam", {{ scale: {s0}, svgOrigin: "{origin}" }}, {{ scale: {s1}, svgOrigin: "{origin}", duration: {d:.2f}, ease: "sine.inOut" }}, 0);'


def title(p, eyebrow, html, size=60):
    return f'<div class="ttl"><div class="ey" id="{p}-e">{E(eyebrow)}</div><div class="h" id="{p}-t" style="font-size: {size}px">{html}</div></div>'


def heads(p, t=0.35):
    return [up(f"#{p}-e", t, 0, 0.8, 26), up(f"#{p}-t", t + 0.12, 0, 0.9, 34)]


def kscene(sid, pal, css, body, js, enter=True, c=None):
    if c and '<span class="ac">' in body.split(f'id="{sid}-t"')[-1].split("</div>")[0]:  # the title's key words
        more, line = variety.underline(c, f"#{sid}-t .ac", 1.2, tint(pal[1], 0.35 if variety.pick(c, "underline") == "line" else 0.66))
        css, js = css + more, [*js, line]
    return scene(sid, 1920, 1080, k_css(pal) + css, body, "\n".join(x for x in js if x), "", enter)


def drop(sel, t, high=460, d=0.75):
    """A block falls into place and settles: no second bounce, so many of them stay calm."""
    return [f'    gsap.set("{sel}", {{ y: {-high}, opacity: 0 }});',
            f'    tl.to("{sel}", {{ opacity: 1, duration: 0.16, ease: "none" }}, {t:.2f});',
            f'    tl.to("{sel}", {{ y: 0, duration: {d}, ease: "bounce.out" }}, {t:.2f});']


def cube(iso, x, y, z, s, pal, left, right, gid):
    """The technology's cube: pictograms raised on both faces that look at us, a light rim on top."""
    col = pal[1]
    side = darken(col, 0.5)
    m = s * 0.14
    return (iso.box(x, y, z, s, s, s, col) + iso.poly(tint(col, 0.42), (x + m, y + m, z + s), (x + s - m, y + m, z + s), (x + s - m, y + s - m, z + s), (x + m, y + s - m, z + s))
            + iso.mark(left, x + s / 2, y + s, z + s / 2, s * 0.72, "#ffffff", side, "left", 9, f"{gid}l")
            + iso.mark(right, x + s, y + s / 2, z + s / 2, s * 0.72, "#ffffff", side, "right", 9, f"{gid}r"))


def pulse(p, iso, x, y, r, col, times):
    """Rings that run out over the floor from under the cube."""
    cx, cy = iso.p(x, y, 0)
    html, js = "", []
    for i, t in enumerate(times):
        html += iso.ring(x, y, 0, r, "none", f' id="{p}-pu{i}" stroke="{col}" stroke-width="6" opacity="0"')
        js.append(f'    tl.fromTo("#{p}-pu{i}", {{ scale: 0.5, opacity: 0.7, svgOrigin: "{cx:.0f} {cy:.0f}" }}, {{ scale: 1.5, opacity: 0, svgOrigin: "{cx:.0f} {cy:.0f}", duration: 1.5, ease: "power2.out", immediateRender: false }}, {t:.2f});')
    return html, js


def platform(iso, form, pal):
    """What the world stands on: (svg). Its top is at z 0, its middle at (5.5, 5.5)."""
    rim, side = tint(pal[1], 0.35), "#e9eff6"
    if form == "round":
        return (iso.ring(6.6, 5.6, -1.7, 7.5, INK, ' opacity="0.10"') + iso.cyl(5.5, 5.5, -.9, 7.55, .55, rim, gid="kpf0") + iso.cyl(5.5, 5.5, -.35, 7.55, .35, side, "#ffffff", gid="kpf1"))
    shade = iso.poly(INK, (1.2, 12, -1.6), (13, 12, -1.6), (13, .8, -1.6), (1.2, .8, -1.6), extra=' opacity="0.10"')
    if form == "step":  # a wider step under it
        return shade + iso.box(-.7, -.7, -1.15, 12.4, 12.4, .5, rim, edge=False) + iso.box(0, 0, -.65, 11, 11, .65, side, "#ffffff")
    if form == "tiles":  # four blocks set side by side
        return shade + "".join(iso.box(x, y, -.9, 5.35, 5.35, .55, rim, edge=False) + iso.box(x, y, -.35, 5.35, 5.35, .35, side, "#ffffff") for x, y in ((0, 0), (5.65, 0), (0, 5.65), (5.65, 5.65)))
    return shade + iso.box(0, 0, -.9, 11, 11, .55, rim, edge=False) + iso.box(0, 0, -.35, 11, 11, .35, side, "#ffffff")


def inner(iso, x, y, z, k):
    """A drawing board on (x, y, z), k times as large."""
    return Iso(*iso.p(x, y, z), iso.u * k)


def world(p, c, pal, iso, d, entry):
    """The platform with the patent's world on it: (svg, js). entry: the blocks drop in (k1), or stand there already (k7)."""
    place, subject = illust.cast(c)[0], subject_of(c)
    hero = c.get("hero") or "spark"
    steps = process_icons(c, c["process"]["steps"])
    second = next((n for n in steps if n != hero), "spark")
    icons = [a.get("icon") for a in c["apps"]] + steps
    turn = variety.number(c) % len(icons)
    left, back, low, right, far = cast_of(place, subject, icons[turn:] + icons[:turn])
    base = platform(iso, variety.pick(c, "k-base"), pal).replace("kpf", f"{p}pf")
    lane = "M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fz" % sum((iso.p(*q) for q in ((3.2, 3.2), (7.8, 3.2), (7.8, 7.8), (3.2, 7.8))), ())
    base += (f'<path d="{lane}" fill="none" stroke="{tint(pal[1], 0.72)}" stroke-width="26" stroke-linejoin="round" />'
             f'<path id="{p}-ln" d="{lane}" fill="none" stroke="#ffffff" stroke-width="5" stroke-dasharray="16 20" stroke-linecap="round" />')
    corner, flip = variety.pick(c, "k-place") == "corner", variety.pick(c, "k-flip") == "yes"
    spots = [("wb", back, *((.3, .3) if corner else (4.2, .3))), ("wa", far, .3, 4.2), ("wr", right, 8.1, .3), ("wl", left, .3, 8.0)]
    fx, fy = (8.15, 4.4) if corner else (8.1, 8.1)
    if flip:
        spots, fx, fy = [(n, k, y, x) for n, k, x, y in spots], fy, fx
    spots.sort(key=lambda q: q[2] + q[3])
    groups = "".join(f'<g id="{p}-{k}">{prop(iso, kind, x, y, 0, f"{p}{k}", pal, subject)}</g>' for k, kind, x, y in spots)
    ring, js = pulse(p, iso, 5.5, 5.5, 2.4, pal[1], [t for t in ((2.35, 4.6, 6.4) if entry else (1.2, 3.2, 5.2)) if t + 1.5 < d])
    if thing := CORE.get(subject):  # what the patent is about, its pictogram hovering over it (not where it would cover the thing in the corner behind)
        z = .3 + HIGH[thing] * 1.2 + .5
        core = (f'<g id="{p}-cu">{iso.box(3.75, 3.75, 0, 3.5, 3.5, .3, tint(pal[1], .45), "#f7fafd")}{prop(inner(iso, 3.95, 3.95, .3, 1.2), thing, 0, 0, 0, p + "c", pal, subject)}'
                + ("" if corner else f'<g id="{p}-cb">{cube(iso, 5.5 - .62, 5.5 - .62, z, 1.24, pal, hero, second if second != "spark" else hero, p + "b")}</g>') + '</g>')
    else:
        core = (f'<g id="{p}-cu">{iso.shadow(4.2, 4.2, 2.6, 2.6)}{iso.box(3.9, 3.9, 0, 3.2, 3.2, .3, "#dfe7f0", "#f7fafd")}'
                f'<g id="{p}-cb">{cube(iso, 4.2, 4.2, .3, 2.6, pal, hero, second, p + "c")}</g></g>')
    front = f'<g id="{p}-wf">{prop(iso, low, fx, fy, 0, p + "f", pal, subject)}</g>'
    # two parcels ride the lane round the cube
    seg, lap = 34 * 1.0, 6.4
    cars = ""
    for k in range(2):
        cars += f'<g id="{p}-v{k}">{iso.box(2.95, 2.95, 0, .5, .5, .45, (pal[0], pal[2])[k])}</g>'
    X, Y = (lambda n: (n * C * iso.u, n * .5 * iso.u)), (lambda n: (-n * C * iso.u, n * .5 * iso.u))
    way = [(0, 0), X(4.6), tuple(a + b for a, b in zip(X(4.6), Y(4.6))), Y(4.6)]
    for k in range(2):
        t, i = (2.6 if entry else 0.0), 2 * k
        js.append(f'    gsap.set("#{p}-v{k}", {{ x: {way[i][0]:.1f}, y: {way[i][1]:.1f}{", opacity: 0" if entry else ""} }});')
        if entry:
            js.append(f'    tl.to("#{p}-v{k}", {{ opacity: 1, duration: 0.3 }}, {t - 0.3:.2f});')
        while t < d - 0.05:
            i = (i + 1) % 4
            js.append(f'    tl.to("#{p}-v{k}", {{ x: {way[i][0]:.1f}, y: {way[i][1]:.1f}, duration: {lap / 4}, ease: "none" }}, {t:.2f});')
            t += lap / 4
    js.append(f'    tl.fromTo("#{p}-ln", {{ strokeDashoffset: 0 }}, {{ strokeDashoffset: {-seg * round(d):.0f}, duration: {d:.2f}, ease: "none" }}, 0);')
    # the parcels pass behind the cube on the far side: drawn before it there, after it on the near side
    svg = base + ring + groups + cars + core + front
    if entry:
        for k, (n, _, _, _) in enumerate(spots):
            js += drop(f"#{p}-{n}", 0.45 + 0.2 * k)
        js += drop(f"#{p}-wf", 1.3) + drop(f"#{p}-cu", 1.65, 620, 0.85)
    top = iso.p(5.5, 5.5, .3)
    if f'id="{p}-cb"' in core:
        js.append(f'    tl.fromTo("#{p}-cb", {{ y: 0 }}, {{ y: {-16 if CORE.get(subject) else -26}, duration: 1.3, ease: "sine.inOut", yoyo: true, repeat: {max(1, int((d - 3.2) / 1.3)) if entry else int(d / 1.3)} }}, {2.9 if entry else 0.2:.2f});')
    return svg, js, top


# ------------------------------------------------------------------------------------------------------------------ k1
def k1(c, pal, d):
    p = "k1"
    iso = Iso(1385, 330, 46)
    svg, js, _ = world(p, c, pal, iso, d, True)
    ts = max(58, wrap_fit(c["sub"], 96, 700, 2))
    hs = max(30, min(40, fit_lines(c["headline"].replace("|", ""), 40, 1340)))
    chips = (f'<span class="ch">{E(c.get("patlabel", "등록특허"))} {E(c["regno"])}</span><span class="ch nm">{plain(c["name"])}</span>')
    body = ground(p, pal, c) + stage(p, svg) + f"""
      <div style="position: absolute; left: 110px; top: 0; width: 740px; height: 960px; display: flex; flex-direction: column; justify-content: center; align-items: flex-start">
        <div class="ey" id="{p}-e">{E(c["institute"])}</div>
        <div class="h" id="{p}-t" style="margin-top: 28px; font-size: {ts}px">{even_wrap(c["sub"], ts, 700)}</div>
        <div class="sub" id="{p}-b" style="margin-top: 26px; font-size: {hs}px">{plain(c["headline"])}</div>
        <div id="{p}-chips" style="display: flex; flex-wrap: wrap; gap: 20px; margin-top: 40px">{chips}</div></div>"""
    css = f"""
    .ch {{ font-size: 28px; font-weight: 700; padding: 12px 24px; border-radius: 12px; background: #fff; color: {INK}; white-space: nowrap; box-shadow: {edge(tint(pal[1], 0.5), 4)}; }}
    .ch.nm {{ background: {acc(pal)}; color: #fff; box-shadow: {edge(darken(pal[1], 0.62), 4)}; }}"""
    js = [drift(p, d), cam(p, d, 1.08, 1.0, "1385 580")] + js
    js += ['    tl.fromTo("#k1-t", { x: -30 }, { x: 0, duration: 1.0, ease: "expo.out" }, 0);',  # the title is there from the first frame, the thumbnail
           up(f"#{p}-e", 0.3), up(f"#{p}-b", 0.9), up(f"#{p}-chips .ch", 1.5, 0.15)]
    js += [f'    tl.to("#{p}-chips .ch:nth-child({k})", {{ x: 6, y: -6, duration: 0.3, ease: "sine.inOut", yoyo: true, repeat: 1 }}, {t});' for k, t in ((1, 4.4), (2, 4.6), (2, 6.4))]
    return kscene(p, pal, css, body, js, False)


# ------------------------------------------------------------------------------------------------------------------ k2
def k2(c, pal, d):
    p = "k2"
    chips = c["chips"][:4]
    n = len(chips)
    a = acc(pal)
    gap = 128 if n > 3 else 160
    form = variety.pick(c, "k-facts")  # layers, discs, blocks (each with its own pictogram) or stairs
    side, deep = {"layers": (4.5 if n > 3 else 4.9, .5), "discs": (4.3 if n > 3 else 4.7, .62), "blocks": (3.3, 1.55 if n > 3 else 2.0), "stairs": (3.4, 0)}[form]
    ht = side * 62  # a slab's height on the screen
    y0 = 270 + (690 - (ht + gap * (n - 1) + deep * 62 + 9)) / 2
    cols = [pal[1], tint(pal[1], 0.35), tint(pal[1], 0.6), "#e6edf5"]
    ics = chip_icons(chips)
    layers, cards, lines, js = "", "", "", []
    mid = (n - 1) / 2
    su = gap / 1.9  # stairs: one step to the right and down is one card's pitch
    sy = 300 + (640 - ((n * 1.3 + side) / 2 + 1.25 * n) * su) / 2 + 1.25 * n * su
    for i in (range(n) if form == "stairs" else reversed(range(n))):  # the lowest first; of the stairs the highest, at the back
        col = cols[i] if i < n - 1 or n < 3 else cols[3]
        if form == "stairs":
            it, x, h = Iso(500, sy, su), 1.3 * i, 1.25 * (n - i)
            rx, ry = it.p(x + 1.3, 0, h)
            ry += .3 * su
            slab = it.box(x, 0, 0, 1.3, side, h, col) + it.mark(ics[i], x + .65, side / 2, h, 1.15, "#ffffff" if col != cols[3] else a, darken(col, .45), "top", 7, f"{p}h{i}")
            slab += it.mark(ics[i], x + .65, side, h - .75, .95, "#ffffff" if col != cols[3] else a, darken(col, .45), "left", 5, f"{p}f{i}")
            cy = y0 + side * 62 / 2 + 15 + gap * i
            cy = sy - (1.25 * n) * su + gap * i + .95 * su
            ry = cy
            rx = it.p(x + 1.3, .3 * 0 + .1, h)[0] - 8
        else:
            it = Iso(520, y0 + gap * i, 62)
            rx, ry = it.p(side, 0, -deep / 2)
            cy = y0 + ht / 2 + deep * 31 + gap * i
        if form == "discs":
            r = side / 1.7321
            slab = it.cyl(side / 2, side / 2, -deep, r, deep, col, gid=f"{p}e{i}") + it.ring(side / 2, side / 2, 0, r * .82, tint(col, .45))
            rx = it.p(side / 2, side / 2)[0] + r * 1.2247 * 62
        elif form != "stairs":
            slab = it.box(0, 0, -deep, side, side, deep, col)
            slab += it.poly(tint(col, 0.45), (.45, .45, 0), (side - .45, .45, 0), (side - .45, side - .45, 0), (.45, side - .45, 0))
        if form == "blocks":
            ink = "#ffffff" if col != cols[3] else a
            slab += "".join(it.mark(ics[i], *at, -deep / 2, deep * .82, ink, darken(col, .45), way, 5, f"{p}{way[0]}{i}") for at, way in (((side / 2, side), "left"), ((side, side / 2), "right")))
        if i == 0 and form != "stairs":
            slab += it.mark(c.get("hero") or "spark", side / 2, side / 2, 0, side * .62, "#ffffff", darken(pal[1], 0.45), "top", 18, f"{p}h")
        elif form in ("layers", "discs"):  # only its front corner shows under the one above
            q = side - .9 if form == "layers" else side * .78
            slab += it.ball(q, q, .22, .22, cols[max(0, i - 1)], f"{p}d{i}")
        low = -1 - deep
        shade = it.poly(INK, (.5, .5, low), (side + .5, .5, low), (side + .5, side + .5, low), (.5, side + .5, low), extra=f' opacity="{0.10 if i == n - 1 else 0}"') if form != "stairs" else ""
        layers += f'<g id="{p}-s{i}">{shade if i == n - 1 else ""}{slab}</g>'
        lines += f'<g id="{p}-l{i}"><path d="M{rx + 6:.0f} {ry:.0f}H1010" pathLength="1" stroke="{a}" stroke-width="4" fill="none" /><circle cx="{rx + 6:.0f}" cy="{ry:.0f}" r="9" fill="{a}" /></g>'
        js.append(f'    tl.fromTo("#{p}-s{i}", {{ y: {(260 + 60 * i) if form == "stairs" else (mid - i) * max(0, gap - 34 - deep * 45):.0f}{", opacity: 0" if form == "stairs" else ""} }}, {{ y: 0{", opacity: 1" if form == "stairs" else ""}, duration: 1.0, ease: "back.out(1.25)" }}, {(0.4 + 0.14 * i) if form == "stairs" else 0.75 + 0.07 * i:.2f});')
        ch = chips[i]
        vu = ch["v"] + ch.get("u", "")
        bh = 112
        cards += (f'<div class="kc cd" id="{p}-b{i}" style="top: {cy - bh / 2:.0f}px; height: {bh}px"><div class="ic">{icon(ics[i], 52, a, 5)}</div>'
                  f'<div><small>{E(ch["k"])}</small><b style="font-size: {fit(vu, 48, 600)}px">{E(ch["v"])}<em>{E(ch.get("u", ""))}</em></b></div></div>')
        t = 1.35 + 0.4 * i
        js.append(f'    tl.fromTo("#{p}-l{i} path", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.45, ease: "power2.out" }}, {t:.2f});')
        js.append(f'    tl.fromTo("#{p}-l{i} circle", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.15 }}, {t - 0.05:.2f});')
        js.append(f'    tl.fromTo("#{p}-b{i}", {{ opacity: 0, x: 90 }}, {{ opacity: 1, x: 0, duration: 0.75, ease: "expo.out" }}, {t + 0.2:.2f});')
    hl = c["headline"].replace("|", "")
    body = (ground(p, pal, c) + stage(p, f'<g id="{p}-all">{layers}</g>{lines}') + title(p, "발명 개요", grad_text(c["headline"], "ac"), fit(hl, 60, 1680)) + cards)
    css = f"""
    .kc {{ outline: 4px solid rgba(255, 255, 255, 0); position: absolute; left: 1010px; width: 780px; display: flex; align-items: center; gap: 26px; padding: 0 30px; }}
    .kc .ic {{ flex: none; width: 82px; height: 82px; border-radius: 16px; background: {tint(pal[1], 0.84)}; display: flex; align-items: center; justify-content: center; }}
    .kc small {{ display: block; font-size: 28px; font-weight: 600; color: {MUTED}; white-space: nowrap; }}
    .kc b {{ display: block; font-weight: 800; letter-spacing: -0.03em; color: {INK}; white-space: nowrap; line-height: 1.15; }}
    .kc b em {{ letter-spacing: 0; font-style: normal; font-size: 28px; font-weight: 700; margin-left: 6px; color: {MUTED}; }}"""
    js = [drift(p, d)] + heads(p) + drop(f"#{p}-all", 0.2, 500, 0.5)[:2] + [f'    tl.to("#{p}-all", {{ y: 0, duration: 0.5, ease: "power3.out" }}, 0.20);'] + js
    st = 1.35 + 0.4 * n + 0.6
    js += spotlight(f"#{p}-b{{i}}", chips, st, d - 0.6, f'x: -14, outlineColor: "{pal[1]}"', 'x: 0, outlineColor: "rgba(255, 255, 255, 0)"')
    return kscene(p, pal, css, body, js, c=c)


# ------------------------------------------------------------------------------------------------------------------ k3
def k3(c, pal, d):
    p = "k3"
    a = acc(pal)
    steps = c["process"]["steps"][:6]
    n = len(steps)
    icons = process_icons(c, steps)
    U, GAP = 68, 6.4
    iso = Iso(1400 - 1.6 * C * U + 2.6 * C * U, 640 - (1.6 + 2.6) * .5 * U, U)  # the product under machine 0 stands at (1400, 640)
    dx, dy = GAP * C * U, GAP * .5 * U
    far, near = "", ""
    lo, hi = -14, GAP * n + 12
    belt = (iso.shadow(lo, 1.95, hi - lo, 1.3, 0) + iso.box(lo, 1.95, 0, hi - lo, 1.3, .55, "#8b9ab0", "#5d6b80", edge=False)
            + iso.poly("#dfe6ee", (lo, 3.25, .4), (hi, 3.25, .4), (hi, 3.25, .55), (lo, 3.25, .55)))
    q = iso.p(lo, 2.6, .55), iso.p(hi, 2.6, .55)
    belt += f'<path id="{p}-bl" d="M{q[0][0]:.1f} {q[0][1]:.1f}L{q[1][0]:.1f} {q[1][1]:.1f}" stroke="#93a2b8" stroke-width="{1.1 * U:.0f}" stroke-dasharray="5 {U * .8 - 5:.1f}" fill="none" opacity="0.55" />'
    for i in range(n):
        x = GAP * i
        far += iso.poly("#ffffff", (x - 1.2, -2.2, 0), (x + 4.4, -2.2, 0), (x + 4.4, 4.2, 0), (x - 1.2, 4.2, 0), extra=' opacity="0.75"')
        far += iso.poly(tint(pal[1], 0.45), (x - 1.2, -2.2, 0), (x + 4.4, -2.2, 0), (x + 4.4, 4.2, 0), (x - 1.2, 4.2, 0), extra=f' id="{p}-fl{i}" opacity="0"')
    for i in range(n):  # what stands on a machine tells a mill from an oven
        x = GAP * i
        m = (iso.shadow(x, -1.5, 3.2, 2.6) + iso.box(x, -1.5, 0, 3.2, 2.6, 3.3, "#eef3f8")
             + iso.poly(darken(pal[1], 0.05), (x, 1.1, 0), (x + 3.2, 1.1, 0), (x + 3.2, 1.1, .7), (x, 1.1, .7)) + iso.poly(darken(pal[1], 0.22), (x + 3.2, -1.5, 0), (x + 3.2, 1.1, 0), (x + 3.2, 1.1, .7), (x + 3.2, -1.5, .7))
             + iso.poly("#ffffff", (x + 3.2, -1.3, .95), (x + 3.2, .9, .95), (x + 3.2, .9, 3.05), (x + 3.2, -1.3, 3.05))  # its sign, on the side the arm leaves free
             + iso.mark(icons[i], x + 3.2, -.2, 2.0, 1.65, pal[1], darken(pal[1], 0.5), "right", 8, f"{p}m{i}"))
        m += iso.rig(RIGS.get(icons[i], "dome"), x - .05, -1.5, 3.3, f"{p}z{i}", pal[1])
        lx, ly = iso.p(x + .3, .8, 3.3)
        m += iso.cyl(x + .3, .8, 3.3, .13, .3, "#c9d3df", gid=f"{p}k{i}") + f'<circle id="{p}-lp{i}" cx="{lx:.1f}" cy="{ly - .42 * U:.1f}" r="13" fill="{GREY}" />'
        far += f'<g id="{p}-m{i}">{m}</g>'
        # the arm over the belt and its press
        near += (f'<g id="{p}-pr{i}">{iso.cyl(x + 1.6, 2.6, 1.95, .13, .8, "#c9d3df", gid=f"{p}q{i}")}{iso.box(x + 1.1, 2.1, 1.8, 1.0, 1.0, .24, pal[1])}</g>'
                 + iso.box(x + 1.15, 1.1, 2.6, .9, 2.0, .4, "#dbe3ec"))
    # the product: from plain to finished, a little more of its colour at every machine
    tones = [tint(GREY, 0.35)] + [tint(pal[1], 0.75 * (1 - (i + 1) / n)) if i + 1 < n else pal[1] for i in range(n)]
    tok, ware = "", WARE.get(illust.cast(c)[1], "box")
    for i, col in enumerate(tones):
        last = i == n
        hero = c.get("hero") or "spark"
        if ware == "can":
            it = iso.cyl(1.6, 2.6, .55, .56, .95, col, gid=f"{p}w{i}") + (iso.mark(hero, 1.6, 2.6, 1.5, .8, "#ffffff", darken(pal[1], 0.4), "top", 5, f"{p}tm") if last else "")
        elif ware == "tray":
            it = iso.box(1.0, 2.0, .55, 1.2, 1.2, .55, "#e9eef5" if i == 0 else tint(pal[1], .7)) + "".join(iso.ball(1.3 + .3 * (q % 3), 2.3 + .3 * (q // 3), 1.2, .2, col, f"{p}w{i}{q}") for q in range(9))
        else:
            it = iso.box(1.05, 2.05, .55, 1.1, 1.1, .85, col) + (iso.mark(hero, 1.6, 2.6, 1.4, .9, "#ffffff", darken(pal[1], 0.4), "top", 5, f"{p}tm") if last else "")
        tok += f'<g id="{p}-g{i}"{"" if i == 0 else chr(32) + "opacity=" + chr(34) + "0" + chr(34)}>{it}</g>'
    svg = f'<g id="{p}-w">{far}{belt}<g id="{p}-tk">{tok}</g>{near}</g>'
    rh = min(150, 700 / n)
    vals = any(s["big"] for s in steps)
    bs = max(30, min(46, fit(max((s["big"] + s.get("u", "") for s in steps), key=len), 46, 210))) if vals else 0
    rows = ""
    nw = 640 - (230 if vals else 0)
    ns = max(30, min(fit(s["n"], 38, nw) for s in steps))
    for i, s in enumerate(steps):
        rows += (f'<div class="gh" style="top: {rh * i + 5:.0f}px; height: {rh - 10:.0f}px" id="{p}-h{i}" data-layout-ignore></div>'  # the place it will take
                 f'<div class="rw" id="{p}-r{i}" style="height: {rh:.0f}px"><i class="on" id="{p}-o{i}"></i><div class="no">{i + 1}</div>'
                 f'<div class="tx"><b style="font-size: {ns}px">{E(s["n"])}</b>' + (f'<span>{E(s["d"])}</span>' if s["d"] else "") + '</div>'
                 + (f'<div class="bg" style="font-size: {bs}px">{E(s["big"])}<small>{E(s.get("u", ""))}</small></div>' if s["big"] else "") + "</div>")
    tt = c["process"]["title"]
    ts = max(44, wrap_fit(tt.replace("|", ""), 58, 720, 2)) if fit(tt.replace("|", ""), 58, 720) < 50 else fit(tt.replace("|", ""), 58, 720)
    top = 268 + (720 - rh * n) / 2 if rh * n < 660 else 276
    body = (ground(p, pal, c) + stage(p, svg) + f"""
      <div class="pn"></div>
      <div style="position: absolute; left: 90px; top: 92px; width: 740px"><div class="ey" id="{p}-e">기술 핵심</div>
        <div class="h" id="{p}-t" style="margin-top: 16px; font-size: {ts}px">{grad_text(tt, "ac")}</div></div>
      <div class="ls" style="top: {top:.0f}px">{rows}</div>""")
    css = f"""
    .pn {{ position: absolute; left: 0; top: 0; bottom: -90px; width: 880px; background: #ffffff; box-shadow: 14px 0 0 {tint(pal[1], 0.55)}, 40px 0 80px rgba(20, 40, 70, 0.12); }}
    .ls {{ position: absolute; left: 60px; width: 780px; }}
    .gh {{ position: absolute; left: 0; right: 0; border-radius: 18px; background: {tint(pal[1], 0.95)}; }}
    .rw {{ position: relative; display: flex; align-items: center; gap: 24px; padding: 0 26px 0 30px; }}
    .rw .on {{ position: absolute; inset: 5px 0; border-radius: 18px; background: {tint(pal[1], 0.86)}; opacity: 0; }}
    .rw .no {{ position: relative; flex: none; width: 58px; height: 58px; border-radius: 14px; background: {a}; color: #fff; font-family: Outfit, Pretendard; font-size: 32px; font-weight: 800; line-height: 58px; text-align: center; }}
    .rw .tx {{ position: relative; flex: 1; min-width: 0; }}
    .rw b {{ display: block; font-weight: 800; letter-spacing: -0.03em; color: {INK}; line-height: 1.2; }}
    .rw span {{ display: block; margin-top: 3px; font-size: 28px; color: {MUTED}; line-height: 1.25; }}
    .rw .bg {{ position: relative; flex: none; font-family: Outfit, Pretendard; font-weight: 800; color: {a}; white-space: nowrap; }}
    .rw .bg small {{ letter-spacing: 0; font-size: 28px; margin-left: 4px; }}"""
    T = [1.0 + i * (d - 2.4) / max(1, n - 1 + 0.4) for i in range(n)]
    mv = min(0.95, (T[1] - T[0]) * 0.7) if n > 1 else 0.9
    js = [drift(p, d)] + heads(p, 0.3)
    js.append(f'    gsap.set("#{p}-w", {{ x: {dx:.1f}, y: {dy:.1f} }});')
    js.append(f'    gsap.set("#{p}-tk", {{ x: {-dx:.1f}, y: {-dy:.1f} }});')
    js.append(f'    gsap.set("#{p}-bl", {{ strokeDashoffset: {GAP * U:.1f} }});')
    for i in range(n):
        t = T[i]
        a0 = max(0.05, t - mv)
        dur = t - a0
        js.append(f'    tl.to("#{p}-w", {{ x: {-dx * i:.1f}, y: {-dy * i:.1f}, duration: {dur:.2f}, ease: "power2.inOut" }}, {a0:.2f});')
        js.append(f'    tl.to("#{p}-tk", {{ x: {dx * i:.1f}, y: {dy * i:.1f}, duration: {dur:.2f}, ease: "power2.inOut" }}, {a0:.2f});')
        js.append(f'    tl.to("#{p}-bl", {{ strokeDashoffset: {-GAP * U * i:.1f}, duration: {dur:.2f}, ease: "power2.inOut" }}, {a0:.2f});')
        if i:
            js.append(f'    tl.to("#{p}-o{i - 1}", {{ opacity: 0, duration: 0.35 }}, {t - 0.3:.2f});')
            js.append(f'    tl.to("#{p}-fl{i - 1}", {{ opacity: 0, duration: 0.35 }}, {t - 0.3:.2f});')
        js.append(f'    tl.fromTo("#{p}-r{i}", {{ opacity: 0, x: -50 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }}, {t - 0.2:.2f});')
        js.append(f'    tl.to("#{p}-h{i}", {{ opacity: 0, duration: 0.3 }}, {t:.2f});')
        js.append(f'    tl.to("#{p}-o{i}", {{ opacity: 1, duration: 0.3 }}, {t - 0.05:.2f});')
        js.append(f'    tl.to("#{p}-fl{i}", {{ opacity: 0.8, duration: 0.3 }}, {t - 0.05:.2f});')
        js.append(f'    tl.to("#{p}-lp{i}", {{ fill: "{pal[1]}", duration: 0.15 }}, {t:.2f});')
        js.append(f'    tl.to("#{p}-pr{i}", {{ y: {.4 * U:.0f}, duration: 0.2, ease: "power3.in" }}, {t + 0.05:.2f});')
        js.append(f'    tl.to("#{p}-pr{i}", {{ y: 0, duration: 0.4, ease: "power2.out" }}, {t + 0.33:.2f});')
        js.append(f'    tl.set("#{p}-g{i + 1}", {{ opacity: 1 }}, {t + 0.26:.2f});')
        js.append(f'    tl.set("#{p}-g{i}", {{ opacity: 0 }}, {t + 0.27:.2f});')
    return step_mark(kscene(p, pal, css, body, js, c=c), T)


# ------------------------------------------------------------------------------------------------------------------ k4
def source_line(p, c):
    """Where the values or the drawing come from, under what they stand in."""
    return f'<div id="{p}-src" style="position: absolute; left: 110px; top: 926px; font-size: 28px; color: {MUTED}">{E(c["source"])}</div>'


def k4(c, pal, d):
    p = "k4"
    a = acc(pal)
    pr = c["proof"]
    js = [drift(p, d)]
    css = f"""
    .blk {{ position: absolute; inset: 0; }}{ITEM_CSS}
    .blk .lt {{ position: absolute; left: 110px; top: 90px; width: 700px; height: 860px; display: flex; flex-direction: column; justify-content: center; align-items: flex-start; }}
    .blk .lb {{ margin-top: 26px; font-weight: 800; letter-spacing: -0.035em; color: {INK}; line-height: 1.2; }}
    .blk .bn {{ margin-top: 10px; font-family: Outfit, Pretendard; font-weight: 800; letter-spacing: -0.05em; color: {a}; white-space: nowrap; line-height: 1.1; }}
    .blk .bn small {{ letter-spacing: 0; font-size: 0.36em; margin-left: 8px; }}
    .blk .s {{ margin-top: 18px; color: {MUTED}; line-height: 1.45; }}
    .blk .dl {{ margin-top: 24px; padding: 8px 24px; border-radius: 12px; font-size: 38px; font-weight: 800; color: #fff; background: {a}; box-shadow: {edge(darken(pal[1], 0.62), 4)}; }}
    .blk .dl.same {{ color: {INK}; background: #fff; box-shadow: {edge(tint(pal[1], 0.5), 4)}; }}
    .cn {{ position: absolute; text-align: center; font-size: 28px; font-weight: 600; color: {MUTED}; line-height: 1.25; }}
    .cn.hi {{ color: {a}; font-weight: 800; }}
    .cv {{ position: absolute; text-align: center; font-family: Outfit, Pretendard; font-weight: 800; color: {INK}; white-space: nowrap; line-height: 1; }}
    .cv.hi {{ color: {a}; }}
    .pl {{ display: flex; align-items: center; gap: 20px; flex: 0 1 112px; border-bottom: 2px solid #e6ecf3; }}
    .pl b {{ min-width: 58px; height: 52px; padding: 0 12px; border-radius: 12px; background: {a}; color: #fff; font-size: 28px; text-align: center; line-height: 52px; }}
    .pl b.dot {{ min-width: 18px; width: 18px; height: 18px; padding: 0; margin: 0 20px; border-radius: 5px; }}
    .pl .n {{ font-size: 34px; font-weight: 700; color: {INK}; white-space: nowrap; line-height: 1.25; }}
    .pl .s {{ font-size: 28px; color: {MUTED}; line-height: 1.25; }}"""
    if pr.get("kind") == "anatomy":
        wh = _dims(os.path.join(ROOT, "data", "patents", c["appno"], pr["figure"]))
        wide = bool(wh) and wh[0] / wh[1] > 1.7
        bx, by, bw, bh = (150, 300, 1600, 395) if wide else (150, 300, 900, 590)
        lay = "left: 150px; top: 712px; width: 1600px; height: 185px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 0 40px" if wide else "left: 1130px; top: 300px; width: 620px; height: 590px; display: flex; flex-direction: column; justify-content: center"
        fm_html, fm_js = fig_markers(c, pr, p, (bx - 110, by - 280, bw, bh), 1.6, 0.7)
        named = pr["parts"][:6]
        room = (425 if wide else 540, 185 / -(-len(named) // 3) if wide else 590 / len(named))  # a row's text width and height
        says = [E(str(q.get("d") or "")) for q in named] if all(48 + 35 * line_count(str(q.get("d") or ""), 28, room[0]) <= room[1] for q in named) else [""] * len(named)
        parts = "".join(f'<div class="pl" id="{p}-p{i}">' + (f'<b>{E(str(q["ref"]))}</b>' if q.get("ref") else '<b class="dot"></b>')
                        + f'<div><div class="n">{E(q["n"])}</div>' + (f'<div class="s">{says[i]}</div>' if says[i] else "") + '</div></div>' for i, q in enumerate(named))
        body = (ground(p, pal, c) + title(p, pr.get("eyebrow", "ANATOMY"), grad_text(pr.get("title", "핵심 |구성"), "ac"))
                + f'<div class="cd" id="{p}-bd" style="position: absolute; left: 110px; top: 280px; width: 1690px; height: 630px">'
                f'<img id="{p}-img" src="assets/fig/{E(pr["figure"])}" alt="{E(pr.get("figcap", "도면"))}" style="position: absolute; left: {bx - 110}px; top: {by - 280}px; width: {bw}px; height: {bh}px; object-fit: contain" />{fm_html}</div>'
                f'<div style="position: absolute; {lay}">{parts}</div>')
        if c.get("source"):
            body += source_line(p, c)
            js.append(up(f"#{p}-src", 0.9, dist=16))
        js += heads(p) + [up(f"#{p}-bd", 0.35, 0, 0.9, 60), up(".pl", 1.6, 0.7, 0.7, 24)] + fm_js
        js.append(f'    tl.fromTo(["#{p}-img", "#{p}-fm"], {{ scale: 1 }}, {{ scale: 1.03, duration: {d - 1:.1f}, ease: "none" }}, 0.8);')
        return kscene(p, pal, css, body, js, c=c)
    items = pr["items"][:3]
    k = len(items)
    T = reading_starts(0.6, d - 0.6, items)
    blocks, was = beat_mark(T), None
    U, BASE, TALL = 60, 850, 520
    form = variety.pick(c, "k-column")
    for i, it in enumerate(items):
        big, keep, bars = it["big"], same_chart(items, i), fit_bars(it.get("bars"), 4)
        dl = delta_text(it) if bars else ""
        ls = max(40, min(56, fit_lines(it["l"], 56, 1300)))
        lt = (f'<div class="ey">{E(pr.get("eyebrow", "PERFORMANCE"))}</div><div class="lb" style="font-size: {ls}px">{E(it["l"])}</div>'
              f'<div class="bn" style="font-size: {fit(big + it.get("u", ""), 190, 640)}px"><span id="{p}-n{i}">{E(big)}</span><small>{E(it.get("u", ""))}</small></div>'
              f'<div class="s" style="font-size: {max(28, fit_lines(it.get("s", ""), 34, 660))}px">{E_br(it.get("s", ""))}</div>'
              + (f'<div class="dl{" same" if dl == "동일" else ""}">{E(dl)}</div>' if dl else ""))
        rt = ""
        if bars:
            m = len(bars)
            pitch = min(330, 980 / m)
            side = min(1.8, pitch / (2 * C * U) - .8)
            x0 = 1365 - pitch * (m - 1) / 2
            mx = bar_max(it, bars)
            shares = [max(0.012, min(1, b["v"] / mx)) for b in bars]
            cols, defs, texts = "", "", ""
            for j, b in enumerate(bars):
                cx = x0 + pitch * j
                iso = Iso(cx, BASE - side * U, U)  # the column's front corner stands at (cx, BASE)
                e = .3
                hi = b.get("hi")
                q = [iso.p(0, side, 0), iso.p(side, side, 0), iso.p(side, 0, 0)]
                if form == "drum":
                    m, r = side / 2, side * .56
                    ex, ey, ew = *iso.p(m, m, 0), r * 1.2247 * U
                    defs += f'<clipPath id="{p}-cp{i}{j}"><path d="M{ex - ew - 1:.1f} 0V{ey:.1f}A{ew + 1:.1f} {ew * .5774:.1f} 0 0 0 {ex + ew + 1:.1f} {ey:.1f}V0z" /></clipPath>'
                    cols += (iso.cyl(m, m, -.3, r + .38, .3, "#e4ebf3", "#ffffff", gid=f"{p}cb{i}{j}") + iso.ring(m, m, 0, r, darken(pal[1], .5) if hi else "#8793a5")
                             + f'<g clip-path="url(#{p}-cp{i}{j})"><g id="{p}-f{i}-{j}">{iso.cyl(m, m, -1, r, TALL / U + 1, pal[1] if hi else GREY, gid=f"{p}cc{i}{j}")}</g></g>')
                body_ = iso.box(0, 0, -1, side, side, TALL / U + 1, pal[1] if hi else GREY) if form != "drum" else ""
                if form == "slices":  # a pile of plates
                    body_ += "".join(f'<polyline points="{iso.pts((0, side, z / 10), (side, side, z / 10), (side, 0, z / 10))}" fill="none" stroke="#ffffff" stroke-width="5" opacity="0.6" />' for z in range(int(TALL / U * 10) - 7, 0, -7))
                if form != "drum":
                    defs += (f'<clipPath id="{p}-cp{i}{j}"><path d="M{q[0][0] - 2:.1f} 0V{q[0][1]:.1f}L{q[1][0]:.1f} {q[1][1]:.1f}L{q[2][0] + 2:.1f} {q[2][1]:.1f}V0z" /></clipPath>')
                    cols += (iso.box(-e, -e, -.3, side + 2 * e, side + 2 * e, .3, "#e4ebf3", "#ffffff") + iso.poly(darken(pal[1], .5) if hi else "#8793a5", (0, 0, 0), (side, 0, 0), (side, side, 0), (0, side, 0))
                             + f'<g clip-path="url(#{p}-cp{i}{j})"><g id="{p}-f{i}-{j}">{body_}</g></g>')
                w = pitch - 16
                texts += (f'<div class="cv{" hi" if hi else ""}" id="{p}-v{i}-{j}" style="left: {cx - w / 2:.0f}px; width: {w:.0f}px; top: {BASE - side * U - TALL - 62:.0f}px; font-size: {min(46 if hi else 40, fit(str(b.get("t", "")), 46, w))}px">{E(b.get("t", ""))}</div>'
                          f'<div class="cn{" hi" if hi else ""}" style="left: {cx - w / 2:.0f}px; width: {w:.0f}px; top: {BASE + 34}px">{even_wrap(b["l"], 28, w)}</div>')
                yy = TALL * (1 - shares[j])
                t0 = was[j] * -TALL + TALL if keep and was else TALL
                at = T[i] + 0.05 if keep and was else bar_at(T[i] + 0.7, j, bars)
                how = 'duration: 1.1, ease: "expo.inOut"' if keep and was else 'duration: 1.3, ease: "expo.out"'
                js.append(f'    tl.fromTo(["#{p}-f{i}-{j}", "#{p}-v{i}-{j}"], {{ y: {t0:.1f} }}, {{ y: {yy:.1f}, {how} }}, {at:.2f});')
                beat = at + 1.9  # a result that stays up: its value nods now and then, so the hold is not a frozen frame
                while hi and beat + 0.6 < (T[i + 1] if i + 1 < k else d) - 0.5:
                    js.append(f'    tl.to("#{p}-v{i}-{j}", {{ scale: 1.14, duration: 0.3, ease: "sine.inOut", yoyo: true, repeat: 1 }}, {beat:.2f});')
                    beat += 2.4
            was = shares
            rt = f'<svg class="stg" viewBox="0 0 1920 1080" data-layout-ignore data-layout-allow-overflow><defs>{defs}</defs>{cols}</svg>{texts}'
        else:  # a word instead of a measurement: its pictogram as the cube
            was = None
            iso = Iso(1370, 390, 74)
            ic = it.get("icon") or c.get("hero") or "spark"
            rt = (f'<svg class="stg" viewBox="0 0 1920 1080" data-layout-ignore data-layout-allow-overflow>{iso.box(-1, -1, -.4, 6, 6, .4, "#e4ebf3", "#ffffff")}{iso.shadow(.4, .4, 3.2, 3.2)}'
                  f'<g id="{p}-bi{i}">{cube(iso, .4, .4, .1, 3.2, pal, ic, ic, f"{p}b{i}")}</g></svg>')
            js.append(f'    tl.fromTo("#{p}-bi{i}", {{ y: -420 }}, {{ y: 0, duration: 0.8, ease: "bounce.out" }}, {T[i] + 0.1:.2f});')
            js.append(f'    tl.to("#{p}-bi{i}", {{ y: -22, duration: 1.2, ease: "sine.inOut", yoyo: true, repeat: {max(1, int(((T[i + 1] if i + 1 < k else d) - T[i] - 1.2) / 1.2))} }}, {T[i] + 1.1:.2f});')
        blocks += f'<div class="blk" id="{p}-k{i}"><div class="lt" id="{p}-l{i}">{lt}</div><div class="rt" id="{p}-r{i}" style="position: absolute; inset: 0">{rt}</div></div>'
        js += item_swap(p, i, T, keep and bool(bars))
        js.append(count(f"{p}-n{i}", big, T[i]))
    src = c.get("source", "")
    body = ground(p, pal, c) + blocks + (source_line(p, c) if src else "")
    js.append(up(f"#{p}-src", 0.9, dist=16) if src else "")
    return kscene(p, pal, css, body, js, c=c)


# ------------------------------------------------------------------------------------------------------------------ kf
def kf(c, pal, d):
    p = "kf"
    a = acc(pal)
    figs = row_figures(c)
    steps = c["process"]["steps"]
    k = len(figs) or min(6, len(steps))
    X, Y, W, H, gap = 120, 290, 1670, 650, 50
    boxes = fig_boxes(k, X, Y, W, H, gap)
    big = c["features"].get("big") or {}
    side = len(figs) == 1 and bool(big.get("l"))
    note = ""
    if figs and k < 4:  # a board as wide as its figure needs
        ws, hs = [], []
        for f, (_, _, w, h) in zip(figs, boxes):
            top = min(w, 1000) if side else w
            nw = (h - 108) * f["w"] / f["h"] + 56
            ws.append(min(top, max(430, nw)))
            hs.append(h if nw <= top else max(420, (top - 56) * f["h"] / f["w"] + 108))
        nw = 560 if side else 0
        x = X + (W - (sum(ws) + gap * (k - 1) + (nw + 80 if side else 0))) / 2
        for i in range(k):
            boxes[i] = (x, Y + (H - hs[i]) / 2, ws[i], hs[i])
            x += ws[i] + gap
        if side:
            ls = wrap_fit(big["l"], 80, nw, 2)
            note = (f'<div id="{p}-nt" style="position: absolute; left: {x + 40:.0f}px; top: {Y}px; width: {nw}px; height: {H}px; display: flex; flex-direction: column; justify-content: center">'
                    f'<i style="display: block; width: 72px; height: 12px; border-radius: 4px; background: {pal[1]}; margin-bottom: 26px"></i><div class="h" style="font-size: {ls}px">{even_wrap(big["l"], ls, nw)}</div>'
                    f'<div class="sub" style="margin-top: 20px; font-size: {max(28, fit(big.get("s", ""), 36, nw))}px">{E(big.get("s", ""))}</div></div>')
    icons = process_icons(c, steps)
    cells = ""
    for i, (x, y, w, h) in enumerate(boxes):
        if figs:
            inner = f'<div class="im"><img src="assets/fig/{E(figs[i]["file"])}" alt="명세서 도면 {i + 1}" /></div><div class="cp">{fig_cap(figs[i], i, w - 52, 28, " · ")}</div>'
        else:
            u = min(w / 2, h - 100) / 7.4
            iso = Iso(w / 2, (h - 80) / 2 - 1.75 * u + 6, u)
            art = iso.box(0, 0, -.6, 4, 4, .6, pal[1]) + iso.mark(icons[i], 2, 2, 0, 3.0, "#ffffff", darken(pal[1], 0.45), "top", 12, f"{p}i{i}")
            inner = f'<svg style="position: absolute; left: 0; top: 0; width: {w:.0f}px; height: {h - 70:.0f}px; overflow: visible" data-layout-ignore><g id="{p}-ar{i}">{art}</g></svg><div class="cp"><b>{i + 1}</b> · {E(steps[i]["n"])}</div>'
        cells += f'<div class="fg cd" id="{p}-c{i}" style="left: {x:.0f}px; top: {y:.0f}px; width: {w:.0f}px; height: {h:.0f}px">{inner}</div>'
    body = ground(p, pal, c) + title(p, "FROM THE SPECIFICATION" if figs else "AT A GLANCE", '명세서 <span class="ac">도면</span>으로 보는 기술' if figs else '공정 <span class="ac">한눈에</span> 보기') + cells + note
    css = f"""
    .fg {{ position: absolute; outline: 4px solid rgba(255, 255, 255, 0); }}
    .fg .im {{ position: absolute; left: 18px; right: 18px; top: 20px; bottom: 66px; overflow: hidden; }}
    .fg img {{ position: absolute; inset: 10px; width: calc(100% - 20px); height: calc(100% - 20px); object-fit: contain; }}
    .fg .cp {{ position: absolute; left: 26px; bottom: 18px; font-size: 28px; font-weight: 600; color: {MUTED}; white-space: nowrap; }}
    .fg .cp b {{ color: {a}; }}"""
    js = [drift(p, d)] + heads(p)
    for i in range(k):  # the boards slide in along the slanted axes, left and right in turn
        s = 1 if i % 2 else -1
        js.append(f'    tl.fromTo("#{p}-c{i}", {{ opacity: 0, x: {s * 104}, y: {60 if s > 0 else -60} }}, {{ opacity: 1, x: 0, y: 0, duration: 0.95, ease: "expo.out" }}, {0.6 + 0.16 * i:.2f});')
        if not figs:
            js.append(f'    tl.fromTo("#{p}-ar{i}", {{ y: -90 }}, {{ y: 0, duration: 0.6, ease: "bounce.out" }}, {0.95 + 0.16 * i:.2f});')
    if note:
        js.append(up(f"#{p}-nt", 1.2))
    if figs:
        js.append(f'    tl.fromTo(".fg .im > img", {{ scale: 0.95 }}, {{ scale: 1, duration: {d - 0.8:.1f}, ease: "power1.out" }}, 0.8);')
    step = (d - 2.8) / k
    for i in range(k):
        t = 2.0 + i * step
        js.append(f'    tl.to("#{p}-c{i}", {{ x: -12, y: -7, outlineColor: "{pal[1]}", duration: 0.4, ease: "power3.out" }}, {t:.2f});')
        if i < k - 1:
            js.append(f'    tl.to("#{p}-c{i}", {{ x: 0, y: 0, outlineColor: "rgba(255, 255, 255, 0)", duration: 0.4, ease: "power2.inOut" }}, {t + step - 0.05:.2f});')
    return kscene(p, pal, css, body, js, c=c)


# ------------------------------------------------------------------------------------------------------------------ k5
def k5(c, pal, d):
    p = "k5"
    a = acc(pal)
    f = c["features"]
    tiles = f["tiles"][:6]
    art = tile_art(c, tiles)
    m = len(tiles)
    rows = (m + 1) // 2
    rh = min(260, 660 / max(1, rows))
    y0 = 290 + (660 - rh * rows) / 2
    svg, cells = "", ""
    cols, form = [pal[1], pal[2], pal[1]], variety.pick(c, "k-tile")
    js = [drift(p, d)] + heads(p)
    for i, t in enumerate(tiles):
        col, row = i % 2, i // 2
        x, y = 110 + 860 * col, y0 + rh * row
        u = min(44, (rh - 26) / (6.3 if form == "cube" else 4.8))
        cx, cy = x + 145, y + rh / 2
        iso = Iso(cx, cy - 2 * u + (.85 if form == "cube" else .1) * u, u)
        cc = cols[row % 3]
        sign = art[i] if i < len(art) else "check"
        if form == "disc":
            foot = iso.ring(2.4, 2.1, -.9, 2.3, INK, ' opacity="0.10"') + iso.cyl(2, 2, -.55, 2.3, .55, "#eef2f7", "#ffffff", gid=f"{p}q{i}")
            top = iso.cyl(2, 2, 0, 1.9, .35, cc, gid=f"{p}w{i}") + iso.mark(sign, 2, 2, .35, 2.5, "#ffffff", darken(cc, 0.45), "top", 11, f"{p}i{i}")
        else:
            foot = iso.poly(INK, (.5, 4.3, -.8), (4.6, 4.3, -.8), (4.6, .4, -.8), (.5, .4, -.8), extra=' opacity="0.10"') + iso.box(0, 0, -.55, 4, 4, .55, "#ffffff", "#ffffff")
            top = (cube(iso, .65, .65, 0, 2.7, (cc, cc, cc), sign, sign, f"{p}i{i}") if form == "cube"
                   else iso.box(.35, .35, 0, 3.3, 3.3, .35, cc) + iso.mark(sign, 2, 2, .35, 2.7, "#ffffff", darken(cc, 0.45), "top", 11, f"{p}i{i}"))
        svg += f'<g id="{p}-a{i}">{foot}<g id="{p}-k{i}">{top}</g></g>'
        cells += (f'<div class="ft" id="{p}-t{i}" style="left: {x + 325}px; top: {y:.0f}px; height: {rh:.0f}px"><small>{E(t["l"])}</small>'
                  f'<b style="font-size: {fit(t["v"], 58, 510)}px">{E(t["v"])}</b>' + (f'<span style="font-size: {fit(t["s"], 30, 510)}px">{E(t["s"])}</span>' if t.get("s") else "") + '</div>')
        s = 0.8 + 0.32 * i
        js.append(f'    tl.fromTo("#{p}-a{i}", {{ opacity: 0, y: 70 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }}, {s:.2f});')
        js.append(f'    tl.fromTo("#{p}-k{i}", {{ opacity: 0, y: -170 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "bounce.out" }}, {s + 0.2:.2f});')
        js.append(f'    tl.fromTo("#{p}-t{i}", {{ opacity: 0, x: 60 }}, {{ opacity: 1, x: 0, duration: 0.7, ease: "expo.out" }}, {s + 0.25:.2f});')
    body = ground(p, pal, c) + title(p, "HIGHLIGHTS", grad_text(f.get("title", "핵심 |특장점"), "ac")) + stage(p, svg) + cells
    css = f"""
    .ft {{ position: absolute; width: 515px; display: flex; flex-direction: column; justify-content: center; }}
    .ft small {{ display: block; font-size: 30px; font-weight: 700; color: {MUTED}; white-space: nowrap; }}
    .ft b {{ display: block; margin-top: 2px; font-weight: 800; letter-spacing: -0.035em; color: {a}; white-space: nowrap; line-height: 1.2; }}
    .ft span {{ display: block; color: {MUTED}; white-space: nowrap; margin-top: 4px; }}"""
    st = 0.8 + 0.32 * m + 0.6
    js += spotlight(f"#{p}-k{{i}}", tiles, st, d - 0.6, "y: -24", "y: 0")
    return kscene(p, pal, css, body, js, c=c)


# ------------------------------------------------------------------------------------------------------------------ k6
def k6(c, pal, d):
    p = "k6"
    a = acc(pal)
    apps = c["apps"][:5]
    k = len(apps)
    pitch = 1700 / k
    u = min(46, pitch * .74 / (2 * C * 4.4))
    cx = [110 + pitch * (i + .5) for i in range(k)]
    cy = [500 - (26 if i % 2 else -10) for i in range(k)]
    svg, cards = "", ""
    js = [drift(p, d)] + heads(p)
    for i in range(k - 1):
        svg += (f'<path id="{p}-br{i}" d="M{cx[i]:.0f} {cy[i] + 10:.0f}L{cx[i + 1]:.0f} {cy[i + 1] + 10:.0f}" pathLength="1" stroke="#ffffff" stroke-width="22" />'
                f'<path class="{p}-ds" d="M{cx[i]:.0f} {cy[i] + 10:.0f}L{cx[i + 1]:.0f} {cy[i + 1] + 10:.0f}" stroke="{tint(pal[1], 0.4)}" stroke-width="5" stroke-dasharray="14 18" stroke-linecap="round" opacity="0" />')
    w = pitch - 26
    isle, things, used = variety.pick(c, "k-isle"), variety.pick(c, "k-uses") == "things", set()
    subject = subject_of(c)
    for i, ap in enumerate(apps):
        iso = Iso(cx[i], cy[i] - 2.2 * u, u)
        top = tint(pal[1], .82) if not ap.get("claim") else "#ffffff"
        kind = THING.get(ap["icon"]) if things else None
        kind = None if kind in used else kind  # the second of a kind is the cube with its pictogram
        used.add(kind)
        hue = (pal[0], pal[1] if i % 2 == 0 else pal[2], pal[2])
        if kind:
            k_ = min(1.25, 3.3 / HIGH[kind])
            thing = prop(inner(iso, 2.2 - 1.3 * k_, 2.2 - 1.3 * k_, 0, k_), kind, 0, 0, 0, f"{p}c{i}", hue, subject)
        else:
            thing = iso.shadow(1, 1, 2.4, 2.4) + cube(iso, 1, 1, 0, 2.4, hue, ap["icon"], ap["icon"], f"{p}c{i}")
        if isle == "round":
            foot = (iso.ring(2.7, 2.3, -1.5, 2.6, INK, ' opacity="0.10"') + iso.cyl(2.2, 2.2, -.9, 2.75, .6, tint(pal[1], .3), gid=f"{p}y{i}") + iso.cyl(2.2, 2.2, -.3, 2.75, .3, "#e6edf5", top, gid=f"{p}x{i}"))
        else:
            foot = (iso.poly(INK, (.7, 4.9, -1.5), (5.1, 4.9, -1.5), (5.1, .5, -1.5), (.7, .5, -1.5), extra=' opacity="0.10"')
                    + iso.box(0, 0, -.9, 4.4, 4.4, .6, tint(pal[1], .3), edge=False) + iso.box(0, 0, -.3, 4.4, 4.4, .3, "#e6edf5", top))
        svg += f'<g id="{p}-is{i}">{foot}<g id="{p}-cb{i}">{thing}</g></g>'
        lines = ap["s"].split("<br />")
        ps = min(fit(x, 31, w - 40) for x in lines)
        cards += (f'<div class="uc cd" id="{p}-c{i}" style="left: {cx[i] - w / 2:.0f}px; width: {w - 8:.0f}px"><h4 style="font-size: {fit(ap["n"], 42, w - 44)}px">{E(ap["n"])}</h4>'
                  f'<p style="font-size: {ps}px">{E_br(ap["s"])}</p>' + ('<em>특허 청구항</em>' if ap.get("claim") else "") + '</div>')
        t = 0.7 + 0.3 * i
        js.append(f'    tl.fromTo("#{p}-is{i}", {{ opacity: 0, y: 160 }}, {{ opacity: 1, y: 0, duration: 0.8, ease: "expo.out" }}, {t:.2f});')
        js.append(f'    tl.fromTo("#{p}-cb{i}", {{ opacity: 0, y: -260 }}, {{ opacity: 1, y: 0, duration: 0.65, ease: "bounce.out" }}, {t + 0.3:.2f});')
        js.append(f'    tl.fromTo("#{p}-c{i}", {{ opacity: 0, y: 60 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }}, {t + 0.4:.2f});')
        if i:
            js.append(f'    tl.fromTo("#{p}-br{i - 1}", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.45, ease: "power2.out" }}, {t + 0.2:.2f});')
    if k > 1:
        js.append(f'    tl.to(".{p}-ds", {{ opacity: 1, duration: 0.3 }}, {0.7 + 0.3 * k + 0.4:.2f});')
        js.append(f'    tl.fromTo(".{p}-ds", {{ strokeDashoffset: 0 }}, {{ strokeDashoffset: {-32 * int(d * 1.4)}, duration: {d:.2f}, ease: "none" }}, 0);')
    body = ground(p, pal, c) + title(p, "활용 분야", '기술이전 시 <span class="ac">활용분야</span>') + stage(p, svg) + cards
    css = f"""
    .uc {{ position: absolute; top: 706px; height: 226px; padding: 26px 16px; text-align: center; outline: 4px solid rgba(255, 255, 255, 0); }}
    .uc h4 {{ font-weight: 800; letter-spacing: -0.03em; color: {INK}; white-space: nowrap; line-height: 1.2; }}
    .uc p {{ margin-top: 8px; color: {MUTED}; line-height: 1.35; }}
    .uc em {{ position: absolute; left: 0; right: 0; bottom: 16px; font-style: normal; font-size: 28px; font-weight: 700; color: {a}; }}"""
    st = 0.7 + 0.3 * k + 0.85
    js += spotlight(f"#{p}-c{{i}}", apps, st, d - 0.6, f'y: -10, outlineColor: "{pal[1]}"', 'y: 0, outlineColor: "rgba(255, 255, 255, 0)"')
    js += spotlight(f"#{p}-cb{{i}}", apps, st, d - 0.6, f'y: {-16 if things else -34}', "y: 0")
    return kscene(p, pal, css, body, js, c=c)


# ------------------------------------------------------------------------------------------------------------------ k7
def k7(c, pal, d):
    p = "k7"
    iso = Iso(1450, 350, 41)
    svg, js, _ = world(p, c, pal, iso, d, False)
    chips = [(contact_label(c), contact(c)), (c.get("patlabel", "등록특허"), c["regno"])]
    ch = "".join(f'<div class="pc cd" id="{p}-c{i}"><span>{E(k)}</span><b style="font-size: {fit(str(v), 42, 330)}px">{E(v)}</b></div>' for i, (k, v) in enumerate(chips))
    hl = holder_line(c)
    name = plain(c["name"])
    ss = max(34, min(46, fit_lines(c["sub"], 46, 1560)))
    body = ground(p, pal, c) + stage(p, svg) + f"""
      <div style="position: absolute; left: 110px; top: 60px; width: 840px; height: 900px; display: flex; flex-direction: column; justify-content: center; align-items: flex-start">
        <div class="ey" id="{p}-e">{E(c["institute"])}</div>
        <div class="h ac" id="{p}-t" style="margin-top: 22px; font-size: {fit(name, 104, 820)}px; white-space: nowrap">{name}</div>
        <div class="h" id="{p}-s" style="margin-top: 10px; font-size: {ss}px">{E(c["sub"])}</div>
        <div id="{p}-chips" style="display: flex; gap: 34px; margin-top: 40px">{ch}</div>
        {f'<div id="{p}-m" style="margin-top: 36px; font-size: 30px; font-weight: 600; color: {MUTED}">{E(hl)}</div>' if hl else ""}
        <div id="{p}-f" style="margin-top: 16px; font-size: 28px; color: {MUTED}; line-height: 1.45">{E(disclaimer(c))}</div></div>"""
    css = f"""
    .pc {{ width: 384px; padding: 22px 26px; }}
    .pc span {{ display: block; font-size: 28px; color: {MUTED}; }}
    .pc b {{ display: block; font-weight: 800; letter-spacing: -0.03em; margin-top: 4px; color: {INK}; white-space: nowrap; }}"""
    js = [drift(p, d), cam(p, d, 1.1, 1.0, "1450 580")] + js
    js += [up(f"#{p}-e", 0.4), up(f"#{p}-t", 0.5), up(f"#{p}-s", 0.8), up(f"#{p}-chips .pc", 1.2, 0.2, 0.8, 30)]
    js += ([up(f"#{p}-m", 1.8)] if hl else []) + [up(f"#{p}-f", 2.1)] + call_ring(f"#{p}-c0", acc(pal), 3.0, d - 0.9)
    return kscene(p, pal, css, body, js, c=c)


build_def.TEMPLATES.update({
    "K": (1920, 1080, 60.0, K_SLOTS, {"k1-hook": k1, "k2-summary": k2, "k3-process": k3, "k4-proof": k4, "kf-figures": kf, "k5-points": k5, "k6-uses": k6, "k7-end": k7}, "#e9f1f8"),
})


def build(path):
    out = build_def.build("K", path)
    c = clean_steps(json.load(open(path, encoding="utf-8")))
    copy_figures(c, out)
    w, h, total, slots, _, _ = build_def.plan_for("K", c)
    pal = build_def.PALETTES.get(c.get("palette", "blue"), build_def.PALETTES["blue"])
    add_transitions(out, "K", slots, total, w, h, (pal[1], tint(pal[1], 0.72)))
    return out


if __name__ == "__main__":
    import postprocess
    for p in sys.argv[1:]:
        postprocess.run(build(p))
