"""The usual way, then this patent's way: the steps of old stand in a row, drained of colour, what the specification says is wrong with
them is quoted, the steps this patent does without fade from their places (a dashed line marks the place), and a light that runs over the frame leaves the patent's own row. (J, K: where the drawings' scene
was; the signature of A: one scene more.)

versus = {"old": ["…", 2-5], "new": ["…", 2-5], "basis": "…", "title": "", "old_label": "", "new_label": ""}
A step of old that is not in new (written the same) is one the patent drops; a step of new that is not in old is one it adds. basis is
the specification's own words about the trouble with the usual way (problems() compares them with the gazette; "…" for what was left
out): a patent whose specification names no such trouble has no such scene.
"""
import math
import re

import variety
from build import E, em_width, fit, rgba
from build_def import darken, grad_text, tint

SID, FILE = "vs", "vs-versus"
TITLE = "기존 방식을 |이렇게 개선"
LABELS = ("기존 방식", "이 기술")
MOST = {"basis": 46, "title": 24, "old_label": 7, "new_label": 7}
STEP_MOST = 9
KEEP = 2.6  # seconds the finished picture stays


def _faults(v):
    errs = [f"versus.{k}: 문자열이어야 함" for k in ("title", "old_label", "new_label") if v.get(k) is not None and not isinstance(v[k], str)]
    for k in ("old", "new"):
        s = v.get(k)
        if not isinstance(s, list) or not 2 <= len(s) <= 5 or any(not isinstance(x, str) or not x.strip() for x in s):
            errs.append(f"versus.{k}: 단계 이름(문자열) 2~5개")
        elif len(set(s)) < len(s):
            errs.append(f"versus.{k}: 같은 단계가 두 번 있음")
    if not isinstance(v.get("basis"), str) or not v["basis"].strip():
        errs.append("versus.basis: 기존 방식의 문제를 적은 명세서 원문 필요 - 명세서에 없으면 이 장면을 쓰지 않음")
    if not errs and not cut(v):
        errs.append("versus: old의 단계가 모두 new에도 있음 - 이 특허가 없앤 단계가 없으면 이 장면을 쓰지 않음")
    return errs


def cut(v):
    """The places in old of the steps the patent does without."""
    return [i for i, s in enumerate(v["old"]) if s not in v["new"]]


def on(c):
    """The content has a comparison that can be drawn. A journey that already strikes a step (signature.removed) tells it there."""
    v = c.get("versus")
    return isinstance(v, dict) and not _faults(v)


def told(c):
    """The signature's own route scene says the same."""
    sg = c.get("signature")
    return isinstance(sg, dict) and sg.get("type") == "journey" and bool(sg.get("removed"))


def _times(v):
    """(the first thing of old, the quoted trouble, the first step gone, seconds between them, the light sets off, everything there)"""
    quote = 0.7 + 0.14 * len(v["old"]) + 0.4
    cross, k = quote + 1.5, len(cut(v))
    gap = min(0.35, 1.0 / k)
    light = cross + gap * k + 0.8
    return 0.7, quote, cross, gap, light, light + SWEEP + 0.6


def length(c):
    """Seconds the scene needs: every step of it, and time to read all its words."""
    v = c["versus"]
    words = len(" ".join([*v["old"], *v["new"], v["basis"], v.get("title") or TITLE]).split()) + 6
    return round(max(_times(v)[-1] + KEEP, 0.75 * (0.5 + 0.3 * words) + 0.7), 1)


def swap(c, total, slots):
    """(total, slots) with this scene where the drawings' scene was; the scenes after it move back."""
    out, shift = [], 0.0
    for sid, f, st, du in slots:
        if f.endswith("-figures"):
            d = max(du, length(c))
            out.append((SID, FILE, round(st + shift, 2), d))
            shift += d - du
        else:
            out.append((sid, f, round(st + shift, 2), du))
    return round(total + shift, 2), out


def spoken(c):
    """The line when none is written."""
    from narration import josa
    v = c["versus"]
    gone = ", ".join(v["old"][i] for i in cut(v))
    more = [s for s in v["new"] if s not in v["old"]]
    line = f"기존의 {gone} 단계를 줄여 개선했습니다." if not more else f"기존의 {gone} 단계를 {josa(', '.join(more), '으로로')} 개선했습니다."
    if len(line.replace(" ", "")) > 40:  # the budget of the scene's line (validate)
        line = f"기존의 {len(cut(v))}개 단계를 " + (f"새 {len(more)}개 단계로 개선했습니다." if more else "줄여 개선했습니다.")
    return line


# ------------------------------------------------------------------------------------------------- what a step looks like
KINDS = {"flask": "flask", "dna": "tubes", "vaccine": "tubes", "cell": "dishes", "microscope": "dishes", "virus": "dishes", "leaf": "planter", "sprout": "planter", "seed": "sacks", "box": "pallet",
         "basket": "crate", "recycle": "bales", "bottle": "bottle", "capsule": "pills"}  # else a machine with the step's rig
WORDS = (("용매|용액|시약|추출|침출", "flask"), ("균|포자|배양|접종|세포", "cell"), ("PCR|DNA|RNA|유전자|프라이머|염기", "dna"), ("측정|분석|평가|판정|판별|검정|검사", "gauge"), ("첨가|투입|배합|혼합", "bowl"))


def _thing(name, cx, foot, wide, pal, gid, subject=""):
    """The step as a solid thing; (cx, foot) is the front corner of its foot, wide its width in px."""
    from iso import C, HIGH, RIGS, Iso, prop
    kind = KINDS.get(name)
    if kind:
        u = min(wide * 1.02 / (C * 5.2), wide * 1.4 / (HIGH[kind] + 1.3))
        return prop(Iso(cx, foot - 2.6 * u, u), kind, 0, 0, 0, gid, pal, subject)
    u = wide / (C * 5.8)
    iso, col = Iso(cx - .3 * C * u, foot - 2.9 * u, u), pal[1]
    return (iso.shadow(0, 0, 3.2, 2.6) + iso.box(0, 0, 0, 3.2, 2.6, 2.3, "#eef3f8")
            + iso.poly(darken(col, .05), (0, 2.6, 0), (3.2, 2.6, 0), (3.2, 2.6, .6), (0, 2.6, .6)) + iso.poly(darken(col, .22), (3.2, 0, 0), (3.2, 2.6, 0), (3.2, 2.6, .6), (3.2, 0, .6))
            + iso.mark(name, 1.6, 2.6, 1.45, 1.35, col, darken(col, .5), "left", 8, gid + "m") + iso.rig(RIGS.get(name, "dome"), 0, .1, 2.3, gid + "r", col))


def _oval(x, y, r, flat):
    return f"M{x - r:.0f} {y:.0f}a{r:.0f} {r * flat:.0f} 0 1 1 {2 * r:.0f} 0a{r:.0f} {r * flat:.0f} 0 1 1 {-2 * r:.0f} 0z"


def _pictures(c, new, old):
    """A pictogram for every step: a different one for each in its row while there are any; a step in both rows keeps its own."""
    from visuals import _icon_choices
    steps, out = {s["n"]: s for s in c["process"]["steps"]}, {}
    for row in (new, old):
        for n in row:
            if n not in out:
                ch = [i for rule, i in WORDS if re.search(rule, n)] + _icon_choices(c, steps.get(n) or {"n": n, "d": ""})
                out[n] = next((x for x in ch if x not in [out.get(m) for m in row]), ch[0])
    return out


SVG = '<svg width="1920" height="1080" viewBox="0 0 1920 1080" style="position: absolute; inset: 0" data-layout-ignore data-layout-allow-overflow>'
SWEEP = 1.5  # seconds the light takes from one side to the other


def core(c, pal, d, T):
    """(css, html, js) for a scene of 1920 x 1080: the usual way fills the frame, drained of its colour; a light runs over it and leaves
    this patent's way behind, in full colour. T: foot (y the things stand on), ground (what is under them), ink, tag, red, box, base."""
    v = c["versus"]
    old, new, gone = v["old"], v["new"], cut(v)
    t_old, t_quote, t_cross, gap, t_light, _ = _times(v)
    foot, pics = T["foot"], _pictures(c, new, old)
    fall = variety.pick(c, "cut") == "fall" and 2 * len(gone) <= len(old)
    art, words, js = {}, {}, []
    xs = {}
    for k, row in (("o", old), ("n", new)):
        room = 1720 / len(row)
        wide = min(320, room * T.get("wide", .74))
        xs[k] = [100 + room * (i + .5) for i in range(len(row))]
        fs = min(fit(n, 50, room - 30) for n in row)
        art[k] = T["ground"](xs[k], wide)
        words[k] = ""
        for i, n in enumerate(row):
            x, added = xs[k][i], k == "n" and n not in old
            if i and T["way"]:
                m = (xs[k][i - 1] + x) / 2
                art[k] += f'<path class="vs-w{k}" d="M{m - 9:.0f} {foot - 66}l18 18l-18 18" fill="none" stroke="{T["way"]}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" />'
            art[k] += f'<g id="vs-{k}{i}">{T["base"](x, wide, f"vb{k}{i}", added)}{_thing(pics[n], x, foot, wide, pal, f"vs{k}{i}")}</g>'
            words[k] += (f'<div class="vl{" va" if added else ""}" id="vs-l{k}{i}" style="left: {x - room / 2:.0f}px; width: {room:.0f}px; top: {foot + T["low"]}px; font-size: {fs}px"><span>{E(n)}</span></div>')
    # the usual way: its things come up, the trouble is quoted, what the patent does without fades from its place: a dashed line marks the place that changes (no cross, no red: the usual way is not wrong)
    over = ""
    room = 1720 / len(old)
    wide = min(320, room * T.get("wide", .74))
    for j, i in enumerate(gone):
        x, t = xs["o"][i], t_cross + gap * j
        over += (f'<path class="vs-x{i}" id="vs-gap{i}" d="{T["slot"](x, wide)}" fill="{T["new"]}" fill-opacity="0.12" stroke="{T["new"]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="16 15" opacity="0" />')
        js += [f'    tl.fromTo("#vs-gap{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45, ease: "power1.out" }}, {t + .2:.2f});',
               f'    tl.to("#vs-gap{i}", {{ strokeDashoffset: -62, duration: {t_light + SWEEP - t:.2f}, ease: "none" }}, {t:.2f});',
               f'    tl.to("#vs-o{i}", {{ {"y: 70, opacity: 0" if fall else "opacity: 0.3"}, duration: 0.6, ease: "{"power2.in" if fall else "power1.inOut"}" }}, {t + .15:.2f});',
               f'    tl.to("#vs-lo{i}", {{ opacity: 0.6, duration: 0.4 }}, {t + .15:.2f});']
    for i in range(len(old)):
        t = t_old + .14 * i
        js += [f'    tl.fromTo("#vs-o{i}", {{ opacity: 0, y: 70 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out" }}, {t:.2f});',
               f'    tl.fromTo("#vs-lo{i} span", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, {t + .2:.2f});']
    # the light: what it has passed is this patent's way
    ease = f'duration: {SWEEP}, ease: "sine.inOut"'
    js += [f'    tl.fromTo("#vs-new", {{ clipPath: "inset(0% 100% 0% 0%)" }}, {{ clipPath: "inset(0% 0% 0% 0%)", {ease} }}, {t_light:.2f});',
           f'    tl.fromTo([{", ".join(chr(34) + q + chr(34) for q in ("#vs-old", "#vs-veil", "#vs-top"))}], {{ clipPath: "inset(0% 0% 0% 0%)" }}, {{ clipPath: "inset(0% 0% 0% 100%)", {ease} }}, {t_light:.2f});',
           f'    tl.fromTo("#vs-ray", {{ x: 0 }}, {{ x: 1920, {ease} }}, {t_light:.2f});',
           f'    tl.fromTo("#vs-ray", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.15 }}, {t_light - .05:.2f});',
           f'    tl.to("#vs-ray", {{ opacity: 0, duration: 0.2 }}, {t_light + SWEEP - .1:.2f});',
           f'    tl.fromTo("#vs-q", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "expo.out" }}, {t_quote:.2f});',
           *([f'    tl.fromTo(".vs-wo", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4, stagger: 0.14 }}, {t_old + .4:.2f});'] if T["way"] else []),
           f'    tl.fromTo(".vt", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, 0.5);']
    for i, n in enumerate(new):
        x = xs["n"][i]
        t = t_light + SWEEP * math.acos(1 - 2 * x / 1920) / math.pi  # when the light is over it
        js.append(f'    tl.fromTo("#vs-n{i}", {{ y: 0, scale: {0.82 if n not in old else 0.94}, svgOrigin: "{x:.0f} {foot}" }}, {{ scale: 1, duration: 0.7, ease: "back.out({2.6 if n not in old else 1.6})" }}, {t:.2f});')
    names = [v.get("old_label") or LABELS[0], v.get("new_label") or LABELS[1]]
    more = [n for n in new if n not in old]
    a, b = ", ".join(old[i] for i in gone), ", ".join(more)
    size = min(38, fit(f"{a}  →  {b}", 38, 1500))
    if not more or size < 30:  # the new ones have their names on the frame anyway
        b, size = "", min(38, fit(a + " 단계를 줄임", 38, 1500))
    foot_line = f'<b>개선</b><span style="font-size: {size}px">{E(a)}' + (f' <i>→</i> <em>{E(b)}</em></span>' if b else f' <em>{"단계를 바꿈" if more else "단계를 줄임"}</em></span>')
    html = (f'<div class="vw" id="vs-new">{SVG}{art["n"]}</svg>{words["n"]}<div class="vf">{foot_line}</div></div>'
            f'<div class="vw" id="vs-old">{SVG}{T["old"]}{art["o"]}</svg>{words["o"]}</div><div class="vw" id="vs-veil" data-layout-ignore></div>'
            f'<div class="vw" id="vs-top">{SVG}{over}</svg><div class="vt" style="background: {T["dim"]}">{E(names[0])}</div>'
            f'<div class="vq" id="vs-q"><b>명세서가 꼽은 과제</b><span style="font-size: {fit(v["basis"], 42, 1240)}px">“{E(v["basis"].strip())}”</span></div></div>'
            f'<div id="vs-ray" data-layout-ignore></div>')
    html = html.replace('<div class="vf">', f'<div class="vt" style="background: {T["tag"]}">{E(names[1])}</div><div class="vf">', 1)
    css = f"""
    .vw {{ position: absolute; inset: 0; }}
    .vw svg {{ overflow: visible; }}
    #vs-veil {{ bottom: -150px; background: #808080; mix-blend-mode: saturation; opacity: 0.72; }}
    #vs-new, #vs-old, #vs-top {{ bottom: -150px; }}
    #vs-ray {{ position: absolute; left: -90px; top: -20px; bottom: -150px; width: 180px; background: linear-gradient(90deg, rgba(255,255,255,0) 0%, {T["ray"]} 44%, #ffffff 50%, {T["ray"]} 56%, rgba(255,255,255,0) 100%); }}
    .vl {{ position: absolute; text-align: center; font-weight: 800; letter-spacing: -0.03em; line-height: 1.25; white-space: nowrap; color: {T["ink"]}; }}
    .va {{ color: {T["new"]}; }}
    .vt {{ position: absolute; {T["tagat"]} height: 68px; padding: 0 34px; border-radius: 34px; color: #ffffff; font-size: 38px; font-weight: 800; line-height: 68px; white-space: nowrap; }}
    .vq, .vf {{ position: absolute; left: 100px; right: 100px; top: {foot + T["low"] + 92}px; height: 80px; display: flex; align-items: center; justify-content: center; gap: 28px; white-space: nowrap; color: {T["ink"]}; }}
    .vq b {{ flex: none; padding: 6px 20px; border-radius: 10px; background: {T["dim"]}; color: #ffffff; font-size: 30px; font-weight: 800; }}
    .vq span {{ font-weight: 700; letter-spacing: -0.02em; }}
    .vf b {{ flex: none; padding: 6px 22px; border-radius: 10px; font-size: 30px; font-weight: 800; color: #ffffff; background: {T["tag"]}; }}
    .vf span {{ font-weight: 700; letter-spacing: -0.02em; }}
    .vf i {{ font-style: normal; margin: 0 10px; color: {T["new"]}; }}
    .vf em {{ font-style: normal; font-weight: 800; color: {T["new"]}; }}"""
    return css, html, [*js, f"    tl.set({{}}, {{}}, {d});"]


# --------------------------------------------------------------------------------------------------- the templates' looks
def _title(c):
    return c["versus"].get("title") or TITLE


def scene_j(c, pal, d):
    """J: on a long bench in the patent's own world."""
    import build_j as J
    import illust
    W, _, _ = illust.cast(c)
    wsvg, amb = illust.world(W, SID, illust.seed(c))
    foot = 742

    def bench(xs, wide):
        return (f'<rect x="-20" y="{foot - 100}" width="1960" height="122" fill="#d9ab7c" /><rect x="-20" y="{foot + 22}" width="1960" height="30" fill="#a8744c" /><rect x="-20" y="{foot + 52}" width="1960" height="{1230 - foot - 52}" fill="#f7efe2" />'
                f'<rect x="-20" y="{foot + 52}" width="1960" height="14" fill="#3c2814" opacity="0.12" />')
    T = {"slot": lambda x, wide: _oval(x, foot - wide * .2, wide * .54, .42), "foot": foot, "low": 82, "ground": bench, "old": "", "base": lambda *_: "", "ink": J.INK, "new": J.acc(pal), "way": "#8a5a36", "dim": "#76706a", "tag": J.acc(pal),
         "ray": "rgba(255, 246, 214, 0.85)", "tagat": "left: 100px; top: 146px;"}
    css, html, js = core(c, pal, d, T)
    body = J.stage(SID, wsvg) + J.haze(0.5) + html + J.title(SID, "WHAT IMPROVED", grad_text(_title(c), "ac"), 60)
    return J.jscene(SID, pal, css, body, amb(0, d) + [J.up("#vs-tc", 0.2, 0, 0.9, 30)] + js, c=c)


def scene_k(c, pal, d):
    """K: on plates along a white road."""
    import build_k as K
    from iso import C, Iso
    foot = 752

    def road(xs, wide):
        return f'<path d="M-40 {foot - 118}H1960V{foot - 14}H-40z" fill="#ffffff" opacity="0.7" /><path d="M-40 {foot - 14}H1960v14H-40z" fill="{tint(pal[1], .5)}" />'

    def plate(x, wide, gid, added):
        u = wide / (C * 5.8)
        iso = Iso(x - .3 * C * u, foot - 2.9 * u, u)
        return iso.box(-.35, -.4, -.35, 3.9, 3.4, .35, pal[1] if added else tint(pal[1], .5), tint(pal[1], .55) if added else "#ffffff")

    def slot(x, wide):
        u = wide / (C * 5.8)
        iso = Iso(x - .3 * C * u, foot - 2.9 * u, u)
        return "M" + "L".join("%.1f %.1f" % iso.p(*q) for q in ((-.35, -.4), (3.55, -.4), (3.55, 3), (-.35, 3))) + "z"
    T = {"slot": slot, "foot": foot, "low": 62, "ground": road, "old": "", "base": plate, "ink": K.INK, "new": K.acc(pal), "way": "", "wide": .8, "dim": "#76839a", "tag": K.acc(pal),
         "ray": "rgba(255, 255, 255, 0.85)", "tagat": "right: 110px; top: 132px;"}
    css, html, js = core(c, pal, d, T)
    body = K.ground(SID, pal, c) + html + K.title(SID, "무엇을 개선했나", grad_text(_title(c), "ac"))
    return K.kscene(SID, pal, css, body, [K.drift(SID, d)] + K.heads(SID) + js, c=c)


def scene_a(c, pal, d):
    """The signature: on turntables, unlit in the usual way."""
    from build_def import FONT
    from build_sig import heading, sc
    from showstage import pedestal
    foot = 736
    T = {"slot": lambda x, wide: _oval(x, foot - wide * .24, wide * .62, .5), "foot": foot, "low": 74, "ground": lambda *_: "", "old": '<rect x="-60" y="-40" width="2040" height="1300" fill="#05070c" opacity="0.38" />',
         "base": lambda x, wide, gid, added: pedestal(x, foot - wide * .24, wide * .62, 26, pal, gid, 1.5 if added else .8, flat=.5),
         "ink": "#ffffff", "new": tint(pal[1], .45), "way": tint(pal[1], .4), "dim": "#59616f", "tag": darken(pal[1], .2),
         "ray": rgba(tint(pal[1], .5), .7), "tagat": "right: 140px; top: 150px;"}
    css, html, js = core(c, pal, d, T)
    css = FONT + "\n" + css + f"""
    #vs-glow {{ left: 500px; top: 240px; background: radial-gradient(circle, {rgba(pal[1], 0.26)} 0%, rgba(0, 0, 0, 0) 66%); }}
    #vs-eyebrow, #vs-title {{ z-index: 2; }}"""
    return sc(SID, pal, css, heading(SID, "WHAT IMPROVED", _title(c)) + "\n      " + html, js, d)


SCENES = {"J": scene_j, "K": scene_k}


# ----------------------------------------------------------------------------------------------------- checks (validate.py)
def problems(c, template=None, root=None):
    """(errors, warnings) of versus."""
    v = c.get("versus")
    if v is None:
        return [], []
    if not isinstance(v, dict):
        return ['versus: {"old", "new", "basis"} 객체여야 함'], []
    if errs := _faults(v):
        return errs, []
    import explain
    from optscenes import _bare, astray, claim_text, quote_on
    warn = []
    for k, most in MOST.items():
        t = (v.get(k) or "").replace("|", "")
        if em_width(t) > most:
            errs.append(f"versus.{k} 너무 김({em_width(t):.1f}em > {most}): {t[:40]}" + (" → 앞뒤를 '…'로 줄이기" if k == "basis" else ""))
    for k in ("old", "new"):
        errs += [f"versus.{k} '{s}' 너무 김({em_width(s):.1f}em > {STEP_MOST})" for s in v[k] if em_width(s) > STEP_MOST]
    src, _ = claim_text(c.get("appno"), 0, root)
    if not src:
        warn.append("versus: 모아 둔 공보가 없어 명세서와 대조하지 못함(kipris.py로 먼저 수집)")
    else:
        bare = _bare(src)
        if bad := astray(v["basis"], bare):
            errs.append(f"versus.basis가 공보 글과 다름: \"{bad[:50]}\" → 원문을 한 글자도 바꾸지 말고, 뺀 곳은 '…'")
        for k in ("old", "new"):
            for s in v[k]:
                if lost := [w for w in re.findall(r"[가-힣A-Za-z0-9.]{2,}", s) if w not in bare]:
                    warn.append(f"versus.{k} '{s}': 공보에 없는 말({', '.join(lost)}) - 명세서가 그 단계를 말하는지 확인")
    signature = template in ("A", "S") and isinstance(c.get("signature"), dict)
    if template and template not in SCENES and not signature:
        warn.append("versus: 기존 방식 비교 장면은 A의 시그니처(signature)와 J·K에만 들어감")
    elif signature and told(c):
        warn.append("versus: signature.removed의 장면이 같은 이야기를 하므로 넣지 않음")
    elif template in SCENES:
        if quote_on(c):
            warn.append(f"versus: 템플릿 {template}에서 quote와 자리가 같아 quote만 들어감 - 하나만 남기기")
        elif explain.on(c):
            warn.append(f"versus: 템플릿 {template}에서 scene과 자리가 같아 versus만 들어감 - 하나만 남기기")
    return errs, warn
