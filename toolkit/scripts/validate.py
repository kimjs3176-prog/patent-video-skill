"""Validate content JSON files against CONTENT_SPEC limits.

Usage: python -I tools/validate.py [--template auto|A..K|S] data/content/*.json
Errors (-) block the video; warnings (~) do not. Without --template every check is an error, signature included (authoring);
with --template A..K the signature block's problems (template S only) are warnings. Exit code 1 when any file has an error.
"""
import difflib
import json
import math
import os
import re
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from icons import ICONS  # noqa: E402
from build import PALETTES, contact, contact_label, em_width, holder_line  # noqa: E402
import sigcheck  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPNO = re.compile(r"\d{13}")
FIGURE = re.compile(r"fig-p\d+-[A-Za-z0-9_-]+\.(jpg|png)")  # a bare file name in data/patents/<appno>/
TEMPLATES = tuple("ABCDEFGHIJKLMNS")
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


def _where(e):
    """The section the failing line of _check reads: "KeyError 'big'" alone did not say whose big is missing."""
    line = next((f.line or "" for f in reversed(traceback.extract_tb(e.__traceback__)) if f.name == "_check"), "")
    at = [k for k, rx in (("features", r'\bf\["|c\["features'), ("features.tiles[]", r'\bt\["'), ("chips[]", r'\bch\["|c\["chips'), ("process.steps[]", r'\bst?\["'),
                          ("proof", r'\bpr\["|c\["proof'), ("proof.items[]", r'\bit\["'), ("apps[]", r'\ba\["|c\["apps')) if re.search(rx, line)]
    return f" - {', '.join(at)} 확인" if at else ""


# names an author reaches for that are drawn under another one: said by meaning, since "feed" is spelled like "seed" but is a bowl
MEANS = {"cow": "animal", "cattle": "animal", "livestock": "animal", "dog": "animal", "cat": "animal", "horse": "animal", "goat": "animal", "chicken": "feather egg", "poultry": "feather egg",
         "duck": "feather", "plant": "sprout leaf", "crop": "rice sprout", "grain": "rice seed", "wheat": "rice", "feed": "bowl basket", "food": "bowl fork", "vegetable": "carrot leaf",
         "fruit": "apple", "insect": "bee", "bug": "bee", "larva": "bee", "medicine": "capsule", "pill": "capsule", "drug": "capsule", "hospital": "heart", "doctor": "heart people",
         "skin": "drop heart", "cosmetic": "drop bottle", "cream": "bottle drop", "lab": "flask microscope", "research": "microscope", "greenhouse": "sprout home", "house": "home",
         "building": "home factory", "money": "coins", "cost": "coins", "energy": "bolt", "power": "bolt", "battery": "bolt", "fire": "thermo", "heat": "thermo", "temperature": "thermo",
         "cold": "snow", "ice": "snow", "wind": "fan", "air": "fan", "ship": "globe truck", "export": "globe", "world": "globe", "time": "clock", "machine": "gear", "robot": "gear",
         "settings": "gear", "soil": "sprout", "fertilizer": "sprout", "search": "target", "eye": "camera", "monitor": "chart", "computer": "chip", "user": "people", "farmer": "people",
         "child": "people", "elderly": "people", "drink": "cup", "tea": "cup", "juice": "bottle", "wine": "bottle", "safety": "shield", "protect": "shield", "dna_test": "dna"}


def check(path, template=None, warns=None):
    """Problems in one content JSON (empty list when it is ready to build); never raises on malformed content.
    template: the template being made (A-K, S). None checks everything as for S (content authoring); for A-K the
    signature block's problems become warnings, since only S reads it. warns: a list that collects the non-blocking notes."""
    w = [] if warns is None else warns
    try:
        return _check(path, (template or "S").upper(), w)
    except (KeyError, TypeError, AttributeError, IndexError, ValueError, OverflowError) as e:  # Overflow: a huge int as float
        return [f"구조 오류(필드 형식·누락): {type(e).__name__} {e}" + _where(e)]


def _check(path, template, warn):
    errs = []
    try:
        with open(path, encoding="utf-8") as fh:
            c = json.load(fh)
    except Exception as e:
        return [f"JSON 오류: {e}"]

    def obj(x):  # a misshapen S-only block is sigcheck's to report (an error for S, a note for A-K), not a crash here
        return x if isinstance(x, dict) else {}
    sig = obj(c.get("signature"))
    ct_result = obj(sig.get("result")).get("kind") == "ct"

    # Only silent narration lines and an undetected Ct can be null.
    def nulls(x, at):
        if x is None:
            if ct_result and re.fullmatch(r"signature\.result\.(?:sensitivity|specificity)\[\d+\]\.ct", at):
                return
            if not re.search(r"(^|\.)narration\.", at):
                errs.append(f"{at}: null 대신 빈 문자열 \"\" 또는 필드 삭제")
        elif isinstance(x, dict):
            for k, v in x.items():
                nulls(v, f"{at}.{k}" if at else str(k))
        elif isinstance(x, list):
            for i, v in enumerate(x):
                nulls(v, f"{at}[{i}]")
    nulls(c, "")

    def lim(label, text, max_em):
        if text is not None and not isinstance(text, str):
            errs.append(f"{label}: 문자열이어야 함({_show(text)})")
            return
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
    if isinstance(c["proof"], dict):
        kind = c["proof"].get("kind")
        if kind not in ("stats", "anatomy"):
            errs.append(f"proof.kind 잘못됨: {_show(kind)} → stats(수치, 막대는 items[].bars) 또는 anatomy(도면 구성)")
        else:
            key, need = ("items", ("big", "l")) if kind == "stats" else ("parts", ("n", "x", "y"))
            rows = c["proof"].get(key)
            for i, it in enumerate(rows if isinstance(rows, list) else []):
                if isinstance(it, dict) and (gone := [k for k in need if k not in it]):
                    errs.append(f"proof.{key}[{i}]에 {', '.join(gone)} 없음")
                for k, b in enumerate(it.get("bars") or [] if isinstance(it, dict) and isinstance(it.get("bars"), list) else []):
                    if isinstance(b, dict) and (gone := [x for x in ("l", "v") if x not in b]):
                        errs.append(f"proof.{key}[{i}].bars[{k}]에 {', '.join(gone)} 없음")
            if not isinstance(rows, list) or not rows:
                errs.append(f"proof.{key} 없음({kind})")
        if errs:
            return errs
    if c.get("template") not in (None, "") and str(c["template"]).upper() not in TEMPLATES:
        errs.append(f"template 잘못됨: {_show(c['template'])} (A~N 또는 S, 자동 선별은 필드 삭제)")
    if c["palette"] not in PALETTES:
        errs.append(f"palette 잘못됨: {c['palette']}")
    icons = [c["hero"]] + [a["icon"] for a in c["apps"]] + [i.get("icon") for i in c["proof"].get("items", []) if i.get("icon")]
    icons += [t["icon"] for t in (c.get("features") or {}).get("tiles") or [] if isinstance(t, dict) and t.get("icon")]
    for ic in icons:
        if ic not in ICONS:
            errs.append(f"없는 아이콘: {ic}" + (f' (비슷한 이름: {", ".join(near)})' if (near := MEANS.get(str(ic).lower(), "").split() or difflib.get_close_matches(str(ic), ICONS, 3, 0.6)) else " (쓸 수 있는 이름은 CONTENT_SPEC.md '디자인 필드')"))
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
        warn.append(f"name에 영문이 있음({c['name'].replace('|', '')}): 음성 나레이션(--narrate)을 켜면 영어로 읽음 - "
                    f'"say": {{"{c["name"].replace("|", "").strip()}": "한글 읽기"}}를 넣으면 그렇게 읽음(자막만이면 무시해도 됨)')
    if c.get("music") is not None:  # videos carry no background music
        warn.append("music 블록은 쓰이지 않음(영상에 배경음악이 없음): 지워도 됨")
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
    lim("process.carrier", c["process"].get("carrier", ""), 8)  # rides on the D/E step frame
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
            lim("item.delta", str(it.get("delta") or ""), 8)
            for line in it.get("s", "").split("<br />"):
                lim("item.s 줄", line, 22)
            if it.get("max") is not None and not (_num(it["max"]) and it["max"] > 0):
                errs.append(f"item.max: 양수여야 함({_show(it['max'])})")
            for b in it.get("bars") or []:
                lim("bar.l", b["l"], 18)
                lim("bar.t", b.get("t", ""), 8)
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

    for at, fn in [("proof.figure", c["proof"].get("figure")), ("signature.figure", sig.get("figure")),
                   ("signature.run.figure", obj(sig.get("run")).get("figure")), ("signature.path.figure", obj(sig.get("path")).get("figure"))]:
        if fn is not None and not figure_ok(fn):
            errs.append(f"{at} 파일명 형식 오류: {fn}")
    for i, part in enumerate(c["proof"].get("parts", [])):  # markers on the drawing: fractions of the figure image
        if ("x" in part) != ("y" in part) or any(not (isinstance(part.get(k), (int, float)) and 0 <= part[k] <= 1) for k in ("x", "y") if k in part):
            errs.append(f"proof.parts[{i}]: x·y는 함께, 도면 비율 0~1")
    # the signature block: is the technology's own structure there? A builds its signature scenes only from a block
    # without problems (produce.has_signature) and its eight plain scenes otherwise, so for A-K its problems
    # (a missing second drawing, a typo in the S-only data) are notes to fix before an S run, not a reason to skip.
    # The file-name and markup checks above stay errors for every template: they guard what goes into any page.
    sig = [f"signature: {e}" for e in sigcheck.problems(c)]
    if template == "S":
        errs += sig
    else:
        warn += sig
    # illust (J only): an object of known names; a typo would silently draw the hero's default, a string crash J
    il = c.get("illust")
    if il is not None:
        import illust
        allowed = {"world": illust.WORLDS, "subject": illust.SUBJECTS, "person": illust.PEOPLE}
        if not isinstance(il, dict):
            errs.append(f"illust: {{\"world\", \"subject\", \"person\"}} 객체여야 함({_show(il)})")
        else:
            for k, v in il.items():
                if k not in allowed:
                    errs.append(f"illust 알 수 없는 항목: {k}")
                elif v not in allowed[k]:
                    errs.append(f"illust.{k}: {_show(v)} - {'|'.join(allowed[k])} 중 하나")
    for i, need, have in (sigcheck.slow_stages(c) if not sig else []):  # a block with problems is not built: no timing to check  # the stage card leaves before its text can be read (S journey)
        warn.append(f"signature.stages[{i}]: 단계 카드의 cond({sigcheck.stage_letters(c['signature']['stages'][i])}자)를 읽을 시간 부족"
                    f"({have:.1f}초 < {need:.1f}초) - cond를 줄이세요")
    import variety
    import optscenes  # it imports build, which the rest of this file does not need
    import explain
    import versus
    more, _ = variety.problems(c)
    errs += more
    for mod in (optscenes, versus, explain):
        e, w = mod.problems(c, template)
        errs += e
        warn += w
    nar = c.get("narration") or {}
    budget = {"hook": 30, "overview": 30, "process": 45, "proof": 50, "figures": 25, "scene": 40, "quote": 40, "versus": 40, "features": 30, "apps": 30, "outro": 25}
    for k, v in nar.items():
        if k not in budget:
            errs.append(f"narration 알 수 없는 항목: {k}")
            continue
        if v is not None and not isinstance(v, str):
            errs.append(f"narration.{k}: 문자열이어야 함({_show(v)})")
            continue
        n = sum(1 for ch in (v or "") if not ch.isspace())  # CONTENT_SPEC: letters without spaces
        if n > budget[k] * 1.25:
            errs.append(f"narration.{k} 너무 김({n}자 > {budget[k]})")
        elif n > budget[k]:
            warn.append(f"narration.{k} 한도 초과({n}자 > {budget[k]}): 템플릿에 따라 뒤 문장부터 잘림")
    return errs


def picked(path):
    """The template produce.py --template auto would make of this content (None, so everything is checked, if unreadable)."""
    import pick
    try:
        return pick.pick(json.load(open(path, encoding="utf-8")))[0]
    except Exception:
        return None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Korean messages on a legacy console code page
    args, tpl = sys.argv[1:], None
    if "--template" in args:  # the template about to be made: A-K turn signature problems into warnings
        i = args.index("--template")
        tpl = (args[i + 1:i + 2] or [""])[0].upper()
        args = args[:i] + args[i + 2:]
        if tpl != "AUTO" and tpl not in TEMPLATES:
            sys.exit(f"validate: --template {tpl or '?'}: auto, or one of A-N or S")
    bad = nw = 0
    for p in args:
        w = []
        e = check(p, picked(p) if tpl == "AUTO" else tpl, w)
        bad, nw = bad + bool(e), nw + len(w)
        if e or w:
            print(os.path.basename(p))
            for x in e:
                print("   -", x)
            for x in w:
                print("   ~ 경고:", x)
    print(f"{len(args) - bad}/{len(args)} OK" + (f" (경고 {nw}건)" if nw else ""))
    sys.exit(1 if bad else 0)  # scripts can rely on the exit code; warnings never fail it
