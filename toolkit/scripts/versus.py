"""The usual way beside this patent's way: the steps of old stand in a row, what the specification says is wrong with them is quoted, the
steps this patent does without are crossed out, and the ones it keeps come down into its own row. (J, K: where the drawings' scene
was; the signature of A: one scene more.)

versus = {"old": ["…", 2-5], "new": ["…", 2-5], "basis": "…", "title": "", "old_label": "", "new_label": ""}
A step of old that is not in new (written the same) is one the patent drops; a step of new that is not in old is one it adds. basis is
the specification's own words about the trouble with the usual way (problems() compares them with the gazette; "…" for what was left
out): a patent whose specification names no such trouble has no such scene.
"""
import re

import build as A
import variety
from build import E, em_width, fit
from build_def import darken, grad_text, tint
from icons import ICONS

SID, FILE = "vs", "vs-versus"
TITLE = "기존 방식과 |무엇이 다른가"
LABELS = ("기존 방식", "이 기술")
RED, X0, X1 = "#e5342b", 330, 1810
MOST = {"basis": 46, "title": 24, "old_label": 7, "new_label": 7}
STEP_MOST = 9
KEEP = 2.4  # seconds the finished picture stays
DULL = ("#8d97a5", "#8d97a5", "#6f7987")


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
    """(first old step, the quoted trouble, first cross, seconds between crosses, first new step, everything there)"""
    quote = 0.8 + 0.18 * len(v["old"]) + 0.35
    cross, k = quote + 1.3, len(cut(v))
    gap = min(0.4, 1.2 / k)
    new = cross + gap * k + 1.15  # the row of old goes up to its place
    return 0.8, quote, cross, gap, new, new + 0.28 * len(v["new"]) + 0.6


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
    return f"기존 방식의 {gone} 단계가 빠집니다." if not more else f"{gone} 대신 {josa(', '.join(more), '으로로')} 바꿨습니다."


# ------------------------------------------------------------------------------------------------- what a step looks like
def _glyph(name, cx, cy, px, ink, fill):
    solid, line = ICONS.get(name, ICONS["spark"])
    return (f'<g transform="translate({cx - px / 2:.1f} {cy - px / 2:.1f}) scale({px / 24:.4f})" stroke="{ink}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            + (f'<path d="{solid}" fill="{fill}" stroke="none" />' if solid else "") + f'<path d="{line}" fill="none" /></g>')


def _paper(name, cx, cy, s, pal, gid, new):
    """J: a thick paper card on the shelf."""
    b, h = pal[1], s / 2
    face, rim, ink, fill = ("#ffffff", tint(b, .35), darken(b, .32), tint(b, .6)) if new else ("#ece7de", "#c9c0b2", "#7d7468", "#d6cec0")
    return (f'<ellipse cx="{cx:.0f}" cy="{cy + h + 13:.0f}" rx="{h * 1.05:.0f}" ry="9" fill="#3c2814" opacity="0.16" />'
            f'<rect x="{cx - h:.0f}" y="{cy - h + 9:.0f}" width="{s}" height="{s}" rx="{s * .2:.0f}" fill="{rim}" /><rect x="{cx - h:.0f}" y="{cy - h:.0f}" width="{s}" height="{s}" rx="{s * .2:.0f}" fill="{face}" stroke="{rim}" stroke-width="3" />'
            + _glyph(name, cx, cy, s * .64, ink, fill))


def _block(name, cx, cy, s, pal, gid, new):
    """K: a cube on a plate."""
    from build_k import cube
    from iso import C, Iso
    u = s * 1.16 / (2 * C * 3.4)
    iso = Iso(cx, cy - .35 * u, u)
    p = pal if new else DULL
    plate = iso.box(0, 0, -.35, 3.4, 3.4, .35, tint(p[1], .45), "#ffffff" if new else "#e8ecf1")
    return iso.shadow(0, 0, 3.4, 3.4) + plate + cube(iso, .5, .5, 0, 2.4, p, name, name, gid)


def _lit(name, cx, cy, s, pal, gid, new):
    """The signature: a solid sign on a turntable; the usual way's have no light."""
    from showstage import pedestal, sign
    p = pal if new else ("#5d6572", "#5d6572", "#474e59")
    return pedestal(cx, cy + s * .5, s * .62, s * .13, p, gid + "p", 1.0 if new else 0, flat=.26) + sign(name, cx, cy, s * .84, p, gid)


def _pictures(c, new, old):
    """A pictogram for every step: a different one for each in its row while there are any; a step in both rows keeps its own."""
    from visuals import _icon_choices
    steps, out = {s["n"]: s for s in c["process"]["steps"]}, {}
    for row in (new, old):
        for n in row:
            if n not in out:
                ch = _icon_choices(c, steps.get(n) or {"n": n, "d": ""})
                out[n] = next((x for x in ch if x not in [out.get(m) for m in row]), ch[0])
    return out


def core(c, pal, d, T):
    """(css, html, js) for a scene of 1920 x 1080. T: tile, ink, sub, acc, line, box (the quote's ground), top."""
    v = c["versus"]
    old, new, gone = v["old"], v["new"], cut(v)
    t_old, t_quote, t_cross, gap, t_new, _ = _times(v)
    top, so, sn = T["top"], 132, 172
    yo, yn = top + 80, top + 442
    pics = _pictures(c, new, old)
    xs = {k: [X0 + (X1 - X0) * (i + .5) / len(row) for i in range(len(row))] for k, row in (("o", old), ("n", new))}
    fall = variety.pick(c, "cut") == "fall" and 2 * len(gone) <= len(old)  # a row of crosses alone says nothing
    art, words, over, js = {"o": "", "n": ""}, {"o": "", "n": ""}, "", []
    for k, row, y, s, col in (("o", old, yo, so, T["sub"]), ("n", new, yn, sn, T["acc"])):
        room = (X1 - X0) / len(row)
        for i in range(len(row) - 1):  # the way from step to step
            a, b = xs[k][i] + s * .78, xs[k][i + 1] - s * .78
            art[k] += (f'<path class="vs-w{k}" d="M{a:.0f} {y}H{b:.0f}M{b - 16:.0f} {y - 14}L{b:.0f} {y}L{b - 16:.0f} {y + 14}" fill="none" stroke="{col}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />')
        fs = min(fit(n, 36 if k == "o" else 42, room - 24) for n in row)
        for i, n in enumerate(row):
            x = xs[k][i]
            art[k] += f'<g id="vs-{k}{i}">{T["tile"](pics[n], x, y, s, pal, f"vs{k}{i}", k == "n")}</g>'
            words[k] += f'<div class="vl vl{k}" id="vs-l{k}{i}" style="left: {x - room / 2:.0f}px; width: {room:.0f}px; top: {y + s / 2 + (24 if k == "o" else 34) + T.get("low", 0):.0f}px; font-size: {fs}px"><span>{E(n)}</span></div>'
    for j, i in enumerate(gone):
        x, r = xs["o"][i], so * .5
        for q, (dx, dy) in enumerate(((-1, -1), (1, -1))):
            m = f'M{x + dx * r:.0f} {yo + dy * r:.0f}L{x - dx * r:.0f} {yo - dy * r:.0f}'
            over += "".join(f'<path class="vs-x{i}{q}" d="{m}" stroke="{ink}" stroke-width="{w}" stroke-linecap="round" fill="none" pathLength="1" stroke-dasharray="1 1.2" stroke-dashoffset="1.1" opacity="0" />' for ink, w in ((T["rim"], 27), (T["red"], 17)))
        t = t_cross + gap * j
        for q in (0, 1):  # unseen until it is drawn: the round end of an undrawn line is a dot
            js += [f'    tl.fromTo(".vs-x{i}{q}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.02 }}, {t + .18 * q:.2f});',
                   f'    tl.fromTo(".vs-x{i}{q}", {{ strokeDashoffset: 1.1 }}, {{ strokeDashoffset: 0, duration: 0.22, ease: "power2.in" }}, {t + .18 * q:.2f});']
        js += [f'    tl.to("#vs-lo{i}", {{ opacity: 0.75, duration: 0.25 }}, {t + .3:.2f});',
               f'    tl.to("#vs-lo{i} span", {{ backgroundSize: "100% 4px", duration: 0.35, ease: "power2.out" }}, {t + .25:.2f});']
        js.append(f'    tl.to("#vs-o{i}", {{ y: 74, rotation: {14 if j % 2 else -14}, opacity: 0, svgOrigin: "{x:.0f} {yo}", duration: 0.6, ease: "power2.in" }}, {t + .4:.2f});' if fall else
                  f'    tl.to("#vs-o{i}", {{ opacity: 0.4, scale: 0.92, svgOrigin: "{x:.0f} {yo}", duration: 0.4, ease: "power2.out" }}, {t + .4:.2f});')
    kept = [n for n in new if n in old]
    for i, n in enumerate(new):
        x, t = xs["n"][i], t_new + .15 + .28 * i
        if n in old:  # it comes down from its place in the row above
            js += [f'    tl.fromTo("#vs-n{i}", {{ opacity: 0, x: {xs["o"][old.index(n)] - x:.0f}, y: {yo - yn}, scale: {so / sn:.2f}, svgOrigin: "{x:.0f} {yn}" }}, {{ opacity: 1, x: 0, y: 0, scale: 1, duration: 0.8, ease: "power3.inOut" }}, {t - .3:.2f});']
        else:
            js += [f'    tl.fromTo("#vs-n{i}", {{ opacity: 0, scale: 0.4, svgOrigin: "{x:.0f} {yn}" }}, {{ opacity: 1, scale: 1, duration: 0.6, ease: "back.out(1.7)" }}, {t:.2f});']
            if kept:
                words["n"] += f'<div class="vn" id="vs-b{i}" style="left: {x + sn * .5 - 14:.0f}px; top: {yn - sn * .5 - 26:.0f}px" data-layout-allow-overlap>NEW</div>'
                js.append(f'    tl.fromTo("#vs-b{i}", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "back.out(2)" }}, {t + .4:.2f});')
        js.append(f'    tl.fromTo("#vs-ln{i}", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }}, {t + .3:.2f});')
    names = [v.get("old_label") or LABELS[0], v.get("new_label") or LABELS[1]]
    tag = [f'<div class="vt" id="vs-t{i}" style="top: {y - 44}px; background: {g}; font-size: {fit(n, 36, 176)}px">{E(n)}</div>' for i, (n, y, g) in enumerate(zip(names, (yo, yn), (T["dim"], T["tag"])))]
    qs = fit(v["basis"], 40, 1480)
    yq = top + 238
    svg = '<svg width="1920" height="1080" viewBox="0 0 1920 1080" style="position: absolute; inset: 0" data-layout-ignore data-layout-allow-overflow>'
    low = T["under"]
    html = (f'<div class="vr" id="vs-old">{svg}{low("o", yo, so)}{art["o"]}{over}</svg>{words["o"]}{tag[0]}'
            f'<div class="vq" id="vs-q" style="top: {yq}px"><b>명세서</b><span style="font-size: {qs}px">“{E(v["basis"].strip())}”</span></div></div>'
            f'<div class="vr">{svg}<g id="vs-low">{low("n", yn, sn)}</g>{art["n"]}</svg>{words["n"]}{tag[1]}</div>')
    css = f"""
    .vr {{ position: absolute; inset: 0; }}
    .vl {{ position: absolute; text-align: center; font-weight: 700; letter-spacing: -0.03em; line-height: 1.25; white-space: nowrap; color: {T["sub"]}; }}
    .vln {{ font-weight: 800; color: {T["ink"]}; }}
    .vlo span {{ background: linear-gradient({T["red"]}, {T["red"]}) no-repeat 0 54% / 0% 4px; }}
    .vt {{ position: absolute; left: 110px; width: 200px; height: 88px; border-radius: 20px; color: #ffffff; font-weight: 800; line-height: 88px; text-align: center; white-space: nowrap; }}
    .vq {{ position: absolute; left: 110px; max-width: 1700px; height: 82px; padding: 0 36px 0 30px; display: flex; align-items: center; gap: 26px; border-radius: 18px; background: {T["box"]}; border-left: 10px solid {T["red"]}; color: {T["ink"]}; white-space: nowrap; }}
    .vq b {{ flex: none; font-size: 30px; font-weight: 800; color: {T["red"]}; }}
    .vq span {{ font-weight: 600; letter-spacing: -0.02em; }}
    .vn {{ position: absolute; padding: 4px 14px; border-radius: 999px; background: {T["tag"]}; color: #ffffff; font-family: Outfit, Pretendard; font-size: 28px; font-weight: 800; }}"""
    head = [f'    tl.fromTo("#vs-old", {{ y: 165 }}, {{ y: 0, duration: 0.8, ease: "power3.inOut" }}, {t_new - .85:.2f});',  # alone it has the middle of the frame
            f'    tl.fromTo("#vs-low", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5 }}, {t_new - .3:.2f});',
            f'    tl.fromTo("#vs-t0", {{ opacity: 0, x: -40 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }}, {t_old - .15:.2f});',
            f'    tl.fromTo("#vs-q", {{ opacity: 0, x: -60 }}, {{ opacity: 1, x: 0, duration: 0.7, ease: "expo.out" }}, {t_quote:.2f});',
            f'    tl.fromTo("#vs-t1", {{ opacity: 0, x: -40 }}, {{ opacity: 1, x: 0, duration: 0.6, ease: "expo.out" }}, {t_new - .2:.2f});',
            f'    tl.fromTo(".vs-wo", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3, stagger: 0.18 }}, {t_old + .3:.2f});',
            f'    tl.fromTo(".vs-wn", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3, stagger: 0.28 }}, {t_new + .75:.2f});']
    for i in range(len(old)):
        t = t_old + .18 * i
        head += [f'    tl.fromTo("#vs-o{i}", {{ opacity: 0, y: -60 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "back.out(1.5)" }}, {t:.2f});',
                 f'    tl.fromTo("#vs-lo{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, {t + .2:.2f});']
    return css, html, [*head, *js, f"    tl.set({{}}, {{}}, {d});"]


# --------------------------------------------------------------------------------------------------- the templates' looks
def _title(c):
    return c["versus"].get("title") or TITLE


def scene_j(c, pal, d):
    import build_j as J
    import illust
    W, _, _ = illust.cast(c)
    wsvg, amb = illust.world(W, SID, illust.seed(c))

    def shelf(row, y, s):
        col, low = ("#b9ad9b", "#978b7a") if row == "o" else ("#c8935f", "#a06f42")
        y += s / 2 + 9
        return f'<rect x="{X0 - 6}" y="{y}" width="{X1 - X0 + 12}" height="16" rx="6" fill="{col}" /><rect x="{X0 - 6}" y="{y + 11}" width="{X1 - X0 + 12}" height="8" rx="4" fill="{low}" />'
    T = {"tile": _paper, "ink": J.INK, "sub": "#6b6055", "acc": J.acc(pal), "red": RED, "rim": "#ffffff", "box": "rgba(255, 253, 248, 0.96)", "dim": "#7d7468", "tag": J.acc(pal), "top": 286, "under": shelf}
    css, html, js = core(c, pal, d, T)
    css += """
    #vs-back { position: absolute; left: 74px; top: 270px; width: 1772px; height: 660px; border-radius: 34px; opacity: 0.93; }"""
    body = J.stage(SID, wsvg) + J.haze(0.3) + '<div class="cd" id="vs-back" data-layout-ignore></div>' + J.title(SID, "WHAT CHANGED", grad_text(_title(c), "ac"), 60) + html
    return J.jscene(SID, pal, css, body, [J.cam(SID, d, 1.0, 1.03)] + amb(0, d) + [J.up("#vs-tc", 0.2, 0, 0.9, 30), J.up("#vs-back", 0.35, 0, 0.8, 40)] + js, c=c)


def scene_k(c, pal, d):
    import build_k as K

    def lane(row, y, s):
        return f'<path d="M{X0 - 10} {y + s / 2 - 16}H{X1 + 10}l-60 46H{X0 - 70}z" fill="{"#aeb8c5" if row == "o" else tint(pal[1], .5)}" opacity="0.6" />'
    T = {"tile": _block, "ink": K.INK, "sub": K.MUTED, "acc": K.acc(pal), "red": RED, "rim": "#ffffff", "box": "#ffffff", "dim": "#76839a", "tag": K.acc(pal), "top": 282, "under": lane}
    css, html, js = core(c, pal, d, T)
    css += f"""
    .vq {{ box-shadow: {K.edge(tint(pal[1], 0.5), 6)}, 20px 26px 46px rgba(20, 40, 70, 0.12); }}"""
    body = K.ground(SID, pal, c) + K.title(SID, "무엇이 달라졌나", grad_text(_title(c), "ac")) + html
    return K.kscene(SID, pal, css, body, [K.drift(SID, d)] + K.heads(SID) + js, c=c)


def scene_a(c, pal, d):
    from build_def import FONT
    from build_sig import heading, sc
    acc = tint(pal[1], .25)
    T = {"tile": _lit, "ink": "#ffffff", "sub": "#b4bccb", "acc": acc, "red": "#ff5a52", "rim": "rgba(10, 12, 18, 0.85)", "box": "rgba(20, 24, 34, 0.86)", "dim": "#4c5564", "tag": darken(pal[1], .25), "top": 270, "low": 12, "under": lambda *_: ""}
    css, html, js = core(c, pal, d, T)
    css = FONT + "\n" + css + f"""
    #vs-glow {{ left: 500px; top: 240px; background: radial-gradient(circle, {A.rgba(pal[1], 0.26)} 0%, rgba(0, 0, 0, 0) 66%); }}"""
    return sc(SID, pal, css, heading(SID, "WHAT CHANGED", _title(c)) + "\n      " + html, js, d)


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
