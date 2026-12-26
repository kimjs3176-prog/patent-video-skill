"""Template J — illustrated story, 16:9, 60 s: flat vector scenes drawn in code (illust.py) with rigged parts — a world
(farm, field, home, brewery, kitchen, lab), the subject of the technology (cow, rice, plant, beer, bowl, flask) and a
person (farmer, researcher) — told with the same content JSON as A–I. The hero icon picks the cast (illust.cast);
content "illust": {"world", "subject", "person"} overrides it. Which side things stand on, how the steps, the figures and the strengths
are put up, and the order of the middle scenes differ from patent to patent (variety.py).

j1 hook     the world, the subject and a person waving in, the title on a card
j2 summary  the subject close up, the spec chips on callouts tied to it
j3 process  step boards along a road (a conveyor indoors), the material travelling board to board on a hop
j4 proof    a person points at a board: the number counts up, the bars grow, a check pops (anatomy: figure + parts)
jf figures  the specification's figures pinned up (step pictograms without figures)
j5 points   the subject in the middle, the strengths popping out on either side
j6 uses     the uses as pins dropped across the world
j7 end      the name, contact and holder on a card, the person waving goodbye

Usage: python -I tools/build_j.py data/content/<order>-<appno>.json [...]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_def  # noqa: E402
import illust  # noqa: E402
import variety  # noqa: E402
from build import beat_mark, step_mark, reading_starts, contact, contact_label, disclaimer, even_wrap, holder_line, E, E_br, fit, fit_lines, wrap_fit  # noqa: E402
from build_def import count, darken, grad_text, plain, scene, tint, up  # noqa: E402
from figtext import fig_cap  # noqa: E402
from icons import icon  # noqa: E402
from visuals import ROOT, _dims, draw, tile_art, ITEM_CSS, call_ring, spotlight, bar_gap, bar_grow, item_swap, same_chart, bar_max, delta_text, fit_bars, fig_markers, bar_at, add_transitions, copy_figures, fig_boxes, row_figures, process_icons, chip_icons, clean_steps  # noqa: E402

INK = "#2b2320"
MUTED = "#6e6157"
J_SLOTS = [("j1", "j1-hook", 0.0, 8.0), ("j2", "j2-summary", 7.5, 6.5), ("j3", "j3-process", 13.5, 9.0),
           ("j4", "j4-proof", 22.0, 11.8), ("jf", "jf-figures", 33.3, 6.8), ("j5", "j5-points", 39.6, 6.3),
           ("j6", "j6-uses", 45.4, 6.3), ("j7", "j7-end", 51.2, 8.8)]  # the end card (about 35 words) needs 8.3 s to be read
# the subject's height on the stage in j1 (px); other scenes scale from it
SPK = ((-160, 20), (170, -10), (60, -70))  # sparkles around the subject's top in j1
HERO_H = {"cow": 400, "dairy": 400, "pig": 370, "chicken": 430, "duck": 390, "goat": 460, "horse": 520, "dog": 440, "cat": 430, "bee": 470, "silkworm": 280, "rice": 430, "wheat": 440, "plant": 450, "tree": 500, "fruit": 500, "drone": 470, "tractor": 390, "beer": 450, "bowl": 300, "tteok": 360, "flask": 380, "mushroom": 340, "fish": 400, "box": 380,
          "kimchi": 400, "jar": 410, "tea": 330, "juice": 450, "bread": 330, "strawberry": 380, "tomato": 500, "pepper": 480, "cabbage": 340,
          "larva": 280, "boar": 370, "citrus": 500, "pear": 500, "peach": 500, "persimmon": 500, "plum": 500, "grape": 460, "melon": 340, "watermelon": 340, "ginseng": 440, "potato": 420, "trap": 480, "meter": 430, "tunnel": 390, "snowtunnel": 370, "cream": 430, "pills": 430, "sack": 430, "machine": 410, "dna": 460, "petri": 420, "sprayer": 440, "truck": 370, "flower": 480, "meat": 350, "sausage": 350, "turbine": 530}


def acc(pal):
    return darken(pal[1], 0.32)


def j_css(pal):
    a = acc(pal)
    return f"""    .stg {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; overflow: visible; }}
    .cd {{ background: linear-gradient(180deg, #ffffff, #fffaf2); border-radius: 30px;
      box-shadow: inset 0 2px 0 rgba(255, 255, 255, 0.95), 0 9px 0 {tint(pal[1], 0.5)}, 0 12px 10px rgba(60, 40, 20, 0.10), 0 30px 60px rgba(60, 40, 20, 0.20); }}
    .h {{ font-weight: 800; letter-spacing: -0.035em; line-height: 1.16; color: {INK}; }}
    .ac {{ color: {a}; }}
    .ey {{ display: inline-block; padding: 8px 22px; border-radius: 999px; background: {a}; color: #fff; font-size: 28px; font-weight: 700; letter-spacing: 0.01em; }}
    .sub {{ font-size: 34px; font-weight: 500; color: {MUTED}; line-height: 1.5; letter-spacing: -0.02em; }}
    .tw {{ position: absolute; left: 0; right: 0; top: 116px; text-align: center; }}
    .tc {{ position: relative; display: inline-block; padding: 38px 56px 26px; max-width: 1640px; }}
    .tc .ey {{ position: absolute; left: 50%; top: -26px; transform: translateX(-50%); white-space: nowrap; border: 4px solid #fff; }}"""  # the label is a tab on the card's top edge: a lower card hides less of the drawing


def title(p, eyebrow, html, size=60, note=""):
    nt = f'<div class="sub" style="margin-top: 8px; font-size: {max(28, fit(note, 30, 1500))}px">{E(note)}</div>' if note else ""
    return f'<div class="tw"><div class="tc cd" id="{p}-tc"><div class="ey">{E(eyebrow)}</div><div class="h" style="font-size: {size}px">{html}</div>{nt}</div></div>'


def stage(p, inner, over=""):
    return (f'<svg class="stg" viewBox="0 0 1920 1080" data-layout-ignore data-layout-allow-overflow>'
            f'<g id="{p}-cam">{inner}</g>{over}{illust.FG.get(p, "")}</svg>')


def mirrored(svg, x):
    """The person at x, turned to the other side."""
    return f'<g transform="translate({2 * x} 0) scale(-1 1)">{svg}</g>'


def cam(p, d, s0=1.0, s1=1.04, origin="960 900"):
    return f'    tl.fromTo("#{p}-cam", {{ scale: {s0}, svgOrigin: "{origin}" }}, {{ scale: {s1}, svgOrigin: "{origin}", duration: {d:.2f}, ease: "none" }}, 0);'


def haze_svg(alpha):
    """A wash inside the stage, over the world but under the props drawn after it."""
    return f'<rect width="1920" height="{illust.FLOOR}" fill="#fbf6ec" opacity="{alpha}"/>'


def glow(p, x, y, r):
    """Soft light on the wall behind the subject, so it stands out from a busy room."""
    return (f'<radialGradient id="{p}-gl"><stop offset="0" stop-color="#fffdf2" stop-opacity="0.85"/><stop offset="0.55" stop-color="#fffdf2" stop-opacity="0.4"/>'
            f'<stop offset="1" stop-color="#fffdf2" stop-opacity="0"/></radialGradient><circle cx="{x}" cy="{y:.0f}" r="{r:.0f}" fill="url(#{p}-gl)"/>')


def haze(alpha=0.5):
    return f'<div class="wash" style="position: absolute; inset: 0; background: rgba(255, 250, 240, {alpha})" data-layout-ignore></div>'


def jscene(sid, pal, css, body, js, enter=True, c=None):
    if c and '<span class="ac">' in body.split('class="tc cd"')[-1].split("</div></div>")[0] and 'class="tc cd"' in body:  # the title's key words
        more, line = variety.underline(c, f"#{sid}-tc .ac", 1.1, tint(pal[1], 0.4 if variety.pick(c, "underline") == "line" else 0.7))
        css, js = css + more, [*js, line]
    return scene(sid, 1920, 1080, j_css(pal) + css, body, "\n".join(x for x in js if x), "", enter)


# ------------------------------------------------------------------------------------------------------------------ j1
def j1(c, pal, d):
    p = "j1"
    W, S, P = illust.cast(c)
    wsvg, amb = illust.world(W, p, illust.seed(c))
    long = S in ("cow", "dairy", "horse")
    H = illust.fit_height(S, HERO_H[S], 690 if long else 600)
    sx, px = (1500, 1040) if long else (1480, 1080)
    left = variety.pick(c, "j-side") == "left"  # the world at the left, the card at the right
    if left:
        sx, px = 1920 - sx, 1920 - px
    ssvg, srig, so = illust.subject(S, p, pal, sx, 900, H)
    psvg, act = illust.person(P, p, pal, px, 916, 520, illust.seed(c) % 2)
    ts = max(56, wrap_fit(c["sub"], 92, 712, 2))
    chips = (f'<span class="ch">{E(c.get("patlabel", "등록특허"))} {E(c["regno"])}</span>'
             f'<span class="ch nm">{plain(c["name"])}</span>')
    spk = "".join(illust.sparkle(f"{p}-sp{q}", sx + dx, 900 - H + dy, 1.0) for q, (dx, dy) in enumerate(SPK))
    body = stage(p, wsvg + (mirrored(psvg, px) if left else psvg) + ssvg, spk) + f"""
      <div class="cd" id="{p}-card" style="position: absolute; left: {980 if left else 120}px; top: 150px; width: 820px; padding: 48px 54px 54px">
        <div class="ey" id="{p}-e">{E(c["institute"])}</div>
        <div class="h" id="{p}-t" style="margin-top: 24px; font-size: {ts}px; word-break: keep-all">{even_wrap(c["sub"], ts, 712)}</div>
        <div class="sub" id="{p}-b" style="margin-top: 22px; font-size: 38px">{plain(c["headline"])}</div>
        <div id="{p}-chips" style="display: flex; flex-wrap: wrap; gap: 14px; margin-top: 30px">{chips}</div></div>"""
    css = f"""
    .ch {{ font-size: 28px; font-weight: 700; padding: 10px 24px; border-radius: 999px; background: {tint(pal[1], 0.82)}; color: {INK}; white-space: nowrap; }}
    .ch.nm {{ background: {INK}; color: #fff; font-family: Outfit, Pretendard; letter-spacing: 0.02em; }}"""
    js = [cam(p, d, 1.06, 1.0)] + amb(0, d)
    js += [illust.pop(f"#{p}-sub", so, 0.5, 0.8, "back.out(1.5)", 0.4)] + srig(1.3, d - 1.3)
    js += [illust.pop(f"#{p}-per", act.origin, 0.9, 0.7, "back.out(1.6)", 0.4)] + act.idle(1.6, d - 1.6) + act.wave(2.0, 3)
    js += ['    tl.fromTo("#j1-t", { opacity: 0.35, y: 18 }, { opacity: 1, y: 0, duration: 1.0, ease: "expo.out" }, 0);',
           up(f"#{p}-e", 0.3), up(f"#{p}-b", 1.0), up(f"#{p}-chips .ch", 1.5, 0.15)]
    # a beat after the wave: the subject shows off (sparkles, a squash) and the name chip nods
    for q, (dx, dy) in enumerate(SPK):
        js += illust.twinkle(f"{p}-sp{q}", sx + dx, 900 - H + dy, 4.4 + 0.25 * q)
    js.append(f'    tl.to("#{p}-sub", {{ scaleY: 0.94, scaleX: 1.04, svgOrigin: "{so}", duration: 0.18, ease: "power1.out", yoyo: true, repeat: 1 }}, 4.3);')
    js.append(f'    tl.to("#{p}-chips .nm", {{ scale: 1.08, duration: 0.3, ease: "sine.inOut", yoyo: true, repeat: 1 }}, 5.6);')
    js += act.hop(6.3)
    return jscene(p, pal, css, body, js, enter=False)


# ------------------------------------------------------------------------------------------------------------------ j2
def j2(c, pal, d):
    p = "j2"
    W, S, _ = illust.cast(c)
    wsvg, amb = illust.world(W, p, illust.seed(c))
    H = illust.fit_height(S, min(HERO_H[S] * 1.15, 490 if S in illust.ANIMALS else 999), 690)  # an ear or a horn stays under the title
    sx = 600 if S not in ("cow", "dairy", "horse", "tractor") else 580
    left = variety.pick(c, "j-side") == "left"  # the other way round than in the first scene: the eye does not stay on one side
    way, bx = (1, 1090) if left else (-1, 140)
    sx = sx if left else 1920 - sx
    ssvg, srig, so = illust.subject(S, p, pal, sx, 930, H)
    a = acc(pal)
    chips = c["chips"][:4]
    y0, bh, gap = 400, 118, 22
    lines, bub = "", ""
    fx, fy = illust.focus(S, sx, 930, H)
    ics = chip_icons(chips)
    for i, ch in enumerate(chips):
        y = y0 + i * (bh + gap)
        lines += (f'<g id="{p}-l{i}" opacity="0"><path d="M{fx:.0f} {fy:.0f} C {fx + 200 * way:.0f} {fy:.0f}, {1000 if left else 920} {y + bh / 2:.0f}, {1086 if left else 834} {y + bh / 2:.0f}" '
                  f'stroke="{a}" stroke-width="5" stroke-dasharray="2 14" stroke-linecap="round" fill="none"/></g>')
        vu = ch["v"] + ch.get("u", "")
        bub += (f'<div class="cb cd" id="{p}-b{i}" style="top: {y}px"><div class="ic">{icon(ics[i], 48, a, 6)}</div>'
                f'<div><small>{E(ch["k"])}</small><b style="font-size: {fit(vu, 46, 470)}px">{E(ch["v"])}<em>{E(ch.get("u", ""))}</em></b></div></div>')
    note = c["process"].get("note", "")
    body = stage(p, wsvg + haze_svg(0.12) + glow(p, sx, 930 - H * 0.5, H * 0.95) + lines + ssvg) + title(p, "발명 개요", grad_text(c["headline"], "ac"), 58, note) + bub
    css = f"""
    .cb {{ outline: 5px solid rgba(255, 255, 255, 0); position: absolute; left: {bx}px; width: 690px; height: {bh}px; display: flex; align-items: center; gap: 24px; padding: 0 30px; border-radius: 26px; }}
    .cb .ic {{ flex: none; width: 80px; height: 80px; border-radius: 24px; background: {tint(pal[1], 0.82)}; display: flex; align-items: center; justify-content: center; }}
    .cb small {{ display: block; font-size: 28px; font-weight: 600; color: {MUTED}; white-space: nowrap; }}
    .cb b {{ display: block; font-weight: 800; letter-spacing: -0.03em; color: {INK}; white-space: nowrap; line-height: 1.15; }}
    .cb b em {{ letter-spacing: 0; font-style: normal; font-size: 28px; font-weight: 700; margin-left: 6px; color: {MUTED}; }}"""
    js = [cam(p, d, 1.0, 1.08, so)] + amb(0, d) + [illust.pop(f"#{p}-sub", so, 0.2, 0.7, "back.out(1.5)", 0.7)] + srig(0.8, d - 0.8)
    js += [up(f"#{p}-tc", 0.25, 0, 0.9, 30)]
    for i in range(len(chips)):
        t = 1.0 + i * 0.45
        js.append(f'    tl.fromTo("#{p}-l{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4, ease: "power1.out" }}, {t:.2f});')
        js.append(f'    tl.fromTo("#{p}-b{i}", {{ opacity: 0, scale: 0.6, x: {-80 * way} }}, {{ opacity: 1, scale: 1, x: 0, duration: 0.7, ease: "back.out(1.7)" }}, {t + 0.1:.2f});')
        js.append(f'    tl.fromTo("#{p}-b{i} .ic", {{ rotation: -20, scale: 0.4 }}, {{ rotation: 0, scale: 1, duration: 0.6, ease: "back.out(2.2)" }}, {t + 0.3:.2f});')
    js += spotlight(f"#{p}-b{{i}}", chips, 1.0 + 0.45 * len(chips) + 0.4, d - 0.6, f'scale: 1.04, outlineColor: "{a}"', 'scale: 1, outlineColor: "rgba(255, 255, 255, 0)"')
    return jscene(p, pal, css, body, js, c=c)


# ------------------------------------------------------------------------------------------------------------------ j3
def j3(c, pal, d):
    p = "j3"
    W, S, _ = illust.cast(c)
    wsvg, amb = illust.world(W, p, illust.seed(c))
    a = acc(pal)
    steps = c["process"]["steps"][:6]
    n = len(steps)
    span = 1640 / n
    w = span - 24
    cx = [140 + span * (i + 0.5) for i in range(n)]
    icons = process_icons(c, steps)
    tt = max(28, min(fit(st["n"], 34, w - 40) for st in steps))
    bs = max(30, min(46, fit(max((st["big"] + st.get("u", "") for st in steps), key=len), 46, w - 40)))
    indoor = W in illust.INDOOR or W == "sea"  # on the pier too: a bench, not a dirt road
    ry = 856
    if indoor:
        wood = W in ("home", "kitchen", "brewery", "sea")
        c0, c1, c2 = ("#a8744c", "#d9ab7c", "#8a5a36") if wood else ("#6f8a98", "#a9bfca", "#56707e")
        road = ("".join(f'<rect x="{x}" y="{ry + 20}" width="34" height="{illust.FLOOR - ry - 20}" fill="{c2}"/>' for x in (70, 330, 1556, 1816))
                + f'<rect x="-20" y="{ry + 26}" width="1960" height="18" fill="#3b2a22" opacity="0.14"/><rect x="-20" y="{ry - 32}" width="1960" height="64" fill="{c0}"/>'
                f'<rect x="-20" y="{ry - 32}" width="1960" height="22" fill="{c1}"/><path id="{p}-belt" d="M0 {ry + 12} H1920" stroke="{c1}" stroke-width="7" stroke-dasharray="40 40" stroke-linecap="round" opacity="0.8"/>')
        post = "#a8744c" if wood else "#8fa9b6"
    else:
        road = (f'<path d="M-20 {ry + 4} C 600 {ry - 10}, 1300 {ry + 18}, 1940 {ry}" stroke="#e7cfa4" stroke-width="66" fill="none"/>'
                f'<path id="{p}-belt" d="M-20 {ry + 4} C 600 {ry - 10}, 1300 {ry + 18}, 1940 {ry}" stroke="#fff6e4" stroke-width="6" stroke-dasharray="34 30" fill="none"/>')
        post = "#b98557"
    how = variety.pick(c, "j-steps")  # boards on posts, in a wave, or hung on a rope
    tops = [(300, 322)[i % 2] if how == "wave" else 318 if how == "rope" else 312 for i in range(n)]
    if how == "rope":
        knots = [(x + s * w * .3, 300 + 9 * (1 - ((x + s * w * .3 - 960) / 960) ** 2)) for x in cx for s in (-1, 1)]
        posts = '<path d="M-20 296 Q 960 318 1940 296" stroke="#a8744c" stroke-width="7" fill="none"/>' + "".join(f'<rect x="{x - 7:.0f}" y="{y - 14:.0f}" width="14" height="42" rx="5" fill="#d9ab7c" stroke="#a8744c" stroke-width="2"/>' for x, y in knots)
    else:
        posts = "".join(f'<rect x="{x - 7:.0f}" y="{y + 416}" width="14" height="{ry - 30 - y - 416}" rx="6" fill="{post}"/>' for x, y in zip(cx, tops))
    carrier = c["process"].get("carrier", "")
    lab = ""
    if carrier:
        lw = 30 * len(carrier) * 0.95 + 44
        # under the token, clear of the step cards above it (the token hops when it moves on)
        lab = (f'<rect x="{-lw / 2:.0f}" y="{ry + 44}" width="{lw:.0f}" height="48" rx="24" fill="{INK}"/>'
               f'<text x="0" y="{ry + 78}" text-anchor="middle" font-size="28" font-weight="700" fill="#fff">{E(carrier)}</text>')
    tok = (f'<g id="{p}-tk"><g id="{p}-tkb">{lab}<circle cx="0" cy="{ry - 48}" r="46" fill="{pal[1]}" stroke="#fff" stroke-width="7"/>'
           f'<g transform="translate(-28 {ry - 76})">{icon(c.get("hero", "spark"), 56, "#ffffff", 6)}</g></g></g>')
    # the boards wait, blank and faint, on their posts; each lights up when the material reaches it
    cards = "".join(f'<div class="sw" id="{p}-w{i}" style="left: {x - w / 2:.0f}px; top: {tops[i]}px; width: {w:.0f}px" data-layout-ignore></div>' for i, x in enumerate(cx))
    for i, st in enumerate(steps):
        cards += (f'<div class="sc cd" id="{p}-c{i}" style="left: {cx[i] - w / 2:.0f}px; top: {tops[i]}px; width: {w:.0f}px">'
                  f'<div class="no">STEP {i + 1:02d}</div><div class="ic">{icon(icons[i], 56, a, 5)}</div>'
                  f'<div class="nm" style="font-size: {tt}px">{even_wrap(st["n"], tt, w - 40)}</div>'
                  + (f'<div class="bg" style="font-size: {bs}px">{E(st["big"]) or "&nbsp;"}<small>{E(st.get("u", ""))}</small></div>' if any(x["big"] for x in steps) else "") +
                  f'<div class="ds">{E(st["d"])}</div></div>')
    body = stage(p, wsvg + haze_svg(0.32) + road + posts + tok) + title(p, "기술 핵심", grad_text(c["process"]["title"], "ac"), 60) + cards
    css = f"""
    .sc {{ position: absolute; height: 416px; padding: 28px 18px; text-align: center; border: 4px solid rgba(255, 255, 255, 0); }}
    .sw {{ position: absolute; height: 416px; border-radius: 30px; background: rgba(255, 252, 245, 0.42); border: 3px dashed rgba(255, 255, 255, 0.95); }}
    .sc .no {{ font-family: Outfit, Pretendard; font-size: 28px; font-weight: 800; color: {a}; letter-spacing: 0.06em; }}
    .sc .ic {{ width: 96px; height: 96px; margin: 14px auto 0; border-radius: 50%; background: {tint(pal[1], 0.82)}; display: flex; align-items: center; justify-content: center; }}
    .sc .nm {{ margin-top: 14px; font-weight: 800; letter-spacing: -0.03em; color: {INK}; line-height: 1.2; }}
    .sc .bg {{ margin-top: 8px; font-family: Outfit, Pretendard; font-weight: 800; color: {a}; white-space: nowrap; }}
    .sc .bg small {{ letter-spacing: 0; font-size: 28px; margin-left: 4px; }}
    .sc .ds {{ margin-top: 8px; font-size: 28px; color: {MUTED}; line-height: 1.4; }}"""
    T = [1.0 + i * (d - 2.2) / max(1, n - 1 + 0.4) for i in range(n)]
    js = [cam(p, d, 1.0, 1.02)] + amb(0, d) + [up(f"#{p}-tc", 0.2, 0, 0.9, 30)]
    js.append(f'    tl.fromTo("#{p}-belt", {{ strokeDashoffset: 0 }}, {{ strokeDashoffset: {-80 * int(d * 2)}, duration: {d:.2f}, ease: "none" }}, 0);' if indoor else "")
    js.append(f'    gsap.set("#{p}-tk", {{ x: -120 }});')
    js.append(f'    tl.fromTo("#{p}-tk", {{ x: -120 }}, {{ x: {cx[0]:.0f}, duration: 0.8, ease: "power2.out" }}, {T[0] - 0.8:.2f});')
    for i in range(n):
        t = T[i]
        if i:
            js.append(f'    tl.to("#{p}-tk", {{ x: {cx[i]:.0f}, duration: 0.7, ease: "power2.inOut" }}, {t - 0.7:.2f});')
            js.append(f'    tl.to("#{p}-tkb", {{ y: -56, duration: 0.35, ease: "power1.out", yoyo: true, repeat: 1 }}, {t - 0.7:.2f});')
            js.append(f'    tl.to("#{p}-c{i - 1}", {{ y: 0, borderColor: "rgba(255, 255, 255, 0)", duration: 0.4, ease: "power2.inOut" }}, {t - 0.3:.2f});')
        if how == "rope":  # it swings in on its clips
            js.append(f'    tl.fromTo("#{p}-c{i}", {{ opacity: 0, rotation: {(-7, 6)[i % 2]}, transformOrigin: "50% 0%" }}, {{ opacity: 1, rotation: 0, borderColor: "{a}", duration: 0.9, ease: "back.out(2.6)" }}, {t - 0.15:.2f});')
        else:
            js.append(f'    tl.fromTo("#{p}-c{i}", {{ opacity: 0, scale: 0.7, y: 60 }}, {{ opacity: 1, scale: 1, y: -12, borderColor: "{a}", duration: 0.6, ease: "back.out(1.6)" }}, {t - 0.15:.2f});')
        js.append(f'    tl.to("#{p}-w{i}", {{ opacity: 0, duration: 0.3 }}, {t - 0.05:.2f});')
        js.append(f'    tl.fromTo("#{p}-c{i} .ic", {{ scale: 0.3, rotation: -30 }}, {{ scale: 1, rotation: 0, duration: 0.6, ease: "back.out(2.4)" }}, {t + 0.1:.2f});')
        js.append(f'    tl.to("#{p}-tkb", {{ scaleY: 0.86, svgOrigin: "0 {ry + 4}", duration: 0.12, ease: "power1.out", yoyo: true, repeat: 1 }}, {t:.2f});')
    return step_mark(jscene(p, pal, css, body, js, c=c), T)


# ------------------------------------------------------------------------------------------------------------------ j4
def j4(c, pal, d):
    p = "j4"
    W, S, P = illust.cast(c)
    wsvg, amb = illust.world(W, p, illust.seed(c))
    a = acc(pal)
    left = variety.pick(c, "j-board") == "left"  # the board at the left, the person pointing back at it
    px, py, ph = 1530 if left else 390, 970, 620
    bl = 120 if left else 720
    psvg, act = illust.person(P, p, pal, px, py, ph, illust.seed(c) % 2)
    hx, hy = px, py - ph - 30
    pr = c["proof"]
    css = f"""
    .bd {{ position: absolute; left: {bl}px; top: 150px; width: 1080px; height: 740px; overflow: hidden; }}
    .bd .eyb {{ font-family: Outfit, Pretendard; font-size: 28px; font-weight: 800; color: {a}; letter-spacing: 0.08em; }}
    .blk {{ position: absolute; inset: 0; padding: 36px 60px; display: flex; flex-direction: column; justify-content: center; }}{ITEM_CSS}
    .blk .lb {{ margin-top: 10px; font-size: 56px; font-weight: 800; letter-spacing: -0.035em; color: {INK}; white-space: nowrap; }}
    .blk .dl {{ display: inline-block; margin-left: 20px; padding: 2px 20px; border-radius: 26px; font-family: Outfit, Pretendard; font-size: 36px; font-weight: 800; letter-spacing: 0;
      vertical-align: middle; color: #fff; background: {a}; }}
    .blk .dl.same {{ color: {INK}; background: #efe5d6; }}
    .blk .rw {{ display: flex; align-items: center; gap: 40px; margin-top: 14px; height: 160px; }}
    .blk .bn {{ font-family: Outfit, Pretendard; font-weight: 800; letter-spacing: -0.05em; color: {a}; white-space: nowrap; line-height: 1; }}
    .blk .bn small {{ letter-spacing: 0; font-size: 0.4em; margin-left: 6px; }}
    .blk .s {{ font-size: 32px; color: {MUTED}; line-height: 1.45; }}
    .wd {{ display: flex; align-items: center; gap: 56px; margin-top: 44px; height: 420px; }}
    .big-ic {{ flex: none; width: 360px; height: 360px; border-radius: 50%; background: {tint(pal[1], 0.86)}; display: flex; align-items: center; justify-content: center; }}
    .crow {{ display: grid; grid-template-columns: 1fr auto; align-items: end; gap: 6px 22px; margin: 12px 0; }}
    .crow .nm {{ font-size: 28px; font-weight: 700; color: {INK}; white-space: nowrap; }}
    .crow .bar {{ grid-column: 1 / 3; height: 24px; border-radius: 14px; background: #f0e8dc; position: relative; overflow: hidden; }}
    .crow .bar i {{ position: absolute; left: 0; top: 0; bottom: 0; width: 100%; border-radius: 14px; transform-origin: 0% 50%; transform: scaleX(0); background: #cdbfae; }}
    .crow.hi .bar i {{ background: linear-gradient(90deg, {pal[0]}, {pal[1]}); }}
    .crow.tall {{ margin: 24px 0; gap: 8px 22px; }}
    .crow.tall .nm {{ font-size: 34px; }}
    .crow.tall .bar {{ height: 52px; }}
    .crow .v {{ font-family: Outfit, Pretendard; font-size: 36px; line-height: 1.1; font-weight: 800; text-align: right; color: {INK}; white-space: nowrap; }}
    .crow.tall .v {{ font-size: 46px; }}
    .crow.hi .v {{ color: {a}; }}
    .pl {{ display: flex; align-items: center; gap: 20px; flex: 0 1 112px; border-bottom: 1px solid #ece2d4; }}
    .pl b {{ min-width: 58px; height: 52px; padding: 0 12px; border-radius: 26px; background: {a}; color: #fff; font-size: 28px; text-align: center; line-height: 52px; }}
    .pl b.dot {{ min-width: 18px; width: 18px; height: 18px; padding: 0; margin: 0 20px; }}
    .pl .n {{ font-size: 34px; font-weight: 700; color: {INK}; white-space: nowrap; }}"""
    over = ""
    js = [cam(p, d, 1.0, 1.03)] + amb(0, d)
    js += [illust.pop(f"#{p}-per", act.origin, 0.05, 0.7, "back.out(1.6)", 0.4)] + act.idle(0.9, d - 0.9) + act.point(0.8)
    js.append('    tl.fromTo(".bd", { opacity: 0, scale: 0.85, x: %d }, { opacity: 1, scale: 1, x: 0, duration: 0.8, ease: "back.out(1.4)" }, 0.12);' % (-60 if left else 60))
    if pr.get("kind") == "anatomy":
        wh = _dims(os.path.join(ROOT, "data", "patents", c["appno"], pr["figure"]))
        wide = bool(wh) and wh[0] / wh[1] > 1.7  # a long machine: across the whole board, its parts beneath
        bx, by, bw, bh = (30, 128, 1020, 400) if wide else (30, 130, 520, 560)
        lay = "left: 40px; top: 548px; width: 1000px; height: 168px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 0 26px" if wide else "left: 590px; top: 130px; width: 460px; height: 560px; display: flex; flex-direction: column; justify-content: center"
        fm_html, fm_js = fig_markers(c, pr, p, (bx, by, bw, bh), 1.6, 0.7)
        parts = "".join(f'<div class="pl" id="{p}-p{i}">' + (f'<b>{E(str(q["ref"]))}</b>' if q.get("ref") else '<b class="dot"></b>')
                        + f'<div><div class="n">{E(q["n"])}</div></div></div>' for i, q in enumerate(pr["parts"][:6]))  # names only (CONTENT_SPEC: B·C·F·J)
        board = f"""
      <div class="bd cd">
        <div style="position: absolute; left: 30px; top: 30px"><span class="eyb">{E(pr.get("eyebrow", "ANATOMY"))}</span>
          <div class="h" style="font-size: 48px; margin-top: 4px">{grad_text(pr.get("title", "핵심 |구성"), "ac")}</div></div>
        <img id="{p}-img" src="assets/fig/{E(pr["figure"])}" alt="{E(pr.get("figcap", "도면"))}" style="position: absolute; left: {bx}px; top: {by}px; width: {bw}px; height: {bh}px; object-fit: contain" />{fm_html}
        <div style="position: absolute; {lay}">{parts}</div></div>"""
        over = illust.check(f"{p}-ck0", hx, hy) + "".join(illust.sparkle(f"{p}-sp{k}", hx + dx, hy + dy, 0.8) for k, (dx, dy) in enumerate(((-80, 10), (76, -20), (40, 60))))
        k = len(pr["parts"][:6])
        js += [up(".pl", 1.6, 0.7, 0.7, 24)] + fm_js
        js.append(f'    tl.fromTo(["#{p}-img", "#{p}-fm"], {{ scale: 1 }}, {{ scale: 1.05, duration: {d - 1:.1f}, ease: "none" }}, 0.8);')
        t = min(d - 1.6, 1.6 + 0.7 * k + 0.4)
        js += [illust.pop(f"#{p}-ck0", f"{hx} {hy}", t, 0.6, "back.out(2.2)")] + act.hop(t)
        js += sum((illust.twinkle(f"{p}-sp{q}", hx + dx, hy + dy, t + 0.15 * q) for q, (dx, dy) in enumerate(((-80, 10), (76, -20), (40, 60)))), [])
    else:
        items = pr["items"][:3]
        k = len(items)
        T = reading_starts(0.6, d - 0.6, items[:k])
        blocks = beat_mark(T)
        was = None  # where the bars stand, for a chart that stays on into the next result
        for i, it in enumerate(items):
            big = it["big"]
            keep = same_chart(items, i)
            bars = fit_bars(it.get("bars"), 4)
            rows = ""
            if bars:
                mx = bar_max(it, bars)
                big_rows = len(bars[:4]) <= 2
                dl = delta_text(it)
                shares = [max(0.01, min(1, br["v"] / mx)) for br in bars]
                gj, gap, gjs = bar_gap(f"{p}-g{i}", {}, bars, shares, T[i] + (1.5 if keep else 2.4), (T[i + 1] if i + 1 < k else d) - 0.1, a)  # the badge already says the change
                js += gjs
                rows = "".join(f'<div class="crow{" hi" if br.get("hi") else ""}{" tall" if big_rows else ""}"><div class="nm">{E(br["l"])}</div><div class="v">{E(br.get("t", ""))}</div><div class="bar"><i id="{p}-f{i}-{j}"></i>{gap if j == gj else ""}</div></div>'
                               for j, br in enumerate(bars[:4]))
                js += [bar_grow(f"#{p}-f{i}-{j}", shares[j], was[j] if keep else None, bar_at(T[i] + 0.9, j, bars), T[i] + 0.05, dur=1.3) for j in range(len(bars))]
                was = shares
            if not bars:  # a word instead of a measurement: its pictogram fills the board
                dl = delta_text(it)
                rows = f'<div class="big-ic" id="{p}-bi{i}">{icon(it.get("icon") or c.get("hero") or "spark", 230, a, 4)}</div>'
                js.append(f'    tl.fromTo("#{p}-bi{i}", {{ opacity: 0, scale: 0.5 }}, {{ opacity: 1, scale: 1, duration: 0.7, ease: "back.out(1.7)" }}, {T[i] + 0.8:.2f});')
            dl_html = f'<span class="dl{" same" if dl == "동일" else ""}" id="{p}-d{i}">{E(dl)}</span>' if dl else ""
            if dl:
                js.append(f'    tl.fromTo("#{p}-d{i}", {{ opacity: 0, scale: 0.4 }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: "back.out(2.4)" }}, {T[i] + 1.9:.2f});')
            num = f'<span id="{p}-n{i}">{E(big)}</span><small>{E(it.get("u", ""))}</small>'
            if bars:
                main = (f'<div class="rw"><div class="bn" style="font-size: {fit(big + it.get("u", ""), 160, 480)}px">{num}</div>'
                        f'<div class="s" style="font-size: {max(28, fit_lines(it.get("s", ""), 32, 440))}px">{E_br(it.get("s", ""))}</div></div>')
            else:
                main = (f'<div class="wd">{rows}<div><div class="bn" style="font-size: {fit(big + it.get("u", ""), 150, 540)}px">{num}</div>'
                        f'<div class="s" style="margin-top: 26px; font-size: {max(28, fit_lines(it.get("s", ""), 36, 540))}px">{E_br(it.get("s", ""))}</div></div></div>')
            blocks += f"""
        <div class="blk" id="{p}-k{i}"><div class="lt" id="{p}-l{i}"><span class="eyb" style="display: block">{E(pr.get("eyebrow", "PERFORMANCE"))}</span>
          <div class="lb">{E(it["l"])}{dl_html}</div>
          {main}</div><div class="rt" id="{p}-r{i}" style="margin-top: 20px">{rows if bars else ""}</div></div>"""
            if i > 0:
                js.append(f'    tl.to("#{p}-ck{i - 1}", {{ opacity: 0, duration: 0.3, ease: "power2.in" }}, {T[i] - 0.4:.2f});')
            js += item_swap(p, i, T, keep)
            js.append(count(f"{p}-n{i}", big, T[i]))
            tc = T[i] + min(2.4, (T[i + 1] if i + 1 < k else d) - T[i] - 1.05)  # the pop (0.6 s) ends before the mark leaves (0.4 s ahead of the next)
            over += illust.check(f"{p}-ck{i}", hx, hy)
            over += "".join(illust.sparkle(f"{p}-sp{i}{q}", hx + dx, hy + dy, 0.8) for q, (dx, dy) in enumerate(((-84, 10), (80, -24), (46, 64))))
            js += [illust.pop(f"#{p}-ck{i}", f"{hx} {hy}", tc, 0.6, "back.out(2.2)")] + act.hop(tc)
            js += sum((illust.twinkle(f"{p}-sp{i}{q}", hx + dx, hy + dy, tc + 0.15 * q) for q, (dx, dy) in enumerate(((-84, 10), (80, -24), (46, 64)))), [])
            if i:
                js += act.point(T[i] + 0.1, -70) + act.point(T[i] + 0.6, -82)
        board = f'<div class="bd cd">{blocks}</div>'
    src = c.get("source", "")
    board += (f'<div id="{p}-src" style="position: absolute; left: {bl}px; top: 910px; padding: 4px 18px; border-radius: 14px; background: rgba(255, 253, 248, 0.92); font-size: 28px; color: {MUTED}">{E(src)}</div>' if src else "")
    js.append(up(f"#{p}-src", 0.9, dist=16) if src else "")  # after the board it stands under, not alone in an empty room
    body = stage(p, wsvg + haze_svg(0.18) + (mirrored(psvg, px) if left else psvg), over) + board
    return jscene(p, pal, css, body, js, c=c)


# ------------------------------------------------------------------------------------------------------------------ jf
def jf(c, pal, d):
    p = "jf"
    W, _, _ = illust.cast(c)
    wsvg, amb = illust.world(W, p, illust.seed(c))
    a = acc(pal)
    figs = row_figures(c)
    steps = c["process"]["steps"]
    k = len(figs) or min(6, len(steps))
    boxes = fig_boxes(k, 170, 330, 1580, 570, 44)
    big = c["features"].get("big") or {}
    side = len(figs) == 1 and bool(big.get("l"))
    note = ""
    if figs and k < 4:  # a card as wide as its figure needs, not a wide white board around a square photo
        ws, hs = [], []
        for f, (_, _, w, h) in zip(figs, boxes):
            top = min(w, 960) if side else w
            nw = (h - 108) * f["w"] / f["h"] + 56
            ws.append(min(top, max(420, nw)))
            hs.append(h if nw <= top else max(400, (top - 56) * f["h"] / f["w"] + 108))
        gap, nw = 44, 600 if side else 0
        x = 960 - (sum(ws) + gap * (k - 1) + (nw + 56 if side else 0)) / 2
        for i in range(k):
            boxes[i] = (x, 330 + (570 - hs[i]) / 2, ws[i], hs[i])
            x += ws[i] + gap
        if side:  # one figure: what it shows, beside it
            ls = wrap_fit(big["l"], 84, nw - 96, 2)
            note = (f'<div class="cd nt" id="{p}-nt" style="left: {x + 12:.0f}px; width: {nw}px"><div><i></i><div class="h" style="font-size: {ls}px">{even_wrap(big["l"], ls, nw - 96)}</div>'
                    f'<div class="sub" style="margin-top: 20px; font-size: {max(28, fit(big.get("s", ""), 36, nw - 96))}px">{E(big.get("s", ""))}</div></div></div>')
    icons = process_icons(c, steps)
    how = variety.pick(c, "j-figures")  # pinned to the wall, clipped to a rope, or in wooden frames
    tilt = (-1.6, 1.4, -1.0, 1.8) if how == "pins" else (-.8, .7, -.6, .8) if how == "rope" else (0, 0, 0, 0)
    if how == "rope":
        boxes = [(x, 336 + (0, 14)[i % 2], w, h) for i, (x, y, w, h) in enumerate(boxes)]
    if how == "frames":
        boxes = [(x + 16, y + 10, w - 32, h - 20) for x, y, w, h in boxes]
    cells, wall = "", ""
    if how == "rope":
        wall = '<path d="M-20 306 Q 960 350 1940 306" stroke="#a8744c" stroke-width="7" fill="none"/>'
    elif how == "frames":
        wall = "".join(f'<path d="M{x + w * .25:.0f} {y + 6:.0f}L{x + w / 2:.0f} {y - 44:.0f}L{x + w * .75:.0f} {y + 6:.0f}" stroke="#8a6a4e" stroke-width="4" fill="none"/><circle cx="{x + w / 2:.0f}" cy="{y - 44:.0f}" r="9" fill="{pal[1]}"/>' for x, y, w, h in boxes)
    for i, (x, y, w, h) in enumerate(boxes):
        rot = tilt[i % 4]
        if figs:
            f = figs[i]
            inner = f'<div class="im"><img src="assets/fig/{E(f["file"])}" alt="명세서 도면 {i + 1}" /></div><div class="cp">{fig_cap(f, i, w - 52, 28, " · ")}</div>'
        else:
            inner = (f'<div class="im" style="display: flex; align-items: center; justify-content: center">{icon(icons[i], min(200, w * 0.45, h * 0.5), a, 3)}</div>'
                     f'<div class="cp"><b>{i + 1:02d}</b> · {E(steps[i]["n"])}</div>')
        cells += (f'<div class="fg" id="{p}-c{i}" style="left: {x:.0f}px; top: {y:.0f}px; width: {w:.0f}px; height: {h:.0f}px; transform: rotate({rot}deg)">'
                  f'{inner}' + ('<i class="pin"></i>' if how == "pins" else '<i class="clip" style="left: 22%"></i><i class="clip" style="left: 78%"></i>' if how == "rope" else "") + '</div>')
    body = (stage(p, wsvg) + haze(0.55) + (f'<svg class="stg" id="{p}-hng" viewBox="0 0 1920 1080" data-layout-ignore data-layout-allow-overflow>{wall}</svg>' if wall else "")
            + title(p, "FROM THE SPECIFICATION" if figs else "AT A GLANCE", '명세서 <span class="ac">도면</span>으로 보는 기술' if figs else '공정 <span class="ac">한눈에</span> 보기', 60) + cells + note)
    css = f"""
    .fg {{ position: absolute; background: #fffdf8; border-radius: {6 if how == "frames" else 18}px; box-shadow: {"0 0 0 14px #b98557, 0 0 0 18px #9a6b42, " if how == "frames" else ""}0 20px 50px rgba(60, 40, 20, 0.2); }}
    .fg .clip {{ position: absolute; top: -26px; width: 16px; height: 48px; margin-left: -8px; border-radius: 5px; background: #d9ab7c; border: 2px solid #a8744c; }}
    .nt {{ position: absolute; top: 430px; height: 370px; padding: 0 48px; display: flex; align-items: center; }}
    .nt i {{ display: block; width: 72px; height: 10px; border-radius: 5px; background: {pal[1]}; margin-bottom: 26px; }}
    .fg .im {{ position: absolute; left: 18px; right: 18px; top: 22px; bottom: 66px; border-radius: 12px; background: #fff; overflow: hidden; }}
    .fg img {{ position: absolute; inset: 10px; width: calc(100% - 20px); height: calc(100% - 20px); object-fit: contain; }}
    .fg .cp {{ position: absolute; left: 26px; bottom: 18px; font-size: 28px; font-weight: 600; color: {MUTED}; white-space: nowrap; }}
    .fg .cp b {{ color: {INK}; }}
    .fg .pin {{ position: absolute; left: 50%; top: -14px; width: 30px; height: 30px; margin-left: -15px; border-radius: 50%; background: {pal[1]}; box-shadow: 0 4px 0 {darken(pal[1], 0.35)}; }}"""
    js = [cam(p, d, 1.0, 1.03)] + amb(0, d) + [up(f"#{p}-tc", 0.2, 0, 0.9, 30)]
    for i in range(k):
        js.append(f'    tl.fromTo("#{p}-c{i}", {{ opacity: 0, y: -160, rotation: {(-9, 8, -7, 9)[i % 4] if how != "frames" else 0} }}, {{ opacity: 1, y: 0, rotation: {tilt[i % 4]}, duration: 0.9, ease: "back.out(1.5)" }}, {0.7 + 0.22 * i:.2f});')
    if wall:
        js.append(f'    tl.fromTo("#{p}-hng", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power1.out" }}, {0.3 if how == "rope" else 1.1});')
    if note:
        js.append(f'    tl.fromTo("#{p}-nt", {{ opacity: 0, x: -70, scale: 0.92 }}, {{ opacity: 1, x: 0, scale: 1, duration: 0.7, ease: "back.out(1.5)" }}, 1.3);')
        js.append(f'    tl.fromTo("#{p}-nt i", {{ scaleX: 0, transformOrigin: "0% 50%" }}, {{ scaleX: 1, duration: 0.6, ease: "power3.out" }}, 1.8);')
    js.append(f'    tl.fromTo(".fg .im > *", {{ scale: 0.94 }}, {{ scale: 1, duration: {d - 0.8:.1f}, ease: "power1.out" }}, 0.8);')
    js.append('    tl.fromTo(".fg .ic", { strokeDasharray: 1, strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.2, ease: "power2.inOut", stagger: 0.04 }, 1.0);')
    step = (d - 2.8) / k
    for i in range(k):
        t = 2.0 + i * step
        js.append(f'    tl.to("#{p}-c{i}", {{ scale: 1.04, rotation: 0, duration: 0.45, ease: "back.out(1.6)" }}, {t:.2f});')
        if i < k - 1:
            js.append(f'    tl.to("#{p}-c{i}", {{ scale: 1, rotation: {tilt[i % 4]}, duration: 0.45, ease: "power2.inOut" }}, {t + step - 0.05:.2f});')
    return jscene(p, pal, css, body, js, c=c)


# ------------------------------------------------------------------------------------------------------------------ j5
def j5(c, pal, d):
    p = "j5"
    W, S, _ = illust.cast(c)
    wsvg, amb = illust.world(W, p, illust.seed(c))
    a = acc(pal)
    H = illust.fit_height(S, min(HERO_H[S] * 1.05, 440), 540)
    beside = variety.pick(c, "j-points") == "beside"  # the subject at the left, the strengths in a block next to it
    mx = 400 if beside else 960
    ssvg, srig, so = illust.subject(S, p, pal, mx, 900, H)
    f = c["features"]
    tiles = f["tiles"][:6]
    art = tile_art(c, tiles) if all(fit(t[k] or "", 28, 350) == 28 for t in tiles for k in ("l", "s")) else []
    spk, cells = "", ""
    for i, t in enumerate(tiles):
        col, row = i % 2, i // 2
        x, y = (130 if col == 0 else 1270), 310 + row * 196
        if beside:
            x = 720 if col == 0 else 1270
        cells += (f'<div class="ft cd" id="{p}-t{i}" style="left: {x}px; top: {y}px"><small>{E(t["l"])}</small>'
                  f'<b style="font-size: {fit(t["v"], 54, 350 if art else 460)}px">{E(t["v"])}</b><span>{E(t["s"])}</span>'
                  f'{f"<i>{icon(art[i], 92, a, 5)}</i>" if art else ""}</div>')
        sx, sy = mx + (-200 if col == 0 else 200), 470 + row * 120
        spk += illust.sparkle(f"{p}-sp{i}", sx, sy, 0.9)
    body = stage(p, wsvg + haze_svg(0.15) + glow(p, mx, 900 - H * 0.5, 400) + ssvg, spk) + title(p, "HIGHLIGHTS", grad_text(f.get("title", "핵심 |특장점"), "ac"), 60) + cells
    css = f"""
    .ft {{ outline: 5px solid rgba(255, 255, 255, 0); position: absolute; width: 520px; height: 172px; padding: 20px 30px; border-radius: 26px; }}
    .ft i {{ position: absolute; right: 28px; top: 40px; }}
    .ft small {{ display: block; font-size: 28px; font-weight: 700; color: {MUTED}; white-space: nowrap; }}
    .ft b {{ display: block; margin-top: 2px; font-family: Outfit, Pretendard; font-weight: 800; letter-spacing: -0.035em; color: {a}; white-space: nowrap; line-height: 1.2; }}
    .ft span {{ display: block; font-size: 28px; color: {MUTED}; white-space: nowrap; margin-top: 2px; }}"""
    js = [cam(p, d, 1.0, 1.04, so)] + amb(0, d) + [illust.pop(f"#{p}-sub", so, 0.2, 0.7, "back.out(1.5)", 0.6)] + srig(0.8, d - 0.8)
    js += [up(f"#{p}-tc", 0.2, 0, 0.9, 30)]
    for i in range(len(tiles)):
        t = 0.9 + i * 0.38
        dx = 120 if i % 2 == 0 else -120
        js.append(f'    tl.fromTo("#{p}-t{i}", {{ opacity: 0, scale: 0.5, x: {dx} }}, {{ opacity: 1, scale: 1, x: 0, duration: 0.65, ease: "back.out(1.7)" }}, {t:.2f});')
        if art:
            js.append(draw(f"#{p}-t{i} .ic", t + 0.3))
        col, row = i % 2, i // 2
        js += illust.twinkle(f"{p}-sp{i}", mx + (-200 if col == 0 else 200), 470 + row * 120, t)
    js += spotlight(f"#{p}-t{{i}}", tiles, 0.9 + 0.38 * len(tiles) + 0.5, d - 0.6, f'scale: 1.05, outlineColor: "{a}"', 'scale: 1, outlineColor: "rgba(255, 255, 255, 0)"')
    return jscene(p, pal, css, body, js, c=c)


# ------------------------------------------------------------------------------------------------------------------ j6
def j6(c, pal, d):
    p = "j6"
    W, _, _ = illust.cast(c)
    wsvg, amb = illust.world(W, p, illust.seed(c))
    a = acc(pal)
    apps = c["apps"][:5]
    k = len(apps)
    span = 1640 / k
    w = span - 30
    cx = [140 + span * (i + 0.5) for i in range(k)]
    py = [940 - (i % 2) * 36 for i in range(k)]
    tops = [(296, 326)[i % 2] if variety.pick(c, "j-uses") == "steps" else 312 for i in range(k)]
    route = "M" + " L".join(f"{x:.0f} {y}" for x, y in zip(cx, py))
    over = f'<path id="{p}-rt" d="{route}" pathLength="1" stroke="#fffaf0" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" fill="none" opacity="0.9"/>'
    over += "".join(f'<path id="{p}-ln{i}" d="M{x:.0f} {tops[i] + 378} V{py[i] - 112}" stroke="{a}" stroke-width="4" stroke-dasharray="2 12" stroke-linecap="round" opacity="0"/>' for i, x in enumerate(cx))
    over += "".join(illust.pin(f"{p}-pn{i}", x, py[i], pal[1] if not ap.get("claim") else a) for i, (x, ap) in enumerate(zip(cx, apps)))
    def ps(ap):
        """Size of a card's description: every line of it on one line of the card; two lines sit tighter above the claim mark."""
        lines = ap["s"].split("<br />")
        size = min(fit(x, 31, w - 44) for x in lines)
        return f"{size}px; line-height: 1.3" if ap.get("claim") and len(lines) > 1 else f"{size}px"
    cards = "".join(f'<div class="uc cd" id="{p}-c{i}" style="left: {cx[i] - w / 2:.0f}px; top: {tops[i]}px; width: {w:.0f}px"><div class="ic">{icon(ap["icon"], 64, a, 5)}</div>'
                    f'<h4 style="font-size: {fit(ap["n"], 42, w - 40)}px">{E(ap["n"])}</h4><p style="font-size: {ps(ap)}">{E_br(ap["s"])}</p>' + ('<em>특허 청구항</em>' if ap.get("claim") else "") + '</div>'
                    for i, ap in enumerate(apps))
    body = stage(p, wsvg, over) + haze(0.1) + title(p, "활용 분야", '기술이전 시 <span class="ac">활용분야</span>', 60) + cards
    css = f"""
    .uc {{ outline: 5px solid rgba(255, 255, 255, 0); position: absolute; height: 376px; padding: 32px 20px; text-align: center; }}
    .uc .ic {{ width: 108px; height: 108px; margin: 0 auto; border-radius: 28px; background: {tint(pal[1], 0.82)}; display: flex; align-items: center; justify-content: center; }}
    .uc h4 {{ margin-top: 18px; font-weight: 800; letter-spacing: -0.03em; color: {INK}; white-space: nowrap; }}
    .uc p {{ margin-top: 10px; font-size: 28px; color: {MUTED}; line-height: 1.45; }}
    .uc em {{ position: absolute; left: 0; right: 0; bottom: 20px; font-style: normal; font-size: 28px; font-weight: 700; color: {a}; }}"""
    js = [cam(p, d, 1.0, 1.03)] + amb(0, d) + [up(f"#{p}-tc", 0.2, 0, 0.9, 30)]
    js.append(f'    tl.fromTo("#{p}-rt", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: {0.5 + 0.35 * k:.2f}, ease: "power1.inOut" }}, 0.7);')
    for i in range(k):
        t = 0.8 + i * 0.35
        js.append(f'    tl.fromTo("#{p}-pn{i}", {{ y: -1000, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.7, ease: "bounce.out" }}, {t:.2f});')
        js.append(f'    tl.fromTo("#{p}-ln{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, {t + 0.5:.2f});')
        js.append(f'    tl.fromTo("#{p}-c{i}", {{ opacity: 0, scale: 0.6, y: 80 }}, {{ opacity: 1, scale: 1, y: 0, duration: 0.6, ease: "back.out(1.7)" }}, {t + 0.45:.2f});')
        js.append(f'    tl.fromTo("#{p}-c{i} .ic", {{ scale: 0.3 }}, {{ scale: 1, duration: 0.6, ease: "back.out(2.4)" }}, {t + 0.6:.2f});')
        js.append(f'    tl.fromTo("#{p}-pn{i} .psh", {{ opacity: 0 }}, {{ opacity: 0.15, duration: 0.25 }}, {t + 0.25:.2f});')  # a shadow only once it lands
    js.append(f'    gsap.set("{",".join(f"#{p}-pn{i}" for i in range(k))}", {{ y: -1000, opacity: 0 }});')
    up_at = 0.8 + 0.35 * k + 0.75
    js += spotlight(f"#{p}-c{{i}}", apps, up_at, d - 0.6, f'y: -12, outlineColor: "{a}"', 'y: 0, outlineColor: "rgba(255, 255, 255, 0)"')
    js += spotlight(f"#{p}-pn{{i}}", apps, up_at, d - 0.6, "y: -26", "y: 0")  # its pin on the road hops with it
    return jscene(p, pal, css, body, js, c=c)


# ------------------------------------------------------------------------------------------------------------------ j7
def j7(c, pal, d):
    p = "j7"
    W, S, P = illust.cast(c)
    wsvg, amb = illust.world(W, p, illust.seed(c))
    left = variety.pick(c, "j-side") == "left"
    px, tx = (1684, 236) if left else (236, 1684)  # the subject in the middle of the space beside the card
    psvg, act = illust.person(P, p, pal, px, 986, 600, illust.seed(c) % 2)
    sh = illust.fit_height(S, 290, 390) if S in illust.ANIMALS else {"bowl": 240, "tteok": 250, "meat": 250, "sausage": 250, "mushroom": 260, "box": 270, "fish": 280, "drone": 290, "tractor": 270, "kimchi": 270, "jar": 280, "tea": 230, "bread": 230, "strawberry": 280, "cabbage": 230, "grape": 330, "melon": 230, "watermelon": 230, "ginseng": 300, "potato": 290}.get(S, 360)
    sh = illust.fit_height(S, sh, 440)  # clear of the card
    ssvg, srig, so = illust.subject(S, p, pal, tx, 950 if S == "tteok" else 980, sh)
    chips = [(contact_label(c), contact(c)), (c.get("patlabel", "등록특허"), c["regno"])]
    ch = "".join(f'<div class="pc" id="{p}-c{i}"><span>{E(k)}</span><b>{E(v)}</b></div>' for i, (k, v) in enumerate(chips))
    hl = holder_line(c)
    hold = f'<div id="{p}-m" style="margin-top: 26px; font-size: 30px; font-weight: 600; color: {MUTED}">{E(hl)}</div>' if hl else ""
    name = plain(c["name"])
    # evening light over the room, not over the people in it
    dusk = (f'<linearGradient id="{p}-dk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffc48c" stop-opacity="0.3"/><stop offset="1" stop-color="#ffaa78" stop-opacity="0.14"/></linearGradient>'
            f'<rect width="1920" height="{illust.FLOOR}" fill="url(#{p}-dk)"/>')
    body = stage(p, wsvg + dusk + (mirrored(psvg, px) if left else psvg) + ssvg) + f"""
      <div class="cd" id="{p}-card" style="position: absolute; left: 470px; top: 150px; width: 980px; padding: 46px 50px 44px; text-align: center">
        <div class="ey" id="{p}-e">{E(c["institute"])}</div>
        <div class="h ac" id="{p}-t" style="margin-top: 18px; font-family: Outfit, Pretendard; font-size: {fit(name, 92, 860)}px; white-space: nowrap">{name}</div>
        <div class="sub" id="{p}-s" style="margin-top: 6px; font-size: 40px; color: {INK}; font-weight: 700">{E(c["sub"])}</div>
        <div id="{p}-chips" style="display: flex; justify-content: center; gap: 20px; margin-top: 34px">{ch}</div>{hold}
        <div id="{p}-f" style="margin-top: 22px; font-size: 28px; color: {MUTED}; line-height: 1.45">{E(disclaimer(c))}</div></div>"""
    css = f"""
    .pc {{ padding: 22px 30px; border-radius: 24px; background: {tint(pal[1], 0.86)}; min-width: 360px; text-align: left; }}
    .pc span {{ display: block; font-size: 28px; color: {MUTED}; }}
    .pc b {{ display: block; font-size: 40px; font-weight: 800; letter-spacing: -0.03em; margin-top: 4px; color: {INK}; white-space: nowrap; }}"""
    js = [cam(p, d, 1.03, 1.0)] + amb(0, d)
    js += [illust.pop(f"#{p}-per", act.origin, 0.3, 0.7, "back.out(1.6)", 0.4)] + act.idle(1.0, d - 1.0) + act.wave(1.2, 4)
    js += [illust.pop(f"#{p}-sub", so, 0.5, 0.7, "back.out(1.6)", 0.4)] + srig(1.1, d - 1.1)
    js += [up(f"#{p}-card", 0.15, 0, 0.9, 40), up(f"#{p}-e", 0.4), up(f"#{p}-t", 0.55), up(f"#{p}-s", 0.9), up(f"#{p}-chips .pc", 1.3, 0.2, 0.8, 30)]
    js += ([up(f"#{p}-m", 1.9)] if hl else []) + [up(f"#{p}-f", 2.2)] + call_ring(f"#{p}-c0", acc(pal), 3.0, d - 0.9)
    return jscene(p, pal, css, body, js, c=c)


build_def.TEMPLATES.update({
    "J": (1920, 1080, 60.0, J_SLOTS, {"j1-hook": j1, "j2-summary": j2, "j3-process": j3, "j4-proof": j4, "jf-figures": jf, "j5-points": j5, "j6-uses": j6, "j7-end": j7}, "#f6f1df"),
})


def build(path):
    out = build_def.build("J", path)
    c = clean_steps(json.load(open(path, encoding="utf-8")))
    copy_figures(c, out)
    w, h, total, slots, _, _ = build_def.plan_for("J", c)
    pal = build_def.PALETTES.get(c.get("palette", "blue"), build_def.PALETTES["blue"])
    add_transitions(out, "J", slots, total, w, h, (pal[1], "#fff7e8"))
    return out


if __name__ == "__main__":
    import postprocess
    for p in sys.argv[1:]:
        postprocess.run(build(p))
