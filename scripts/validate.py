"""Validate content JSON files against CONTENT_SPEC limits.

Usage: python -I tools/validate.py [--template A..I|S|M] data/content/*.json
Errors (-) block the video; warnings (~) do not. Without --template every check is an error, signature included (authoring);
with --template A..I the signature block's problems (template S only) are warnings, and so are the anim block's (template M
only) for every template but M. Exit code 1 when any file has an error.
"""
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from icons import ICONS  # noqa: E402
from build import PALETTES, contact, contact_label, em_width, holder_line  # noqa: E402
import sigcheck  # noqa: E402
import animcheck  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPNO = re.compile(r"\d{13}")
FIGURE = re.compile(r"fig-p\d+-[A-Za-z0-9_-]+\.(jpg|png)")  # a bare file name in data/patents/<appno>/
TEMPLATES = tuple("ABCDEFGHISM")
# word-break: keep-all never wraps inside a space-free word, so a long compound (바이러스명) runs off the frame, or with
# overflow-wrap: anywhere is cut at whatever syllable meets the edge. The tightest boxes (the 9:16 covers C c1-sub, B b1-sub,
# F f1-t) hold 10 Hangul syllables and cut 11; 9em (10 syllables by em_width) leaves room for its estimate of Latin capitals.
LONG_WORD = 9.0
# where Chromium still wraps under keep-all besides spaces: next to punctuation that touches a Hangul syllable (· - / ( . ~ _
# ...) and after a hyphen or dash. Hangul, Latin and digits run together, and 'ㆍ' (a jamo), '·' '/' between Latin and the
# straight quotes " ' (UAX 14 glues them to both neighbours; the curly ” does break) never break.
_P = r"(?:[^\w\s\"']|_)"
BREAKS = re.compile(rf"\s+|(?<=[가-힣])(?={_P})|(?<={_P})(?=[가-힣])|(?<=[-–])")


def appno_ok(appno):
    return bool(APPNO.fullmatch(str(appno or "")))


def figure_ok(fn):
    return isinstance(fn, str) and bool(FIGURE.fullmatch(fn))


def _num(v):  # a JSON number: no bool, NaN or Infinity (json.load takes those); a 400-digit int is fine (isfinite is not)
    return isinstance(v, (int, float)) and not isinstance(v, bool) and (isinstance(v, int) or math.isfinite(v))


def _show(v, n=24):  # a value echoed in a message: a 400-digit number or a long string must not swamp the log line
    s = (str(v) if isinstance(v, int) else f"{v:g}") if _num(v) else repr(v)
    return s if len(s) <= n else s[:n] + "…"


def check(path, template=None, warns=None):
    """Problems in one content JSON (empty list when it is ready to build); never raises on malformed content.
    template: the template being made (A-I, S, M). None checks everything as for S and M (content authoring); for the
    others the signature block's problems become warnings, since only S reads it, and the anim block's unless it is M. warns: a list that collects the non-blocking notes."""
    w = [] if warns is None else warns
    try:
        return _check(path, (template or "S").upper(), w, template is None)
    except (KeyError, TypeError, AttributeError, IndexError, ValueError, OverflowError) as e:  # Overflow: a huge int as float
        return [f"구조 오류(필드 형식·누락): {type(e).__name__} {e}"]


def _check(path, template, warn, authoring=False):
    errs = []
    try:
        c = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        return [f"JSON 오류: {e}"]

    def lim(label, text, max_em):
        t = (text or "").replace("|", "").replace("<br />", "")
        if em_width(t) > max_em:
            errs.append(f"{label} 너무 김({em_width(t):.1f}em > {max_em}): {t}")

    def unbroken(label, text):  # a warning: overflow-wrap still keeps it inside the box, but breaks it at any syllable
        for wd in BREAKS.split(re.sub(r"<br\s*/?>", " ", (text or "").replace("|", ""))):
            if em_width(wd) > LONG_WORD:
                warn.append(f"{label} 띄어쓰기 없는 낱말이 김({em_width(wd):.1f}em > {LONG_WORD}): {wd} → "
                            "읽는 자리에서 한 칸 띄우거나('오이녹반모자이크 바이러스') 약어로(CGMMV)")

    for k in ("order", "appno", "regno", "title", "name", "sub", "institute", "palette", "hero", "headline", "chips", "process", "proof", "features", "apps", "source"):
        if k not in c:
            errs.append(f"필드 누락: {k}")
    if errs:
        return errs
    # produce names the deliverable after the file (patents/<file's appno>.mp4) while the builders show the content's appno:
    # a copied file with the other number left in would ship one patent's video under another's number
    m = re.match(r"(\d+)-(\d{13})\.json$", os.path.basename(path))
    if m and str(c["appno"]) != m.group(2):
        errs.append(f"파일명의 출원번호 {m.group(2)}와 appno {c['appno']}가 다름")
    if m and str(c["order"]) != str(int(m.group(1))):
        warn.append(f"파일명의 순번 {int(m.group(1))}와 order {c['order']}가 다름")
    if c["palette"] not in PALETTES:
        errs.append(f"palette 잘못됨: {c['palette']}")
    icons = [c["hero"]] + [a["icon"] for a in c["apps"]] + [i.get("icon") for i in c["proof"].get("items", []) if i.get("icon")]
    for ic in icons:
        if ic not in ICONS:
            errs.append(f"없는 아이콘: {ic}")
    lim("name", c["name"], 8.6)
    lim("sub", c["sub"], 20)
    lim("headline", c["headline"], 26)
    # the big keep-all titles (covers, scene heads); name is nowrap + fit and already under 9em. proof.title is shown
    # only by the anatomy scene, so it is measured there
    for label, text in (("sub", c["sub"]), ("headline", c["headline"]), ("process.title", c["process"].get("title")),
                        ("features.title", c["features"].get("title"))):
        unbroken(label, text)
    say = c.get("say")  # spoken readings of written names (narration.readings): {"DEW POT": "듀 팟"}
    if say is not None and not (isinstance(say, dict) and all(isinstance(k, str) and isinstance(v, str) and v.strip()
                                                               for k, v in say.items())):
        errs.append('say 형식 잘못됨: {"화면 표기": "한글 읽기"} 모양이어야 함')
    elif re.search(r"[A-Za-z]{2,}", c["name"].replace("|", "")) and c["name"].replace("|", "").strip() not in (say or {}):
        warn.append(f"name에 영문이 있음({c['name'].replace('|', '')}): 음성이 영어로 읽음 - "
                    f'"say": {{"{c["name"].replace("|", "").strip()}": "한글 읽기"}}를 넣으면 그렇게 읽음')
    if c.get("music") is not None:  # the track comes from assets/music, picked by application number (music.py)
        warn.append("music 블록은 쓰이지 않음(배경음악은 assets/music에서 출원번호로 자동 배정): 지워도 됨")
    # ending credits (branding.json or the content's own "branding"): the 9:16 endings are the narrowest
    lim("contact(기술이전 문의처)", contact(c), 14)
    lim("contact_label", contact_label(c), 8)
    lim("holder(특허권자 줄)", holder_line(c), 34)
    if len(c["chips"]) != 4:
        errs.append("chips는 4개")
    for ch in c["chips"]:
        lim("chip.k", ch["k"], 11)
        lim("chip.v", ch["v"] + ch.get("u", ""), 9.5)
    st = c["process"]["steps"]
    if not 3 <= len(st) <= 6:
        errs.append("process.steps 3~6개")
    lim("process.title", c["process"]["title"], 22)
    lim("process.note", c["process"].get("note", ""), 44)
    for s in st:
        lim("step.n", s["n"], 9)
        lim("step.d", s["d"], 16)
        lim("step.big", s["big"] + s.get("u", ""), 7.5)
    # the builders join it into data/patents/<appno>/ paths, so a JSON number (which appno_ok also takes) fails there
    appno = c["appno"] if isinstance(c["appno"], str) and appno_ok(c["appno"]) else None
    pr = c["proof"]
    if pr.get("kind") == "anatomy":
        fn = pr.get("figure")
        if not fn:  # every builder reads proof.figure for anatomy (a missing key used to pass as the patent folder itself)
            errs.append("proof.figure 필요(anatomy: 부호가 보이는 도면 파일명)")
        elif figure_ok(fn) and appno and not os.path.isfile(
                os.path.join(ROOT, "data", "patents", appno, fn)):  # a bad name or appno is reported below
            errs.append(f"figure 파일 없음: {fn}")
        for p in pr.get("parts", []):
            lim("part.n", p["n"], 11)
            lim("part.d", p["d"], 21)
        lim("proof.title", pr.get("title", ""), 22)
        unbroken("proof.title", pr.get("title"))
    else:
        items = pr.get("items", [])
        if not 1 <= len(items) <= 3:
            errs.append("proof.items 1~3개")
        for it in items:
            lim("item.big", it["big"] + it.get("u", ""), 7)
            lim("item.l", it["l"], 12)
            for line in it.get("s", "").split("<br />"):
                lim("item.s 줄", line, 22)
            for b in it.get("bars") or []:
                lim("bar.l", b["l"], 18)
                if not isinstance(b.get("v"), (int, float)):
                    errs.append(f"bar.v 숫자 아님: {b}")
    lim("source", c["source"], 48)
    f = c["features"]
    lim("features.title", f.get("title", ""), 22)
    lim("big.l", f["big"]["l"], 12)
    lim("big.s", f["big"]["s"], 13)
    if len(f["tiles"]) != 6:
        errs.append("features.tiles는 6개")
    for t in f["tiles"]:
        lim("tile.v", t["v"], 5.6)
        lim("tile.l", t["l"], 8.8)
        lim("tile.s", t["s"], 11.5)
    if len(c["apps"]) != 5:
        errs.append("apps는 5개")
    for a in c["apps"]:
        lim("app.n", a["n"], 8)
        for line in a["s"].split("<br />"):
            lim("app.s 줄", line, 9.5)
    def strings(x, at=""):
        if isinstance(x, str):
            yield at, x
        elif isinstance(x, dict):
            for k, v in x.items():
                yield from strings(v, f"{at}.{k}" if at else k)
        elif isinstance(x, list):
            for i, v in enumerate(x):
                yield from strings(v, f"{at}[{i}]")
    for at, v in strings(c):
        if re.search(r"<(?!br />)[A-Za-z/!?]", v.replace("<br/>", "<br />")):  # tags only; '<4%' is text
            errs.append(f"허용되지 않은 마크업({at}): <br /> 외 태그 금지")
    if not appno:
        errs.append("appno는 숫자 13자리 문자열")

    def obj(x):  # a misshapen S-only block is sigcheck's to report (an error for S, a note for A-I), not a crash here
        return x if isinstance(x, dict) else {}
    sig = obj(c.get("signature"))
    for at, fn in [("proof.figure", c["proof"].get("figure")), ("signature.figure", sig.get("figure")),
                   ("signature.run.figure", obj(sig.get("run")).get("figure")), ("signature.path.figure", obj(sig.get("path")).get("figure"))]:
        if fn is not None and not figure_ok(fn):
            errs.append(f"{at} 파일명 형식 오류: {fn}")
    for i, part in enumerate(c["proof"].get("parts", [])):  # markers on the drawing: fractions of the figure image
        if ("x" in part) != ("y" in part) or any(not (isinstance(part.get(k), (int, float)) and 0 <= part[k] <= 1) for k in ("x", "y") if k in part):
            errs.append(f"proof.parts[{i}]: x·y는 함께, 도면 비율 0~1")
    # template S: is the technology's own structure there? Only S reads the signature block, so for A-I its problems
    # (a missing second drawing, a typo in the S-only data) are notes to fix before an S run, not a reason to skip.
    # The file-name and markup checks above stay errors for every template: they guard what goes into any page.
    sig = [f"signature: {e}" for e in sigcheck.problems(c)]
    if template == "S":
        errs += sig
    else:
        warn += sig
    # template M: the anim block (the authored storyboard). Without it M makes its own from the fields above
    anim = [f"anim: {e}" if not e.startswith("anim") else e for e in animcheck.problems(c, appno_ok=bool(appno))]
    if template == "M" or authoring:
        errs += anim
    else:
        warn += anim
    nar = c.get("narration") or {}
    budget = {"hook": 30, "overview": 30, "process": 45, "proof": 50, "figures": 25, "features": 30, "apps": 30, "outro": 25}
    for k, v in nar.items():
        if k not in budget:
            errs.append(f"narration 알 수 없는 항목: {k}")
            continue
        n = sum(1 for ch in v if 0xAC00 <= ord(ch) <= 0xD7A3 or ch.isalnum())
        if n > budget[k] * 1.25:
            errs.append(f"narration.{k} 너무 김({n}음절 > {budget[k]})")
    return errs


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Korean messages on a legacy console code page
    args, tpl = sys.argv[1:], None
    if "--template" in args:  # the template about to be made: A-I turn signature problems into warnings
        i = args.index("--template")
        tpl = (args[i + 1:i + 2] or [""])[0].upper()
        args = args[:i] + args[i + 2:]
        if tpl not in TEMPLATES:
            sys.exit(f"validate: --template {tpl or '?'}: one of A-I, S or M")
    bad = nw = 0
    for p in args:
        w = []
        e = check(p, tpl, w)
        bad, nw = bad + bool(e), nw + len(w)
        if e or w:
            print(os.path.basename(p))
            for x in e:
                print("   -", x)
            for x in w:
                print("   ~ 경고:", x)
    print(f"{len(args) - bad}/{len(args)} OK" + (f" (경고 {nw}건)" if nw else ""))
    sys.exit(1 if bad else 0)  # scripts can rely on the exit code; warnings never fail it
