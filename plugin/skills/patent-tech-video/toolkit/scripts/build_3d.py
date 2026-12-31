"""Templates L, M and N — real 3D, 16:9, 60 s: a model drawn with three.js inside the page (assets/vendor/s3d.js) carries the
opening, the process and the ending; the summary, proof, figures, strengths and uses are D's scenes in each template's colours.

L exploded view  the technology as a machine of parts: it comes apart, each part is named, it goes back together.
                 A patent whose proof is a drawing with parts (anatomy) gets those parts, where the drawing has them
M cutaway        a vessel cut open, one chamber per step; what is processed flows through them and changes colour
N diorama        the place as a miniature (greenhouse, field, orchard, barn, plant, lab, depot); the steps are stops on it

The models are concept models (a kit of parts, chambers and props chosen by the words of the content), not the shapes of
the patent's drawings, and every scene that shows one says so. Sources of the baked data: toolkit/3d-src.

Usage: python -I tools/build_3d.py L|M|N data/content/<order>-<appno>.json [...]
"""
import colorsys
import hashlib
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_def  # noqa: E402
from build import beat_mark, step_mark, reading_starts, contact, contact_label, disclaimer, even_wrap, holder_line, E, fit, fit_lines, line_count, wrap_fit, ROOT  # noqa: E402
from build_def import d2, d4, df, d5, d6, d_css, head_lines, plain, scene, up  # noqa: E402
from visuals import add_transitions, clean_steps  # noqa: E402

VENDOR = {"three.iife.min.js": "6893bc0cf9e1ad3ecfc6daf9194c5edd7d65fd28d492dae85f03d55b973277be"}  # three.js 0.188.0, one file (see 3d-src/README.md)
DATA = {"M": ["flow.js"], "N": ["props.js"]}  # what a template's scenes read besides three.js and s3d.js
NOTE = "3D 개념 모형 · 실제 형상은 명세서 도면 참조"
BOX = [800, 96, 1890, 930]  # where a label may stand: right of the text, above the captions
SHIFT = 330  # the model's centre, px right of the frame's

# a part of the kit (s3d.js KIT) by the words of a step or of a drawing's part; the first that matches
KINDS = [(k, re.compile(rx)) for k, rx in (
    ("wheel", r"바퀴|휠|캐스터|롤러"), ("blade", r"커팅날|칼날|절단날|쟁기|보습|삽날|굴취|채굴"), ("cutter", r"절단|커터|재단|슬라이스|세절|절삭|톱"),
    ("conveyor", r"이송|컨베이어|반송|벨트|운반|공급|투입|배출"), ("brush", r"브러[쉬시]|솔|쓸어"), ("motor", r"모터|구동|엔진|펌프|동력|감속기"),
    ("fan", r"송풍|팬(?![가-힣])|환기|통풍|블로워|배기|흡기"), ("nozzle", r"분사|살포|노즐|분무|스프레이|관수|급수|세척|세정|도포|코팅"),
    ("sensor", r"센서|감지|측정|검출|카메라|촬영|영상|인식|모니터링|계측|판별|진단"), ("screen", r"제어|컨트롤|프로그램|데이터|분석|연산|서버|단말|표시|알고리즘|학습|예측"),
    ("oven", r"가열|건조|열풍|살균|멸균|굽|볶|로스팅|증숙|찌|데치|열처리|증자|가온|히터"), ("chiller", r"냉각|냉동|냉장|저온|동결|예냉|급랭|숙성"),
    ("mixer", r"혼합|교반|배합|반죽|믹서|균질|유화|용해|희석|접종"), ("drum", r"분쇄|파쇄|제분|도정|탈곡|회전통|드럼|원심|선별|정선|탈피|박피|마쇄"),
    ("press", r"압착|착즙|성형|압축|프레스|타정|압출|펠릿|제환"), ("hopper", r"호퍼|투입구|계량|정량|충전|충진"),
    ("tank", r"탱크|수조|발효|배양|침지|추출|농축|저장조|반응|숙성조|용기|저수|담금|증류|여과|정제|침출"), ("flask", r"시약|플라스크|프라이머|증폭|PCR|유전자|DNA|RNA|균주|항체|키트|시료|전기영동"),
    ("jar", r"병입|포장|밀봉|캔|병(?![가-힣])|파우치|제품|출하|소분"), ("bag", r"포대|자루|수집|수거|담[는기]|집하"), ("pile", r"원료|분말|가루|퇴비|비료|사료|토양|상토|배지|톱밥|왕겨"),
    ("plant", r"재배|정식|파종|육묘|생육|작물|식물|모종|종자|발아|접목|수확"), ("tray", r"트레이|판(?![가-힣])|선반|베드|작업대|발판|받침"), ("cover", r"커버|덮개|필름|피복|하우스|차광|보온"),
    ("pipe", r"배관|튜브|관(?![가-힣])|호스|밸브|덕트"), ("frame", r"프레임|본체|지지|골조|거치|견인|연결|하우징|케이스"))]
# what fills a chamber of the cutaway (s3d.js ZONE)
ZONES = [(k, re.compile(rx)) for k, rx in (
    ("carbon", r"활성탄|숯|탄화|흡착|바이오차"), ("fan", r"흡입|흡기|송풍|배출|배기|환기|통풍|팬(?![가-힣])|분사|분무|살포|에어"), ("tube", r"튜브|배관|덕트|호스|관(?![가-힣])|이송|순환|이동"), ("filter", r"여과|필터|거름|집진|포집|포획|선별|분리|체(?![가-힣])|정제|정선|탈수|원심|압착|착즙"),
    ("heat", r"가열|건조|열풍|살균|멸균|굽|볶|로스팅|증숙|찌|데치|열처리|증자|가온|농축|증류"), ("cool", r"냉각|냉동|냉장|저온|동결|예냉|급랭"),
    ("light", r"조사|자외선|UV|LED|광(?![가-힣])|플라즈마|레이저|전자선|촬영|영상|센서|감지|측정|검출|판독"), ("plant", r"재배|정식|파종|육묘|생육|식물|모종|발아|접목"),
    ("mix", r"혼합|교반|배합|반죽|분쇄|파쇄|균질|유화|제분|마쇄|접종"), ("liquid", r"침지|발효|추출|세척|세정|용해|희석|배양|숙성|수용액|침출|담금|액상|물(?![가-힣])|급수|관수"),
    ("grain", r"토양|상토|배지|퇴비|비료|사료|원료|분말|가루|곡물|톱밥|충전|충진|흙"))]
# the place of the diorama (s3d.js SITES), by the words of the title, the tagline and the headline
SITES = [(k, re.compile(rx)) for k, rx in (
    ("greenhouse", r"온실|비닐하우스|하우스|식물공장|스마트팜|수경|양액|육묘|실내정원|화분|버섯"),
    ("barn", r"축사|돈사|계사|우사|가축|한우|젖소|돼지|닭|사료|분뇨|착유|양돈|양계|축산|반추"),
    ("lab", r"유전자|프라이머|마커|PCR|DNA|RNA|진단|검출|판별|균주|미생물|항체|품종|육종|배양|키트|분석"),
    ("orchard", r"과수|과원|과실|사과|복숭아|포도|감귤|단감|자두|배나무|매실|블루베리"),
    ("field", r"밭|논(?![가-힣])|벼|파종|이앙|수확기|트랙터|경운|노지|해충|곤충|트랩|감자|고구마|양파|마늘|콩(?![가-힣])|밀(?![가-힣])|보리|토양|비료|퇴비|농약|방제|잡초|작물"),
    ("depot", r"저장|보관|유통|물류|포장|선별|선과|신선도|집하|출하"))]
WINTER = re.compile(r"눈(?![가-힣])|제설|적설|겨울|동해|결빙|한파|서리")


def kind_of(text, table, default):
    return next((k for k, rx in table if rx.search(text)), default)


def site_of(c):
    return kind_of(f'{c.get("title", "")} {c.get("sub", "")} {c.get("headline", "")}', SITES, "plant")


def anatomy(c):
    """The parts of the proof's drawing, when there are enough of them to stand as a machine."""
    pr = c.get("proof") or {}
    parts = [p for p in pr.get("parts") or [] if isinstance(p, dict) and isinstance(p.get("x"), (int, float)) and isinstance(p.get("y"), (int, float))]
    return parts[:6] if pr.get("kind") == "anatomy" and len(parts) >= 3 else []


def units(c, parts=None):
    """L's model: the drawing's parts where the drawing has them, else the steps of the process in a line."""
    if parts is None:
        parts = anatomy(c)
    if parts:
        return "figure", [{"k": kind_of(f'{p["n"]} {p.get("d", "")}', KINDS, "box"), "x": round(float(p["x"]), 3), "y": round(float(p["y"]), 3)} for p in parts]
    return "line", [{"k": kind_of(f'{s["n"]} {s.get("d", "")}', KINDS, "box")} for s in c["process"]["steps"][:6]]


def zones(c):
    return [{"k": kind_of(f'{s["n"]} {s.get("d", "")}', ZONES, "open")} for s in c["process"]["steps"][:6]]


def _grey(hexc):
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    r, g, b = colorsys.hls_to_rgb(h, l, s * 0.3)
    return "#%02x%02x%02x" % tuple(round(v * 255) for v in (r, g, b))


# L is D in graphite (E's navy with most of its blue taken out), N in E's navy, M in D's own green
build_def.THEMES.update({"L": {k: (_grey(v) if v.startswith("#") else v) for k, v in build_def.NAVY.items()}, "N": build_def.NAVY})


def css3(pal):
    a1 = pal[0]
    return d_css(pal) + f"""
    .gl {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }}
    .ov {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; overflow: visible; }}
    .lb {{ position: absolute; left: 0; top: 0; display: flex; align-items: center; gap: 12px; padding: 9px 20px 9px 9px; border-radius: 999px; font-size: 30px; font-weight: 700; letter-spacing: -0.02em; white-space: nowrap; opacity: 0; background: rgba(12, 16, 24, 0.9); color: #fff; box-shadow: 0 0 0 2px {a1} inset; }}
    .lb i {{ font-style: normal; min-width: 50px; height: 50px; padding: 0 12px; box-sizing: border-box; border-radius: 25px; display: flex; align-items: center; justify-content: center; font-size: 28px; font-weight: 800; background: {a1}; color: #10141c; }}
    .ld {{ stroke: {a1}; stroke-width: 3; opacity: 0; }}
    .dt {{ fill: {a1}; opacity: 0; }}
    .nt {{ position: absolute; left: 110px; bottom: 96px; font-size: 28px; font-weight: 500; color: #8fa093; white-space: nowrap; }}
    .chip {{ font-size: 28px; font-weight: 600; padding: 14px 26px; border-radius: 30px; background: rgba(255, 255, 255, 0.08); border: 1px solid rgba(255, 255, 255, 0.16); color: #e9f0ea; white-space: nowrap; }}
    .gname {{ color: {a1}; font-family: Outfit, Pretendard; font-weight: 800; letter-spacing: 0.02em; }}"""


def canvas(p):
    return (f'<canvas class="gl" id="{p}-gl" width="1920" height="1080" data-layout-ignore></canvas>'
            f'<svg class="ov" id="{p}-ov" viewBox="0 0 1920 1080" data-layout-ignore></svg>')


def call(tpl, p, c, pal, d, mode, T=None, parts=None):
    """The JS that puts the template's model on the page (#p-gl) and ties it to the scene's timeline."""
    o = {"mode": mode, "dur": round(d, 2), "dark": True, "accent": pal[0], "shift": SHIFT, "rise": 10 if mode == "steps" else 30, "box": BOX, "T": T or []}
    if tpl == "L":
        o["layout"], o["units"] = units(c, parts)
        fn = "exploded"
    elif tpl == "M":
        o.update(zones=zones(c), raw="#aab4c2", clean=pal[0])
        fn = "cutaway"
    else:
        o.update(setting=site_of(c), winter=bool(WINTER.search(c.get("title", ""))), n=len(c["process"]["steps"][:6]))
        fn = "diorama"
    # a page that cannot draw the model (no WebGL, a script that did not load) keeps the scene's text and timeline
    return (f'    try {{ S3D.{fn}(tl, "{p}", {json.dumps(o, ensure_ascii=False)}); }} '
            f'catch (e) {{ console.error("S3D: the 3D model of {p} is left out", e); }}')


def label(p, i, tag, name, width=330):
    px = max(28, fit(name, 30, width))
    return f'<div class="lb" id="{p}-lb{i}" style="font-size: {px}px" data-layout-ignore><i>{E(tag)}</i>{E(name)}</div>'


def hook(tpl):
    def make(c, pal, d):
        p = tpl.lower() + "1"
        ts = max(58, wrap_fit(c["sub"], 96, 660, 2))
        hs = max(30, min(38, fit_lines(plain(c["headline"]), 38, 660)))
        body = canvas(p) + f"""
      <div style="position: absolute; left: 110px; top: 0; width: 680px; height: 980px; display: flex; flex-direction: column; justify-content: center; align-items: flex-start">
        <div class="eye" id="{p}-e">{E(c["institute"])}</div>
        <div class="h" id="{p}-t" style="margin-top: 26px; font-size: {ts}px; color: #fff">{even_wrap(c["sub"], ts, 660)}</div>
        <div class="sub" id="{p}-b" style="margin-top: 28px; font-size: {hs}px">{plain(c["headline"])}</div>
        <div id="{p}-chips" style="display: flex; flex-wrap: wrap; gap: 16px; margin-top: 40px">
          <span class="chip">{E(c.get("patlabel", "등록특허"))} {E(c["regno"])}</span><span class="chip gname">{plain(c["name"])}</span></div>
      </div>
      <div class="nt" id="{p}-n">{NOTE}</div>"""
        js = [f'    tl.fromTo("#{p}-t", {{ opacity: 0.35, y: 20 }}, {{ opacity: 1, y: 0, duration: 1.2, ease: "expo.out" }}, 0.1);', up(f"#{p}-e", 0.3), up(f"#{p}-b", 1.4),
              up(f"#{p}-chips .chip", 2.0, 0.15), f'    tl.fromTo("#{p}-n", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.8, ease: "power2.out" }}, 2.4);', call(tpl, p, c, pal, d, "hero")]
        return scene(p, 1920, 1080, css3(pal), body, "\n".join(js), "dark", enter=False)
    return make


CARD = """
    .st { position: absolute; left: 110px; top: 470px; width: 660px; }
    .st > * { opacity: 0; }
    .st .k { font-family: Outfit, Pretendard; font-size: 30px; font-weight: 800; letter-spacing: 0.04em; }
    .st .n { margin-top: 12px; font-weight: 800; letter-spacing: -0.03em; line-height: 1.16; color: #fff; }
    .st .d { margin-top: 16px; font-size: 34px; font-weight: 500; line-height: 1.42; letter-spacing: -0.02em; color: #a9b8ad; }
    .st .v { margin-top: 18px; font-family: Outfit, Pretendard; font-size: 64px; font-weight: 800; white-space: nowrap; }
    .st .v small { font-size: 32px; margin-left: 6px; letter-spacing: 0; }
    .dots { position: absolute; left: 110px; top: 410px; display: flex; gap: 12px; }
    .dots i { width: 44px; height: 8px; border-radius: 4px; background: rgba(255, 255, 255, 0.18); }"""


def walk(tpl, p, c, pal, d, eye, title, items, tags, kind="steps", parts=None):
    """A scene that goes through items one at a time: the model at the right with a pinned label per item, and at the left the
    title and the item in hand (its tag, name, description and stated value)."""
    a1 = pal[0]
    n = len(items)
    T = reading_starts(2.3, d - 2.3 - 0.9, items)
    hpx, hhtml = head_lines(title, 68, 660, 2)
    cards = ""
    for i, it in enumerate(items):
        npx = max(40, wrap_fit(it["n"], 60, 640, 2, 40))
        big = f'<div class="v" style="color: {a1}">{E(it["big"])}<small>{E(it.get("u", ""))}</small></div>' if it.get("big") else ""
        dd = it.get("d", "")
        dpx = 34 if line_count(dd, 34, 640) <= 3 else 30
        cards += (f'<div class="st" id="{p}-l{i}"><div class="k" style="color: {a1}">{E(tags[i])}</div><div class="n" style="font-size: {npx}px">{even_wrap(it["n"], npx, 640)}</div>'
                  f'<div class="d" style="font-size: {dpx}px">{E(dd)}</div>{big}</div>')
    short = [str(i + 1) for i in range(n)] if kind == "steps" else [str(it.get("ref") or i + 1) for i, it in enumerate(items)]
    body = canvas(p) + f"""
      <div style="position: absolute; left: 110px; top: 120px; width: 680px">
        <div class="eye" id="{p}-e">{E(eye)}</div>
        <div class="h" id="{p}-t" style="margin-top: 18px; font-size: {hpx}px; color: #fff">{hhtml}</div>
      </div>
      <div class="dots" id="{p}-dots">{"<i></i>" * n}</div>{cards}
      <div class="nt" id="{p}-n">{NOTE}</div>
      {"".join(label(p, i, short[i], it["n"]) for i, it in enumerate(items))}"""
    js = [up(f"#{p}-e", 0.3), up(f"#{p}-t", 0.45), up(f"#{p}-dots", 1.2, 0, 0.6, 16), f'    tl.fromTo("#{p}-n", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.8, ease: "power2.out" }}, 1.6);']
    for i, t in enumerate(T):
        if i:
            js.append(f'    tl.to("#{p}-l{i - 1} > *", {{ opacity: 0, y: -30, duration: 0.3, ease: "power2.in", stagger: 0.03 }}, {t - 0.42:.2f});')
        js.append(f'    tl.fromTo("#{p}-l{i} > *", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "expo.out", stagger: 0.07 }}, {t:.2f});')
        js.append(f'    tl.to("#{p}-dots i:nth-child({i + 1})", {{ backgroundColor: "{a1}", duration: 0.3, ease: "power2.out" }}, {t:.2f});')
    js.append(call(tpl, p, c, pal, d, "steps", T, parts))
    html = scene(p, 1920, 1080, css3(pal) + CARD, body, "\n".join(js), "dark")
    return step_mark(html, T) if kind == "steps" else html.replace("  <script>", f"  {beat_mark(T)}\n  <script>", 1)


def process(tpl):
    def make(c, pal, d):
        steps = c["process"]["steps"][:6]
        return walk(tpl, tpl.lower() + "3", c, pal, d, "기술 핵심", c["process"]["title"], steps, [f"STEP {i + 1} / {len(steps)}" for i in range(len(steps))])
    return make


def parts_scene(c, pal, d):
    """L's proof for a drawing with parts: the machine of the opening comes apart and each part is named in turn."""
    parts = anatomy(c)
    pr = c["proof"]
    tags = [f'부호 {pt["ref"]}' if pt.get("ref") not in (None, "") else f"구성 {i + 1}" for i, pt in enumerate(parts)]
    return walk("L", "l4", c, pal, d, pr.get("eyebrow") or "구성", pr.get("title") or "주요 |구성", parts, tags, "parts", parts)


def steps_model(c, pal, d):
    """L's process when the opening's machine is the drawing's parts: the same walk, over the steps in a line."""
    steps = c["process"]["steps"][:6]
    html = walk("L", "l3", c, pal, d, "기술 핵심", c["process"]["title"], steps, [f"STEP {i + 1} / {len(steps)}" for i in range(len(steps))], parts=[])
    return html


def end(tpl):
    def make(c, pal, d):
        p = tpl.lower() + "7"
        chips = [(contact_label(c), contact(c)), (c.get("patlabel", "등록특허"), c["regno"])]
        ch = "".join(f'<div class="pc" id="{p}-c{i}"><span>{E(k)}</span><b style="font-size: {max(30, fit(v, 40, 520))}px">{E(v)}</b></div>' for i, (k, v) in enumerate(chips))
        hl = holder_line(c)
        hold = f'<div id="{p}-m" style="margin-top: 30px; font-size: 30px; font-weight: 600; color: #cfd8d1">{E(hl)}</div>' if hl else ""
        ns = max(52, fit(c["name"].replace("|", ""), 92, 660))
        ss = max(30, wrap_fit(c["sub"], 40, 660, 2, 30))
        body = canvas(p) + f"""
      <div style="position: absolute; left: 110px; top: 0; width: 680px; height: 960px; display: flex; flex-direction: column; justify-content: center; align-items: flex-start">
        <div class="eye" id="{p}-e">{E(c["institute"])}</div>
        <div class="h" id="{p}-t" style="margin-top: 20px; font-size: {ns}px; color: #fff"><span class="gr" style="font-family: Outfit, Pretendard; font-weight: 800">{plain(c["name"])}</span></div>
        <div class="sub" id="{p}-s" style="margin-top: 16px; font-size: {ss}px">{E(c["sub"])}</div>
        <div id="{p}-chips" style="display: flex; flex-direction: column; gap: 16px; margin-top: 40px">{ch}</div>{hold}
        <div id="{p}-f" style="margin-top: 30px; font-size: 28px; line-height: 1.4; color: #9fb0a3">{E(disclaimer(c))}</div></div>
      <div class="nt" id="{p}-n" style="left: auto; right: 90px; bottom: 56px">{NOTE}</div>"""
        css = css3(pal) + """
    .pc { padding: 20px 30px; border-radius: 24px; background: rgba(255, 255, 255, 0.08); border: 1px solid rgba(255, 255, 255, 0.16); color: #fff; width: 600px; box-sizing: border-box; }
    .pc span { display: block; font-size: 28px; color: #b7c7ba; }
    .pc b { display: block; font-weight: 800; letter-spacing: -0.03em; margin-top: 4px; white-space: nowrap; }"""
        js = [up(f"#{p}-e", 0.3), build_def.blurin(f"#{p}-t", 0.5, 1.2), up(f"#{p}-s", 1.1), up(f"#{p} .pc", 1.5, 0.2, 0.8, 30)] + ([up(f"#{p}-m", 2.1)] if hl else []) + [up(f"#{p}-f", 2.4), f'    tl.fromTo("#{p}-n", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.8, ease: "power2.out" }}, 2.4);', call(tpl, p, c, pal, d, "end")]
        return scene(p, 1920, 1080, css, body, "\n".join(js), "dark")
    return make


def slots(p, proof=("d4", "d4-results")):
    return [(f"{p}1", f"{p}1-hook", 0.0, 6.5), ("d2", "d2-split", 6.0, 7.0), (f"{p}3", f"{p}3-process", 12.5, 9.5), (*proof, 21.5, 12.5),
            ("df", "df-figures", 33.5, 7.0), ("d5", "d5-tiles", 40.0, 7.0), ("d6", "d6-uses", 46.5, 7.0), (f"{p}7", f"{p}7-end", 53.0, 7.0)]


def plan(tpl):
    p = tpl.lower()
    return (1920, 1080, 60.0, slots(p), {f"{p}1-hook": hook(tpl), "d2-split": d2, f"{p}3-process": process(tpl), "d4-results": d4, "df-figures": df,
                                         "d5-tiles": d5, "d6-uses": d6, f"{p}7-end": end(tpl)}, build_def.TEMPLATES["D"][5])


def plan_l(c):
    """L for a patent whose proof is a drawing with parts: the exploded machine stands in the proof's place, named part by part."""
    w, h, total, sl, scenes, bg = build_def.TEMPLATES["L"]
    if not anatomy(c):
        return w, h, total, sl, scenes, bg
    return w, h, total, slots("l", ("l4", "l4-proof")), {**{k: v for k, v in scenes.items() if k != "d4-results"}, "l3-process": steps_model, "l4-proof": parts_scene}, bg


build_def.TEMPLATES.update({t: plan(t) for t in "LMN"})
for _t in "LMN":  # each in its own background colour (index.html's page colour)
    build_def.TEMPLATES[_t] = build_def.TEMPLATES[_t][:5] + (build_def.THEMES.get(_t, {}).get("#08190f", "#08190f"),)
build_def.PLANS["L"] = plan_l


def _sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def install(out, tpl):
    """three.js (hash-checked), the stage code and the template's baked data beside index.html, loaded after GSAP."""
    files = ["three.iife.min.js", "s3d.js", *DATA.get(tpl, [])]
    for f in files:
        src = os.path.join(ROOT, "assets", "vendor", f)
        if not os.path.exists(src):
            raise SystemExit(f"build_3d: assets/vendor/{f} 없음 - setup_project.py 를 다시 실행하세요 (템플릿 {tpl}의 3D 장면에 필요)")
        if f in VENDOR and _sha256(src) != VENDOR[f]:
            raise SystemExit(f"build_3d: assets/vendor/{f} 가 배포본과 다릅니다 - setup_project.py 를 다시 실행하세요")
        os.makedirs(os.path.join(out, "assets", "vendor"), exist_ok=True)
        shutil.copyfile(src, os.path.join(out, "assets", "vendor", f))
    ip = os.path.join(out, "index.html")
    html = open(ip, encoding="utf-8").read()
    tags = "".join(f'\n    <script src="assets/vendor/{f}"></script>' for f in files)
    gsap = re.search(r'<script src="[^"]*gsap[^"]*"[^>]*></script>', html)
    if not gsap:
        raise SystemExit("build_3d: index.html 에 GSAP 스크립트가 없어 3D 스크립트를 넣을 자리를 찾지 못했습니다")
    if "three.iife.min.js" not in html:
        with open(ip, "w", encoding="utf-8") as f:
            f.write(html[:gsap.end()] + tags + html[gsap.end():])


def build(tpl, path):
    tpl = tpl.upper()
    out = build_def.build(tpl, path)
    install(out, tpl)
    c = clean_steps(json.load(open(path, encoding="utf-8")))
    w, h, total, sl, _, _ = build_def.plan_for(tpl, c)
    pal = build_def.PALETTES.get(c.get("palette", "blue"), build_def.PALETTES["blue"])
    add_transitions(out, "D" if tpl == "M" else "E", sl, total, w, h, pal[:2])
    return out


if __name__ == "__main__":
    import postprocess
    for q in sys.argv[2:]:
        postprocess.run(build(sys.argv[1], q))
