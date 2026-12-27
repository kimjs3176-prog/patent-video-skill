"""Shared visual helpers: spec figures, step pictograms, ambient layers, scene-boundary transitions.

pick_figures(c, n)  -> up to n distinct, usable figures from data/patents/<appno>/ (page order, front-page drawing first)
step_icon(text, hero) -> line-icon name for a process step, by keyword; process_icon(c, step) -> with fallbacks
"""
import functools
import hashlib
import json
import os
import re
import struct
from html import escape

import figtext
from build import AUDIO_MARK, ROOT, E, em_width, fit, rgba

STEP_ICONS = [
    (("자외선", "UV"), "sun"),
    (("이력", "기록 저장", "살포 기록", "작업 기록", "보고서", "성적서", "안내문"), "doc"),
    (("촬영", "카메라", "영상 획득", "이미지 획득"), "camera"),
    (("농약", "약제 살포", "약액", "개별 분사", "노즐 분사", "정전 분무", "살포"), "spray"),
    (("드론", "무인기", "무인 비행"), "drone"),
    (("경계 입력", "경로", "지도", "맵핑", "매핑", "위치 측정"), "map"),
    (("주사", "근육 접종", "백신", "공격접종"), "vaccine"),
    (("버섯", "균사", "자실체", "표고", "느타리"), "mushroom"),
    (("현미경", "검경"), "microscope"),
    (("수온", "온도 조절", "온도 제어", "온도 보정", "보온", "항온"), "thermo"),
    (("산소", "폭기", "에어레이션"), "water"),
    (("불활화", "감염", "바이러스", "항원"), "virus"),
    (("선회", "주행", "우회"), "flow"),
    (("배송", "운송", "출하", "유통"), "truck"),
    (("재활용", "재사용", "회수"), "recycle"),
    (("여과", "거름", "필터"), "filter"),
    (("무게", "중량 측정", "칭량", "계량"), "scale"),
    (("태양광 발전", "태양전지"), "solar"),
    (("앱 ", "휴대전화", "스마트폰", "휴대폰"), "phone"),
    (("착유", "원유", "우유"), "milk"),
    (("동결", "냉동", "냉각", "저온", "식힘", "응결", "해동", "냉장"), "snow"),
    (("gRNA", "벡터", "형질전환", "서열", "RNA", "DNA", "돌연변이", "유전", "PCR", "LAMP", "프라이머"), "dna"),
    (("배지", "균액"), "cell"),
    (("발효", "접종", "종균", "배양", "효모", "초산", "유산균", "젖산", "균주", "균사", "제국", "입국", "종초", "계대"), "cell"),
    (("추출", "여과", "농축", "분획", "흡착", "정제", "원심", "효소", "분해", "증폭", "검출", "분석", "검증", "평가"), "flask"),
    (("배양", "배지"), "flask"),  # an alternative for culture steps (cell comes first): neighbouring culture steps can alternate
    (("환기", "환풍", "개폐", "열풍", "송풍", "대류", "공기", "외기", "가스", "흡입", "배기"), "fan"),
    (("건조", "증발", "탈수"), "sun"),
    (("LED", "보광", "집광", "분광", "광 ", "광원", "태양", "그림자", "음영"), "sun"),
    (("데침", "데치", "삶", "끓", "유탕", "튀김", "튀기"), "cookpot"),
    (("가열", "볶", "로스팅", "증숙", "찌기", "증자", "취반", "조리", "살균", "승온", "호화", "팽화", "액화", "당화", "열처리", "취사", "멸균", "고온", "방열", "용융"), "thermo"),
    (("가압", "감압", "압력", "진공"), "gauge"),
    (("혼합", "배합", "블렌딩", "반죽", "교반", "첨가", "조정", "가수", "균질", "용해"), "bowl"),
    (("분쇄", "분말", "파쇄", "도정", "압출", "성형", "사출", "제면", "압착", "절단", "코팅", "방사", "가공", "정형", "무두", "껍질", "도포", "배럴", "펀칭", "치대"), "gear"),
    (("수침", "침지", "세척", "세정", "헹굼", "수세", "급수", "관수", "착즙", "당침", "응축", "물기", "수분", "관개", "수위", "물꼬", "염지", "분무", "물 주기"), "water"),
    (("숙성", "저장", "보관", "포장", "적재", "완성", "제품화", "소재화", "마감"), "box"),
    (("측정", "센서", "감지", "라이다", "레이더", "탐지", "인식", "스캔", "모니터", "촬영", "판독", "진단", "감시", "계측", "추정"), "sensor"),
    (("바퀴", "롤러", "베어링"), "gear"),
    (("보호", "손상 방지", "방지"), "shield"),
    (("비교", "유인수", "대비"), "chart"),
    (("입력", "출력", "판정", "모드", "코드", "토픽", "데이터", "정보", "표시", "알람", "결정", "학습", "연동", "전송", "서버", "무선", "보정", "계산", "안내", "설정", "제어", "전류"), "chip"),
    (("재배", "발아", "파종", "육묘", "체세포", "교배", "생육", "잎", "채취", "육종", "선발", "계통", "세대", "검정", "품종"), "sprout"),
    (("줄기세포", "세포주", "캘러스", "세포 배양", "세포배양", "세포"), "cell"),  # after 체세포 (breeding → sprout)
    (("투여", "섭취", "복용"), "capsule"),
    (("획득", "수집", "채집", "확보", "선별", "분류", "등급", "분리", "선택"), "basket"),
    (("모터", "구동", "회전", "동력", "감속"), "gear"),
    (("견인", "당김", "끌어", "오르", "왕복", "방향 전환", "하강", "상승"), "flow"),
    (("반복", "되풀이", "순환 반복"), "recycle"),
    (("쓸어", "쓸기", "제거", "청소", "밀어내"), "filter"),
    (("집진", "이물질", "불순물", "먼지", "찌꺼기", "걸러"), "filter"),
    (("표시", "화면", "표시패널"), "phone"),
    (("담기", "담아", "투입", "올리기", "충전"), "basket"),
    (("튜브", "배관", "관로", "순환", "이동", "통로", "이송"), "flow"),
    (("공급",), "water"),
    (("조립", "장착", "설치", "부착", "체결", "제작", "구축"), "tool"),
    (("수확",), "tractor"),
    (("낙하",), "down"),  # a fall is not water (응축수 낙하 is, by 응축)
    (("포획", "포집"), "basket"),
    (("확산", "휘산"), "spray"),
    (("유인", "페로몬"), "target"),
    (("항체", "면역"), "shield"),
    (("사료",), "animal"),
    (("분사", "뿌림", "뿌리기"), "spray"),
    (("배출",), "flow"),
    (("쌀", "밥", "미강", "밀가루", "전분"), "rice"),
    (("대두", "콩", "두유", "청국장"), "seed"),
]


def is_value(big):
    """A step's `big` is a measured value (has a digit) — not a placeholder verb like MIX or DRY."""
    return bool(re.search(r"[0-9]", str(big or "")))


TEMP_UNITS = ("℃", "°C")


def temp_range(st):
    """(low, high) ℃ of a process step when its value is a stated temperature, else None."""
    if not any(u in st.get("u", "") for u in TEMP_UNITS) or not is_value(st.get("big")):
        return None
    big = str(st["big"]).translate(str.maketrans({"∼": "~", "～": "~", "〜": "~", "−": "-"}))  # 60∼80, −20 as written in specs
    parts = re.split(r"(?<=\d)\s*[-–~—]\s*(?=-?\d)", big)
    try:
        vals = [float(p) for p in parts if p.strip()]
    except ValueError:
        return None
    return (min(vals), max(vals)) if vals else None


def temp_profile(sid, steps, xs, top, h, times, line, band, dot="#ffffff", caption="#8e8ea3", glide=0.7):
    """The patent's own temperature profile: a range band per heated/cooled step, a pen line that travels from range to
    range as each step comes up (dot riding the tip), earlier ranges stepping back. Returns (html, js); empty when fewer
    than two steps state a temperature."""
    pts = [(i, temp_range(s)) for i, s in enumerate(steps)]
    pts = [(i, r) for i, r in pts if r]
    if len(pts) < 2:
        return "", []
    lo, hi = min(r[0] for _, r in pts), max(r[1] for _, r in pts)
    pad = (hi - lo) * 0.12 or 5

    def ty(t):
        return top + h - h * (t - lo + pad) / (hi - lo + 2 * pad)
    bw = 76
    mids = [(i, xs[i], ty((r[0] + r[1]) / 2)) for i, r in pts]
    bands = "".join(f'<rect id="{sid}-pb{i}" x="{xs[i] - bw / 2:.0f}" y="{ty(r[1]):.0f}" width="{bw}" height="{max(6, ty(r[0]) - ty(r[1])):.0f}" rx="10" '
                    f'fill="{band}" stroke="{line}" stroke-opacity="0.75" stroke-width="2" opacity="0" />' for i, r in pts)
    segs = "".join(f'<path id="{sid}-ps{k}" d="M{mids[k - 1][1]:.0f} {mids[k - 1][2]:.0f} L{mids[k][1]:.0f} {mids[k][2]:.0f}" fill="none" stroke="{line}" '
                   f'stroke-width="5" stroke-linecap="butt" pathLength="1" stroke-dasharray="1 1" stroke-dashoffset="1" />' for k in range(1, len(mids)))
    x0, x1 = xs[0] - 60, xs[-1] + 60
    html = (f'<div id="{sid}-prof"><svg width="1920" height="1080" style="position: absolute; inset: 0" data-layout-ignore>'
            f'<line x1="{x0:.0f}" y1="{top + h:.0f}" x2="{x1:.0f}" y2="{top + h:.0f}" stroke="rgba(128,128,128,0.35)" stroke-width="2" />{bands}{segs}</svg>'
            f'<div id="{sid}-pdot" style="position: absolute; left: -13px; top: -13px; width: 26px; height: 26px; border-radius: 50%; background: {dot}; '
            f'box-shadow: 0 0 18px {line}; opacity: 0" data-layout-ignore></div>'
            f'<div style="position: absolute; left: {x0:.0f}px; top: {top + h + 6:.0f}px; font-size: 28px; color: {caption}; white-space: nowrap">온도 조건(명세서) ℃</div></div>')
    js = []
    for k, (i, x, y) in enumerate(mids):
        t = times[i]
        if k == 0:
            js += [f'    tl.set("#{sid}-pdot", {{ x: {x:.0f}, y: {y:.0f} }}, 0);',
                   f'    tl.fromTo("#{sid}-pdot", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.7)" }}, {t + 0.1:.2f});']
            arrive = t + 0.3
        else:
            js += [f'    tl.to("#{sid}-ps{k}", {{ strokeDashoffset: 0, duration: {glide}, ease: "power2.inOut" }}, {t + 0.1:.2f});',
                   f'    tl.to("#{sid}-pdot", {{ x: {x:.0f}, y: {y:.0f}, duration: {glide}, ease: "power2.inOut" }}, {t + 0.1:.2f});',
                   f'    tl.to("#{sid}-pb{mids[k - 1][0]}", {{ opacity: 0.6, duration: {min(0.4, glide):.2f} }}, {t + 0.1 + glide * 0.8:.2f});']
            arrive = t + 0.1 + glide * 0.8
        js.append(f'    tl.fromTo("#{sid}-pb{i}", {{ scaleY: 0, opacity: 0, transformOrigin: "50% 50%" }}, {{ scaleY: 1, opacity: 1, duration: {min(0.6, glide * 0.86):.2f}, ease: "power3.out" }}, {arrive:.2f});')
    return html, js


def cover_file(c):
    """The file for a square cover plate: the front page's own drawing, but not one that is a thin strip there (an exploded
    view, a long section) while the anatomy scene's or another drawing of the thing fills the plate."""
    figs = pick_figures(c, 4)
    if not figs:
        return None
    first = pick_figures(c, 1)[0]
    fill = lambda f: min(f["w"], f["h"]) / max(f["w"], f["h"])  # noqa: E731
    if fill(first) >= 0.4:
        return first["file"]
    pr = c.get("proof") or {}
    fn = pr.get("figure") if pr.get("kind") == "anatomy" else None
    wh = _dims(os.path.join(ROOT, "data", "patents", c["appno"], fn)) if fn else None
    others = ([{"file": fn, "w": wh[0], "h": wh[1]}] if wh else []) + [f for f in figs if f.get("rank", 2) == 3]
    best = next((f for f in others if fill(f) >= 0.6), first)
    return best["file"]


def cover_figure(c, size, radius="50%", pad=None):
    """The specification's front-page drawing on a white plate (the patent's own picture for a cover), or None."""
    if pad is None:  # a circle holds a rectangle of up to 1/sqrt(2) = 0.707 of its width: at 0.78 the corners of a drawing were cut
        pad = 0.68 if radius == "50%" else 0.78
    fn = cover_file(c)
    if not fn:
        return None
    return (f'<div class="cover-fig" style="width: {size}px; height: {size}px; border-radius: {radius}; background: #fff; display: flex; align-items: center; '
            f'justify-content: center; overflow: hidden; box-shadow: 0 30px 80px rgba(0,0,0,0.35)"><img src="assets/fig/{escape(fn)}" alt="대표 도면" '
            f'style="max-width: {pad * 100:.0f}%; max-height: {pad * 100:.0f}%; object-fit: contain" /></div>')


IMG_SEL = {"s4": "#s4-img", "b4": "#b4-fig img", "c4": "#c4-fig img"}  # anatomy <img> per scene id (default "#<sid>-img")


PEN_PX = 1.8  # width of the pen-drawn figure lines on screen (px), the same in every template and figure


def fig_drawing(c, pr, sid, ox, oy, iw, ih, t0):
    """The drawing inked stroke by stroke from its own linework (figtrace), then the original fades in under it.
    Line art only; photos and renders return nothing and simply appear as before."""
    try:
        import figtrace
        tr = figtrace.cached(c["appno"], pr["figure"])
    except Exception:
        tr = None
    if not tr or not tr.get("paths"):
        return "", []
    W, H = tr["w"], tr["h"]
    sw = PEN_PX * W / iw  # in the trace's own units: PEN_PX on screen, whatever the drawing's size and shape
    paths = []
    for pl in tr["paths"]:
        pts = [(x * W, y * H) for x, y in pl]
        L = sum(((pts[k][0] - pts[k - 1][0]) ** 2 + (pts[k][1] - pts[k - 1][1]) ** 2) ** 0.5 for k in range(1, len(pts)))
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        paths.append(f'<path d="{d}" stroke-dasharray="{L:.1f} {L:.1f}" stroke-dashoffset="{L:.1f}" />')
    t_draw = 0.3
    span = 1.6  # long enough to watch the drawing form; the rows and markers arrive over the last strokes
    html = (f'<svg id="{sid}-tr" viewBox="0 0 {W} {H}" preserveAspectRatio="none" style="position: absolute; left: {ox:.0f}px; top: {oy:.0f}px; '
            f'width: {iw:.0f}px; height: {ih:.0f}px; overflow: visible" fill="none" stroke="#2b2f3a" stroke-width="{sw:.2f}" stroke-linecap="round" '
            f'stroke-linejoin="round" data-layout-ignore>{"".join(paths)}</svg>')
    img = IMG_SEL.get(sid, f"#{sid}-img")
    js = [f'    tl.set("{img}", {{ opacity: 0 }}, 0);',
          f'    tl.to("#{sid}-tr path", {{ strokeDashoffset: 0, duration: 0.6, ease: "power1.inOut", stagger: {{ amount: {span:.2f} }} }}, {t_draw:.2f});',
          f'    tl.to("{img}", {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, {t_draw + span - 0.15:.2f});',
          f'    tl.to("#{sid}-tr", {{ opacity: 0, duration: 0.5, ease: "power2.in" }}, {t_draw + span + 0.15:.2f});']
    return html, js


def marker_width(label):
    return max(48, 18 * len(label) + 22)


def spread_markers(pts, widths, width, height, size=48, gap=4):
    """Centres for the numeral pills so that none covers another: two parts drawn close together (310 and 330) had one numeral
    half under the other. Each pair moves apart by the smaller of the two overlaps, half each, inside the picture's box; a
    pill that covers nothing stays on its part."""
    at = [list(p) for p in pts]
    for _ in range(60):
        moved = False
        for i in range(len(at)):
            for j in range(i + 1, len(at)):
                dx, dy = at[j][0] - at[i][0], at[j][1] - at[i][1]
                ox, oy = (widths[i] + widths[j]) / 2 + gap - abs(dx), size + gap - abs(dy)
                if ox <= 0.5 or oy <= 0.5:
                    continue
                moved = True
                k, over, d = (0, ox, dx) if ox <= oy else (1, oy, dy)
                way = 1 if d >= 0 else -1
                at[i][k] -= way * over / 2
                at[j][k] += way * over / 2
        for a, w in zip(at, widths):
            a[0], a[1] = min(max(a[0], w / 2), width - w / 2), min(max(a[1], size / 2), height - size / 2)
        if not moved:
            break
    return at


def fig_markers(c, pr, sid, box, t0, step, color=None, text="#ffffff"):
    """The anatomy drawing's overlay: the figure is first drawn from its own strokes (fig_drawing), then a marker per
    part that has x/y (fractions of the figure image) shows the drawing's reference numeral, popping in time with its row
    (t0 + i*step) with one ring pulse. box = (left, top, width, height) of the <img> (object-fit: contain) in its parent.
    The layer has the box's geometry and joins the image's zoom, so everything stays registered. Returns (html, js_lines)."""
    parts = pr.get("parts", [])[:6]
    dims = _dims(os.path.join(ROOT, "data", "patents", c["appno"], pr.get("figure", "")))
    if not dims:
        return "", []
    from build import PALETTES  # local: build imports visuals
    col = color or PALETTES.get(c.get("palette", "blue"), PALETTES["blue"])[1]
    bx, by, bw, bh = box
    fw, fh = dims
    s = min(bw / fw, bh / fh)
    iw, ih = fw * s, fh * s
    ox, oy = (bw - iw) / 2, (bh - ih) / 2
    html, js = "", []
    shown = [p for p in parts if "x" in p and "y" in p]
    centres = [(ox + p["x"] * iw, oy + p["y"] * ih) for p in shown]
    pills = iter(spread_markers(centres, [marker_width(str(p.get("ref") or "")) for p in shown], bw, bh))
    for i, p in enumerate(parts):
        if "x" not in p or "y" not in p:
            continue
        mx, my = next(pills)
        px, py = ox + p["x"] * iw, oy + p["y"] * ih
        lab = str(p.get("ref", "")) if p.get("ref") not in (None, "") else ""
        lab = lab.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")  # a numeral, but it is written into HTML
        w = marker_width(str(p.get("ref") or ""))
        html += (f'<i id="{sid}-fr{i}" style="position: absolute; left: {px - 24:.0f}px; top: {py - 24:.0f}px; width: 48px; height: 48px; border-radius: 50%; '
                 f'border: 3px solid {col}; opacity: 0"></i>'
                 f'<div id="{sid}-fm{i}" style="position: absolute; left: {mx - w / 2:.0f}px; top: {my - 24:.0f}px; width: {w}px; height: 48px; border-radius: 24px; '
                 f'background: {col}; border: 3px solid #fff; box-shadow: 0 6px 18px rgba(0,0,0,0.35); color: {text}; font-size: 28px; font-weight: 800; '
                 f'line-height: 42px; text-align: center; white-space: nowrap; opacity: 0">{lab}</div>')
        t = t0 + i * step
        js += [f'    tl.fromTo("#{sid}-fm{i}", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.7)" }}, {t:.2f});',
               f'    tl.set("#{sid}-fr{i}", {{ opacity: 0.85, scale: 1 }}, {t + 0.1:.2f});',  # set, not fromTo: hidden until its moment, even when seeking back
               f'    tl.to("#{sid}-fr{i}", {{ opacity: 0, scale: 2.2, duration: 0.7, ease: "power2.out" }}, {t + 0.1:.2f});']
    draw_html, draw_js = fig_drawing(c, pr, sid, ox, oy, iw, ih, t0)
    if not html and not draw_html:
        return "", []
    layer = (f'<div id="{sid}-fm" style="position: absolute; left: {bx}px; top: {by}px; width: {bw}px; height: {bh}px; pointer-events: none" '
             f'data-layout-ignore>{draw_html}{html}</div>')
    return layer, draw_js + js


def nobr(text, sep=" "):
    """A content line on one line: every way of writing a break (<br />, <br/>, <br>) becomes sep."""
    return re.sub(r"<br\s*/?>", sep, str(text or ""))


def delta_text(it):
    """The badge beside a proof figure: only what the content says (items[].delta, a change the specification itself
    states, e.g. "50% 감소"), or '동일' when the two bars print the same value. Never computed from the bars: a rate or
    multiple the specification does not state is a new claim (CONTENT_SPEC 절대 규칙 1)."""
    it = it if isinstance(it, dict) else {}
    given = str(it.get("delta") or "").strip()
    if given:
        return given
    bars = it.get("bars") or []
    hi = next((x for x in bars if isinstance(x, dict) and x.get("hi")), None)
    base = next((x for x in bars if isinstance(x, dict) and not x.get("hi")), None)
    if not hi or not base:
        return ""
    th, tb = str(hi.get("t", "")).strip(), str(base.get("t", "")).strip()
    return "동일" if th and th == tb else ""


def delta_label(it, gap, max_px, width, bg, fg="#ffffff", px=32, shrink=True):
    """(size, html) of a proof item's label with the change the content states beside it, on one line of width px. The badge is
    left out where the chart already says it (bar_gap's tag in gap): it speaks for a result without bars, for bars too close
    or too short to write on, and for '동일' (grey). shrink=False: a label without a badge keeps max_px (it may wrap, as before)."""
    label, dl = str(it.get("l") or ""), delta_text(it)
    if not dl or f">{escape(dl)}</span>" in gap:
        return (fit(label, max_px, width) if shrink else max_px), E(label)
    if dl == "동일":  # nothing changed: a quiet grey, not the accent
        bg, fg = "rgba(128, 128, 128, 0.24)", "inherit"
    room = width - (em_width(dl) * px + 62)  # the badge: its words, 20 px of padding each side, 18 px before it, a little air
    return fit(label, max_px, room), (
        f'{E(label)}<span class="dlt" style="display: inline-block; margin-left: 18px; padding: 0 20px; border-radius: 26px; background: {bg}; '
        f'color: {fg}; font-size: {px}px; line-height: 1.6; font-weight: 800; letter-spacing: 0; white-space: nowrap; vertical-align: middle">{E(dl)}</span>')


def bar_max(it, bars):
    """The value a full bar stands for: the item's own max, else 1.15 x the largest bar; never 0 (all-zero bars, a missing
    or zero max), so a bar's share v / max is always defined."""
    try:
        mx = float(it.get("max") or 0)
    except (TypeError, ValueError):
        mx = 0.0
    if mx <= 0:
        mx = max([float(x["v"]) for x in bars] + [0.0]) * 1.15
    return mx if mx > 0 else 1.0


def fit_bars(bars, n):
    """At most n of a proof item's bars, in their order, never dropping the patent's own (hi) bars: those first, then the
    first bar (the control the others are read against), then the rest."""
    bars = list(bars or [])
    if len(bars) <= n:
        return bars
    order = [i for i, b in enumerate(bars) if b.get("hi")] + [0] + list(range(1, len(bars)))
    keep = []
    for i in order:
        if i not in keep and len(keep) < n:
            keep.append(i)
    return [bars[i] for i in sorted(keep)]


def bar_at(base, j, bars, gap=0.12, last=0.25):
    """Start time of bar j: comparison bars first on a quick stagger, the patent's own (hi) bar lands last."""
    rest = [k for k, b in enumerate(bars) if not b.get("hi")]
    if bars[j].get("hi"):
        return base + gap * max(0, len(rest) - 1) + last
    return base + gap * rest.index(j)


def focus_js(sel, on, off, turns):
    """Each (item, from, to) of turns: the item takes the `on` look and goes back to `off`."""
    js = []
    for i, t, until in turns:
        el, dur = sel.format(i=i), min(0.4, (until - t) * 0.45)
        js.append(f'    tl.to("{el}", {{ {on}, duration: {dur:.2f}, ease: "power2.out" }}, {t:.2f});')
        js.append(f'    tl.to("{el}", {{ {off}, duration: {dur:.2f}, ease: "power2.inOut" }}, {until:.2f});')
    return js


FOCUS = re.compile(r"    /\* focus (\{.*?\}) \*/\n.*?    /\* focus end \*/", re.S)


def spotlight(sel, items, start, end, on, off, turn=1.5):
    """After a list of cards or rows is up, one of them at a time (`sel` holds {i}) takes the `on` look and goes back to `off`:
    the hold is not a frozen frame. Built alone the scene walks through all of them in order; when the captions are laid
    over it (captions.link_focus), the items the captions name are lit as they are named instead, so the light and the
    words never point at different things. items: the content's tiles or apps. on/off: GSAP properties that the entry of
    those elements has finished with by `start`."""
    names = [[str(it.get(k) or "") for k in ("l", "n", "k", "v") if it.get(k)] for it in items]
    spec = json.dumps({"sel": sel, "on": on, "off": off, "from": round(start, 2), "to": round(end, 2), "names": names})
    spec = spec.replace("<", "\\u003c").replace("*/", "*\\/")
    step = min(turn, (end - start) / max(1, len(items)))
    turns = [(i, start + i * step, start + (i + 1) * step) for i in range(len(items))] if len(items) > 1 and step >= 0.36 else []
    return [f"    /* focus {spec} */"] + focus_js(sel, on, off, turns) + ["    /* focus end */"]


def call_ring(sel, color, start, end, every=1.4):
    """The contact on the end card calls out: a ring leaves its box and fades, again every `every` seconds until `end`."""
    js, t = [], start
    while t + 0.9 <= end:
        js.append(f'    tl.fromTo("{sel}", {{ outline: "5px solid {color}", outlineOffset: "0px" }}, {{ outline: "5px solid {rgba(color, 0)}", outlineOffset: "26px", duration: 0.9, ease: "power2.out", immediateRender: false }}, {t:.2f});')
        t += every
    return js


ITEM_CSS = """
    .lt > *, .rt { opacity: 0; }
    .gap { position: absolute; top: 0; bottom: 0; border-radius: 12px; opacity: 0; }"""


def same_chart(items, i, n=4):
    """Whether result i is drawn on the same chart as the one before it (as many bars): the chart then stays on screen and its
    bars grow or shrink into the new values."""
    if i < 1:
        return False
    a, b = (fit_bars(items[k].get("bars"), n) for k in (i - 1, i))
    return bool(a) and len(a) == len(b)


def item_swap(sid, i, T, keep, quick=False):
    """Result i takes the stage: the old lines leave upward one after another and the new ones rise in their place
    (#sid-l<i>, class lt). The chart side (#sid-r<i>, class rt) is replaced in one frame when it is the same chart (keep),
    so only its bars move; otherwise it changes over with the text. quick: a shorter change, for a scene whose
    results are up for little more than it takes to read them."""
    t, js = T[i], []
    out, gap, rise, each = (0.18, 0.0, 0.45, 0.02) if quick else (0.3, 0.03, 0.75, 0.07)
    if i:
        js.append(f'    tl.to("#{sid}-l{i - 1} > *", {{ opacity: 0, y: -34, duration: {out}, ease: "power2.in", stagger: {gap} }}, {t - out - 4 * gap:.2f});')
        if keep:
            js.append(f'    tl.set("#{sid}-r{i - 1}", {{ opacity: 0 }}, {t:.2f});')
            js.append(f'    tl.set("#{sid}-r{i}", {{ opacity: 1 }}, {t:.2f});')
        else:
            js.append(f'    tl.to("#{sid}-r{i - 1}", {{ opacity: 0, duration: 0.35, ease: "power2.in" }}, {t - 0.4:.2f});')
    if not keep:
        js.append(f'    tl.fromTo("#{sid}-r{i}", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.8, ease: "expo.out" }}, {t:.2f});')
    js.append(f'    tl.fromTo("#{sid}-l{i} > *", {{ opacity: 0, y: 44 }}, {{ opacity: 1, y: 0, duration: {rise}, ease: "expo.out", stagger: {each} }}, {t:.2f});')
    return js


def walk_zoom(n, top, bottom, floor=985):
    """How close the camera of a process scene stands: near enough to make one step the subject, never so near that the steps
    (top..bottom, px) run into the caption (floor). 1 = no camera, for one or two steps that already fill the scene."""
    if n < 3:
        return 1.0
    z = min(1.3 if n == 3 else 1.45, (floor - top) / max(1, bottom - top))
    return round(z, 3) if z > 1.08 else 1.0


def camera_walk(sel, xs, T, zoom, top, back, left=140, right=1780, at=0.44, move=0.75, glide=None):
    """JS for a process scene's camera: the layer `sel` (transform-origin 0 0) is seen close at the first step, travels to each
    step as it is told and pulls back at `back` to show the whole line. xs: the steps' centres, top: the line that keeps its
    height. The layer's own edges (left, right) never come inside the frame's margins, so no empty side opens. glide: (start,
    end) of one even travel from the first step to the last instead of a move per step."""
    if zoom <= 1:
        return []
    y = top * (1 - zoom)
    pos = [min(left * (1 - zoom), max(right * (1 - zoom), at * 1920 - zoom * x)) for x in xs]
    js = [f'    tl.set("{sel}", {{ x: {pos[0]:.0f}, y: {y:.0f}, scale: {zoom} }}, 0);']
    if glide:
        a, b = glide
        js.append(f'    tl.to("{sel}", {{ x: {pos[-1]:.0f}, duration: {b - a:.2f}, ease: "sine.inOut" }}, {a:.2f});')
    else:
        for i in range(1, len(xs)):
            if abs(pos[i] - pos[i - 1]) > 1:
                js.append(f'    tl.to("{sel}", {{ x: {pos[i]:.0f}, duration: {move}, ease: "power3.inOut" }}, {T[i] - 0.15:.2f});')
    js.append(f'    tl.to("{sel}", {{ x: 0, y: 0, scale: 1, duration: 1.1, ease: "power3.inOut" }}, {back:.2f});')
    return js


def bar_grow(sel, share, was, t, base, axis="scaleX", dur=1.4):
    """A bar's move to `share` of its track: from nothing at its own turn t, or, on a chart that stays, from where the last
    result left it, all bars together at `base`."""
    if was is None:
        return f'    tl.fromTo("{sel}", {{ {axis}: 0 }}, {{ {axis}: {share:.4f}, duration: {dur}, ease: "expo.out" }}, {t:.2f});'
    return f'    tl.fromTo("{sel}", {{ {axis}: {was:.4f} }}, {{ {axis}: {share:.4f}, duration: 1.1, ease: "expo.inOut" }}, {base:.2f});'


def gap_pair(bars):
    """(the patent's bar, the first bar it is set against): their numbers in the chart, None where there is none."""
    return next((j for j, b in enumerate(bars) if b.get("hi")), None), next((j for j, b in enumerate(bars) if not b.get("hi")), None)


def bar_gap(sel, it, bars, shares, t, until, ink, tag_fg="#ffffff", track=690, tall=None):
    """(index of the shorter bar, html, js): once both bars stand, the stretch between the control and the patent's bar is ruled
    in on the shorter one and its stripes drift, so the difference itself is seen. It carries words only when the content
    states the change (delta_text); nothing is computed here. (None, "", []) without a clear pair.
    tall: (column pitch, bar width) in px for a chart of standing bars (G); shares are then heights in px and the box stands on the bar."""
    hi, lo = gap_pair(bars)
    if hi is None or lo is None or abs(shares[hi] - shares[lo]) < (28 if tall else 0.05) or until - t < 0.8:
        return None, "", []
    j = hi if shares[hi] < shares[lo] else lo
    a, b = sorted((shares[hi], shares[lo]))
    said = delta_text(it)
    said = said if said != "동일" and (len(said) * 30 + 40 < tall[1] and b - a > 70 if tall else len(said) * 30 + 40 < (b - a) * track) else ""
    tag = (f'<span style="position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); padding: 4px 16px; border-radius: 20px; background: {ink}; '
           f'color: {tag_fg}; font-size: 30px; font-weight: 800; line-height: 1.2; white-space: nowrap">{escape(said)}</span>' if said else "")
    box = f"left: {tall[0] * (j + 0.5) - tall[1] / 2:.0f}px; width: {tall[1]:.0f}px; bottom: {a:.0f}px; height: {b - a:.0f}px; top: auto; position: absolute; box-sizing: border-box; opacity: 0" if tall else f"left: {100 * a:.2f}%; width: {100 * (b - a):.2f}%"
    out = (f'<div class="gap" id="{sel}" style="{box}; border: 3px dashed {ink}; '
           f'background: repeating-linear-gradient(115deg, transparent 0 14px, {ink}55 14px 20px)">{tag}</div>')
    js = [f'    tl.fromTo("#{sel}", {{ opacity: 1, clipPath: "inset({"100% 0% 0% 0%" if tall else "0% 100% 0% 0%"})" }}, {{ opacity: 1, clipPath: "inset(0% 0% 0% 0%)", duration: 0.7, ease: "power3.inOut", immediateRender: false }}, {t:.2f});',
          f'    tl.fromTo("#{sel}", {{ backgroundPosition: "0px 0px" }}, {{ backgroundPosition: "{44 * (until - t):.0f}px 0px", duration: {until - t:.2f}, ease: "none" }}, {t:.2f});']
    return j, out, js


def stated_bars(it):
    """Two bars for a result that states a multiple or a rate against something it names ("약 2배", "복비 대비"; "20%",
    "대조군 대비", "발현 증가"): the thing compared with as 1, this technology at the stated multiple of it. [] when the content
    does not say what it is compared with or which way it went: the picture shows a stated figure, it never makes one."""
    big = nobr(f'{it.get("big") or ""}{it.get("u") or ""}').strip()
    m = re.fullmatch(r"(?:약\s*)?(\d+(?:\.\d+)?)\s*(배|%)", big)
    label, note = nobr(it.get("l")), nobr(it.get("s"))
    base = re.search(r"([가-힣A-Za-z0-9]+)\s*대비", note) or re.search(r"([가-힣A-Za-z0-9]+)\s*대비", label)
    if not m or not base or base[1] in ("기준", "이"):
        return []
    n, words = float(m[1]), f"{label} {note} {big}"
    up, down = (bool(re.search(p, words)) for p in (r"증가|향상|증대|상승|증진", r"감소|저감|절감|억제|단축|저하"))
    if m[2] == "배":
        share = n if n > 1 and not down else 0
    else:
        share = 1 + n / 100 if up and not down else 1 - n / 100 if down and not up and n < 100 else 0
    if not share:
        return []
    said = big if m[2] == "배" else f"{big} {'증가' if up else '감소'}"
    said = said if len(said) <= 8 else big  # a bar's figure is at most 8 characters (CONTENT_SPEC)
    return [{"l": base[1], "v": 1.0, "t": "기준"}, {"l": "이 기술", "v": round(share, 4), "t": said, "hi": True}]


def clean_steps(c):
    """Blank placeholder step values (MIX, DRY, …) so no template prints them as giant numerals; bars
    written without their figure (t) or without the patent's own (hi) get both: a bar with no figure at its end says nothing."""
    for s in c.get("process", {}).get("steps", []):
        if not is_value(s.get("big")):
            s["word"], s["big"], s["u"] = s.get("big", ""), "", ""
    if c.get("hero") == "meat" and re.search("소시지|소세지|콩 ?고기|식물성 ?고기|대체육", f"{c.get('title')} {c.get('name')}"):
        c["hero"] = "sausage"  # often made without meat: a leg of meat over "고기 없이" contradicts it (illust.py draws the same)
    pr = c.get("proof")
    for it in (pr.get("items") or [] if isinstance(pr, dict) else []):
        if isinstance(it, dict) and not it.get("bars") and (bars := stated_bars(it)):
            it["bars"] = bars
        bars = [b for b in it.get("bars") or [] if isinstance(b, dict) and isinstance(b.get("v"), (int, float))]
        for b in bars:
            if not str(b.get("t") or "").strip():
                b["t"] = f"{b['v']:g}{b.get('u') or it.get('u') or ''}"
        if bars and not any(b.get("hi") for b in bars):
            own = [b for b in bars if f"{b['v']:g}" == str(it.get("big") or "").replace(",", "").strip()]
            if len(own) == 1:
                own[0]["hi"] = True
    shown = [it for it in (pr.get("items") or [])[:3] if isinstance(it, dict)] if isinstance(pr, dict) else []
    if len(shown) > 1:
        from narration import first_item_hold  # narration imports this module
        shown[0]["hold"] = first_item_hold((c.get("narration") or {}).get("proof"), shown)
    return c


def topic_icon(text, fallback):
    """The pictogram for a phrase when one of its keywords is known, else fallback (usually the patent's hero icon)."""
    return step_icon(text, fallback)


def _icon_choices(c, st):
    """Every pictogram that fits a step, best first: its name's keywords, its description's, the hero, a spark."""
    out = ["gauge"] if re.fullmatch(UNIT_ICONS[1][0], str(st.get("u") or "").strip()) else []  # a pressure is a gauge, not the heat of its name
    name = str(st.get("n") or "")
    for text in (*(re.split(r"\s*[·,/+]\s*", name) if re.search(r"[·,/+]", name) else ()), name, str(st.get("d") or "")):  # 세척·탈수: the washing first
        out += [name for keys, name in STEP_ICONS if any(k in text for k in keys)]
    out = _shot(c, str(st.get("n") or ""), out)
    out += [c.get("hero") or "spark", "spark"]
    return list(dict.fromkeys(out))


UNIT_ICONS = [  # what a spec's unit says about it, tried before the words of its label
    (r"°|도", "ruler"), (r"°C|℃|K", "thermo"), (r"[kMG]?Pa|bar|atm|psi|kgf.*", "gauge"), (r"초|분|시간|일|주|주일|개월|년|h|min|s|sec|hr", "clock"),
    (r"[nμµmck]?m|㎜|㎝|㎛|㎚|inch", "ruler"), (r"[mk]?[VWA]|kWh|Hz|kHz|MHz|rpm", "bolt"), (r"[mμµ]?[lL]|㎖|㎕|L/.*|ml/.*", "drop"),
    (r"[nmkμµ]?g/.*|[nmμµ]?M|mol.*|IU.*|CFU.*", "flask"),
    (r"%|wt%|중량%|부피%|중량부|[mkμµ]?g|㎎|㎏|ppm|배", "scale")]


def chip_icons(chips):
    """One pictogram per spec chip, never the same twice (four spec chips all came out as thermometers): by its unit first
    (0.6–1.1 MPa is a gauge, 60–80 °C a thermometer, 10–45 : 55–90 % a balance), then by the words of its label."""
    seen = []
    for ch in chips:
        unit = str(ch.get("u") or "").strip() or re.sub(r"^.*\d\s*", "", str(ch.get("v") or ""))  # '약 50배' carries its unit in the value
        fits = [name for pat, name in UNIT_ICONS if unit and re.fullmatch(pat, unit)]
        fits += [name for keys, name in STEP_ICONS if any(w in str(ch["k"]) + " " + str(ch.get("v") or "") for w in keys)] or ["chart"]
        seen.append(next((x for x in fits if x not in seen), "") or
                    next((x for x in ("gear", "chart", "drop", "spark", "shield", "flask", "box") if x not in seen), "spark"))
    return seen


# what a result is about, by its label: process words (수확 → the tractor that harvests) picture the act, not the outcome
RESULT_ICONS = [
    (("자외선", "UV"), "sun"),
    (("에너지", "전력", "전기", "난방", "연료", "소비전력", "발전량"), "bolt"),
    (("비용", "원가", "매출", "소득", "가격", "경제성", "수익"), "coins"),
    (("인력", "노동", "작업자", "일손", "노력"), "people"),
    (("시간", "기간", "교체 주기", "유통기한"), "clock"),
    (("체중", "증체", "무게", "중량"), "scale"),
    (("수확량", "수량", "생산량", "생장", "생육", "초장", "발아율", "생산성"), "sprout"),
    (("탄소", "온실가스", "생분해", "친환경"), "leaf"),
    (("감염", "세균", "곰팡이", "잡균", "유해균", "균수", "바이러스", "병원균", "대장균"), "virus"),
    (("악취", "가스", "암모니아", "먼지", "기류", "환기", "통풍"), "fan"),
    (("병해충", "해충", "병해"), "leaf"),
    (("정확도", "일치율", "정밀도", "정확", "정밀", "오차", "부착률", "적중"), "target"),
    (("인식률", "검출"), "sensor"),
    (("건강", "간 손상", "간 보호", "간 기능", "혈압", "혈당", "콜레스테롤", "심박", "혈류"), "heart"),
    (("수상", "대상 수상", "신기술 인증", "인증", "품질"), "medal"),
    (("원격", "무선", "실시간 확인"), "wifi"),
    (("물 절약", "절수"), "drop"),
    (("먹이", "식단", "급식"), "bowl"),
    (("속도", "압력", "효율"), "gauge"),
    (("면적", "길이", "두께", "크기", "지름", "높이", "간격"), "ruler"),
    (("알코올", "맥주", "거품", "주류"), "beer"),
    (("쓴맛", "떫은맛", "차 맛", "커피"), "cup"),
    (("당도", "기호도", "맛", "향미"), "apple"),
    (("탁도", "투명도", "여과", "불순물"), "filter"),
    (("결빙", "동해", "저온", "신선"), "snow"),
    (("착탈", "탈부착", "슬라이딩", "조립", "간편 설치", "설치"), "tool"),
    (("회복", "면역력", "피로"), "heart"),
    (("수분", "보수력", "물 사용", "용수", "절수", "급수"), "drop"),
    (("이상 없", "부작용", "무독성", "강도", "내구", "생존", "방어", "안전", "저항"), "shield"),
    (("활성", "함량", "농도", "성분", "폴리페놀", "항산화", "항염", "린산", "플라보노이드", "안토시아닌", "추출물"), "flask"),
    (("독성", "주의"), "alert"),
    (("감소", "저감", "절감", "억제", "단축"), "down"),
    (("증가", "향상", "증대", "상승", "증진"), "up"),
]


def proof_icon(items, i):
    """The pictogram of result i when it has no chart: its own, else by its unit (1.8초 is a clock, not the label's radar) or its
    words, never one a result before it already shows."""
    seen, name = [], "chart"
    for it in items[:i + 1]:
        unit = str(it.get("u") or "").strip() or re.sub(r"^.*\d\s*", "", str(it.get("big") or ""))
        fits = [n for pat, n in UNIT_ICONS if unit and n != "scale" and re.fullmatch(pat, unit)]
        fits += [n for table in (RESULT_ICONS, STEP_ICONS) for keys, n in table if any(w in f"{it.get('l') or ''} {it.get('big') or ''}" for w in keys)] + ["chart", "spark", "shield"]
        name = it.get("icon") or next((n for n in fits if n not in seen), "chart")
        if not it.get("bars"):
            seen.append(name)
    return name


def _shot(c, name, icons):
    """접종 is inoculating a culture, except in a vaccine patent, where it is an injection."""
    if "접종" in name and re.search("백신|예방접종", " ".join(str(c.get(k) or "") for k in ("title", "sub", "headline"))):
        return ["vaccine"] + [n for n in icons if n not in ("vaccine", "cell")]
    return icons


def tile_icons(c, tiles):
    """One pictogram or None per feature tile: only where its name, value or unit says which (not its note,
    whose words are about something next to it), and never twice in the scene."""
    out = []
    for t in tiles:
        name, unit = f'{t.get("l") or ""} {t.get("v") or ""}', re.sub(r"^.*\d\s*", "", str(t.get("v") or "")).rstrip("+↑↓ ")
        fits = [t["icon"]] if t.get("icon") else []
        by_unit = [n for pat, n in UNIT_ICONS if unit and n != "scale" and re.fullmatch(pat, unit)] + (["chart"] if unit == "배" else [])
        fits += [n for n in by_unit if n == "thermo"]  # a temperature is one whatever it is for
        fits += [n for keys, n in RESULT_ICONS if any(w in name for w in keys)] + by_unit
        fits += [n for text in (str(t.get("l") or ""), name) for keys, n in STEP_ICONS if any(w in text for w in keys)]
        fits = _shot(c, name, fits)
        out.append(next((n for n in fits if n not in out), None))
    return out


def draw(sel, t, dur=0.8, ease="power2.out"):
    """A pictogram's strokes (its .ic paths) drawn in from t."""
    return f'    tl.fromTo("{sel}", {{ strokeDasharray: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: {dur}, ease: "{ease}", stagger: 0.05 }}, {t:.2f});'


def tile_art(c, tiles):
    """tile_icons for a scene that shows all its tiles at once, where a card without a picture beside cards with one looks
    broken: a tick for a tile whose words name nothing, and [] (no pictures at all) when more than half would be ticks."""
    out = tile_icons(c, tiles)
    return [n or "check" for n in out] if 2 * sum(n is not None for n in out) >= max(2, len(out)) else []


def process_icons(c, steps=None):
    """The pictograms of a whole process, best first per step but never the same as the step before it
    (세척→건조→분쇄 kept three different icons; 수분 응축→응축수 낙하→자동 급수 were three water drops)."""
    out = []
    for st in (c["process"]["steps"] if steps is None else steps):
        ch = _icon_choices(c, st)
        out.append(ch[0] if len(ch) < 3 else next((x for x in ch if not out or x != out[-1]), ch[0]))  # nothing said but the hero (1단계, 2단계 …): it stays, no spark in between
    return out


def process_icon(c, st):
    """A process step's pictogram (never a placeholder arrow), chosen along the whole process so neighbouring steps
    differ: see process_icons."""
    steps = c.get("process", {}).get("steps") or []
    i = next((k for k, x in enumerate(steps) if x is st), None)
    if i is None:
        i = next((k for k, x in enumerate(steps) if x == st), None)
    return process_icons(c, steps)[i] if i is not None else _icon_choices(c, st)[0]


def step_icon(text, hero="spark"):
    for keys, name in STEP_ICONS:
        if any(k in text for k in keys):
            return name
    return hero


def _dims(path):
    """(width, height) of a PNG or JPEG, or None for anything else, including a truncated file."""
    try:
        return _dims_of(path)
    except (OSError, struct.error):
        return None


def _dims_of(path):
    with open(path, "rb") as f:
        head = f.read(26)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:2] != b"\xff\xd8":
            return None
        f.seek(2)
        while True:
            b = f.read(1)
            while b and b != b"\xff":
                b = f.read(1)
            while b == b"\xff":
                b = f.read(1)
            if not b:
                return None
            m = b[0]
            if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
                continue
            raw = f.read(2)
            if len(raw) < 2 or m in (0xD9, 0xDA):  # end of image or start of compressed scan before SOF
                return None
            ln = struct.unpack(">H", raw)[0]
            if ln < 2:  # the length includes its own two bytes
                return None
            if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                sof = f.read(5)
                if ln < 7 or len(sof) < 5:
                    return None
                h, w = struct.unpack(">xHH", sof)
                return w, h
            f.seek(ln - 2, 1)


def _page(fn):
    m = re.match(r"fig-p(\d+)-", fn)
    return int(m.group(1)) if m else 999


@functools.lru_cache(maxsize=None)
def _paper_crop(path):
    """(x, y, w, h) of the ink of a drawing on white paper, with a small margin, or None when there is little to cut."""
    import subprocess
    w, h = _dims(path)
    k = max(1, max(w, h) // 480)
    W, H = max(2, w // k), max(2, h // k)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={W}:{H}:flags=area,format=gray", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True)
    g = r.stdout
    if r.returncode or len(g) != W * H or sum(v > 225 for v in g) < 0.5 * len(g):  # a photo has no paper to cut
        return None
    ys = [y for y in range(H) if sum(v < 190 for v in g[y * W:(y + 1) * W]) >= 2]  # one dark dot is dust of the scan
    xs = [x for x in range(W) if sum(v < 190 for v in g[x::W]) >= 2]
    if not ys or not xs:
        return None
    m = max(4, round(0.02 * max(W, H)))
    x0, x1, y0, y1 = max(0, xs[0] - m), min(W, xs[-1] + 1 + m), max(0, ys[0] - m), min(H, ys[-1] + 1 + m)
    if (x1 - x0) * (y1 - y0) > 0.9 * W * H:
        return None
    return x0 * w // W, y0 * h // H, (x1 - x0) * w // W, (y1 - y0) * h // H


def _measured(c):
    """The figures the content gives positions on, as shares of the whole picture: these are never cropped."""
    sg = c.get("signature") if isinstance(c.get("signature"), dict) else {}
    return {str(c["proof"].get("figure") or ""), *re.findall(r"fig-p[\w-]+\.(?:jpg|png)", json.dumps(sg))}


def pick_figures(c, n=4):
    """Distinct figures worth showing, front-page drawing first, then spread evenly over the spec: the drawings and photos of
    the thing itself before the charts of its tests, which the proof scene has told already."""
    d = os.path.join(ROOT, "data", "patents", c["appno"])
    if not os.path.isdir(d):
        return []
    skip = c["proof"].get("figure") if c["proof"].get("kind") == "anatomy" else None
    seen, out, named, whole = set(), [], figtext.names(c["appno"], ROOT), _measured(c)
    if skip and os.path.exists(os.path.join(d, skip)):
        seen.add(hashlib.md5(open(os.path.join(d, skip), "rb").read()).hexdigest())  # the anatomy scene already shows it
    for fn in sorted((f for f in os.listdir(d) if f.startswith("fig-")), key=lambda f: (_page(f), f)):
        p = os.path.join(d, fn)
        if os.path.getsize(p) < 6000:
            continue
        h = hashlib.md5(open(p, "rb").read()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        if fn == skip:
            continue
        wh = _dims(p)
        if not wh or min(wh) < (150 if named.get(fn, {}).get("no") and max(wh) >= 480 else 220) or max(wh) / min(wh) > 3.6:
            continue
        box = _paper_crop(p) if fn not in whole else None
        if box:
            wh = box[2:]
        out.append({"file": fn, "page": _page(fn), "w": wh[0], "h": wh[1], "crop": box, **named.get(fn, {})})
    nos = {}
    for f in out:  # the front page's picture and its own sheet are one drawing in two formats: the larger one, in the first one's place
        if not (k := f.get("no") or f["file"]) in nos or f["w"] * f["h"] > nos[k]["w"] * nos[k]["h"]:
            nos[k] = {**f, "page": min(f["page"], nos.get(k, f)["page"])}
    if skip and (k := named.get(skip, {}).get("no")):
        nos.pop(k, None)
    out = list(nos.values())
    told = [f for f in out if f.get("no")]
    if len(told) >= min(n, 2):  # tables and formulas printed as pictures between the text are no drawings
        out = told
    if len(out) <= n:
        return out
    cited = set(re.findall(r"도\s?(\d+[a-z]?)", str(c.get("source") or "")))  # the charts the results are taken from, before the others
    tiers, keep = {}, []
    for f in out:
        r = f.get("rank", 2)
        tiers.setdefault(1.5 if r == 1 and f.get("no") in cited else 2.5 if r == 3 and figtext.diagram(f.get("desc")) else r, []).append(f)
    for r in sorted(tiers, reverse=True):
        tier, k = tiers[r], n - len(keep)
        if len(tier) > k:  # 도 4a and 도 4b are one drawing in two states: another number says more
            lone = [f for i, f in enumerate(tier) if not (no := re.match(r"(\d+)[a-z]", f.get("no") or "")) or all(not re.match(no[1] + "[a-z]", g.get("no") or "") for g in tier[:i])]
            tier = lone if len(lone) >= k else tier
        if len(tier) > k:
            if k == 1:  # the front page's own, else the one in the middle; a single picture is the first
                tier = tier[:1] if tier[0]["page"] == 1 or not keep else [tier[(len(tier) - 1) // 2]]
            else:
                tier = [tier[i] for i in sorted({round(i * (len(tier) - 1) / (k - 1)) for i in range(k)})]
        keep += tier
        if len(keep) >= n:
            break
    return [f for f in out if f in keep]


def lead_first(c, n=4):
    """pick_figures with the one for a cover in front: the thing itself, not the block diagram some front pages carry."""
    figs, lead = pick_figures(c, n), pick_figures(c, 1)
    return [f for f in figs if f in lead] + [f for f in figs if f not in lead]


def in_order(figs):
    """Drawings beside each other stand in the order of their numbers (도 2, 도 4, 도 5), not the front page's one first."""
    return sorted(figs, key=lambda f: (int(re.match(r"\d+", f["no"])[0]), f["no"])) if all(f.get("no") for f in figs) else figs


def row_figures(c):
    """The drawings of a scene that shows them side by side: three in a row stand larger than four in a square, unless they are strips."""
    figs = pick_figures(c, 4)
    return in_order(figs if len(figs) < 4 or sorted(f["w"] / f["h"] for f in figs)[1] > 2.7 else pick_figures(c, 3))


def copy_figures(c, out):
    """Copy every usable figure into <out>/assets/fig (templates pick 2, 3 or 4 of them, and the picks differ), without the
    paper around the ink."""
    import optscenes
    import shutil
    import subprocess
    figs = pick_figures(c, 99)
    os.makedirs(os.path.join(out, "assets", "fig"), exist_ok=True)
    for f in figs:
        src, dst = os.path.join(ROOT, "data", "patents", c["appno"], f["file"]), os.path.join(out, "assets", "fig", f["file"])
        box = f.get("crop")
        if not box or subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", "crop={2}:{3}:{0}:{1}".format(*box), "-frames:v", "1", "-q:v", "2", dst]).returncode:
            shutil.copy(src, dst)
    optscenes.write_ink(c, out)  # the anatomy drawing's lines, when it is shown as a blueprint
    return figs


def lone_tall(figs, H, pad, lo=380):
    """Width of a plate that hugs a lone drawing that is not wide (H: plate height, pad: its margin), or None when the
    scene has several drawings or a wide one. Such a drawing left most of a full-width plate empty."""
    if len(figs) != 1 or not figs[0].get("h") or figs[0]["w"] / figs[0]["h"] > 1.25:
        return None
    return max(lo, round((H - 2 * pad) * figs[0]["w"] / figs[0]["h"]) + 2 * pad)


def key_facts(c, box, line, label, cls, size=64):
    """The four key figures as a ruled list in `box` (x, y, w, h), beside a lone drawing: (html, css). line, label: colours."""
    from build import E, fit
    x, y, w, h = box
    lw = min(0.45 * w, 40 + 30 * max(len(ch["k"]) for ch in c["chips"][:4]))
    rows = "".join(f'<div class="kf"><small>{E(ch["k"])}</small><b class="{cls}" style="font-size: {fit(str(ch["v"]) + str(ch.get("u", "")), size, w - lw - 10)}px">'
                   f'{E(ch["v"])}<em>{E(ch.get("u", ""))}</em></b></div>' for ch in c["chips"][:4])
    return (f'<div style="position: absolute; left: {x:.0f}px; top: {y:.0f}px; width: {w:.0f}px; height: {h:.0f}px; display: flex; flex-direction: column">{rows}</div>',
            f"""
    .kf {{ flex: 1; display: flex; align-items: center; border-top: 2px solid {line}; white-space: nowrap; }}
    .kf:last-child {{ border-bottom: 2px solid {line}; }}
    .kf small {{ flex: 0 0 {lw:.0f}px; font-size: 30px; font-weight: 600; color: {label}; }}
    .kf b {{ font-weight: 800; letter-spacing: -0.03em; line-height: 1.2; }}
    .kf em {{ font-style: normal; font-size: 0.6em; margin-left: 6px; }}""")


def fig_boxes(k, x0, y0, W, H, gap=20):
    """Frame rectangles for k figures or steps: one wide, two or three columns, a 2×2 grid, or rows of three (the last centred)."""
    if k == 4:
        w, h = (W - gap) / 2, (H - gap) / 2
        return [(x0 + (i % 2) * (w + gap), y0 + (i // 2) * (h + gap), w, h) for i in range(4)]
    if k > 4:
        w, h = (W - 2 * gap) / 3, (H - gap) / 2
        return [(x0 + (i % 3 + (6 - k) / 2 * (i > 2)) * (w + gap), y0 + (i // 3) * (h + gap), w, h) for i in range(min(k, 6))]
    w = (W - (k - 1) * gap) / max(1, k)
    return [(x0 + i * (w + gap), y0, w, H) for i in range(k)]


# seconds into a scene when the style's cover hides the whole frame: the scene comes in then, in one step. Fading in from the
# start, it showed through the last one before the cover closed (dark scene, grey, cover, light scene in half a second)
COVERED = {"D": 0.25, "E": 0.24, "F": 0.14, "G": 0.27, "H": 0.29, "I": 0.26, "J": 0.0, "K": 0.24}
_ENTER = re.compile(r'tl\.fromTo\("#([\w-]+)-in", \{ opacity: 0, scale: 1\.02 \}, \{ opacity: 1, scale: 1, duration: 0\.4, ease: "power3\.out" \}, 0\);')


def add_transitions(out, style, slots, total, w, h, pal=None):
    """Write compositions/tx.html and mount it above every scene in index.html."""
    for _, f, st, _ in slots[1:] if style in COVERED else []:
        p, t = os.path.join(out, "compositions", f + ".html"), COVERED[style]
        page = open(p, encoding="utf-8").read()
        new = _ENTER.sub(lambda m: f'tl.fromTo("#{m[1]}-in", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.02, ease: "none" }}, {t}); '
                                   f'tl.fromTo("#{m[1]}-in", {{ scale: 1.02 }}, {{ scale: 1, duration: 0.5, ease: "power3.out" }}, {t});', page)
        if new != page:
            open(p, "w", encoding="utf-8").write(new)
    open(os.path.join(out, "compositions", "tx.html"), "w", encoding="utf-8").write(transitions(style, slots, total, w, h, pal))
    ip = os.path.join(out, "index.html")
    idx = open(ip, encoding="utf-8").read()
    if 'id="tx"' not in idx:
        host = (f'      <div id="tx" data-composition-id="tx" data-composition-src="compositions/tx.html" data-start="0" data-duration="{total}" '
                f'data-track-index="3" data-track-kind="graphics" data-width="{w}" data-height="{h}" style="z-index: 50"></div>\n')
        open(ip, "w", encoding="utf-8").write(idx.replace(AUDIO_MARK, host + AUDIO_MARK, 1))


def grain(opacity=0.07):
    """Static paper-grain layer (SVG turbulence), sits above the ground and below content."""
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/>"
           "<feColorMatrix values='0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 0.9 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>")
    return (f'<div class="wash" style="position: absolute; inset: 0; pointer-events: none; opacity: {opacity}; '
            f'background-image: url(&quot;data:image/svg+xml;utf8,{svg}&quot;)" data-layout-ignore></div>')


def _alpha(rgba_s, k):
    """Scale the alpha of an 'rgba(r, g, b, a)' string by k."""
    head, a = rgba_s.rsplit(",", 1)
    return f"{head}, {float(a.strip(' )')) * k:.3f})"


def blobs(sid, colors, d, seed=1):
    """Soft colour fields drifting slowly across the scene (finite tweens). Pure gradients, no CSS blur filter (costly per frame)."""
    import random
    rnd = random.Random(seed)
    html, js = "", []
    for i, col in enumerate(colors):
        x, y, s = rnd.randint(-200, 1500), rnd.randint(-200, 700), rnd.randint(520, 760)
        html += (f'<div class="{sid}-blob" id="{sid}-bl{i}" style="position: absolute; left: {x}px; top: {y}px; width: {s}px; height: {s}px; border-radius: 50%; '
                 f'background: radial-gradient(circle, {col} 0%, {_alpha(col, 0.4)} 40%, transparent 70%)" data-layout-ignore></div>')
        js.append(f'    tl.to("#{sid}-bl{i}", {{ x: {rnd.randint(-260, 260)}, y: {rnd.randint(-160, 160)}, scale: {rnd.uniform(0.85, 1.2):.2f}, duration: {d:.1f}, ease: "sine.inOut" }}, 0);')
    return html, js


def motes(sid, color, d, n=16, seed=7):
    """Small particles rising slowly — deterministic positions."""
    import random
    rnd = random.Random(seed)
    html, js = "", []
    for i in range(n):
        x, y, s = rnd.randint(60, 1860), rnd.randint(200, 1060), rnd.choice((6, 8, 10, 12))
        html += (f'<i class="{sid}-mt" id="{sid}-mt{i}" style="position: absolute; left: {x}px; top: {y}px; width: {s}px; height: {s}px; border-radius: 50%; '
                 f'background: {color}; opacity: {rnd.uniform(0.25, 0.6):.2f}" data-layout-ignore></i>')
        js.append(f'    tl.to("#{sid}-mt{i}", {{ y: -{rnd.randint(80, 220)}, x: {rnd.randint(-40, 40)}, duration: {d:.1f}, ease: "none" }}, 0);')
    return html, js


def particle_text(sel, t0, dur=2.6, color="#ffffff", cap=1700, spread=0.32):
    """JS for a scene timeline: the one-line text in `sel` (display: inline-block) assembles from a seeded particle cloud
    while the crisp DOM line wipes in behind the arriving front (technique from the registry's particle-text-dissolve).
    Targets are sampled from a raster of the element's own computed font, lazily once fonts are loaded; every frame is a
    pure function of timeline time, painted from the timeline's onUpdate."""
    return f"""    (() => {{
      const el = document.querySelector("{sel}"); const root = el.closest("[data-composition-id]");
      const cv = document.createElement("canvas"); cv.width = root.clientWidth || 1920; cv.height = root.clientHeight || 1080;
      cv.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;z-index:40";
      cv.setAttribute("data-layout-ignore", ""); root.appendChild(cv);
      const ctx = cv.getContext("2d"); let rows = null; let builtReady = false;
      const ready = () => !document.fonts || document.fonts.status === "loaded";
      const build = () => {{
        builtReady = ready(); rows = [];
        const cs = getComputedStyle(el); let x = 0, y = 0, n = el;
        while (n && n !== root) {{ x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; }}
        const off = document.createElement("canvas"); off.width = cv.width; off.height = cv.height;
        const oc = off.getContext("2d", {{ willReadFrequently: true }});
        oc.font = cs.fontStyle + " " + cs.fontWeight + " " + cs.fontSize + " " + cs.fontFamily;
        try {{ oc.letterSpacing = cs.letterSpacing === "normal" ? "0px" : cs.letterSpacing; }} catch (e) {{}}
        const m = oc.measureText(el.textContent); const asc = m.fontBoundingBoxAscent || parseFloat(cs.fontSize) * 0.8;
        const desc = m.fontBoundingBoxDescent || parseFloat(cs.fontSize) * 0.2;
        const left = x + (parseFloat(cs.paddingLeft) || 0) + Math.max(0, (el.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0) - m.width) * (cs.textAlign === "center" ? 0.5 : 0));
        const base = y + (el.offsetHeight - asc - desc) / 2 + asc;
        oc.textBaseline = "alphabetic"; oc.fillStyle = "#fff"; oc.fillText(el.textContent, left, base);
        const bx = Math.max(0, Math.floor(left - 20)), by = Math.max(0, Math.floor(y - 30));
        const bw = Math.min(cv.width - bx, Math.ceil(m.width + 40)), bh = Math.min(cv.height - by, Math.ceil(el.offsetHeight + 60));
        if (bw <= 0 || bh <= 0) return;
        const data = oc.getImageData(bx, by, bw, bh).data; const step = Math.max(3, Math.round(parseFloat(cs.fontSize) / 30));
        const cells = [];
        for (let yy = 0; yy < bh; yy += step) for (let xx = 0; xx < bw; xx += step) if (data[(yy * bw + xx) * 4 + 3] > 127) cells.push([bx + xx, by + yy]);
        let st = 0x9d1550f7; const rnd = () => {{ st = (Math.imul(1664525, st) + 1013904223) >>> 0; return st / 4294967296; }};
        const keep = cells.length > {cap} ? {cap} / cells.length : 1; const minD = Math.min(cv.width, cv.height);
        const x0 = bx, span = Math.max(1, bw);
        for (const [tx, ty] of cells) {{
          if (rnd() >= keep) continue;
          const at = Math.min(0.9, 0.2 + 0.62 * (tx - x0) / span + 0.05 * rnd()); const a = rnd() * Math.PI * 2;
          rows.push({{ tx, ty, at, travel: 0.18 + 0.1 * rnd(), fade: 0.05 + 0.04 * rnd(), off: (0.1 + {spread} * rnd()) * minD,
                       ox: Math.cos(a), oy: Math.sin(a), r: step * (0.35 + 0.4 * rnd()), dim: 0.55 + 0.45 * rnd() }});
        }}
      }};
      const clamp = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);
      const paint = () => {{
        const p = clamp((tl.time() - {t0}) / {dur});
        ctx.clearRect(0, 0, cv.width, cv.height);
        if (p <= 0 || p >= 1) return;
        if (!rows || (!builtReady && ready())) {{ if (!el.getClientRects().length || !el.offsetWidth) return; build(); }}
        const endC = clamp((1 - p) / 0.04); ctx.fillStyle = "{color}";
        for (const r of rows) {{
          const birth = Math.max(0, r.at - r.travel); const u = clamp((p - birth) / (r.at - birth)); if (u <= 0) continue;
          const alpha = clamp(u / 0.16) * (1 - clamp((p - r.at) / r.fade)) * r.dim * endC; if (alpha <= 0.002) continue;
          const dd = r.off * Math.pow(1 - u, 3); ctx.globalAlpha = alpha * 0.92;
          ctx.beginPath(); ctx.arc(r.tx + r.ox * dd, r.ty + r.oy * dd, r.r, 0, Math.PI * 2); ctx.fill();
        }}
        ctx.globalAlpha = 1;
      }};
      const prev = tl.eventCallback("onUpdate"); tl.eventCallback("onUpdate", () => {{ if (prev) prev(); paint(); }});
      tl.fromTo(el, {{ opacity: 0 }}, {{ opacity: 1, duration: {dur * 0.3:.2f}, ease: "power2.out" }}, {t0 + dur * 0.16:.2f});
      tl.fromTo(el, {{ clipPath: "inset(-30% 100% -30% 0%)" }}, {{ clipPath: "inset(-30% 0% -30% 0%)", duration: {dur * 0.76:.2f}, ease: "power1.inOut" }}, {t0 + dur * 0.18:.2f});
      tl.to({{}}, {{ duration: {dur:.2f} }}, {t0:.2f});
    }})();"""


def transitions(style, slots, total, w=1920, h=1080, pal=None):
    """Overlay composition that covers each scene boundary with a styled wipe."""
    cuts = [st for _, _, st, _ in slots][1:]
    if style == "G":
        body = ('<div id="tx-a" data-layout-allow-overflow style="position: absolute; top: 0; bottom: 0; left: 0; width: 100%; background: #0e0e0e"></div>'
                '<div id="tx-b" data-layout-allow-overflow style="position: absolute; top: 0; bottom: 0; left: 0; width: 100%; background: #d62f3a"></div>')
        js = ['    gsap.set("#tx-a, #tx-b", { xPercent: -101 });']
        for t in cuts:
            js += [f'    tl.set("#tx-a, #tx-b", {{ xPercent: -101 }}, {t - 0.1:.2f});',
                   f'    tl.to("#tx-b", {{ xPercent: 0, duration: 0.28, ease: "power3.in" }}, {t - 0.08:.2f});',
                   f'    tl.to("#tx-a", {{ xPercent: 0, duration: 0.28, ease: "power3.in" }}, {t + 0.0:.2f});',
                   f'    tl.to("#tx-b", {{ xPercent: 101, duration: 0.01 }}, {t + 0.29:.2f});',
                   f'    tl.to("#tx-a", {{ xPercent: 101, duration: 0.2, ease: "power3.out" }}, {t + 0.3:.2f});']
    elif style == "H":
        core, node = pal
        body = (f'<div id="tx-c" data-layout-allow-overflow style="position: absolute; left: {w / 2 - 1300}px; top: {h / 2 - 1300}px; width: 2600px; height: 2600px; border-radius: 50%; '
                f'background: radial-gradient(circle, #f4efe6 55%, {node} 62%, transparent 64%)"></div>')
        js = ['    gsap.set("#tx-c", { scale: 0, opacity: 1 });']
        for t in cuts:
            js += [f'    tl.set("#tx-c", {{ scale: 0, opacity: 1 }}, {t - 0.14:.2f});',
                   f'    tl.to("#tx-c", {{ scale: 1, duration: 0.42, ease: "power2.in" }}, {t - 0.12:.2f});',
                   f'    tl.to("#tx-c", {{ opacity: 0, duration: 0.2, ease: "power2.out" }}, {t + 0.3:.2f});']
    elif style == "A":  # keynote light sweep: a soft white band crosses the cut
        body = ('<div id="tx-s" data-layout-allow-overflow style="position: absolute; top: -20%; bottom: -20%; left: 0; width: 70%; '
                'background: linear-gradient(100deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.22) 45%, rgba(255,255,255,0.5) 50%, rgba(255,255,255,0.22) 55%, rgba(255,255,255,0) 100%)"></div>')
        # the band's bright centre rides the incoming scene's wipe edge (build.enter): same start, length and ease
        js = ['    gsap.set("#tx-s", { xPercent: -160, rotation: 8 });']
        for t in cuts:
            js += [f'    tl.set("#tx-s", {{ xPercent: -62 }}, {t - 0.02:.2f});',
                   f'    tl.to("#tx-s", {{ xPercent: 105, duration: 0.48, ease: "sine.inOut" }}, {t:.2f});',
                   f'    tl.to("#tx-s", {{ xPercent: 170, duration: 0.2, ease: "power1.out" }}, {t + 0.48:.2f});']  # leave the frame
    # the wipe panels wait outside the frame between cuts, so they are marked data-layout-allow-overflow (as A's band)
    elif style == "J":  # paper slide: a cream panel with an accent leading edge crosses the cut, right to left
        lead, paper = pal or ("#ff9f43", "#fff7e8")
        body = (f'<div id="tx-j" data-layout-allow-overflow style="position: absolute; top: 0; bottom: 0; left: 0; width: 104%; background: {paper}; '
                f'border-left: 28px solid {lead}; border-radius: 80px 0 0 80px"></div>')
        js = ['    gsap.set("#tx-j", { xPercent: 101 });']
        for t in cuts:
            js += [f'    tl.set("#tx-j", {{ xPercent: 101 }}, {t - 0.34:.2f});',
                   f'    tl.to("#tx-j", {{ xPercent: -2, duration: 0.32, ease: "power3.in" }}, {t - 0.32:.2f});',
                   f'    tl.to("#tx-j", {{ xPercent: -106, duration: 0.3, ease: "power3.out" }}, {t + 0.04:.2f});']
    elif style == "K":  # a huge cube rises past the camera: its top, then its two lit faces, then away overhead
        a, b = pal or ("#4f9bff", "#dcebf7")
        body = (f'<div id="tx-q" data-layout-allow-overflow style="position: absolute; left: 0; top: 0; width: 100%; height: 170%"><svg width="{w}" height="{h * 1.7:.0f}" viewBox="0 0 {w} {h * 1.7:.0f}" style="display: block">'
                f'<path d="M0 {h * .3:.0f}L{w / 2} 0L{w} {h * .3:.0f}L{w / 2} {h * .6:.0f}z" fill="{b}" /><path d="M0 {h * .3:.0f}L{w / 2} {h * .6:.0f}V{h * 1.7:.0f}L0 {h * 1.4:.0f}z" fill="{a}" />'
                f'<path d="M{w} {h * .3:.0f}L{w / 2} {h * .6:.0f}V{h * 1.7:.0f}L{w} {h * 1.4:.0f}z" fill="{a}" /><path d="M{w} {h * .3:.0f}L{w / 2} {h * .6:.0f}V{h * 1.7:.0f}L{w} {h * 1.4:.0f}z" fill="#0b1626" opacity="0.18" /></svg></div>')
        js = ['    gsap.set("#tx-q", { yPercent: 60 });']  # of its own height: 60 % = just under the frame
        for t in cuts:
            js += [f'    tl.set("#tx-q", {{ yPercent: 60 }}, {t - 0.12:.2f});',
                   f'    tl.to("#tx-q", {{ yPercent: -20, duration: 0.36, ease: "power3.in" }}, {t - 0.1:.2f});',
                   f'    tl.to("#tx-q", {{ yPercent: -102, duration: 0.34, ease: "power3.out" }}, {t + 0.26:.2f});']
    elif style == "D":  # mint wash: a pale panel rises with a rounded edge, then lifts away
        body = ('<div id="tx-m" data-layout-allow-overflow style="position: absolute; left: -5%; right: -5%; top: 0; height: 115%; background: #e8f3ec; border-radius: 0 0 50% 50% / 0 0 12% 12%"></div>')
        js = ['    gsap.set("#tx-m", { yPercent: 101 });']
        for t in cuts:
            js += [f'    tl.set("#tx-m", {{ yPercent: 101 }}, {t - 0.12:.2f});',
                   f'    tl.to("#tx-m", {{ yPercent: -8, duration: 0.36, ease: "power3.in" }}, {t - 0.1:.2f});',
                   f'    tl.to("#tx-m", {{ yPercent: -115, duration: 0.24, ease: "power3.out" }}, {t + 0.26:.2f});']
    elif style == "E":  # a slanted navy panel with a lit edge sweeps across (the dip through black went navy, grey, black, grey, white)
        a, b = pal or ("#4f7dff", "#9b6bff")
        body = (f'<div id="tx-k" data-layout-allow-overflow style="position: absolute; left: -20%; top: -2%; width: 140%; height: 104%; box-sizing: border-box; '
                f'background: linear-gradient(100deg, #0a1126, #121c3d); border-left: 16px solid {a}; border-right: 16px solid {b}"></div>')
        js = ['    gsap.set("#tx-k", { x: 0, xPercent: -110, skewX: -9 });']
        for t in cuts:
            js += [f'    tl.set("#tx-k", {{ xPercent: -110 }}, {t - 0.12:.2f});',
                   f'    tl.to("#tx-k", {{ xPercent: 0, duration: 0.34, ease: "power3.in" }}, {t - 0.1:.2f});',
                   f'    tl.to("#tx-k", {{ xPercent: 110, duration: 0.3, ease: "power3.out" }}, {t + 0.26:.2f});']
    elif style == "F":  # statement cuts: a quick dip through the deep navy of the style
        body = '<div id="tx-k" style="position: absolute; inset: 0; background: #0b1020"></div>'
        js = ['    gsap.set("#tx-k", { opacity: 0 });']
        for t in cuts:
            js += [f'    tl.to("#tx-k", {{ opacity: 1, duration: 0.16, ease: "power1.in" }}, {t - 0.02:.2f});',
                   f'    tl.to("#tx-k", {{ opacity: 0, duration: 0.3, ease: "power1.out" }}, {t + 0.16:.2f});']
    elif style in ("B", "C"):  # their scenes cut on their own; the overlay only carries the end fade
        body, js = "", []
    else:  # I
        body = ('<div id="tx-p" data-layout-allow-overflow style="position: absolute; left: 0; right: 0; top: 0; height: 100%; background: #f7f4ec">'
                '<div style="position: absolute; left: 0; right: 0; top: 0; height: 9px; border-top: 4px solid #121212; border-bottom: 1px solid #121212"></div></div>')
        js = ['    gsap.set("#tx-p", { yPercent: 101 });']
        for t in cuts:
            js += [f'    tl.set("#tx-p", {{ yPercent: 101 }}, {t - 0.08:.2f});',
                   f'    tl.to("#tx-p", {{ yPercent: 0, duration: 0.32, ease: "power3.in" }}, {t - 0.06:.2f});',
                   f'    tl.to("#tx-p", {{ yPercent: -101, duration: 0.22, ease: "power3.out" }}, {t + 0.28:.2f});']
    return f"""<template>
  <style>
    #tx-root {{ position: absolute; inset: 0; overflow: hidden; pointer-events: none; }}
  </style>
  <div id="tx-root" data-composition-id="tx" data-width="{w}" data-height="{h}">{body}<div id="tx-end" style="position: absolute; inset: 0; background: #000; opacity: 0"></div></div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    // each style's first line is its resting state, set at once with gsap.set: a zero-length tl.set at 0 does not render
    // while the playhead sits exactly at 0, so frame 0 (the thumbnail) showed the overlay un-hidden (hyperframes check)
{chr(10).join(js)}
    tl.to("#tx-end", {{ opacity: 1, duration: 0.8, ease: "power2.in" }}, {total - 0.85:.2f});
    tl.set({{}}, {{}}, {total});
    window.__timelines["tx"] = tl;
  </script>
</template>
"""
