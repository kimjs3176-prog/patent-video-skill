"""Burned-in captions for the narration, plus an .srt beside the video.

narration.narrate() hands over the voiced lines it placed (start, length, text). Each line is split into caption-sized
chunks (sentences first, then at commas, then at spaces), and each chunk gets a share of its clip's length by the number
of characters it holds (spaces aside), plus a breath at sentence ends. The cues become compositions/captions.html, a layer
above every scene (and above the transitions), and narration.srt. White text in the bundled Pretendard (OFL) in a rounded dark
box that floats above the bottom edge; the scene's own background runs on below and beside it.

Usage: called by narration.py; python -I tools/captions.py <project dir> rebuilds the layer from the project's narration.srt.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import AUDIO_MARK, E  # noqa: E402

FONT = "assets/fonts/pretendard/Pretendard-SemiBold.woff2"
# Captions get room of their own at the bottom: while they are on, every scene is moved up by BAND px, or, for a template
# with a masthead at the very top (I), scaled down from the top centre so nothing of the scene is lost. The captions then
# never cover anything a scene shows. Moving up needs BAND px of empty top margin, and `hyperframes check` does not notice
# text pushed past the top edge. So new scenes put text 80 px or more from the top at 16:9 and 176 px or more at 9:16, and
# lower still when a drift scales it up (E's e6 eyebrow sits at 110 px for that). The older ef header box at 70 px still
# keeps about 13 px above its glyphs once lifted.
BAND = {"wide": 64, "tall": 136}  # px; 9:16 has room for two lines, though a cue of ~24 characters is usually one (mount)
SCALE_BAND = 70  # px for the scaled scenes (SCALE_PREFIX)
# The box stands GAP px (5% of the frame) off the bottom edge. At 16:9 its top is about 102 px up, so a scene keeps its text (a
# source line at the foot) 56 px or more from its own bottom edge: lifted by BAND it then clears the box.
GAP = {"wide": 54, "tall": 96}
SCALE_PREFIX = ("i",)  # scene files of template I: i1-front, i2-how, …


def _units(s):
    return len(re.sub(r"\s", "", s))


# A dependent noun leans on the word before it (낮출 수, 높은 것이, 낮을 때), and 수 on 있다/없다: no line break between them.
_DEP = re.compile(r"(?:수|것|거|때|데|뿐|줄|듯|채|만큼|적)(?:이|가|은|는|을|를|도|만|에|에서|으로|로|과|와|이다|입니다)?[.,!?]?")


def _bound(before, after):
    """True when a caption line must not break between these two words."""
    return (bool(_DEP.fullmatch(after) and not re.search(r"[.,!?]$", before)) or (before == "수" and after[:1] in "있없")
            or bool(re.search(r"\d$", before)) or (after.startswith("만점") and before.endswith("점")))  # 20 / g, 7점 / 만점


def chunks(text, maxlen):
    """Caption-sized pieces of one voiced line, in reading order."""
    out = []
    for sent in [x for x in re.split(r"(?<=[.!?])\s+", text.strip()) if x]:
        if _units(sent) <= maxlen:
            out.append(sent)
            continue
        parts, cur = [], ""
        for piece in re.split(r"(?<=,)\s+", sent):  # commas first: where the voice breathes
            if cur and _units(cur + " " + piece) > maxlen:
                parts.append(cur)
                cur = piece
            else:
                cur = (cur + " " + piece).strip()
        parts.append(cur)
        for p in parts:  # still too long: break at the space nearest the middle, repeatedly
            stack = [p]
            while stack:
                q = stack.pop(0)
                if _units(q) <= maxlen or " " not in q:
                    out.append(q)
                    continue
                words = q.split(" ")
                best = min(range(1, len(words)), key=lambda k: (_bound(words[k - 1], words[k]),
                                                                abs(_units(" ".join(words[:k])) - _units(q) / 2)))
                stack[:0] = [" ".join(words[:best]), " ".join(words[best:])]
    merged = []  # no orphans: a scrap of a few syllables ("추출,") joins its neighbour when the pair still fits
    for piece in out:
        if merged and (_units(piece) < 6 or _units(merged[-1]) < 6) and _units(merged[-1] + piece) <= maxlen * 1.25 \
                and merged[-1].rstrip()[-1:] not in ".!?":
            merged[-1] = merged[-1] + " " + piece
        else:
            merged.append(piece)
    return merged


def _letters(s):
    return len(re.sub(r"[^0-9A-Za-z가-힣]", "", s))


def word_times(cs, words, start, dur):
    """[(start, end)] of caption chunks cs from the recogniser's word times ([(s, e, word)] within the clip), or None.
    The chunks are placed by their share of the line's letters along the heard words' letters: a misheard word still
    takes about its length, so a chunk starts close to when its first word is said, and pauses at commas are kept."""
    ws = [(s, e, max(1, _letters(w))) for s, e, w in words or [] if e > s]
    if not ws:
        return None
    heard = sum(n for _, _, n in ws)

    def at(frac):  # clip time where frac of the heard letters have been said
        pos, done = frac * heard, 0
        for s, e, n in ws:
            if done + n >= pos:
                return s + (e - s) * max(0.0, pos - done) / n
            done += n
        return ws[-1][1]
    def snap(t):  # onto a word start near t, preferring one after a pause (a sentence or comma break the voice made)
        near = [(abs(s - t) - (0.8 if s - pe >= 0.2 else 0), s) for (s, _, _), (_, pe, _) in zip(ws[1:], ws) if abs(s - t) <= 1.5]
        return min(near)[1] if near else t
    total = sum(_letters(c) for c in cs) or 1
    marks, acc = [], 0
    for c in cs:
        marks.append(ws[0][0] if not marks else snap(at(acc / total)))
        acc += _letters(c)
    ends = marks[1:] + [min(ws[-1][1] + 0.4, dur)]  # the last chunk stays a moment after the voice ends
    out = [(start + a, start + b) for a, b in zip(marks, ends)]
    return out if all(b - a >= 0.5 for a, b in out) else None  # a flash shorter than half a second: keep the even split


def cues(lines, maxlen, words=None):
    """[(start, end, text)] for voiced lines [(start, dur, text[, clip id])]. With words ({clip id: [(s, e, word)]}, from the
    pronunciation check) each chunk follows the voice; otherwise it gets a share of the clip by its length."""
    res = []
    for line in lines:
        start, dur, text = line[:3]
        cs = chunks(text, maxlen)
        if not cs:
            continue
        timed = word_times(cs, (words or {}).get(line[3]) if len(line) > 3 else None, start, dur)
        if timed:
            res += [(round(a, 2), round(b, 2), c) for (a, b), c in zip(timed, cs)]
            continue
        w = [_units(c) + (3 if c.rstrip()[-1:] in ".!?" else 1) for c in cs]  # a breath after a sentence
        t, tot = start + 0.05, sum(w)
        span = max(0.5, dur - 0.1)
        for c, k in zip(cs, w):
            d = span * k / tot
            res.append((round(t, 2), round(t + d, 2), c))
            t += d
    return res


def srt(cs):
    def ts(x):
        h, r = divmod(x, 3600)
        m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"
    return "\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n" for i, (a, b, t) in enumerate(cs, 1))


def read_srt(path):
    out = []
    for block in open(path, encoding="utf-8").read().strip().split("\n\n"):
        ln = block.strip().splitlines()
        if len(ln) < 3:
            continue
        a, b = [sum(float(x) * f for x, f in zip(p.replace(",", ".").split(":"), (3600, 60, 1))) for p in ln[1].split(" --> ")]
        out.append((a, b, " ".join(ln[2:])))
    return out


def composition(cs, w, h, total):
    vertical = h > w
    gap = GAP["tall" if vertical else "wide"]
    size, maxw, pad = (42, 980, "5px 20px") if vertical else (34, 1700, "2px 16px")
    divs = "\n".join(f'      <div class="ncap" id="ncap-{i}"><span>{E(t)}</span></div>' for i, (a, _, t) in enumerate(cs))
    js = []
    for i, (a, b, _) in enumerate(cs):  # a cue that follows straight on is cut to, so the box does not blink between the two
        cut_in, cut_out = i > 0 and a - cs[i - 1][1] < 0.3, i + 1 < len(cs) and cs[i + 1][0] - b < 0.3
        js.append(f'    tl.set("#ncap-{i}", {{ opacity: 1 }}, {a:.2f});' if cut_in else
                  f'    tl.fromTo("#ncap-{i}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.12, ease: "none" }}, {a:.2f});')
        js.append(f'    tl.set("#ncap-{i}", {{ opacity: 0 }}, {cs[i + 1][0]:.2f});' if cut_out else
                  f'    tl.to("#ncap-{i}", {{ opacity: 0, duration: 0.12, ease: "none" }}, {max(a + 0.2, b - 0.12):.2f});')
    js = "\n".join(js)
    return f"""<template>
  <style>
    @font-face {{ font-family: "PretendardCap"; src: url("{FONT}") format("woff2"); font-weight: 600; }}
    #cap-root {{ position: absolute; inset: 0; pointer-events: none; }}
    .ncap {{ position: absolute; left: 0; right: 0; bottom: {gap}px; display: flex; justify-content: center; opacity: 0; }}
    .ncap span {{ max-width: {maxw}px; padding: {pad}; border-radius: 10px; background: rgba(11, 11, 15, 0.88);
      box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.16), 0 8px 24px rgba(0, 0, 0, 0.22);
      color: #ffffff; font-family: "PretendardCap", sans-serif; font-weight: 600; font-size: {size}px; line-height: 1.25;
      letter-spacing: -0.01em; text-align: center; word-break: keep-all; text-wrap: balance; }}
  </style>
  <div id="root" data-composition-id="cap" data-width="{w}" data-height="{h}">
    <div id="cap-root" data-layout-ignore>
{divs}
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{js}
    tl.set({{}}, {{}}, {total});
    window.__timelines["cap"] = tl;
  </script>
</template>
"""


LIFT_MARK = "<!-- captions: footer lift -->"


def lift_footers(out, on=False):
    """Remove the footer lift an earlier version injected into the scene compositions (the shift replaces it)."""
    import glob
    for p in glob.glob(os.path.join(out, "compositions", "*.html")):
        s = open(p, encoding="utf-8").read()
        s2 = re.sub(re.escape(LIFT_MARK) + r"<style>[^<]*</style>", "", s)
        if s2 != s:
            open(p, "w", encoding="utf-8").write(s2)


EXT_MARK = "<!-- captions: scene background runs on -->"


def scaled(name, news):
    """This scene keeps a masthead at the very top: template I's own scenes, and explain.py's (xs-…) in a video of I (news)."""
    return name.startswith(SCALE_PREFIX) or (news and name.startswith("xs-"))


def extend_scenes(out, band):
    """Let each scene's background run on into the room the shift opens (band 0 takes it back). The boxes grow by a transparent
    border: what is placed inside them is measured from the padding box and stays where it was, and only the background, painted
    under the border, gets longer. HyperFrames gives the root and its layer a fixed height,
    so the root is left alone and the layer's new height is stated outright. .beat is C's full-frame colour panel, .wash a
    full-frame tint or grain layer."""
    import glob
    news = os.path.exists(os.path.join(out, "compositions", "i1-front.html"))
    for p in glob.glob(os.path.join(out, "compositions", "*.html")):
        name = os.path.basename(p)
        s = open(p, encoding="utf-8").read()
        s2 = re.sub(re.escape(EXT_MARK) + r"<style>[^<]*</style>", "", s)
        if band and name not in ("tx.html", "captions.html"):
            n = 2 * band
            sides, at = (("border", f"left: -{n}px !important; top: -{n}px !important") if scaled(name, news) else ("border-bottom", f"bottom: -{n}px"))
            size = f"height: calc(100% + {n}px) !important;" if sides != "border" else f"width: calc(100% + {2 * n}px) !important; height: calc(100% + {2 * n}px) !important;"
            wash = f"inset: -{n}px" if sides == "border" else at
            css = (f'#root {{ overflow: visible; }} '
                   f'#root > [id$="-in"], #root .beat {{ {at}; {size} box-sizing: border-box; {sides}: {n}px solid transparent; background-origin: border-box; }} '
                   f'#root .wash {{ {wash} !important; }}')
            s2 = s2.replace("</style>", "</style>" + EXT_MARK + f"<style>{css}</style>", 1)
        if s2 != s:
            open(p, "w", encoding="utf-8").write(s2)


def shift_scenes(html, band, w, h):
    """Move every scene host up by `band` px (or scale it from the top centre for templates with a top masthead);
    band 0 restores them. The transition and caption layers stay where they are."""
    news = "compositions/i1-front.html" in html
    def fix(m):
        tag, src = m.group(0), m.group(1)
        tag = re.sub(r' data-cap-shift="1" style="([^"]*?); transform: [^;"]*; transform-origin: [^;"]*"', r' style="\1"', tag)
        name = os.path.basename(src)
        if not band or name in ("tx.html", "captions.html"):
            return tag
        tf = (f"scale({(h - SCALE_BAND) / h:.4f}); transform-origin: 50% 0" if scaled(name, news)
              else f"translateY(-{band}px); transform-origin: 50% 0")
        return re.sub(r' style="([^"]*)"', lambda s: f' data-cap-shift="1" style="{s.group(1)}; transform: {tf}"', tag, count=1)
    return re.sub(r'<div id="[^"]+" data-composition-id="[^"]+" data-composition-src="(compositions/[^"]+)"[^>]*>', fix, html)


def named(cue, names):
    """[(position 0..1 in the cue, item)] for the items (their label and value, spotlight's names) a caption speaks of. A label
    counts when each of its words is there by its first two syllables ("공정 단순화" in "공정은 단순해지고"), or its first
    word of three or more syllables; a value when it stands there as its own number."""
    text = re.sub(r"\s", "", cue)
    found = {}  # position -> (score, item): of two items beginning with the same word, the closer one
    for i, forms in enumerate(names):
        best = None
        for form in forms:
            words = re.findall(r"[0-9A-Za-z가-힣.,%–-]+", form)
            if not words:
                continue
            if re.fullmatch(r"[\d.,%–-]+", "".join(words)):
                m = re.search(r"(?<![\d.])" + re.escape("".join(words)) + r"(?![\d.]*\d)", text)
                hit = (1.0, m.start()) if m else None
            else:
                at = [text.find(w if len(w) < 3 else w[:2]) for w in words]
                share = sum(x >= 0 for x in at) / len(words)
                head = text.find(words[0][:3]) if len(words[0]) >= 3 else -1
                hit = ((share, min(x for x in at if x >= 0)) if share == 1 else (share, head) if head >= 0 else None)
            if hit and (best is None or hit[0] > best[0]):
                best = hit
        if best and (best[1] not in found or best[0] > found[best[1]][0]):
            found[best[1]] = (best[0], i)
    return [(p / max(1, len(text)), i) for p, (_, i) in sorted(found.items())]


def link_focus(out, html, cs):
    """In the scenes with a list to walk (visuals.spotlight), light the items the captions name, as they name them; a scene
    whose captions name none keeps its walk through all of them. Returns how many lists were linked."""
    import json
    from visuals import FOCUS, focus_js
    linked = 0
    for src, st in re.findall(r'data-composition-src="(compositions/[^"]+)" data-start="([\d.]+)"', html):
        p = os.path.join(out, src)
        if not os.path.exists(p):
            continue
        s, st = open(p, encoding="utf-8").read(), float(st)

        def fix(m):
            nonlocal linked
            f = json.loads(m.group(1))
            hits = [(a + (b - a) * pos - st, i) for a, b, t in cs if st <= a < st + f["to"] for pos, i in named(t, f["names"])]
            early = [h for h in hits if h[0] <= f["from"]]  # said before the list is up: only the last of them is still being spoken of
            hits, beats = early[-1:] + hits[len(early):], []
            for t, i in hits:  # in the order they are said, each long enough to be seen
                if not beats or beats[-1][0] != i:
                    beats.append((i, max(t, f["from"], beats[-1][1] + 0.5 if beats else 0)))
            beats = [(i, t) for i, t in beats if t + 0.5 <= f["to"]]
            if not beats:
                return m.group(0)
            linked += 1
            turns = [(i, t, beats[k + 1][1] if k + 1 < len(beats) else f["to"]) for k, (i, t) in enumerate(beats)]
            return "\n".join([f"    /* focus {m.group(1)} */"] + focus_js(f["sel"], f["on"], f["off"], turns) + ["    /* focus end */"])
        s2 = FOCUS.sub(fix, s)
        if s2 != s:
            open(p, "w", encoding="utf-8").write(s2)
    return linked


def retime(out):
    """Mount the captions again, timed to the words the pronunciation check heard (voice_words.json); the cue count, or
    None when there is nothing to retime (no captions, or no word times)."""
    import json
    cj, wj = os.path.join(out, "captions.json"), os.path.join(out, "voice_words.json")
    if not (os.path.exists(cj) and os.path.exists(wj)):
        return None
    return mount(out, json.load(open(cj, encoding="utf-8")), json.load(open(wj, encoding="utf-8")))


def mount(out, lines, words=None):
    """Write the captions layer and narration.srt for voiced lines [(start, dur, text[, clip id])]; returns the cue count."""
    ip = os.path.join(out, "index.html")
    html = open(ip, encoding="utf-8").read()
    html = re.sub(r'\n?      <div id="cap" data-composition-id="cap"[^>]*></div>', "", html)
    m = re.search(r'id="root" data-composition-id="main" data-start="0" data-duration="([\d.]+)" data-width="(\d+)" data-height="(\d+)"', html)
    if not m:
        raise RuntimeError("index.html: main composition not found")
    total, w, h = float(m.group(1)), int(m.group(2)), int(m.group(3))
    # characters per cue (spaces aside): at 9:16, 24 still fit one line (42 px Pretendard, max 960 px, about 900 px used);
    # only a merged scrap (up to 1.25x, see chunks) wraps to a second line, which the room above still takes
    cs = cues(lines, 24 if h > w else 26, words)
    open(os.path.join(out, "narration.srt"), "w", encoding="utf-8").write(srt(cs))
    cap = os.path.join(out, "compositions", "captions.html")
    lift_footers(out, on=False)  # older builds lifted footers instead; clean that up
    band = BAND["tall" if h > w else "wide"] if cs else 0
    html = shift_scenes(html, band, w, h)
    extend_scenes(out, band)
    link_focus(out, html, cs)
    if not cs:
        if os.path.exists(cap):
            os.remove(cap)
        open(ip, "w", encoding="utf-8").write(html)
        return 0
    open(cap, "w", encoding="utf-8").write(composition(cs, w, h, total))
    host = (f'      <div id="cap" data-composition-id="cap" data-composition-src="compositions/captions.html" data-start="0" '
            f'data-duration="{total}" data-track-index="4" data-track-kind="graphics" data-width="{w}" data-height="{h}" style="z-index: 60"></div>\n')
    anchor = AUDIO_MARK if AUDIO_MARK in html else '      <audio id="nar-'
    if anchor in html:
        html = html.replace(anchor, host + anchor, 1)
    else:
        html, k = re.subn(r'(\n\s*</div>\s*\n\s*<script>)', lambda mm: "\n" + host.rstrip("\n") + mm.group(1), html, count=1)
        if not k:
            raise RuntimeError("index.html: no place to mount the captions")
    open(ip, "w", encoding="utf-8").write(html)
    try:  # the captions' characters and the caption font must survive the per-video font subset
        from fontsub import subset_project
        subset_project(out)
    except ImportError:
        pass
    return len(cs)


if __name__ == "__main__":
    for d in sys.argv[1:]:
        cs = read_srt(os.path.join(d, "narration.srt"))
        print(d, mount(d, [(a, b - a, t) for a, b, t in cs]), "cues")
