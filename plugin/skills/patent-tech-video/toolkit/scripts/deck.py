"""Content JSON → an HTML presentation deck for a technology-transfer briefing (기술이전 설명회 발표자료).

The same content JSON that makes the video also makes a click-through deck: cover (headline), key specs (chips), process
steps, proof (numbers and the comparison bars, or the anatomy figure with its parts), spec figures, feature cards,
applications as a network around the technology (two-bar comparisons become one 'versus' infographic), and the contact ending from branding.json. The caption script
(`narration`) becomes the speaker notes (press N in the deck). Numbers and units are copied as written in the content.

The deck itself is drawn by the html-deck skill (github.com/kimjs3176-prog/html-deck-skill): a single offline HTML file
with nine themes (classic · keynote · launch · glass · zoom · editorial · stage · tree · basic). This script writes the deck's YAML script
and, when it can find that skill, builds the HTML too.

Usage (from PROJ):
    python -I -X utf8 tools/deck.py data/content/137-1020190145266.json            # → decks/1020190145266.html
    python -I -X utf8 tools/deck.py data/content/*.json --theme editorial
    python -I -X utf8 tools/deck.py data/content/*.json --yaml-only                 # only the editable decks/*.yaml

Where the html-deck skill is looked for: $HTML_DECK_DIR, then the Claude Code plugin folders (~/.claude/plugins/...),
then a clone next to PROJ or next to this toolkit (../html-deck-skill).
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # PROJ when run as PROJ/tools/deck.py
THEMES = ("classic", "launch", "keynote", "glass", "zoom", "stage", "editorial", "tree", "basic")
DEFAULT_BRANDING = {"contact_label": "기술이전 문의", "contact": "한국농업기술진흥원", "holder_label": "특허권자",
                    "holder": "", "disclaimer": "※ 본 자료는 특허 명세서를 기반으로 작성되었으며, 실제 연구 및 사업화 내용과는 상이할 수 있습니다."}


def text(s):
    """Content text → deck text: '|' and <br /> become line breaks, other tags are dropped."""
    s = str(s or "")
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = s.replace("|", "\n")
    s = re.sub(r"<[^>]+>", "", s)
    return "\n".join(x.strip() for x in s.split("\n") if x.strip())


def one_line(s):
    return " ".join(text(s).split("\n"))


def accent_last_line(s):
    """'액화 공정 없이 완성하는\n쌀맥주' → second line in the gradient accent."""
    lines = text(s).split("\n")
    if len(lines) > 1:
        lines[-1] = f"=={lines[-1]}=="
    return "\n".join(lines)


def num(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def figures(c, n=3):
    """Spec figures worth showing (front page first). Uses the video's own picker when it is importable."""
    try:
        sys.path.insert(0, HERE)
        from visuals import pick_figures  # noqa: E402
        picked = pick_figures(c, n)
    except Exception:  # noqa: BLE001 — a deck without figures is still a deck
        picked = []
    d = os.path.join(ROOT, "data", "patents", str(c.get("appno", "")))
    return [os.path.join(d, f["file"]) for f in picked if os.path.exists(os.path.join(d, f["file"]))]


def branding(c):
    b = dict(DEFAULT_BRANDING)
    p = os.path.join(ROOT, "branding.json")
    if os.path.exists(p):
        try:
            b.update(json.load(open(p, encoding="utf-8")))
        except (OSError, ValueError):
            pass
    b.update(c.get("branding") or {})
    if "{institute}" in (b.get("holder") or ""):
        b["holder"] = b["holder"].replace("{institute}", c.get("institute", ""))
    return b


def holder_of(c, b):
    """Patent holder as the video's ending shows it: content branding → biblio.json holders (gazette) → branding.json."""
    if (c.get("branding") or {}).get("holder") is not None:
        return c["branding"]["holder"]
    p = os.path.join(ROOT, "data", "patents", str(c.get("appno", "")), "biblio.json")
    try:
        hs = json.load(open(p, encoding="utf-8")).get("holders") or []
    except (OSError, ValueError):
        hs = []
    if hs:
        return hs[0] if len(hs) == 1 else f"{hs[0]} 외 {len(hs) - 1}"
    return b.get("holder", "")


def slides_for(c):
    """The deck's slides (html-deck layouts) from one content JSON."""
    say = c.get("narration") or {}
    patno = f"등록특허 {c['regno']}" if c.get("regno") else f"출원 {c.get('appno', '')}"
    S = []
    S.append({"layout": "cover", "kicker": one_line(c.get("name")), "title": accent_last_line(c.get("headline") or c.get("title")),
              "who": [x for x in (c.get("institute"), patno) if x], "lead": one_line(c.get("sub")), "notes": say.get("hook", "")})
    chips = (c.get("chips") or [])[:4]
    if chips:
        S.append({"layout": "stats", "kicker": "핵심 사양", "title": f"{one_line(c.get('sub'))}, =={one_line(c.get('name'))}==",
                  "items": [{"value": str(x.get("v", "")), "unit": x.get("u", ""), "label": one_line(x.get("k"))} for x in chips],
                  "notes": say.get("overview", "")})
    pr = c.get("process") or {}
    steps = (pr.get("steps") or [])[:6]
    if len(steps) >= 2:
        S.append({"layout": "steps", "kicker": "작동 원리", "title": accent_last_line(pr.get("title") or "공정"),
                  "items": [{"when": f"{x.get('big', '')}{x.get('u', '')}".strip() or f"{i + 1:02d}", "title": one_line(x.get("n")),
                             "text": one_line(x.get("d"))} for i, x in enumerate(steps)],
                  "note": one_line(pr.get("note")) if pr.get("note") else None, "notes": say.get("process", "")})
    proof = c.get("proof") or {}
    src = one_line(c.get("source")) if c.get("source") else None
    if proof.get("kind") == "stats" and proof.get("items"):
        items = proof["items"][:3]
        S.append({"layout": "stats", "kicker": "성과", "title": accent_last_line(proof.get("title") or "명세서 실시예 결과"),
                  "items": [{"value": str(x.get("big", "")), "unit": x.get("u", ""), "label": one_line(x.get("l")), "desc": one_line(x.get("s"))}
                            for x in items], "note": src, "notes": say.get("proof", "")})
        # every item compares the same two things (prior art vs. this patent) → one versus infographic
        pairs = [x for x in items if len(x.get("bars") or []) == 2 and sum(1 for b in x["bars"] if b.get("hi")) == 1
                 and None not in [num(b.get("v")) for b in x["bars"]]]
        sides = {tuple(one_line(b.get("l")) for b in sorted(x["bars"], key=lambda b: bool(b.get("hi")))) for x in pairs}
        if len(pairs) >= 2 and len(sides) == 1:
            lo, hi_name = next(iter(sides))
            rows = []
            for x in pairs:
                a, b = sorted(x["bars"], key=lambda b: bool(b.get("hi")))
                rows.append({"label": one_line(x.get("l")), "left": a.get("v"), "right": b.get("v"), "unit": x.get("u", "")})
            S.append({"layout": "infographic", "type": "versus", "kicker": "성과 · 비교", "title": f"같은 조건, =={hi_name}==",
                      "left": {"name": lo}, "right": {"name": hi_name}, "rows": rows, "note": src})
            items_for_chart = []
        else:
            items_for_chart = items[:2]
        for x in items_for_chart:
            bars = x.get("bars") or []
            vals = [num(b.get("v")) for b in bars]
            if len(bars) >= 2 and None not in vals:
                hi = next((i for i, b in enumerate(bars) if b.get("hi")), None)
                S.append({"layout": "chart", "kicker": "성과 · 비교", "title": f"=={one_line(x.get('l'))}== 비교",
                          "chart": {"type": "hbar", "unit": x.get("u", ""), "labels": [one_line(b.get("l")) for b in bars],
                                    "series": [{"name": one_line(x.get("l")), "data": vals}], **({"highlight": hi} if hi is not None else {})},
                          "points": text(x.get("s")).split("\n"), "note": src})
    elif proof.get("kind") == "anatomy":
        d = os.path.join(ROOT, "data", "patents", str(c.get("appno", "")))
        f = os.path.join(d, proof.get("figure", "")) if proof.get("figure") else None
        S.append({"layout": "photos", "kicker": "구성", "title": accent_last_line(proof.get("title") or "구성"),
                  "photos": [{"src": f or "", "caption": one_line(proof.get("figcap"))}],
                  "points": [f"**{one_line(p.get('n'))}** {one_line(p.get('d'))}".strip() for p in (proof.get("parts") or [])[:5]],
                  "notes": say.get("proof", "")})
    figs = figures(c)
    if figs:
        S.append({"layout": "photos", "kicker": "명세서 도면", "title": f"{one_line(c.get('sub'))}, ==도면으로 보기==",
                  "photos": [{"src": p, "caption": f"그림 {i + 1}"} for i, p in enumerate(figs)], "notes": say.get("figures", "")})
    ft = c.get("features") or {}
    tiles = (ft.get("tiles") or [])[:6]
    if tiles:
        S.append({"layout": "cards", "kicker": "특장점", "title": accent_last_line(ft.get("title") or "강점"),
                  "cards": [{"no": one_line(t.get("l")), "title": one_line(t.get("v")), "text": one_line(t.get("s"))} for t in tiles],
                  "notes": say.get("features", "")})
    apps = (c.get("apps") or [])[:8]
    if apps:
        S.append({"layout": "network", "kicker": "활용 분야", "title": f"=={one_line(c.get('sub'))}==의 쓰임",
                  "center": one_line(c.get("name")).split(" ")[0][:8] or "기술",
                  "nodes": [one_line(a.get("n")) for a in apps],
                  "points": [f"**{one_line(a.get('n'))}** {one_line(a.get('s'))}" for a in apps[:3]], "notes": say.get("apps", "")})
    b = branding(c)
    holder = holder_of(c, b)
    S.append({"layout": "ending", "kicker": b.get("contact_label", "기술이전 문의"),
              "title": f"{one_line(c.get('sub'))}\n=={b.get('contact', '')}==",
              "lead": "\n".join(x for x in (patno, f"{b.get('holder_label', '특허권자')} {holder}" if holder else "") if x),
              "thanks": "감사합니다", "fine": b.get("disclaimer", ""), "notes": say.get("outro", "")})
    for s in S:  # drop empty keys so the YAML stays short to edit
        for k in [k for k, v in s.items() if v in (None, "", [], {})]:
            del s[k]
    return S


def deck_for(c, theme):
    return {"title": f"{one_line(c.get('sub') or c.get('title'))} — 기술 소개", "theme": theme,
            "footer": f"{one_line(c.get('name'))} · {c.get('institute', '')}".strip(" ·"), "slides": slides_for(c)}


def find_html_deck():
    cands = [os.environ.get("HTML_DECK_DIR", "")]
    home = os.path.expanduser("~")
    cands += glob.glob(os.path.join(home, ".claude", "plugins", "**", "skills", "html-deck"), recursive=True)
    cands += [os.path.join(ROOT, "..", "html-deck-skill", "plugin", "skills", "html-deck"),
              os.path.join(os.path.dirname(os.path.dirname(HERE)), "..", "html-deck-skill", "plugin", "skills", "html-deck")]
    for d in cands:
        if d and os.path.exists(os.path.join(d, "scripts", "build.py")):
            return os.path.abspath(d)
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("content", nargs="+", help="data/content/*.json")
    ap.add_argument("--theme", default="classic", choices=THEMES)
    ap.add_argument("--out", default=os.path.join(ROOT, "decks"), help="output folder (default PROJ/decks)")
    ap.add_argument("--yaml-only", action="store_true", help="write the deck scripts only")
    a = ap.parse_args(argv)
    try:
        import yaml
    except ImportError:
        sys.exit("PyYAML이 필요합니다: python -m pip install pyyaml")
    os.makedirs(a.out, exist_ok=True)
    tool = None if a.yaml_only else find_html_deck()
    if not a.yaml_only and not tool:
        print("html-deck 스킬을 찾지 못해 원고(.yaml)만 만듭니다. 설치: /plugin install html-deck --marketplace kimjs3176-prog/html-deck-skill "
              "(또는 HTML_DECK_DIR에 그 스킬 폴더 경로)")
    bad = 0
    for p in a.content:
        c = json.load(open(p, encoding="utf-8"))
        key = str(c.get("appno") or os.path.splitext(os.path.basename(p))[0])
        y = os.path.join(a.out, f"{key}.yaml")
        with open(y, "w", encoding="utf-8") as f:
            yaml.safe_dump(deck_for(c, a.theme), f, allow_unicode=True, sort_keys=False, width=200)
        if not tool:
            print(f"DECK SCRIPT {y}")
            continue
        out = os.path.join(a.out, f"{key}.html")
        r = subprocess.run([sys.executable, os.path.join(tool, "scripts", "build.py"), y, "-o", out], capture_output=True, text=True)
        if r.returncode:
            bad += 1
            print(f"DECK FAIL {key}: {(r.stderr or r.stdout).strip()}")
        else:
            print(f"DECK {out}  ({r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
