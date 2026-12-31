"""Templates D, E, F — redesigned from the user's reference films (attached zip), driven by the same content JSON.

D  Green-editorial   16:9, 60 s  mist ground + glass cards, sentence headlines, dark interludes (ref: patent-video skill)
E  D in navy          16:9, 60 s  D's scenes and timing in a navy / neutral colour theme (NAVY, themed())
F  Vertical punch    9:16, 42.5 s  black / navy / white statement screens with one UI card each (ref: AgriIPSummary short)

Usage: python -I tools/build_def.py D|E|F data/content/<order>-<appno>.json [...]
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsapjs  # noqa: E402
import explain  # noqa: E402
import variety  # noqa: E402
import optscenes  # noqa: E402
from build import beat_mark, step_mark, line_count, reading_starts, clear_scenes, contact, contact_label, disclaimer, even_wrap, holder_line, E, E_br, PALETTES, ROOT, fit, fit_lines, rgba, wrap_fit  # noqa: E402
from figtext import fig_cap  # noqa: E402
from icons import icon  # noqa: E402
from visuals import key_facts, lone_tall, _dims, draw, tile_art, proof_icon, ITEM_CSS, temp_range, chip_icons, spotlight, call_ring, camera_walk, walk_zoom, bar_gap, bar_grow, item_swap, same_chart, bar_max, delta_label, nobr, fit_bars, fig_markers, bar_at, cover_figure, temp_profile, add_transitions, copy_figures, fig_boxes, in_order, pick_figures, row_figures, process_icon, clean_steps  # noqa: E402

FONT = """    @font-face { font-family: "Pretendard"; src: url("assets/fonts/pretendard/Pretendard-Medium.woff2") format("woff2"); font-weight: 500; }
    @font-face { font-family: "Pretendard"; src: url("assets/fonts/pretendard/Pretendard-SemiBold.woff2") format("woff2"); font-weight: 600; }
    @font-face { font-family: "Pretendard"; src: url("assets/fonts/pretendard/Pretendard-Bold.woff2") format("woff2"); font-weight: 700; }
    @font-face { font-family: "Pretendard"; src: url("assets/fonts/pretendard/Pretendard-ExtraBold.woff2") format("woff2"); font-weight: 800; }"""


def darken(hexc, f):
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * (1 - f)), int(g * (1 - f)), int(b * (1 - f)))


def tint(hexc, f):
    """hexc mixed toward white: f = 0.9 keeps a tenth of the colour (a warm card behind dark text)."""
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(round(v + (255 - v) * f) for v in (r, g, b))


def step_ring(ids, starts, carrier, border, tag_bg, pad, radius, lift=0, panel="", on=None, off=None, behind=False, move=0.55, tag_fg="#fff", tag_solid=""):
    """JS for the process scenes (D, E): a frame that wraps the step being told and slides step to step, the material
    (process.carrier, when the content names one) riding on its top edge. starts[0] is when it appears on the first step,
    starts[i] when it leaves step i-1 for step i. pad is how far the frame stands off the step (its border width, so the
    border sits on a card's edge). The frame is placed from a measure taken on every render, not once: a measure taken
    before the web fonts load put it off a card by the width the text later took, and one taken while the scene is hidden
    (a seek past its end) reads every card as 0 x 0 and, cached, kept the frame there. A seek straight into the scene (a
    still, or a render worker starting there) runs the timeline while the scene is still display: none: it is shown for
    the length of the measure, or the frame stayed on the first step until the next move."""
    sel = json.dumps(ids)
    tag = (f'const tg = document.createElement("div"); tg.textContent = {json.dumps(carrier, ensure_ascii=False).replace("<", chr(92) + "u003c")}; '
           'tg.style.cssText = "position:absolute;left:50%;top:0;transform:translate(-50%,-78%);padding:6px 20px;border-radius:999px;'
           f'background:{tag_solid or border} {tag_bg if "gradient" in tag_bg else ""};color:{tag_fg};font-size:28px;font-weight:700;white-space:nowrap;letter-spacing:-0.01em"; rg.appendChild(tg);') if carrier else ""
    js = [f"""    {{
      const st = {sel}.map((id) => document.getElementById(id));
      const bx = (el) => ({{ x: el.offsetLeft - {pad}, y: el.offsetTop - {pad} + {lift}, width: el.offsetWidth + {2 * pad}, height: el.offsetHeight + {2 * pad} }});
      const rg = document.createElement("div");
      rg.style.cssText = "position:absolute;left:0;top:0;box-sizing:border-box;pointer-events:none;opacity:0;border-radius:{radius}px;border:{pad if pad <= 6 else 4}px solid {border};{panel}";
      {tag}
      st[0].parentElement.{"prepend" if behind else "append"}(rg);
      const pos = {{ p: 0 }};
      const draw = () => {{
        const i = Math.floor(pos.p), j = Math.min(st.length - 1, i + 1), f = pos.p - i;
        const hid = [];
        if (!st[i].offsetWidth) for (let n = st[0]; n; n = n.parentElement) if (getComputedStyle(n).display === "none") {{
          hid.push([n, n.style.getPropertyValue("display"), n.style.getPropertyPriority("display")]); n.style.setProperty("display", "block", "important"); }}
        const seen = st[i].offsetWidth > 0, a = bx(st[i]), b = bx(st[j]);
        hid.forEach(([n, v, pr]) => {{ if (v) n.style.setProperty("display", v, pr); else n.style.removeProperty("display"); }});
        if (!seen) return;
        gsap.set(rg, {{ x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f, width: a.width + (b.width - a.width) * f, height: a.height + (b.height - a.height) * f }});
      }};
      tl.set(pos, {{ p: 0, onComplete: draw }}, {starts[0] - 0.05:.2f});
      tl.fromTo(rg, {{ opacity: 0, scale: 1.06 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "power2.out", onUpdate: draw }}, {starts[0]:.2f});"""]
    lifted = f"y: {lift}, " if lift else ""
    if on:
        js.append(f'      tl.to(st[0], {{ {lifted}backgroundColor: "{on}", duration: 0.35, ease: "power2.out" }}, {starts[0]:.2f});')
    for i in range(1, len(ids)):
        t = starts[i]
        if on:
            js.append(f'      tl.to(st[{i - 1}], {{ {"y: 0, " if lift else ""}backgroundColor: "{off}", duration: 0.4, ease: "power2.inOut" }}, {t:.2f});')
        js.append(f'      tl.to(pos, {{ p: {i}, duration: {move}, ease: "power3.inOut", onUpdate: draw }}, {t:.2f});')
        if on:
            js.append(f'      tl.to(st[{i}], {{ {lifted}backgroundColor: "{on}", duration: 0.35, ease: "power2.out" }}, {t + 0.3:.2f});')
    js.append("    }")
    return "\n".join(js)


def grad_text(s, cls="gr"):
    """'plain|accent' -> html with the accent part in the gradient class."""
    if "|" in s:
        p, g = s.split("|", 1)
        return f'{E(p)}<span class="{cls}">{E(g)}</span>'
    return E(s)


def plain(s):
    return E(s.replace("|", ""))


def num_parts(big):
    """Return (prefix, number, decimals, suffix) when big is a plain number, else None."""
    m = re.fullmatch(r"([^0-9]*)([0-9][0-9,]*(?:\.[0-9]+)?)(.*)", big)
    if not m or any(ch.isdigit() for ch in m.group(3)):
        return None
    n = m.group(2).replace(",", "")
    return m.group(1), float(n), (len(n.split(".")[1]) if "." in n else 0), m.group(3)


def scene(sid, w, h, css, body, js, bg_cls, enter=True):
    # keep-all keeps Korean words whole; overflow-wrap: anywhere still breaks a space-free compound wider than its line
    # (a virus name in a title) instead of running out of its box or off the frame. Text that fits is laid out as before.
    return f"""<template>
  <style>
{FONT}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: "Pretendard", "Outfit", sans-serif; word-break: keep-all; overflow-wrap: anywhere; -webkit-font-smoothing: antialiased; text-wrap: balance; }}
    #{sid}-in {{ position: absolute; inset: 0; }}
{css}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="{w}" data-height="{h}">
    <div id="{sid}-in" class="{bg_cls}">{body}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {f'tl.fromTo("#{sid}-in", {{ opacity: 0, scale: 1.02 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "power3.out" }}, 0);' if enter else ""}
{js}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


def up(sel, t, stagger=0.0, d=0.9, dist=40):
    return (f'    tl.fromTo("{sel}", {{ opacity: 0, y: {dist} }}, {{ opacity: 1, y: 0, duration: {d}, ease: "expo.out"'
            + (f", stagger: {stagger}" if stagger else "") + f" }}, {t:.2f});")


def pop(sel, t, stagger=0.0):
    return (f'    tl.fromTo("{sel}", {{ opacity: 0, scale: 0.88 }}, {{ opacity: 1, scale: 1, duration: 0.7, ease: "expo.out"'
            + (f", stagger: {stagger}" if stagger else "") + f" }}, {t:.2f});")


def blurin(sel, t, d=1.2):
    return (f'    tl.fromTo("{sel}", {{ opacity: 0, y: 30, scale: 1.03 }}, '
            f'{{ opacity: 1, y: 0, scale: 1, duration: {min(d, 0.9)}, ease: "expo.out" }}, {t:.2f});')


def count(sel_id, big, t, d=1.4):
    np_ = num_parts(big)
    if not np_:
        return ""
    from build import count_js
    return count_js(f"#{sel_id}", big, t, min(d, 1.1), "expo.out")


def grad_defs(gid, a, b):
    return (f'<svg width="0" height="0" style="position: absolute" data-layout-ignore><defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{a}" /><stop offset="1" stop-color="{b}" /></linearGradient></defs></svg>')


# ======================================================================= D
D_SLOTS = [("d1", "d1-hero", 0.0, 6.5), ("d2", "d2-split", 6.0, 7.0), ("d3", "d3-timeline", 12.5, 9.5),
           ("d4", "d4-results", 21.5, 12.5), ("df", "df-figures", 33.5, 7.0), ("d5", "d5-tiles", 40.0, 7.0),
           ("d6", "d6-uses", 46.5, 7.0), ("d7", "d7-end", 53.0, 7.0)]


def d_css(pal):
    a1, a2, a3 = pal
    ae = darken(a2, 0.38)
    return f"""    .light {{ background: radial-gradient(1200px 700px at 85% 0%, rgba(120, 196, 156, 0.30), transparent 60%), radial-gradient(900px 600px at 0% 100%, {rgba(a3, 0.10)}, transparent 60%), #eef5f0; color: #13261c; }}
    .dark {{ background: radial-gradient(1100px 700px at 70% 20%, rgba(76, 168, 118, 0.30), transparent 60%), radial-gradient(800px 600px at 10% 100%, {rgba(a2, 0.12)}, transparent 65%), #08190f; color: #eef6f1; }}
    .gr {{ background: linear-gradient(100deg, {a1}, {a2} 55%, {a3}); -webkit-background-clip: text; background-clip: text; color: transparent; padding: 0 0.1em 0.08em 0.02em; margin: 0 -0.1em -0.08em -0.02em; }}
    .light .gr {{ background: linear-gradient(100deg, {darken(a1, 0.25)}, {darken(a2, 0.25)} 55%, {darken(a3, 0.2)}); -webkit-background-clip: text; background-clip: text; }}
    .eye {{ font-size: 30px; font-weight: 700; color: {ae}; }}
    .dark .eye {{ color: {a1}; }}
    .sub {{ font-size: 36px; font-weight: 500; color: #5d6862; line-height: 1.5; letter-spacing: -0.02em; }}
    .dark .sub {{ color: #a9b8ad; }}
    .card {{ background: rgba(255, 255, 255, 0.88); border: 1px solid rgba(255, 255, 255, 0.95); border-radius: 34px; box-shadow: 0 30px 80px rgba(20, 60, 30, 0.10); }}
    .h {{ font-weight: 700; letter-spacing: -0.035em; line-height: 1.14; }}
    .foot2 {{ position: absolute; left: 160px; bottom: 62px; font-size: 28px; color: #6b7570; }}
    .dark .foot2 {{ color: #8fa093; }}
    .ic {{ display: flex; align-items: center; justify-content: center; background: {rgba(a2, 0.16)}; }}
    .dark .ic {{ background: rgba(255, 255, 255, 0.06); border: 1px solid rgba(255, 255, 255, 0.14); }}"""


def d1(c, pal, d):
    a1, a2, a3 = pal
    cover = cover_figure(c, 540, "40px")
    body = f"""{grad_defs("d1-lg", a1, a3)}
      <div id="d1-art" style="position: absolute; left: {1250 if cover else 1180}px; top: {250 if cover else 190}px" data-layout-ignore>{cover or icon(c["hero"], 640, "url(#d1-lg)", 2.2)}</div>
      <div style="position: absolute; left: 160px; top: 0; height: 1060px; width: 1060px; display: flex; flex-direction: column; justify-content: center">
        <div class="eye" id="d1-e">{E(c["institute"])}</div>
        <div class="h" id="d1-t" style="margin-top: 26px; font-size: 112px; color: #fff">{E(c["sub"])}</div>
        <div class="sub" id="d1-b" style="margin-top: 34px">{plain(c["headline"])}</div>
        <div id="d1-chips" style="display: flex; gap: 16px; margin-top: 44px">
          <span class="chip">{E(c.get("patlabel", "등록특허"))} {E(c["regno"])}</span><span class="chip gname">{plain(c["name"])}</span></div>
      </div>"""
    css = d_css(pal) + f"""
    .chip {{ font-size: 28px; font-weight: 600; padding: 14px 26px; border-radius: 30px; background: rgba(255, 255, 255, 0.08); border: 1px solid rgba(255, 255, 255, 0.16); color: #e9f0ea; }}
    .gname {{ color: {a1}; font-family: Outfit, Pretendard; font-weight: 800; letter-spacing: 0.02em; }}"""
    js = "\n".join(['    tl.fromTo("#d1-art", { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 1.2, ease: "expo.out" }, 0);', '    tl.fromTo("#d1-art .ic", { strokeDasharray: 1, strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 2.2, ease: "power2.inOut", stagger: 0.12 }, 0.2);',
                    '    tl.fromTo("#d1-art", { scale: 1.08 }, { scale: 1, duration: 6.5, ease: "none" }, 0);',
                    up("#d1-e", 0.3), '    tl.fromTo("#d1-t", { opacity: 0.35, y: 20 }, { opacity: 1, y: 0, duration: 1.2, ease: "expo.out" }, 0.1);', up("#d1-b", 1.6), up("#d1-chips .chip", 2.2, 0.15)])
    return scene("d1", 1920, 1080, css, body, js, "dark", enter=False)


def head_lines(hl, max_px, width, lines=3, cls="gr"):
    """(size, html) of a big headline on up to `lines` lines, its accent starting a line of its own where that costs no more than
    a fifth of the size: '달라도 한 / 번에' split a phrase in two."""
    px = wrap_fit(plain(hl), max_px, width, lines)
    a, b = (x.strip() for x in (hl + "|").split("|")[:2])
    if a and b:
        two = f'{E(a)}<br /><span class="{cls}">{E(b)}</span>'
        for q in range(int(max_px), int(px * .8), -2):
            if line_count(a, q, width) + line_count(b, q, width) <= lines:
                rest, _, last = b.rpartition(" ")
                one = min(fit(a, max_px, width * .98), fit(b, max_px, width * .98))
                if rest and len(last) <= 3 and line_count(b, q, width) == 2 and fit(rest, q, width * 1.08) == q and one >= 64:
                    return one, two  # its last word would stand alone (widths are estimates, hence 1.08): one line each, a little smaller
                return q, two
    return px, grad_text(hl, cls)


def d2(c, pal, d):
    hpx, hhtml = head_lines(c["headline"], 104, 760)
    ics = chip_icons(c["chips"][:4])
    rows = "".join(f'<div class="row" id="d2-r{i}"><div class="ic" style="width: 72px; height: 72px; border-radius: 22px">{icon(ics[i], 44, "url(#d2-lg)", 6)}</div>'
                   f'<div><b>{E(ch["v"])}<em>{E(ch.get("u", ""))}</em></b><small>{E(ch["k"])}</small></div></div>' for i, ch in enumerate(c["chips"][:4]))
    a1, a2, a3 = pal
    body = f"""{grad_defs("d2-lg", darken(a1, 0.3), darken(a3, 0.2))}
      <div style="position: absolute; left: 160px; top: 200px; width: 790px; min-height: 690px; display: flex; flex-direction: column; justify-content: center">
        <div class="eye" id="d2-e">발명 개요</div>
        <div class="h" id="d2-t" style="margin-top: 26px; font-size: {hpx}px">{hhtml}</div>
        <div class="sub" id="d2-b" style="margin-top: 36px">{E(c["process"].get("note", ""))}</div>
      </div>
      <div class="card" id="d2-card" style="position: absolute; left: 1010px; top: 200px; width: 750px; padding: 44px 50px">
        <div style="font-size: 30px; font-weight: 700; color: #5d6862; margin-bottom: 8px">핵심 사양</div>{rows}</div>"""
    css = d_css(pal) + """
    .row { display: flex; align-items: center; gap: 24px; padding: 22px 0; border-bottom: 1px solid #e3e8e1; }
    .row:last-child { border: 0; }
    .row b { display: block; font-size: 46px; font-weight: 800; letter-spacing: -0.03em; white-space: nowrap; }
    .row b em { letter-spacing: 0; font-style: normal; font-size: 28px; font-weight: 600; margin-left: 6px; color: #5d6862; }
    .row small { display: block; font-size: 28px; color: #5d6862; font-weight: 600; margin-top: 2px; }"""
    js = "\n".join([up("#d2-e", 0.3), up("#d2-t", 0.45), up("#d2-b", 1.1), pop("#d2-card", 0.6), up(".row", 1.1, 0.3, 0.7, 24), '    tl.to("#d2-in", { scale: 1.025, duration: 6.5, ease: "none" }, 1);',
                    *spotlight("#d2-r{i} .ic", c["chips"][:4], 2.9, d - 0.6, f'scale: 1.14, backgroundColor: "{rgba(a2, 0.5)}"', f'scale: 1, backgroundColor: "{rgba(a2, 0.16)}"'),
                    *spotlight("#d2-r{i}", c["chips"][:4], 2.9, d - 0.6, "x: 16", "x: 0")])
    return scene("d2", 1920, 1080, css, body, js, "light")


def d3(c, pal, d):
    steps = c["process"]["steps"][:6]
    n = len(steps)
    span = 1640 / n
    # step names share one size, fitted to the widest so a space-free 9em name stays on one line at six steps; at the
    # 28px type floor a name a few px too wide splits evenly (even_wrap) instead of leaving its last syllable alone
    tt = max(28, min(fit(st["n"], 34, span - 24) for st in steps))
    nodes = "".join(f'<div class="tn{" k" if i == n - 1 else ""}{"" if st["big"] else " nv"}" id="d3-n{i}" style="left: {span * (i + 0.5):.0f}px; width: {span - 20:.0f}px; margin-left: -{(span - 20) / 2:.0f}px">'
                    f'<div class="y">{E(st["big"])}<small>{E(st.get("u", ""))}</small></div><div class="dt">{icon(process_icon(c, st), 50, "currentColor", 5)}</div>'
                    f'<div class="tt">{even_wrap(st["n"], tt, span - 24)}</div><div class="dd">{E(st["d"])}</div></div>'
                    for i, st in enumerate(steps))
    a1, a2, _ = pal
    xs = [140 + span * (i + 0.5) for i in range(n)]
    lines = min(4, max(line_count(st["d"], 28, span - 20) for st in steps))
    dy = 0 if sum(bool(temp_range(st)) for st in steps) > 1 else 110  # no profile below the steps: title and steps sit around the frame's middle
    zoom = walk_zoom(n, 440 + dy, 750 + 41 * lines + dy)
    T = [0.9 + i * (4.3 / (n - 1) if zoom > 1 else 6.6 / n) for i in range(n)]
    back = T[-1] + 0.95  # the camera pulls back once the last step is told; the temperature line is drawn then, under all of them
    prof_html, prof_js = temp_profile("d3", steps, xs, 820, 140, [back + 0.5 + i * (1.6 / n) for i in range(n)] if zoom > 1 else T, a1, "rgba(255,255,255,0.18)", caption="#a9b8ad", glide=min(0.7, 1.5 / n) if zoom > 1 else 0.7)
    body = f"""
      <div style="position: absolute; left: 0; right: 0; top: {150 + dy}px; text-align: center">
        <div class="eye" id="d3-e">기술 핵심</div>
        <div class="h" id="d3-t" style="margin-top: 20px; font-size: 76px; color: #fff">{grad_text(c["process"]["title"])}</div>
      </div>
      <div id="d3-cam" style="position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; transform-origin: 0 0" data-layout-allow-overflow>
      <div style="position: absolute; left: 140px; top: {470 + dy}px; width: 1640px; height: 420px"><div class="ln"><i id="d3-fill"></i></div></div>
      <div style="position: absolute; left: 140px; top: {470 + dy}px; width: 1640px; height: 420px">{nodes}</div></div>"""
    css = d_css(pal) + f"""
    .ln {{ position: absolute; left: 0; right: 0; top: 130px; height: 4px; border-radius: 2px; background: rgba(255, 255, 255, 0.12); overflow: hidden; }}
    .ln i {{ position: absolute; inset: 0; background: linear-gradient(90deg, {a1}, {a2}); transform-origin: 0% 50%; transform: scaleX(0); }}
    .tn {{ position: absolute; top: 0; text-align: center; }}
    .tn .y {{ height: 80px; font-family: Outfit, Pretendard; font-size: {fit(max((s["big"] for s in steps), key=len), 46, max(160, span - 40))}px; font-weight: 800; color: {a1}; white-space: nowrap; }}
    .tn .y small {{ letter-spacing: 0; font-size: 28px; margin-left: 4px; }}
    .tn.nv {{ top: 64px; }}  /* no figure over the icon: the panel starts at the icon instead of wrapping an empty line */
    .tn.nv .y {{ height: 16px; }}
    .tn .dt {{ width: 88px; height: 88px; box-sizing: border-box; border-radius: 50%; margin: 8px auto 0; background: #0c2216; border: 4px solid {a1}; color: {a1}; display: flex; align-items: center; justify-content: center; }}
    .tn.k .dt {{ background: {a1}; color: #08190f; box-shadow: 0 0 30px {a1}; }}
    .tn .tt {{ font-size: {tt}px; font-weight: 700; margin-top: 22px; letter-spacing: -0.03em; color: #fff; }}
    .tn .dd {{ font-size: 28px; color: #a9b8ad; margin-top: 12px; line-height: 1.45; }}"""
    body += prof_html
    js = prof_js + [up("#d3-e", 0.3), up("#d3-t", 0.45), f'    tl.fromTo("#d3-fill", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {T[-1] - 0.6:.2f}, ease: "none" }}, 0.9);']
    js += [up(f"#d3-n{i}", t, 0, 0.8, 30) for i, t in enumerate(T)]
    if prof_html and zoom > 1:
        js.append(f'    tl.fromTo("#d3-prof", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, {back + 0.4:.2f});')
    js += camera_walk("#d3-cam", xs, T, zoom, 440 + dy, back)
    js += [f'    tl.fromTo("#d3-n{i} .ic", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.8, ease: "power2.out", stagger: 0.05 }}, {t + 0.15:.2f});' for i, t in enumerate(T)]
    # a lit panel wraps the step as it is reached and moves on with the line's fill. It is opaque and stacked between the line and
    # the steps, so the line passes behind the card instead of across it
    js.append(step_ring([f"d3-n{i}" for i in range(n)], [T[0] + 0.3] + [t + 0.05 for t in T[1:]], c["process"].get("carrier", ""), a1,
                        f"linear-gradient(100deg, {a1}, {a2})", 18, 28, panel=f"background:linear-gradient({rgba(a1, 0.08)},{rgba(a1, 0.08)}),#0c2216;box-shadow:0 0 40px {rgba(a1, 0.18)}",
                        behind=True, tag_fg="#08190f"))
    return step_mark(scene("d3", 1920, 1080, css, body, "\n".join(js), "dark"), T)


def d4(c, pal, d):
    if optscenes.blueprint_on(c):
        return optscenes.blueprint("d4", c, d)
    a1, a2, a3 = pal
    pr = c["proof"]
    css = d_css(pal) + f"""
    .bigstat {{ font-family: Outfit, Pretendard; font-size: 150px; font-weight: 800; letter-spacing: -0.05em; line-height: 1; white-space: nowrap; }}
    .crow {{ display: grid; grid-template-columns: 250px 1fr 170px; align-items: center; gap: 26px; margin: 22px 0; }}
    .crow .nm {{ font-size: 30px; font-weight: 700; letter-spacing: -0.02em; }}
    .crow .bar {{ height: 54px; border-radius: 16px; background: #eef2ec; position: relative; overflow: hidden; }}
    .crow .bar i {{ position: absolute; left: 0; top: 0; bottom: 0; width: 100%; border-radius: 16px; transform-origin: 0% 50%; transform: scaleX(0); background: #c9d3c6; }}
    .crow.hi .bar i {{ background: linear-gradient(90deg, {a1}, {a2}); }}
    .crow .v {{ font-family: Outfit, Pretendard; font-size: 44px; font-weight: 800; text-align: right; white-space: nowrap; }}
    .crow.two {{ grid-template-columns: 1fr auto; gap: 18px 26px; margin: 0 0 48px; }}
    .crow.two:last-child {{ margin-bottom: 0; }}
    .crow.two .nm {{ font-size: 36px; }}
    .crow.two .bar {{ grid-column: 1 / -1; grid-row: 2; height: 84px; border-radius: 20px; }}
    .crow.two .bar i {{ border-radius: 20px; }}
    .crow.two .v {{ font-size: 60px; line-height: 1; }}
    .crow.three {{ margin-bottom: 36px; gap: 14px 26px; }}
    .crow.three .bar {{ height: 60px; }}
    .crow.three .v {{ font-size: 48px; }}
    .pl {{ display: flex; align-items: center; gap: 22px; padding: 18px 0; border-bottom: 1px solid #e3e8e1; }}
    .pl b {{ min-width: 64px; height: 56px; padding: 0 12px; border-radius: 28px; background: {darken(a2, 0.3)}; color: #fff; font-size: 28px; text-align: center; line-height: 56px; }}
    .pl b.dot {{ min-width: 20px; width: 20px; height: 20px; padding: 0; margin: 0 22px; background: linear-gradient(135deg, {a1}, {a3}); }}
    .pl .n {{ font-size: 36px; font-weight: 700; white-space: nowrap; }}
    .pl .s {{ font-size: 28px; color: #5d6862; white-space: nowrap; }}"""
    if pr.get("kind") == "anatomy":
        wh = _dims(os.path.join(ROOT, "data", "patents", c["appno"], pr["figure"]))
        side = 700 if not wh or wh[0] / wh[1] < 1.15 else 860  # a wide drawing gets a wider plate: it is the width that holds it back
        fh = 700 if side == 700 else max(560, min(700, round(side * wh[1] / wh[0])))
        fx, lx = (140, 990) if side == 700 else (100, 1080)
        fm_html, fm_js = fig_markers(c, pr, "d4", (30, 70, side, fh), 1.4, 0.7)
        parts = "".join(f'<div class="pl" id="d4-p{i}">' + (f'<b>{E(str(p["ref"]))}</b>' if p.get("ref") else '<b class="dot"></b>')
                        + f'<div><div class="n">{E(p["n"])}</div><div class="s">{E(p["d"])}</div></div></div>' for i, p in enumerate(pr["parts"][:6]))
        body = f"""
      <div class="card" id="d4-ph" style="position: absolute; left: {fx}px; top: {140 + (700 - fh) // 2}px; width: {side + 60}px; height: {fh + 100}px; overflow: hidden; background: #fff">
        <img id="d4-img" src="assets/fig/{E(pr["figure"])}" alt="{E(pr.get("figcap", "도면"))}" style="position: absolute; left: 30px; top: 70px; width: {side}px; height: {fh}px; object-fit: contain" />{fm_html}
        <div style="position: absolute; left: 30px; top: 26px; font-size: 28px; font-weight: 700; color: #5d6862">{E(pr.get("figcap", "대표 도면"))}</div></div>
      <div style="position: absolute; left: {lx}px; top: 150px; width: {1820 - lx}px">
        <div class="eye" id="d4-e">{E(pr.get("eyebrow", "ANATOMY"))}</div>
        <div class="h" id="d4-t" style="margin-top: 18px; font-size: 66px">{grad_text(pr.get("title", "핵심 |구성"))}</div>
        <div style="margin-top: 26px">{parts}</div></div>
      <div class="foot2" style="left: {lx}px">{E(c.get("source", ""))}</div>"""
        js = [pop("#d4-ph", 0.3), '    tl.fromTo(["#d4-img", "#d4-fm"], { scale: 1 }, { scale: 1.07, duration: 13, ease: "none" }, 0.4);',
              up("#d4-e", 0.5), up("#d4-t", 0.65), up(".pl", 1.4, 0.7, 0.7, 24)]
        js = js + fm_js
        return scene("d4", 1920, 1080, css, body, "\n".join(js), "light")
    items = pr["items"][:3]
    k = len(items)
    T = reading_starts(0.4, d - 0.6, items[:k])
    blocks, js = beat_mark(T), []
    was = None  # the shares the bars stand at, for a chart that stays on into the next result
    for i, it in enumerate(items):
        big = it["big"]
        bars = fit_bars(it.get("bars"), 4)
        keep = same_chart(items, i)
        gap = ""
        if bars:
            mx = bar_max(it, bars)
            shares = [max(0.01, min(1, br["v"] / mx)) for br in bars]
            until = (T[i + 1] if i + 1 < k else d) - 0.1
            gj, gap, gjs = bar_gap(f"d4-g{i}", it, bars, shares, T[i] + (1.5 if keep else 2.3), until, darken(a2, 0.3))
            js += gjs
            two = len(bars) <= 3  # few bars: the name over a wide bar, so the card fills its side of the scene
            rows = "".join(f'<div class="crow{(" two" if len(bars) <= 2 else " two three") if two else ""}{" hi" if br.get("hi") else ""}"><div class="nm">{E(br["l"])}</div><div class="bar"><i id="d4-f{i}-{j}"></i>{gap if j == gj else ""}</div><div class="v">{E(br.get("t", ""))}</div></div>'
                           for j, br in enumerate(bars[:4]))
            right = f'<div class="card" style="position: absolute; left: 980px; top: {(290 if len(bars) <= 2 else 260) if two else 310}px; width: 800px; padding: {"52px 56px" if two else "44px 50px"}">{rows}</div>'
            js += [bar_grow(f"#d4-f{i}-{j}", shares[j], was[j] if keep else None, bar_at(T[i] + 0.8, j, bars), T[i] + 0.05) for j in range(len(bars))]
            if keep:
                js.append(f'    tl.fromTo("#d4-r{i} .v", {{ opacity: 0, y: 26 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "expo.out", stagger: 0.1 }}, {T[i] + 0.35:.2f});')
            was = shares
        else:
            right = f'<div class="card" style="position: absolute; left: 1080px; top: 250px; width: 600px; height: 560px; display: flex; align-items: center; justify-content: center">{icon(proof_icon(items, i), 320, "url(#d4-lg)", 3)}</div>'
        ls, lab = delta_label(it, gap, 64, 760, darken(a2, 0.3), shrink=False)
        blocks += f"""
      <div class="blk" id="d4-k{i}">
        <div class="lt" id="d4-l{i}" style="position: absolute; left: 160px; top: 310px; width: 760px">
          <div class="eye">{E(pr.get("eyebrow", "PERFORMANCE"))}</div>
          <div class="bigstat gr" style="margin-top: 18px; font-size: {fit(big + it.get("u", ""), 150, 700)}px"><span id="d4-n{i}">{E(big)}</span><span style="font-size: 0.4em; letter-spacing: 0; margin-left: {0.2 if it.get("u") else 0}em">{E(it.get("u", ""))}</span></div>
          <div class="h" style="margin-top: 26px; font-size: {ls}px">{lab}</div>
          <div class="sub" style="margin-top: 22px">{E_br(it.get("s", ""))}</div>
        </div><div class="rt" id="d4-r{i}">{right}</div></div>"""
        js += item_swap("d4", i, T, keep)
        js.append(count(f"d4-n{i}", big, T[i]))
        js.append(f'    tl.fromTo("#d4-k{i} .ic", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 1.4, ease: "power2.inOut" }}, {T[i] + 0.4:.2f});' if not bars else "")
    body = f"""{grad_defs("d4-lg", darken(a1, 0.3), darken(a3, 0.2))}{blocks}<div class="foot2" id="d4-src">{E(c.get("source", ""))}</div>"""
    css += "\n    .blk, .rt { position: absolute; inset: 0; }" + ITEM_CSS
    js.append(up("#d4-src", 0.7, dist=16) if c.get("source") else "")
    return scene("d4", 1920, 1080, css, body, "\n".join(x for x in js if x), "light")


def df(c, pal, d):
    """Spec figures on mint glass cards; the card in focus lifts, the rest stay quiet. Steps as pictogram cards without figures."""
    a1, a2, a3 = pal
    figs = row_figures(c)
    boxes = fig_boxes(len(figs) or min(6, len(c["process"]["steps"])), 150, 340, 1620, 600, 26)
    pw, facts, kcss = lone_tall(figs, 516, 12, 560), "", ""
    if pw:  # one drawing that is not wide: its card hugs it and the key figures stand beside it
        pw, x0 = pw + 36, (1920 - pw - 36 - 90 - 800) // 2
        boxes = [(x0, 340, pw, 600)]
        facts, kcss = key_facts(c, (x0 + pw + 90, 340, 800, 600), "rgba(19, 38, 28, 0.14)", "#4f5b55", "gr", 72)
    if figs:
        cells = "".join(f'<div class="fg card" id="df-c{i}" style="left: {x:.0f}px; top: {y:.0f}px; width: {w:.0f}px; height: {h:.0f}px">'
                        f'<div class="im"><img src="assets/fig/{E(f["file"])}" alt="명세서 도면 {i + 1}" /></div><div class="cp">{fig_cap(f, i, w - 56, 28, " · ")}</div></div>'
                        for i, (f, (x, y, w, h)) in enumerate(zip(figs, boxes)))
    else:
        cells = "".join(f'<div class="fg card" id="df-c{i}" style="left: {x:.0f}px; top: {y:.0f}px; width: {w:.0f}px; height: {h:.0f}px">'
                        f'<div class="im" style="display: flex; align-items: center; justify-content: center">{icon(process_icon(c, st), min(200, w * 0.5, h * 0.55), "url(#df-lg)", 3)}</div>'
                        f'<div class="cp"><b>0{i + 1}</b> · {E(st["n"])}</div></div>' for i, (st, (x, y, w, h)) in enumerate(zip(c["process"]["steps"], boxes)))
    body = f"""{grad_defs("df-lg", darken(a1, 0.3), darken(a3, 0.2))}
      <div style="position: absolute; left: 0; right: 0; top: 140px; text-align: center">
        <div class="eye" id="df-e">{"FROM THE SPECIFICATION" if figs else "AT A GLANCE"}</div>
        <div class="h" id="df-t" style="margin-top: 18px; font-size: 72px">{'명세서 <span class="gr">도면</span>으로 보는 기술' if figs else '공정 <span class="gr">한눈에</span> 보기'}</div></div>{cells}{facts}"""
    css = d_css(pal) + kcss + """
    .fg { position: absolute; border-radius: 30px; }
    .fg .im { position: absolute; left: 18px; right: 18px; top: 18px; bottom: 66px; border-radius: 20px; background: #fff; overflow: hidden; }
    .fg img { position: absolute; inset: 12px; width: calc(100% - 24px); height: calc(100% - 24px); object-fit: contain; }
    .fg .cp { position: absolute; left: 28px; bottom: 18px; font-size: 28px; font-weight: 600; color: #4f5b55; white-space: nowrap; }
    .fg .cp b { color: #13261c; }"""
    k = len(boxes)
    first = max(1.9, 1.75 + 0.18 * (k - 1))  # every card has landed before the first one lifts
    step = (d - 0.7 - first) / k
    js = [up("#df-e", 0.3), up("#df-t", 0.45), up(".fg", 0.8, 0.18, 0.9, 40),
          f'    tl.fromTo(".fg .im > *", {{ scale: 0.94 }}, {{ scale: 1, duration: {d - 0.8:.1f}, ease: "power1.out" }}, 0.8);',
          '    tl.fromTo(".fg .ic", { strokeDasharray: 1, strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.2, ease: "power2.inOut", stagger: 0.04 }, 1.0);']
    if pw:
        js.append(up(".kf", 1.0, 0.22, 0.7, 24))
    for i in range(k):
        t = first + i * step
        js.append(f'    tl.to("#df-c{i}", {{ y: -16, boxShadow: "0 50px 110px rgba(20, 60, 30, 0.22)", duration: 0.5, ease: "expo.out" }}, {t:.2f});')
        if i < k - 1:
            js.append(f'    tl.to("#df-c{i}", {{ y: 0, boxShadow: "0 30px 80px rgba(20, 60, 30, 0.10)", duration: 0.5, ease: "expo.inOut" }}, {t + step - 0.05:.2f});')
    return scene("df", 1920, 1080, css, body, "\n".join(js), "light")


def d5(c, pal, d):
    f = c["features"]
    six = f["tiles"][:6]
    art = tile_art(c, six) if all(fit(t["l"], 30, 340) == 30 for t in six) else []  # a picture in the corner, where the label leaves room for it
    tiles = "".join(f'<div class="tile card" id="d5-t{i}"><small>{E(t["l"])}</small><b class="gr" style="font-size: {fit(t["v"], 60, 340 if art else 440)}px">{E(t["v"])}</b><span>{E(t["s"])}</span>'
                    f'{f"<i>{icon(art[i], 88, darken(pal[1], 0.1), 5)}</i>" if art else ""}</div>' for i, t in enumerate(six))
    body = f"""
      <div style="position: absolute; left: 0; right: 0; top: 140px; text-align: center">
        <div class="eye" id="d5-e">HIGHLIGHTS</div>
        <div class="h" id="d5-t" style="margin-top: 18px; font-size: 76px">{grad_text(f.get("title", "핵심 |특장점"))}</div></div>
      <div style="position: absolute; left: 150px; top: 390px; width: 1620px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 26px">{tiles}</div>"""
    css = d_css(pal) + """
    .tile i { position: absolute; right: 32px; top: 32px; }
    .tile { position: relative; padding: 34px 38px; border-radius: 30px; outline: 5px solid rgba(255, 255, 255, 0); }
    .tile small { display: block; font-size: 30px; color: #5d6862; font-weight: 700; }
    .tile b { display: block; margin-top: 10px; font-family: Outfit, Pretendard; font-weight: 800; letter-spacing: -0.04em; white-space: nowrap; }
    .tile span { display: block; font-size: 28px; color: #5d6862; margin-top: 8px; white-space: nowrap; }"""
    js = "\n".join([up("#d5-e", 0.3), up("#d5-t", 0.45), up(".tile", 0.9, 0.22, 0.8, 30)]
                   + [draw(f"#d5-t{i} .ic", 1.1 + i * 0.22) for i in range(len(art))]
                   + spotlight("#d5-t{i}", f["tiles"][:6], 2.9, d - 0.7, f'y: -10, outlineColor: "{darken(pal[1], 0.1)}"', 'y: 0, outlineColor: "rgba(255, 255, 255, 0)"')
                   + ['    tl.to("#d5-in", { scale: 1.02, duration: 6, ease: "none" }, 1);'])
    return scene("d5", 1920, 1080, css, body, js, "light")


def d6(c, pal, d):
    a1, a2, a3 = pal
    apps = c["apps"][:5]
    cards = "".join(f'<div class="uc card" id="d6-c{i}"><div class="ic" style="width: 144px; height: 144px; border-radius: 40px">{icon(ap["icon"], 92, "url(#d6-lg)", 5)}</div>'
                    f'<h4>{E(ap["n"])}</h4><p>{E_br(ap["s"])}</p>' + ('<em>특허 청구항</em>' if ap.get("claim") else "") + '</div>' for i, ap in enumerate(apps))
    body = f"""{grad_defs("d6-lg", darken(a1, 0.3), darken(a3, 0.2))}
      <div style="position: absolute; left: 0; right: 0; top: 140px; text-align: center">
        <div class="eye" id="d6-e">활용 분야</div>
        <div class="h" id="d6-t" style="margin-top: 18px; font-size: 76px">기술이전 시 <span class="gr">활용분야</span></div></div>
      <div style="position: absolute; left: 150px; top: 380px; width: 1620px; display: grid; grid-template-columns: repeat({len(apps)}, 1fr); gap: 24px">{cards}</div>"""
    css = d_css(pal) + f"""
    .uc {{ padding: 38px 30px 38px 32px; min-height: 460px; position: relative; outline: 5px solid rgba(255, 255, 255, 0); }}
    .uc h4 {{ font-size: {min(fit(ap["n"], 40, (1620 - 24 * (len(apps) - 1)) / len(apps) - 60) for ap in apps)}px; font-weight: 700; letter-spacing: -0.03em; margin-top: 30px; white-space: nowrap; }}
    .uc p {{ font-size: 28px; color: #5d6862; line-height: 1.5; margin-top: 14px; }}
    .uc em {{ position: absolute; left: 32px; bottom: 30px; font-style: normal; font-size: 28px; font-weight: 700; color: {darken(a2, 0.38)}; }}"""
    js = "\n".join([up("#d6-e", 0.3), up("#d6-t", 0.45), up(".uc", 0.9, 0.25, 0.8, 30),
                    '    tl.fromTo(".uc .ic path, .uc .ic circle, .uc .ic ellipse, .uc .ic rect, .uc .ic line", { strokeDasharray: 1, strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1, ease: "power2.out", stagger: 0.04 }, 1.1);']
                   + spotlight("#d6-c{i}", apps, 0.9 + 0.25 * len(apps) + 0.7, d - 0.7, f'y: -10, outlineColor: "{darken(a2, 0.1)}"', 'y: 0, outlineColor: "rgba(255, 255, 255, 0)"')
                   + ['    tl.to("#d6-in", { scale: 1.02, duration: 6.5, ease: "none" }, 1);'])
    return scene("d6", 1920, 1080, css, body, js, "light")


def d7(c, pal, d):
    a1, a2, a3 = pal
    chips = [(contact_label(c), contact(c)), (c.get("patlabel", "등록특허"), c["regno"])]
    ch = "".join(f'<div class="pc" id="d7-c{i}"><span>{E(k)}</span><b>{E(v)}</b></div>' for i, (k, v) in enumerate(chips))
    hl = holder_line(c)  # "" (branding.holder "") drops the line
    hold = f'<div id="d7-m" style="margin-top: 40px; font-size: 30px; font-weight: 600; color: #cfd8d1">{E(hl)}</div>' if hl else ""
    body = f"""
      <div style="position: absolute; left: 0; right: 0; top: 200px; text-align: center">
        <div class="eye" id="d7-e">{E(c["institute"])}</div>
        <div class="h" id="d7-t" style="margin-top: 22px; font-size: 100px; color: #fff"><span class="gr" style="font-family: Outfit, Pretendard; font-weight: 800">{plain(c["name"])}</span></div>
        <div class="sub" id="d7-s" style="margin-top: 18px; font-size: 42px">{E(c["sub"])}</div>
        <div id="d7-chips" style="display: flex; justify-content: center; gap: 22px; margin-top: 56px">{ch}</div>{hold}
        <div id="d7-f" style="margin-top: 54px; font-size: 28px; color: #9fb0a3">{E(disclaimer(c))}</div></div>"""
    css = d_css(pal) + """
    .pc { padding: 28px 36px; border-radius: 28px; background: rgba(255, 255, 255, 0.08); border: 1px solid rgba(255, 255, 255, 0.16); color: #fff; min-width: 380px; text-align: left; }
    .pc span { display: block; font-size: 28px; color: #b7c7ba; }
    .pc b { display: block; font-size: 42px; font-weight: 800; letter-spacing: -0.03em; margin-top: 6px; white-space: nowrap; }"""
    js = "\n".join([up("#d7-e", 0.3), blurin("#d7-t", 0.5, 1.2), up("#d7-s", 1.1), up(".pc", 1.5, 0.2, 0.8, 30)] + ([up("#d7-m", 2.1)] if hl else []) + [up("#d7-f", 2.4)] + call_ring("#d7-c0", pal[0], 3.0, d - 0.9))
    return scene("d7", 1920, 1080, css, body, js, "dark")


# ======================================================================= E
# E is D in a second colour theme: the same eight scenes and timing, the mint greys swapped for navy and neutral ones.
# (Until 2026-12 E was a separate seven-scene template; its scenes repeated D's card, grid and ending structure.)
NAVY = {"#08190f": "#0b1326", "#0c2216": "#131d38", "#eef5f0": "#f3f5f9", "#eef6f1": "#f2f5fa", "#13261c": "#131a2b",
        "#5d6862": "#5b6272", "#a9b8ad": "#a4acba", "#e3e8e1": "#e3e6ec", "#eef2ec": "#eef0f4", "#e9f0ea": "#e9edf4",
        "#cfd8d1": "#cfd5df", "#c9d3c6": "#c8cdd8", "#b7c7ba": "#b5bdcb", "#9fb0a3": "#9ea7b7", "#8fa093": "#8d96a6",
        "#6b7570": "#6a7180", "#4f5b55": "#4f5665", "rgba(20, 60, 30,": "rgba(20, 30, 60,",
        "rgba(76, 168, 118, 0.30)": "rgba(76, 110, 200, 0.30)", "rgba(120, 196, 156, 0.30)": "rgba(130, 160, 220, 0.26)"}
THEMES = {"E": NAVY}
_NAVY_RE = re.compile("|".join(re.escape(k) for k in NAVY))


def themed(html, tpl):
    """The D page in tpl's colour theme (D itself: unchanged). One pass, so a replaced colour is never replaced again."""
    return _NAVY_RE.sub(lambda m: THEMES[tpl][m.group(0)], html) if tpl in THEMES else html


# ======================================================================= F
F_SLOTS = [("f1", "f1-hook", 0.0, 4.5), ("f2", "f2-name", 4.0, 5.0), ("f3", "f3-steps", 8.5, 6.5),
           ("f4", "f4-proof", 14.5, 9.5), ("ff", "ff-figures", 23.5, 5.0), ("f5", "f5-points", 28.0, 5.5),
           ("f6", "f6-apps", 33.0, 4.5), ("f7", "f7-end", 37.0, 5.5)]


def f_css(pal):
    a, b, c = pal
    return f"""    .blk {{ background: #000; color: #fff; }}
    .nav {{ background: #131a2e; color: #fff; }}
    .wht {{ background: #f5f5f7; color: #111; }}
    .dep {{ background: linear-gradient(165deg, {darken(b, 0.5)}, {darken(b, 0.76)}); color: #fff; }}
    .t {{ position: absolute; left: 80px; right: 80px; text-align: center; font-weight: 800; letter-spacing: -0.035em; line-height: 1.18; }}
    .s {{ position: absolute; left: 80px; right: 80px; text-align: center; font-size: 34px; font-weight: 600; line-height: 1.45; }}
    .acc {{ color: {a}; }}
    .wht .acc {{ color: {darken(b, 0.35)}; }}
    .card {{ position: absolute; left: 90px; right: 90px; background: #fff; color: #111; border-radius: 40px; box-shadow: 0 30px 80px rgba(0, 0, 0, 0.18); }}"""


def f1(c, pal, d):
    hl = c["headline"]
    body = f"""
      <div class="t" id="f1-t" style="top: 480px; font-size: {wrap_fit(hl.replace("|", ""), 144, 880, 4)}px">{grad_text(hl, "acc")}</div>
      <div class="s" id="f1-s" style="top: 1170px; font-size: 48px; color: #b9b9c0">{E(c["sub"])}</div>"""
    js = "\n".join(['    tl.fromTo("#f1-t", { opacity: 0.3, scale: 1.06 }, { opacity: 1, scale: 1, duration: 0.6, ease: "expo.out" }, 0);', up("#f1-s", 1.4)])
    # the accent phrase stays on one line (it breaks only when it is wider than the frame)
    return scene("f1", 1080, 1920, f_css(pal) + "\n    #f1-t .acc { display: inline-block; }", body, js, "blk", enter=False)


def f2(c, pal, d):
    a, b, cc = pal
    name = c["name"]
    na, nb = (name.split("|", 1) + [""])[:2] if "|" in name else (name, "")
    body = f"""
      <div id="f2-ic" style="position: absolute; left: 390px; top: 340px; width: 300px; height: 300px; border-radius: 76px; background: linear-gradient(135deg, {darken(b, 0.1)}, {darken(cc, 0.2)}); display: flex; align-items: center; justify-content: center">{icon(c["hero"], 180, "#ffffff", 5)}</div>
      <div class="t" id="f2-n" style="top: 720px; font-family: Outfit, Pretendard; font-size: {min(fit(na, 220, 900), fit(nb, 220, 900))}px; line-height: 1.05">{E(na)}<br /><span class="acc">{E(nb)}</span></div>
      <div class="s" id="f2-s" style="top: 1290px; font-size: 44px; color: #b9c1d6">{E(c.get("patlabel", "등록특허"))} {E(c["regno"])}<br />{E(c["institute"])}</div>"""
    js = "\n".join([pop("#f2-ic", 0.35), '    tl.fromTo("#f2-ic .ic", { strokeDasharray: 1, strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1, ease: "power2.out", stagger: 0.08 }, 0.5);',
                    up("#f2-n", 0.8), up("#f2-s", 1.5), '    tl.to("#f2-ic", { y: -16, duration: 4.5, ease: "none" }, 0.5);'])
    return scene("f2", 1080, 1920, f_css(pal), body, js, "nav")


def f_title(tid, text, top, size=96, two=80):
    """A scene title on one line; one that would shrink below 72 px for it takes two lines instead, starting a little higher."""
    px = fit(plain(text), size, 920)
    if px < 72:
        px, top = max(px, wrap_fit(text.replace("|", ""), two, 920, 2)), top - 26
    return f'<div class="t" id="{tid}" style="top: {top}px; font-size: {px}px">{grad_text(text, "acc")}</div>'


def _step_measurement_in(note, big, unit):
    """Match the whole measurement, including qualifiers and ratio units. Ignore spacing
    between tokens, never inside a number ('5 0' is not '50')."""
    if not re.search(r"\d", big) or not (unit.strip() or ":" in big):
        return False
    tokens = re.findall(r"\d+(?:[.,]\d+)*|[A-Za-z]+|[가-힣]+|\S", big + " " + unit)
    pattern = r"\s*".join(map(re.escape, tokens))
    for match in re.finditer(pattern, note):
        # An endpoint, signed number, ratio component or shorter unit is not a repeat.
        left, right = note[:match.start()], note[match.end():]
        if re.search(r"(?:[\d./~∼～〜–—−±+<>=≤≥-]|\d\s*[:,])\s*$|[A-Za-z]$", left):
            continue
        if re.match(r"[\dA-Za-z²³µμ]|[.,]\d|\s*[:/~∼～〜–—−±%‰^⁻-]", right):
            continue
        return True
    return False


def step_line(st):
    """Show the original value and note unless the note already gives the full measurement."""
    big, unit, note = str(st.get("big") or ""), st.get("u") or "", st.get("d") or ""
    if not big or not note:
        return note or big + unit
    return note if _step_measurement_in(note, big, unit) else f"{big}{unit} · {note}"


def f3(c, pal, d):
    a, b, cc = pal
    steps = c["process"]["steps"][:6]
    rh = min(320, 1200 // len(steps))
    marks = [process_icon(c, st) for st in steps]  # the same picture down the whole list says nothing: numbers instead
    rows = ""
    for i, st in enumerate(steps):
        line = step_line(st)
        mark = icon(marks[i], 84, "#ffffff", 6) if len(set(marks)) > 1 or len(steps) < 3 else f'<em>{i + 1}</em>'
        rows += (f'<div class="ck" id="f3-r{i}" style="top: {i * rh}px"><i id="f3-b{i}">{mark}</i>'
                 f'<div><b style="font-size: {fit(st["n"], 64, 710)}px">{E(st["n"])}</b><span style="font-size: {fit(line, 42, 710)}px">{E(line)}</span></div></div>')
    body = f"""
      {f_title("f3-t", c["process"]["title"], 260)}
      <div style="position: absolute; left: 100px; right: 80px; top: 460px; height: {rh * len(steps)}px">{rows}</div>"""
    css = f_css(pal) + """
    .ck { position: absolute; left: 0; right: 0; height: 150px; display: flex; align-items: center; gap: 36px; }
    .ck i { width: 136px; height: 136px; flex: none; border-radius: 38px; background: #e4e4e8; display: flex; align-items: center; justify-content: center; }
    .ck svg, .ck em { opacity: 0; }
    .ck em { font-style: normal; font-size: 72px; font-weight: 800; line-height: 1; color: #fff; }
    .ck b { display: block; line-height: 1.25; font-weight: 800; letter-spacing: -0.03em; white-space: nowrap; }
    .ck span { display: block; line-height: 1.35; font-weight: 600; color: #6e6e73; white-space: nowrap; }"""
    js = [up("#f3-t", 0.3)]
    # rows come in 0.95 s apart; five or six rows are packed tighter so the last one is up by 3.7 s and holds ~2.7 s before
    # the scene ends: the check's read floor is 0.75 x (0.5 s + 0.3 s a word), 2.6 s for a full 18-character step line
    # with its value (10 words)
    gap = min(0.95, 2.9 / max(1, len(steps) - 1))
    for i in range(len(steps)):
        t = 0.8 + i * gap
        js.append(up(f"#f3-r{i}", t, 0, 0.6, 30))
        js.append(f'    tl.to("#f3-b{i}", {{ backgroundColor: "{darken(b, 0.25)}", duration: 0.3 }}, {t + 0.45:.2f});')
        js.append(f'    tl.to("#f3-b{i} > *", {{ opacity: 1, duration: 0.2 }}, {t + 0.5:.2f});')
    return step_mark(scene("f3", 1080, 1920, css, body, "\n".join(js), "wht"), [0.8 + i * gap for i in range(len(steps))])


def f4(c, pal, d):
    a, b, cc = pal
    pr = c["proof"]
    if pr.get("kind") == "anatomy":
        fm_html, fm_js = fig_markers(c, pr, "f4", (40, 40, 820, 740), 1.0, 0.45)
        parts = "".join('<div class="pr">' + (f'<b>{E(str(p["ref"]))}</b>' if p.get("ref") else '<b>•</b>') + f'<span style="font-size: {max(28, fit(p["n"], 44, 300))}px">{E(p["n"])}</span></div>' for p in pr["parts"][:6])
        pn = (len(pr["parts"][:6]) + 1) // 2
        body = f"""
      {f_title("f4-t", pr.get("title", "핵심 |구성"), 230, 84, 68)}
      <div class="card" id="f4-c" style="top: 410px; height: {820 + pn * 104 + 50}px">
        <img id="f4-img" src="assets/fig/{E(pr["figure"])}" alt="{E(pr.get("figcap", "도면"))}" style="position: absolute; left: 40px; top: 40px; width: 820px; height: 740px; object-fit: contain" />{fm_html}
        <div style="position: absolute; left: 50px; right: 40px; top: 820px; display: grid; grid-template-columns: 1fr 1fr; column-gap: 20px">{parts}</div></div>"""
        css = f_css(pal) + f"""
    .pr {{ display: flex; align-items: center; gap: 18px; height: 104px; font-weight: 800; white-space: nowrap; }}
    .pr b {{ min-width: 72px; height: 64px; padding: 0 12px; border-radius: 32px; background: {darken(b, 0.3)}; color: #fff; font-size: 36px; text-align: center; line-height: 64px; }}"""
        js = "\n".join([up("#f4-t", 0.3), pop("#f4-c", 0.5), '    tl.fromTo(["#f4-img", "#f4-fm"], { scale: 1 }, { scale: 1.06, duration: 7, ease: "none" }, 0.6);',
                        up(".pr", 1.0, 0.45, 0.5, 20)])
        js = js + "\n" + "\n".join(fm_js)
        return scene("f4", 1080, 1920, css, body, js, "dep")
    items = pr["items"][:3]
    k = len(items)
    T = reading_starts(0.7, d - 1.2, items)
    acc = darken(b, 0.25)
    most = max((len(fit_bars(it.get("bars"), 4) or []) for it in items), default=0)
    rh, y0 = 142, 580  # one bar's row, and where the rows begin inside the card
    ch = y0 + (max(rh * most, 330 if k > 1 or not most else 0)) + 110
    drop = max(0, min(130, (1230 - ch) // 2))  # a short card stands lower, so the frame is not empty under it
    blocks, js, was = beat_mark(T), [], None
    for i, it in enumerate(items):
        until = T[i + 1] if i + 1 < k else d - 0.5
        bars = fit_bars(it.get("bars"), 4)
        keep = same_chart(items, i)
        gap = ""
        rows = ""
        if bars:
            mx = bar_max(it, bars)
            shares = [max(0.01, min(1, br["v"] / mx)) for br in bars]
            gj, gap, gjs = bar_gap(f"f4-g{i}", it, bars, shares, T[i] + (1.2 if keep else 1.7), until - 0.1, acc, track=780)
            js += gjs
            for j, br in enumerate(bars):
                rows += (f'<div class="sr" style="top: {y0 + j * rh}px"><span style="font-size: {fit(br["l"], 40, 560)}px">{E(br["l"])}</span><em>{E(br.get("t", ""))}</em>'
                         f'<div class="tr"><i id="f4-f{i}-{j}" style="background: {darken(b, 0.2) if br.get("hi") else "#b8bcc2"}"></i>{gap if j == gj else ""}</div></div>')
                js.append(bar_grow(f"#f4-f{i}-{j}", shares[j], was[j] if keep else None, bar_at(T[i] + 0.5, j, bars), T[i] + 0.05, dur=1))
            was = shares
        else:
            rows = f'<div style="position: absolute; left: 310px; top: {y0}px; width: 280px; height: 280px; border-radius: 50%; background: {rgba(b, 0.12)}; display: flex; align-items: center; justify-content: center">{icon(proof_icon(items, i), 170, acc, 5)}</div>'
        ls, lab = delta_label(it, gap, 96, 920, "#ffffff", acc, px=40)
        blocks += (f'<div class="fi"><div class="lt" id="f4-l{i}"><div class="t" data-layout-allow-overflow style="top: -190px; left: -10px; right: -10px; color: #fff; font-size: {ls}px">{lab}</div>'
                   f'<div class="bg" style="font-size: {fit(it["big"] + it.get("u", ""), 200, 700)}px"><span id="f4-n{i}">{E(it["big"])}</span><small>{E(it.get("u", ""))}</small></div>'
                   f'<div class="sb" style="font-size: {fit_lines(it.get("s"), 42, 770)}px">{E_br(it.get("s", ""))}</div></div><div class="rt" id="f4-r{i}">{rows}</div></div>')
        js += item_swap("f4", i, T, keep, quick=k > 1)
        js.append(count(f"f4-n{i}", it["big"], T[i], 1.1))
    steps = ""
    if k > 1:  # a segment per result fills while that result is up
        w = (780 - 14 * (k - 1)) / k
        steps = "".join(f'<div class="sg" style="left: {60 + i * (w + 14):.0f}px; width: {w:.0f}px"><i id="f4-s{i}"></i></div>' for i in range(k))
        js += [f'    tl.fromTo("#f4-s{i}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {(T[i + 1] if i + 1 < k else d - 0.5) - T[i]:.2f}, ease: "none" }}, {T[i]:.2f});' for i in range(k)]
    body = f"""
      <div class="card" id="f4-c" style="top: {430 + drop}px; height: {ch}px">
        <div style="position: absolute; left: 60px; right: 60px; top: 60px; height: 340px; border-radius: 48px; background: {acc}"></div>
        {steps}{blocks}
        <div style="position: absolute; left: 60px; right: 60px; bottom: 42px; font-size: 30px; line-height: 1.3; color: #6e6e73">{E(c.get("source", ""))}</div></div>"""
    css = f_css(pal) + ITEM_CSS + f"""
    .fi, .fi .rt {{ position: absolute; inset: 0; }}
    .fi .bg {{ position: absolute; left: 60px; right: 60px; top: 60px; height: 340px; display: flex; align-items: center; justify-content: center; color: #fff; font-family: Outfit, Pretendard; font-weight: 800; letter-spacing: -0.04em; white-space: nowrap; }}
    .fi .bg small {{ letter-spacing: 0; font-size: 0.42em; margin: 0.5em 0 0 10px; }}
    .fi .sb {{ position: absolute; left: 60px; right: 60px; top: 436px; font-weight: 600; color: #55555a; line-height: 1.45; text-align: center; }}
    .sg {{ position: absolute; top: 28px; height: 8px; border-radius: 4px; background: #e6e6ea; overflow: hidden; }}
    .sg i {{ position: absolute; inset: 0; border-radius: 4px; background: {acc}; transform-origin: 0% 50%; }}
    .sr {{ position: absolute; left: 60px; right: 60px; height: 110px; }}
    .sr span {{ position: absolute; left: 0; top: 0; line-height: 56px; font-weight: 700; white-space: nowrap; }}
    .sr em {{ position: absolute; right: 0; top: 0; line-height: 56px; font-style: normal; font-size: 46px; font-weight: 800; white-space: nowrap; }}
    .sr .tr {{ position: absolute; left: 0; right: 0; top: 66px; height: 38px; border-radius: 19px; background: #ececf0; overflow: hidden; }}
    .sr .tr > i {{ position: absolute; inset: 0; border-radius: 19px; transform-origin: 0% 50%; transform: scaleX(0); }}"""
    js = [pop("#f4-c", 0.3)] + js + ['    tl.to("#f4-c", { y: -12, duration: %.1f, ease: "none" }, 1);' % (d - 1)]
    return scene("f4", 1080, 1920, css, body, "\n".join(x for x in js if x), "dep")


def ff(c, pal, d):
    """Two spec figures stacked as cards on the deep ground (pictogram cards when the spec has none)."""
    a, b, cc = pal
    figs = in_order(pick_figures(c, 2))
    items = figs or [{"icon": process_icon(c, st), "n": st["n"]} for st in c["process"]["steps"][:6]]
    cards = ""
    rows = -(-len(items) // 2)
    rh = 370 if rows > 2 else 570  # without figures: every step, two to a row
    for i, it in enumerate(items):
        top = 430 + i * 610
        inner = (f'<img src="assets/fig/{E(it["file"])}" alt="명세서 도면 {i + 1}" style="position: absolute; left: 30px; right: 30px; top: 28px; bottom: 88px; width: calc(100% - 60px); height: calc(100% - 116px); object-fit: contain" />'
                 if figs else f'<div style="position: absolute; inset: 0 0 60px; display: flex; align-items: center; justify-content: center">{icon(it["icon"], rh * 0.45, darken(b, 0.3), 4)}</div>')
        cap = fig_cap(it, i, 840, 36, " · ") if figs else f"{i + 1} · {E(it['n'])}"
        at = (f"top: {top}px; height: {570 if len(items) > 1 else 1100}px" if figs else
              f"top: {430 + (i // 2) * (rh + 30)}px; left: {322 if i == len(items) - 1 and i % 2 == 0 else 90 + (i % 2) * 465}px; right: auto; width: 435px; height: {rh}px")
        cards += f'<div class="card ffc" id="ff-c{i}" style="{at}">{inner}<div class="cp">{cap}</div></div>'
    body = f"""
      <div class="t" id="ff-t" style="top: 250px; font-size: 96px">{'명세서 <span class="acc">도면</span>' if figs else '공정 <span class="acc">한눈에</span>'}</div>{cards}"""
    css = f_css(pal) + """
    .ffc { overflow: hidden; }
    .ffc .cp { position: absolute; left: 0; right: 0; bottom: 24px; text-align: center; font-size: 36px; font-weight: 700; color: #55555a; white-space: nowrap; }"""
    js = "\n".join([up("#ff-t", 0.25), up(".ffc", 0.5, 0.3, 0.7, 50),
                    f'    tl.fromTo(".ffc img", {{ scale: 0.94 }}, {{ scale: 1, duration: {d - 0.5:.1f}, ease: "power1.out" }}, 0.5);' if figs else
                    '    tl.fromTo(".ffc .ic", { strokeDasharray: 1, strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.0, ease: "power2.out", stagger: 0.04 }, 0.7);'])
    return scene("ff", 1080, 1920, css, body, js, "dep")


def f5(c, pal, d):
    a, b, cc = pal
    tiles = c["features"]["tiles"][:6]
    art = tile_art(c, tiles)
    th = min(370, (1190 - 24 * ((len(tiles) + 1) // 2 - 1)) // max(1, (len(tiles) + 1) // 2))
    chips = "".join(f'<div class="pt" id="f5-p{i}" style="left: {(i % 2) * 472}px; top: {(i // 2) * (th + 24)}px; height: {th}px">{f'<i>{icon(art[i], 84, darken(b, 0.3), 5)}</i>' if art and th > 330 else ""}<b style="font-size: {fit(t["v"], 96, 370)}px">{E(t["v"])}</b><span style="font-size: {fit(t["l"], 48, 370)}px">{E(t["l"])}</span></div>'
                    for i, t in enumerate(tiles))
    body = f"""
      {f_title("f5-t", c["features"].get("title", "핵심 |특장점"), 260)}
      <div style="position: absolute; left: 76px; top: 450px; width: 928px; height: 1190px">{chips}</div>"""
    css = f_css(pal) + f"""
    .pt {{ position: absolute; width: 456px; border-radius: 44px; display: flex; flex-direction: column; justify-content: center; background: #fff; box-shadow: 0 16px 40px rgba(0, 0, 0, 0.06); padding: 0 40px; outline: 6px solid rgba(255, 255, 255, 0); outline-offset: -6px; }}
    .pt i {{ height: 84px; margin: -6px 0 20px -8px; }}
    .pt b {{ display: block; font-family: Outfit, Pretendard; font-weight: 800; color: {darken(b, 0.3)}; letter-spacing: -0.03em; white-space: nowrap; }}
    .pt span {{ display: block; font-weight: 700; margin-top: 18px; white-space: nowrap; }}"""
    js = "\n".join([up("#f5-t", 0.25), pop(".pt", 0.6, 0.22)]
                   + [draw(f"#f5-p{i} .ic", 0.8 + i * 0.22) for i in range(len(art) if th > 330 else 0)]
                   + spotlight("#f5-p{i}", tiles, 2.4, d - 0.6, f'scale: 1.015, outlineColor: "{darken(b, 0.2)}"', 'scale: 1, outlineColor: "rgba(255, 255, 255, 0)"'))
    return scene("f5", 1080, 1920, css, body, js, "wht")


def f6(c, pal, d):
    a, b, cc = pal
    apps = c["apps"][:5]
    rh = min(250, 1090 // max(1, len(apps)))
    rows = "".join(f'<div class="ap" id="f6-a{i}" style="top: {i * rh}px"><i>{icon(ap["icon"], 88, a, 5)}</i><div><b style="font-size: {fit(ap["n"], 64, 700)}px">{E(ap["n"])}</b>'
                   f'<span style="font-size: {fit(nobr(ap["s"]), 42, 700)}px">{E(nobr(ap["s"]))}</span></div></div>' for i, ap in enumerate(apps))
    body = f"""
      <div class="t" id="f6-t" style="top: 250px; font-size: 96px">기술이전 시<br /><span class="acc">활용분야</span></div>
      <div style="position: absolute; left: 100px; right: 80px; top: 560px; height: {rh * len(apps)}px">{rows}</div>"""
    css = f_css(pal) + """
    .ap { position: absolute; left: 0; right: 0; height: 160px; display: flex; align-items: center; gap: 36px; }
    .ap i { width: 150px; height: 150px; flex: none; border-radius: 42px; background: rgba(255, 255, 255, 0.08); border: 1px solid rgba(255, 255, 255, 0.16); display: flex; align-items: center; justify-content: center; }
    .ap b { display: block; line-height: 1.25; font-weight: 800; white-space: nowrap; }
    .ap span { display: block; line-height: 1.35; font-weight: 600; color: #b9c1d6; white-space: nowrap; }"""
    js = "\n".join([up("#f6-t", 0.25), up(".ap", 0.6, 0.2, 0.5, 30)]
                   + spotlight("#f6-a{i} i", apps, 1.9, d - 0.6, f'scale: 1.08, backgroundColor: "{rgba(a, 0.34)}"', 'scale: 1, backgroundColor: "rgba(255, 255, 255, 0.08)"'))
    return scene("f6", 1080, 1920, css, body, js, "nav")


def f7(c, pal, d):
    a, b, cc = pal
    body = f"""
      <div class="t" id="f7-n" style="top: 300px; font-family: Outfit, Pretendard; font-size: {fit(plain(c["name"]), 170, 900)}px">{plain(c["name"])}</div>
      <div class="s" id="f7-s" style="top: 540px; font-size: {wrap_fit(c["sub"], 72, 900, 2)}px; line-height: 1.3; font-weight: 700; color: #3a3a3f">{E(c["sub"])}</div>
      <div class="card" id="f7-c" style="top: 800px; padding: 60px 50px">
        <div class="rw"><span>{E(contact_label(c))}</span><b class="acc" style="font-size: {fit(contact(c), 84, 780)}px">{E(contact(c))}</b></div></div>
      <div class="s" id="f7-m" style="top: 1170px; font-size: 40px; color: #55555a">{E(c.get("patlabel", "등록특허"))} {E(c["regno"])}{"<br />" + E(holder_line(c)) if holder_line(c) else ""}</div>
      <div class="s" id="f7-d" style="top: 1350px; font-size: 36px; font-weight: 500; color: #6e6e73">{E(disclaimer(c))}</div>"""
    css = f_css(pal) + """
    .rw { display: flex; flex-direction: column; align-items: center; gap: 16px; }
    .rw span { font-size: 40px; font-weight: 700; color: #6e6e73; }
    .rw b { font-weight: 800; white-space: nowrap; }"""
    js = "\n".join([up("#f7-n", 0.25), up("#f7-s", 0.5), pop("#f7-c", 0.6), up("#f7-m", 0.8), up("#f7-d", 0.9)] + call_ring("#f7-c", darken(b, 0.2), 1.6, d - 0.9))
    return scene("f7", 1080, 1920, css, body, js, "wht")


TEMPLATES = {
    "D": (1920, 1080, 60.0, D_SLOTS, {"d1-hero": d1, "d2-split": d2, "d3-timeline": d3, "d4-results": d4, "df-figures": df, "d5-tiles": d5, "d6-uses": d6, "d7-end": d7}, "#08190f"),
    "F": (1080, 1920, 42.5, F_SLOTS, {"f1-hook": f1, "f2-name": f2, "f3-steps": f3, "f4-proof": f4, "ff-figures": ff, "f5-points": f5, "f6-apps": f6, "f7-end": f7}, "#000000"),
}


TEMPLATES["E"] = TEMPLATES["D"][:5] + (NAVY["#08190f"],)
PLANS = {}  # template → f(content) giving its TEMPLATES entry for that content, where the scenes depend on it (build_3d: L)


import versus  # noqa: E402  (it draws with this file's colours, so it comes after them)


def plan_for(tpl, c):
    """TEMPLATES[tpl] for this content: what stands in the place of its drawings' scene (a claim to quote, a moving picture of the key
    condition, the drawings as a blueprint) and, in J and K, the order of the middle scenes (variety)."""
    w, h, total, slots, scenes, bg = PLANS[tpl](c) if tpl in PLANS else TEMPLATES[tpl]
    if tpl in optscenes.QUOTES and optscenes.quote_on(c):
        qid, make = optscenes.QUOTES[tpl]
        total, slots = optscenes.slots_quote(c, total, slots, qid)
        scenes = {**scenes, f"{qid}-quote": make}
    elif tpl in versus.SCENES and versus.on(c):  # the usual way beside this one
        total, slots = versus.swap(c, total, slots)
        scenes = {**scenes, versus.FILE: versus.SCENES[tpl]}
    elif explain.on(c):  # a moving picture of the key condition, likewise
        total, slots = explain.swap(c, total, slots)
        scenes = {**scenes, explain.FILE: lambda c, pal, d: explain.scene(tpl, c, pal, d)}
    elif w > h and optscenes.sheet_figures(c):
        sid, f = next((s[0], s[1]) for s in slots if s[1].endswith("-figures"))
        scenes = {**scenes, f: lambda c, pal, d: optscenes.blueprint_figs(sid, c, d)}
    if tpl in "HIJK" and optscenes.blueprint_on(c):  # D, E and G ask for it in their own scene
        pid, pf = next((s[0], s[1]) for s in slots if s[1].endswith(("-proof", "-chart")))
        scenes = {**scenes, pf: lambda c, pal, d: optscenes.blueprint(pid, c, d)}
    if tpl in "JK":
        slots = variety.reorder(slots, variety.pick(c, "flow"))
    return w, h, total, slots, scenes, bg


def index(c, tpl):
    w, h, total, slots, _, bg = plan_for(tpl, c)
    hosts = "\n".join(
        f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{f}.html" data-start="{st}" data-duration="{du}" '
        f'data-track-index="{1 if i % 2 == 0 else 2}" data-track-kind="graphics" data-width="{w}" data-height="{h}" style="z-index: {i + 1}"></div>'
        for i, (sid, f, st, du) in enumerate(slots))
    sfx = "\n".join(
        f'      <audio id="sfx-{i}" class="clip" src="assets/sfx/whoosh-short.mp3" data-start="{st}" data-duration="0.55" data-track-index="{11 + i % 2}" data-volume="0.12"></audio>'
        for i, (_, _, st, _) in enumerate(slots) if i > 0)
    return f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={w}, height={h}" />
    <script src="assets/vendor/gsap.min.js"></script>
    <style>
{FONT}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {w}px; height: {h}px; overflow: hidden; background: {bg}; }}
      #root {{ position: relative; width: 100%; height: 100%; font-family: "Pretendard", "Outfit", sans-serif; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{w}" data-height="{h}">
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


def build(tpl, path):
    tpl = tpl.upper()
    c = clean_steps(json.load(open(path, encoding="utf-8")))
    w, h, total, slots, scenes, _ = plan_for(tpl, c)
    pal = PALETTES.get(c.get("palette", "blue"), PALETTES["blue"])
    slug = f'{int(c["order"]):03d}-{c["appno"]}'
    out = os.path.join(ROOT, "videos_" + tpl.lower(), slug)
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
        s = open(os.path.join(ROOT, "template", fn), encoding="utf-8").read().replace("__SLUG__", f"{slug}-{tpl.lower()}")
        open(os.path.join(out, fn), "w", encoding="utf-8").write(s)
    for sid, f, st, du in slots:
        open(os.path.join(out, "compositions", f + ".html"), "w", encoding="utf-8").write(themed(scenes[f](c, pal, du), tpl))
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(index(c, tpl))
    gsapjs.install(out, ROOT)  # the hash-checked GSAP beside index.html (CDN with integrity if it is missing)
    copy_figures(c, out)
    if tpl in ("D", "E", "F"):  # G/H/I (build_ghi) add their own, with their palette
        add_transitions(out, tpl, slots, total, w, h, pal[:2])
    print(slug, f"built ({tpl})")
    return out


if __name__ == "__main__":
    for p in sys.argv[2:]:
        build(sys.argv[1], p)
