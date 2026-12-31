"""One optional scene that shows the invention's key condition as a moving picture, in the place of the drawings' scene (every template).

scene = {"type": "blend", "claim": 1, "title": "…|…", "result": "콩 소시지 반죽", "items": [{"n": "콩 분말", "lo": 100, "hi": 100}, …], "u": "중량부"}
    Mixing ratio: the ingredients are poured into a jar one after another (2-8), then a whisk works them into one mass.
    items[].form ("powder" | "liquid") and items[].c ("#rrggbb") are read from the name when left out.
scene = {"type": "spiral", "claim": 1, "stages": [{"n": "수침", "lo": 20, "hi": 28, "u": "시간"}, …]}
    How long it takes: one lap a day (an hour, half a day or a week when the whole is shorter or longer), 2-6 stages.
scene = {"type": "grain", "claim": 1, "done": "익은 전분", "stages": [{"n": "증기 처리", "d": "110~120℃ · 1~10분", "lo": 18, "hi": 77}, …]}
    A share that grows in 1-3 stages, as a hundred granules in one kernel (100 granules = 100 %).
"claim" is the claim the numbers stand in (0 or left out: the description; "source" says it in words then). A video whose
content has no "scene" is built as before.
"""
import json
import math
import re

import explain_js
from build import E, em_width, fit, wrap_fit, even_wrap

TYPES = ("blend", "spiral", "grain")
SID, FILE = "xs", "xs-explain"
EYE = {"blend": "배합 비율", "spiral": "걸리는 시간", "grain": "알갱이 속 변화"}
HOURS = {"분": 1 / 60, "시간": 1.0, "일": 24.0, "주": 168.0}
# lap (hours): (word of a lap, counter in the middle, marks around it)
LAPS = {1: ("한 시간", "시간째", ("0분", "15", "30", "45")), 12: ("열두 시간", "바퀴째", ("0시간", "3", "6", "9")),
        24: ("하루", "일째", ("0시간", "6", "12", "18")), 168: ("일주일", "주째", ("0일", "1", "2", "3", "4", "5", "6"))}
HUES = ("#4aa3bd", "#e0a526", "#8c7bd6", "#5fa848", "#e2703a", "#c9568a")
LIQUID = re.compile(r"(물|수|유|액|즙|유지|기름|오일|시럽|주정|에탄올|알코올|간장|식초|우유|젖산|꿀|육수|음료)$")
TINTS = (("콩|대두|메주|된장", "#e3b85a"), ("소금|설탕|당류|젖산칼슘|염화", "#ffffff"), ("전분|쌀|밀가루|찹쌀|탈지|분유", "#fff3d6"), ("유지|기름|오일|꿀|시럽|올리고당", "#f3d06a"),
         ("버섯|커피|카카오|흑", "#9c8670"), ("글루텐|단백|효모|맥아|엿기름|누룩", "#d6a472"), ("녹|엽|시금치|쑥|케일|채소|양배추|클로렐라", "#7fae5c"),
         ("고추|토마토|딸기|홍|비트|육|고기", "#d8604a"), ("포도|자색|자두|블루베리|아로니아", "#8a5a9e"), ("감귤|당근|호박|살구|오렌지", "#ef9a3c"),
         ("물|수$|식초|주정|에탄올|알코올", "#a9d2dc"), ("우유|요구르트|크림", "#fbf6ea"))
SPARE = ("#e3b85a", "#8fb9a8", "#d6a472", "#b7a3cf", "#e59a7a", "#c9c27a", "#8aa7cf", "#cf8f9f")


def on(c):
    """The content has a scene that can be drawn (problems() reports what is wrong with one that cannot)."""
    return isinstance(c.get("scene"), dict) and not _faults(c["scene"])


def swap(c, total, slots):
    """(total, slots) with this scene where the drawings' scene was, as long as it needs; the scenes after it move back."""
    if not on(c):
        return total, slots
    out, shift = [], 0.0
    for sid, f, st, du in slots:
        if f.endswith("-figures"):
            d = max(du, length(c["scene"]))
            out.append((SID, FILE, round(st + shift, 2), d))
            shift += d - du
        else:
            out.append((sid, f, round(st + shift, 2), du))
    return round(total + shift, 2), out


# ----------------------------------------------------------------------- the numbers
def _num(v):
    return f"{v:g}"


def span(o, u=""):
    """'140~180', with the unit after it."""
    return (_num(o["lo"]) if o["lo"] == o["hi"] else f'{_num(o["lo"])}~{_num(o["hi"])}') + u


def _pour(s):
    """(first pour, seconds from one pour to the next, start of the whisk)."""
    n = len(s["items"])
    pitch = min(1.0, max(0.68, 5 / n))
    return 1.0, pitch, round(1.0 + n * pitch + 0.2, 2)


def length(s):
    """Seconds the scene needs."""
    if s["type"] == "blend":
        return round(_pour(s)[2] + 2.3 + 1.5, 1)
    if s["type"] == "spiral":
        return round(_turn(s) + 0.8 + 1.7, 1)
    return round(0.9 + len(s["stages"]) * _cook(s) + 1.7, 1)


def _turn(s):
    return round(min(7.0, 4.2 + 0.56 * len(s["stages"])), 2)


def _cook(s):
    return 2.9 if len(s["stages"]) < 3 else 2.4


def _hours(st):
    return (st["lo"] + st["hi"]) / 2 * HOURS[st["u"]]


def lap_of(s):
    """Hours of one lap: the shortest that brings the whole time to four and a half laps or fewer (None when no lap does)."""
    total = sum(map(_hours, s["stages"]))
    return next((k for k in LAPS if total <= k * 4.5), None)


def _tint(m, i, taken):
    if m.get("c"):
        return m["c"]
    c = next((v for k, v in TINTS if re.search(k, m["n"])), None)
    return c if c and c not in taken else next(x for x in SPARE[i:] + SPARE if x not in taken)


def _liquid(m):
    return m["form"] == "liquid" if m.get("form") else bool(LIQUID.search(m["n"]) and not re.search(r"분말|가루|분유", m["n"]))


def _blend(cols, parts):
    rgb = [[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in cols]
    return "#" + "".join(f"{round(sum(p * v[i] for p, v in zip(parts, rgb)) / sum(parts)):02x}" for i in range(3))


def note(s):
    """The line under the picture: where the numbers come from and how to read it."""
    src = f'청구항 {s["claim"]}' if s.get("claim") else s.get("source") or "명세서"
    how = {"blend": "층 두께는 범위의 가운데 값(모식)", "spiral": "호의 길이는 범위의 가운데 값", "grain": "알갱이 100개 = 100%(모식)"}[s["type"]]
    return f"자료: {src} · {how}"


def eye(s):
    e = s.get("eyebrow") or EYE[s["type"]]
    return f'{e} · {s["u"]}' if s["type"] == "blend" and s.get("u") else e


def title(s):
    if s.get("title"):
        return s["title"]
    if s["type"] == "spiral":
        return f"한 바퀴가 |{LAPS[lap_of(s)][0]}"
    return "이 비율로 |섞습니다" if s["type"] == "blend" else f'{s.get("done") or "익은 전분"}이 |늘어납니다'


def spoken(c):
    """The line of the automatic script."""
    from narration import josa
    s = c["scene"]
    if s["type"] == "blend":
        names = [m["n"] for m in s["items"]]
        return f'{josa(", ".join(names[:3]) + (" 등" if len(names) > 3 else ""), "을를")} 정해진 비율로 섞습니다.'
    if s["type"] == "spiral":
        long = max(s["stages"], key=_hours)
        return f'가장 오래 걸리는 단계는 {long["n"]}, {span(long, long["u"])}입니다.'
    last = s["stages"][-1]
    return f'{last["n"]} 뒤에는 {josa(s.get("done") or "익은 전분", "이가")} {span(last, "%")}에 이릅니다.'


# ----------------------------------------------------------------------- pictures: (svg, js) inside the box (x, y, w, h)
def _blend_art(s, T, box):
    x, y, w, h = box
    items, (t0, pitch, tm) = s["items"], _pour(s)
    jh = h - 250
    jw = min(w * 0.62, jh * 0.9, 470)
    jx, jy = x + (w - jw) / 2, y + 205
    mids = [(m["lo"] + m["hi"]) / 2 for m in items]
    cols = []
    for i, m in enumerate(items):
        cols.append(_tint(m, i, cols))
    room = jh * 0.84
    hs = [max(8.0, room * v / sum(mids)) for v in mids]
    hs = [v * room / sum(hs) for v in hs]
    dough = _blend(cols, [v * (0.12 if re.search(r"(물|수|액)$", m["n"]) else 1) for m, v in zip(items, mids)])  # water does not colour the mass
    P = {"x": round(jx, 1), "y": round(jy, 1), "w": round(jw, 1), "h": round(jh, 1), "tm": tm, "ink": T["ink"], "dough": dough, "fill": round(room, 1),
         "items": [{"c": c, "h": round(v, 1), "t": round(t0 + i * pitch, 2), "p": round(pitch * 0.6, 2), "liquid": _liquid(m)} for i, (m, c, v) in enumerate(zip(items, cols, hs))]}
    R = 54
    jar = f"M{jx:.0f} {jy - 14:.0f}V{jy + jh - R:.0f}q0 {R} {R} {R}H{jx + jw - R:.0f}q{R} 0 {R} -{R}V{jy - 14:.0f}"
    svg = f"""<defs><clipPath id="xs-inside"><path d="{jar}z" /></clipPath><clipPath id="xs-bowlclip"><path d="M4 4H156Q150 84 80 84Q10 84 4 4z" /></clipPath></defs>
        <ellipse cx="{jx + jw / 2:.0f}" cy="{jy + jh + 14:.0f}" rx="{jw * 0.6:.0f}" ry="15" fill="{T["ink"]}" opacity="0.12" />
        <path d="{jar}z" fill="{T["glass"]}" />
        <g id="xs-whisk" opacity="0"><rect x="-9" y="-150" width="18" height="170" rx="9" fill="{T["sub"]}" />{"".join('<ellipse cx="0" cy="100" rx="50" ry="84" fill="none" stroke="' + T["sub"] + '" stroke-width="6" />' for _ in range(3))}</g>
        <g clip-path="url(#xs-inside)"><g id="xs-layers"></g><g id="xs-swirl"></g></g>
        <path id="xs-stream" d="" fill="#fff" /><g id="xs-fall"></g>
        <path d="{jar}" fill="none" stroke="{T["ink"]}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" /><path d="M{jx - 16:.0f} {jy - 17:.0f}H{jx + jw + 16:.0f}" stroke="{T["ink"]}" stroke-width="9" stroke-linecap="round" opacity="0.35" />
        <path d="M{jx + 30:.0f} {jy + 34:.0f}V{jy + jh - 90:.0f}" stroke="#ffffff" stroke-width="13" stroke-linecap="round" opacity="0.45" />
        <g id="xs-bowl" opacity="0"><path d="M0 0H160Q154 92 80 92Q6 92 0 0z" fill="{T["glass"]}" /><g clip-path="url(#xs-bowlclip)"><rect id="xs-load" x="0" y="6" width="160" height="80" fill="#fff" /></g><path d="M0 0H160Q154 92 80 92Q6 92 0 0z" fill="none" stroke="{T["ink"]}" stroke-width="6" stroke-linejoin="round" /></g>"""
    svg = svg.replace('id="xs-stream" d="" fill="#fff"', f'id="xs-stream" d="" fill="#fff" stroke="{T["ink"]}" stroke-opacity="0.2"')
    res = s.get("result") or ""
    lab = ""
    if res:
        lum = sum(k * int(dough[i:i + 2], 16) for k, i in zip((0.3, 0.59, 0.11), (1, 3, 5)))
        px = wrap_fit(res, 52, jw - 70, 2, 30)
        lab = f'<div id="xs-res" style="left: {jx + 20:.0f}px; top: {jy + jh * 0.5:.0f}px; width: {jw - 40:.0f}px; font-size: {px}px; color: {"#2a2119" if lum > 130 else "#ffffff"}">{even_wrap(res, px, jw - 70)}</div>'
    js = [f"    const P = {json.dumps(P)};", "    P.items.forEach((m) => { });", "    const draw = XS.blend(P);",
          "    const paint = (t) => { draw(t); const i = P.streamAt(t); XS.$(\"stream\").setAttribute(\"fill\", P.items[i].c); if (!P.items[i].liquid) XS.$(\"stream\").setAttribute(\"d\", \"\"); };"]
    js.pop(1)
    for i, m in enumerate(P["items"]):
        js.append(f'    tl.fromTo("#xs-b{i}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {m["p"] + 0.1:.2f}, ease: "power1.out" }}, {m["t"]:.2f});')
    if res:
        js.append(f'    tl.fromTo("#xs-res", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }}, {tm + 1.75:.2f});')
    rows = [(cols[i], m["n"], span(m), round(P["items"][i]["t"] - 0.2, 2), mids[i] / max(mids)) for i, m in enumerate(items)]
    return svg, lab, js, rows


def _spiral_art(s, T, box):
    x, y, w, h = box
    lap = lap_of(s)
    hours = [_hours(st) for st in s["stages"]]
    total = sum(hours)
    out = min(w, h) / 2 - 8
    W = 40 if out > 330 else 30
    r0 = max(out * 0.36, 150)  # room for the hours and the counter inside
    pitch = min(W * 2.05, (out - W / 2 - r0) / max(1, total / lap))
    if total < lap:
        r0, pitch = out * 0.7, 0
    cx, cy = x + w / 2, y + h / 2
    _, unit, marks = LAPS[lap]
    stages, at = [], 0.0
    for i, hh in enumerate(hours):
        stages.append({"a": round(at, 4), "b": round(at + hh, 4), "c": HUES[i]})
        at += hh
    P = {"cx": round(cx, 1), "cy": round(cy, 1), "r0": round(r0, 1), "pitch": round(pitch, 2), "lap": lap, "W": W, "total": round(total, 4), "unit": unit, "stages": stages, "D": _turn(s), "t0": 0.8}
    mr = r0 - W / 2 - (34 if pitch else 48)
    ticks = "".join(f'<div class="xs-tk" style="left: {cx + mr * math.sin(2 * math.pi * i / len(marks)) - 60:.0f}px; top: {cy - mr * math.cos(2 * math.pi * i / len(marks)) - 20:.0f}px">{t}</div>' for i, t in enumerate(marks))
    svg = (f'<g id="xs-turn"><path id="xs-track" d="" fill="none" stroke="{T["ink"]}" stroke-opacity="0.09" stroke-width="{W}" stroke-linecap="round" /><circle id="xs-head" r="{W / 2}" fill="{HUES[0]}" />'
           + "".join(f'<path id="xs-arc{i}" d="" fill="none" stroke="{HUES[i]}" stroke-width="{W}" />' for i in range(len(stages)))
           + f'<circle id="xs-tail" r="{W / 2}" fill="{HUES[0]}" /><circle id="xs-hand" r="{W * 0.21:.1f}" fill="#ffffff" /></g>')
    lab = f'{ticks}<div id="xs-lap" style="left: {cx - 110:.0f}px; top: {cy - 26:.0f}px">1{unit}</div>'
    js = [f"    const P = {json.dumps(P)};", "    const draw = XS.spiral(P), paint = draw;", "    let last = -9;",
          '    P.stages.forEach((s, i) => { const t = Math.max(draw.at(s.a), last + 0.45); last = t; tl.fromTo("#xs-r" + i, { opacity: 0, x: -22 }, { opacity: 1, x: 0, duration: 0.7, ease: "power3.out" }, t); });']
    rows = [(HUES[i], st["n"], span(st, st["u"]), None, None) for i, st in enumerate(s["stages"])]
    return svg, lab, js, rows


RAW, PALE, FULL = ("#cbb994", "#a48f64"), ("#f8d79b", "#dd9b3b"), ("#f39a2d", "#c76a10")


COLD = re.compile(r"발효|효소|숙성|배양|접종|침지|냉장")  # nothing is heated in these: no steam, no glow


def _grain_art(s, T, box):
    x, y, w, h = box
    pts = []
    for r in range(-5, 6):
        for q in range(-10, 11):
            X, Y = (q + (r & 1) / 2) * 57, r * 50
            pts.append((X, Y, (X / 450) ** 2 + (Y / 215) ** 2))
    pts = sorted(pts, key=lambda p: p[2])[:100]
    pts.sort(key=lambda p: -p[2])  # the skin first
    cook, st = _cook(s), s["stages"]
    P = {"pts": [[round(a, 1), round(b, 1)] for a, b, _ in pts], "raw": RAW, "pale": PALE, "full": FULL, "vapour": T["sub"],
         "stages": [{"lo": round(m["lo"]), "hi": round(m["hi"]), "a": m["lo"], "b": m["hi"], "f": max(len(_num(m[k]).partition(".")[2]) for k in ("lo", "hi")),
                    "hot": not COLD.search(m["n"]), "t": round(0.9 + i * cook, 2), "p": round(cook * 0.72, 2)} for i, m in enumerate(st)]}
    k = min(w / 1020, h / 860)
    body = "M-500 0C-480 -230 -140 -285 90 -265C360 -240 500 -120 505 10C500 170 280 262 0 262C-290 262 -490 170 -500 0z"
    svg = f"""<defs><radialGradient id="xs-gg" cx="0.4" cy="0.35" r="0.8"><stop offset="0" stop-color="#fffaf0" /><stop offset="1" stop-color="#dccba8" /></radialGradient>
        <radialGradient id="xs-gl"><stop offset="0.55" stop-color="#ffb04a" stop-opacity="0.75" /><stop offset="1" stop-color="#ffb04a" stop-opacity="0" /></radialGradient></defs>
        <g transform="translate({x + w / 2:.0f} {y + h / 2 + 75 * k:.0f}) scale({k:.3f})"><ellipse id="xs-glow" rx="640" ry="420" fill="url(#xs-gl)" opacity="0" /><g id="xs-steam"></g>
        <g transform="rotate(-12)"><g id="xs-swell"><path id="xs-kernel" d="{body}" fill="url(#xs-gg)" stroke="#e98a2b" stroke-width="7" /><g id="xs-cells"></g></g></g></g>"""
    js = [f"    const P = {json.dumps(P)};", "    const draw = XS.grains(P), paint = draw;"]
    return svg, "", js, [(None, m["n"], m, P["stages"][i]["t"] - 0.25, None) for i, m in enumerate(st)]


# ----------------------------------------------------------------------- the scene: text beside (wide) or under (tall) the picture
def core(c, T, text, art, top, size=66, note_y=None):
    """(css, html, js) for a page. T: ink, sub, acc, line, glass colours and title font css ("tf"). text: (x, w) of the text column,
    art: the picture's box, top: (eyebrow's top, list's top, list's bottom)."""
    s = c["scene"]
    svg, lab, js, rows = {"blend": _blend_art, "spiral": _spiral_art, "grain": _grain_art}[s["type"]](s, T, art)
    x, w = text
    tt = title(s)
    pl = tt.replace("|", "")
    ts = wrap_fit(pl, size, w - 10, 2) if em_width(pl) * size > w - 10 else size
    a, _, b = tt.partition("|")
    two = em_width(pl) * ts > w - 10
    br = "<br />" if two and b else ""
    ey, ly, lb = top
    head = (f'<div id="xs-e" style="left: {x}px; top: {ey}px">{E(eye(s))}</div>'
            f'<div id="xs-t" style="left: {x - 3}px; top: {ey + 44}px; width: {w}px; font-size: {ts}px">{E(a)}{br}<span class="xs-ac">{E(b)}</span></div>')
    ny = note_y or lb + 24
    body = head + f'<div id="xs-list">{_list(s, T, rows, x, w, ly, lb)}</div>{lab}<div id="xs-n" style="left: {x}px; top: {ny}px; font-size: {max(28, fit(note(s), 28, w if note_y is None else 1600))}px">{E(note(s))}</div>'
    W, H = T["page"]
    body = f'<svg id="xs-art" viewBox="0 0 {W} {H}" data-with-content data-layout-ignore data-layout-allow-overflow>{svg}</svg>' + body
    css = f"""
    #xs-art {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; overflow: visible; }}
    #xs-e, #xs-t, #xs-n, .xs-r, #xs-res, .xs-tk, #xs-lap {{ position: absolute; }}
    #xs-e {{ font-size: 30px; font-weight: 700; color: {T["acc"]}; white-space: nowrap; }}
    #xs-t {{ font-weight: 800; letter-spacing: -0.03em; line-height: 1.2; color: {T["ink"]}; {T.get("tf", "")} }}
    .xs-ac {{ color: {T["acc"]}; }}
    #xs-n {{ font-weight: 500; color: {T["sub"]}; white-space: nowrap; }}
    .xs-r {{ color: {T["ink"]}; white-space: nowrap; }}
    .xs-r i {{ position: absolute; left: 0; display: block; }}
    .xs-r b {{ position: absolute; font-weight: 800; letter-spacing: -0.02em; line-height: 1.2; }}
    .xs-r span {{ position: absolute; font-weight: 600; line-height: 1.2; color: {T["sub"]}; }}
    .xs-r u {{ position: absolute; height: 7px; border-radius: 4px; transform-origin: 0% 50%; }}
    .xs-r em {{ position: absolute; font-style: normal; font-weight: 800; letter-spacing: -0.03em; line-height: 1.1; color: {T["acc"]}; }}
    #xs-res {{ text-align: center; font-weight: 800; letter-spacing: -0.03em; line-height: 1.2; }}
    .xs-tk {{ width: 120px; text-align: center; font-size: {T.get("small", 28)}px; line-height: 40px; font-weight: 500; color: {T["sub"]}; }}
    #xs-lap {{ width: 220px; text-align: center; font-size: 40px; line-height: 52px; font-weight: 800; color: {T["ink"]}; white-space: nowrap; }}"""
    d = T["d"]
    js = [explain_js.js(s["type"])] + js + [f'    const clock = {{ t: 0 }}; tl.to(clock, {{ t: {d}, duration: {d}, ease: "none", onUpdate: () => paint(clock.t) }}, 0); paint(0);',
                      '    tl.fromTo(["#xs-e", "#xs-t"], { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out", stagger: 0.09 }, 0.25);',
                      '    tl.fromTo("#xs-art", { opacity: 0 }, { opacity: 1, duration: 0.5, ease: "power1.out" }, 0.3);',
                      '    tl.fromTo("#xs-n", { opacity: 0 }, { opacity: 1, duration: 0.6, ease: "power1.out" }, 1.0);']
    if s["type"] == "spiral":
        js.append('    tl.fromTo([".xs-tk", "#xs-lap"], { opacity: 0 }, { opacity: 1, duration: 0.6, ease: "power1.out" }, 0.4);')
    js += [f'    tl.fromTo("#xs-r{i}", {{ opacity: 0, x: -22 }}, {{ opacity: 1, x: 0, duration: 0.55, ease: "expo.out" }}, {r[3]:.2f});' for i, r in enumerate(rows) if r[3] is not None]
    return css, body, js


def _list(s, T, rows, x, w, y0, y1):
    n = len(rows)
    if s["type"] == "grain":
        pitch = min(300, (y1 - y0 - 60) / n)
        nm = max(fit(max((r[1] for r in rows), key=em_width), min(46, pitch * 0.2), w), 30)
        ds = max(T.get("small", 28), fit(max((r[2].get("d") or "" for r in rows), key=em_width), 32, w)) if any(r[2].get("d") for r in rows) else 0  # no line under the names: no room for it
        big = round(min(112, (pitch - 22 - nm * 1.25 - ds * 1.3) / 1.1))
        at = f"left: -4px; top: {nm * 1.25 + ds * 1.3 + 4:.0f}px"
        if big < 44:  # three steps under a tall picture: no height left for the share below its lines, so it stands at the row's right
            left = max(max(em_width(r[1]) * nm, em_width(r[2].get("d") or "") * ds) for r in rows)
            side = round(min(84, (pitch - 26) / 1.1, (w - left - 36) / max(em_width(span(r[2], "%")) for r in rows)))
            if side > big:
                big, at = side, f"right: 0; top: {max(0, (nm * 1.25 + ds * 1.3 - side * 1.1) / 2):.0f}px"
        out = ""
        for i, (_, name, m, _, _) in enumerate(rows):
            y = y0 + i * pitch
            out += (f'<div class="xs-r" id="xs-r{i}" style="left: {x}px; top: {y:.0f}px; width: {w}px; height: {pitch - 14:.0f}px"><b style="left: 0; top: 0; font-size: {nm}px">{E(name)}</b>'
                    + (f'<span style="left: 0; top: {nm * 1.25 + 2:.0f}px; font-size: {ds}px">{E(m["d"])}</span>' if m.get("d") else "") +
                    f'<em style="{at}; font-size: {big}px"><span class="xs-v" id="xs-v{i}" style="position: static; color: inherit; font-weight: inherit; line-height: inherit">{span(m)}</span>%</em></div>')
        done = E(s.get("done") or "익은 전분")
        rng = any(r[2]["hi"] > r[2]["lo"] for r in rows)
        ly = y1 - 44
        out += (f'<div class="xs-r" style="left: {x}px; top: {ly:.0f}px; width: {w}px; height: 40px"><i style="top: 3px; width: 34px; height: 34px; border-radius: 50%; background: {FULL[0]}; border: 3px solid {FULL[1]}"></i><span style="left: 46px; top: 2px; font-size: 30px">{done}</span>'
                + (f'<i style="left: {76 + em_width(done) * 30:.0f}px; top: 3px; width: 34px; height: 34px; border-radius: 50%; background: {PALE[0]}; border: 3px solid {PALE[1]}"></i><span style="left: {122 + em_width(done) * 30:.0f}px; top: 2px; font-size: 30px">범위에 드는 몫</span>' if rng else "") + "</div>")
        return out
    pitch = min(112, (y1 - y0) / n)
    val = max(em_width(r[2]) for r in rows)
    fs = min(44, pitch * 0.62, (w - 80) / (max(em_width(r[1]) for r in rows) + 0.9 * val + 0.8))
    out = ""
    for i, (col, name, amount, _, share) in enumerate(rows):
        chip = round(fs * 0.95)
        mark = (f'<i style="top: {fs * 0.12:.0f}px; width: {chip}px; height: {chip}px; border-radius: 50%; background: {col}; border: 3px solid {T["ink"]}"></i>' if s["type"] == "blend"
                else f'<i style="top: 0; width: 12px; height: {fs * 1.25:.0f}px; border-radius: 6px; background: {col}"></i>')
        left = chip + 20 if s["type"] == "blend" else 34
        out += (f'<div class="xs-r" id="xs-r{i}" style="left: {x}px; top: {y0 + i * pitch:.0f}px; width: {w}px; height: {pitch - 8:.0f}px">{mark}<b style="left: {left}px; top: 0; font-size: {fs:.0f}px">{E(name)}</b>'
                f'<span style="right: 0; top: {fs * 0.05:.0f}px; font-size: {fs * 0.92:.0f}px">{E(amount)}</span>'
                + (f'<u style="left: {left}px; top: {fs * 1.32:.0f}px; width: {w - left}px; background: {T["line"]}"></u><u id="xs-b{i}" style="left: {left}px; top: {fs * 1.32:.0f}px; width: {max(8, (w - left) * share):.0f}px; background: {T["acc"]}"></u>' if share is not None else "") + "</div>")
    return out


# ----------------------------------------------------------------------- one page per template
WIDE = {"text": (140, 700), "art": (900, 110, 880, 850), "top": (116, 362, 905), "note_y": 930}


def scene(tpl, c, pal, d):
    """The whole scene file in template tpl's look."""
    import build as A
    import build_def as D
    if tpl == "A":
        T = {"ink": "#ffffff", "sub": "#a8a8bc", "acc": D.tint(pal[1], 0.25), "line": "rgba(255, 255, 255, 0.16)", "glass": "rgba(255, 255, 255, 0.07)", "page": (1920, 1080), "d": d}
        css, body, js = core(c, T, **WIDE)
        return A.head(SID, pal) + f"""{css}
    #xs-glow {{ right: -160px; top: -40px; background: radial-gradient(circle, {A.rgba(pal[1], 0.26)} 0%, {A.rgba(pal[2], 0.09)} 45%, rgba(0,0,0,0) 68%); }}
  </style>
  <div id="root" data-composition-id="xs" data-width="1920" data-height="1080">
    <div id="xs-in"><div class="glow" id="xs-glow" data-layout-ignore></div>{body}</div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {A.enter(SID)}
{chr(10).join(js)}
    window.__timelines["xs"] = tl;
  </script>
</template>
"""
    if tpl == "B":
        import build_b as B
        acc = B.darken(pal[1], 0.28)
        T = {"ink": B.INK, "sub": B.SUB, "acc": acc, "line": "#e3e5ea", "glass": "#f4f6f9", "page": (960, B.CARD_H), "d": d}
        css, body, js = core(c, T, (60, 840), (30, 274, 900, 660), (56, 962, 1405), 68, 1428)
        hcss, top = B.head(SID, pal, 4)
        return B.wrap(SID, hcss, top, body, "\n".join(js), d, css)
    if tpl == "C":
        import build_c as C
        bg = C.fields(pal)[2]
        fg = C.ink(bg)
        T = {"ink": fg, "sub": A.rgba(fg, 0.72), "acc": D.darken(pal[1], 0.45), "line": A.rgba(fg, 0.15), "glass": A.rgba(fg, 0.05), "page": (1080, 1920), "d": d, "tf": "font-weight: 900;"}
        css, body, js = core(c, T, (72, 936), (90, 500, 900, 640), (190, 1180, 1600), 92, 1620)
        return C.page(SID, body, "\n".join(js) + f"\n    tl.set({{}}, {{}}, {d});", bg, css)
    if tpl == "F":
        T = {"ink": "#ffffff", "sub": A.rgba("#ffffff", 0.8), "acc": pal[0], "line": "rgba(255, 255, 255, 0.2)", "glass": "rgba(255, 255, 255, 0.1)", "page": (1080, 1920), "d": d}
        css, body, js = core(c, T, (90, 900), (90, 500, 900, 650), (190, 1190, 1600), 88, 1620)
        return D.scene(SID, 1080, 1920, D.f_css(pal) + css, body, "\n".join(js), "dep")
    if tpl in ("D", "E", "L", "M", "N"):  # L, M, N (build_3d) are D in their own colours
        T = {"ink": "#13261c", "sub": "#5d6862", "acc": D.darken(pal[1], 0.38), "line": "rgba(19, 38, 28, 0.13)", "glass": "rgba(255, 255, 255, 0.7)", "page": (1920, 1080), "d": d}
        css, body, js = core(c, T, **WIDE)
        return D.scene(SID, 1920, 1080, D.d_css(pal) + css, body, "\n".join(js), "light")
    import build_ghi as G
    if tpl == "G":
        T = {"ink": "#0e0e0e", "sub": "#5c5c5c", "acc": G.RED, "line": "rgba(0, 0, 0, 0.13)", "glass": "#ffffff", "page": (1920, 1080), "d": d}
        css, body, js = core(c, T, (160, 740), (1000, 130, 760, 800), (150, 376, 870), 62, 890)
        grid, gjs = G.g_grid(SID, (120, 960))
        return D.scene(SID, 1920, 1080, G.g_css() + css, grid + body + G.g_foot(SID, c, 5, EYE[c["scene"]["type"]]), "\n".join(gjs + js), "paper")
    if tpl == "H":
        ct = G.h_cols(c)[1]
        T = {"ink": "#2a2722", "sub": "#6c675d", "acc": ct, "line": "rgba(42, 39, 34, 0.14)", "glass": "rgba(255, 255, 255, 0.55)", "page": (1920, 1080), "d": d}
        css, body, js = core(c, T, **WIDE)
        return G.hscene(SID, c, d, G.h_css(c) + css, body, "\n".join(js))
    if tpl == "I":
        T = {"ink": "#121212", "sub": "#4d4d4d", "acc": G.NEWS_RED, "line": "#ddd7c8", "glass": "#fffdf7", "page": (1920, 1080), "d": d, "small": 30, "tf": 'font-family: "SrcSerif", "NotoSerifKR", serif; font-weight: 700;'}
        css, body, js = core(c, T, (120, 760), (980, 125, 820, 810), (134, 366, 930), 60, 5000)
        body = re.sub(r'<div id="xs-n".*?</div>', "", body)
        js = [x for x in js if '"#xs-n"' not in x]
        fr, fjs = G.i_frame(SID, c, EYE[c["scene"]["type"]])
        return G.iscene(SID, G.i_css() + css, fr + body + G.i_foot(SID, c, note(c["scene"])), "\n".join(fjs + js))
    if tpl == "K":
        import build_k as K
        T = {"ink": K.INK, "sub": K.MUTED, "acc": K.acc(pal), "line": "rgba(27, 36, 51, 0.13)", "glass": "#ffffff", "page": (1920, 1080), "d": d}
        css, body, js = core(c, T, (170, 690), (920, 124, 830, 800), (130, 362, 880), 64, 900)
        body = K.ground("xw", pal, c) + f'<div class="cd" id="xs-cd" style="position: absolute; left: 90px; top: 84px; width: 1730px; height: 880px"></div>{body}'
        return K.kscene(SID, pal, css, body, [K.drift("xw", d), '    tl.fromTo("#xs-cd", { opacity: 0, x: -160, y: -92 }, { opacity: 1, x: 0, y: 0, duration: 0.8, ease: "expo.out" }, 0.1);'] + js)
    import build_j as J
    import illust
    W, _, _ = illust.cast(c)
    wsvg, amb = illust.world(W, "xw", illust.seed(c))  # its own prefix: the kitchen has a steam and a glow too
    T = {"ink": J.INK, "sub": J.MUTED, "acc": J.acc(pal), "line": "rgba(43, 35, 32, 0.14)", "glass": "#ffffff", "page": (1920, 1080), "d": d}
    css, body, js = core(c, T, (170, 690), (920, 124, 830, 800), (130, 362, 880), 64, 900)
    body = J.stage("xw", wsvg) + J.haze() + f'<div class="cd" id="xs-cd" style="position: absolute; left: 90px; top: 84px; width: 1740px; height: 880px"></div>{body}'
    js = amb(0.6, d) + [J.cam("xw", d), '    tl.fromTo("#xs-cd", { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }, 0.1);'] + js
    return J.jscene(SID, pal, J.j_css(pal) + css, body, js)


# ----------------------------------------------------------------------- checks (validate.py)
def _faults(s):
    """What keeps the scene from being drawn."""
    t = s.get("type")
    if t not in TYPES:
        return [f"scene.type 잘못됨: {t!r} - {'|'.join(TYPES)}"]
    errs = [f"scene.{k}: 문자열이어야 함" for k in ("title", "eyebrow", "source", "result", "done", "u") if s.get(k) is not None and not isinstance(s[k], str)]
    cl = s.get("claim")
    if cl is not None and (not isinstance(cl, int) or isinstance(cl, bool) or cl < 0):
        errs.append("scene.claim: 청구항 번호(정수, 명세서 본문이면 0)")
    key, lo, hi = ("items", 2, 8) if t == "blend" else ("stages", 2, 6) if t == "spiral" else ("stages", 1, 3)
    rows = s.get(key)
    if not isinstance(rows, list) or not lo <= len(rows) <= hi:
        return errs + [f"scene.{key} {lo}~{hi}개"]
    for i, m in enumerate(rows):
        at = f"scene.{key}[{i}]"
        if not isinstance(m, dict) or not isinstance(m.get("n"), str) or not m["n"].strip():
            errs.append(f"{at}: n(이름) 문자열 필요")
            continue
        if any(not isinstance(m.get(k), (int, float)) or isinstance(m[k], bool) for k in ("lo", "hi")):
            errs.append(f"{at}: lo·hi 숫자 필요(범위가 아니면 같은 값)")
            continue
        if not 0 <= m["lo"] <= m["hi"] or m["hi"] <= 0:
            errs.append(f"{at}: 0 ≤ lo ≤ hi, hi > 0이어야 함")
        if em_width(m["n"]) > 11:
            errs.append(f"{at}.n 너무 김({em_width(m['n']):.1f}em > 11): {m['n']}")
        if t == "blend":
            if m.get("form") not in (None, "powder", "liquid"):
                errs.append(f"{at}.form: powder 또는 liquid")
            if m.get("c") is not None and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(m["c"])):
                errs.append(f"{at}.c: #rrggbb 색")
        elif t == "spiral":
            if m.get("u") not in HOURS:
                errs.append(f"{at}.u: {'|'.join(HOURS)}")
        else:
            if not isinstance(m.get("d") or "", str) or em_width(m.get("d") or "") > 24:
                errs.append(f"{at}.d: 24em 이하 문자열")
            if m["hi"] > 100 or 0 < m["lo"] < 1:
                errs.append(f"{at}: 비율은 % 값(0~100, 0.8이 아니라 80)")
    if errs:
        return errs
    if t == "spiral" and lap_of(s) is None:
        errs.append("scene: 모두 더한 시간이 4주 반을 넘으면 나선으로 그릴 수 없음")
    if t == "grain" and any(b["lo"] < a["lo"] or b["hi"] < a["hi"] for a, b in zip(rows, rows[1:])):
        errs.append("scene.stages: 단계가 갈수록 비율이 늘어야 함")
    for k, most in (("title", 24), ("result", 14), ("done", 9), ("eyebrow", 14)):
        if em_width(str(s.get(k) or "").replace("|", "")) > most:
            errs.append(f"scene.{k} 너무 김({em_width(s[k].replace('|', '')):.1f}em > {most})")
    return errs


def problems(c, template=None, root=None):
    """(errors, warnings) of scene."""
    s = c.get("scene")
    if s is None:
        return [], []
    if not isinstance(s, dict):
        return ['scene: {"type": …} 객체여야 함'], []
    errs = _faults(s)
    if errs:
        return errs, []
    from optscenes import claim_text, quote_on
    warn = []
    src, exact = claim_text(c.get("appno"), s.get("claim") or 0, root)
    if not src:
        warn.append("scene: 모아 둔 공보가 없어 숫자를 원문과 대조하지 못함(kipris.py로 먼저 수집)")
    else:
        have = {float(x) for x in re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3})", "", src))}
        for m in s.get("items") or s["stages"]:
            nums = {m["lo"], m["hi"]} | {float(x) for x in re.findall(r"\d+(?:\.\d+)?", m.get("d") or "")}
            if bad := sorted(v for v in nums if float(v) not in have):
                errs.append(f'scene "{m["n"]}": {f"청구항 {s["claim"]}" if exact else "공보"}에 없는 수({", ".join(_num(v) for v in bad)})')
    if template in ("I", "J", "K") and quote_on(c):
        warn.append(f"scene: 템플릿 {template}에서 quote와 자리가 같아 quote만 들어감 - 이 특허를 더 잘 보여 주는 하나만 남기기")
    return errs, warn
