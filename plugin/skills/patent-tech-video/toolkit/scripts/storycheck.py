"""Story check: is the storyboard coherent and is the caption script (narration) well made and true to the specification?

validate.py guards what breaks a build (missing fields, texts too long for their box). This guards what makes a video
poor even though it builds: a figure the specification does not state, a script that lists instead of telling, a caption
that talks past what its scene shows, two scenes saying the same thing.

  오류  must be fixed (breaks a rule of CONTENT_SPEC: a banned claim, more than three claimed uses)
  확인  a number or a strong word that was not found in the specification text - look it up, fix it or leave it if it is there
  주의  craft: the video will still be made, and reads better when fixed

Usage: python -I tools/storycheck.py data/content/<file>.json [...]      exit code 1 when any file has an 오류
"""
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)  # python -I leaves the script's own folder out: the drawing check imports visuals

# words that sell instead of tell: allowed only when the specification itself uses them
HYPE = ("획기적", "혁신적", "혁신", "세계 최초", "최초", "세계 최고", "최고", "최상", "완벽", "탁월", "놀라운", "압도적", "유일", "독보적", "최첨단", "차세대")
SECTIONS = ("hook", "overview", "process", "proof", "features", "apps")  # figures: optional, outro: never shown
# a comma only as a thousands separator: 2,4-D and 1,2,3단계 are separate figures, not 24 and 123
_FIG = r"\d{1,3}(?:,\d{3})+(?!\d)(?:\.\d+)?|\d+(?:\.\d+)?"
_UPDOWN = r"(?:감소|증가|향상|절감|개선|단축|저감|상승|하락)"
NUM = re.compile(_FIG)
CALC = re.compile(r"(" + _FIG + r")\s*(배|(?:%|퍼센트)\s*" + _UPDOWN + r")")
SENT = re.compile(r"(?<=[.?!])\s+")


_DOWN, _UP = "감소|절감|저감|단축|하락|줄|낮", "증가|향상|상승|개선|늘|높"


def _same_change(claim, src):
    """'86% 절감' where the specification says "60~86% 줄여" or "절감율은 86%": the same figure and direction in other words."""
    if not (m := re.match(r"([\d.]+)(?:%|퍼센트)(\D+)$", claim)):
        return False
    n = r"(?<![\d.])" + re.escape(m[1]) + r"(?:%|퍼센트)"
    words = next((w for w in (_DOWN, _UP) if re.match(w, m[2])), "")
    return bool(words) and bool(re.search(rf"{n}(?:나|정도|가량|를|까지|이상|만큼)?(?:{words})|(?:{words})(?:율|률|효과)?[은는이가]?(?:각각|약|최대)?(?:[\d.]+%,)*{n}", src))


def _norm(text):
    """One comparable form: NFKC (full-width digits, ㎎ → mg), no thousands commas, no spaces."""
    t = unicodedata.normalize("NFKC", text or "")
    t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", t)  # also before a unit or Hangul: 1,200원, 1,500kg
    t = re.sub(r"(?<=\d)\s+(?=\d)", "|", t)  # table cells "81.91 650.50" stay two figures, not 81.91650.50
    return re.sub(r"\s+", "", t)


def numbers(text):
    """The figures in a text, as written minus thousands commas ('1,200' → '1200', '0.6–1.1' → '0.6', '1.1')."""
    out = []
    for m in NUM.finditer(unicodedata.normalize("NFKC", text or "")):
        out.append(m.group(0).replace(",", "").rstrip("."))
    return out


def _trivial(n):
    """Counts and ordinals ('5단계', 'STEP 03') are not claims about the invention."""
    try:
        v = float(n)
    except ValueError:
        return True
    return "." not in n and v <= 10


def _in(n, hay):
    """Is the figure in the text? As a whole number token: 14.6 is not found inside 114.65."""
    zeros = "0*" if "." in n else ""  # 650.5 written 650.50 in the specification is the same figure
    return re.search(r"(?<![\d.])" + re.escape(n) + zeros + r"(?!\d|\.\d)", hay) is not None


def _rounds(n, pool):
    """A caption may round what the screen shows in full ('78.03 g' → '78 g')."""
    try:
        v = float(n)
    except ValueError:
        return False
    for p in pool:
        try:
            q = float(p)
        except ValueError:
            continue
        if q != v and (round(q) == v or round(q, 1) == v):
            return True
    return False


def source_text(c, root=None):
    """The specification as text (fulltext.txt, claims and abstract of biblio.json), normalised; '' when not collected."""
    d = os.path.join(root or ROOT, "data", "patents", str(c.get("appno", "")))
    parts = []
    for fn in ("fulltext.txt", "biblio.json"):
        p = os.path.join(d, fn)
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8", errors="replace") as fh:
                    parts.append(fh.read())
            except OSError:
                pass
    return _norm(" ".join(parts))


def rights(c, root=None):
    """(level, where, message) about the patent's own number and standing, against the gazette's front page and KIPRIS's record."""
    d = os.path.join(root or ROOT, "data", "patents", str(c.get("appno", "")))
    bib, front = {}, ""
    try:
        with open(os.path.join(d, "biblio.json"), encoding="utf-8") as fh:
            bib = json.load(fh)
    except (OSError, ValueError):
        pass
    try:
        with open(os.path.join(d, "fulltext.txt"), encoding="utf-8", errors="replace") as fh:
            front = fh.read().split("=====PAGE=====")[0]
    except OSError:
        pass
    bib = bib if isinstance(bib, dict) else {}
    short = lambda n: re.sub(r"-0000$", "", re.sub(r"\s", "", str(n or "")))  # noqa: E731
    m = re.search(r"\(\s*11\s*\)\s*(등록|공개)번호\s*([\d-]{8,})", front)
    reg = short(bib.get("registerNumber")) or (short(m[2]) if m and m[1] == "등록" else "")
    pub = short(bib.get("openNumber")) or (short(m[2]) if m and m[1] == "공개" else "")
    has, label = short(c.get("regno")), str(c.get("patlabel") or "등록특허")
    if has and (reg or pub):
        if has not in (reg, pub):
            yield "오류", "regno", f"특허번호 {has}이(가) 공보와 다름: " + " · ".join(f"{k}번호 {v}" for k, v in (("등록", reg), ("공개", pub)) if v)
        elif has != reg and "등록" in label:
            yield "오류", "patlabel", f"공개번호 {has}에 \"{label}\" 표시: " + (f"등록번호 {reg}로 바꾸기" if reg else '"공개특허"로 바꾸기')
        elif has != reg and reg:
            yield "주의", "regno", f"이미 등록된 특허: 등록번호 {reg}로 바꾸고 patlabel은 \"등록특허\""
        elif has == reg and "공개" in label:
            yield "오류", "patlabel", f"등록번호 {has}에 \"{label}\" 표시: \"등록특허\"로 바꾸기"
    state = str(bib.get("registerStatus") or "")
    if re.search(r"거절|소멸|취하|포기|무효|각하|취소", state):
        yield "확인", "-", f"KIPRIS 상태가 \"{state}\"(자료를 받은 때 기준): 권리가 없는 특허의 기술이전 영상이 맞는지 사용자에게 알리고 진행"


def _numtext(v):
    """A JSON number as the figure it shows: 23 → '23', 650.5 → '650.5' (no exponent, no trailing zeros)."""
    return str(v) if isinstance(v, int) else (f"{v:.10f}".rstrip("0").rstrip(".") or "0")


def strings(x, at="", nums=False):
    """(where, text) of every text leaf; with nums, also the numbers (bar values, temperatures) drawn on screen."""
    if isinstance(x, str):
        yield at, x
    elif nums and isinstance(x, (int, float)) and not isinstance(x, bool):
        yield at, _numtext(x)
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from strings(v, f"{at}.{k}" if at else k, nums)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from strings(v, f"{at}[{i}]", nums)


SKIP_KEYS = ("appno", "regno", "order", "source", "notes", "institute", "palette", "hero", "icon", "figure", "key", "patlabel",
             "branding", "say", "illust", "seq", "ref", "max", "pts", "drip")


def shown(c):
    """(where, text) of what the video shows or says about the invention (not the numbers of the patent itself, file names, icons)."""
    for at, v in strings(c, nums=True):
        leaf = re.sub(r"\[\d+\]", "", at).split(".")
        if any(k in SKIP_KEYS for k in leaf) or leaf[-1] in ("x", "y"):
            continue
        yield at, v


def sentences(text):
    return [s for s in SENT.split((text or "").strip()) if s.strip()]


# 팔십사 점 삼 퍼센트, 사십팔 시간: a caption shows what is written, and the voice reads the digits by itself
_SPELLED = re.compile(r"(?<![가-힣])(?=[일이삼사오육칠팔구십백천만영공 ]*[십백천점]|[일이삼사오육칠팔구](?=\s?퍼센트))[일이삼사오육칠팔구십백천만영공]{2,}(?:\s?점\s?[일이삼사오육칠팔구영공]+)?\s?"
                      r"(?:퍼센트|프로(?![가-힣])|도(?=[ .,에로]|일 때|이하|이상|$)|시간|분(?=[ .,간]|$)|초(?=[ .,간]|$)|배(?=[ .,로]|$)|일간|주간|개월|년|그램|킬로|밀리|리터|미터|센티)")


def _letters(s):
    return sum(1 for ch in s if not ch.isspace())


def _script(c):
    """Every caption line: (where, text)."""
    out = [(f"narration.{k}", v) for k, v in (c.get("narration") or {}).items() if isinstance(v, str) and v.strip()]
    sig = c.get("signature") if isinstance(c.get("signature"), dict) else {}
    out += [(f"signature.narration.{k}", v) for k, v in (sig.get("narration") or {}).items() if isinstance(v, str) and v.strip()]
    return out


def check(c, root=None):
    """[(level, where, message)] for one content dict; never raises on a misshapen one (validate reports the shape)."""
    try:
        return _check(c, root)
    except (KeyError, TypeError, AttributeError, IndexError, ValueError) as e:
        return [("주의", "-", f"구조를 읽지 못해 이야기 점검을 건너뜀({type(e).__name__}): validate.py를 먼저 통과시킬 것")]


def _check(c, root):
    out = []

    def add(level, where, msg):
        out.append((level, where, msg))
    src = source_text(c, root)
    claims = src.replace("퍼센트", "%") if src else ""
    script = _script(c)
    screen = [(at, v) for at, v in shown(c) if "narration" not in at]
    screen_nums = {n for _, v in screen for n in numbers(v)}

    # ---- the patent's own number and standing
    out += rights(c, root)

    # ---- lines the writer broke by hand (<br />) should carry an even share: one long line over a stub reads lopsided
    for at, v in screen:
        lines = [re.sub(r"<[^>]+>", "", x).strip() for x in re.split(r"<br\s*/?>", v)]
        if len(lines) > 1 and all(lines):
            lo, hi = min(map(_letters, lines)), max(map(_letters, lines))
            if hi >= 6 and lo < hi * 0.5:
                add("주의", at, f"줄 길이 불균형({' / '.join(str(_letters(x)) for x in lines)}자): 줄마다 글자 수가 비슷하게 끊기 - \"{' / '.join(lines)[:40]}\"")

    # ---- marks on the drawing that would lie on one another (a mark is about 58 x 40 px on a drawing fitted to 640 x 590)
    pr = c.get("proof") or {}
    if pr.get("kind") == "anatomy":
        import visuals
        size = visuals._dims(os.path.join(root or ROOT, "data", "patents", str(c.get("appno")), str(pr.get("figure") or ""))) or (640, 590)
        k = min(640 / size[0], 590 / size[1])
        parts = [q for q in pr.get("parts") or [] if isinstance(q.get("x"), (int, float)) and isinstance(q.get("y"), (int, float))]
        for i, q in enumerate(parts):
            for r in parts[i + 1:]:
                if abs(q["x"] - r["x"]) * size[0] * k < 50 and abs(q["y"] - r["y"]) * size[1] * k < 36:
                    add("주의", "proof.parts", f"도면 위 부호가 겹침: {q.get('n')}({q.get('ref') or '-'})와 {r.get('n')}({r.get('ref') or '-'}) - 같은 부품 안에서 서로 떨어진 곳을 가리키게 x, y 조정")

    # ---- a medicine: what was shown on animals or cells is not yet shown on people
    if re.search(r"약학|의약|치료|예방용|항암|항염|백신", str(c.get("title") or "")):
        told = " ".join(v for at, v in list(screen) + script if "proof" in at)
        if told and not re.search(r"동물|생쥐|쥐|마우스|세포|임상|실험|시험", told):
            add("주의", "proof", "치료·의약 특허의 성과에 시험 대상이 없음: \"동물실험에서\", \"세포 실험 결과\"처럼 어디서 확인했는지 밝히기")

    # ---- true to the specification
    if not src:
        add("주의", "-", "명세서 글(data/patents/<출원번호>/fulltext.txt)이 없어 수치·표현 대조를 건너뜀")
    else:
        seen = set()
        for at, v in list(screen) + script:
            for n in numbers(v):
                if _trivial(n) or n in seen:
                    continue
                seen.add(n)
                if not _in(n, src):
                    add("확인", at, f"명세서에서 찾지 못한 수치 {n} (\"{v[:30]}\"): 명세서 값 그대로인지 확인")
    for at, v in list(screen) + script:
        t = unicodedata.normalize("NFKC", v)
        for m in CALC.finditer(t):
            claim = _norm(m.group(0)).replace("퍼센트", "%")
            if claims and (re.search(r"(?<![\d.])" + re.escape(claim), claims) or _same_change(claim, claims)):  # whole figure: '5%감소' is not in '25%감소'
                continue
            n = m.group(1).replace(",", "")
            if src:
                add("오류", at, f"명세서에 없는 계산값으로 보임: \"{m.group(0)}\" (배수·증감률은 명세서에 그 표현이 있을 때만)")
            elif not _trivial(n) or "배" in m.group(2):
                add("확인", at, f"배수·증감률 \"{m.group(0)}\": 명세서에 그 표현이 있는지 확인(계산해서 만든 값 금지)")
        for w in HYPE:
            if w in t and not any(w in x and x != w for x in HYPE if x in t and len(x) > len(w)):
                if src and _norm(w) in src:
                    continue
                add("오류" if src else "확인", at, f"과장 표현 \"{w}\" (\"{v[:30]}\"): 명세서에 그 말이 있을 때만 쓴다")

    # ---- the storyboard: each scene one message, no scene repeating another
    def dup(where, vals):
        vals = [re.sub(r"\s+", "", x or "") for x in vals]
        twice = sorted({x for x in vals if x and vals.count(x) > 1})
        if twice:
            add("주의", where, f"같은 내용이 두 번 나옴: {', '.join(twice)}")
    # ---- small text the scene shows one at a time: more words than its seconds can be read in (hyperframes: 0.375 + 0.225 s a word)
    words = lambda s: len(re.sub(r"<[^>]+>", " ", s or "").split())
    items, steps = c["proof"].get("items") or [], c["process"].get("steps") or []
    for i, x in enumerate(items):
        if words(x.get("s")) > (11 if len(items) > 2 else 17):
            add("주의", f"proof.items[{i}].s", f"{words(x['s'])}어절은 결과 {len(items)}개가 차례로 바뀌는 동안 다 읽기 어려움: {11 if len(items) > 2 else 17}어절 안으로")
    for i, x in enumerate(steps):
        if words(x.get("d")) > (room := {5: 5, 6: 4}.get(len(steps), 9)):
            add("주의", f"process.steps[{i}].d", f"{words(x['d'])}어절은 단계 {len(steps)}개가 차례로 바뀌는 동안 다 읽기 어려움: {room}어절 안으로")
    dup("chips[].k", [x.get("k") for x in c.get("chips", [])])
    dup("process.steps[].n", [x.get("n") for x in c["process"].get("steps", [])])
    dup("features.tiles[].l", [x.get("l") for x in c["features"].get("tiles", [])])
    dup("apps[].n", [x.get("n") for x in c.get("apps", [])])
    dup("proof.items[].l", [x.get("l") for x in c["proof"].get("items", [])])
    if sum(1 for a in c.get("apps", []) if a.get("claim")) > 3:
        add("오류", "apps[].claim", "청구항 용도 표시는 최대 3개")
    plain = lambda s: re.sub(r"[\s|]+", "", s or "")
    if plain(c.get("headline")) and plain(c.get("headline")) == plain(c.get("sub")):
        add("주의", "headline", "sub와 같은 문구: headline은 이 기술이 '무엇을 해내는지'를, sub는 '무엇인지'를 말하게")
    chip_vals = {plain(x.get("v", "") + x.get("u", "")) for x in c.get("chips", [])} - {""}
    tile_vals = {plain(x.get("v", "")) for x in c["features"].get("tiles", [])} - {""}
    if len(chip_vals & tile_vals) >= 3:
        add("주의", "features.tiles", "개요(chips)와 강점(tiles)이 같은 값 3개 이상: 강점은 '그래서 무엇이 좋아지나'로 다르게")
    bigs = [plain(s.get("big", "") + s.get("u", "")) for s in c["process"].get("steps", [])]
    if len(bigs) >= 3 and len(set(bigs)) == 1 and bigs[0]:
        add("주의", "process.steps[].big", "모든 단계의 핵심 값이 같음: 단계마다 그 단계의 조건을")

    # ---- the caption script
    nar = c.get("narration") or {}
    missing = [k for k in SECTIONS if not (isinstance(nar.get(k), str) and nar[k].strip())]
    if c.get("quote") and not (isinstance(nar.get("quote"), str) and nar["quote"].strip()):
        missing.append("quote")
    if c.get("versus") and not (isinstance(nar.get("versus"), str) and nar["versus"].strip()):
        missing.append("versus")
    if c.get("scene") and not (isinstance(nar.get("scene"), str) and nar["scene"].strip()):
        missing.append("scene")
    if missing:
        add("주의", "narration", f"대본 없는 장면({', '.join(missing)}): 자동 대본(품질 낮음)이 들어감 - 장면마다 한두 문장으로 직접 쓰기")
    all_sents = []
    for at, v in script:
        ss = sentences(v)
        all_sents += [(at, s) for s in ss]
        if not re.search(r"[.?!]$", v.strip()):
            add("주의", at, f"문장으로 끝나지 않음(\"…{v.strip()[-12:]}\"): 개조식이 아니라 읽는 문장으로")
        if len(ss) > 2:
            add("주의", at, f"문장 {len(ss)}개: 장면마다 한두 문장")
        if m := _SPELLED.search(v):
            add("주의", at, f"수치를 한글로 적음(\"{m[0].strip()}\"): 자막은 화면 표기 그대로 숫자로(음성은 알아서 읽음)")
        for s in ss:
            if _letters(s) > 40:
                add("주의", at, f"긴 문장({_letters(s)}자): 25자 안팎 두 문장으로 나누기 - \"{s[:24]}…\"")
            if (n := len(numbers(re.sub(r"\d+\s?(?:단계|차|번째)", "", s)))) > 3:
                add("주의", at, f"한 문장에 수치 {n}개: 하나~둘만 남기고 나머지는 화면에 맡기기 - \"{s[:24]}…\"")
            if s.count(",") + s.count("·") >= 3:
                add("주의", at, f"나열식 문장(쉼표·가운뎃점 {s.count(',') + s.count('·')}개): 순서를 잇는 말로 풀기 - \"{s[:24]}…\"")
        for n in numbers(v):
            if not _trivial(n) and n not in screen_nums and not _rounds(n, screen_nums):
                add("주의", at, f"화면에 없는 수치 {n}: 자막의 수치는 그 영상 화면에 있는 값으로")
        for sat, sv in screen:
            if _letters(sv) >= 12 and plain(sv) == plain(v):
                add("주의", at, f"화면 글자({sat})를 그대로 옮김: 같은 사실을 읽는 문장으로")
    keyed = {}
    for at, s in all_sents:
        # narration and signature.narration are two alternative scripts (S uses the second): compare within one script only
        keyed.setdefault((at.startswith("signature."), plain(s)), []).append(at)
    for _k, ats in keyed.items():
        if len(set(ats)) > 1:
            add("주의", ats[1], f"다른 장면({ats[0]})과 같은 문장")
    ends = [re.sub(r"[.?!\s]+$", "", s)[-3:] for at, s in all_sents if at.startswith("narration.")]
    if len(ends) >= 5 and len(set(ends)) == 1:
        add("주의", "narration", f"모든 문장이 \"{ends[0]}\"로 끝남: ~합니다, ~했습니다를 섞기")

    # ---- does each caption talk about what its scene shows?
    def speaks_of(key, words, what):
        line = nar.get(key)
        if not (isinstance(line, str) and line.strip()):
            return
        t = plain(line)
        keys = set()
        for w in words:
            for part in re.split(r"[\s·,/()|]+", w or ""):
                part = re.sub(r"[^가-힣A-Za-z0-9.]", "", part)
                if len(part) >= 2:
                    keys.add(part)
        if keys and not any(k in t or (len(k) >= 3 and k[:2] in t) for k in keys):
            add("주의", f"narration.{key}", f"이 장면 화면({what})의 말이 하나도 없음: 장면이 보여 주는 것을 말하게")
    pr = c["proof"]
    speaks_of("process", [s.get("n") for s in c["process"].get("steps", [])], "공정 단계 이름")
    speaks_of("proof", [x for it in pr.get("items", []) for x in (it.get("l"), it.get("big"))] + [p.get("n") for p in pr.get("parts", [])], "성과 지표·구성 부품")
    speaks_of("apps", [a.get("n") for a in c.get("apps", [])], "활용 분야")
    speaks_of("features", [x for t in c["features"].get("tiles", []) for x in (t.get("l"), t.get("v"))] + [c["features"]["big"].get("l")], "강점")
    return out


def run(paths, root=None):
    bad = 0
    for p in paths:
        try:
            c = json.load(open(p, encoding="utf-8"))
        except Exception as e:
            print(os.path.basename(p))
            print("   - JSON 오류:", e)
            bad += 1
            continue
        found = check(c, root)
        bad += any(lv == "오류" for lv, _, _ in found)
        if found:
            print(os.path.basename(p))
            for lv in ("오류", "확인", "주의"):
                for l2, at, msg in found:
                    if l2 == lv:
                        print(f"   {'-' if lv == '오류' else '~'} {lv} [{at}] {msg}")
    print(f"{len(paths) - bad}/{len(paths)} OK (오류 없음)")
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(1 if run(sys.argv[1:]) else 0)
