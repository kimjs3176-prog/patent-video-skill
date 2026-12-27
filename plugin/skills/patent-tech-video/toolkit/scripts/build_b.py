"""Template B: vertical 9:16 card-news infographic (light ground, swipe carousel), 50 s.

Usage: python -I tools/build_b.py data/content/<order>-<appno>.json [...]
Output: videos_b/<slug>/ ; same content JSON as template A.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explain  # noqa: E402
import gsapjs  # noqa: E402
from build import beat_mark, step_mark, count_js, reading_starts, clear_scenes, contact, contact_label, disclaimer, holder_line, E, E_br, PALETTES, ROOT, fit, rgba, em_width, fit_lines, wrap_fit  # noqa: E402
from figtext import fig_cap  # noqa: E402
from icons import icon  # noqa: E402
from visuals import draw, tile_art, proof_icon, ITEM_CSS, spotlight, call_ring, bar_gap, bar_grow, item_swap, same_chart, bar_max, delta_label, nobr, fit_bars, fig_markers, bar_at, add_transitions, clean_steps, copy_figures, in_order, pick_figures, process_icon  # noqa: E402

W, H = 1080, 1920
SLOTS = [("b1", "b1-cover", 0.0, 5.0), ("b2", "b2-summary", 4.5, 6.5), ("b3", "b3-process", 10.5, 10.0),
         ("b4", "b4-proof", 20.0, 9.5), ("bf", "bf-figures", 29.0, 5.5), ("b5", "b5-features", 34.0, 6.0),
         ("b6", "b6-apps", 39.5, 5.0), ("b7", "b7-outro", 44.0, 6.0)]
TOTAL = 50.0
CARD_H = 1530  # the card fills the frame between the progress bar and the caption band; the scenes lay out to this height
TOP = 300  # first row under a title of up to two lines
INK, SUB, MUTED, GROUND = "#111827", "#4b5563", "#6b7280", "#f3f4f7"


def darken(hexc, f):
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * (1 - f)), int(g * (1 - f)), int(b * (1 - f)))


def first_row(title):
    """Top of the first row under the card's title: right below a one-line title, TOP under a two-line one."""
    return 232 if em_width(title.replace("|", "")) * 68 <= 840 else TOP


def plain(s):
    return E(s.replace("|", ""))


def emph(s, acc):
    if "|" in s:
        p, g = s.split("|", 1)
        return f'{E(p)}<span style="color: {acc}">{E(g)}</span>'
    return E(s)


def head(sid, pal, idx):
    a, b, c = pal
    acc = darken(b, 0.28)
    dots = "".join(f'<i class="dot{" on" if i == idx else ""}"></i>' for i in range(len(SLOTS)))
    # keep-all keeps Korean words whole; overflow-wrap: anywhere still breaks a space-free compound wider than its line
    # (a virus name in the sub) instead of letting it run off the card. Text that fits is laid out as before.
    css = f"""<template>
  <style>
    @font-face {{ font-family: "NotoKR"; src: url("assets/fonts/NotoSansKR-VF.ttf") format("truetype"); font-weight: 100 900; }}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: "NotoKR", "Outfit", sans-serif; color: {INK}; word-break: keep-all; overflow-wrap: anywhere; text-wrap: balance; }}
    #{sid}-in {{ position: absolute; inset: 0; }}  /* no ground of its own: the page is GROUND, and the card before this one is still leaving underneath */
    .deco {{ position: absolute; border-radius: 50%; }}
    .bar {{ position: absolute; left: 60px; right: 60px; top: 196px; height: 64px; display: flex; align-items: center; justify-content: space-between; }}
    .tag {{ height: 56px; padding: 0 26px; border-radius: 28px; background: {acc}; color: #fff; font-size: 28px; font-weight: 800; line-height: 56px; letter-spacing: 0.02em; }}
    .dots {{ display: flex; gap: 10px; }}
    .dot {{ width: 14px; height: 14px; border-radius: 7px; background: #d1d5db; }}
    .dot.on {{ width: 44px; background: {acc}; }}
    .prog {{ position: absolute; left: 60px; right: 60px; top: 272px; height: 6px; border-radius: 3px; background: #e3e5ea; overflow: hidden; }}
    .prog i {{ position: absolute; left: 0; top: 0; width: 100%; height: 6px; background: {acc}; transform-origin: 0% 50%; transform: scaleX(0); }}
    .card {{ position: absolute; left: 60px; top: 300px; width: 960px; height: {CARD_H}px; border-radius: 44px; background: #fff;
      box-shadow: 0 24px 60px rgba(17, 24, 39, 0.10); overflow: hidden; }}
    .eyebrow {{ position: absolute; left: 60px; top: 56px; font-size: 32px; font-weight: 800; color: {acc}; letter-spacing: 0.04em; }}
    .ttl {{ position: absolute; left: 60px; right: 60px; top: 106px; font-size: 68px; line-height: 1.2; font-weight: 900; letter-spacing: -0.03em; }}
    .tint {{ background: {rgba(b, 0.14)}; }}
  </style>"""
    top = f"""
      <div class="deco" style="left: -260px; top: 1420px; width: 760px; height: 760px; background: radial-gradient(circle, {rgba(a, 0.28)} 0%, {rgba(a, 0)} 70%)" data-layout-ignore></div>
      <div class="deco" style="left: 560px; top: 1480px; width: 700px; height: 700px; background: radial-gradient(circle, {rgba(c, 0.24)} 0%, {rgba(c, 0)} 70%)" data-layout-ignore></div>
      <div class="bar"><div class="tag">특허기술 카드</div><div class="dots">{dots}</div></div>
      <div class="prog"><i id="{sid}-prog"></i></div>"""
    return css, top


def wrap(sid, css, top, body, script, dur, extra_css="", swipe_out=True, prog=None):
    out = (f'tl.to("#{sid}-card", {{ x: -1080, duration: 0.5, ease: "power3.inOut" }}, {dur - 0.5:.2f});' if swipe_out
           else f'tl.set({{}}, {{}}, {dur:.2f});  // no swipe-out: the timeline still spans the whole scene')
    return f"""{css}
  <style>{extra_css}</style>
  <div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
    <div id="{sid}-in">{top}
      <div class="card" id="{sid}-card">{body}</div>
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    // swipe in from the right, swipe out to the left (card-news carousel)
    tl.fromTo("#{sid}-card", {{ x: {0 if sid == "b1" else 1080} }}, {{ x: 0, duration: 0.5, ease: "power3.inOut" }}, 0);
    {"" if sid == "b1" else f'tl.fromTo(["#{sid}-in .bar", "#{sid}-in .prog", "#{sid}-in .deco"], {{ opacity: 0 }}, {{ opacity: 1, duration: 0.01 }}, 0.49);  // the last card keeps its header until it is gone'}
    tl.fromTo("#{sid}-prog", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {prog or dur:.2f}, ease: "none" }}, 0);
    {script}
    {out}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


def grad(gid, pal):
    a, b, c = pal
    return (f'<svg width="0" height="0" style="position: absolute" data-layout-ignore><defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{darken(a, 0.2)}" /><stop offset="1" stop-color="{darken(c, 0.2)}" /></linearGradient></defs></svg>')


def b1(c, pal, d):
    acc = darken(pal[1], 0.28)
    css, top = head("b1", pal, 0)
    name = c["name"].replace("|", "")
    body = f"""{grad("b1-lg", pal)}
        <div class="tint" id="b1-ic" style="position: absolute; left: 60px; top: 60px; width: 420px; height: 420px; border-radius: 76px">
          <div style="position: absolute; left: 65px; top: 65px">{icon(c["hero"], 290, "url(#b1-lg)", 5)}</div></div>
        <div id="b1-code" style="position: absolute; left: 60px; top: 570px; font-family: Outfit; font-size: {fit(name, 84, 840)}px; font-weight: 800; color: {acc}; white-space: nowrap">{E(name)}</div>
        <div id="b1-sub" style="position: absolute; left: 60px; right: 60px; top: 700px; font-size: {wrap_fit(c["sub"], 116, 840, 4)}px; line-height: 1.16; font-weight: 900; letter-spacing: -0.04em">{E(c["sub"])}</div>
        <div id="b1-meta" style="position: absolute; left: 60px; right: 60px; bottom: 70px; font-size: 38px; line-height: 1.5; font-weight: 600; color: {SUB}">{E(c["institute"])}<br />{E(c.get("patlabel", "등록특허"))} 제{E(c["regno"])}호</div>"""
    script = """
    tl.fromTo("#b1-ic", { scale: 0.6, opacity: 0.4 }, { scale: 1, opacity: 1, duration: 0.6, ease: "back.out(1.7)" }, 0.1);
    tl.fromTo("#b1-ic .ic", { strokeDasharray: 1, strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.0, ease: "power2.out", stagger: 0.08 }, 0.3);
    tl.fromTo(["#b1-code", "#b1-sub", "#b1-meta"], { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.6, ease: "power3.out", stagger: 0.18 }, 0.2);
    tl.to("#b1-ic", { y: -14, rotation: -3, duration: 1.6, ease: "sine.inOut", yoyo: true, repeat: 1 }, 1.4);"""
    return wrap("b1", css, top, body, script, d)


def b2(c, pal, d):
    acc = darken(pal[1], 0.28)
    css, top = head("b2", pal, 1)
    tiles = ""
    chips = c["chips"][:4]
    gap = 24
    th = min(300, (CARD_H - 60 - TOP - gap * (len(chips) - 1)) // max(1, len(chips)))  # full-width rows down the card
    for i, ch in enumerate(chips):
        vs = fit(ch["v"] + ch.get("u", ""), 104, 740)
        tiles += (f'<div class="b2-t tint" id="b2-t{i}" style="top: {TOP + i * (th + gap)}px; height: {th}px"><div class="k">{E(ch["k"])}</div>'
                  f'<div class="v" style="font-size: {vs}px">{E(ch["v"])}<small>{E(ch.get("u", ""))}</small></div></div>')
    body = f"""<div class="eyebrow">핵심 요약</div><div class="ttl" id="b2-ttl">{emph(c["headline"], acc)}</div>{tiles}"""
    extra = f""".b2-t {{ position: absolute; left: 60px; right: 60px; border-radius: 36px; }}
    .b2-t .k {{ position: absolute; left: 44px; top: 34px; right: 24px; font-size: 38px; font-weight: 700; color: {SUB}; white-space: nowrap; }}
    .b2-t .v {{ position: absolute; left: 44px; bottom: 30px; line-height: 1.15; font-weight: 900; color: {acc}; letter-spacing: -0.03em; white-space: nowrap; }}
    .b2-t .v small {{ letter-spacing: 0; font-size: 44px; margin-left: 8px; }}"""
    script = """
    tl.fromTo("#b2-ttl", { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.6, ease: "power3.out" }, 0.35);
    tl.fromTo(".b2-t", { opacity: 0, scale: 0.9 }, { opacity: 1, scale: 1, duration: 0.5, ease: "expo.out", stagger: 0.22 }, 0.8);""" + "\n" + "\n".join(
        spotlight("#b2-t{i}", c["chips"][:4], 2.4, d - 0.7, f'scale: 1.025, backgroundColor: "{rgba(pal[1], 0.34)}"', f'scale: 1, backgroundColor: "{rgba(pal[1], 0.14)}"'))
    return wrap("b2", css, top, body, script, d, extra)


def b3(c, pal, d):
    acc = darken(pal[1], 0.28)
    css, top = head("b3", pal, 2)
    steps = c["process"]["steps"][:6]
    n = len(steps)
    y0 = first_row(c["process"]["title"]) + 24
    rh = min(390, (CARD_H - 40 - y0) // n)  # the rows share the card, 3 to 6 steps
    rows = ""
    for i, st in enumerate(steps):
        big = st["big"] + st.get("u", "")
        bs = fit(big, 72, 316)
        nw = 720 - (em_width(big) * bs + 24 if big else 0)  # the name ends before the value at the right edge
        rows += (f'<div class="b3-r" id="b3-r{i}" style="top: {y0 + i * rh}px"><i class="node">{icon(process_icon(c, st), 58, "#9ca3af", 6)}</i>'
                 f'<div class="n" style="font-size: {fit(st["n"], 54, nw)}px">{E(st["n"])}</div><div class="d" style="font-size: {fit(st["d"], 38, 720)}px">{E(st["d"])}</div>'
                 f'<div class="big" style="font-size: {bs}px">{E(st["big"])}<small>{E(st.get("u", ""))}</small></div></div>')
    T = [round(0.7 + i * ((d - 1.4) / n), 2) for i in range(n)]
    body = f"""<div class="eyebrow">HOW IT WORKS</div><div class="ttl">{emph(c["process"]["title"], acc)}</div>
        <div id="b3-hl" style="top: {y0 - 26}px; height: {min(rh - 12, 170)}px"></div><div class="b3-line" style="top: {y0 + 48}px; height: {(n - 1) * rh}px"><div id="b3-fill"></div></div>{rows}"""
    extra = f"""#b3-hl {{ position: absolute; left: 36px; right: 36px; border-radius: 34px; background: {acc}; opacity: 0; }}
    .b3-line {{ position: absolute; left: 105px; width: 6px; border-radius: 3px; background: #e5e7eb; }}
    #b3-fill {{ position: absolute; left: 0; top: 0; width: 6px; height: 100%; border-radius: 3px; background: {acc}; transform-origin: 50% 0%; transform: scaleY(0); }}
    .b3-r {{ position: absolute; left: 60px; right: 60px; height: {rh}px; }}
    .b3-r .node {{ position: absolute; left: 0; top: 0; width: 96px; height: 96px; border-radius: 50%; background: #fff; border: 5px solid #d1d5db; display: flex; align-items: center; justify-content: center; }}
    .b3-r.on .node {{ border-color: {acc}; background: {acc}; }}
    .b3-r.on .node svg {{ stroke: #fff; }}
    .b3-r .n {{ position: absolute; left: 120px; top: 0; height: 60px; line-height: 60px; font-weight: 900; letter-spacing: -0.02em; white-space: nowrap; }}
    .b3-r .d {{ position: absolute; left: 120px; top: 68px; font-weight: 600; color: {SUB}; white-space: nowrap; }}
    .b3-r .big {{ position: absolute; right: 0; top: 0; height: 60px; line-height: 60px; font-family: Outfit, NotoKR; font-weight: 800; color: {darken(acc, 0.12)}; white-space: nowrap; }}
    .b3-r .big small {{ letter-spacing: 0; font-size: 0.68em; font-weight: 700; margin-left: 0.12em; }}"""
    js = "\n".join(
        # every step stands there pale from the start, so the card is never half empty; its turn lights it up
        f'    tl.fromTo("#b3-r{i}", {{ opacity: 0, x: 40 }}, {{ opacity: 0.3, x: 0, duration: 0.45, ease: "power3.out" }}, {0.15 + 0.06 * i:.2f});\n'
        f'    tl.to("#b3-r{i}", {{ opacity: 1, duration: 0.35, ease: "power2.out" }}, {max(t, 0.62 + 0.06 * i):.2f});\n'
        + (f'    tl.to("#b3-hl", {{ y: {i * rh}, duration: 0.55, ease: "power3.inOut" }}, {t - 0.2:.2f});\n' if i else
           f'    tl.fromTo("#b3-hl", {{ opacity: 0, scaleX: 0.94 }}, {{ opacity: 0.1, scaleX: 1, duration: 0.45, ease: "power2.out" }}, {t});\n') +
        f'    tl.set("#b3-r{i}", {{ className: "b3-r on" }}, {t + 0.2:.2f});'
        for i, t in enumerate(T))
    script = f"""
{js}
    tl.fromTo("#b3-fill", {{ scaleY: 0 }}, {{ scaleY: 1, duration: {T[-1] - T[0] + 0.3:.2f}, ease: "none" }}, {T[0]});"""
    return step_mark(wrap("b3", css, top, body, script, d, extra), T)


def b4(c, pal, d):
    acc = darken(pal[1], 0.28)
    css, top = head("b4", pal, 3)
    pr = c["proof"]
    if pr.get("kind") == "anatomy":
        parts = pr["parts"][:6]
        y0 = first_row(pr.get("title", "핵심 |구성"))
        fm_html, fm_js = fig_markers(c, pr, "b4", (20, 20, 800, 720), 1.2, 0.45, acc)
        cells = "".join(f'<div class="b4-p" id="b4-p{i}" style="left: {60 + (i % 2) * 430}px; top: {y0 + 760 + 40 + (i // 2) * 104}px">'
                        + (f'<b>{E(str(p["ref"]))}</b>' if p.get("ref") else '<b class="dot"></b>')
                        + f'<span style="font-size: {fit(p["n"], 42, 320)}px">{E(p["n"])}</span></div>' for i, p in enumerate(parts))
        body = f"""<div class="eyebrow">{E(pr.get("eyebrow", "ANATOMY"))}</div><div class="ttl">{emph(pr.get("title", "핵심 |구성"), acc)}</div>
        <div id="b4-fig"><img src="assets/fig/{E(pr["figure"])}" alt="{E(pr.get("figcap", "도면"))}" />{fm_html}</div>{cells}
        <div class="b4-src">{E(c.get("source", ""))}</div>"""
        extra = f"""#b4-fig {{ position: absolute; left: 60px; top: {y0}px; width: 840px; height: 760px; border-radius: 28px; background: #fff; border: 2px solid #eceef2; overflow: hidden; }}
    #b4-fig img {{ position: absolute; left: 20px; top: 20px; width: 800px; height: 720px; object-fit: contain; }}
    .b4-p {{ position: absolute; width: 410px; height: 76px; display: flex; align-items: center; gap: 18px; font-weight: 800; white-space: nowrap; }}
    .b4-p b {{ min-width: 64px; height: 64px; padding: 0 12px; border-radius: 32px; background: {acc}; color: #fff; font-size: 34px; text-align: center; line-height: 64px; }}
    .b4-p b.dot {{ min-width: 20px; width: 20px; height: 20px; padding: 0; margin: 0 16px; }}
    .b4-src {{ position: absolute; left: 60px; right: 60px; bottom: 30px; font-size: 28px; line-height: 1.35; color: {MUTED}; }}"""
        script = """
    tl.fromTo("#b4-fig", { opacity: 0, scale: 0.94 }, { opacity: 1, scale: 1, duration: 0.6, ease: "power3.out" }, 0.4);
    tl.fromTo(["#b4-fig img", "#b4-fm"], { scale: 1 }, { scale: 1.06, duration: 9, ease: "none" }, 0.5);
    tl.fromTo(".b4-p", { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.45, ease: "power3.out", stagger: 0.45 }, 1.2);"""
        script += "\n" + "\n".join(fm_js)
        return wrap("b4", css, top, body, script, d, extra)
    items = pr["items"][:3]
    k = len(items)
    T = reading_starts(0.5, d - 1.2, items[:k])
    blocks, js = beat_mark(T), []
    was = None  # where the bars stand, for a chart that stays on into the next result
    for i, it in enumerate(items):
        big = it["big"] + it.get("u", "")
        bars = fit_bars(it.get("bars"), 4)
        keep = same_chart(items, i)
        gap = ""
        rows = ""
        if bars:
            mx = bar_max(it, bars)
            rh = min(270, 640 // len(bars[:4]))
            th = 72 if len(bars) < 3 else 38  # two bars have the lower half of the card to themselves
            shares = [max(0.004, min(1, br["v"] / mx)) for br in bars]
            gj, gap, gjs = bar_gap(f"b4-g{i}", it, bars, shares, T[i] + (1.2 if keep else 1.6), (T[i + 1] if i + 1 < k else d - 0.6) - 0.1, acc, track=940)
            js += [x.strip() for x in gjs]
            for j, br in enumerate(bars[:4]):
                rows += (f'<div class="b4-row{" hi" if br.get("hi") else ""}" style="top: {730 + j * rh}px"><div class="lab" style="font-size: {fit(br["l"], 38, 600)}px">{E(br["l"])}</div>'
                         f'<div class="val">{E(br.get("t", ""))}</div><div class="trk" style="height: {th}px"><div class="fill" id="b4-f{i}-{j}"></div>{gap if j == gj else ""}</div></div>')
                js.append(bar_grow(f"#b4-f{i}-{j}", shares[j], was[j] if keep else None, bar_at(T[i] + 0.4, j, bars), T[i] + 0.05).strip())
            was = shares
        else:
            rows = f'<div style="position: absolute; left: 280px; top: 800px">{icon(proof_icon(items, i), 400, "url(#b4-lg)", 4)}</div>'
        ls, lab = delta_label(it, gap, 66, 830, acc, px=34)
        blocks += (f'<div class="b4-it"><div class="lt" id="b4-l{i}"><div class="big" style="font-size: {fit(big, 210, 840)}px"><span id="b4-n{i}">{E(it["big"])}</span><small>{E(it.get("u", ""))}</small></div>'
                   f'<div class="l" style="font-size: {ls}px">{lab}</div><div class="s" style="font-size: {fit_lines(it.get("s"), 40, 830)}px">{E_br(it.get("s", ""))}</div></div><div class="rt" id="b4-r{i}">{rows}</div></div>')
        js += [x.strip() for x in item_swap("b4", i, T, keep, quick=True)]
        js.append(count_js(f"#b4-n{i}", it["big"], T[i], 1.1, "expo.out").strip())
    body = f"""{grad("b4-lg", pal)}<div class="eyebrow">{E(pr.get("eyebrow", "PERFORMANCE"))}</div>{blocks}<div class="b4-src">{E(c.get("source", ""))}</div>"""
    extra = f""".b4-it, .b4-it .rt {{ position: absolute; inset: 0; }}{ITEM_CSS}
    .b4-it .big {{ position: absolute; left: 60px; top: 130px; font-family: Outfit, NotoKR; font-weight: 800; color: {acc}; line-height: 1; letter-spacing: -0.04em; white-space: nowrap; }}
    .b4-it .big small {{ letter-spacing: 0; font-size: 0.34em; margin-left: 6px; }}
    .b4-it .l {{ position: absolute; left: 60px; top: 385px; white-space: nowrap; font-weight: 900; letter-spacing: -0.03em; }}
    .b4-it .s {{ position: absolute; left: 60px; right: 60px; top: 490px; line-height: 1.5; font-weight: 600; color: {SUB}; }}
    .b4-row {{ position: absolute; left: 60px; right: 60px; height: 110px; }}
    .b4-row .lab {{ position: absolute; left: 0; top: 0; line-height: 52px; font-weight: 700; color: {SUB}; white-space: nowrap; }}
    .b4-row .val {{ position: absolute; right: 0; top: 0; font-size: 42px; line-height: 52px; font-weight: 800; color: {SUB}; }}
    .b4-row .trk {{ position: absolute; left: 0; right: 0; top: 62px; height: 38px; border-radius: 19px; background: #eef0f3; overflow: hidden; }}
    .b4-row .fill {{ position: absolute; left: 0; top: 0; width: 100%; height: 100%; border-radius: 19px; background: #c7cbd3; transform-origin: 0% 50%; }}
    .b4-row.hi .fill {{ background: {acc}; }}
    .b4-row.hi .lab, .b4-row.hi .val {{ color: {INK}; }}
    .b4-src {{ position: absolute; left: 60px; right: 60px; bottom: 44px; font-size: 28px; color: {MUTED}; }}"""
    return wrap("b4", css, top, body, "\n    ".join([""] + js), d, extra)


def bf(c, pal, d):
    """One card of spec figures (two plates stacked); without figures, the process steps as pictogram tiles."""
    acc = darken(pal[1], 0.28)
    css, top = head("bf", pal, 4)
    figs = in_order(pick_figures(c, 2))
    if figs:
        y0 = first_row("명세서 도면으로 보기")
        hh = 520 if len(figs) == 2 else 1130
        plates = "".join(f'<div class="bf-p" id="bf-p{i}" style="top: {y0 + i * (hh + 96)}px; height: {hh}px"><img src="assets/fig/{E(f["file"])}" alt="명세서 도면 {i + 1}" /></div>'
                         f'<div class="bf-c" style="top: {y0 + i * (hh + 96) + hh + 14}px">{fig_cap(f, i, 940, 34).replace("<b>", f'<b style="color: {acc}">')}</div>'
                         for i, f in enumerate(figs))
    else:
        y0 = first_row("공정 한눈에 보기")
        steps = c["process"]["steps"][:6]
        rh, ch = (400, 300) if len(steps) > 4 else (600, 500)
        plates = "".join(f'<div class="bf-p tint" id="bf-p{i}" style="top: {y0 + (i // 2) * rh}px; left: {60 + (i % 2) * 435}px; right: auto; width: 405px; height: {ch}px; '
                         f'display: flex; align-items: center; justify-content: center">{icon(process_icon(c, st), min(210, ch * 0.55), acc, 5)}</div>'
                         f'<div class="bf-c" style="top: {y0 + (i // 2) * rh + ch + 14}px; left: {60 + (i % 2) * 435}px; font-size: {fit(st["n"], 38, 400)}px">{E(st["n"])}</div>' for i, st in enumerate(steps))
    ttl = f'명세서 <span style="color: {acc}">도면</span>으로 보기' if figs else f'공정 <span style="color: {acc}">한눈에</span> 보기'
    body = f"""<div class="eyebrow">{"FROM THE SPECIFICATION" if figs else "AT A GLANCE"}</div><div class="ttl">{ttl}</div>{plates}"""
    extra = f""".bf-p {{ position: absolute; left: 60px; right: 60px; border-radius: 28px; background: #fff; border: 2px solid #eceef2; overflow: hidden; }}
    .bf-p.tint {{ background: {rgba(pal[1], 0.14)}; border: 0; }}
    .bf-p img {{ position: absolute; inset: 14px; width: calc(100% - 28px); height: calc(100% - 28px); object-fit: contain; }}
    .bf-c {{ position: absolute; left: 64px; font-size: 34px; font-weight: 700; color: {SUB}; white-space: nowrap; }}"""
    script = """
    tl.fromTo(".bf-p", { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.6, ease: "power3.out", stagger: 0.25 }, 0.45);
    tl.fromTo(".bf-c", { opacity: 0 }, { opacity: 1, duration: 0.4, stagger: 0.25 }, 0.8);
    """ + (f'tl.fromTo(".bf-p img", {{ scale: 0.94 }}, {{ scale: 1, duration: {d - 0.5:.1f}, ease: "power1.out" }}, 0.45);' if figs else
           'tl.fromTo(".bf-p .ic", { strokeDasharray: 1, strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.0, ease: "power2.out", stagger: 0.05 }, 0.7);')
    return wrap("bf", css, top, body, script, d, extra)


def b5(c, pal, d):
    acc = darken(pal[1], 0.28)
    css, top = head("b5", pal, 5)
    f = c["features"]
    tiles = ""
    shown = f["tiles"][:6]
    nr = max(1, (len(shown) + 1) // 2)
    y0 = first_row(f.get("title", "핵심 |특장점"))
    th = min(420, (CARD_H - 60 - y0 - 30 * (nr - 1)) // nr)
    art = tile_art(c, shown) if th >= 350 else []  # a picture over the figure, where the tile is tall enough for both
    for i, t in enumerate(shown):
        x, y = 60 + (i % 2) * 435, y0 + (i // 2) * (th + 30)
        tiles += (f'<div class="b5-t tint" id="b5-t{i}" style="left: {x}px; top: {y}px; height: {th}px">{f'<div class="pc">{icon(art[i], 82, acc, 5)}</div>' if art else ""}<div class="v" style="font-size: {fit(t["v"], 82, 340)}px{f"; top: {round(106 + (th - 350) * 0.25)}px" if art else ""}">{E(t["v"])}</div>'
                  f'<div class="l" style="font-size: {fit(t["l"], 44, 340)}px">{E(t["l"])}</div><div class="s" style="font-size: {fit(t["s"], 34, 340)}px">{E(t["s"])}</div></div>')
    body = f"""<div class="eyebrow">HIGHLIGHTS</div><div class="ttl">{emph(f.get("title", "핵심 |특장점"), acc)}</div>{tiles}"""
    extra = f""".b5-t {{ position: absolute; width: 405px; border-radius: 36px; }}
    .b5-t .v {{ position: absolute; left: 32px; top: 46px; font-weight: 900; color: {acc}; letter-spacing: -0.03em; white-space: nowrap; }}
    .b5-t .pc {{ position: absolute; left: 30px; top: {24 if th < 390 else 28}px; width: 82px; height: 82px; }}
    .b5-t .l {{ position: absolute; left: 32px; bottom: 92px; font-weight: 800; white-space: nowrap; }}
    .b5-t .s {{ position: absolute; left: 32px; bottom: 38px; font-weight: 600; color: {SUB}; white-space: nowrap; }}"""
    script = """
    tl.fromTo(".b5-t", { opacity: 0, scale: 0.9 }, { opacity: 1, scale: 1, duration: 0.45, ease: "expo.out", stagger: 0.2 }, 0.5);""" + "\n" + "\n".join([draw(f"#b5-t{i} .ic", 0.75 + 0.2 * i) for i in range(len(art))]
        + spotlight("#b5-t{i}", shown, 2.4, d - 0.7, f'scale: 1.04, backgroundColor: "{rgba(pal[1], 0.34)}"', f'scale: 1, backgroundColor: "{rgba(pal[1], 0.14)}"'))
    return wrap("b5", css, top, body, script, d, extra)


def b6(c, pal, d):
    acc = darken(pal[1], 0.28)
    css, top = head("b6", pal, 6)
    rows = ""
    apps = c["apps"][:5]
    y0 = first_row("기술이전 시 활용분야") + 12
    rh = min(290, (CARD_H - 40 - y0) // max(1, len(apps)))
    for i, ap in enumerate(apps):
        tag = '<em>청구항</em>' if ap.get("claim") else ""
        rows += (f'<div class="b6-r" id="b6-r{i}" style="top: {y0 + i * rh}px"><div class="ib tint">{icon(ap["icon"], 96, "url(#b6-lg)", 5)}</div>'
                 f'<div class="n" style="font-size: {fit(ap["n"], 54, 500 if tag else 640)}px">{E(ap["n"])}{tag}</div>'
                 f'<div class="s" style="font-size: {fit(nobr(ap["s"]), 38, 640)}px">{E(nobr(ap["s"]))}</div></div>')
    body = f"""{grad("b6-lg", pal)}<div class="eyebrow">APPLICATIONS</div><div class="ttl">기술이전 시 <span style="color: {acc}">활용분야</span></div>{rows}"""
    extra = f""".b6-r {{ position: absolute; left: 60px; right: 60px; height: 164px; }}
    .b6-r .ib {{ position: absolute; left: 0; top: 0; width: 160px; height: 160px; border-radius: 38px; }}
    .b6-r .ib svg {{ position: absolute; left: 32px; top: 32px; }}
    .b6-r .n {{ position: absolute; left: 196px; top: 14px; font-weight: 900; white-space: nowrap; }}
    .b6-r .n em {{ font-style: normal; margin-left: 14px; padding: 4px 14px; border-radius: 20px; background: {acc}; color: #fff; font-size: 30px; font-weight: 800; vertical-align: 9px; }}
    .b6-r .s {{ position: absolute; left: 196px; top: 92px; font-weight: 600; color: {SUB}; white-space: nowrap; }}"""
    script = """
    tl.fromTo(".b6-r", { opacity: 0, x: 50 }, { opacity: 1, x: 0, duration: 0.45, ease: "power3.out", stagger: 0.32 }, 0.45);
    tl.fromTo(".b6-r .ic", { strokeDasharray: 1, strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 0.7, ease: "power2.out", stagger: 0.05 }, 0.6);""" + "\n" + "\n".join(
        spotlight("#b6-r{i} .ib", apps, 2.2, d - 0.6, f'scale: 1.1, backgroundColor: "{rgba(pal[1], 0.4)}"', f'scale: 1, backgroundColor: "{rgba(pal[1], 0.14)}"'))
    return wrap("b6", css, top, body, script, d, extra)


def b7(c, pal, d):
    acc = darken(pal[1], 0.28)
    css, top = head("b7", pal, 7)
    name = c["name"].replace("|", "")
    # the uses once more, small, between the contact and the patent's details
    apps = c["apps"][:5]
    uses = "".join(f'<div class="u"><i class="tint">{icon(ap["icon"], 84, "url(#b7-lg)", 5)}</i><span>{E(ap["n"])}</span></div>' for ap in apps)
    body = f"""{grad("b7-lg", pal)}<div class="eyebrow">TECH TRANSFER</div>
        <div id="b7-code" style="position: absolute; left: 60px; top: 130px; font-family: Outfit; font-size: {fit(name, 130, 840)}px; font-weight: 800; color: {acc}; white-space: nowrap">{E(name)}</div>
        <div id="b7-sub" style="position: absolute; left: 60px; right: 60px; top: 330px; font-size: {wrap_fit(c["sub"], 72, 840, 3)}px; line-height: 1.24; font-weight: 900; letter-spacing: -0.03em">{E(c["sub"])}</div>
        <div class="b7-row tint" id="b7-r1" style="top: 640px"><span>{E(contact_label(c))}</span><b>{E(contact(c))}</b></div>
        <div id="b7-uses">{uses}</div>
        <div id="b7-meta" style="position: absolute; left: 60px; right: 60px; bottom: 210px; font-size: 34px; line-height: 1.5; font-weight: 600; color: {SUB}">{E(c.get("patlabel", "등록특허"))} 제{E(c["regno"])}호{" · " + E(holder_line(c)) if holder_line(c) else ""}</div>
        <div id="b7-disc" style="position: absolute; left: 60px; right: 60px; bottom: 70px; font-size: 32px; line-height: 1.5; font-weight: 500; color: {MUTED}">{E(disclaimer(c))}</div>"""
    extra = f""".b7-row {{ position: absolute; left: 60px; right: 60px; height: 250px; border-radius: 40px; display: flex; flex-direction: column; justify-content: center; gap: 12px; padding: 0 48px; }}
    #b7-uses {{ position: absolute; left: 60px; width: 840px; top: 960px; display: flex; }}
    #b7-uses .u {{ flex: 1 1 0; min-width: 0; padding: 0 6px; text-align: center; word-break: keep-all; overflow-wrap: anywhere; }}
    #b7-uses i {{ display: flex; width: 136px; height: 136px; margin: 0 auto 16px; border-radius: 34px; align-items: center; justify-content: center; }}
    #b7-uses span {{ display: block; font-size: 30px; line-height: 1.25; font-weight: 700; color: {SUB}; }}
    .b7-row span {{ font-size: 38px; font-weight: 700; color: {SUB}; }}
    .b7-row b {{ font-size: {fit(contact(c), 76, 740)}px; font-weight: 900; color: {acc}; }}"""
    script = """
    tl.fromTo(["#b7-code", "#b7-sub", "#b7-r1", "#b7-meta", "#b7-disc"], { opacity: 0, y: 26 }, { opacity: 1, y: 0, duration: 0.5, ease: "power3.out", stagger: 0.12 }, 0.3);
    tl.fromTo("#b7-uses .u", { opacity: 0, y: 26 }, { opacity: 1, y: 0, duration: 0.5, ease: "power3.out", stagger: 0.08 }, 0.8);""" + "\n" + "\n".join(call_ring("#b7-r1", acc, 1.6, d - 0.9))
    # the outro holds to the end: no swipe-out. Its progress bar is full when the end fade (add_transitions, the film's
    # last 0.85 s) starts, so the full bar shows before the screen dims
    return wrap("b7", css, top, body, script, d, extra, swipe_out=False, prog=d - 0.85)


SCENES = {"b1-cover": b1, "b2-summary": b2, "b3-process": b3, "b4-proof": b4, "bf-figures": bf, "b5-features": b5, "b6-apps": b6, "b7-outro": b7}


def index(c):
    total, slots = explain.swap(c, TOTAL, SLOTS)
    hosts = "\n".join(
        f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{f}.html" data-start="{st}" data-duration="{du}" '
        f'data-track-index="{1 if i % 2 == 0 else 2}" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index: {i + 1}"></div>'
        for i, (sid, f, st, du) in enumerate(slots))
    sfx = "\n".join(
        f'      <audio id="sfx-{i}" class="clip" src="assets/sfx/whoosh-short.mp3" data-start="{st}" data-duration="0.55" data-track-index="{11 + i % 2}" data-volume="0.14"></audio>'
        for i, (_, _, st, _) in enumerate(slots) if i > 0)
    return f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="assets/vendor/gsap.min.js"></script>
    <style>
      @font-face {{ font-family: "NotoKR"; src: url("assets/fonts/NotoSansKR-VF.ttf") format("truetype"); font-weight: 100 900; }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: {GROUND}; }}
      #root {{ position: relative; width: 100%; height: 100%; font-family: "NotoKR", "Outfit", sans-serif; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{W}" data-height="{H}">
{hosts}
      <!-- audio -->
{sfx}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""


def build(path, out_root="videos_b"):
    c = clean_steps(json.load(open(path, encoding="utf-8")))
    pal = PALETTES.get(c.get("palette", "blue"), PALETTES["blue"])
    slug = f'{int(c["order"]):03d}-{c["appno"]}'
    out = os.path.join(ROOT, out_root, slug)
    clear_scenes(out)  # an earlier build (or E before it became D in navy) must not leave scene files behind
    os.makedirs(os.path.join(out, "compositions"), exist_ok=True)
    os.makedirs(os.path.join(out, "assets", "fig"), exist_ok=True)
    for sub in ("fonts", "sfx"):
        dst = os.path.join(out, "assets", sub)
        # fonts once (postprocess subsets them in place); sfx every build so sfx added later are picked up
        if os.path.isdir(os.path.join(ROOT, "assets", sub)) and (sub != "fonts" or not os.path.exists(dst)):
            shutil.copytree(os.path.join(ROOT, "assets", sub), dst, dirs_exist_ok=True)
    if c["proof"].get("kind") == "anatomy":
        shutil.copy(os.path.join(ROOT, "data", "patents", c["appno"], c["proof"]["figure"]), os.path.join(out, "assets", "fig", c["proof"]["figure"]))
    for fn in ("package.json", "hyperframes.json"):
        s = open(os.path.join(ROOT, "template", fn), encoding="utf-8").read().replace("__SLUG__", slug + "-b")
        open(os.path.join(out, fn), "w", encoding="utf-8").write(s)
    total, slots = explain.swap(c, TOTAL, SLOTS)
    for sid, f, st, du in slots:
        open(os.path.join(out, "compositions", f + ".html"), "w", encoding="utf-8").write(explain.scene("B", c, pal, du) if f == explain.FILE else SCENES[f](c, pal, du))
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(index(c))
    gsapjs.install(out, ROOT)  # the hash-checked GSAP beside index.html (CDN with integrity if it is missing)
    copy_figures(c, out)
    add_transitions(out, "B", slots, round(slots[-1][2] + slots[-1][3], 2), 1080, 1920)  # end fade
    print(slug, "built (B)")
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        build(p)
