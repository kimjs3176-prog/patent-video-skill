"""Template C: vertical 9:16 kinetic typography (full-bleed colour fields, giant type, beat cuts), 49.5 s (a few seconds more when a step or a drawing name needs it).

Usage: python -I tools/build_c.py data/content/<order>-<appno>.json [...]
Output: videos_c/<slug>/ ; same content JSON as template A.
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explain  # noqa: E402
import gsapjs  # noqa: E402
from build import beat_mark, reading_starts, clear_scenes, contact, contact_label, disclaimer, holder_line, E, E_br, PALETTES, ROOT, fit, fit_lines, wrap_fit  # noqa: E402
from figtext import caption  # noqa: E402
from icons import icon  # noqa: E402
from build import count_js as build_count  # noqa: E402
from visuals import proof_icon, tile_icons, ITEM_CSS, spotlight, call_ring, bar_gap, bar_max, delta_label, nobr, fit_bars, fig_markers, bar_at, add_transitions, clean_steps, copy_figures, in_order, pick_figures, process_icon, process_icons  # noqa: E402

W, H = 1080, 1920
DARK, PAPER = "#0d0d12", "#f3efe6"
SLOTS = [("c1", "c1-hook", 0.0, 5.0), ("c2", "c2-headline", 4.6, 4.4), ("c3", "c3-process", 8.6, 9.5),
         ("c4", "c4-proof", 17.7, 10.0), ("cf", "cf-figures", 27.3, 4.9), ("c5", "c5-features", 31.8, 8.5),
         ("c6", "c6-apps", 39.9, 4.8), ("c7", "c7-outro", 44.3, 5.2)]
TOTAL = 49.5


def fields(pal):
    a, b, c = pal
    return [DARK, a, PAPER, b, DARK, c, PAPER]


def ink(bg):
    return PAPER if bg == DARK else DARK


def page(sid, body, script, bg, extra_css=""):
    # keep-all keeps Korean words whole; overflow-wrap: anywhere still breaks a space-free compound wider than its line
    # (a virus name in the sub) instead of running off the frame. Not break-word: it leaves words()' inline-block spans
    # at full width. Text that fits is laid out as before.
    return f"""<template>
  <style>
    @font-face {{ font-family: "NotoKR"; src: url("assets/fonts/NotoSansKR-VF.ttf") format("truetype"); font-weight: 100 900; }}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: "NotoKR", "Outfit", sans-serif; word-break: keep-all; overflow-wrap: anywhere; text-wrap: balance; }}
    #{sid}-in {{ position: absolute; inset: 0; background: {bg}; }}
    .beat {{ position: absolute; inset: 0; }}
    .ghost {{ position: absolute; left: -20px; right: -20px; top: 1380px; font-family: Outfit; font-weight: 800; font-size: 560px; line-height: 1;
      letter-spacing: -0.05em; opacity: 0.22; white-space: nowrap; }}
    .k {{ position: absolute; left: 72px; right: 72px; font-weight: 900; letter-spacing: -0.04em; line-height: 1.08; transform-origin: 0% 50%; }}
    .w {{ display: inline-block; }}
{extra_css}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
    <div id="{sid}-in">{body}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    // colour flood: the new field rises from the bottom edge
    {"" if sid == "c1" else 'tl.fromTo("#' + sid + '-in", { clipPath: "inset(100% 0% 0% 0%)" }, { clipPath: "inset(0% 0% 0% 0%)", duration: 0.38, ease: "power4.inOut" }, 0);'}
{script}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


def words(text, cls="w"):
    return " ".join(f'<span class="{cls}">{E(w)}</span>' for w in text.split())


def slam(sel, t, stagger=0.09):
    return (f'    tl.fromTo("{sel}", {{ opacity: 0, scale: 1.45 }}, '
            f'{{ opacity: 1, scale: 1, duration: 0.32, ease: "expo.out", stagger: {stagger} }}, {t:.2f});')


def _later(i):
    """Start state of beat i: hidden until beats() cuts to it (the first one is on screen from the start)."""
    return "visibility: hidden; " if i else ""


def need(*texts):
    """Seconds a beat must stay so that its longest line can be read (the renderer's floor: three quarters of 0.5 s + 0.3 s a word)."""
    # counted as the renderer does: 40~60℃에서 is three words
    words = max((len(re.findall(r"[^\s·~/\u2060]+", re.sub(r"([℃%])(?=[가-힣])", r"\1 ", str(t)))) for t in texts if t), default=0)
    return max(1.2, 0.75 * (0.5 + 0.3 * words) + 0.15)


def starts(start, length, items, needs):
    """reading_starts, except that a beat too short for its line takes time from the others."""
    T = reading_starts(start, length, items)
    spans = [b - a for a, b in zip(T, T[1:] + [start + length])]
    spare = length - sum(needs)
    if spare < -0.005 or all(x >= n - 0.005 for x, n in zip(spans, needs)):
        return T
    L = [n + spare * x / sum(spans) for x, n in zip(spans, needs)]
    return [round(start + sum(L[:i]), 2) for i in range(len(L))]


def step_needs(c):
    return [need(st["n"], st["d"]) for st in c["process"]["steps"][:6]]


def fig_name(it, i):
    """(number, name) shown over a drawing."""
    no, name = caption(it, i, 18)
    if not it.get("no") or name.startswith("명세서"):
        no, name = no if it.get("no") else f"{it['page']}쪽", "명세서 도면"
    return no, name


def fig_needs(items):
    """A drawing stays until its name and the small line over it (FIG 01 / 03 · 도 2) can both be read."""
    names = [fig_name(it, i) for i, it in enumerate(items)]
    return [need(name, f"FIG 01 03 {no}") for no, name in names]


def slots(c):
    """(seconds, SLOTS) of this patent: the steps and the drawings get longer when their lines need it, and the scenes after them move back."""
    needs = {"c3": step_needs(c), "cf": fig_needs(in_order(pick_figures(c, 3)))}
    out, shift = [], 0.0
    for sid, f, st, du in SLOTS:
        d = max(du, round(0.75 + sum(needs.get(sid, ())) + 0.005, 2))  # the beats run from 0.35 s to 0.4 s before the end
        out.append((sid, f, round(st + shift, 2), d))
        shift += d - du
    return explain.swap(c, round(TOTAL + shift, 2), out)


def beats(sid, items, dur, start=0.35, ghost=True, T=None):
    """Hard-cut beats, each as long as its text needs; each beat div is shown from its start (later beats sit on top)."""
    n = len(items)
    T = T or reading_starts(start, dur - start, items)
    js = []
    for i in range(n):
        t, span = T[i], (T[i + 1] if i + 1 < n else dur) - T[i]
        if i > 0:
            # a beat is out of the page before its cut and once the next one covers it: text left under a later beat
            # is unseen, but it is still there, and hyperframes 0.10 counts the pair as overlapping text
            js.append(f'    tl.fromTo("#{sid}-b{i}", {{ visibility: "hidden" }}, {{ visibility: "visible", duration: 0.001 }}, {t:.2f});')
            js.append(f'    tl.set("#{sid}-b{i - 1}", {{ visibility: "hidden" }}, {t + 0.3:.2f});')
            js.append(f'    tl.fromTo("#{sid}-b{i}", {{ clipPath: "inset(0% 0% 100% 0%)" }}, {{ clipPath: "inset(0% 0% 0% 0%)", duration: 0.28, ease: "power4.inOut" }}, {t:.2f});')
        js.append(f'    tl.fromTo("#{sid}-b{i} .pop", {{ opacity: 0, scale: 1.35 }}, {{ opacity: 1, scale: 1, duration: 0.34, ease: "expo.out", stagger: 0.08 }}, {t + 0.12:.2f});')
        if ghost:
            js.append(f'    tl.fromTo("#{sid}-b{i} .ghost", {{ x: 120 }}, {{ x: -80, duration: {span + 0.3:.2f}, ease: "none" }}, {t:.2f});')
    return T, js


def c1(c, pal, d):
    a = pal[0]
    name = c["name"].replace("|", "")
    size = fit(name, 210, 940)
    body = f"""
      <div class="ghost" style="color: {PAPER}" data-layout-ignore>PATENT</div>
      <div class="k" id="c1-eye" style="top: 400px; font-size: 40px; font-weight: 800; letter-spacing: 0.18em; color: {a}">TECH REVEAL</div>
      <div class="k" id="c1-sub" style="top: 490px; font-size: {wrap_fit(c["sub"], 136, 900, 4)}px; color: {PAPER}">{words(c["sub"])}</div>
      <div class="beat" id="c1-flood" style="background: {a}">
        <div class="ghost" style="color: {DARK}" data-layout-ignore>{E(name.split()[0])}</div>
        <div id="c1-ic" style="position: absolute; left: 64px; top: 230px">{icon(c["hero"], 280, DARK, 6)}</div>
        <div class="k" style="top: 600px; font-family: Outfit; font-weight: 800; font-size: {size}px; color: {DARK}; white-space: nowrap; letter-spacing: -0.03em">{"".join(f'<span class="ch">{E(ch) if ch != " " else "&nbsp;"}</span>' for ch in name)}</div>
        <div class="k" id="c1-name" style="top: {600 + size + 70}px; font-size: {wrap_fit(c["sub"], 84, 936, 2)}px; line-height: 1.2; color: {DARK}">{E(c["sub"])}</div>
        <div class="k" id="c1-meta" style="top: 1190px; font-size: 44px; line-height: 1.4; font-weight: 800; color: {DARK}">{E(c.get("patlabel", "등록특허"))} 제{E(c["regno"])}호<br />{E(c["institute"])}</div>
      </div>"""
    js = ['    tl.fromTo("#c1-sub .w", { opacity: 0.35, scale: 1.25 }, { opacity: 1, scale: 1, duration: 0.32, ease: "expo.out", stagger: 0.1 }, 0.05);',
          '    tl.fromTo("#c1-flood", { clipPath: "inset(100% 0% 0% 0%)" }, { clipPath: "inset(0% 0% 0% 0%)", duration: 0.4, ease: "power4.inOut" }, 2.2);',
          '    tl.fromTo("#c1-flood .ch", { opacity: 0, y: 90 }, { opacity: 1, y: 0, duration: 0.36, ease: "expo.out", stagger: 0.03 }, 2.4);',
          '    tl.to(["#c1-eye", "#c1-sub"], { opacity: 0, duration: 0.18, ease: "power2.in" }, 2.05);',  # the sub stays 2 s: a line under 2 s goes unread (hyperframes check line_unread)
          slam("#c1-ic", 2.45),
          slam("#c1-name", 2.7),
          slam("#c1-meta", 2.95),
          '    tl.fromTo("#c1-flood .ghost", { x: 100 }, { x: -60, duration: 2.8, ease: "none" }, 2.2);']
    extra = "    .ch { display: inline-block; }"
    return page("c1", body, "\n".join(js), DARK, extra)


def c2(c, pal, d):
    b = pal[1]
    hl = c["headline"]
    p1, _, p2 = hl.partition("|")
    p2 = p2.strip()
    band = (f'\n      <div id="c2-band" style="position: absolute; left: 56px; right: 56px; top: 950px; padding: 40px 24px 50px; background: {DARK}">'
            f'\n        <div id="c2-b" style="font-size: {fit(p2, 160, 900)}px; font-weight: 900; letter-spacing: -0.04em; line-height: 1.1; color: {PAPER}">{E(p2)}</div>'
            f'\n      </div>') if p2 else ""
    body = f"""
      <div class="ghost" style="color: {DARK}" data-layout-ignore>WHY</div>
      <div class="k" id="c2-a" style="bottom: {H - 890}px; font-size: {wrap_fit(p1, 140, 900, 4)}px; color: {DARK}">{words(p1)}</div>{band}"""
    js = [slam("#c2-a .w", 0.3, 0.1)]
    if p2:
        js += ['    tl.fromTo("#c2-band", { scaleX: 0, transformOrigin: "0% 50%" }, { scaleX: 1, duration: 0.45, ease: "expo.inOut" }, 1.2);',
               slam("#c2-b", 1.55)]
    js.append('    tl.fromTo("#c2-in .ghost", { x: 140 }, { x: -120, duration: 4.4, ease: "none" }, 0);')
    return page("c2", body, "\n".join(js), b)


def c3(c, pal, d):
    steps = c["process"]["steps"][:6]
    fl = fields(pal)
    divs = []
    for i, st in enumerate(steps):
        bg = fl[(i + 1) % len(fl)]
        fg = ink(bg)
        big = st["big"] + st.get("u", "")
        # a step with a value: the value large, its icon in the corner; a step without one: the icon takes the value's place
        art = (f'<div class="pop" style="position: absolute; right: 72px; top: 250px">{icon(process_icon(c, st), 260, fg, 6)}</div>'
               f'<div class="k pop" style="top: 700px; font-family: Outfit, NotoKR; font-weight: 800; font-size: {fit(big, 330, 910)}px; line-height: 1; white-space: nowrap">'
               f'{E(st["big"])}<span style="font-size: 0.42em; margin-left: 0.14em; letter-spacing: 0">{E(st.get("u", ""))}</span></div>' if big else
               f'<div class="pop" style="position: absolute; left: 60px; top: 580px">{icon(process_icon(c, st), 460, fg, 5)}</div>')
        divs.append(f"""
      <div class="beat" id="c3-b{i}" style="{_later(i)}background: {bg}; color: {fg}">
        <div class="ghost" style="color: {fg}" data-layout-ignore>{i + 1:02d}</div>
        <div class="k pop" style="top: 250px; font-size: 40px; font-weight: 800; letter-spacing: 0.16em">STEP {i + 1:02d} / {len(steps):02d}</div>
        <div class="k pop" style="top: 330px; right: {380 if big else 72}px; font-size: {wrap_fit(st["n"], 112, 628 if big else 936, 2)}px">{E(st["n"])}</div>
        {art}
        <div class="k pop" style="top: 1120px; font-size: {wrap_fit(st["d"], 66, 936, 2)}px; font-weight: 700; line-height: 1.25">{E(st["d"])}</div>
      </div>""")
    T, js = beats("c3", steps, d - 0.4, T=starts(0.35, d - 0.75, steps, step_needs(c)))  # the next scene covers the last 0.4 s
    js += [f'    tl.fromTo("#c3-b{i} .ic", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.7, ease: "power2.out", stagger: 0.04 }}, {t + 0.15:.2f});'
           for i, t in enumerate(T)]
    divs.append(f'<!-- process-beats: {" ".join(f"{t:.2f}" for t in T)} -->')  # one step at a time: the captions follow (narration.on_steps)
    return page("c3", "".join(divs), "\n".join(js), fl[1])


def c4(c, pal, d):
    pr = c["proof"]
    fl = fields(pal)
    if pr.get("kind") == "anatomy":
        parts = pr["parts"][:6]
        fm_html, fm_js = fig_markers(c, pr, "c4", (16, 12, 892, 784), 1.95, 0.55, DARK, PAPER)
        ticker = "".join(f'<div class="tk pop" style="left: {(i % 2) * 474}px; top: {(i // 2) * 116}px; font-size: {fit(p["n"], 50, 370)}px">' + (f'<b>{E(str(p["ref"]))}</b>' if p.get("ref") else '<b>•</b>') + f'{E(p["n"])}</div>'
                         for i, p in enumerate(parts))
        body = f"""
      <div class="beat" id="c4-b0" style="background: {PAPER}; color: {DARK}">
        <div class="k pop" style="top: 230px; font-size: 40px; font-weight: 800; letter-spacing: 0.16em">{E(pr.get("eyebrow", "ANATOMY"))}</div>
        <div class="k pop" style="top: 300px; font-size: {fit(pr.get("title", "핵심 구성").replace("|", ""), 84, 936)}px">{E(pr.get("title", "핵심 구성").replace("|", ""))}</div>
        <div id="c4-fig" class="pop" style="position: absolute; left: 72px; top: 440px; width: 936px; height: 820px; border: 6px solid {DARK}; background: #fff; overflow: hidden">
          <img src="assets/fig/{E(pr["figure"])}" alt="{E(pr.get("figcap", "도면"))}" style="position: absolute; left: 16px; top: 12px; width: 892px; height: 784px; object-fit: contain" />{fm_html}</div>
        <div class="k" style="top: 1278px; font-size: 32px; font-weight: 600; line-height: 1.4">{E(c.get("source", ""))}</div>
        <div style="position: absolute; left: 72px; right: 72px; top: 1390px; height: 350px">{ticker}</div>
      </div>"""
        js = ['    tl.fromTo("#c4-b0 .pop", { opacity: 0, x: 80 }, { opacity: 1, x: 0, duration: 0.35, ease: "expo.out", stagger: 0.55 }, 0.3);',
              '    tl.fromTo(["#c4-fig img", "#c4-fm"], { scale: 1 }, { scale: 1.08, duration: 10, ease: "none" }, 0.4);']
        extra = f"""    .tk {{ position: absolute; width: 462px; height: 76px; display: flex; align-items: center; gap: 18px; font-weight: 900; white-space: nowrap; }}
    .tk b {{ min-width: 72px; height: 66px; padding: 0 12px; background: {DARK}; color: {PAPER}; font-size: 38px; text-align: center; line-height: 66px; }}"""
        js += fm_js
        return page("c4", body, "\n".join(js), PAPER, extra)
    items = pr["items"][:3]
    divs, count_js = [], []
    T, js = beats("c4", items, d - 0.6, ghost=False)
    divs.append(beat_mark(T))
    for i, it in enumerate(items):
        bg = [DARK, fl[1], PAPER][i % 3]
        fg = ink(bg)
        big = it["big"] + it.get("u", "")
        bars = fit_bars(it.get("bars"), 3)
        gap = ""
        rows = f'<div class="pop">{icon(proof_icon(items, i), 600, fg, 4.5)}</div>'
        if bars:
            rows = ""
            mx = bar_max(it, bars)
            rh = min(210, 600 // len(bars[:3]))
            shares = [max(0.01, min(1, br["v"] / mx)) for br in bars]
            gj, gap, gjs = bar_gap(f"c4-g{i}", it, bars, shares, T[i] + 1.3, (T[i + 1] if i + 1 < len(items) else d - 0.6) - 0.05, pal[0] if bg == DARK else DARK, DARK if bg == DARK else PAPER, 936)
            js += gjs
            for j, br in enumerate(bars[:3]):
                hi = br.get("hi")
                band_bg = (pal[0] if bg == DARK else DARK) if hi else ("rgba(255,255,255,0.18)" if bg == DARK else "rgba(13,13,18,0.14)")
                track = "rgba(255,255,255,0.16)" if bg == DARK else "rgba(13,13,18,0.12)"
                rows += (f'<div class="band" style="top: {j * rh}px"><span style="font-size: {fit(br["l"], 46, 660)}px">{E(br["l"])}</span><em>{E(br.get("t", ""))}</em>'
                         f'<div class="trk" style="background: {track}"><div class="fill" id="c4-f{i}-{j}" style="background: {band_bg}"></div>{gap if j == gj else ""}</div></div>')
                js.append(f'    tl.fromTo("#c4-f{i}-{j}", {{ scaleX: 0 }}, {{ scaleX: {shares[j]:.4f}, duration: 0.6, ease: "expo.out" }}, {bar_at(T[i] + 0.5, j, bars):.2f});')
        ls, lab = delta_label(it, gap, 88, 936, fg, bg, px=40)
        num = re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", it["big"].replace(",", ""))
        divs.append(f"""
      <div class="beat" id="c4-b{i}" style="{_later(i)}background: {bg}; color: {fg}">
        <div class="k pop" style="top: 250px; font-size: 40px; font-weight: 800; letter-spacing: 0.16em">{E(pr.get("eyebrow", "PERFORMANCE"))}</div>
        <div class="k pop" style="top: 330px; font-family: Outfit, NotoKR; font-weight: 800; font-size: {fit(big, 330, 910)}px; line-height: 1; white-space: nowrap"><span id="c4-n{i}">{E(it["big"])}</span><span style="font-size: 0.4em; margin-left: 0.14em; letter-spacing: 0">{E(it.get("u", ""))}</span></div>
        <div class="k pop" style="top: 710px; font-size: {ls}px">{lab}</div>
        <div class="k pop" style="top: 836px; font-size: {fit_lines(it.get("s"), 48, 926)}px; font-weight: 700; line-height: 1.4">{E_br(it.get("s", ""))}</div>
        <div style="position: absolute; left: 72px; right: 72px; top: 1050px; height: 620px">{rows}</div>
      </div>""")
        if num:
            count_js.append(build_count(f"#c4-n{i}", it["big"], T[i] + 0.02, 0.9, "expo.out"))
    extra = """    .band { position: absolute; left: 0; right: 0; height: 130px; }
    .band span { position: absolute; left: 0; top: 0; line-height: 60px; font-weight: 800; white-space: nowrap; }
    .band em { position: absolute; right: 0; top: 0; font-style: normal; font-size: 50px; line-height: 60px; font-weight: 900; }
    .band .trk { position: absolute; left: 0; right: 0; top: 72px; height: 56px; }
    .band .fill { position: absolute; left: 0; top: 0; width: 100%; height: 56px; transform-origin: 0% 50%; }""" + ITEM_CSS
    src = f'<div class="k" style="top: 1700px; font-size: 32px; font-weight: 600; line-height: 1.4; color: {PAPER}; z-index: 5" id="c4-src">{E(c.get("source", ""))}</div>'
    # source line follows the field it sits on (beat 0 dark, then light fields)
    if len(T) > 1:
        js.append(f'    tl.to("#c4-src", {{ color: "{DARK}", duration: 0.01 }}, {T[1]});')
    return page("c4", "".join(divs) + src, "\n".join(js + count_js), DARK, extra)


def steps_list(c, pal, d):
    """The figure scene of a patent without figures: every step on one field, number, pictogram and name, one after the other."""
    steps, bg = c["process"]["steps"][:6], fields(pal)[2]
    fg, n = ink(bg), len(steps)
    pitch = min(210, 960 / n)
    size = min(fit(st["n"], 84, 600) for st in steps)
    icons = process_icons(c, steps)
    rows = "".join(f"""
        <div class="st" id="cf-s{i}" style="top: {450 + i * pitch:.0f}px; height: {pitch:.0f}px"><b>{i + 1}</b>{icon(icons[i], 116, fg, 5)}<span style="font-size: {size}px">{E(st["n"])}</span></div>"""
                   for i, st in enumerate(steps))
    body = f"""
      <div class="beat" id="cf-b0" style="background: {bg}; color: {fg}">
        <div class="ghost" style="color: {fg}" data-layout-ignore>STEP</div>
        <div class="k pop" style="top: 250px; font-size: 40px; font-weight: 800; letter-spacing: 0.12em">AT A GLANCE</div>
        <div class="k pop" style="top: 310px; font-size: 92px">공정 한눈에</div>{rows}
      </div>"""
    css = """
    .st { position: absolute; left: 72px; right: 72px; display: flex; align-items: center; gap: 44px; font-weight: 800; white-space: nowrap; letter-spacing: -0.03em; }
    .st b { width: 60px; font-size: 64px; opacity: 0.55; }"""
    _, js = beats("cf", [c], d - 0.4)
    gap = (d - 2.2) / n
    js += [f'    tl.fromTo("#cf-s{i}", {{ opacity: 0, x: 120 }}, {{ opacity: 1, x: 0, duration: 0.45, ease: "expo.out" }}, {0.45 + i * gap:.2f});\n'
           f'    tl.fromTo("#cf-s{i} .ic", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.7, ease: "power2.out" }}, {0.5 + i * gap:.2f});'
           for i in range(n)]
    return page("cf", body, "\n".join(js), bg, css)


def cf(c, pal, d):
    """Spec-figure montage: one figure per beat on alternating fields; without figures, the whole process on one field."""
    fl = fields(pal)
    items = in_order(pick_figures(c, 3))
    if not items:
        return steps_list(c, pal, d)
    divs = []
    for i, it in enumerate(items):
        bg = fl[(i + 2) % len(fl)]
        fg = ink(bg)
        no, name = fig_name(it, i)
        divs.append(f"""
      <div class="beat" id="cf-b{i}" style="{_later(i)}background: {bg}; color: {fg}">
        <div class="ghost" style="color: {fg}" data-layout-ignore>FIG</div>
        <div class="k pop" style="top: 250px; font-size: 40px; font-weight: 800; letter-spacing: 0.12em">FIG {i + 1:02d} / {len(items):02d} · {E(no)}</div>
        <div class="k pop" style="top: 320px; font-size: {fit(name, 92, 936)}px">{E(name)}</div>
        <div class="pop" style="position: absolute; left: 72px; right: 72px; top: 450px; height: 880px; background: #fff; border-radius: 12px; overflow: hidden"><img src="assets/fig/{E(it["file"])}" alt="명세서 도면 {i + 1}" style="position: absolute; inset: 24px; width: calc(100% - 48px); height: calc(100% - 48px); object-fit: contain" /></div>
      </div>""")
    T, js = beats("cf", items, d - 0.4, T=starts(0.35, d - 0.75, items, fig_needs(items)))
    js += [f'    tl.fromTo("#cf-b{i} img", {{ scale: 0.94 }}, {{ scale: 1, duration: 1.6, ease: "power2.out" }}, {t:.2f});' for i, t in enumerate(T)]
    return page("cf", "".join(divs), "\n".join(js), fl[2])


def c5(c, pal, d):
    import narration
    fl = fields(pal)
    tiles = c["features"]["tiles"][:6]
    story = narration.tile_story(c, tiles, d - 0.7)  # the tiles the caption names come first, while it names them
    T = None
    if story:
        tiles, T = [tiles[i] for i in story[0]], [round(0.3 + t, 2) for t in story[1]]
    T = T or reading_starts(0.3, d - 0.7, tiles)
    divs, icons = [], tile_icons(c, tiles)
    held = [b - a for a, b in zip(T, T[1:] + [d - 0.4])]
    for i, t in enumerate(tiles):
        bg = fl[(i + 2) % len(fl)]
        fg = ink(bg)
        divs.append(f"""
      <div class="beat" id="c5-b{i}" style="{_later(i)}background: {bg}; color: {fg}">
        <div class="ghost" style="color: {fg}" data-layout-ignore>{i + 1:02d}</div>
        <div class="k pop" style="top: 330px; font-size: 44px; font-weight: 800; letter-spacing: 0.16em">HIGHLIGHT {i + 1:02d}</div>
        <div class="k pop" style="top: 560px; font-family: Outfit, NotoKR; font-weight: 800; font-size: {fit(t["v"], 330, 940)}px; line-height: 1.05; white-space: nowrap">{E(t["v"])}</div>
        <div class="k pop" style="top: 960px; font-size: {fit(t["l"], 112, 936)}px">{E(t["l"])}</div>
        {f'<div class="k pop" style="top: 1120px; font-size: {fit(t["s"], 66, 936)}px; font-weight: 700">{E(t["s"])}</div>' if t.get("s") and held[i] - 0.15 >= 0.5 + 0.3 * len(re.findall(r"[^\s·,/]+", t["s"])) else ""}
        {f'<div class="pop" style="position: absolute; right: 72px; top: 250px">{icon(icons[i], 260, fg, 6)}</div>' if icons[i] else ""}
      </div>""")
    _, js = beats("c5", tiles, d - 0.4, 0.3, T=T)
    js += [f'    tl.fromTo("#c5-b{i} .ic", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.6, ease: "power2.out", stagger: 0.04 }}, {t + 0.15:.2f});'
           for i, t in enumerate(T) if icons[i]]
    if story:
        divs.append(f'<!-- tile-beats: {" ".join(f"{t:.2f}" for t in T)} of {d - 0.4:.2f} -->')
    return page("c5", "".join(divs), "\n".join(js), fl[2])


def c6(c, pal, d):
    a = pal[0]
    apps = c["apps"][:5]
    rh = min(260, 1030 // max(1, len(apps)))
    rows = "".join(f'<div class="ap" id="c6-a{i}" style="top: {i * rh}px"><span class="nm" style="font-size: {fit(ap["n"], 88, 700 if ap.get("claim") else 936)}px">{E(ap["n"])}</span>'
                   + (f'<em style="background: {a}">청구항</em>' if ap.get("claim") else "") + f'<div class="sb" style="font-size: {fit(nobr(ap["s"]), 44, 936)}px">{E(nobr(ap["s"]))}</div></div>'
                   for i, ap in enumerate(apps))
    body = f"""
      <div class="ghost" style="color: {PAPER}" data-layout-ignore>USE</div>
      <div class="k" id="c6-t" style="top: 230px; font-size: 48px; font-weight: 800; letter-spacing: 0.08em; color: {a}">기술이전 시 활용분야</div>
      <div style="position: absolute; left: 72px; right: 72px; top: 330px; height: 1040px; color: {PAPER}">{rows}</div>"""
    js = [slam("#c6-t", 0.25),
          '    tl.fromTo(".ap", { opacity: 0, x: -120 }, { opacity: 1, x: 0, duration: 0.32, ease: "expo.out", stagger: 0.24 }, 0.5);',
          *spotlight("#c6-a{i} .nm", apps, 2.0, d - 0.6, f'color: "{a}"', f'color: "{PAPER}"'),
          *spotlight("#c6-a{i}", apps, 2.0, d - 0.6, "x: 22", "x: 0"),  # the row moves as one: its tag keeps its distance
          '    tl.fromTo("#c6-in .ghost", { x: 140 }, { x: -100, duration: 4.8, ease: "none" }, 0);']
    extra = f"""    .ap {{ position: absolute; left: 0; right: 0; height: 190px; }}
    .ap .nm {{ display: inline-block; line-height: 1.25; font-weight: 900; letter-spacing: -0.04em; white-space: nowrap; }}
    .ap em {{ letter-spacing: 0; font-style: normal; margin-left: 18px; padding: 6px 14px; color: {DARK}; font-size: 34px; font-weight: 900; vertical-align: 22px; }}
    .ap .sb {{ font-weight: 600; color: rgba(243, 239, 230, 0.75); white-space: nowrap; }}"""
    return page("c6", body, "\n".join(js), DARK, extra)


def c7(c, pal, d):
    a = pal[0]
    name = c["name"].replace("|", "")
    body = f"""
      <div class="ghost" style="color: {DARK}" data-layout-ignore>TECH</div>
      <div class="k" id="c7-n" style="top: 250px; font-family: Outfit; font-weight: 800; font-size: {fit(name, 190, 940)}px; white-space: nowrap; color: {DARK}">{E(name)}</div>
      <div class="k" id="c7-s" style="top: 480px; font-size: {wrap_fit(c["sub"], 84, 936, 2)}px; line-height: 1.2; color: {DARK}">{E(c["sub"])}</div>
      <div id="c7-r1" style="position: absolute; left: 72px; right: 72px; top: 730px; height: 250px; padding: 0 44px; display: flex; flex-direction: column; justify-content: center; gap: 14px; background: {DARK}; color: {PAPER}">
        <div style="font-size: 40px; font-weight: 700; line-height: 1.2; opacity: 0.8">{E(contact_label(c))}</div>
        <div style="font-size: {fit(contact(c), 88, 840)}px; font-weight: 900; line-height: 1.2; color: {a}">{E(contact(c))}</div></div>
      <div class="k" id="c7-m" style="top: 1030px; font-size: 38px; font-weight: 700; line-height: 1.45; color: {DARK}">{E(c.get("patlabel", "등록특허"))} 제{E(c["regno"])}호{" · " + E(holder_line(c)) if holder_line(c) else ""}</div>
      <div class="k" id="c7-d" style="top: 1190px; font-size: 36px; font-weight: 600; line-height: 1.45; color: #4a4a52">{E(disclaimer(c))}</div>"""
    js = ['    tl.fromTo(["#c7-n", "#c7-s", "#c7-r1", "#c7-m", "#c7-d"], { opacity: 0, x: -80 }, { opacity: 1, x: 0, duration: 0.34, ease: "expo.out", stagger: 0.12 }, 0.3);',
          f'    tl.fromTo("#c7-in .ghost", {{ x: 140 }}, {{ x: -120, duration: {d:.1f}, ease: "none" }}, 0);', *call_ring("#c7-r1", DARK, 1.5, d - 0.9)]
    return page("c7", body, "\n".join(js), PAPER)


SCENES = {"c1-hook": c1, "c2-headline": c2, "c3-process": c3, "c4-proof": c4, "cf-figures": cf, "c5-features": c5, "c6-apps": c6, "c7-outro": c7}


def index(c):
    total, plan = slots(c)
    hosts = "\n".join(
        f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{f}.html" data-start="{st}" data-duration="{du}" '
        f'data-track-index="{1 if i % 2 == 0 else 2}" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index: {i + 1}"></div>'
        for i, (sid, f, st, du) in enumerate(plan))
    sfx = "\n".join(
        f'      <audio id="sfx-{i}" class="clip" src="assets/sfx/whoosh-short.mp3" data-start="{st}" data-duration="0.55" data-track-index="{11 + i % 2}" data-volume="0.16"></audio>'
        for i, (_, _, st, _) in enumerate(plan) if i > 0)
    return f"""<!doctype html>
<html lang="ko">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="assets/vendor/gsap.min.js"></script>
    <style>
      @font-face {{ font-family: "NotoKR"; src: url("assets/fonts/NotoSansKR-VF.ttf") format("truetype"); font-weight: 100 900; }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: {DARK}; }}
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


def build(path, out_root="videos_c"):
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
        s = open(os.path.join(ROOT, "template", fn), encoding="utf-8").read().replace("__SLUG__", slug + "-c")
        open(os.path.join(out, fn), "w", encoding="utf-8").write(s)
    for sid, f, st, du in slots(c)[1]:
        open(os.path.join(out, "compositions", f + ".html"), "w", encoding="utf-8").write(explain.scene("C", c, pal, du) if f == explain.FILE else SCENES[f](c, pal, du))
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(index(c))
    gsapjs.install(out, ROOT)  # the hash-checked GSAP beside index.html (CDN with integrity if it is missing)
    copy_figures(c, out)
    total, plan = slots(c)
    add_transitions(out, "C", plan, total, 1080, 1920)  # end fade
    print(slug, "built (C)")
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        build(p)
