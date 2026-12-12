"""Checks of the `anim` block: the storyboard template M (명세서 애니메이션) turns into scenes.

The block is optional. Without it template M makes its storyboard from the content's own fields (build_m.auto_steps), so
every content renders as M. With it, each step is a chapter of the specification drawn on a stage of 960×500 units:
actors (icons, process illustrations, the spec's figures, vessels, particles, bars, numbers, lines) and timed actions
(in, move, flow, morph, fill, pulse, cross, link, mark, zoom). CONTENT_SPEC.md "명세서 애니메이션" has the schema.

Everything here is data the builder writes into SVG and GSAP: ids, numbers, colour names and short texts only, no markup
(validate.py refuses tags in every string) and no code.

Usage: python -I tools/animcheck.py data/content/*.json
"""
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from icons import ICONS  # noqa: E402
from build import em_width  # noqa: E402
from sigcheck import KEYS as ART_KEYS, MEDIA  # noqa: E402  journey illustrations (build_sig.material) and flow media

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VW, VH = 960, 500  # stage units
COVER, OUTRO, OVERLAP = 6.5, 6.5, 0.5  # seconds; scenes overlap by 0.5 s
MAX_TOTAL = 60.0
TONES = {"a", "b", "c", "accent", "new", "good", "bad", "muted", "ink"} | MEDIA
KINDS = {"icon", "art", "figure", "box", "vessel", "dots", "text", "num", "bar", "line"}
ACTIONS = {"in", "out", "move", "flow", "morph", "fill", "pulse", "cross", "link", "mark", "zoom"}
ID = re.compile(r"[a-z][a-z0-9_]{0,15}")
FIGURE = re.compile(r"fig-p\d+-[A-Za-z0-9_-]+\.(jpg|png)")
STEPS, ACTORS, DOS = (2, 7), 14, 30
DUR = (6.0, 16.0)
# text limits in em (Noto Sans KR bold); the scene head is one line
LIM = {"g": 7, "nm": 6.2, "title": 26, "key": 44, "src": 22, "label": 9, "sub": 12, "text": 22, "u": 4, "t": 7}
SYL_PER_S = 5.0  # what the voice says per second of a scene, pauses included (CONTENT_SPEC 나레이션)


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def syllables(text):
    return sum(1 for ch in str(text or "") if 0xAC00 <= ord(ch) <= 0xD7A3 or ch.isalnum())


def say_budget(dur):
    """Syllables a step of dur seconds can voice at a natural pace (the voice window is about dur - 1.3 s)."""
    return int((dur - 2.0) * SYL_PER_S)


def total(durs):
    """Video length: cover + steps + ending, minus the 0.5 s overlaps."""
    return round(COVER + sum(durs) + OUTRO - OVERLAP * (len(durs) + 1), 2)


def plain(s):
    return str(s or "").replace("|", "")


def problems(c, appno_ok=True):
    """Errors in c['anim'] (an empty list when there is no block or it is ready to build). Never raises."""
    try:
        return _problems(c, appno_ok)
    except (KeyError, TypeError, AttributeError, IndexError, ValueError, OverflowError) as e:
        return [f"anim 구조 오류: {type(e).__name__} {e}"]


def _problems(c, appno_ok):
    an = c.get("anim")
    if an is None:
        return []
    if not isinstance(an, dict) or not isinstance(an.get("steps"), list):
        return ['anim은 {"steps": [...]} 모양이어야 함']
    errs = []
    steps = an["steps"]
    if not STEPS[0] <= len(steps) <= STEPS[1]:
        errs.append(f"anim.steps {STEPS[0]}~{STEPS[1]}개 (지금 {len(steps)}개)")
    durs = []
    for si, st in enumerate(steps):
        at = f"anim.steps[{si}]"
        if not isinstance(st, dict):
            errs.append(f"{at}: 객체가 아님")
            continue
        for k in ("g", "nm", "title"):
            if not isinstance(st.get(k), str) or not st[k].strip():
                errs.append(f"{at}.{k} 필요")
        for k in ("g", "nm", "title", "key", "src"):
            if st.get(k) is not None and not isinstance(st[k], str):
                errs.append(f"{at}.{k}는 글자")
            elif em_width(plain(st.get(k))) > LIM[k] and st.get(k):
                errs.append(f"{at}.{k} 너무 김({em_width(plain(st[k])):.1f}em > {LIM[k]}): {plain(st[k])}")
        d = st.get("dur", 8)
        if not num(d) or not DUR[0] <= d <= DUR[1]:
            errs.append(f"{at}.dur {DUR[0]:g}~{DUR[1]:g}초")
            d = 8
        durs.append(d)
        say = st.get("say")
        if say is not None and not isinstance(say, str):
            errs.append(f"{at}.say는 글자")
        elif say and syllables(say) > say_budget(d) * 1.25:
            errs.append(f"{at}.say 너무 김({syllables(say)}음절 > {say_budget(d)}, 장면 {d:g}초): 문장을 줄이거나 dur를 늘림")
        errs += _stage(st, at, d, c, appno_ok)
    if durs and total(durs) > MAX_TOTAL:
        errs.append(f"anim 전체 길이 {total(durs):g}초 > {MAX_TOTAL:g}초: steps의 dur 합을 {MAX_TOTAL - total(durs) + sum(durs):g}초 이하로")
    return errs


def _pt(p):
    return isinstance(p, list) and len(p) == 2 and num(p[0]) and num(p[1]) and 0 <= p[0] <= VW and 0 <= p[1] <= VH


def _stage(st, at, d, c, appno_ok):
    errs = []
    actors = st.get("actors")
    if not isinstance(actors, list) or not 1 <= len(actors) <= ACTORS:
        return [f"{at}.actors 1~{ACTORS}개"]
    kinds = {}
    for ai, a in enumerate(actors):
        where = f"{at}.actors[{ai}]"
        if not isinstance(a, dict):
            errs.append(f"{where}: 객체가 아님")
            continue
        aid, k = a.get("id"), a.get("k")
        if not isinstance(aid, str) or not ID.fullmatch(aid):
            errs.append(f"{where}.id: 영문 소문자로 시작하는 16자 이내(a-z, 0-9, _)")
        elif aid in kinds:
            errs.append(f"{where}.id '{aid}' 중복")
        if k not in KINDS:
            errs.append(f"{where}.k '{k}': {', '.join(sorted(KINDS))} 중 하나")
            continue
        kinds[aid] = (k, a)
        where = f"{where}({aid})"
        if k != "line" and not _pt([a.get("x"), a.get("y")]):
            errs.append(f"{where}: x 0~{VW}, y 0~{VH} (무대 단위) 필요")
        if a.get("tone") is not None and a["tone"] not in TONES:
            errs.append(f"{where}.tone '{a['tone']}': {', '.join(sorted(TONES))} 중 하나")
        for key in ("label", "sub", "text", "u", "t"):
            v = a.get(key)
            if v is not None and (not isinstance(v, str) or em_width(v) > LIM[key]):
                errs.append(f"{where}.{key} 글자 {LIM[key]}em 이내")

        def rng(key, lo, hi, need=False):
            v = a.get(key)
            if v is None and not need:
                return
            if not num(v) or not lo <= v <= hi:
                errs.append(f"{where}.{key} {lo}~{hi}")
        rng("ls", 22, 40)  # 22 units ≈ 28 px on the frame, what a phone can read
        if k == "icon":
            if a.get("icon") not in ICONS:
                errs.append(f"{where}.icon '{a.get('icon')}': CONTENT_SPEC 아이콘 목록에 있는 이름")
            rng("s", 40, 220)
        elif k == "art":
            if a.get("art") not in ART_KEYS:
                errs.append(f"{where}.art '{a.get('art')}': {', '.join(sorted(ART_KEYS))} 중 하나")
            rng("s", 120, 420)
        elif k == "figure":
            fn = a.get("fn")
            if not isinstance(fn, str) or not FIGURE.fullmatch(fn):
                errs.append(f"{where}.fn 도면 파일명 형식 오류: {fn}")
            elif appno_ok and not os.path.isfile(os.path.join(ROOT, "data", "patents", str(c.get("appno")), fn)):
                errs.append(f"{where}.fn 도면 파일 없음: {fn}")
            rng("w", 120, 900, True)
            rng("h", 100, 480, True)
            marks = a.get("marks") or []
            if not isinstance(marks, list) or len(marks) > 6:
                errs.append(f"{where}.marks 6개 이내")
                marks = []
            for mi, m in enumerate(marks):
                if not (isinstance(m, dict) and num(m.get("x")) and num(m.get("y")) and 0 <= m["x"] <= 1 and 0 <= m["y"] <= 1):
                    errs.append(f"{where}.marks[{mi}]: x·y는 도면 비율 0~1")
                elif m.get("ref") is not None and len(str(m["ref"])) > 5:
                    errs.append(f"{where}.marks[{mi}].ref 5자 이내(도면 부호)")
        elif k == "box":
            rng("w", 60, 600, True)
            rng("h", 40, 300, True)
            if not a.get("label"):
                errs.append(f"{where}.label 필요")
            if a.get("icon") is not None and a["icon"] not in ICONS:
                errs.append(f"{where}.icon '{a['icon']}' 없는 아이콘")
        elif k == "vessel":
            rng("w", 60, 400, True)
            rng("h", 60, 400, True)
            rng("level", 0, 1)
        elif k == "dots":
            rng("w", 20, 600, True)
            rng("h", 20, 400, True)
            rng("n", 3, 40)
            rng("r", 2, 16)
        elif k == "text":
            if not a.get("text"):
                errs.append(f"{where}.text 필요")
            rng("size", 22, 64)
        elif k == "num":
            if not re.search(r"[0-9]", str(a.get("v", ""))) or len(str(a.get("v"))) > 10:
                errs.append(f"{where}.v 숫자가 든 10자 이내 글자(명세서 값 그대로, 예: \"14.6\")")
            rng("size", 28, 96)
        elif k == "bar":
            rng("v", 0, 1e12, True)
            rng("max", 1e-12, 1e12, True)
            if num(a.get("v")) and num(a.get("max")) and a["v"] > a["max"]:
                errs.append(f"{where}: v가 max보다 큼")
            rng("h", 40, 380)
            rng("w", 20, 160)
        elif k == "line":
            pts = a.get("pts")
            if not isinstance(pts, list) or not 2 <= len(pts) <= 8 or not all(map(_pt, pts)):
                errs.append(f"{where}.pts 2~8점, 각 [x, y] 무대 안")
    dos = st.get("do", [])
    if not isinstance(dos, list) or len(dos) > DOS:
        return errs + [f"{at}.do {DOS}개 이내 목록"]
    for di, x in enumerate(dos):
        where = f"{at}.do[{di}]"
        if not isinstance(x, dict):
            errs.append(f"{where}: 객체가 아님")
            continue
        a = x.get("a")
        if a not in ACTIONS:
            errs.append(f"{where}.a '{a}': {', '.join(sorted(ACTIONS))} 중 하나")
            continue
        where = f"{where}({a})"
        t = x.get("t")
        if not num(t) or not 0 <= t <= d - 0.5:
            errs.append(f"{where}.t 0~{d - 0.5:g}초(장면 끝 0.5초 전까지)")
        if x.get("dur") is not None and (not num(x["dur"]) or not 0.2 <= x["dur"] <= 10):
            errs.append(f"{where}.dur 0.2~10초")
        if x.get("tone") is not None and x["tone"] not in TONES:
            errs.append(f"{where}.tone '{x['tone']}' 없는 색 이름")
        if x.get("label") is not None and (not isinstance(x["label"], str) or em_width(x["label"]) > LIM["label"]):
            errs.append(f"{where}.label 글자 {LIM['label']}em 이내")

        def target(key="id", want=None):
            v = x.get(key)
            if v not in kinds:
                errs.append(f"{where}.{key} '{v}': 이 장면의 actors에 없는 id")
                return None
            if want and kinds[v][0] not in want:
                errs.append(f"{where}.{key} '{v}': {'·'.join(sorted(want))} 배우에만 쓸 수 있음")
                return None
            return kinds[v][1]
        if a in ("in", "out", "pulse", "cross"):
            target()
        elif a == "move":
            target()
            if not _pt(x.get("to")):
                errs.append(f"{where}.to [x, y] 무대 안")
        elif a == "flow":
            pts = x.get("path")
            if not isinstance(pts, list) or not 2 <= len(pts) <= 8 or not all(map(_pt, pts)):
                errs.append(f"{where}.path 2~8점, 각 [x, y] 무대 안")
            if x.get("n") is not None and (not isinstance(x["n"], int) or not 3 <= x["n"] <= 24):
                errs.append(f"{where}.n 3~24")
        elif a == "morph":
            act = target(want={"icon", "art"})
            if act is not None:
                if act["k"] == "icon" and x.get("icon") not in ICONS:
                    errs.append(f"{where}.icon '{x.get('icon')}' 없는 아이콘")
                if act["k"] == "art" and x.get("art") not in ART_KEYS:
                    errs.append(f"{where}.art '{x.get('art')}' 없는 그림")
        elif a == "fill":
            target(want={"vessel"})
            if not num(x.get("level")) or not 0 <= x["level"] <= 1:
                errs.append(f"{where}.level 0~1")
        elif a == "link":
            target("from")
            target("to")
            if x.get("from") == x.get("to"):
                errs.append(f"{where}: from과 to가 같음")
        elif a == "mark":
            act = target(want={"figure"})
            if act is not None:
                i = x.get("i")
                if not isinstance(i, int) or not 0 <= i < len(act.get("marks") or []):
                    errs.append(f"{where}.i 그 도면 marks의 번호(0부터)")
        elif a == "zoom":
            box = x.get("box")
            if not x.get("reset"):
                if not (isinstance(box, list) and len(box) == 4 and all(map(num, box)) and box[2] >= 120 and box[3] >= 60
                        and _pt(box[:2]) and _pt([box[0] + box[2], box[1] + box[3]])):
                    errs.append(f'{where}.box [x, y, w, h] 무대 안(w 120 이상, h 60 이상) 또는 "reset": true')
    return errs


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    bad = 0
    for p in sys.argv[1:]:
        e = problems(json.load(open(p, encoding="utf-8")))
        bad += bool(e)
        print(os.path.basename(p), "OK" if not e else "")
        for x in e:
            print("   -", x)
    sys.exit(1 if bad else 0)
