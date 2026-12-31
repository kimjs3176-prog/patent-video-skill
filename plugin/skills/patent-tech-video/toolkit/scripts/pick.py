"""Pick the template that fits each patent, from what its content JSON says (no network, same content → same pick).

Usage: python -I -X utf8 tools/pick.py [--vertical] data/content/*.json     prints the pick, why, and the runner-up

produce.py picks this way when no template is given (--template auto, or "templates": ["auto"] in brief.json); --vertical or
"format": "9:16" picks among the 9:16 templates. In order:
  1. "template": "G" in the content JSON: a person's choice for that patent
  2. a signature block in the content: A, which plays it (written because the patent's structure is worth a scene of its own)
  3. the scores below: words of the title, sub and headline, then the shape of the data (drawing with parts, stated
     conditions, comparison bars) and the hero and palette the content's author chose
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import illust  # noqa: E402  the animals template J can draw
from visuals import is_value  # noqa: E402

WIDE, TALL = "AJHEDGIK", "CBF"  # also the order that settles equal scores
NAMES = {"A": "언팩·시그니처", "B": "카드뉴스", "C": "키네틱", "D": "그린 에디토리얼", "E": "네이비 에디토리얼", "F": "스테이트먼트",
         "G": "스위스 그리드", "H": "오가닉 소프트테크", "I": "뉴스룸 에디토리얼", "J": "일러스트 스토리", "K": "아이소메트릭",
         "L": "3D 분해도", "M": "3D 단면 투시", "N": "3D 디오라마"}  # L, M, N are made on request only: AUTO does not choose them (WIDE)

# (template, points, reason, words of the title / sub / headline)
WORDS = [(t, n, why, re.compile(rx)) for t, n, why, rx in (
    ("A", 7, "유전자·서열 판독", r"프라이머|염기서열|유전자|마커|PCR|LAMP|gRNA|DNA|RNA|벡터|형질전환|프로브"),
    ("A", 3, "장치·기계", r"장치|기계|기구|설비|건조기|수확기|파종기|선별기|분쇄기|이식기|트랙터|노즐"),
    ("J", 2, "누구나 아는 먹거리", r"떡|밥|국수|빵|맥주|막걸리|약주|탁주|소주|와인|김치|식초|두부|치즈|요구르트|요거트|주스|(?<![가-힣])죽(?![가-힣])|과자|만두"),
    ("H", 5, "건강·화장품 소재", r"화장료|화장품|미백|주름|피부|탈모|항산화|항염|항암|항비만|비만|당뇨|혈당|골다공|건강기능|기능성|숙취|인지\s?기능|기억력"),
    ("H", 4, "예방·치료 조성물", r"약학|의약|치료|예방|치과|의료|지혈|창상|봉합"),
    ("E", 5, "데이터·자동화", r"인공지능|(?<![A-Za-z])AI(?![A-Za-z])|딥러닝|머신러닝|기계학습|영상|데이터|빅데이터|드론|무인기|로봇|자율주행|플랫폼|프로그램|"
                       r"모니터링|예측|스마트|사물인터넷|IoT|원격"),
    ("E", 2, "시스템", r"시스템|센서|제어"),
    ("D", 5, "친환경 재배·토양", r"토양|비료|퇴비|액비|시비|방제|병해|해충|식물병|살충|살균제|제초|농약|친환경|유기농|온실가스|탄소|재배|육묘|녹화|정화|미생물제|생육|착색|수확량|과실"),
    ("K", 5, "시설·설비·유통", r"온실|비닐하우스|식물공장|스마트팜|축사|돈사|계사|저장고|컨테이너|플랜트|물류|유통|집하|보관시설|정화조|사일로"),
    ("G", 2, "제조·가공 공정", r"제조|가공|생산|추출|건조방법|공정"),
    ("I", 5, "신품종·시험 결과", r"신품종|품종|육종|교배|계통"),
    ("I", 3, "평가·분석 방법", r"평가|분석|검정|측정\s?방법|정량"))]
FAMILIAR = {"rice": "쌀·곡물", "bowl": "음식", "beer": "술", "cup": "음료", "mushroom": "버섯", "fish": "수산물", "animal": "가축", "bee": "꿀벌",
            "bread": "빵", "milk": "우유", "egg": "달걀", "meat": "고기", "sausage": "소시지", "apple": "과일", "carrot": "채소"}


def facts(c):
    """The shape of the data: (drawing with parts?, steps with a stated value, steps, comparison bars)."""
    pr = c.get("proof") or {}
    steps = (c.get("process") or {}).get("steps") or []
    return (pr.get("kind") == "anatomy", sum(is_value(s.get("big")) for s in steps), len(steps),
            sum(len(i.get("bars") or []) for i in pr.get("items") or []))


def scores(c):
    """{template: (points, [reasons])} over the 16:9 templates."""
    out = {t: [0, []] for t in WIDE}

    def add(t, n, why):
        out[t][0] += n
        out[t][1].append((n, why))
    head = " ".join(str(c.get(k) or "") for k in ("title", "sub", "headline")).replace("|", "")
    for t, n, why, rx in WORDS:
        if rx.search(head):
            add(t, n, why)
    parts, valued, _, bars = facts(c)
    if parts:
        add("A", 4, "부품 도면")
    if c.get("hero") == "pig" or c.get("hero") in illust.ANIMAL_HEROES and illust.species(c):  # as illust.cast: silk or lard as a material is no animal film
        add("J", 3 if out["H"][0] else 5, "동물이 주인공")  # a medicine made from an animal is no film about the animal
    elif c.get("hero") in FAMILIAR:
        add("J", 5 if c["hero"] in ("mushroom", "fish") else 3 if c["hero"] == "bee" and out["H"][0] else 4, f"그림으로 보이는 소재({'곤충' if c['hero'] == 'bee' else FAMILIAR[c['hero']]})")
    if isinstance(c.get("illust"), dict) and c["illust"]:
        add("J", 6, "illust 지정")
    if valued >= 3:
        add("G", 3, f"조건 수치 {valued}단계")
    if bars >= 5:
        add("I", 1, f"비교 막대 {bars}개")
    pal, hero = c.get("palette"), c.get("hero")
    machine = next(rx for _, _, why, rx in WORDS if why == "장치·기계")
    if pal == "violet" and (out["H"][0] or not machine.search(head)):  # a grape sorter in grape violet is no bio-material
        add("H", 4, "바이오·기능성 분야")
    if hero in ("cell", "capsule"):
        add("H", 2, "세포·기능성 소재")
    if hero in ("chip", "sensor", "drone", "phone", "camera", "wifi"):
        add("E", 2, "센서·소프트웨어")
    if pal == "green" or hero in ("leaf", "sprout", "seed", "apple", "carrot", "flower", "tree"):
        add("D", 2, "작물·재배 분야")
    return {t: (n, [w for _, w in sorted(why, key=lambda x: -x[0])]) for t, (n, why) in out.items()}


def pick(c, vertical=False):
    """(template, reason, runner-up or None) for one content."""
    pool = TALL if vertical else WIDE
    own = str(c.get("template") or "").upper()
    own = {"S": "A"}.get(own, own)
    if own and own in pool:
        return own, "콘텐츠에서 지정", None
    if vertical:
        parts, valued, n, bars = facts(c)
        if valued >= 3 and not parts:
            return "C", f"수치가 이어지는 공정({valued}단계)", "B"
        if parts or n >= 5 or bars >= 4:
            return "B", "부품·단계 설명이 많음", "C"
        return "F", "메시지 중심(수치·단계가 적음)", "B"
    if isinstance(c.get("signature"), dict) and c["signature"]:
        return "A", "시그니처 장면 있음", None
    sc = scores(c)
    rank = sorted(pool, key=lambda t: (-sc[t][0], pool.index(t)))
    if not sc[rank[0]][0]:
        return "A", "뚜렷한 분야 특징 없음(기본)", None
    return rank[0], " · ".join(sc[rank[0]][1][:3]), rank[1] if sc[rank[1]][0] else None


def main(args):
    vertical = "--vertical" in args
    paths = [a for a in args if a != "--vertical"]
    if not paths or any(a.startswith("-") for a in paths):
        sys.exit("usage: python -I -X utf8 tools/pick.py [--vertical] data/content/<file>.json [...]")
    count, bad = {}, 0
    for p in paths:
        try:
            c = json.load(open(p, encoding="utf-8"))
            t, why, second = pick(c, vertical)
        except Exception as e:  # validate.py says what is wrong with it
            print(f"{os.path.basename(p)}: 읽지 못함 ({type(e).__name__}: {e})")
            bad += 1
            continue
        count[t] = count.get(t, 0) + 1
        print(f"{os.path.basename(p)[:-5]}  {t} {NAMES[t]} - {why}" + (f" (다음 후보 {second})" if second else "") + f"  | {str(c.get('title', ''))[:40]}")
    print("합계: " + " · ".join(f"{t} {n}건" for t, n in sorted(count.items())))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
