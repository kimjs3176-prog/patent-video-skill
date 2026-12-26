"""The number and the title of each drawing file of a patent, read from its gazette text.

A gazette prints "도면1a" above each drawing and explains them under "도면의 간단한 설명" ("도 7은 광검출기의 확대사시도"). The files
only carry a page and an image name (fig-p13-IM51.jpg), so a page's labels are matched to its files in order; the front-page
drawing keeps its own image name on its later page, and the front page says which one it is ("대표도 - 도1a"). A page where
the counts differ (a drawing that could not be extracted) gives no names at all: no number is better than a wrong one.

Usage: python -I -X utf8 tools/figtext.py <appno> [...]   (prints file → number, title)
"""
import hashlib
import os
import re
import sys
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_NO = r"\d+[ ]?[a-z]?"
_LABEL = re.compile(rf"^[ \t]*(?:【\s*)?도\s*면?\s*({_NO})\s*】?[ \t]*$", re.M)
_FRONT = re.compile(rf"대\s*표\s*도\s*[-–:]?\s*도\s*({_NO})")
_FOOT = re.compile(r"\n\s*(?:- \d+ -\s*\n\s*)?(?:등록|공개)특허(?:공보)?\s*(?:제)?\s*10-[\d-]+[^\n]*(?:\n\s*- \d+ -)?\s*(?=\n)|\n=====PAGE=====(?=\n)")
_MARK = re.compile(r"\s*(?:\[\d{4}\]|<\d{1,4}>)")
_ITEM = re.compile(rf"(?:^\s*도\s*({_NO})\s*(?:은|는|[:.])|(?:(?<=도,)|(?<=[다도면예]\.))\s*도\s*({_NO})\s*(?:은|는|및|내지))\s*", re.M)  # one a line, or run on after "…구성도, "
_ENDS = re.compile(r"[은는을를의에한된인과와로서며고,;]$")
# what kind of picture the description says it is: a drawing of the thing itself is shown before a chart of its tests
_KINDS = ("분리사시도", "개략사시도", "분해사시도", "분해 사시도", "확대사시도", "확대 사시도", "분리 사시도", "사시도", "단면도", "평면도", "측면도", "정면도", "배면도", "저면도", "블록도", "블럭도", "제어블록도",
          "구성도", "설치상태도", "확대도", "흐름도", "공정도", "순서도", "모식도", "개략도", "계통도", "회로도", "배치도", "개념도", "그래프", "분석 결과", "측정 결과", "비교 결과", "사진", "이미지", "칼라차트", "컬러차트")
_CHART = re.compile(r"농도별|억제\s*(?:활성|율|능|효과)|저해\s*(?:활성|율|능)|생존율|시간에\s*따른|처리에\s*(?:의한|따른)|그래프|분포도|크로마토|스펙트럼|결과|분석|측정|비교|확인한|전기영동|블[롯럿]|노던|웨스턴|PCR")
_THING = re.compile(r"사시도|단면도|평면도|측면도|정면도|배면도|저면도|블[록럭]도|구성도|상태도|확대도|흐름도|공정도|순서도|모식도|개략도|계통도|회로도|배치도|개념도|구분도|차트|"
                    r"사진|모습")
_GEL = re.compile(r"발현|전기영동|PCR|노던|웨스턴|밴드|현미경|DNA\s*증폭|증폭\s*(?:효과|산물|후)|형광\s*염색")


def em(s):
    """Rough width in em: a Korean letter is 1, a Latin one about half."""
    return sum(1.0 if ord(ch) > 0x2E7F else 0.3 if ch == " " else 0.55 for ch in s)


def _unwrap(sec, whole):
    """One line of text from a printed column: a line can break inside a word, and the page does not say where."""
    lines = [ln for ln in sec.split("\n") if ln.strip()]
    out = lines[0].strip() if lines else ""
    for ln in lines[1:]:
        ln = ln.strip()
        a, b = (re.search(r"[^\s,()]*$", out) or [""])[0], (re.match(r"[^\s,().]*", ln) or [""])[0]
        if not a or not b:
            glue = " "
        elif len(a + b) > 2 and re.search(r"(?<![가-힣])" + re.escape(a + b), whole):
            glue = ""
        elif re.search(re.escape(a) + r" +" + re.escape(b), whole) or _ENDS.search(a) and len(a) > 1:
            glue = " "
        else:
            glue = ""
        out += glue + ln
    return out


_SPAN = re.compile(r"도\s*(\d+)\s*([a-z])\s*(?:-|~|∼|내지|및|,)\s*(?:도\s*)?(?:\1\s*)?([a-z])\s*[는은]\s*")


_RUN = re.compile(r"도\s*(\d+)\s*(?:-|~|∼|내지|및|,)\s*도?\s*(\d+)\s*[는은]\s*")


def descriptions(txt):
    """{"1a": "본 발명에 의한 …의 사시도"} from the 도면의 간단한 설명 section."""
    m = re.search(r"도\s*면의\s*간단한\s*설명\s*[】>]?", txt)
    if not m:
        return {}
    txt = re.sub(rf"[\[［【<〈]\s*(도\s*{_NO})\s*[\]］】>〉]", r"\1", txt[m.end():])  # [도 1]은 …
    sec = _FOOT.sub("", txt[:9000])
    sec = re.split(r"\n[^\n]{0,8}(?:도면의?\s*주요|주요\s*부분에|부호의\s*설명)|\n\s*발명을\s*실시|\n\s*발명의\s*상세|\n\s*도면\s*\n|\n\s*서\s*열\s*목", sec)[0]
    sec = _MARK.sub("", sec)
    at = [((i[1] or i[2]).replace(" ", ""), i.start(), i.end()) for i in _ITEM.finditer(sec)]
    flat = _MARK.sub("", txt)
    out = {no: _unwrap(sec[b:at[k + 1][1] if k + 1 < len(at) else len(sec)], flat)
           for k, (no, _, b) in reversed(list(enumerate(at)))}
    for m in _SPAN.finditer(sec):  # 도 2a-2d는 …, 도 3a 내지 도 3c는 …: one text for all of them
        if ord(m[3]) - ord(m[2]) > 8:
            continue
        text = next((_unwrap(sec[m.end():a], flat) for _, a, _ in at if a >= m.end()), _unwrap(sec[m.end():], flat))
        for x in range(ord(m[2]), ord(m[3]) + 1):
            out[m[1] + chr(x)] = text
    for m in _RUN.finditer(sec):  # 도 7 내지 도 9는 …: the same for whole numbers
        a, z = int(m[1]), int(m[2])
        if 0 < z - a <= 12 and (z - a == 1 or not re.search("및|,", m[0])):
            text = next((_unwrap(sec[m.end():b], flat) for _, b, _ in at if b >= m.end()), _unwrap(sec[m.end():], flat))
            out.update({str(x): text for x in range(a, z + 1)})
    return out


def _of(desc, no):
    """The text for drawing no: its own, or for a part (4a) what is said of the whole (도 4는 …로서, a)는 …)."""
    if desc.get(no) or not re.fullmatch(r"\d+[a-z]", no):
        return desc.get(no, "")
    return re.split(r"(?:으?로서|이며|이고)?\s*,?\s*[(]?a\s*[)]", desc.get(no[:-1], ""))[0].strip(" ,")


_LEAD = re.compile(r"^(?:본\s*발명(?:의\s*(?:일|한)\s*구성인|의|에\s*(?:의한|따른|있어서,?))?\s*)?(?:바람직한\s*|예시적인\s*)?(?:(?:일|한|하나의)(?:\s+|(?=실시)))?(?:실시\s*예(?:의|인|로서?\s*,|에\s*(?:의한|따른))?\s*)?(?:따른\s*)?(?:에\s*(?:따라|의해|의하여)\s*(?:실시하는|실시되는|제조된|제조되는|제작된)\s*)?(?:개략적인\s*)?(?:방법(?:에\s*의해|으로)\s*(?:제조|제작)된\s*)?")
_SHOWN = re.compile(r"\s*(?:을|를)\s*(?:개략적으로\s*|구체적으로\s*|각각\s*|발췌(?:하여)?\s*)?(?:확대\s*)?(?:보여\s*주는|보인|나타낸|나타내는|도시한|예시한|설명하기\s*위한|촬영한|찍은)\s*(?:개략적인\s*)?(개략\s*(?:분해\s*)?\S{0,3}도|사진|그래프|이미지|모식도|분해\s*사시도|분리\s*사시도|(?:제어\s*)?블[록럭]도|흐름도|순서도|공정도|구성도|(?:사용\s?)?상태도|사시\s?분해도|배선도|예시도|설명도|상\s*평면도|평단면도|측단면도|단면도|\S{0,4}\s?사시도|측면도|정면도|평면도|상면도|확대도|개략도|개념도|배치도|회로도|블록도|도면|도|것|결과)$")
_MEASURED = re.compile(r"\s*(?:을|를|에\s*대하여)\s*(?:[^을를]*\s)?(?:측정|분석|비교|조사|확인|정량화|평가|실시|관찰)\s*(?:한|하여[^을를]*한)\s*(?:결과|것)?$")


def title(desc, room=22):
    """What the drawing shows, short enough for a caption: "광검출기의 확대사시도". "" when no honest short form is left."""
    s = re.sub(r"^\s*,\s*|^\s*도\s*\d+\w?\s*(?:은|는)\s*,?\s*", "", desc)
    s = re.sub(r"^본\s*발명(?:의|에\s*(?:따른|의한))\s*(?:하나의|일|한|바람직한)\s*실시\s*예로서?\s*,\s*", "", s)  # 도 1은, 본 발명에 …; a number printed twice
    while (t := re.sub(r"\([^()]*\)", "", s)) != s:
        s = t
    if m := re.match(r"본\s*발명에\s*따른\s*(실시\s*예\s*\d+)(?:에\s*대한\s*결과|의\s*(\S+\s*과정))(?:으로|로서?)\s*,\s*", s):  # what the example shows follows
        rest = title(s[m.end():], room)
        return rest or (f"{m[1]}의 {m[2]}" if m[2] else f"{m[1]}의 결과")
    s = re.sub(r"^본\s*발명(?:이|에|에서|의\s*(?:일\s*)?실시\s*예에\s*(?:의해|의하여|따라))\s*(?:제시하는|제공하는|적용되는|사용되는|완성된|구성되는)\s*", "", s)
    s = re.sub(r"^본\s*발명이\s+", "", s)
    s = re.split(r"(?<=[가-힣])(?:이다|다)?\s*\.(?:\s|$)|(?<=[가-힣])(?:으로|로|으로서|로서)\s*,|(?:이고|이며)\s*,", s)[0]
    s = re.sub(r"(?<=\S)이다$", "", s.strip(" ,.;:·")).strip()
    s = re.sub(r"\s*(?:을|를)\s*(?:위|아래|상측|상부|하측|측면|정면|배면|전방|후방|옆)에서\s*(?:바라)?본\s*(?=\S+도$|사진$)", " ", s)
    s = re.sub(r"(?:에\s*관한|의)\s*실시\s*예$", "", s)
    s = re.sub(r"\s*(?:을|를)\s*(?:발췌(?:하여)?\s*)?확대\s*(?:하여\s*)?도시한\s*도면$", " 확대도", s)
    s = re.sub(r"\s*(?:을|를)\s*블[록럭]화\s*(?:하여\s*도시)?한\s*도면$", " 블록도", s)
    s = re.sub(r"(?<=상태)의\s*도면$", "", s)
    s = re.sub(r"^.*에\s*있어서\s*,\s*", "", s)
    s = _LEAD.sub("", s, count=1).strip()
    s = re.sub(r"(?:을|를)\s*(?:도시한|나타낸|보인|나타내는|보여\s*주는)\s+(?=(?:사진|그래프)\s*(?:및|과|와)\s)", " ", s)
    s = re.sub(r"\s*(?:을|를)\s*(?:개략적으로\s*)?(?:도시(?:하고\s*있|한)|나타내고\s*있|나타낸|보여\s*주고\s*있|보여\s*준)$", "", s)
    # 제어부를 설명하기 위해 나타낸 블럭 구성도 → 제어부의 블럭 구성도 (the invention itself, named by _LEAD: the kind alone)
    s = re.sub(r"(?:을|를)?\s*(?:개략적으로\s*)?(?:(?:설명|이해)하|보여\s*주)기\s*위(?:해서?|하여|한)\s*(?:개략적으로\s*)?(?:나타낸|도시한|보여\s*주는|보인)?\s*(?=\S)(?!도면)", "의 ", s) if not s.startswith("설명") else \
        re.sub(r"^설명하기\s*위(?:해서?|하여|한)\s*(?:개략적으로\s*)?(?:나타낸|도시한|보여\s*주는|보인)?\s*", "", s)
    s = re.sub(r"^(?:을|를)?\s*의\s+", "", s)
    # 토마토의 초장을 측정하여 나타낸 그래프 → 토마토의 초장 그래프
    s = re.sub(r"(을|를)\s*(?:각각\s*)?(?:측정|분석|비교|조사|확인|정량|평가|관찰)\s*(?:하여|해서|하고|한\s*후)\s*(?=(?:나타낸|나타내는|보여\s*주는|도시한)\s)", r"\1 ", s)
    kind = next((k for k in sorted(_KINDS, key=len, reverse=True) if s.endswith(k)), "")
    m = _SHOWN.search(s)
    if m:
        s = s[:m.start()].strip()
        tail = m.group(1) if m.group(1) not in ("도면", "도", "것", "결과", "이미지") else ""
        s = re.sub(r"\s*결과$", "", s)
        s = _MEASURED.sub("", s).strip()
        s = f"{s} {tail}" if tail and not s.endswith(tail) else s
    else:
        s = _MEASURED.sub("", s).strip()
    s = re.sub(r"의\s+개략적인\s+", " ", s)
    s = re.sub(r"\s*(?:을|를)\s*도식화한\s*것$|\s*(?:에\s*)?있는\s*것(?=\s\S+$)", "", s)
    s = re.sub(r"(?<=는)\s것(?=\s\S+$)", " 모습", s)
    s = re.sub(r"의\s+(?:일\s*)?실시\s*예(?=\s\S+$)", "", s)
    s = re.sub(r"(?:의)?\s+(?:(?:또\s*)?다른\s*)?(?:일\s*)?(?:실시\s*)?예$|(?:의)?\s+(?:전체적인\s+)?구조(?=\s\S+도$)", "", s)
    s = re.sub(r"^상기\s*|^도\s*\d+\w?\s*(?:에서의?|에\s*도시된|의)\s*", "", re.sub(r"\s+", " ", s)).strip(" ,")
    whole = s
    old = re.search(r"(?:기존|종래)(?=의?\s)", desc)
    if old and em(s) > room:
        room -= 2.3
    if s and em(s) > room and (m := re.search(r"(\S*(?:량|비율|온도|시간|농도|기간|일수|품종|조건))에\s*따른\s.*?((?:(?:\S+\s[A-Z0-9]|[가-힣]\S+)\s(?=(?:함량|농도|활성|발현량)(?:\s|$)))?\S+(?:\s(?:사진|그래프))?)$", s)):
        head = [*s[:m.start()].split(" ")[-2:-1], f"{m[1]}별"]  # 유지 첨가량에 따른 콩 소시지의 외관: one of three that differ only in 유지
        bare = re.sub(r"^(?:\S+\s[A-Z0-9]|\S+)\s(?=함량|농도|활성|발현량)", "", m[2])  # 함량 alone where 질소 함량 is too long
        s = next((x for x in (" ".join([*head, w]) for w in (m[2], bare)) if em(x) <= room), s)
    if s and em(s) > room:  # keep what is shown, drop the clause that tells how it came about
        cut = [x.end() for x in re.finditer(r"(?<=[가-힣])[된한는]\s|에 따른\s", s)]
        short = [_LEAD.sub("", s[c:].strip(), count=1) for c in cut]
        s = next((x for x in short if em(x) <= room and len(x) >= 4 and not re.match("상태|모습|형태", x)), "")
        if not s and kind:  # the last words before the kind of drawing: 당도 선별장치의 사시도
            words = whole.split(" ")
            s = next((" ".join(words[k:]) for k in range(1, len(words) - 1) if em(" ".join(words[k:])) <= room
                      and not re.match(r"상태|모습|형태|생략|도시|발췌|확대|이용|위한|대한|따른|(?:및|중)$|각각|것|후$|때$|내의$|\S+(?:하여|하고)$", words[k])), "")
    if not s or re.search(r"^것[을이은]\s|[;:#()]|[을를]\s+\S+$|대해서|[됨함]$", s) or re.search(r"(?:을|를|은|는|이|가|에|의|과|와|한|된|하는|인)$", s) and s != kind:
        s = kind
    if s and old and old[0] not in s:  # the older way must not pass for the invention
        return f"{old[0]} {s}"
    return s if em(s) <= room else ""


def diagram(desc):
    """A drawing of steps or signals (a block diagram, a flow chart): true to the invention, but no picture of it."""
    return bool(re.search(r"블[록럭]도|흐름도|순서도|공정도|회로도|계통도|플로우|플로 ?차트", desc or ""))


def rank(desc):
    """3 a drawing or a photo of the thing itself, 2 not said or the older way, 1 a chart or a gel of its tests."""
    if not desc or re.search(r"종래|기존|비교예|(?<![가-힣])대조군(?:으로|의|을|이다|\s*사진)(?!.*(?:실험군|처리군|처리구))", desc) and not re.search(r"대비하여\s*본\s*발명", desc):
        return 2
    if _THING.search(desc):  # a vector map printed above its gel says more than a gel alone
        return 2 if _GEL.search(desc) else 3
    return 1 if _CHART.search(desc) else 2


def names(appno, root=None):
    """{file: {"no": "1a", "desc": "…", "rank": 1-3}} for the drawing files whose number is certain."""
    d = os.path.join(root or ROOT, "data", "patents", appno)
    p = os.path.join(d, "fulltext.txt")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8", errors="replace") as fh:
        txt = fh.read()
    pages, desc = txt.split("=====PAGE====="), descriptions(txt)
    files = {}
    for f in os.listdir(d):
        if m := re.match(r"fig-p(\d+)-\D*(\d+)?.*\.(?:jpg|png)$", f):
            files.setdefault(int(m[1]), []).append((int(m[2] or 0), f))
    front = _FRONT.search(pages[0])
    front = front.group(1).replace(" ", "") if front else None

    def digest(f):
        with open(os.path.join(d, f), "rb") as fh:
            return hashlib.md5(fh.read()).hexdigest()
    first = {digest(f) for _, f in files.get(1, [])}
    out = {}
    # the sheets count 1, 2, 3 … 10 where the text says 1, 2, 3a, 3b … 8: the same drawings, in the same order
    printed = [x.replace(" ", "") for page in pages[1:] for x in _LABEL.findall(page)]
    told = sorted(desc, key=lambda x: (int(re.match(r"\d+", x)[0]), x))
    told = [x for x in told if x.isdigit() is False or x + "a" not in desc]
    alias = dict(zip(printed, told)) if len(printed) == len(told) and printed == [str(k + 1) for k in range(len(told))] and printed != told else {}
    for n, page in enumerate(pages, 1):
        nos = [x.replace(" ", "") for x in _LABEL.findall(page)]
        fs = [f for _, f in sorted(files.get(n, []))]
        if n == 1 or not nos or len(nos) != len(fs) or len(set(nos)) != len(nos):
            continue
        rep = [f for f in fs if digest(f) in first]
        if rep and len(fs) > 1:  # its image name is from the front page and says nothing about its place here
            if len(rep) > 1 or front not in nos:
                continue
            fs.remove(rep[0])
            fs.insert(nos.index(front), rep[0])
        for no, f in zip(nos, fs):
            no = alias.get(no, no)
            out[f] = {"no": no, "desc": _of(desc, no), "rank": rank(_of(desc, no))}
    for _, f in files.get(1, []):  # the front page's copy of a drawing
        same = next((v for g, v in out.items() if digest(g) == digest(f)), None)
        if same:
            out[f] = same
        elif front and re.search(r"IM\d", f):  # newer gazettes print it in another format: the front page names its number
            v = next((v for v in out.values() if v["no"] == front), None)
            if v:
                out[f] = v
    return out


def caption(fig, i, room=22):
    """(bold, rest) of a drawing's caption: ("도 7", "광검출기의 확대사시도"), or its place in the specification."""
    if not fig.get("no"):
        return f"도면 {i + 1}", f"명세서 {fig['page']}쪽"
    return f"도 {fig['no']}", title(fig.get("desc") or "", room) or f"명세서 {fig['page']}쪽"


def fig_cap(fig, i, width, size, sep=" "):
    """The caption as HTML for a line `width` px wide set in `size` px type."""
    b, t = caption(fig, i, max(3, width / size - em(caption(fig, i)[0]) - em(sep)))
    return f"<b>{escape(b)}</b>{sep}{escape(t)}"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not sys.argv[1:]:
        sys.exit(__doc__)
    for a in sys.argv[1:]:
        for f, v in sorted(names(a).items(), key=lambda x: int(re.search(r"\d+", x[0])[0])):
            print(a, f, "도", v["no"], v["rank"], title(v["desc"]) or "-")
