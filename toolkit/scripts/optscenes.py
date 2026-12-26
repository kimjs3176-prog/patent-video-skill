"""Drawing and claim scenes that any 16:9 template can take in.

The drawings' scene as a blueprint (blueprint_figs): up to three line drawings drawn in white on one blue sheet. variety.py picks it for
    some of the patents whose drawings are lines ("look": {"figures": "blueprint" | "plain"} settles it).
proof.look = "blueprint" (kind anatomy; every 16:9 template)
    The anatomy scene as a blueprint: the drawing's own lines in white on blue, and a magnifier that goes from part to part
    while the matching row of the parts list lights up. Line drawings only (figtrace.is_line_art): a photo keeps the usual scene.
quote = {"claim": 1, "text": "…", "title": "", "marks": [{"t": "…", "n": "…", "s": "…"}, …]}   (A with signature, D, E, G-K)
    The claim as it is written on a white page. A highlighter runs over two or three phrases, and what each means in plain words is
    written beside it. text and marks[].t are the claim's own words (problems() compares them with the gazette); "…" stands for
    what was left out, and reference numerals in brackets may be left out.
"""
import json
import os
import re
import subprocess

import build as A
import figaim
from build import E, ROOT, em_width, fit

BLUE, INK, PALE, AMBER = "#0d3159", "#e2f0ff", "#a9c8e8", "#ffc94d"
YELLOW = "#ffd21f"
MARK = {"62%": "#ffe14d", "10%": "#f08a00"}
LOOKS = ("blueprint",)
QUOTE_NOTE = "쉬운 말은 이해를 돕는 풀이이며, 권리범위는 청구항 원문을 따릅니다."
MONO = ('    @font-face { font-family: "PlexMono"; src: url("assets/fonts/ref/IBMPlexMono-500.woff2") format("woff2"); font-weight: 500; '
        'unicode-range: U+0000-00FF, U+2000-206F; }')
SERIF = '    @font-face { font-family: "NotoSerifKR"; src: url("assets/fonts/serif/NotoSerifKR-VF.ttf") format("truetype"); font-weight: 200 900; }'


def _figure(c):
    return os.path.join(ROOT, "data", "patents", str(c["appno"]), str(c["proof"].get("figure") or ""))


def _placed(p):
    return isinstance(p, dict) and all(isinstance(p.get(k), (int, float)) for k in ("x", "y"))


def _drawn(path):
    """Thin lines on white all through: a device, a flow chart, a trace. In white on blue a black bar turns white and a photograph
    turns into its negative, which says something else, so those stay as printed."""
    try:
        import figtrace
        g = figtrace.load_gray(path)
        h, w = g.shape
        k = max(8, min(h, w) // 24)
        solid = ((g[:h // k * k, :w // k * k] < 200).reshape(h // k, k, w // k, k).mean((1, 3)) > 0.9).mean()
        return bool(figtrace.is_line_art(g) and ((g > 70) & (g < 190)).mean() < 0.05 and (g < 128).mean() < 0.1 and solid < 0.005)
    except Exception:
        return False


def _line_art(path):
    try:
        import figtrace
        return bool(figtrace.is_line_art(figtrace.load_gray(path)))
    except Exception:  # no such file, not a picture, no ffmpeg: the usual scene says so in its own way
        return False


def _coloured(path):
    """A chart whose lines are told apart by their colours says nothing in one colour."""
    try:
        import numpy as np
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=400:-2,format=rgb24", "-frames:v", "1", "-f", "rawvideo", "-"],
                             capture_output=True, check=True).stdout
        px = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int16)
        far = px.max(1) - px.min(1)
        return float((far > 60).mean()) > 0.0015
    except Exception:  # not told: as it was printed
        return True


# ----------------------------------------------------------------------- blueprint
def why_not_blueprint(c):
    """Why the blueprint look cannot be used although the content asks for it ('' when it can, or was not asked for)."""
    pr = c.get("proof") or {}
    if pr.get("look") != "blueprint":
        return ""
    if pr.get("kind") != "anatomy":
        return "proof.kind가 anatomy일 때만"
    if sum(_placed(p) for p in (pr.get("parts") or [])[:6]) < 2:
        return "위치(x·y)가 있는 부품이 2개 이상 있어야"
    return "" if _line_art(_figure(c)) else "선으로 그린 도면만(사진·음영 그림은 제외)"


def blueprint_on(c):
    return (c.get("proof") or {}).get("look") == "blueprint" and not why_not_blueprint(c)


def _ink_name(c):
    return "ink-" + os.path.splitext(os.path.basename(str(c["proof"]["figure"])))[0] + ".png"


def _crop(c):
    """((x, y, w, h), (W, H)): the part of the drawing that is drawn on, whole when a part's position lies outside it."""
    from visuals import _dims, _paper_crop
    path = _figure(c)
    W, H = _dims(path)
    box = _paper_crop(path) or (0, 0, W, H)
    x, y, w, h = box
    if any(not (x <= p["x"] * W <= x + w and y <= p["y"] * H <= y + h) for p in c["proof"]["parts"][:6] if _placed(p)):
        box = (0, 0, W, H)
    return box, (W, H)


def _draw_ink(src, box, dst):
    x, y, w, h = box
    r, g, b = (int(INK[k:k + 2], 16) for k in (1, 3, 5))
    vf = (f"[0]crop={w}:{h}:{x}:{y}:exact=1,format=gray,split[g][p];[g]lutyuv=y='clip((235-val)*1.25,0,255)'[a];"
          f"[p]format=rgb24,lutrgb=r={r}:g={g}:b={b}[c];[c][a]alphamerge,format=rgba")  # the ink's colour cut from the picture itself: an odd size stays whole
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", vf, "-frames:v", "1", dst], check=True)


def write_ink(c, out):
    """assets/fig/ink-<figure>.png: the drawings' lines alone, pale blue on nothing (their darkness as the opacity)."""
    fig = os.path.join(out, "assets", "fig")
    if blueprint_on(c):
        _draw_ink(_figure(c), _crop(c)[0], os.path.join(fig, _ink_name(c)))
    for f in sheet_figures(c):
        _draw_ink(os.path.join(ROOT, "data", "patents", str(c["appno"]), f["file"]), f.get("crop") or (0, 0, f["w"], f["h"]), os.path.join(fig, _ink_of(f)))


def _ink_of(f):
    return "inks-" + os.path.splitext(f["file"])[0] + ".png"


def line_figures(c):
    """Up to three of the drawings the scene would show that are drawn in lines, in one colour."""
    if not (c.get("appno") and isinstance(c.get("proof"), dict)):
        return []
    from visuals import row_figures
    d = os.path.join(ROOT, "data", "patents", str(c["appno"]))
    return [f for f in row_figures(c) if _drawn(p := os.path.join(d, f["file"])) and not _coloured(p)][:3]


def sheet_figures(c):
    """The drawings of the blueprint sheet; [] when the drawings' scene is the template's own (no line drawings, a claim or a moving
    picture in its place, or this patent's look has it plain)."""
    import explain
    import variety
    if quote_on(c) and not isinstance(c.get("signature"), dict) or explain.on(c) and not isinstance(c.get("signature"), dict) or variety.pick(c, "figures") != "blueprint":
        return []
    figs = line_figures(c)
    if len(figs) >= 2 or variety.own(c).get("figures") == "blueprint":
        return figs
    from visuals import row_figures
    return figs if len(row_figures(c)) == 1 else []  # one drawing among photographs: the photographs are worth more than the sheet


def blueprint_figs(sid, c, d, enter=None):
    """The drawings' scene as one blue sheet: every drawing is drawn in from the left, its number and name underlined as it stands."""
    from figtext import fig_cap
    figs = sheet_figures(c)
    k = len(figs)
    X, Y, W, H, gap = 90, 262, 1740, 560, 60
    ratio = [max(.55, min(2.4, f["w"] / f["h"])) for f in figs]
    ws = [min((W - gap * (k - 1)) * r / sum(ratio), H * f["w"] / f["h"] + 40) for r, f in zip(ratio, figs)]
    ws = [max(430, w) for w in ws]  # room for a drawing's name under a narrow one
    if (over := sum(ws) + gap * (k - 1)) > W:
        ws = [w * (W - gap * (k - 1)) / (over - gap * (k - 1)) for w in ws]
    x = X + (W - sum(ws) - gap * (k - 1)) / 2
    cells, js = "", [f'    tl.fromTo(["#{sid}-eye", "#{sid}-title"], {{ opacity: 0, y: 22 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out", stagger: 0.1 }}, 0.2);',
                     f'    tl.fromTo("#{sid}-tb", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power1.out" }}, 0.9);']
    step = min(1.5, (d - 2.6) / k)
    for i, (f, w) in enumerate(zip(figs, ws)):
        s = min((w - 40) / f["w"], (H - 40) / f["h"])
        iw, ih = f["w"] * s, f["h"] * s
        t = 0.5 + i * step
        ticks = "".join(f'<i class="bs-t" style="{a}: -2px; {b}: -2px; border-{a}-width: 4px; border-{b}-width: 4px"></i>' for a in ("top", "bottom") for b in ("left", "right"))
        cells += (f'<div class="bs-c" id="{sid}-c{i}" style="left: {x:.0f}px; top: {Y}px; width: {w:.0f}px; height: {H}px">{ticks}'
                  f'<img id="{sid}-i{i}" src="assets/fig/{E(_ink_of(f))}" alt="명세서 도면 {i + 1}" style="left: {(w - iw) / 2:.0f}px; top: {(H - ih) / 2:.0f}px; width: {iw:.0f}px; height: {ih:.0f}px" />'
                  f'<b class="bs-s" id="{sid}-s{i}"></b></div>'
                  f'<div class="bs-n" style="left: {x:.0f}px; top: {Y + H + 14}px; width: {w:.0f}px"><span id="{sid}-n{i}">{fig_cap(f, i, w, 30, " · ")}</span><u id="{sid}-u{i}"></u></div>')
        js += [f'    tl.fromTo("#{sid}-c{i} .bs-t", {{ opacity: 0, scale: 1.6 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "power2.out" }}, {t:.2f});',
               f'    tl.fromTo("#{sid}-i{i}", {{ clipPath: "inset(0% 100% 0% 0%)" }}, {{ clipPath: "inset(0% 0% 0% 0%)", duration: 1.25, ease: "power1.inOut" }}, {t + 0.1:.2f});',
               f'    tl.fromTo("#{sid}-s{i}", {{ x: 0, opacity: 1 }}, {{ x: {w - 4:.0f}, duration: 1.25, ease: "power1.inOut" }}, {t + 0.1:.2f});',
               f'    tl.to("#{sid}-s{i}", {{ opacity: 0, duration: 0.25, ease: "power1.out" }}, {t + 1.3:.2f});',
               f'    tl.fromTo("#{sid}-n{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4, ease: "power1.out" }}, {t + 0.7:.2f});',
               f'    tl.fromTo("#{sid}-u{i}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.6, ease: "expo.out" }}, {t + 0.95:.2f});']
        x += w + gap
    beat = 0.5 + (k - 1) * step + 2.0
    for i in range(k):  # then each frame lights up once more, in turn
        if beat + 0.75 < d - 0.4:
            js.append(f'    tl.to("#{sid}-c{i} .bs-t", {{ borderColor: "{AMBER}", scale: 1.25, duration: 0.3, ease: "sine.inOut", yoyo: true, repeat: 1 }}, {beat:.2f});')
        beat += 0.8
    lab = str(c.get("patlabel") or "등록특허")
    block = "".join(f'<div><small>{E(a)}</small><b>{E(v)}</b></div>' for a, v in (("발명의 명칭", c["title"]), ("등록번호" if lab.startswith("등록") else "공개번호", c["regno"])))
    css = MONO + _sheet_css(sid) + f"""
    #{sid}-title {{ font-size: 58px; }}
    .bs-c {{ position: absolute; border: 1px solid {A.rgba(INK, 0.3)}; background: {A.rgba("#06182c", 0.35)}; }}
    .bs-c img {{ position: absolute; max-width: none; }}
    .bs-t {{ position: absolute; width: 34px; height: 34px; border: 0 solid {INK}; }}
    .bs-s {{ position: absolute; left: 0; top: 0; width: 4px; height: 100%; background: {AMBER}; box-shadow: 0 0 24px 6px {A.rgba(AMBER, 0.45)}; }}
    .bs-n {{ position: absolute; height: 50px; }}
    .bs-n span {{ position: relative; display: block; font-size: 30px; font-weight: 600; white-space: nowrap; color: {PALE}; }}
    .bs-n span b {{ color: {AMBER}; }}
    .bs-n u {{ position: absolute; left: 0; bottom: 0; width: 100%; height: 4px; background: {AMBER}; transform-origin: 0% 50%; }}"""
    body = f"""
      <div id="{sid}-grid" data-layout-ignore></div><div id="{sid}-frame" data-layout-ignore></div>
      <div id="{sid}-eye">FROM THE SPECIFICATION</div>
      <div id="{sid}-title">명세서 <span style="color: {AMBER}">도면</span>으로 보는 기술</div>
      {cells}
      <div id="{sid}-tb">{block}</div>
"""
    js.append(f"    tl.set({{}}, {{}}, {d});")
    return _sheet(sid, css, body, js, enter)


def _sheet_css(sid):
    """The blue paper: grid, frame, headings and the title block of both blueprint scenes."""
    return f"""
    #{sid}-in {{ background: {BLUE}; color: {INK}; }}
    #{sid}-grid {{ position: absolute; inset: 0 0 -160px 0; background-image: linear-gradient({A.rgba(INK, 0.1)} 1px, transparent 1px), linear-gradient(90deg, {A.rgba(INK, 0.1)} 1px, transparent 1px),
      linear-gradient({A.rgba(INK, 0.045)} 1px, transparent 1px), linear-gradient(90deg, {A.rgba(INK, 0.045)} 1px, transparent 1px); background-size: 150px 150px, 150px 150px, 30px 30px, 30px 30px; }}
    #{sid}-frame {{ position: absolute; left: 44px; right: 44px; top: 80px; bottom: 52px; border: 2px solid {A.rgba(INK, 0.55)}; }}
    #{sid}-eye {{ position: absolute; left: 84px; top: 104px; font-family: "PlexMono", "Pretendard", monospace; font-size: 28px; font-weight: 500; letter-spacing: 0.08em; color: {AMBER}; }}
    #{sid}-title {{ position: absolute; left: 82px; top: 142px; font-weight: 800; letter-spacing: -0.03em; white-space: nowrap; }}
    #{sid}-tb {{ position: absolute; right: 44px; bottom: 52px; display: flex; border: 2px solid {A.rgba(INK, 0.55)}; background: {BLUE}; }}
    #{sid}-tb div {{ max-width: 1040px; padding: 8px 26px 10px; border-left: 2px solid {A.rgba(INK, 0.35)}; overflow: hidden; }}
    #{sid}-tb div:first-child {{ border-left: none; }}
    #{sid}-tb small {{ display: block; font-size: 28px; line-height: 1.25; font-weight: 500; color: {PALE}; white-space: nowrap; }}
    #{sid}-tb b {{ display: block; font-size: 28px; line-height: 1.3; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}"""


def _sheet(sid, css, body, js, enter):
    if sid[0] == "i":  # captions scale I's scenes, so its small text is 30 px (build_ghi)
        css = css.replace("font-size: 28px", "font-size: 30px")
    from build_def import scene
    html = scene(sid, 1920, 1080, css, body, "\n".join(js), "blueprint", enter=enter is None)
    return html if enter is None else html.replace("gsap.timeline({ paused: true });", "gsap.timeline({ paused: true });\n    " + enter, 1)


def _accent(title, color):
    """The part after '|' in the accent colour, as the templates write their titles."""
    a, _, b = str(title).partition("|")
    return E(a) + (f'<span style="color: {color}">{E(b)}</span>' if b else "")


def blueprint(sid, c, d, enter=None):
    """The whole scene file. enter: the template's own entry (A's slanted wipe), else the short fade of D, E and G."""
    pr = c["proof"]
    parts = pr["parts"][:6]
    n = len(parts)
    (cx, cy, cw, ch), (W, H) = _crop(c)
    # the list is as wide as its longest line, the drawing gets the rest
    need = max(max(em_width(p.get("d") or "") * 28, em_width(p["n"]) * 34 + (em_width(str(p.get("ref") or "")) * 32 + 30)) for p in parts)
    lw = round(min(600, max(390, need + 24)))
    lx = 1846 - lw
    bx, by, bw, bh = 84, 236, lx - 60 - 84, 672
    s = min(bw / cw, bh / ch)
    iw, ih = cw * s, ch * s
    ox, oy = bx + (bw - iw) / 2, by + (bh - ih) / 2
    R = 165
    zoom = min(2.4, max(1.9, 2 * R / max(1, min(iw, ih)) * 1.3))
    # the part itself, also when the content's point sits on its number; in a block diagram the middle of its box
    aims = [figaim.aim(_figure(c), p["x"], p["y"]) if _placed(p) else None for p in parts]

    def at(x, y):
        return ox + (x * W - cx) * s, oy + (y * H - cy) * s
    pos = [at(a[0], a[1]) if a else None for a in aims]
    held = [(*at(*a[2][:2]), *at(*a[2][2:])) if a and a[2] else None for a in aims]
    big = max((((b[2] - b[0]) ** 2 + (b[3] - b[1]) ** 2) ** 0.5 for b in held if b), default=0)
    if big:  # the largest box fits in the glass
        zoom = max(1.4, min(zoom, 2 * (R - 10) / big))

    def lens(p):  # the glass stays on the sheet; the part is always in its middle
        px, py = p
        return {"x": round(min(max(px - R, 60), lx - 40 - 2 * R)), "y": round(min(max(py - R, by - 8), 916 - 2 * R))}, \
               {"x": round(R - 4 - (px - ox) * zoom), "y": round(R - 4 - (py - oy) * zoom)}
    pitch = min(150, 672 / n)
    top = by + (672 - n * pitch) / 2
    rows = "".join(
        f'<div class="bp-row" id="{sid}-r{i}" style="top: {top + i * pitch:.0f}px; height: {pitch:.0f}px"><u id="{sid}-u{i}"></u>'
        f'<div class="n">{E(p["n"])}' + (f'<i>{E(str(p["ref"]))}</i>' if p.get("ref") not in (None, "") else "") + f'</div><div class="d">{E(p.get("d") or "")}</div></div>'
        for i, p in enumerate(parts))
    dots = "".join(f'<div class="bp-dot box" id="{sid}-m{i}" style="left: {b[0] - 5:.0f}px; top: {b[1] - 5:.0f}px; width: {b[2] - b[0] + 10:.0f}px; height: {b[3] - b[1] + 10:.0f}px"></div>' if (b := held[i])
                   else f'<div class="bp-dot" id="{sid}-m{i}" style="left: {p[0] - 13:.0f}px; top: {p[1] - 13:.0f}px"></div>' for i, p in enumerate(pos) if p)
    no = re.search(r"도\s*(\d+[a-z]?)", str(pr.get("figcap") or ""))
    title = pr.get("title") or "핵심 |구성"
    ink = f'assets/fig/{E(_ink_name(c))}'
    lab = str(c.get("patlabel") or "등록특허")
    cells = [("도면", pr.get("figcap") or "대표 도면"), ("발명의 명칭", c["title"]), ("등록번호" if lab.startswith("등록") else "공개번호", c["regno"])]
    block = "".join(f'<div><small>{E(k)}</small><b>{E(v)}</b></div>' for k, v in cells)
    css = MONO + _sheet_css(sid) + f"""
    #{sid}-title {{ font-size: {fit(str(title).replace("|", ""), 58, 1700)}px; }}
    #{sid}-fig {{ position: absolute; left: {ox:.0f}px; top: {oy:.0f}px; width: {iw:.0f}px; height: {ih:.0f}px; }}
    #{sid}-fig img {{ display: block; width: 100%; height: 100%; }}
    .bp-dot {{ position: absolute; width: 26px; height: 26px; border-radius: 50%; border: 4px solid {AMBER}; background: {A.rgba(BLUE, 0.6)}; }}
    .bp-dot.box {{ border-radius: 6px; background: none; }}
    #{sid}-lens {{ position: absolute; left: 0; top: 0; width: {2 * R}px; height: {2 * R}px; border-radius: 50%; border: 4px solid {AMBER}; background: #0a2747; overflow: hidden; box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5); }}
    #{sid}-lens img {{ position: absolute; left: 0; top: 0; width: {iw * zoom:.0f}px; height: {ih * zoom:.0f}px; max-width: none; }}
    .bp-row {{ position: absolute; left: {lx}px; width: {lw}px; padding-top: 15px; border-top: 2px solid {A.rgba(INK, 0.32)}; }}
    .bp-row u {{ position: absolute; left: 0; top: -4px; width: 100%; height: 5px; background: {AMBER}; transform-origin: 0% 50%; }}
    .bp-row .n {{ display: flex; justify-content: space-between; align-items: baseline; font-size: 34px; font-weight: 700; letter-spacing: -0.02em; white-space: nowrap; }}
    .bp-row .n i {{ font-family: "PlexMono", "Pretendard", monospace; font-style: normal; font-size: 30px; font-weight: 500; letter-spacing: 0; color: {AMBER}; }}
    .bp-row .d {{ margin-top: 3px; font-size: 28px; font-weight: 500; color: {PALE}; white-space: nowrap; }}"""
    body = f"""
      <div id="{sid}-grid" data-layout-ignore></div><div id="{sid}-frame" data-layout-ignore></div>
      <div id="{sid}-eye">{"FIG. " + no.group(1) + " / " if no else ""}{E(pr.get("eyebrow") or "ANATOMY")}</div>
      <div id="{sid}-title">{_accent(title, AMBER)}</div>
      <div id="{sid}-fig"><img src="{ink}" alt="{E(pr.get("figcap") or "대표 도면")}" /></div>
      {dots}{rows}
      <div id="{sid}-lens" data-layout-allow-overflow><img id="{sid}-zoom" src="{ink}" alt="" /></div>
      <div id="{sid}-tb">{block}</div>
"""
    t0, end = 2.2, d - 1.9
    step = (end - t0) / n
    seen = [i for i, p in enumerate(pos) if p]
    first = lens(pos[seen[0]])
    js = [f'    tl.fromTo(["#{sid}-eye", "#{sid}-title"], {{ opacity: 0, y: 22 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out", stagger: 0.1 }}, 0.2);',
          f'    tl.fromTo("#{sid}-fig", {{ clipPath: "inset(0% 100% 0% 0%)" }}, {{ clipPath: "inset(0% 0% 0% 0%)", duration: 1.7, ease: "power2.inOut" }}, 0.3);',
          '    tl.fromTo(".bp-row", { opacity: 0 }, { opacity: 0.6, duration: 0.5, ease: "power1.out", stagger: 0.07 }, 1.0);',
          f'    tl.fromTo("#{sid}-tb", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power1.out" }}, 1.3);',
          '    tl.fromTo(".bp-dot", { opacity: 0, scale: 0.3 }, { opacity: 1, scale: 1, duration: 0.4, ease: "back.out(1.7)", stagger: 0.07 }, 1.5);',
          '    tl.set(".bp-row u", { scaleX: 0 }, 0);',
          f'    tl.set("#{sid}-lens", {json.dumps(first[0])}, 0);', f'    tl.set("#{sid}-zoom", {json.dumps(first[1])}, 0);']
    for i in range(n):
        t = t0 + i * step
        if pos[i]:
            a, b = lens(pos[i])
            if i == seen[0]:
                js.append(f'    tl.fromTo("#{sid}-lens", {{ scale: 0, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.5, ease: "expo.out" }}, {t:.2f});')
            else:
                js += [f'    tl.to("#{sid}-lens", {{ {A_js(a)}, duration: 0.6, ease: "power2.inOut" }}, {t:.2f});',
                       f'    tl.to("#{sid}-zoom", {{ {A_js(b)}, duration: 0.6, ease: "power2.inOut" }}, {t:.2f});']
        js += [f'    tl.to("#{sid}-r{i}", {{ opacity: 1, duration: 0.3, ease: "power1.out" }}, {t + 0.2:.2f});',
               f'    tl.to("#{sid}-u{i}", {{ scaleX: 1, duration: 0.5, ease: "expo.out" }}, {t + 0.2:.2f});',
               f'    tl.to("#{sid}-r{i}", {{ opacity: 0.6, duration: 0.3, ease: "power1.out" }}, {t + step + 0.1:.2f});',
               f'    tl.to("#{sid}-u{i}", {{ opacity: 0, duration: 0.3, ease: "power1.out" }}, {t + step + 0.1:.2f});']
    # the glass goes away and the whole drawing stands there with all its parts
    js += [f'    tl.to("#{sid}-lens", {{ scale: 0, opacity: 0, duration: 0.45, ease: "power3.in" }}, {end + 0.05:.2f});',
           f'    tl.to(".bp-row", {{ opacity: 1, duration: 0.4, ease: "power1.out" }}, {end + 0.45:.2f});',
           f'    tl.fromTo(".bp-dot", {{ scale: 1 }}, {{ scale: 1.15, duration: 0.25, ease: "power2.out", stagger: 0.05, immediateRender: false }}, {end + 0.45:.2f});',
           f'    tl.to(".bp-dot", {{ scale: 1, duration: 0.3, ease: "power2.inOut", stagger: 0.05 }}, {end + 0.75:.2f});',
           f"    tl.set({{}}, {{}}, {d});"]
    return _sheet(sid, css, body, js, enter)


def A_js(o):
    return ", ".join(f"{k}: {v}" for k, v in o.items())


# ----------------------------------------------------------------------- quote
def quote_on(c):
    """The content has a claim to quote that can be laid out (problems() reports what is wrong with one that cannot)."""
    q = c.get("quote")
    return isinstance(q, dict) and isinstance(q.get("text"), str) and bool(q["text"].strip()) and _marks_at(q) is not None


def _marks_at(q):
    """[(start, end, mark)] of the marked phrases in text, in reading order; None when one is missing or two overlap."""
    ms = q.get("marks")
    if not isinstance(ms, list) or not 2 <= len(ms) <= 3 or any(not isinstance(m, dict) or not m.get("t") or not m.get("n") for m in ms):
        return None
    out, at = [], 0
    for m in ms:
        i = q["text"].find(str(m["t"]), at)
        if i < 0:
            return None
        at = i + len(str(m["t"]))
        out.append((i, at, m))
    return out


def quote_len(c):
    """Seconds the scene needs: a phrase is marked, its note is read, then the next; a long claim is held until it can be read
    (the renderer's floor for a block of text: three quarters of 0.5 s + 0.3 s a word, the numbers over the marks counted)."""
    n = len(c["quote"]["marks"])
    words = len(str(c["quote"]["text"]).split()) + 2 * n
    return round(max(2.9 + 2.6 * n, 0.75 * (0.5 + 0.3 * words) + 0.7), 1)


def _note_size(notes, room):
    """One size for all the notes: each on one line when that is still large, else two; never past the page's right margin."""
    one = min(fit(t, 42, room - 8) for t in notes)
    return one if one >= 36 else min(fit(t, 42, room * 1.8) for t in notes)


def quote_core(sid, c, d, x, y, w=1130, h=610):
    """(css, html, js lines) of the page and the notes beside it, for a scene of 1920 x 1080. x, y: the page's corner."""
    q = c["quote"]
    import variety
    band, low = ("62%", "68%") if variety.pick(c, "pen") == "marker" else ("10%", "80%")  # a highlighter over the words, or a line under them
    marks = _marks_at(q)
    inner, room = w - 140, h - 150
    fs = next((f for f in range(46, 33, -1) if (A.line_count(q["text"], f, inner - 30) + 0.2) * f * 1.86 <= room), 34)
    lh = max(1.86, min(2.2, room / (A.line_count(q["text"], fs, inner - 30) * fs)))  # few lines: further apart, down the page
    text, at = "", 0
    for i, (a, b, m) in enumerate(marks):
        # the number hangs over the phrase's end and takes no room, so it is never alone at the start of a line; every stretch is
        # an element of its own (the renderer put a loose stretch of text before the element it follows)
        text += (f'<span>{E(q["text"][at:a])}</span><span class="q-h" id="{sid}-h{i}">{E(q["text"][a:b])}</span>'
                 f'<span class="q-a"><b class="q-k" id="{sid}-k{i}" data-layout-allow-overlap>{i + 1}</b></span>')
        at = b
    text += f'<span>{E(q["text"][at:])}</span>'
    nx, nw = x + w + 56, 1920 - x - (x + w + 56)  # the right margin equals the left one
    pitch, ns = h / len(marks), _note_size([m["n"] for _, _, m in marks], nw - 62)
    notes = "".join(
        f'<div class="q-n" id="{sid}-n{i}" style="top: {y + i * pitch + 6:.0f}px"><b class="q-b">{i + 1}</b><div class="q-t" style="font-size: {ns}px">{E(m["n"])}</div>'
        + (f'<div class="q-s">{E(m["s"])}</div>' if m.get("s") else "") + '</div>' for i, (_, _, m) in enumerate(marks))
    css = SERIF + f"""
    #{sid}-page {{ position: absolute; left: {x}px; top: {y}px; width: {w}px; height: {h}px; padding: 44px 70px; background: #fffdf7; color: #26241f; box-shadow: 0 30px 90px rgba(20, 14, 0, 0.28); }}
    #{sid}-page h6 {{ display: flex; justify-content: space-between; margin-bottom: 20px; font-family: "NotoSerifKR", serif; font-size: 34px; font-weight: 700; }}
    #{sid}-page h6 span {{ font-family: "Pretendard", sans-serif; font-size: 30px; font-weight: 500; color: #6a6253; }}
    #{sid}-page p {{ font-family: "NotoSerifKR", serif; font-size: {fs}px; line-height: {lh:.2f}; font-weight: 500; word-break: keep-all; overflow-wrap: anywhere; text-wrap: wrap; }}
    .q-h {{ padding: 0 3px; background: linear-gradient({MARK[band]}, {MARK[band]}) no-repeat 0 {low} / 0% {band}; }}
    .q-k, .q-b {{ display: inline-block; width: 40px; height: 40px; border-radius: 50%; background: {YELLOW}; color: #26241f; font-family: "Pretendard", sans-serif; font-size: 30px; font-weight: 800; line-height: 40px; text-align: center; }}
    .q-a {{ position: relative; margin-right: 14px; }}
    .q-k {{ position: absolute; left: -12px; bottom: 0.98em; width: 36px; height: 36px; line-height: 36px; }}
    .q-n {{ position: absolute; left: {nx}px; width: {nw}px; padding-left: 62px; }}
    .q-b {{ position: absolute; left: 0; top: 6px; }}
    .q-t {{ font-weight: 800; line-height: 1.28; letter-spacing: -0.03em; word-break: keep-all; text-wrap: balance; }}
    .q-s {{ margin-top: 10px; font-size: 30px; font-weight: 500; line-height: 1.42; opacity: 0.78; word-break: keep-all; text-wrap: balance; }}"""
    page = (f'<div id="{sid}-page"><h6><b>【청구항 {E(q.get("claim", 1))}】</b><span>{E(c.get("patlabel", "등록특허"))} 제{E(c["regno"])}호</span></h6><p>{text}</p></div>{notes}')
    js = [f'    tl.fromTo("#{sid}-page", {{ opacity: 0, y: 70, rotation: -0.8 }}, {{ opacity: 1, y: 0, rotation: 0, duration: 0.9, ease: "expo.out" }}, 0.35);',
          '    tl.set(".q-k", { opacity: 0, scale: 0.3 }, 0);']
    t0 = 1.7
    step = (d - 1.0 - t0) / len(marks)
    for i in range(len(marks)):
        t = t0 + i * step
        js += [f'    tl.fromTo("#{sid}-h{i}", {{ backgroundSize: "0% {band}" }}, {{ backgroundSize: "100% {band}", duration: 0.9, ease: "power1.inOut" }}, {t:.2f});',
               f'    tl.to("#{sid}-k{i}", {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.7)" }}, {t + 0.75:.2f});',
               f'    tl.fromTo("#{sid}-n{i}", {{ opacity: 0, x: -26 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }}, {t + 0.6:.2f});']
    js.append(f"    tl.set({{}}, {{}}, {d});")
    return css, page, js


def quote_scene_a(c, pal, d):
    """A, in the claim flow (signature.type claim): the claim's own sentence before its anatomy."""
    from build_sig import heading, sc
    css, page, js = quote_core("cq", c, d, 140, 266)
    b = pal[1]
    css = _pretendard() + css + f"""
    #cq-glow {{ right: -200px; top: 40px; background: radial-gradient(circle, {A.rgba(b, 0.26)} 0%, rgba(0, 0, 0, 0) 66%); }}
    #cq-note {{ position: absolute; left: 140px; top: 912px; font-size: 28px; font-weight: 500; color: #9a9aae; }}
    .q-n {{ font-family: "Pretendard", sans-serif; }}"""
    body = heading("cq", "CLAIM", c["quote"].get("title") or "청구항, |쉬운 말로") + f'\n      {page}\n      <div id="cq-note">{QUOTE_NOTE}</div>'
    js.append('    tl.fromTo("#cq-note", { opacity: 0 }, { opacity: 1, duration: 0.6, ease: "power1.out" }, 1.0);')
    return sc("cq", pal, css, body, js, d)


def _pretendard():
    from build_def import FONT
    return FONT + "\n"


def quote_scene_i(c, pal, d):
    """I, in the place of the drawings' scene."""
    import build_ghi as G
    fr, fjs = G.i_frame("iq", c, "청구항")
    css, page, js = quote_core("iq", c, d, 120, 262)
    title = c["quote"].get("title") or "청구항, |쉬운 말로"
    body = f"""{fr}
      <div class="kick" id="iq-k" style="position: absolute; left: 120px; top: 132px">CLAIM</div>
      <div class="hd" id="iq-t" style="position: absolute; left: 120px; top: 174px; font-size: {fit(G.plain(title), 54, 1600)}px; white-space: nowrap">{G.accent(title, "acc")}</div>
      {page}{G.i_foot("iq", c, QUOTE_NOTE)}"""
    js = fjs + [G.up("#iq-k", 0.3), G.up("#iq-t", 0.4), G.up("#iq-ft", 1.0)] + js
    return G.iscene("iq", G.i_css() + "\n" + css, body, "\n".join(js))


def quote_scene_j(c, pal, d):
    """J: the page lies in the patent's own world."""
    import build_j as J
    import illust
    W, _, _ = illust.cast(c)
    wsvg, amb = illust.world(W, "jq", illust.seed(c))
    css, page, js = quote_core("jq", c, d, 110, 296, 1130, 580)
    css += f"""
    .q-n {{ color: {J.INK}; margin-top: 22px; }}
    #jq-back {{ position: absolute; left: 1264px; top: 286px; width: 590px; height: 600px; border-radius: 30px; }}
    #jq-note {{ position: absolute; left: 110px; top: 896px; padding: 4px 18px; border-radius: 14px; background: rgba(255, 253, 248, 0.92); font-size: 28px; color: {J.MUTED}; }}"""
    body = (J.stage("jq", wsvg) + J.haze(0.35) + J.title("jq", "CLAIM", J.grad_text(c["quote"].get("title") or "청구항, |쉬운 말로", "ac"), 60)
            + f'<div class="cd" id="jq-back" data-layout-ignore></div>{page}<div id="jq-note">{QUOTE_NOTE}</div>')
    js = [J.cam("jq", d, 1.0, 1.03)] + amb(0, d) + [J.up("#jq-tc", 0.2, 0, 0.9, 30), J.up("#jq-back", 0.5, 0, 0.8, 40), J.up("#jq-note", 1.0, dist=16)] + js
    return J.jscene("jq", pal, css, body, js)


def quote_scene_k(c, pal, d):
    """K: the page as a thick board on the slanted ground."""
    import build_k as K
    css, page, js = quote_core("kq", c, d, 110, 270, 1130, 610)
    css += f"""
    #kq-page {{ box-shadow: {K.edge(K.tint(pal[1], 0.5), 10)}, 26px 34px 60px rgba(20, 40, 70, 0.14); }}
    .q-n {{ color: {K.INK}; }}
    #kq-note {{ position: absolute; left: 110px; top: 922px; font-size: 28px; color: {K.MUTED}; }}"""
    title = K.title("kq", "CLAIM", K.grad_text(c["quote"].get("title") or "청구항, |쉬운 말로", "ac"))
    body = K.ground("kq", pal, c) + title + f'{page}<div id="kq-note">{QUOTE_NOTE}</div>'
    return K.kscene("kq", pal, css, body, [K.drift("kq", d)] + K.heads("kq") + [K.up("#kq-note", 1.0, dist=16)] + js, c=c)


QUOTES = {"I": ("iq", quote_scene_i), "J": ("jq", quote_scene_j), "K": ("kq", quote_scene_k)}


def slots_quote(c, total, slots, qid="iq"):
    """The slots with the quote where the drawings were, as long as it needs; the scenes after it move back."""
    out, shift = [], 0.0
    for sid, f, st, du in slots:
        if f.endswith("-figures"):
            q = quote_len(c)
            out.append((qid, f"{qid}-quote", st, q))
            shift = q - du
        else:
            out.append((sid, f, round(st + shift, 2), du))
    return round(total + shift, 2), out


# ----------------------------------------------------------------------- checks (validate.py)
_NUMERAL = re.compile(r"\(\s*\d+[a-z]?(?:\s*[,~-]\s*\d+[a-z]?)*\s*\)")
_STRONG = ("모든", "항상", "반드시", "유일", "최초", "최고", "완벽", "절대", "오직", "뿐")


def _bare(s):
    """Letters only: spaces, reference numerals and the gazette's page heads left out, so a line break does not matter."""
    s = re.sub(r"등록특허\s*10-\d{7}|공개특허\s*10-\d{4}-\d{7}|-\s*\d+\s*-|=====PAGE=====|\[\d{4}\]", "", s)
    return re.sub(r"\s", "", _NUMERAL.sub("", s))


def astray(text, bare):
    """The first stretch of text (between its ellipses) that is not in bare, the gazette's own words, in that order; else None."""
    at = 0
    for seg in re.split(r"…|\.\.\.", text):
        b = _bare(seg)
        i = bare.find(b, at)
        if i < 0:
            return seg.strip()
        at = i + len(b)
    return None


def claim_text(appno, no, root=None):
    """(text, exact): claim no as biblio.json has it, else the whole gazette text (exact False); ('', False) when not collected."""
    d = os.path.join(root or ROOT, "data", "patents", str(appno))
    try:
        with open(os.path.join(d, "biblio.json"), encoding="utf-8") as fh:
            for t in json.load(fh).get("claims") or []:
                if re.match(rf"\s*{int(no)}\s*\.", str(t)):
                    return str(t), True
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    try:
        with open(os.path.join(d, "fulltext.txt"), encoding="utf-8", errors="replace") as fh:
            return fh.read(), False
    except OSError:
        return "", False


def problems(c, template=None, root=None):
    """(errors, warnings) of proof.look and quote."""
    errs, warn = [], []
    pr = c.get("proof") if isinstance(c.get("proof"), dict) else {}
    look = pr.get("look")
    if look not in (None, "") and look not in LOOKS:
        errs.append(f"proof.look 잘못됨: {look!r} - {'|'.join(LOOKS)} 또는 필드 삭제")
    elif why := why_not_blueprint(c):
        warn.append(f"proof.look 청사진 불가: {why} → 보통 구성 장면으로 만듦")
    elif look and template and template in "BCF":
        warn.append(f"proof.look: 세로형 {template}에는 청사진 장면이 없음(가로형 A·D·E·G~K)")
    seen = set()
    for where, n, x, y in figaim.on_numbers(c, root or ROOT):
        if (n, x, y) not in seen:
            seen.add((n, x, y))
            warn.append(f"{where} '{n}': x·y가 부품이 아니라 부호 숫자 위에 있음 → 부품 자리는 x {x}, y {y}쯤(도면에서 확인)")
    q = c.get("quote")
    if q is None:
        return errs, warn
    if not isinstance(q, dict):
        return errs + ['quote: {"claim", "text", "marks"} 객체여야 함'], warn
    text, no, ms = q.get("text"), q.get("claim"), q.get("marks")
    if not isinstance(no, int) or isinstance(no, bool) or no < 1:
        errs.append("quote.claim: 청구항 번호(1 이상의 정수)")
    if not isinstance(text, str) or not text.strip():
        errs.append("quote.text: 청구항 원문 필요")
    if not isinstance(ms, list) or not 2 <= len(ms) <= 3:
        errs.append("quote.marks 2~3개")
    if q.get("title") is not None and not isinstance(q["title"], str):
        errs.append("quote.title: 문자열이어야 함")
    if errs:
        return errs, warn
    for i, m in enumerate(ms):
        if not isinstance(m, dict) or any(not isinstance(m.get(k), str) or not m[k].strip() for k in ("t", "n")) or not isinstance(m.get("s", ""), str):
            errs.append(f"quote.marks[{i}]: t(청구항 문구)와 n(쉬운 말) 문자열 필요, s(짧은 풀이)는 선택")
    if errs:
        return errs, warn
    for label, t, most in [("quote.text", text, 190), ("quote.title", (q.get("title") or "").replace("|", ""), 22)] + [
            x for i, m in enumerate(ms) for x in ((f"quote.marks[{i}].t", m["t"], 34), (f"quote.marks[{i}].n", m["n"], 18), (f"quote.marks[{i}].s", m.get("s", ""), 26))]:
        if em_width(t) > most and t:
            errs.append(f"{label} 너무 김({em_width(t):.1f}em > {most}): {t[:40]}" + (" → 앞뒤를 '…'로 줄이기" if label == "quote.text" else ""))
    if _marks_at(q) is None:
        errs.append("quote.marks[].t는 quote.text 안에 그대로, 읽는 순서대로, 겹치지 않게")
    src, exact = claim_text(c.get("appno"), no, root)
    where = f"청구항 {no}" if exact else "공보 글"
    if not src:
        warn.append("quote: 모아 둔 공보가 없어 청구항 원문과 대조하지 못함(kipris.py로 먼저 수집)")
        return errs, warn
    if bad := astray(text, _bare(src)):
        errs.append(f"quote.text가 {where}과 다름: \"{bad[:50]}\" → 원문을 한 글자도 바꾸지 말고, 뺀 곳은 '…'")
    digits = set(re.findall(r"\d+(?:\.\d+)?", text if not exact else src))
    for i, m in enumerate(ms):
        for k in ("n", "s"):
            t = m.get(k) or ""
            if bad := [x for x in re.findall(r"\d+(?:\.\d+)?", t) if x not in digits]:
                errs.append(f"quote.marks[{i}].{k}: 청구항에 없는 수({', '.join(bad)})")
            if bad := [x for x in _STRONG if x in t and x not in text]:
                warn.append(f"quote.marks[{i}].{k}: \"{bad[0]}\"는 청구항보다 넓거나 좁게 들림 - 청구항에 없는 단정은 빼기")
    if template and not (template in QUOTES or template in "AS" and isinstance(c.get("signature"), dict)):
        warn.append("quote: 청구항 문장 장면은 A의 시그니처(signature)와 I·J·K에만 들어감")
    return errs, warn
