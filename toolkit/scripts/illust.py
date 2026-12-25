"""Template J's illustration kit: flat vector scenery, subjects and people drawn here as SVG (no outside artwork), each
moving part in a group of its own so GSAP can rig it.

Every function takes p, the id prefix (the scene id: j1, j2, …), because all scenes end up in one document and an SVG
gradient or part id must not repeat across them. Drawings use their own local coordinates; place() puts one on the stage
by its anchor (the point it stands on). Rotations use svgOrigin in the part's local coordinates (the coordinates of the
group it is drawn in): a stage-coordinate pivot swung the cow's tail upward in the first test.

Motion follows plain illustration-animation habits: things arrive by a scale pop with a little overshoot (back ease),
loose ends (tails, leaves, stalks) swing more and on their own beat, travel goes along an arc (a hop), eyes blink by
scaleY, and characters only breathe between actions. Loops are yoyo tweens with an odd, finite repeat count, so they end
at rest and every frame is the same on every render.
"""

import math
import random
import re

WORLDS = ("farm", "field", "greenhouse", "forest", "sea", "home", "smartfarm", "brewery", "factory", "kitchen", "lab", "winter")
ANIMALS = ("cow", "dairy", "pig", "chicken", "duck", "goat", "horse", "dog", "cat", "bee", "silkworm", "larva", "boar")
SUBJECTS = ANIMALS + ("rice", "wheat", "plant", "tree", "fruit", "drone", "tractor", "mushroom", "fish", "beer", "box", "bowl", "tteok", "flask",
                      "kimchi", "jar", "tea", "juice", "bread", "strawberry", "tomato", "pepper", "cabbage",
                      "citrus", "pear", "peach", "persimmon", "plum", "grape", "melon", "watermelon", "ginseng", "potato", "trap", "meter",
                      "tunnel", "snowtunnel", "cream", "pills", "sack", "machine", "dna", "petri", "sprayer", "truck", "flower", "meat", "sausage", "turbine")
PEOPLE = ("farmer", "researcher")
INDOOR = ("home", "smartfarm", "brewery", "factory", "kitchen", "lab")
GROUND = 780  # stage y where the floor / ground starts
FLOOR = 1210  # the drawings run on below the 1080 px frame: with captions on, the scene is lifted and the ground still fills the foot


# hero icon (content "hero") -> the world, subject and person of the story; content "illust" overrides any of the three
# (the patent's field: livestock, rice and field crops, horticulture, forest products, fisheries, home devices, smart
# farming, brewing, food processing, cooking, bio/lab)
_CAST = [
    (("animal", "meat"), ("farm", "cow", "farmer")),
    (("pig",), ("farm", "pig", "farmer")),
    (("milk",), ("farm", "dairy", "farmer")),
    (("egg", "feather"), ("farm", "chicken", "farmer")),
    (("drone",), ("field", "drone", "farmer")),
    (("tractor",), ("field", "tractor", "farmer")),
    (("apple",), ("field", "fruit", "farmer")),
    (("rice", "seed", "sun", "water", "spray", "map"), ("field", "rice", "farmer")),
    (("sprout", "leaf", "bee", "carrot", "flower"), ("greenhouse", "plant", "farmer")),
    (("mushroom",), ("forest", "mushroom", "farmer")),
    (("tree",), ("forest", "tree", "farmer")),
    (("fish",), ("sea", "fish", "farmer")),
    (("pot", "home"), ("home", "plant", "researcher")),
    (("sensor", "chip", "fan", "snow", "drop", "phone", "camera", "wifi", "solar", "bulb"), ("smartfarm", "plant", "researcher")),
    (("beer", "cup"), ("brewery", "beer", "researcher")),
    (("factory", "box", "gear", "bottle", "coins", "truck", "recycle", "filter"), ("factory", "box", "researcher")),
    (("bowl", "cookpot", "fork", "bread"), ("kitchen", "bowl", "researcher")),
]
_DRONE = re.compile("드론|무인 ?비행|무인 ?항공|무인기")
_ORCHARD = re.compile("과수|과원|사과|배나무|감귤|복숭아|자두|매실|단감|감나무|포도")
# what a food or a greenhouse patent makes or grows, when its name says it. A food word counts only for a hero that stands for food;
# short names are matched with what may precede or follow them (자동차, 차광, 떡갈나무, 빵빵)
_FOOD = [(re.compile(k), v) for k, v in (
    ("김치|깍두기|동치미", ("kitchen", "kimchi", "researcher")),
    ("된장|고추장|쌈장|간장(?!애|염|독)|장류|청국장|메주|장아찌|젓갈|액젓|식초|발효장", ("kitchen", "jar", "researcher")),
    ("막걸리|탁주|약주|청주(?!시)|증류식 ?소주|전통주|누룩", ("brewery", "jar", "researcher")),
    ("(?<![가-힣])떡(?!갈|잎)|가래떡|찰떡|설기|인절미|절편|송편", ("kitchen", "tteok", "researcher")),
    ("녹차|홍차|커피|꽃차|잎차|허브차|침출차|전통차|발효차|티백", ("kitchen", "tea", "researcher")),
    ("소시지|소세지|콩 ?고기|식물성 ?고기|대체육", ("kitchen", "sausage", "researcher")),  # often made without meat: no cut of meat beside it
    ("(?<![가-힣])햄(?![가-힣]*버거|스터)|베이컨|육포|육가공|육제품|(?:(?<![가-힣])소|돼지|닭|오리|양념|건조) ?고기|배양육|돈육|우육|(?<![가-힣])(?:한우|돈)(?:육|고기)|식육|숙성육|돈가스|떡갈비|스테이크|패티", ("kitchen", "meat", "researcher")),
    ("음료|주스|스무디|두유|식혜|에이드|착즙", ("kitchen", "juice", "researcher")),
    ("식빵|제빵|베이커리|(?<![가-힣])빵|쌀빵|케이크|카스텔라", ("kitchen", "bread", "researcher")))]
_FOOD_HEROES = ("bowl", "cookpot", "fork", "bread", "cup", "beer", "bottle", "meat", "sausage")
_CROP = [(re.compile(k), v) for k, v in (("딸기", "strawberry"), ("토마토", "tomato"), ("(?<!후)고추(?!장|냉이|잠자리)|파프리카|피망", "pepper"), ("배추|양배추|김장채소", "cabbage"),
    ("(?<![가-힣])(?:참외|멜론)", "melon"), ("수박", "watermelon"), ("인삼|수삼|새싹삼|홍삼|산양삼|묘삼|도라지|더덕", "ginseng"), ("감자(?!탕|칩)|고구마", "potato"),
    ("국화|장미|백합|카네이션|거베라|튤립|프리지아|호접란|심비디움|화훼|절화(?!제)|분화(?=[ ,·의용]|$)", "flower"))]
# what hangs in the orchard; no name, or an apple: the tree with red fruit
_FRUIT = [(re.compile(k), v) for k, v in (
    ("사과", "fruit"), ("감귤|귤(?=[ ,·의을]|$)|유자|한라봉|만감류|레몬|오렌지", "citrus"), ("(?<![가-힣])배(?=[ ,·의]|나무|즙|과실|$)", "pear"), ("복숭아(?!순나방)", "peach"),
    ("단감|감나무|곶감|떫은 ?감|홍시", "persimmon"), ("자두|매실", "plum"), ("포도(?!당|상구균)", "grape"))]
# insects that are not kept for silk or honey: pests at a trap, larvae that eat what is left over; and game caught in the hills
_INSECT = [(re.compile(k), v) for k, v in (
    ("나방 ?유충(?= ?(?:대량 ?)?사육)|동애등에|굼벵이|꽃벵이|밀웜|갈색거저리|귀뚜라미|식용 ?곤충|유충", ("farm", "larva", "farmer")),
    ("해충|나방|노린재|멸구|총채벌레|진딧물|초파리|트랩|유인제|곤충", ("field", "trap", "farmer")))]
_PEST_WATCH = re.compile("해충.{0,12}(?:예찰|포집|포획|감시|모니터링|트랩)|(?:곤충|유인) ?트랩")
_METER = re.compile("(?:측정|계측|분석|진단|검출|판별|검사|탐지|감지)(?:기기|기구|기(?![가-힣])|(?:용 ?)?(?: ?장치| ?키트| ?센서))|수분계|당도계|염도계|경도계|조도계|온습도계|토양 ?센서")
_FIELD_WORK = re.compile("휴대|현장|포장|노지|논|밭|토양|작물|곡물|종자|유채|벼|콩|옥수수|밀(?=[ ,·의]|$)|보리|농경지")
# the product itself, for a hero that only says "a lab", "a factory" or "a device" (first rule that matches wins)
_MACHINE = re.compile("장치|시스템|기계|설비|급이기|살포기|건조기|분쇄기|수확기|제조기|키트")
_GENES = re.compile("유전자|프라이머|마커|핵산|염기서열|벡터|형질 ?전환|게놈|유전체|분자 ?표지")
_TESTS = re.compile("진단|검출|판별")
_VINYL = re.compile("비닐 ?하우스|시설 ?하우스|(?<![가-힣])온실(?!가스)|유리 ?온실|하우스(?=[ ,·의용]|$)")
_COLD = re.compile("탑차|(?:냉장|냉동|축냉식?|저온) ?(?:컨테이너|차량|수송|유통|운송)|운반 ?차(?=[ ,·의용량]|$)|수송 ?차|트럭|콜드 ?체인")
_SNOW = re.compile("(?<![가-힣])눈 ?(?:제거|치우)|제설|적설|폭설|강설")
_LARVA = re.compile("동애등에|굼벵이|꽃벵이|밀웜|갈색거저리")
_SKIN = re.compile("화장료|화장품|미백|주름|피부|보습|아토피|여드름|탈모|발모|자외선 ?차단")
_HEALTH = re.compile("건강 ?기능 ?식품|건강 ?식품|약학 ?조성물|약학적|치료|예방용|면역|항암|항염|항산화|항당뇨|당뇨|비만|혈당|혈압|혈행|콜레스테롤|숙취|기억력|인지 ?기능|치매|관절|골다공|간 ?(?:기능|보호|손상)")
_BAGGED = re.compile("비료|퇴비|상토|배양토|(?<![가-힣])액비|토양 ?개량|사료|유박|부숙")
_HERD = re.compile("사료|대용유|유방염|유두|송아지|자돈|새끼|가축|설사|백신|생균제|사육")
_AGRO = re.compile("농약|방제|살충|살균제|병해|병원균|해충|제초|작물|탄저|역병|흰가루|잎마름|풋마름")
_SPRAYED = re.compile("농약|방제|살충|살균|제초|세정|세척제|소독|탈취|기피제|항균제")
_STRAIN = re.compile("균주|미생물|유산균|바실러스|락토바실러스|슈도모나스|스트렙토마이세스|효모|곰팡이|배양|발효제|생균제|효소|(?:식중독|유해|병원)균")
_WORKS = re.compile("장치|시스템|기계|설비|로봇|급이기|살포기|건조기|분쇄기|수확기|선별기|파쇄기|제조기|탈곡기|세척기|포장기|가공기|이송기")
_MUSHROOM = re.compile("버섯|균상")
_GAME = re.compile("멧돼지|고라니|야생 ?동물|유해 ?조수|포획(?=장|틀|트랩| 장치)")
_WOODS = re.compile("소나무|재선충|하늘소(?=[ ,·의용]|$)|산림|임목|잣나무|편백|참나무|숲가꾸기|산불|벌목|임도")
_DRY = re.compile("보리|호밀|귀리|(?<![가-힣])밀(?=[ ,·의]|$)|유색밀|통밀|우리밀|잡곡|수수|기장|메밀|(?<![가-힣])조(?=[ ,·의])|손가락조")
_PADDY = re.compile("(?<![가-힣])벼|쌀|논(?=[ ,·의에]|$)")
_WIND = re.compile("풍력 ?발전|해상 ?풍력|풍력 ?단지|풍력 ?터빈")
_BARN = re.compile("축사|우사(?=[ ,·의용]|$)|돈사|계사(?=[ ,·의용]|$)|양돈장|양계장|가축 ?분뇨|축분|목장|발정|승가|착유|포유기|(?:한우|젖소|육우|송아지|모돈|자돈|육계|산란계)(?! ?(?:고기|육|뼈|사골|곰탕|사료))")
ANIMAL_HEROES = ("animal", "bee", "pig", "milk", "egg", "feather", "meat")
# such a hero says livestock or insect, not always which: the species named first in the title (then in the subtitle, the
# headline) decides. Short names that hide in other words (말랑, 한 개의, 벌크, 오리피스) are matched with what may follow or precede them
_SPECIES = [(re.compile(k), v) for k, v in (
    ("젖소|낙농|착유|유우|원유", ("farm", "dairy", "farmer")),
    ("한우|육우|비육우|송아지|(?<![가-힣])소(?=[ ,·의용]|$)", ("farm", "cow", "farmer")),
    ("돼지|양돈|자돈|모돈|비육돈|돈사", ("farm", "pig", "farmer")),
    ("닭|양계|육계|산란계|병아리|계란|달걀|계사|가금", ("farm", "chicken", "farmer")),
    ("(?<![가-힣])오리(?!피스|엔|지널|진|온)", ("farm", "duck", "farmer")),
    ("염소|산양|면양", ("farm", "goat", "farmer")),
    ("경주마|승마용|승마장|재활승마|마필|망아지|제주마|(?<![가-힣0-9])말(?=의 | 사료|용 )", ("farm", "horse", "farmer")),
    ("고양이|반려묘|애묘", ("home", "cat", "researcher")),
    ("반려견|애견|강아지|반려동물|애완동물|(?<![가-힣])펫|(?<![가-힣0-9])개(?= 사료|용 )", ("home", "dog", "researcher")),
    ("꿀벌|봉독|프로폴리스|로열젤리|벌통|벌집|양봉|벌꿀|봉군|수정벌|뒤영벌|(?<![가-힣])벌(?=[ ,·의용]|$)", ("forest", "bee", "farmer")),
    ("누에|양잠|잠사", ("farm", "silkworm", "farmer")))]


def species(c):
    """The (world, subject, person) of the animal the content names, or None."""
    for key in ("title", "sub", "headline"):
        t = str(c.get(key) or "").replace("|", "")
        hits = [(m.start(), v) for k, v in _SPECIES if (m := k.search(t))]
        if hits:
            return min(hits)[1]
    return None


# no hero match: the signature type (template S's structure, when the content has one) still says what kind of patent it is
_BY_TYPE = {"lineage": ("greenhouse", "plant", "farmer"), "loop": ("smartfarm", "plant", "researcher"),
            "journey": ("factory", "box", "researcher")}


def seed(c):
    """A per-patent number, so two patents in the same world get different skies, clouds and trees."""
    digits = "".join(ch for ch in str(c.get("appno", "")) if ch.isdigit())
    return int(digits[-9:] or 0)


def cast(c):
    hero = c.get("hero", "")
    typ = (c.get("signature") or {}).get("type", "") if isinstance(c.get("signature"), dict) else ""
    w, s, p = next((v for keys, v in _CAST if hero in keys), _BY_TYPE.get(typ, ("lab", "flask", "researcher")))
    if hero in ANIMAL_HEROES:
        w, s, p = species(c) or (w, s, p)
    named = hero in ANIMAL_HEROES and species(c)
    text = " ".join(str(c.get(k) or "") for k in ("title", "sub", "headline")).replace("|", "")
    if w == "field" and s == "rice":  # a hero of field work in general: the words say what stands in the field
        s = "drone" if _DRONE.search(text) else "fruit" if _ORCHARD.search(text) else s
    def first(rules):  # the name that comes first in the text
        return min(((m.start(), i, v) for i, (k, v) in enumerate(rules) if (m := k.search(text))), default=(0, 0, None))[2]
    if hero in ("animal", "pig") and _GAME.search(text):
        w, s, p = "forest", "boar", "farmer"
    elif hero in ("animal", "bee") and not named:
        w, s, p = first(_INSECT) or (w, s, p)
    if hero in _FOOD_HEROES and not (hero == "meat" and re.search("사료|급여|사육|품종|판별|진단", text)):  # meat made better by the feed: the animal
        w, s, p = first(_FOOD) or (w, s, p)
    elif s == "fruit":
        s = first(_FRUIT) or s
        if (k := first(_CROP)) and s == "fruit" and not _FRUIT[0][0].search(text):  # a fruit that grows on the ground, not on a tree
            w, s = "greenhouse", k
    elif s == "plant" and w in ("greenhouse", "smartfarm") or s == "rice" and hero != "rice":
        if (k := first(_CROP)) or w != "smartfarm":
            s = k or s
        elif k := first(_FRUIT):  # a sensor or a sorter for grapes: the vine it stands for, outdoors
            w, s = "field", k
    if w in ("smartfarm", "factory") and s in ("plant", "box") and _MUSHROOM.search(text):  # a grower's or a cleaner's machine for mushrooms
        w, s = "forest", "mushroom"
    if s in ("flask", "plant", "box") and w in ("lab", "smartfarm", "factory") and _METER.search(text):  # the instrument itself, out where it is used
        w, s = "field" if _FIELD_WORK.search(text) else "lab" if w == "factory" else w, "meter"
    if s in ("flask", "plant", "box") and hero not in ANIMAL_HEROES:
        kept = species(c)
        made = not (_MACHINE.search(text) or _GENES.search(text) or _TESTS.search(text))
        if _LARVA.search(text):
            w, s, p = "farm", "larva", "farmer"
        elif s == "box" and _COLD.search(text):
            w, s, p = "field", "truck", "farmer"
        elif _VINYL.search(text) and (w in ("smartfarm", "factory", "home", "lab") or _MACHINE.search(text)):
            w, s, p = ("winter", "snowtunnel", "farmer") if _SNOW.search(text) else ("field", "tunnel", "farmer")
        elif made and kept and _HERD.search(text):  # a feed or a remedy for a named animal: the animal
            w, s, p = kept
        elif made and _SKIN.search(text):
            w, s, p = "lab", "cream", "researcher"
        elif made and _HEALTH.search(text):
            w, s, p = "lab", "pills", "researcher"
        elif made and _BAGGED.search(text):
            w, s, p = "field", "sack", "farmer"
        elif made and _SPRAYED.search(text):
            w, s, p = "greenhouse" if _AGRO.search(text) else "lab", "sprayer", "farmer" if _AGRO.search(text) else "researcher"
        elif _GENES.search(text) and (hero in ("dna", "cell") or not _MACHINE.search(text)):
            w, s = "lab", "dna"
        elif _STRAIN.search(text) and not _MACHINE.search(text):
            w, s = "lab", "petri"
        elif s in ("box", "flask") and _WORKS.search(text):
            w, s = "factory", "machine"
    if s in ("fish", "box", "flask", "machine", "plant", "meter") and _WIND.search(text):  # what guards or runs a wind turbine: the turbine
        w, s = "sea" if re.search("해상|해양|바다", text) else "field", "turbine"
    if (s == "rice" or hero in ("spray", "leaf", "sprout") and s in ("plant", "sprayer")) and _WOODS.search(text):  # a pest of the pines is fought in the woods
        w, s = "forest", "tree"
    if w in ("smartfarm", "factory") and _BARN.search(text):  # a barn's fan, filter or sensor belongs in the barn, not among lettuce
        w, s, p = species(c) or ("farm", "cow", "farmer")
    elif w == "smartfarm" and _PEST_WATCH.search(text):  # a camera or a sensor that counts insects hangs on the trap
        w, s, p = "field", "trap", "farmer"
    if s == "rice" and _DRY.search(text) and not _PADDY.search(text):  # barley and millet stand on dry soil
        s = "wheat"
    o = c.get("illust") if isinstance(c.get("illust"), dict) else {}
    w = o.get("world", w) if o.get("world") in WORLDS else w
    s = o.get("subject", s) if o.get("subject") in SUBJECTS else s
    p = o.get("person", p) if o.get("person") in PEOPLE else p
    return w, s, p


def rep(d, period):
    """An odd repeat count for a yoyo loop of the given half-period that fits in d seconds (ends where it began)."""
    n = max(1, int(d / period) - 1)
    return n if n % 2 else n - 1 if n > 1 else 1


def loop(sel, props, origin, period, t0, d, ease="sine.inOut"):
    if d < period * 2:
        return ""
    o = f', svgOrigin: "{origin}"' if origin else ""
    return f'    tl.to("{sel}", {{ {props}{o}, duration: {period}, ease: "{ease}", yoyo: true, repeat: {rep(d, period)} }}, {t0:.2f});'


def pop(sel, origin, t, d=0.7, ease="back.out(1.7)", start=0):
    return (f'    tl.fromTo("{sel}", {{ scale: {start}, opacity: 0, svgOrigin: "{origin}" }}, '
            f'{{ scale: 1, opacity: 1, svgOrigin: "{origin}", duration: {d}, ease: "{ease}" }}, {t:.2f});')


def place(inner, anchor, x, y, s, gid):
    """inner drawn around anchor (ax, ay) in local units, stood at stage (x, y) at scale s. The outer group (gid) carries
    no transform of its own, so entrances can animate it from the stage point (x, y)."""
    ax, ay = anchor
    return f'<g id="{gid}"><g transform="translate({x - ax * s:.1f} {y - ay * s:.1f}) scale({s:.3f})">{inner}</g></g>'


# ------------------------------------------------------------------------------------------------------------- worlds
def _clouds(p, pts):
    out = ""
    for i, (x, y, k) in enumerate(pts):
        out += (f'<g id="{p}-cl{i}" opacity="0.92"><g transform="translate({x} {y}) scale({k})">'
                '<ellipse cx="0" cy="0" rx="90" ry="34" fill="#fff"/><ellipse cx="-44" cy="-14" rx="44" ry="34" fill="#fff"/>'
                '<ellipse cx="34" cy="-26" rx="52" ry="44" fill="#fff"/></g></g>')
    return out


def _tree(x, y, k=1.0, a="#7fae5a", b="#6a9a49", c="#93c06a"):
    return (f'<g transform="translate({x} {y}) scale({k})"><rect x="-12" y="-120" width="24" height="124" rx="8" fill="#8a5a36"/>'
            f'<circle cx="0" cy="-160" r="80" fill="{a}"/><circle cx="-46" cy="-126" r="50" fill="{b}"/><circle cx="48" cy="-130" r="54" fill="{c}"/></g>')


SKIES = (("#8fcde4", "#d9eef0", "#f6f1df"), ("#f2b88a", "#f8dcc0", "#fbefdc"), ("#a6c8f0", "#e3ecf7", "#f4f1e8"))


# the green country under snow: grass, hills, tree crowns, the glow of the sun
SNOWED = (("#bcdca0", "#e3ecf4"), ("#a8d18a", "#d6e2ee"), ("#9ccb72", "#f4f8fc"), ("#7fb35c", "#d9e4ef"), ("#b0d68a", "#ffffff"), ("#7fae5a", "#e9f1f8"), ("#6a9a49", "#cbdae8"),
          ("#93c06a", "#f8fbfe"), ("#fff1bf", "#fffaf0"), ("#ffe39a", "#ffffff"))


def _pine(x, y, k, a="#4f8a5b", b="#3f7a4d"):
    return (f'<g transform="translate({x} {y}) scale({k:.2f})"><rect x="-9" y="-40" width="18" height="44" fill="#7a5232"/>'
            f'<path d="M0 -250 L70 -130 L40 -130 L90 -40 L-90 -40 L-40 -130 L-70 -130 Z" fill="{a}"/>'
            f'<path d="M0 -250 L-70 -130 L-40 -130 L-90 -40 L0 -40 Z" fill="{b}"/></g>')


VAN = 700  # y of the vanishing point of rows that run away from us (x = 960)


def _bed(q, half, col, top, step=400):
    """Row q of a planted field, seen from its end: a wedge from the horizon to the foot of the picture."""
    f = lambda y, o: 960 + (q + o) * step * (y - VAN) / (FLOOR - VAN) * 1.9
    y0, y1 = GROUND + 8, FLOOR
    return (f'<path d="M{f(y0, -half):.0f} {y0} L{f(y0, half):.0f} {y0} L{f(y1, half):.0f} {y1} L{f(y1, -half):.0f} {y1} Z" fill="{col}"/>'
            f'<path d="M{f(y0, -half * 0.6):.0f} {y0} L{f(y0, half * 0.6):.0f} {y0} L{f(y1, half * 0.6):.0f} {y1} L{f(y1, -half * 0.6):.0f} {y1} Z" fill="{top}"/>')


def _seedling(x, y, k):
    if not -80 < x < 2000:
        return ""
    return (f'<g transform="translate({x:.0f} {y}) scale({k})"><ellipse cx="0" cy="2" rx="34" ry="7" fill="#5a3a24" opacity="0.35"/><path d="M0 0 C -8 -30, -46 -42, -58 -34 C -44 -10, -20 0, 0 0 Z" fill="#6fae5a"/>'
            '<path d="M0 0 C 8 -30, 46 -42, 58 -34 C 44 -10, 20 0, 0 0 Z" fill="#82c06a"/><path d="M0 0 C -20 -26, -12 -58, 2 -66 C 18 -52, 18 -22, 0 0 Z" fill="#93cc74"/></g>')


def _outdoor(p, kind, rnd, sun):
    s0, s1, s2 = rnd.choice(SKIES) if kind != "winter" else ("#9fb9d3", "#d3e0ec", "#eef3f8")
    sx, sy = sun
    sky = (f'<linearGradient id="{p}-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{s0}"/>'
           f'<stop offset="0.7" stop-color="{s1}"/><stop offset="1" stop-color="{s2}"/></linearGradient>'
           f'<radialGradient id="{p}-glow"><stop offset="0" stop-color="#fff6cf" stop-opacity="0.95"/>'
           f'<stop offset="0.5" stop-color="#ffe39a" stop-opacity="0.35"/><stop offset="1" stop-color="#ffe39a" stop-opacity="0"/></radialGradient>'
           f'<linearGradient id="{p}-gnd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9ccb72"/><stop offset="1" stop-color="#7fb35c"/></linearGradient>')
    art = (f'<rect width="1920" height="{FLOOR}" fill="url(#{p}-sky)"/>'
           f'<circle id="{p}-sun" cx="{sx}" cy="{sy}" r="230" fill="url(#{p}-glow)"/><circle cx="{sx}" cy="{sy}" r="74" fill="#fff1bf"/>'
           + _clouds(p, [(330 + rnd.randint(-90, 90), 210 + rnd.randint(-40, 30), 1.0), (930 + rnd.randint(-120, 120), 150 + rnd.randint(-20, 40), 0.8),
                         (1250 + rnd.randint(-100, 60), 290 + rnd.randint(-40, 20), 0.65)])
           + '<path d="M0 650 C 260 570, 520 580, 780 630 S 1300 570, 1560 610 S 1820 600, 1920 610 L1920 800 L0 800 Z" fill="#bcdca0"/>'
           + '<path d="M0 720 C 360 670, 760 690, 1100 720 S 1700 680, 1920 710 L1920 800 L0 800 Z" fill="#a8d18a"/>')
    if kind == "farm":
        art += ('<g transform="translate(120 490)"><path d="M0 120 L150 40 L300 120 Z" fill="#b5523a"/>'
                '<rect x="18" y="120" width="264" height="170" fill="#d9774a"/><rect x="18" y="120" width="264" height="16" fill="#c0643a"/>'
                '<rect x="100" y="180" width="100" height="110" fill="#9a4a2c"/><path d="M100 180 L200 290 M200 180 L100 290" stroke="#f6dcb8" stroke-width="7"/>'
                '<rect x="100" y="180" width="100" height="110" fill="none" stroke="#f6dcb8" stroke-width="7"/><rect x="132" y="78" width="36" height="34" rx="4" fill="#f6dcb8"/></g>'
                + _tree(1760, 790, 1.1) + _tree(620, 760, 0.6)
                + '<g fill="#b98557"><rect x="0" y="712" width="1920" height="12" rx="5"/><rect x="0" y="744" width="1920" height="12" rx="5"/></g>'
                + "".join(f'<rect x="{x}" y="696" width="20" height="92" rx="5" fill="#9e6e42"/>' for x in range(30, 1920, 140)))
    elif kind == "forest":  # layered mountains and pines, a mossy log
        art += '<path d="M0 640 L220 470 L420 600 L640 430 L900 610 L1160 460 L1420 620 L1680 480 L1920 600 L1920 800 L0 800 Z" fill="#9fc29a"/>'
        art += '<path d="M0 700 L300 560 L560 690 L860 580 L1180 700 L1500 590 L1920 700 L1920 800 L0 800 Z" fill="#86b384"/>'
        xs = sorted(rnd.sample(range(40, 1900, 60), 11))
        art += "".join(_pine(x, 770 + rnd.randint(0, 24), 0.55 + rnd.random() * 0.6, *rnd.choice((("#4f8a5b", "#3f7a4d"), ("#5f9a63", "#4c8452"), ("#3f7a55", "#336a47")))) for x in xs)
    elif kind == "sea":  # the sea to the horizon, a lighthouse, a boat; we stand on a wooden pier
        art += (f'<rect x="0" y="560" width="1920" height="{GROUND - 560}" fill="url(#{p}-sea)"/>'
                '<path d="M1000 566 C 1080 520, 1180 520, 1260 566 Z" fill="#8fbf86"/>'
                '<g transform="translate(240 300)"><rect x="-30" y="0" width="60" height="270" fill="#f6f1e6"/><rect x="-30" y="60" width="60" height="40" fill="#e0574a"/>'
                '<rect x="-30" y="160" width="60" height="40" fill="#e0574a"/><rect x="-40" y="-40" width="80" height="44" rx="8" fill="#3f5a6b"/>'
                '<path d="M-50 -40 L0 -90 L50 -40 Z" fill="#e0574a"/><circle cx="0" cy="-18" r="14" fill="#ffe39a"/></g>'
                f'<g id="{p}-boat"><path d="M720 640 L920 640 L890 680 L750 680 Z" fill="#e0574a"/><rect x="805" y="560" width="8" height="80" fill="#6b4a33"/>'
                '<path d="M813 566 L880 630 L813 630 Z" fill="#fffaf0"/></g>'
                + "".join(f'<path id="{p}-wv{i}" d="M-60 {600 + 55 * i} ' + " ".join("q 30 -14 60 0" for _ in range(36)) + '" stroke="#e6f6fb" stroke-width="5" fill="none" stroke-linecap="round" opacity="0.8"/>' for i in range(3)))
    elif kind == "greenhouse":  # inside a glasshouse: panes, arched ribs, planting beds
        art += _tree(1760, 790, 0.9) + _tree(260, 780, 0.6)
    else:  # field: paddies in rows and a far farmhouse
        art += ('<g transform="translate(160 640)"><path d="M0 60 L70 10 L140 60 Z" fill="#c9674a"/><rect x="12" y="60" width="116" height="80" fill="#f3e3c6"/>'
                '<rect x="54" y="92" width="32" height="48" fill="#a8744c"/></g>' + _tree(1720, 790, 1.0) + _tree(420, 770, 0.55))
    if kind == "sea":
        sky += (f'<linearGradient id="{p}-sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fcbe0"/><stop offset="1" stop-color="#3f9fc4"/></linearGradient>')
        art += (f'<rect x="0" y="{GROUND}" width="1920" height="{FLOOR - GROUND}" fill="#c99a6a"/>'
                + "".join(f'<path d="M0 {y} H1920" stroke="#a87a4e" stroke-width="4"/>' for y in (GROUND, 850, 930, 1020))
                + "".join(f'<rect x="{x}" y="{GROUND - 30}" width="26" height="60" rx="6" fill="#8a5a36"/>' for x in range(60, 1920, 300)))
        return sky, art
    art += (f'<rect x="0" y="{GROUND}" width="1920" height="{FLOOR - GROUND}" fill="url(#{p}-gnd)"/>'
            f'<path d="M0 {GROUND} C 500 {GROUND - 14}, 1100 {GROUND + 14}, 1920 {GROUND - 6} L1920 {GROUND + 18} L0 {GROUND + 18} Z" fill="#b0d68a"/>')
    if kind == "forest":
        art += ('<g transform="translate(90 800)"><rect x="0" y="0" width="300" height="70" rx="35" fill="#9a6a3e"/><ellipse cx="290" cy="35" rx="26" ry="35" fill="#d6a66e"/>'
                '<ellipse cx="290" cy="35" rx="14" ry="20" fill="none" stroke="#9a6a3e" stroke-width="4"/>'
                '<rect x="60" y="-30" width="14" height="34" fill="#f3e3c6"/><path d="M40 -26 C 40 -60, 94 -60, 94 -26 Z" fill="#d9643f"/>'
                '<rect x="150" y="-22" width="12" height="26" fill="#f3e3c6"/><path d="M134 -18 C 134 -44, 178 -44, 178 -18 Z" fill="#e0784f"/></g>')
    if kind == "greenhouse":
        for q in range(-5, 6):  # planting beds running to the far end of the house
            art += _bed(q, 0.30, "#8a5a3a", "#a06c48")
            for y, k in ((805, 0.36), (838, 0.52), (884, 0.74), (950, 1.05), (1050, 1.5)):
                art += _seedling(960 + q * 400 * (y - VAN) / (FLOOR - VAN) * 1.9, y, k)
        # the house itself: arched ribs one behind the other, purlins between them, a gable at the end
        rib = lambda k: f'M{960 - 1000 * k:.0f} {VAN + (FLOOR - VAN) * k:.0f} V{VAN - 250 * k:.0f} C {960 - 960 * k:.0f} {VAN - 800 * k:.0f}, {960 + 960 * k:.0f} {VAN - 800 * k:.0f}, {960 + 1000 * k:.0f} {VAN - 250 * k:.0f} V{VAN + (FLOOR - VAN) * k:.0f}'
        art += f'<path d="{rib(0.36)}" fill="#ffffff" fill-opacity="0.2" stroke="none"/>'
        art += "".join(f'<path d="{rib(k)}" stroke="#ffffff" stroke-width="{26 * k:.0f}" fill="none" opacity="0.85"/><path d="{rib(k)}" stroke="#a9c3cf" stroke-width="{7 * k:.0f}" fill="none"/>' for k in (0.36, 0.5, 0.72, 1.06))
        art += "".join(f'<path d="M{960 + a * 0.36:.0f} {VAN + b * 0.36:.0f} L{960 + a * 1.06:.0f} {VAN + b * 1.06:.0f}" stroke="#ffffff" stroke-width="8" opacity="0.75"/>' for a, b in ((-1000, -250), (1000, -250), (-600, -585), (600, -585), (0, -662), (-1000, 60), (1000, 60)))
    if kind == "winter":
        for a, b in SNOWED:
            art, sky = art.replace(a, b), sky.replace(a, b)
        art += "".join(f'<path d="M{x} {y} q {60 * k:.0f} {-14 * k:.0f} {130 * k:.0f} 0" stroke="#cbd9e6" stroke-width="{7 * k:.0f}" stroke-linecap="round" fill="none"/>'
                       for x, y, k in ((90, 850, 0.8), (520, 880, 1.0), (1010, 850, 0.8), (1480, 900, 1.1), (240, 980, 1.4), (900, 1010, 1.5), (1560, 1040, 1.6)))
        art += "".join(f'<circle id="{p}-sn{i}" cx="{rnd.randint(40, 1880)}" cy="{rnd.randint(-60, 620)}" r="{rnd.randint(7, 14)}" fill="#ffffff" opacity="0.92"/>' for i in range(26))
    if kind == "field":
        for q in range(-9, 10):  # rows of rice running to the horizon, water shining between them
            art += _bed(q, 0.30, "#7fb75c", "#9bcf74", 220)
        for q in range(-9, 10):
            for y, k in ((800, 0.5), (822, 0.62), (852, 0.8), (892, 1.02), (946, 1.3), (1018, 1.7), (1110, 2.2)):
                x = 960 + q * 220 * (y - VAN) / (FLOOR - VAN) * 1.9
                if -40 < x < 1960:
                    art += f'<path d="M{x:.0f} {y} l {-9 * k:.0f} {-20 * k:.0f} M{x:.0f} {y} l {1 * k:.0f} {-26 * k:.0f} M{x:.0f} {y} l {10 * k:.0f} {-19 * k:.0f}" stroke="#5f9444" stroke-width="{4 * k:.1f}" stroke-linecap="round"/>'
    return sky, art


# each room's own window: (x, y, w, h)
WIN = {"home": (1320, 170, 400, 340), "kitchen": (1320, 150, 400, 300), "brewery": (1330, 190, 380, 420), "lab": (1210, 170, 620, 330),
       "factory": (1010, 180, 860, 190), "smartfarm": (1250, 220, 560, 330)}


def _view(p, x, y, w, h):
    """What a window shows: sky, two clouds, soft hills."""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{p}-win)"/><g clip-path="url(#{p}-wclip)">'
            f'<path d="M{x} {y + h * 0.8:.0f} C {x + w * 0.25:.0f} {y + h * 0.62:.0f}, {x + w * 0.5:.0f} {y + h * 0.86:.0f}, {x + w} {y + h * 0.68:.0f} V{y + h} H{x} Z" fill="#b9dba6"/>'
            f'<path d="M{x} {y + h * 0.92:.0f} C {x + w * 0.3:.0f} {y + h * 0.8:.0f}, {x + w * 0.7:.0f} {y + h * 0.98:.0f}, {x + w} {y + h * 0.84:.0f} V{y + h} H{x} Z" fill="#93c47d"/>'
            + _clouds(p, [(x + w * 0.3, y + h * 0.34, 0.55), (x + w * 0.74, y + h * 0.52, 0.4)]) + '</g>')


def _window(p, kind):
    x, y, w, h = WIN[kind]
    mx, my = x + w / 2, y + h / 2
    if kind == "smartfarm":  # no window among the racks: the control screen, a growth curve on it
        return (f'<rect x="{x - 16}" y="{y - 16}" width="{w + 32}" height="{h + 32}" rx="22" fill="#4d6470"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#1f3a44"/>'
                + "".join(f'<path d="M{x + 30} {y + 80 + 56 * q} H{x + w - 30}" stroke="#35606c" stroke-width="3"/>' for q in range(4))
                + f'<path d="M{x + 40} {y + 250} C {x + 150} {y + 240}, {x + 190} {y + 150}, {x + 290} {y + 150} S {x + 430} {y + 80}, {x + w - 50} {y + 70}" stroke="#7fe0a8" stroke-width="9" fill="none" stroke-linecap="round"/>'
                f'<circle cx="{x + w - 50}" cy="{y + 70}" r="13" fill="#d8ffe6"/>'
                + "".join(f'<rect x="{x + 44 + 74 * q}" y="{y + 292 - v}" width="34" height="{v}" rx="6" fill="#5fb6dc" opacity="0.75"/>' for q, v in enumerate((26, 38, 34, 54, 66, 62, 84)))
                + f'<rect x="{mx - 20}" y="{y + h + 16}" width="40" height="50" fill="#6f8a98"/>')
    if kind == "brewery":  # an arched cellar window in a stone surround
        arch = lambda g: f'M{x - g} {y + h + g} V{y + 150} C {x - g} {y - 40 - g}, {x + w + g} {y - 40 - g}, {x + w + g} {y + 150} V{y + h + g} Z'
        return (f'<path d="{arch(30)}" fill="#e9d8bd"/><g clip-path="url(#{p}-wclip)">{_view(p, x, y, w, h)}</g>'
                f'<path d="{arch(0)} M{mx} {y + 10} V{y + h} M{x} {y + 170} H{x + w} M{x} {y + 295} H{x + w}" stroke="#5d4631" stroke-width="12" fill="none"/>'
                f'<rect x="{x - 44}" y="{y + h + 14}" width="{w + 88}" height="26" rx="8" fill="#d8c3a2"/>')
    if kind == "factory":  # a band of steel windows high on the wall
        return (f'<rect x="{x - 12}" y="{y - 12}" width="{w + 24}" height="{h + 24}" rx="6" fill="#7d8b96"/>{_view(p, x, y, w, h)}'
                f'<path d="' + " ".join(f"M{x + w * q / 6:.0f} {y} V{y + h}" for q in range(1, 6)) + f' M{x} {my} H{x + w}" stroke="#7d8b96" stroke-width="9"/>')
    if kind == "lab":  # a wide aluminium window, its roller blind half down
        return (f'<rect x="{x - 14}" y="{y - 14}" width="{w + 28}" height="{h + 28}" rx="8" fill="#f7fbfc"/>{_view(p, x, y, w, h)}'
                f'<path d="M{x + w / 3:.0f} {y} V{y + h} M{x + w * 2 / 3:.0f} {y} V{y + h}" stroke="#f7fbfc" stroke-width="14"/>'
                f'<rect x="{x - 6}" y="{y - 8}" width="{w + 12}" height="92" fill="#dbe8ed"/>'
                + "".join(f'<path d="M{x - 6} {y + 14 + 22 * q} H{x + w + 6}" stroke="#c3d6de" stroke-width="3"/>' for q in range(4))
                + f'<rect x="{x - 20}" y="{y - 26}" width="{w + 40}" height="24" rx="12" fill="#a9bcc6"/><path d="M{x + w - 40} {y + 84} V{y + 140}" stroke="#a9bcc6" stroke-width="4"/>'
                f'<circle cx="{x + w - 40}" cy="{y + 146}" r="8" fill="#a9bcc6"/><rect x="{x - 30}" y="{y + h + 12}" width="{w + 60}" height="20" rx="6" fill="#f7fbfc"/>')
    c0, c1 = ("#e9b98f", "#d9a274") if kind == "home" else ("#cfe0c8", "#b3cdaa")
    b = y + h + (56 if kind == "home" else 20)

    def drape(side):  # gathered at a tie, folds in a darker tone
        o = x - 60 if side < 0 else x + w + 60
        q = -side
        return (f'<path d="M{o} {y - 34} H{o + q * 128} C {o + q * 122} {y + h * 0.35:.0f}, {o + q * 92} {y + h * 0.5:.0f}, {o + q * 58} {y + h * 0.64:.0f} C {o + q * 74} {y + h * 0.8:.0f}, {o + q * 80} {b - 40}, {o + q * 82} {b} H{o} Z" fill="{c0}"/>'
                f'<path d="M{o + q * 34} {y - 30} C {o + q * 36} {y + h * 0.3:.0f}, {o + q * 30} {y + h * 0.5:.0f}, {o + q * 26} {y + h * 0.62:.0f} M{o + q * 82} {y - 30} C {o + q * 80} {y + h * 0.3:.0f}, {o + q * 62} {y + h * 0.5:.0f}, {o + q * 44} {y + h * 0.62:.0f} '
                f'M{o + q * 30} {y + h * 0.7:.0f} V{b - 8} M{o + q * 54} {y + h * 0.72:.0f} V{b - 8}" stroke="{c1}" stroke-width="7" fill="none" stroke-linecap="round"/>'
                f'<path d="M{o} {y + h * 0.64:.0f} H{o + q * 60}" stroke="{c1}" stroke-width="16" stroke-linecap="round"/>')
    return (f'<rect x="{x - 14}" y="{y - 14}" width="{w + 28}" height="{h + 28}" rx="10" fill="#fffaf2"/>{_view(p, x, y, w, h)}'
            f'<path d="M{mx} {y} V{y + h} M{x} {my} H{x + w}" stroke="#fffaf2" stroke-width="14"/><rect x="{x - 34}" y="{y + h + 10}" width="{w + 68}" height="20" rx="8" fill="#f1e2cc"/>'
            + drape(-1) + drape(1) + f'<rect x="{x - 84}" y="{y - 48}" width="{w + 168}" height="14" rx="7" fill="#a8744c"/><circle cx="{x - 84}" cy="{y - 41}" r="13" fill="#a8744c"/><circle cx="{x + w + 84}" cy="{y - 41}" r="13" fill="#a8744c"/>')


def _indoor(p, kind, rnd):
    wall, floor, base = {"home": ("#f7e9d6", "#d8b089", "#c49a72"), "brewery": ("#f1e2cd", "#b8a28a", "#a08a72"),
                         "kitchen": ("#f6ecdd", "#cfa77f", "#b88f68"), "lab": ("#e5eff3", "#c2d3db", "#a9bcc6"),
                         "factory": ("#e3e8ec", "#b9c0c6", "#9aa3ab"), "smartfarm": ("#e2ece8", "#c4d2cd", "#a7b8b2")}[kind]
    wall = rnd.choice((wall, _mix(wall, "#ffffff", 0.35), _mix(wall, "#e9d8c4", 0.3)))
    wx, wy, ww, wh = WIN[kind]
    defs = (f'<linearGradient id="{p}-win" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fcde4"/><stop offset="1" stop-color="#e6f4f1"/></linearGradient>'
            + (f'<clipPath id="{p}-wclip"><path d="M{wx} {wy + wh} V{wy + 150} C {wx} {wy - 40}, {wx + ww} {wy - 40}, {wx + ww} {wy + 150} V{wy + wh} Z"/></clipPath>' if kind == "brewery" else
               f'<clipPath id="{p}-wclip"><rect x="{wx}" y="{wy}" width="{ww}" height="{wh}"/></clipPath>'))
    art = f'<rect width="1920" height="{FLOOR}" fill="{wall}"/>'
    if kind == "kitchen":  # the tiles run the whole wall, behind the window
        art += '<rect x="0" y="470" width="1920" height="170" fill="#fffaf2"/>'
        art += "".join(f'<path d="M{x} 470 V640" stroke="#e6d6c0" stroke-width="3"/>' for x in range(60, 1920, 80))
        art += '<path d="M0 555 H1920" stroke="#e6d6c0" stroke-width="3"/>'
    if kind == "brewery":  # brickwork: a few courses showing through the plaster, not a full grid
        art += "".join(f'<rect x="{bx}" y="{by}" width="62" height="24" rx="4" fill="{rnd.choice(("#dcbf9d", "#d4b18b", "#e2c9aa"))}"/>'
                       for gx, gy in ((1130, 250), (1800, 200), (900, 560), (1780, 620), (40, 210)) for r in range(4) for q in range(3)
                       for bx, by in ((gx + 70 * q + 34 * (r % 2), gy + 32 * r),) if (q, r) not in ((0, 0), (2, 3)))
    if kind == "lab":  # wall panels
        art += "".join(f'<path d="M{x} 0 V{GROUND}" stroke="#cfdfe6" stroke-width="4"/>' for x in range(240, 1920, 480))
    art += _window(p, kind)
    if kind != "smartfarm":
        art += f'<polygon points="{wx},{wy + wh + 40} {wx + ww},{wy + wh + 40} {wx + ww + 140},{GROUND} {wx - 160},{GROUND}" fill="#fff6dc" opacity="0.3"/>'
        light = f'<polygon points="{wx - 160},{GROUND + 12} {wx + ww + 140},{GROUND + 12} {wx + ww + 20},{GROUND + 170} {wx - 420},{GROUND + 170}" fill="#fff3d0" opacity="0.28"/>'
    else:
        light = ""
    if kind == "factory":
        art += ('<g fill="#7d8b96"><rect x="0" y="90" width="1200" height="16"/><rect x="0" y="126" width="1200" height="10"/></g>'
                '<g transform="translate(90 420)"><rect x="0" y="0" width="300" height="360" rx="16" fill="#8fa9b6"/><rect x="24" y="30" width="252" height="120" rx="10" fill="#56707e"/>'
                '<rect x="40" y="200" width="220" height="24" rx="12" fill="#6f8a98"/><rect x="40" y="250" width="220" height="24" rx="12" fill="#6f8a98"/></g>'
                + "".join(f'<circle id="{p}-lt{i}" cx="{130 + 44 * i}" cy="510" r="12" fill="{c}"/>' for i, c in enumerate(("#5fd38a", "#ffd25a", "#e0574a", "#5fb6dc")))
                + '<g transform="translate(470 470)"><rect x="0" y="0" width="420" height="310" rx="16" fill="#a9bcc6"/><rect x="30" y="30" width="160" height="120" rx="10" fill="#e6eef2"/>'
                f'<circle cx="300" cy="100" r="64" fill="#e6eef2"/><g id="{p}-fan"><path d="M300 100 L300 46 A54 54 0 0 1 346 74 Z M300 100 L346 126 A54 54 0 0 1 300 154 Z M300 100 L254 126 A54 54 0 0 1 254 74 Z" fill="#7d97a6"/></g>'
                '<rect x="30" y="190" width="360" height="90" rx="10" fill="#8fa9b6"/></g>')
    elif kind == "smartfarm":
        for c, x in enumerate((70, 440, 810)):
            art += f'<rect x="{x}" y="200" width="16" height="{GROUND - 200}" fill="#8fa9b6"/><rect x="{x + 310}" y="200" width="16" height="{GROUND - 200}" fill="#8fa9b6"/>'
            for r, y in enumerate((300, 450, 600)):
                art += (f'<rect x="{x}" y="{y}" width="326" height="14" rx="4" fill="#8fa9b6"/>'
                        f'<rect id="{p}-led{c}{r}" x="{x + 16}" y="{y - 96}" width="294" height="8" rx="4" fill="{("#f08fd0", "#b48cff", "#8fd0ff")[(c + r) % 3]}"/>'
                        + "".join(f'<path d="M{x + 40 + 50 * k} {y} c -16 -26, -4 -40, 0 -44 c 4 4, 16 18, 0 44 Z" fill="#6fbf5a"/>' for k in range(6)))
    elif kind == "home":
        art += ('<rect x="160" y="330" width="420" height="18" rx="6" fill="#b98557"/>'
                '<g><rect x="190" y="250" width="34" height="80" rx="4" fill="#e0785a"/><rect x="228" y="262" width="30" height="68" rx="4" fill="#5b8fb0"/>'
                '<rect x="262" y="244" width="36" height="86" rx="4" fill="#e8b84f"/><rect x="302" y="270" width="28" height="60" rx="4" fill="#7fae5a"/></g>'
                '<path d="M450 330 L470 280 L530 280 L550 330 Z" fill="#d9774a"/><path d="M500 280 C 470 250, 470 220, 490 206 C 500 230, 506 250, 500 280 Z M500 280 C 520 250, 540 240, 560 238 C 548 260, 530 274, 500 280 Z" fill="#7fae5a"/>'
                '<rect x="700" y="200" width="220" height="160" rx="10" fill="#fffaf2"/><rect x="716" y="216" width="188" height="128" rx="6" fill="#bcdca0"/>'
                '<path d="M716 344 L780 270 L830 320 L860 290 L904 344 Z" fill="#8fc36a"/><circle cx="868" cy="248" r="16" fill="#ffe39a"/>')
    elif kind == "brewery":
        for i, x in enumerate((140, 450)):
            art += (f'<rect x="{x}" y="300" width="250" height="{GROUND - 330}" rx="40" fill="#cf8a4c"/><path d="M{x} 340 C {x} 230, {x + 250} 230, {x + 250} 340 Z" fill="#dd9a5a"/>'
                    f'<rect x="{x + 20}" y="420" width="210" height="14" rx="7" fill="#b9733a"/><rect x="{x + 20}" y="600" width="210" height="14" rx="7" fill="#b9733a"/>'
                    f'<circle cx="{x + 125}" cy="500" r="40" fill="#fff6e6" stroke="#8a5a31" stroke-width="8"/>'
                    f'<g id="{p}-gn{i}"><path d="M{x + 125} 500 L{x + 125} 470" stroke="#d9474a" stroke-width="7" stroke-linecap="round"/></g>'
                    f'<rect x="{x + 30}" y="{GROUND - 40}" width="24" height="40" fill="#8a5a31"/><rect x="{x + 196}" y="{GROUND - 40}" width="24" height="40" fill="#8a5a31"/>')
        art += '<path d="M390 360 H 450 M265 270 V 180 H 760 V 330" stroke="#b9733a" stroke-width="18" fill="none" stroke-linecap="round"/>'
    elif kind == "kitchen":
        art += ('<rect x="0" y="640" width="1920" height="30" fill="#e9d2b4"/><rect x="0" y="670" width="1920" height="110" fill="#c9966a"/>'
                '<rect x="0" y="670" width="1920" height="14" fill="#a87549" opacity="0.45"/>'
                '<path d="M180 690 V760 M460 690 V760 M740 690 V760 M1020 690 V760 M1300 690 V760 M1580 690 V760 M1860 690 V760" stroke="#b07f55" stroke-width="4"/>'
                # on the counter: a bamboo steamer and two jars
                '<g><rect x="690" y="596" width="190" height="44" rx="8" fill="#d9ab70"/><rect x="690" y="552" width="190" height="42" rx="8" fill="#e3b97f"/>'
                '<path d="M700 552 C 710 520, 860 520, 870 552 Z" fill="#edca95"/><rect x="772" y="514" width="26" height="14" rx="7" fill="#b9834c"/>'
                '<path d="M690 618 H880 M690 573 H880" stroke="#b9834c" stroke-width="5"/></g>'
                '<g><rect x="1770" y="560" width="62" height="80" rx="14" fill="#fff6e6"/><rect x="1770" y="590" width="62" height="50" rx="12" fill="#f0dcb8"/><rect x="1776" y="548" width="50" height="18" rx="6" fill="#b9834c"/>'
                '<rect x="1846" y="580" width="54" height="60" rx="14" fill="#fff6e6"/><rect x="1846" y="604" width="54" height="36" rx="12" fill="#d99a6a"/><rect x="1851" y="568" width="44" height="17" rx="6" fill="#b9834c"/></g>'
                '<rect x="120" y="190" width="420" height="14" rx="7" fill="#9e6e42"/>'
                '<g stroke="#8a8f96" stroke-width="10" stroke-linecap="round" fill="none"><path d="M180 204 V300"/><path d="M280 204 V320"/><path d="M380 204 V290"/><path d="M480 204 V310"/></g>'
                '<circle cx="180" cy="316" r="20" fill="#8a8f96"/><ellipse cx="280" cy="340" rx="18" ry="26" fill="#8a8f96"/><rect x="368" y="290" width="24" height="50" rx="6" fill="#8a8f96"/>')
    else:  # lab
        art += ('<rect x="80" y="250" width="560" height="14" rx="7" fill="#9fb7c4"/><rect x="80" y="400" width="560" height="14" rx="7" fill="#9fb7c4"/>'
                '<rect x="110" y="196" width="34" height="54" rx="8" fill="#7fc6a4"/><rect x="160" y="180" width="30" height="70" rx="8" fill="#f0a35e"/>'
                '<path d="M230 250 L250 200 L250 176 L270 176 L270 200 L290 250 Z" fill="#a98bd9"/><rect x="320" y="200" width="40" height="50" rx="8" fill="#6fb3d9"/>'
                '<circle cx="420" cy="232" r="18" fill="#f2c94c"/><rect x="480" y="186" width="30" height="64" rx="8" fill="#e46f6f"/>'
                '<rect x="130" y="340" width="26" height="60" rx="6" fill="#6fb3d9"/><rect x="170" y="350" width="26" height="50" rx="6" fill="#7fc6a4"/>'
                '<rect x="210" y="330" width="26" height="70" rx="6" fill="#f0a35e"/><rect x="300" y="352" width="120" height="48" rx="10" fill="#fffaf2"/>'
                f'<rect x="0" y="620" width="1180" height="34" rx="8" fill="#9fb7c4"/><rect x="0" y="654" width="1160" height="{GROUND - 654}" fill="#b6c9d2"/>'
                '<g transform="translate(760 470)"><rect x="0" y="130" width="120" height="20" rx="6" fill="#56707e"/><path d="M60 130 V60 L100 30" stroke="#56707e" stroke-width="22" stroke-linecap="round" fill="none"/>'
                '<rect x="84" y="0" width="36" height="70" rx="10" fill="#7d97a6" transform="rotate(-35 100 30)"/><rect x="20" y="100" width="80" height="12" rx="6" fill="#7d97a6"/></g>')
    art += (f'<rect x="0" y="{GROUND}" width="1920" height="{FLOOR - GROUND}" fill="{floor}"/><rect x="0" y="{GROUND - 6}" width="1920" height="14" fill="{base}"/>')
    if kind == "factory":  # a yellow safety line along the wall
        art += "".join(f'<path d="M{x} {GROUND + 30} l40 0 l-20 22 l-40 0 Z" fill="#f2c94c"/>' for x in range(0, 1960, 80))
    if kind in ("brewery", "lab", "factory", "smartfarm"):  # tiled floor
        art += "".join(f'<path d="M{x} {GROUND} L{x + (x - 960) * 0.573:.0f} {FLOOR}" stroke="{base}" stroke-width="3" opacity="0.6"/>' for x in range(0, 1921, 160))
        art += "".join(f'<path d="M0 {y} H1920" stroke="{base}" stroke-width="3" opacity="0.6"/>' for y in (850, 940, 1040))
    else:  # wood boards
        art += "".join(f'<path d="M0 {y} H1920" stroke="{base}" stroke-width="3" opacity="0.5"/>' for y in (830, 890, 960, 1040))
    if kind == "home":  # a rug with a woven border
        art += ('<ellipse cx="960" cy="960" rx="640" ry="78" fill="#dcae7e"/><ellipse cx="960" cy="957" rx="620" ry="70" fill="#f1dcbc"/>'
                '<ellipse cx="960" cy="957" rx="560" ry="58" fill="none" stroke="#d9a274" stroke-width="7" stroke-dasharray="26 16"/>')
    else:
        art += f'<rect x="0" y="{GROUND - 26}" width="1920" height="22" fill="{_mix(base, "#ffffff", 0.35)}"/>'  # skirting
    art += light
    if kind in ("brewery", "factory", "home"):  # pendant lamps, their glow on the wall
        for lx in ((960, 1180) if kind == "brewery" else (820,) if kind == "home" else (520, 900)):
            art += (f'<circle cx="{lx}" cy="150" r="150" fill="url(#{p}-lamp)"/><path d="M{lx} 0 V104" stroke="#5d4631" stroke-width="5"/>'
                    f'<path d="M{lx - 46} 146 C {lx - 42} 112, {lx - 20} 100, {lx} 100 C {lx + 20} 100, {lx + 42} 112, {lx + 46} 146 Z" fill="{("#5d4631", "#e0785a", "#56707e")[("brewery", "home", "factory").index(kind)]}"/>'
                    f'<ellipse cx="{lx}" cy="147" rx="24" ry="9" fill="#fff1bf"/>')
        defs += (f'<radialGradient id="{p}-lamp"><stop offset="0" stop-color="#ffeeb0" stop-opacity="0.75"/><stop offset="1" stop-color="#ffeeb0" stop-opacity="0"/></radialGradient>')
    return defs, art


# how each scene of template J frames the one world: (zoom, x it zooms on, seen from the other side). Eight scenes in front of
# the same picture read as one slide background; the zoom is about y 930, where the cast stands, so nobody loses the floor
FRAMES = {"j2": (1.24, 120, False), "j3": (1.1, 1500, True), "j4": (1.3, 1560, True), "jf": (1.16, 700, False), "j5": (1.14, 960, False), "j6": (1.06, 960, True)}
FG, FG_AT = {}, {}  # per scene prefix: the foreground svg (stage() lays it over the cast) and the two tufts' base x


def _tuft(gid, x, y, k, cols):
    """A fan of long leaves growing up from (x, y)."""
    FG_AT.setdefault(gid[:-4], [0, 0])[int(gid[-1])] = x
    blades = ((-46, 200, -70), (-20, 270, -90), (6, 240, 80), (30, 190, 100))  # arching grass, tips drooping outward
    out = ""
    for i, (rot, ln, bend) in enumerate(blades):
        ln *= k
        out += (f'<path d="M-13 0 C -16 {-ln * 0.6:.0f}, {bend * 0.3:.0f} {-ln:.0f}, {bend:.0f} {-ln * 0.8:.0f} '
                f'C {bend * 0.45:.0f} {-ln * 0.86:.0f}, 14 {-ln * 0.5:.0f}, 13 0 Z" fill="{cols[i % 2]}" transform="translate({x} {y}) rotate({rot})"/>')
    return f'<g id="{gid}">{out}</g>'


def _mix(a, b, f):
    ha, hb = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join("%02x" % round(int(ha[i:i + 2], 16) * (1 - f) + int(hb[i:i + 2], 16) * f) for i in (0, 2, 4))


def world(kind, p, seed=0):
    """(svg, ambient(t0, d) -> js lines). svg is the full 1920x1080 background, wrapped in the camera group p-cam.
    seed (illust.seed(content)) varies the sky, sun, clouds, trees and wall per patent; every scene of a video uses the same."""
    rnd = random.Random(f"{kind}-{seed}")
    sun = rnd.choice(((1600, 220), (1480, 250), (1700, 200)))
    defs, art = (_indoor(p, kind, rnd) if kind in INDOOR else _outdoor(p, kind, rnd, sun))
    # light and depth over the flat shapes: haze where the far ground meets the sky (or shade where the wall meets the
    # floor and under the ceiling), and corners a little darker than the middle so the eye stays on the cast
    defs += (f'<radialGradient id="{p}-vg" cx="0.5" cy="0.46" r="0.75"><stop offset="0.55" stop-color="#5a3a1e" stop-opacity="0"/>'
             f'<stop offset="1" stop-color="#5a3a1e" stop-opacity="0.26"/></radialGradient>'
             f'<linearGradient id="{p}-hz" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/>'
             f'<stop offset="1" stop-color="#ffffff" stop-opacity="0.34"/></linearGradient>'
             f'<linearGradient id="{p}-sh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b2a22" stop-opacity="0.16"/>'
             f'<stop offset="1" stop-color="#3b2a22" stop-opacity="0"/></linearGradient>'
             f'<filter id="{p}-bl" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="5"/></filter>')
    if kind in INDOOR:
        art += (f'<rect x="0" y="0" width="1920" height="150" fill="url(#{p}-sh)"/>'
                f'<rect x="0" y="{GROUND + 8}" width="1920" height="70" fill="url(#{p}-sh)"/>')
    elif kind != "sea":
        art += f'<rect x="0" y="{GROUND - 190}" width="1920" height="190" fill="url(#{p}-hz)"/>'
    k, fx, flip = FRAMES.get(p, (1, 960, False))
    if flip and kind != "smartfarm":  # mirrored, the growth curve on its screen would fall
        art = f'<g transform="translate({1920 - fx * (1 - k):.0f} {930 * (1 - k):.0f}) scale({-k} {k})">{art}</g>'
    elif k != 1:
        art = f'<g transform="translate({fx * (1 - k):.0f} {930 * (1 - k):.0f}) scale({k})">{art}</g>'
    art += f'<rect width="1920" height="{FLOOR}" fill="url(#{p}-vg)"/>'
    svg = f'<defs>{defs}</defs>{art}'
    # the foreground: out-of-focus leaves in the bottom corners, drawn over the cast and outside the camera group (build_j.stage),
    # so the world drifts behind them
    greens = (("#3f7a45", "#57935a") if kind not in INDOOR else ("#4f8a5b", "#6aa56e"))
    FG[p] = (f'<g filter="url(#{p}-bl)" opacity="0.92">' + _tuft(f"{p}-fg0", 40 + rnd.randint(0, 50), 1160, 0.8 + rnd.random() * 0.2, greens)
             + _tuft(f"{p}-fg1", 1880 - rnd.randint(0, 50), 1160, 0.75 + rnd.random() * 0.25, greens[::-1]) + '</g>')

    if kind == "kitchen":  # no grass on a kitchen floor: a bowl of rice and a jar, out of focus
        FG[p] = (f'<g filter="url(#{p}-bl)" opacity="0.95"><path d="M-70 1010 C -40 950, 130 950, 160 1010 Z" fill="#fffaf0"/>'
                 '<path d="M-90 1004 H184 C 180 1070, 130 1110, 90 1120 H0 C -50 1110, -86 1070, -90 1004 Z" fill="#8f6239"/><rect x="-96" y="998" width="286" height="18" rx="9" fill="#a97848"/>'
                 '<path d="M1800 1120 C 1770 1070, 1776 1010, 1824 990 H1960 V1180 H1812 Z" fill="#7a4a33"/><rect x="1812" y="962" width="160" height="32" rx="14" fill="#915c40"/></g>')
    props = {
        "brewery":  # a barrel end and a sack of malt
            '<g><path d="M-90 1200 C -120 1080, -110 960, -60 900 H120 C 170 960, 180 1080, 150 1200 Z" fill="#a8693a"/><path d="M-104 990 H166 M-104 1090 H168" stroke="#5d4631" stroke-width="20"/>'
            '<path d="M0 900 V1200 M70 900 V1200" stroke="#8a5429" stroke-width="6"/></g><path d="M1770 1200 C 1740 1090, 1760 1010, 1800 990 C 1840 960, 1960 960, 1990 990 V1200 Z" fill="#d9bd8c"/>'
            '<path d="M1796 996 C 1840 950, 1940 940, 1990 980 C 1940 1010, 1850 1016, 1796 996 Z" fill="#e9c568"/>',
        "lab":  # glassware on the near bench
            '<g><path d="M-60 1200 V930 H60 V1200 Z" fill="#d5e8ef"/><path d="M-60 1200 V1030 H60 V1200 Z" fill="#7fc6a4"/><rect x="-70" y="918" width="140" height="22" rx="10" fill="#b6c9d2"/>'
            '<path d="M90 1200 V1010 H160 V1200 Z" fill="#d5e8ef"/><path d="M90 1200 V1080 H160 V1200 Z" fill="#f0a35e"/></g>'
            '<g><path d="M1850 930 V1010 L1770 1200 H1990 V930 Z" fill="#d5e8ef"/><path d="M1822 1080 L1770 1200 H1990 V1080 Z" fill="#a98bd9"/><rect x="1838" y="914" width="160" height="24" rx="10" fill="#b6c9d2"/></g>',
        "factory":  # a crate and a pipe with a wheel
            '<g><rect x="-110" y="980" width="280" height="240" rx="10" fill="#c99257"/><path d="M-110 1040 H170 M-110 1110 H170" stroke="#a06c38" stroke-width="10"/><rect x="130" y="980" width="40" height="240" fill="#b57f46"/></g>'
            '<g><rect x="1850" y="860" width="70" height="360" fill="#8fa9b6"/><rect x="1836" y="980" width="98" height="34" rx="8" fill="#6f8a98"/><circle cx="1846" cy="930" r="52" fill="none" stroke="#e0574a" stroke-width="18"/></g>',
        "sea":  # a mooring post with its rope, a float
            '<g><rect x="-20" y="930" width="110" height="290" rx="20" fill="#7a5232"/><ellipse cx="35" cy="934" rx="55" ry="18" fill="#a87a4e"/><path d="M-24 1000 C 20 1030, 60 1030, 96 1000 M-24 1030 C 20 1060, 60 1060, 96 1030" stroke="#f0e2c4" stroke-width="18" fill="none"/></g>'
            '<g><circle cx="1880" cy="1080" r="86" fill="none" stroke="#fffaf0" stroke-width="46"/><circle cx="1880" cy="1080" r="86" fill="none" stroke="#e0574a" stroke-width="46" stroke-dasharray="68 67"/></g>'}
    if kind in props:
        FG[p] = f'<g filter="url(#{p}-bl)" opacity="0.95">{props[kind]}</g>'
    if kind == "winter":  # drifts instead of grass
        FG[p] = (f'<g filter="url(#{p}-bl)" opacity="0.95"><path d="M-80 1220 V1010 C 60 940, 200 1000, 330 1110 C 380 1150, 420 1190, 440 1220 Z" fill="#ffffff"/><path d="M-80 1220 V1080 C 60 1030, 190 1090, 290 1220 Z" fill="#dfe9f2"/>'
                 '<path d="M2000 1220 V990 C 1860 940, 1730 1010, 1620 1120 C 1590 1150, 1560 1190, 1540 1220 Z" fill="#ffffff"/><path d="M2000 1220 V1070 C 1880 1040, 1760 1100, 1690 1220 Z" fill="#dfe9f2"/></g>')
    still = kind == "kitchen" or kind == "winter" or kind in props

    def ambient(t0, d):
        js = []
        n = 3 if kind not in INDOOR else 0 if kind == "smartfarm" else 2  # (no window among the racks)
        for i in range(n):
            js.append(f'    tl.fromTo("#{p}-cl{i}", {{ x: 0 }}, {{ x: {60 + 30 * i}, duration: {d:.2f}, ease: "none" }}, {t0:.2f});')
        if kind not in INDOOR:
            js.append(loop(f"#{p}-sun", "scale: 1.12", f"{sun[0]} {sun[1]}", 1.3, t0, d))
        if kind == "winter":
            js += [f'    tl.fromTo("#{p}-sn{i}", {{ x: 0, y: 0 }}, {{ x: {(-1) ** i * (20 + 7 * (i % 5))}, y: {int(d * (70 + 13 * (i % 6)))}, duration: {d:.2f}, ease: "none" }}, {t0:.2f});' for i in range(26)]
        if kind == "sea":
            js += [f'    tl.fromTo("#{p}-wv{i}", {{ x: 0 }}, {{ x: {-60 if i % 2 else 60}, duration: {d:.2f}, ease: "none" }}, {t0:.2f});' for i in range(3)]
            js.append(loop(f"#{p}-boat", "y: 8, rotation: 2", "", 1.1, t0, d))
        if kind == "factory":
            js += [loop(f"#{p}-lt{i}", "opacity: 0.25", "", 0.35 + 0.1 * i, t0 + 0.2 * i, d, "steps(1)") for i in range(4)]
            js.append(f'    tl.fromTo("#{p}-fan", {{ rotation: 0 }}, {{ rotation: {int(d * 240)}, svgOrigin: "300 100", duration: {d:.2f}, ease: "none" }}, {t0:.2f});')
        if kind == "smartfarm":
            js += [loop(f"#{p}-led{c}{r}", "opacity: 0.45", "", 0.9 + 0.12 * (c + r), t0 + 0.1 * (c * 3 + r), d) for c in range(3) for r in range(3)]
        js += [loop(f"#{p}-fg{i}", f"rotation: {3 if i else -3}", f"{FG_AT[p][i]} 1110", 1.6 + 0.3 * i, t0 + 0.2 * i, d) for i in (0, 1) if not still]
        if kind == "brewery":
            js.append(loop(f"#{p}-gn0", "rotation: 50", "265 500", 0.9, t0, d))
            js.append(loop(f"#{p}-gn1", "rotation: -40", "575 500", 1.1, t0, d))
        return [x for x in js if x]
    return svg, ambient


# ----------------------------------------------------------------------------------------------------------- subjects
def _cow(p, pal, dairy=False):
    # coat, under shade, back highlight, far legs, near legs, tail tuft
    coat, under, back, far, near, tuft = ("#fbf7f0", "#e3dacd", "#ffffff", "#cfc4b6", "#efe7db", "#3b3536") if dairy else ("#b5652e", "#9a5326", "#c97a40", "#8a4720", "#a85b28", "#6e3615")
    spots = (f'<clipPath id="{p}-cwc"><path d="M70 120 C 70 74, 118 58, 190 62 L 300 58 C 360 54, 420 52, 470 72 C 520 92, 540 130, 536 180 L 532 238 C 530 280, 500 300, 456 302 L 160 304 C 108 304, 76 280, 72 236 Z"/></clipPath>'
             f'<g clip-path="url(#{p}-cwc)" fill="#3b3536"><path d="M60 40 H168 C 190 90, 150 150, 104 156 C 80 158, 64 150, 50 140 Z"/><path d="M250 40 C 230 110, 268 176, 330 170 C 396 164, 402 96, 372 40 Z"/>'
             '<path d="M440 320 C 400 270, 420 208, 470 206 C 520 206, 550 240, 550 320 Z"/><path d="M160 320 C 150 270, 190 236, 236 250 C 270 262, 266 300, 256 320 Z"/></g>') if dairy else ""
    udder = '<path d="M222 296 H300 C 302 326, 282 336, 261 336 C 240 336, 220 326, 222 296 Z" fill="#f2b3aa"/><path d="M246 330 V346 M274 330 V346" stroke="#e59a92" stroke-width="10" stroke-linecap="round"/>' if dairy else ""
    face = '<path d="M544 160 C 540 110, 556 82, 590 74 C 606 110, 600 170, 572 216 Z" fill="#3b3536"/>' if dairy else ""
    svg = (f'<ellipse cx="340" cy="398" rx="300" ry="22" fill="#000" opacity="0.12"/>'
           f'<g id="{p}-tail"><path d="M74 100 C 40 120, 32 190, 40 250" fill="none" stroke="{under}" stroke-width="10" stroke-linecap="round"/>'
           f'<path d="M40 240 C 22 252, 26 290, 40 296 C 56 290, 60 254, 40 240 Z" fill="{tuft}"/></g>'
           f'<rect x="128" y="250" width="38" height="132" rx="14" fill="{far}"/><rect x="430" y="250" width="38" height="132" rx="14" fill="{far}"/>'
           '<rect x="128" y="362" width="38" height="24" rx="6" fill="#3d2214"/><rect x="430" y="362" width="38" height="24" rx="6" fill="#3d2214"/>'
           f'<g id="{p}-body"><path d="M70 120 C 70 74, 118 58, 190 62 L 300 58 C 360 54, 420 52, 470 72 C 520 92, 540 130, 536 180 L 532 238 C 530 280, 500 300, 456 302 L 160 304 C 108 304, 76 280, 72 236 Z" fill="{coat}"/>'
           f'<path d="M100 270 C 160 300, 420 300, 520 262 L 516 268 C 500 296, 470 304, 440 304 L 160 304 C 130 304, 108 292, 100 270 Z" fill="{under}"/>'
           f'<path d="M150 90 C 230 70, 360 70, 450 86" fill="none" stroke="{back}" stroke-width="16" stroke-linecap="round" opacity=".7"/>{spots}</g>{udder}'
           f'<rect x="168" y="262" width="42" height="132" rx="14" fill="{near}"/><rect x="470" y="262" width="42" height="132" rx="14" fill="{near}"/>'
           '<rect x="168" y="374" width="42" height="24" rx="6" fill="#3d2214"/><rect x="470" y="374" width="42" height="24" rx="6" fill="#3d2214"/>'
           f'<g id="{p}-chead"><path d="M520 96 C 540 70, 600 64, 640 82 C 668 96, 676 130, 680 168 L 690 222 C 694 250, 676 268, 648 268 L 612 268 C 584 268, 566 252, 560 228 L 540 160 Z" fill="{coat}"/>{face}'
           '<path d="M528 92 C 520 74, 512 66, 498 64 C 512 58, 534 64, 544 84 Z" fill="#efe0c0"/><path d="M640 80 C 652 60, 664 54, 680 54 C 668 62, 660 72, 656 88 Z" fill="#efe0c0"/>'
           f'<path d="M528 110 C 496 96, 470 110, 470 124 C 488 136, 516 134, 540 124 Z" fill="{tuft if dairy else under}"/><path d="M520 114 C 500 108, 484 114, 482 122 C 496 128, 512 126, 526 122 Z" fill="#e7a68a"/>'
           '<ellipse cx="640" cy="232" rx="50" ry="40" fill="#e3b394"/><ellipse cx="626" cy="236" rx="7" ry="10" fill="#6e3a24"/><ellipse cx="660" cy="236" rx="7" ry="10" fill="#6e3a24"/>'
           f'<g id="{p}-eye"><ellipse cx="616" cy="148" rx="10" ry="12" fill="#2b170c"/><circle cx="619" cy="144" r="3.5" fill="#fff"/></g></g>')

    def rig(t0, d):
        return [loop(f"#{p}-tail", "rotation: 14", "74 100", 0.55, t0, d), loop(f"#{p}-chead", "rotation: 5", "545 130", 0.9, t0 + 0.3, d - 0.3),
                loop(f"#{p}-body", "scaleY: 0.985", "300 304", 0.7, t0, d)] + blinks(f"#{p}-eye", "616 148", t0, d)
    return svg, (340, 398), 400, rig


def _dairy(p, pal):
    return _cow(p, pal, True)


def _legs(xs, y, h, w, col, hoof, hh=20):
    return "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{w / 3:.0f}" fill="{col}"/><rect x="{x}" y="{y + h - hh}" width="{w}" height="{hh}" rx="6" fill="{hoof}"/>' for x in xs)


def _eye(gid, x, y, r=8):
    return f'<g id="{gid}"><ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r * 1.2:.1f}" fill="#2b170c"/><circle cx="{x + r * 0.3:.1f}" cy="{y - r * 0.4:.1f}" r="{r * 0.34:.1f}" fill="#fff"/></g>'


def _pig(p, pal, wild=False):
    c0, c1, c2 = ("#7d6250", "#654c3d", "#947763") if wild else ("#f6b3ad", "#e8979a", "#fbcac4")
    l1, l2, l3, l4, blush = ("#5a4335", "#2f231c", "#3a2a21", "#33261e", 0) if wild else ("#d98589", "#8a5058", "#a8636b", "#a8636b", 0.6)
    mane = '<path d="M92 122 L98 74 L126 90 L140 48 L166 70 L190 32 L212 58 L242 26 L262 54 L294 28 L310 58 L342 38 L360 92 Z" fill="#3f2e24"/>' if wild else ""
    tusk = '<path d="M470 224 C 480 214, 484 202, 482 190 C 494 200, 494 222, 480 232 Z" fill="#fffaf0"/>' if wild else ""
    svg = ('<ellipse cx="275" cy="340" rx="230" ry="16" fill="#000" opacity="0.12"/>'
           f'<path id="{p}-atail" d="M66 170 C 40 160, 24 176, 34 190 C 46 202, 58 184, 42 176 C 26 170, 14 186, 20 200" fill="none" stroke="{c1}" stroke-width="9" stroke-linecap="round"/>'
           + _legs((118, 330), 240, 98, 42, l1, l2)
           + f'<g id="{p}-abody">{mane}<path d="M58 184 C 58 90, 140 56, 250 56 C 366 56, 424 100, 424 184 C 424 262, 366 296, 246 296 C 126 296, 58 268, 58 184 Z" fill="{c0}"/>'
           f'<path d="M84 246 C 150 288, 340 290, 402 244 C 376 284, 322 296, 246 296 C 164 296, 110 282, 84 246 Z" fill="{c1}"/><path d="M130 98 C 180 76, 280 72, 336 86" stroke="{c2}" stroke-width="16" stroke-linecap="round" fill="none"/></g>'
           + _legs((168, 372), 250, 90, 46, c0, l3)
           + f'<g id="{p}-ahead"><path d="M372 84 C 352 46, 356 26, 372 20 C 398 24, 424 50, 430 78 Z" fill="{c1}"/><circle cx="426" cy="160" r="86" fill="{c0}"/>'
           f'<path d="M440 86 C 446 46, 466 24, 486 26 C 498 44, 492 82, 474 106 Z" fill="{c1}"/><path d="M452 84 C 458 58, 470 44, 480 44 C 484 60, 480 80, 470 96 Z" fill="{c2}"/>'
           f'<ellipse cx="478" cy="182" rx="40" ry="34" fill="{c1}"/><ellipse cx="466" cy="182" rx="7" ry="11" fill="{l4}"/><ellipse cx="490" cy="182" rx="7" ry="11" fill="{l4}"/>'
           f'<path d="M424 218 C 440 236, 466 236, 480 226" stroke="{l4}" stroke-width="6" stroke-linecap="round" fill="none"/><ellipse cx="410" cy="196" rx="16" ry="11" fill="#ee8f92" opacity="{blush}"/>{tusk}{_eye(p + "-aeye", 432, 138, 9)}</g>')

    def rig(t0, d):
        return [loop(f"#{p}-atail", "rotation: 16", "66 170", 0.35, t0, d), loop(f"#{p}-ahead", "rotation: 5", "380 180", 0.8, t0 + 0.2, d - 0.2),
                loop(f"#{p}-abody", "scaleY: 0.98", "246 296", 0.7, t0, d)] + blinks(f"#{p}-aeye", "432 138", t0, d)
    return svg, (270, 340), 330, rig


def _boar(p, pal):
    return _pig(p, pal, True)


def _chicken(p, pal):
    c0, c1, c2 = "#c96f35", "#a9562a", "#e39a55"
    svg = ('<ellipse cx="200" cy="394" rx="190" ry="14" fill="#000" opacity="0.12"/>'
           # tail plumes, dark green as a native cock's
           f'<g id="{p}-atail"><path d="M92 206 C 20 190, -6 110, 26 52 C 40 110, 76 140, 120 160 Z" fill="#2f5a4a"/><path d="M100 196 C 46 160, 40 80, 76 36 C 80 96, 104 130, 136 156 Z" fill="#3f7a62"/><path d="M80 222 C 24 222, -10 180, -12 130 C 20 166, 60 176, 108 180 Z" fill="#274b3e"/></g>'
           '<g stroke="#e8a23a" stroke-width="11" stroke-linecap="round" fill="none"><path d="M150 312 V386 M150 386 L124 390 M150 386 L178 390"/><path d="M200 312 V386 M200 386 L174 390 M200 386 L230 390"/></g>'
           f'<g id="{p}-abody"><path d="M62 180 C 110 206, 160 190, 192 152 C 204 116, 210 84, 238 72 C 276 62, 298 96, 292 142 C 304 240, 262 328, 170 328 C 88 328, 50 262, 62 180 Z" fill="{c0}"/>'
           f'<path d="M96 288 C 140 322, 224 316, 262 262 C 244 306, 212 328, 170 328 C 138 328, 112 312, 96 288 Z" fill="{c1}"/>'
           f'<path d="M206 118 C 222 156, 254 168, 292 158 C 290 132, 292 110, 286 96 C 270 62, 222 62, 206 118 Z" fill="{c2}"/></g>'
           f'<g id="{p}-awing"><path d="M104 214 C 140 196, 200 198, 226 226 C 220 272, 176 292, 134 280 C 112 270, 100 244, 104 214 Z" fill="{c1}"/><path d="M128 252 C 150 266, 176 266, 196 254 M124 232 C 150 246, 184 246, 208 234" stroke="{c0}" stroke-width="6" stroke-linecap="round" fill="none"/></g>'
           f'<g id="{p}-ahead"><path d="M222 80 C 214 58, 226 46, 238 54 C 240 34, 258 32, 262 50 C 274 38, 290 48, 282 70 C 280 82, 240 92, 222 80 Z" fill="#dc4a3f"/>'
           f'<path d="M210 112 C 210 80, 230 66, 254 66 C 282 66, 296 86, 294 112 C 292 138, 268 146, 250 144 C 226 142, 210 132, 210 112 Z" fill="{c2}"/>'
           f'<path d="M290 98 L328 112 L290 124 Z" fill="#f2b33c"/><path d="M280 126 C 296 130, 298 158, 284 164 C 270 160, 270 134, 280 126 Z" fill="#dc4a3f"/>{_eye(p + "-aeye", 266, 102, 7)}</g>'
           # her chick
           f'<g id="{p}-achick"><path d="M334 366 V388 M352 366 V388" stroke="#e8a23a" stroke-width="6" stroke-linecap="round"/><ellipse cx="342" cy="346" rx="36" ry="30" fill="#ffd968"/><circle cx="358" cy="314" r="25" fill="#ffe07e"/>'
           '<path d="M380 310 L396 317 L380 323 Z" fill="#f08c3a"/><circle cx="365" cy="310" r="4" fill="#2b170c"/><path d="M322 344 C 334 336, 350 340, 354 352 C 342 362, 326 358, 322 344 Z" fill="#f2c04a"/></g>')

    def rig(t0, d):
        return [loop(f"#{p}-atail", "rotation: 5", "100 190", 0.7, t0, d), loop(f"#{p}-ahead", "x: 7, y: 5", "", 0.42, t0 + 0.2, d - 0.2, "power2.inOut"),
                loop(f"#{p}-awing", "rotation: -8", "212 222", 0.55, t0 + 0.6, d - 0.6), loop(f"#{p}-achick", "y: -12", "", 0.28, t0 + 0.1, d - 0.1, "power1.out")] + blinks(f"#{p}-aeye", "266 102", t0, d)
    return svg, (195, 394), 370, rig


def _duck(p, pal):
    c0, c1 = "#fffdf6", "#e6dccb"
    svg = ('<ellipse cx="190" cy="352" rx="176" ry="14" fill="#000" opacity="0.12"/>'
           '<g fill="#f0963a"><path d="M150 290 H164 V334 L196 348 H128 L150 334 Z"/><path d="M212 290 H226 V334 L258 348 H190 L212 334 Z"/></g>'
           f'<path id="{p}-atail" d="M74 196 C 40 176, 14 150, 10 118 C 40 130, 80 140, 112 164 Z" fill="{c1}"/>'
           f'<g id="{p}-abody"><path d="M40 170 C 80 196, 130 172, 176 172 C 216 172, 232 150, 232 104 L306 104 C 308 160, 330 186, 324 232 C 316 288, 256 312, 182 312 C 92 312, 40 254, 40 170 Z" fill="{c0}"/>'
           f'<path d="M66 252 C 120 300, 256 302, 316 252 C 296 294, 246 312, 182 312 C 128 312, 88 290, 66 252 Z" fill="{c1}"/></g>'
           f'<g id="{p}-awing"><path d="M96 206 C 136 184, 206 188, 240 216 C 226 262, 176 276, 136 266 C 112 256, 96 232, 96 206 Z" fill="{c1}"/><path d="M122 234 C 150 248, 186 248, 212 236" stroke="#cfc2ac" stroke-width="6" stroke-linecap="round" fill="none"/></g>'
           f'<g id="{p}-ahead"><circle cx="272" cy="84" r="54" fill="{c0}"/><path d="M232 118 C 250 138, 292 140, 308 122 L306 146 H234 Z" fill="{c0}"/>'
           f'<path d="M314 74 C 336 72, 372 88, 378 100 C 366 112, 330 112, 312 102 Z" fill="#f5a83e"/><path d="M314 92 C 336 96, 360 98, 378 100" stroke="#d97f28" stroke-width="4" fill="none"/>'
           f'<path d="M240 40 C 250 22, 264 24, 268 32 C 276 22, 290 26, 288 36" stroke="{c1}" stroke-width="8" stroke-linecap="round" fill="none"/><ellipse cx="276" cy="106" rx="13" ry="8" fill="#f7b9a4" opacity="0.7"/>{_eye(p + "-aeye", 288, 76, 7)}</g>')

    def rig(t0, d):
        return [loop(f"#{p}-atail", "rotation: 12", "92 170", 0.3, t0, d), loop(f"#{p}-ahead", "rotation: 6", "270 140", 0.75, t0 + 0.2, d - 0.2),
                loop(f"#{p}-awing", "rotation: -10", "226 206", 0.5, t0 + 0.8, d - 0.8)] + blinks(f"#{p}-aeye", "288 76", t0, d)
    return svg, (190, 352), 330, rig


def _goat(p, pal):
    c0, c1, c2 = "#55484c", "#41363a", "#75656a"
    svg = ('<ellipse cx="260" cy="418" rx="220" ry="15" fill="#000" opacity="0.12"/>'
           f'<path id="{p}-atail" d="M84 164 C 60 150, 48 122, 60 104 C 78 116, 98 134, 108 156 Z" fill="{c1}"/>'
           + _legs((122, 330), 246, 170, 28, c1, "#2b2427", 18)
           + f'<g id="{p}-abody"><path d="M76 200 C 74 146, 116 130, 190 134 L330 128 C 392 126, 412 160, 406 214 C 400 268, 366 286, 300 284 L166 288 C 104 288, 78 256, 76 200 Z" fill="{c0}"/>'
           f'<path d="M96 254 C 160 290, 330 288, 392 252 C 372 280, 340 286, 300 284 L166 288 C 130 288, 108 274, 96 254 Z" fill="{c1}"/><path d="M140 152 C 200 142, 270 146, 320 142" stroke="{c2}" stroke-width="12" stroke-linecap="round" fill="none"/></g>'
           + _legs((166, 362), 252, 164, 31, c0, "#2b2427", 18)
           + f'<g id="{p}-ahead"><path d="M322 176 C 350 136, 364 96, 384 60 L446 92 C 440 140, 424 190, 402 228 Z" fill="{c0}"/>'
           '<path d="M396 58 C 380 20, 346 4, 312 14 C 344 22, 364 40, 374 72 Z" fill="#d9c7a6"/><path d="M416 52 C 410 14, 382 -8, 350 -8 C 378 6, 390 28, 396 60 Z" fill="#efe0c0"/>'
           f'<path d="M376 72 C 384 46, 416 40, 440 54 L492 100 C 504 114, 494 136, 474 136 L428 132 C 396 126, 372 104, 376 72 Z" fill="{c0}"/><path d="M462 78 L492 100 C 504 114, 494 136, 474 136 L452 134 C 446 112, 450 92, 462 78 Z" fill="{c2}"/>'
           f'<path d="M388 78 C 362 78, 344 90, 340 104 C 360 112, 384 106, 398 94 Z" fill="{c1}"/><path d="M446 134 C 450 156, 446 176, 438 188 C 428 172, 424 150, 426 132 Z" fill="{c2}"/>'
           f'<circle cx="484" cy="112" r="4.5" fill="#2b2427"/><path d="M462 124 C 470 128, 480 128, 488 124" stroke="#2b2427" stroke-width="4" stroke-linecap="round" fill="none"/><g id="{p}-aeye"><ellipse cx="430" cy="80" rx="9" ry="10" fill="#f0c94f"/><rect x="423" y="77" width="14" height="6" rx="3" fill="#2b170c"/></g></g>')

    def rig(t0, d):
        return [loop(f"#{p}-atail", "rotation: 18", "96 156", 0.3, t0, d), loop(f"#{p}-ahead", "rotation: 6", "372 190", 0.85, t0 + 0.2, d - 0.2),
                loop(f"#{p}-abody", "scaleY: 0.985", "240 288", 0.7, t0, d)] + blinks(f"#{p}-aeye", "430 80", t0, d)
    return svg, (270, 418), 420, rig


def _horse(p, pal):
    c0, c1, c2, mane = "#b0703f", "#925a30", "#c98c5a", "#4a3022"
    svg = ('<ellipse cx="310" cy="508" rx="260" ry="17" fill="#000" opacity="0.12"/>'
           f'<path id="{p}-atail" d="M96 200 C 40 206, 22 270, 34 350 C 50 380, 66 370, 74 346 C 78 296, 84 256, 116 236 Z" fill="{mane}"/>'
           + _legs((134, 392), 290, 216, 36, c1, "#33241c", 24)
           + f'<g id="{p}-abody"><path d="M84 246 C 80 186, 128 170, 200 178 C 270 188, 320 180, 380 172 C 440 168, 470 206, 462 262 C 454 316, 412 330, 350 324 C 290 318, 240 322, 190 334 C 124 340, 88 306, 84 246 Z" fill="{c0}"/>'
           f'<path d="M108 304 C 170 330, 250 300, 340 306 C 392 310, 430 304, 454 288 C 440 322, 402 330, 350 324 C 290 318, 240 322, 190 334 C 150 338, 122 326, 108 304 Z" fill="{c1}"/><path d="M140 196 C 200 196, 260 206, 330 198" stroke="{c2}" stroke-width="14" stroke-linecap="round" fill="none"/></g>'
           + _legs((180, 424), 296, 210, 40, c0, "#33241c", 24)
           + f'<g id="{p}-ahead"><path d="M452 30 C 410 40, 370 100, 348 180 C 372 196, 392 188, 402 170 C 420 120, 446 84, 480 60 Z" fill="{mane}"/>'
           f'<path d="M376 190 C 398 134, 424 84, 464 50 L530 104 C 508 156, 490 218, 456 276 Z" fill="{c0}"/><path d="M468 44 C 462 22, 466 4, 476 -6 C 494 6, 502 24, 504 44 Z" fill="{c1}"/>'
           f'<path d="M454 60 C 466 34, 502 30, 524 50 L588 128 C 602 148, 590 176, 566 174 C 552 172, 540 164, 530 154 L486 130 C 458 112, 446 86, 454 60 Z" fill="{c0}"/><path d="M560 96 L588 128 C 602 148, 590 176, 566 174 C 552 172, 540 164, 532 156 C 532 130, 542 108, 560 96 Z" fill="{c1}"/>'
           f'<path d="M516 48 L556 98 L544 108 L504 58 Z" fill="#fff3df"/><path d="M474 36 C 494 30, 512 44, 514 72 C 500 68, 484 58, 474 36 Z" fill="{mane}"/><circle cx="580" cy="144" r="5" fill="#4a3022"/>'
           f'<path d="M556 164 C 566 164, 576 160, 582 156" stroke="#4a3022" stroke-width="4" stroke-linecap="round" fill="none"/>{_eye(p + "-aeye", 502, 88, 9)}</g>')

    def rig(t0, d):
        return [loop(f"#{p}-atail", "rotation: 10", "104 212", 0.6, t0, d), loop(f"#{p}-ahead", "rotation: 5", "420 230", 0.95, t0 + 0.2, d - 0.2),
                loop(f"#{p}-abody", "scaleY: 0.985", "270 330", 0.7, t0, d)] + blinks(f"#{p}-aeye", "502 88", t0, d)
    return svg, (310, 508), 510, rig


def _pet(p, cat):
    """A pet sitting to the front, its bowl beside it."""
    c0, c1, c2 = ("#8d949c", "#717880", "#f7f4ee") if cat else ("#e3a865", "#c98c4a", "#fff6e6")
    ears = (f'<path d="M84 96 L72 10 L140 48 Z M236 96 L248 10 L180 48 Z" fill="{c0}"/><path d="M92 74 L86 34 L120 54 Z M228 74 L234 34 L200 54 Z" fill="#f2b3aa"/>' if cat else
            f'<path d="M80 88 C 66 44, 74 14, 92 10 C 116 20, 134 42, 138 62 Z M240 88 C 254 44, 246 14, 228 10 C 204 20, 186 42, 182 62 Z" fill="{c1}"/><path d="M92 68 C 86 46, 88 32, 96 28 C 108 36, 116 48, 118 58 Z M228 68 C 234 46, 232 32, 224 28 C 212 36, 204 48, 202 58 Z" fill="#f2c39a"/>')
    tail = ("M228 372 C 300 380, 330 320, 302 268 C 292 250, 270 258, 278 276 C 292 316, 268 338, 222 330 Z" if cat else
            "M222 340 C 270 340, 306 306, 300 262 C 294 232, 256 230, 250 258 C 248 276, 266 282, 272 272 C 274 296, 250 308, 220 304 Z")
    face = (f'<path d="M136 48 V74 M160 42 V72 M184 48 V74" stroke="{c1}" stroke-width="10" stroke-linecap="round"/>'
            '<path d="M152 134 H168 L160 144 Z" fill="#e58f8a" stroke="#e58f8a" stroke-width="5" stroke-linejoin="round"/><path d="M160 146 C 158 160, 142 162, 136 154 M160 146 C 162 160, 178 162, 184 154" stroke="#4a4f55" stroke-width="4.5" stroke-linecap="round" fill="none"/>'
            '<path d="M104 136 L62 128 M104 148 L62 152 M216 136 L258 128 M216 148 L258 152" stroke="#c4c9ce" stroke-width="4" stroke-linecap="round"/>' if cat else
            '<path d="M146 166 C 146 194, 174 194, 174 166 Z" fill="#ee8a86"/><ellipse cx="160" cy="132" rx="16" ry="12" fill="#3a2a22"/><path d="M160 144 V156 M160 156 C 150 170, 132 168, 126 158 M160 156 C 170 170, 188 168, 194 158" stroke="#3a2a22" stroke-width="5" stroke-linecap="round" fill="none"/>')
    svg = ('<ellipse cx="190" cy="404" rx="190" ry="14" fill="#000" opacity="0.12"/>'
           f'<path id="{p}-atail" d="{tail}" fill="{c1}"/>'
           f'<g id="{p}-abody"><path d="M92 210 C 70 270, 58 330, 72 392 H248 C 262 330, 250 270, 228 210 Z" fill="{c0}"/><path d="M122 206 C 112 270, 116 320, 130 346 H190 C 204 320, 208 270, 198 206 Z" fill="{c2}"/>'
           f'<path d="M64 392 C 50 350, 70 316, 102 318 C 118 340, 118 372, 112 392 Z M256 392 C 270 350, 250 316, 218 318 C 202 340, 202 372, 208 392 Z" fill="{c1}"/></g>'
           f'<rect x="118" y="300" width="36" height="96" rx="16" fill="{c0}"/><rect x="166" y="300" width="36" height="96" rx="16" fill="{c0}"/><ellipse cx="134" cy="392" rx="25" ry="12" fill="{c2}"/><ellipse cx="186" cy="392" rx="25" ry="12" fill="{c2}"/>'
           f'<path d="M104 204 C 130 226, 190 226, 216 204 L214 226 C 188 246, 132 246, 106 226 Z" fill="{"#4a6fa5" if cat else "#dc4a3f"}"/><circle cx="160" cy="244" r="13" fill="#f2c94c"/><path d="M152 246 H168" stroke="#b98a1e" stroke-width="3.5"/>'
           f'<g id="{p}-ahead">{ears}<path d="M68 122 C 66 66, 108 42, 160 42 C 212 42, 254 66, 252 122 C 250 186, 208 214, 160 214 C 112 214, 70 186, 68 122 Z" fill="{c0}"/>'
           f'<path d="M104 160 C 104 126, 138 118, 160 {"118" if cat else "88"} C 182 118, 216 126, 216 160 C 212 196, 186 212, 160 212 C 134 212, 108 196, 104 160 Z" fill="{c2}"/>{face}'
           f'<g id="{p}-aeye"><ellipse cx="116" cy="112" rx="11" ry="13" fill="#2b170c"/><ellipse cx="204" cy="112" rx="11" ry="13" fill="#2b170c"/><circle cx="120" cy="107" r="4" fill="#fff"/><circle cx="208" cy="107" r="4" fill="#fff"/></g></g>'
           f'<g><path d="M302 372 C 306 340, 382 340, 386 372 Z" fill="#a8693a"/><circle cx="326" cy="354" r="8" fill="#c98450"/><circle cx="348" cy="348" r="8" fill="#8f5528"/><circle cx="366" cy="358" r="8" fill="#c98450"/><path d="M288 368 H400 L388 404 H300 Z" fill="{"#e2725b" if cat else "#4f8fb8"}"/><rect x="284" y="362" width="120" height="13" rx="6" fill="{"#ee9480" if cat else "#76b0d4"}"/></g>')

    def rig(t0, d):
        return [loop(f"#{p}-atail", f"rotation: {8 if cat else 16}", "232 340", 0.8 if cat else 0.22, t0, d), loop(f"#{p}-ahead", "rotation: 6", "160 214", 0.9, t0 + 0.3, d - 0.3),
                loop(f"#{p}-abody", "scaleY: 0.985", "160 392", 0.7, t0, d)] + blinks(f"#{p}-aeye", "160 112", t0, d)
    return svg, (195, 404), 400, rig


def _dog(p, pal):
    return _pet(p, False)


def _cat(p, pal):
    return _pet(p, True)


def _bee(p, pal):
    """A wooden hive in the flowers, bees around it."""
    def one(i, x, y, k, flip=1):
        return (f'<g id="{p}-abee{i}"><g transform="translate({x} {y}) scale({k * flip} {k})"><g id="{p}-abw{i}"><ellipse cx="-6" cy="-36" rx="17" ry="28" fill="#e8f6fb" opacity="0.92" transform="rotate(-24 -6 -36)" stroke="#a9cbd8" stroke-width="2"/>'
                '<ellipse cx="14" cy="-36" rx="15" ry="26" fill="#f4fbfd" opacity="0.92" transform="rotate(14 14 -36)" stroke="#a9cbd8" stroke-width="2"/></g>'
                f'<clipPath id="{p}-abc{i}"><ellipse cx="0" cy="0" rx="42" ry="27"/></clipPath><path d="M-40 0 L-54 3 L-40 7 Z" fill="#3b2a22"/><ellipse cx="0" cy="0" rx="42" ry="27" fill="#ffc83d"/>'
                f'<g clip-path="url(#{p}-abc{i})"><rect x="-26" y="-30" width="13" height="60" fill="#3b2a22"/><rect x="-3" y="-30" width="13" height="60" fill="#3b2a22"/></g>'
                '<circle cx="36" cy="-3" r="20" fill="#ffd968"/><circle cx="42" cy="-7" r="4.5" fill="#2b170c"/><path d="M36 4 Q43 10 49 4" stroke="#2b170c" stroke-width="3" fill="none" stroke-linecap="round"/><path d="M36 -22 Q40 -36 50 -38 M46 -19 Q54 -30 62 -30" stroke="#3b2a22" stroke-width="3.5" fill="none" stroke-linecap="round"/></g></g>')

    def flower(x, y, col):
        return (f'<path d="M{x} {y} V398" stroke="#5f9a4a" stroke-width="7" stroke-linecap="round"/><path d="M{x} {y + 46} q 22 -18 34 -6 q -10 16 -34 6 Z" fill="#6fae5a"/>'
                + "".join(f'<circle cx="{x + dx}" cy="{y + dy}" r="13" fill="{col}"/>' for dx, dy in ((0, -15), (14, -4), (9, 12), (-9, 12), (-14, -4))) + f'<circle cx="{x}" cy="{y}" r="9" fill="#f2c94c"/>')
    svg = ('<ellipse cx="210" cy="402" rx="205" ry="14" fill="#000" opacity="0.12"/><rect x="100" y="366" width="26" height="36" fill="#9a6a3e"/><rect x="274" y="366" width="26" height="36" fill="#9a6a3e"/>'
           '<rect x="80" y="246" width="240" height="126" rx="8" fill="#eebf6a"/><rect x="80" y="246" width="240" height="14" fill="#d29f49"/><rect x="80" y="132" width="240" height="118" rx="8" fill="#f6cf80"/><rect x="80" y="132" width="240" height="14" fill="#d9a955"/>'
           '<path d="M290 132 H320 V372 H290 Z" fill="#a8702a" opacity="0.16"/><rect x="60" y="102" width="280" height="34" rx="10" fill="#7d97a6"/><rect x="60" y="102" width="280" height="12" rx="6" fill="#a3b9c4"/>'
           '<rect x="164" y="180" width="72" height="16" rx="8" fill="#b9803a"/><rect x="164" y="294" width="72" height="16" rx="8" fill="#b9803a"/><rect x="136" y="342" width="128" height="16" rx="8" fill="#4a3022"/><rect x="118" y="362" width="164" height="13" rx="5" fill="#c08c42"/>'
           + flower(22, 312, "#f29ab0") + flower(368, 330, "#ffffff") + flower(402, 296, "#f29ab0")
           + one(0, 64, 60, 0.9) + one(1, 330, 34, 1.05, -1) + one(2, 238, 270, 0.72))

    def rig(t0, d):
        js = [loop(f"#{p}-abee{i}", pr, "", per, t0 + 0.1 * i, d - 0.1 * i) for i, (pr, per) in enumerate((("x: 34, y: -22", 0.8), ("x: -40, y: 26", 0.95), ("x: 26, y: 20", 0.65)))]
        return js + [loop(f"#{p}-abw{i}", "scaleY: 0.45", "4 -12", 0.1, t0, d, "none") for i in range(3)]
    return svg, (210, 402), 410, rig


def _silkworm(p, pal, larva=False):
    """Silkworms on mulberry leaves in a woven tray, two cocoons beside them; or the larvae that eat food waste, on scraps."""
    w0, w1, w2 = ("#d9b184", "#c99b6a", "#a87a4a") if larva else ("#fffaf0", "#f3ead9", "#d9ccb4")
    g = ("#a8b04a", "#c9a24a", "#8fae52", "#d9b95a", "#b08a4a") if larva else ("#6fae5a", "#82c06a", "#6fae5a", "#93cc74", "#7ab864")
    def leaf(x, y, rot, k, col):
        return (f'<g transform="translate({x} {y}) rotate({rot}) scale({k})"><path d="M0 0 C 20 -52, 86 -62, 132 -8 C 92 40, 26 44, 0 0 Z" fill="{col}"/><path d="M4 0 C 44 -10, 84 -12, 124 -8 M42 -8 L60 -34 M42 -8 L62 18 M76 -11 L92 -32 M76 -11 L94 12" stroke="#4f8a43" stroke-width="4" fill="none" stroke-linecap="round"/></g>')

    def worm(i, x, y, k, flip=1):
        seg = "".join(f'<ellipse cx="{24 * q}" cy="{-9 * (1.6 if q == 3 else 1 if q in (2, 4) else 0):.0f}" rx="21" ry="{22 - (4 if q == 0 else 0)}" fill="{w0 if q % 2 else w1}" stroke="{w2}" stroke-width="2"/>' for q in range(7))
        return (f'<g id="{p}-awm{i}"><g transform="translate({x} {y}) scale({k * flip} {k})">{"".join(f"<path d=\"M{24 * q} 16 v10\" stroke=\"#d9b98f\" stroke-width=\"7\" stroke-linecap=\"round\"/>" for q in range(1, 7))}{seg}'
                f'<g id="{p}-awh{i}"><circle cx="164" cy="-10" r="22" fill="{w0}" stroke="{w2}" stroke-width="2"/><circle cx="171" cy="-14" r="4.5" fill="#2b170c"/><path d="M166 -2 Q173 3 179 -3" stroke="#8a6a4a" stroke-width="3" fill="none" stroke-linecap="round"/><circle cx="160" cy="-2" r="5" fill="#f7b9a4" opacity="0.8"/></g></g></g>')
    svg = ('<ellipse cx="260" cy="272" rx="256" ry="15" fill="#000" opacity="0.12"/><path d="M14 176 C 20 240, 80 270, 260 270 C 440 270, 500 240, 506 176 Z" fill="#c48f52"/>'
           '<path d="M30 206 C 120 246, 400 246, 490 206 M52 232 C 140 262, 380 262, 468 232" stroke="#a87238" stroke-width="7" fill="none" stroke-dasharray="26 12"/>'
           '<ellipse cx="260" cy="174" rx="248" ry="54" fill="#ddb074"/><ellipse cx="260" cy="172" rx="226" ry="42" fill="#b98548"/>'
           + leaf(56, 178, -8, 1.2, g[0]) + leaf(190, 194, 4, 1.25, g[1]) + leaf(320, 172, -4, 1.15, g[2]) + leaf(130, 160, -14, 1.1, g[3]) + leaf(280, 150, 6, 1.1, g[4])
           + "".join(f'<g transform="translate({x} {y}) rotate({ro})"><ellipse cx="0" cy="0" rx="44" ry="28" fill="#fffdf6" stroke="#e2d6c0" stroke-width="2"/><path d="M-26 -10 C -8 -20, 12 -18, 28 -8 M-30 4 C -8 -6, 14 -4, 32 6 M-20 16 C -4 8, 12 10, 24 16" stroke="#e6dcc8" stroke-width="3" fill="none"/></g>' for x, y, ro in ((408, 134, -14), (446, 176, 10))) * (not larva)
           + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#f08a35"/><circle cx="{x}" cy="{y}" r="{r * 0.72:.0f}" fill="#f8b063"/><circle cx="{x}" cy="{y}" r="{r * 0.3:.0f}" fill="#f08a35"/>' for x, y, r in ((410, 144, 30), (448, 178, 26), (80, 190, 22))) * larva
           + worm(0, 78, 136, 1.05) + worm(1, 178, 188, 1.15))

    def rig(t0, d):
        js = [loop(f"#{p}-awm{i}", "scaleX: 0.94, scaleY: 1.06", f"{x} {y}", 0.6 + 0.1 * i, t0 + 0.2 * i, d - 0.2 * i) for i, (x, y) in enumerate(((78, 160), (178, 214)))]
        return js + [loop(f"#{p}-awh{i}", f"rotation: {-14 if i else 12}", "146 -6", 0.5 + 0.12 * i, t0 + 0.1, d - 0.1) for i in range(2)]
    return svg, (260, 272), 250, rig


def _larva(p, pal):
    return _silkworm(p, pal, True)


def _rice(p, pal, dry=False):
    svg = ('<ellipse cx="160" cy="394" rx="172" ry="26" fill="#8a5f3f"/><ellipse cx="160" cy="387" rx="140" ry="15" fill="#a5764f"/>') if dry else '<ellipse cx="160" cy="392" rx="170" ry="26" fill="#7fb7c9"/><ellipse cx="160" cy="386" rx="130" ry="12" fill="#a9d6e2"/>'
    xs = (60, 110, 160, 210, 260)
    for i, x in enumerate(xs):
        top = 150 + (i % 2) * 24
        gr = ""
        for k in range(0 if dry else 7):
            t = k / 6
            gx = (1 - t) ** 2 * (x + 10) + 2 * (1 - t) * t * (x + 46) + t * t * (x + 56)
            gy = (1 - t) ** 2 * top + 2 * (1 - t) * t * (top - 10) + t * t * (top + 64)
            gr += f'<ellipse cx="{gx:.1f}" cy="{gy:.1f}" rx="7" ry="11" fill="{"#e9c357" if k % 2 else "#f2d272"}" transform="rotate({20 + 60 * t:.0f} {gx:.1f} {gy:.1f})"/>'
        head = f'<path d="M{x + 10} {top} Q {x + 46} {top - 10} {x + 56} {top + 64}" stroke="#c9a53a" stroke-width="4" fill="none"/>'
        if dry:  # an upright ear with long awns
            head = "".join(f'<path d="M{x + 10 + 7 * q} {top - 10 * k} l{26 * q} {-62 - 4 * k}" stroke="#d9b75c" stroke-width="3" stroke-linecap="round"/>' for k in range(5) for q in (-1, 1))
            gr = "".join(f'<ellipse cx="{x + 10 + 9 * q}" cy="{top + 4 - 17 * k}" rx="9" ry="13" fill="{"#e9c357" if k % 2 else "#f2d272"}" transform="rotate({22 * q} {x + 10 + 9 * q} {top + 4 - 17 * k})"/>' for k in range(5) for q in (-1, 1))
        svg += (f'<g id="{p}-s{i}"><path d="M{x} 384 C {x} 300, {x + 6} 220, {x + 10} {top}" stroke="#7fae4c" stroke-width="8" fill="none" stroke-linecap="round"/>'
                f'<path d="M{x} 364 C {x - 40} 304, {x - 60} 254, {x - 70} 204 C {x - 40} 254, {x - 14} 304, {x + 4} 354 Z" fill="#8cbf55"/>'
                f'<path d="M{x} 334 C {x + 40} 274, {x + 60} 234, {x + 72} 194 C {x + 46} 244, {x + 20} 294, {x + 2} 329 Z" fill="#9fcb62"/>'
                f'{head}{gr}</g>')

    def rig(t0, d):
        return [loop(f"#{p}-s{i}", f"rotation: {4 if i % 2 else -4}", f"{x} 384", 0.9 + 0.13 * i, t0 + 0.1 * i, d - 0.1 * i) for i, x in enumerate(xs)]
    return svg, (160, 410), 400, rig


def _wheat(p, pal):
    """Barley, wheat and the other grains of a dry field: upright ears on bare soil."""
    return _rice(p, pal, dry=True)


def _plant(p, pal):
    leaves = [("M150 180 C 110 170, 70 140, 60 100 C 100 104, 136 136, 150 180 Z", "#6fae5a", "150 180", -6),
              ("M150 160 C 190 150, 230 120, 240 80 C 200 84, 164 116, 150 160 Z", "#82c06a", "150 160", 6),
              ("M150 120 C 126 104, 110 76, 112 44 C 136 58, 150 88, 150 120 Z", "#6fae5a", "150 120", -7),
              ("M150 110 C 170 90, 196 74, 214 70 C 204 96, 180 112, 150 110 Z", "#93cc74", "150 110", 7)]
    svg = ('<ellipse cx="150" cy="414" rx="130" ry="14" fill="#000" opacity="0.12"/>'
           '<ellipse cx="150" cy="214" rx="104" ry="14" fill="#6b4a33"/><path d="M150 214 C 148 170, 152 130, 150 90" stroke="#5f9a4a" stroke-width="9" fill="none" stroke-linecap="round"/>'
           + "".join(f'<path id="{p}-lf{i}" d="{d}" fill="{f}"/>' for i, (d, f, _, _) in enumerate(leaves))
           + '<rect x="34" y="200" width="232" height="40" rx="12" fill="#e4885a"/>'
           '<path d="M48 236 L252 236 L230 400 C 228 408, 222 412, 214 412 L86 412 C 78 412, 72 408, 70 400 Z" fill="#d06f43"/>'
           '<rect x="92" y="296" width="116" height="90" rx="16" fill="#fdf3e7" opacity="0.92"/>'
           f'<rect id="{p}-wl" x="98" y="336" width="104" height="44" rx="10" fill="#8fd0ea"/>'
           + "".join(f'<path id="{p}-dr{i}" d="M{112 + 34 * i} 304 C {106 + 34 * i} 314, {106 + 34 * i} 320, {112 + 34 * i} 322 C {118 + 34 * i} 320, {118 + 34 * i} 314, {112 + 34 * i} 304 Z" fill="#5fb6dc"/>'
                     for i in range(3)))

    def rig(t0, d):
        js = [loop(f"#{p}-lf{i}", f"rotation: {r}", o, 0.8 + 0.15 * i, t0 + 0.08 * i, d) for i, (_, _, o, r) in enumerate(leaves)]
        js.append(loop(f"#{p}-wl", "scaleY: 1.12", "150 380", 1.2, t0, d))
        n = max(1, int((d - 0.5) / 1.6) - 1)
        js += [f'    tl.fromTo("#{p}-dr{i}", {{ y: 0, opacity: 0 }}, {{ y: 22, opacity: 1, duration: 1.4, ease: "power1.in", repeat: {n}, repeatDelay: 0.2 }}, {t0 + 0.45 * i:.2f});' for i in range(3)]
        return js
    return svg, (150, 414), 410, rig


def _beer(p, pal):
    a1 = pal[0]
    svg = (f'<defs><linearGradient id="{p}-bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f8bd45"/><stop offset="1" stop-color="#e5841c"/></linearGradient></defs>'
           '<ellipse cx="180" cy="412" rx="180" ry="14" fill="#000" opacity="0.12"/>'
           f'<g id="{p}-bt"><rect x="300" y="52" width="38" height="14" rx="4" fill="#c9a227"/><rect x="304" y="60" width="30" height="70" rx="8" fill="#5b3418"/>'
           '<path d="M286 170 C 286 140, 304 130, 304 120 L334 120 C 334 130, 352 140, 352 170 L352 396 C 352 404, 346 410, 338 410 L300 410 C 292 410, 286 404, 286 396 Z" fill="#6b3d1c"/>'
           f'<rect x="290" y="240" width="58" height="84" rx="6" fill="{a1}"/><path d="M302 268 H336 M302 288 H328" stroke="#fff" stroke-width="6" stroke-linecap="round"/></g>'
           '<path d="M200 190 C 250 190, 258 230, 258 270 C 258 320, 238 340, 200 342" stroke="#dfeef3" stroke-width="22" fill="none"/>'
           '<rect x="20" y="130" width="190" height="282" rx="26" fill="#e6f2f6" opacity="0.7"/>'
           f'<rect x="32" y="160" width="166" height="240" rx="18" fill="url(#{p}-bg)"/>'
           '<rect x="50" y="190" width="16" height="180" rx="8" fill="#fff" opacity="0.35"/>'
           + "".join(f'<circle id="{p}-bb{i}" cx="{80 + 22 * i}" cy="384" r="{4 + i % 3}" fill="#fff" opacity="0"/>' for i in range(5))
           + f'<path id="{p}-foam" d="M22 166 C 10 140, 30 112, 58 120 C 70 96, 108 92, 122 112 C 140 92, 180 98, 186 120 C 214 116, 222 148, 208 168 Z" fill="#fffaf0"/>')

    def rig(t0, d):
        n = max(1, int((d - 0.6) / 1.7) - 1)
        js = [f'    tl.fromTo("#{p}-bb{i}", {{ y: 0, opacity: 0.85 }}, {{ y: -200, opacity: 0, duration: 1.6, ease: "none", repeat: {n}, repeatDelay: 0.1 }}, {t0 + 0.3 * i:.2f});' for i in range(5)]
        js.append(loop(f"#{p}-foam", "scaleY: 1.06", "115 166", 0.8, t0, d))
        js.append(loop(f"#{p}-bt", "rotation: 2", "319 410", 1.3, t0 + 0.4, d - 0.4))
        return js
    return svg, (180, 412), 410, rig


def _bowl(p, pal):
    svg = ('<ellipse cx="180" cy="268" rx="150" ry="12" fill="#000" opacity="0.12"/>'
           + "".join(f'<path id="{p}-st{i}" d="M{120 + 60 * i} 100 q 16 -22 0 -44 q -16 -22 0 -44" stroke="#c9bdb0" stroke-width="9" fill="none" stroke-linecap="round" opacity="0"/>' for i in range(3))
           + '<path d="M60 160 C 70 110, 130 92, 180 96 C 240 92, 292 112, 300 160 Z" fill="#fffaf2"/>'
           + "".join(f'<ellipse cx="{x}" cy="{y}" rx="7" ry="4" fill="#efe4d2" transform="rotate({r} {x} {y})"/>' for x, y, r in ((120, 130, 20), (160, 116, -10), (210, 120, 30), (250, 138, -20), (190, 140, 10)))
           + '<path d="M196 104 C 206 86, 224 82, 236 88 C 226 100, 212 106, 196 104 Z" fill="#7fae5a"/>'
           '<path d="M20 150 L340 150 C 336 220, 270 262, 180 262 C 90 262, 24 220, 20 150 Z" fill="#3f6f8f"/>'
           '<path d="M34 186 C 100 204, 260 204, 326 186" stroke="#e7eef2" stroke-width="10" fill="none"/>'
           '<ellipse cx="180" cy="150" rx="160" ry="14" fill="#2f5a76"/><rect x="130" y="254" width="100" height="14" rx="6" fill="#2f5a76"/>'
           '<g stroke="#9a6a3e" stroke-width="9" stroke-linecap="round"><path d="M236 36 L340 140"/><path d="M262 28 L350 128"/></g>')

    def rig(t0, d):
        n = max(0, int((d - 3.0) / 2.0))  # plume i ends at t0 + 0.5 i + 2 n + 2 <= t0 + d (the last plume starts 1 s late)
        return [f'    tl.fromTo("#{p}-st{i}", {{ y: 10, opacity: 0 }}, {{ y: -40, opacity: 0.9, duration: 1.0, ease: "sine.out", yoyo: true, repeat: {2 * n + 1}, repeatDelay: 0 }}, {t0 + 0.5 * i:.2f});' for i in range(3)]
    return svg, (180, 268), 270, rig


def _tteok(p, pal):
    """Rice-cake sticks piled on a wooden board (the product itself, in front; nothing hides it)."""
    def stick(i, x, y, w=210, h=64):
        ex, ey, r = x + w - h * 0.3, y + h / 2, h / 2  # the cut face
        return (f'<g id="{p}-tk{i}"><path d="M{x + r} {y} H{ex} V{y + h} H{x + r} A{r} {r} 0 0 1 {x + r} {y} Z" fill="url(#{p}-tb)"/>'
                f'<ellipse cx="{ex}" cy="{ey}" rx="{h * 0.3}" ry="{r}" fill="#f3e7d2" stroke="#e2d0b3" stroke-width="2"/>'
                f'<path d="M{ex - 5} {ey + r * 0.55:.0f} C {ex - 13} {ey + 4}, {ex - 11} {ey - r * 0.5:.0f}, {ex} {ey - r * 0.68:.0f}" stroke="#fffaf0" stroke-width="5" stroke-linecap="round" fill="none"/>'
                f'<path d="M{x + 32} {y + 13} H{x + w * 0.52:.0f} M{x + w * 0.6:.0f} {y + 13} h14" stroke="#fff" stroke-width="8" stroke-linecap="round"/></g>')
    svg = (f'<defs><linearGradient id="{p}-tb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fffdf7"/><stop offset="0.55" stop-color="#fbf2e3"/>'
           '<stop offset="1" stop-color="#e2cfb2"/></linearGradient></defs>'
           '<ellipse cx="200" cy="262" rx="200" ry="13" fill="#000" opacity="0.12"/>'
           + "".join(f'<path id="{p}-st{i}" d="M{140 + 60 * i} 60 q 16 -22 0 -44 q -16 -22 0 -44" stroke="#c9bdb0" stroke-width="9" fill="none" stroke-linecap="round" opacity="0"/>' for i in range(3))
           + '<rect x="10" y="222" width="380" height="30" rx="12" fill="#b88454"/><rect x="10" y="222" width="380" height="12" rx="6" fill="#cf9b68"/>'
           '<rect x="60" y="250" width="34" height="12" rx="4" fill="#9a6a3e"/><rect x="306" y="250" width="34" height="12" rx="4" fill="#9a6a3e"/>'
           '<path d="M40 241 H150 M190 245 H350" stroke="#a87549" stroke-width="2" stroke-linecap="round" opacity="0.6"/>'
           '<ellipse cx="200" cy="223" rx="172" ry="5" fill="#6b431f" opacity="0.28"/>'
           + stick(0, 26, 158, 178) + stick(1, 196, 158, 178)
           + '<ellipse cx="200" cy="160" rx="92" ry="6" fill="#b99b72" opacity="0.4"/>' + stick(2, 104, 96, 190)
           + '<path d="M288 162 C 300 136, 328 130, 344 142 C 332 160, 312 168, 288 162 Z" fill="#7fae5a"/>')

    def rig(t0, d):
        n = max(0, int((d - 3.0) / 2.0))  # plume i ends at t0 + 0.5 i + 2 n + 2 <= t0 + d (the last plume starts 1 s late)
        js = [f'    tl.fromTo("#{p}-st{i}", {{ y: 10, opacity: 0 }}, {{ y: -40, opacity: 0.9, duration: 1.0, ease: "sine.out", yoyo: true, repeat: {2 * n + 1}, repeatDelay: 0 }}, {t0 + 0.5 * i:.2f});' for i in range(3)]
        js.append(loop(f"#{p}-tk2", "scaleY: 0.92, scaleX: 1.03", "201 160", 0.9, t0 + 0.3, d - 0.3))
        return js
    return svg, (200, 262), 270, rig


def _meat(p, pal):
    """Meat and what is made of it: a marbled cut and a string of sausages on a board, a sprig of herbs."""
    def link(i, x, y, r):
        return (f'<g id="{p}-sg{i}"><g transform="translate({x} {y}) rotate({r})"><rect x="-64" y="-27" width="128" height="54" rx="27" fill="#b4523c"/><path d="M-50 12 C -20 26, 26 26, 52 10 C 46 22, 38 27, 30 27 H-36 C -44 27, -48 20, -50 12 Z" fill="#8f3a2a"/>'
                '<path d="M-40 -14 H14 M28 -14 H36" stroke="#e39a80" stroke-width="8" stroke-linecap="round"/><path d="M-24 4 l14 12 M6 2 l14 12" stroke="#7f3023" stroke-width="5" stroke-linecap="round"/></g></g>')
    svg = ('<ellipse cx="210" cy="286" rx="214" ry="13" fill="#000" opacity="0.12"/>'
           + "".join(f'<path id="{p}-st{i}" d="M{150 + 62 * i} 52 q 16 -20 0 -40 q -16 -20 0 -40" stroke="#c9bdb0" stroke-width="9" fill="none" stroke-linecap="round" opacity="0"/>' for i in range(3))
           + '<rect x="6" y="244" width="408" height="32" rx="13" fill="#b88454"/><rect x="6" y="244" width="408" height="13" rx="6.5" fill="#cf9b68"/><path d="M40 265 H150 M200 268 H372" stroke="#a87549" stroke-width="2" stroke-linecap="round" opacity="0.6"/>'
           '<ellipse cx="206" cy="246" rx="186" ry="5" fill="#6b431f" opacity="0.28"/>'
           # the cut: fat rim, lean, marbling
           f'<g id="{p}-ct"><path d="M34 244 C 14 206, 22 140, 70 110 C 122 78, 196 92, 214 142 C 226 178, 214 222, 196 244 Z" fill="#f6e3d3"/><path d="M52 236 C 38 204, 44 152, 84 128 C 126 104, 184 114, 196 152 C 204 184, 194 218, 182 236 Z" fill="#c8453f"/>'
           '<path d="M52 236 C 48 224, 46 212, 47 198 C 74 222, 140 226, 194 204 C 191 217, 187 228, 182 236 Z" fill="#a93631" opacity="0.7"/>'
           '<path d="M72 168 C 94 152, 104 176, 128 160 M112 138 C 128 130, 140 142, 160 134 M84 204 C 104 190, 122 208, 146 192 M150 172 C 164 162, 172 174, 184 168 M66 188 C 74 184, 78 190, 84 186" stroke="#f3c9b8" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M42 150 C 50 130, 64 118, 82 110" stroke="#fffaf2" stroke-width="7" fill="none" stroke-linecap="round"/></g>'
           # sausages, two behind and two in front, joined by their twisted ends
           + '<path d="M296 164 C 304 150, 316 150, 322 164 M262 216 C 250 206, 244 208, 236 214" stroke="#8f3a2a" stroke-width="6" fill="none" stroke-linecap="round"/>'
           + link(0, 252, 172, -8) + link(1, 352, 168, 10) + link(2, 338, 218, 0) + link(3, 214, 218, 0)
           + f'<g id="{p}-hb"><path d="M388 238 C 396 200, 398 170, 392 134" stroke="#4d8640" stroke-width="5" fill="none" stroke-linecap="round"/>'
           + "".join(f'<path d="M{x} {y} q {18 * k} -20 {34 * k} -14 q {-8 * k} 20 {-34 * k} 14 Z" fill="{f}"/>' for x, y, k, f in ((394, 216, 1, "#6fae5a"), (396, 196, -1, "#5a9444"), (397, 176, 1, "#7fbb5c"), (396, 158, -1, "#6fae5a"), (393, 142, 1, "#5a9444"))) + '</g>')

    def rig(t0, d):
        n = max(0, int((d - 3.0) / 2.0))
        js = [f'    tl.fromTo("#{p}-st{i}", {{ y: 10, opacity: 0 }}, {{ y: -40, opacity: 0.9, duration: 1.0, ease: "sine.out", yoyo: true, repeat: {2 * n + 1}, repeatDelay: 0 }}, {t0 + 0.5 * i:.2f});' for i in range(3)]
        return js + [loop(f"#{p}-ct", "scaleY: 0.96, scaleX: 1.015", "120 244", 1.0, t0 + 0.2, d - 0.2), loop(f"#{p}-hb", "rotation: 5", "388 238", 1.2, t0, d)] + \
            [loop(f"#{p}-sg{i}", "y: -7", o, 0.8, t0 + 0.2 + 0.15 * i, d - 0.7) for i, o in ((0, "252 172"), (1, "352 168"))]
    return svg, (210, 286), 290, rig


def _sausage(p, pal):
    """Sausages alone, piled on the board of _meat."""
    svg, _, nat, rig0 = _meat(p, pal)
    a, b = svg.index(f'<g id="{p}-ct">'), svg.index(f'<g id="{p}-hb">')
    def link(i, x, y, r):
        old = svg[svg.index(f'<g id="{p}-sg{i % 4}">'):]
        old = old[:old.index("</g></g>") + 8].replace(f'{p}-sg{i % 4}"', f'{p}-sg{i}"')
        return re.sub(r"translate\([^)]*\) rotate\([^)]*\)", f"translate({x} {y}) rotate({r})", old, count=1)
    at = ((1, 208, 122, -5), (0, 142, 171, 4), (2, 276, 171, -3), (3, 80, 218, 0), (4, 208, 218, 0), (5, 330, 218, 0))
    pile = "".join(link(*q) for q in at)

    def rig(t0, d):
        return [j for j in rig0(t0, d) if f"{p}-ct" not in j and f"{p}-sg" not in j] + [loop(f"#{p}-sg1", "y: -8, rotation: 1.5", "208 122", 0.8, t0 + 0.2, d - 0.2)]
    return svg[:a] + pile + svg[b:], (210, 286), nat, rig


def _onggi(gid, x, y, k):
    """An earthenware jar standing at (x, y); its lid is the group gid."""
    return (f'<g transform="translate({x} {y}) scale({k})"><path d="M-78 -262 C -150 -214, -158 -104, -92 0 L92 0 C 158 -104, 150 -214, 78 -262 Z" fill="#7a4327"/>'
            '<path d="M-78 -262 C -150 -214, -158 -104, -92 0 L-58 0 C -112 -104, -108 -214, -44 -262 Z" fill="#a4643c"/>'
            '<path d="M34 0 C 92 -92, 92 -206, 46 -262 L78 -262 C 150 -214, 158 -104, 92 0 Z" fill="#5f321c"/>'
            '<path d="M-112 -146 C -72 -168, -44 -124, 0 -146 C 44 -168, 72 -124, 113 -146" stroke="#c98d5e" stroke-width="7" fill="none" stroke-linecap="round" opacity="0.75"/>'
            '<path d="M-96 -196 C -106 -168, -108 -140, -104 -112" stroke="#e2b48d" stroke-width="11" fill="none" stroke-linecap="round" opacity="0.8"/>'
            '<rect x="-90" y="-278" width="180" height="22" rx="11" fill="#8f5231"/>'
            f'<g id="{gid}"><path d="M-104 -278 C -96 -314, 96 -314, 104 -278 Z" fill="#8a4d2d"/><path d="M-104 -278 C -96 -314, -20 -308, 0 -306 C -40 -300, -66 -292, -72 -278 Z" fill="#b0714a"/>'
            '<rect x="-22" y="-324" width="44" height="22" rx="10" fill="#7a4327"/></g></g>')


def _jar(p, pal, kimchi=False):
    """An onggi jar: with a plate of kimchi in front, or with a smaller jar beside it (soy paste, soy sauce, pickles)."""
    svg = '<ellipse cx="190" cy="350" rx="200" ry="14" fill="#000" opacity="0.13"/>'
    if kimchi:
        def piece(i, x, y, k, r):  # one cut of cabbage: pale ribs, red seasoned leaf, a green tip
            return (f'<g id="{p}-km{i}"><g transform="translate({x} {y}) rotate({r}) scale({k})"><path d="M-62 0 C -66 -22, -50 -34, -26 -33 C 6 -36, 30 -42, 52 -34 C 72 -28, 76 -6, 60 2 C 20 10, -30 10, -62 0 Z" fill="#cf3f27"/>'
                    '<path d="M-60 -4 C -62 -20, -50 -30, -30 -29 C -10 -30, -2 -24, 6 -18 C -8 -4, -40 4, -60 -4 Z" fill="#f7e6c0"/><path d="M-54 -14 C -36 -20, -20 -20, -2 -17" stroke="#e58a5c" stroke-width="4" fill="none" stroke-linecap="round"/>'
                    '<path d="M44 -36 C 66 -36, 82 -18, 62 1 C 56 -8, 60 -18, 48 -22 Z" fill="#7da843"/><path d="M12 -26 C 24 -30, 34 -30, 42 -26 M8 -8 C 22 -10, 34 -8, 44 -10" stroke="#f0805f" stroke-width="5" fill="none" stroke-linecap="round"/></g></g>')
        leaf = "".join(piece(i, *a) for i, a in enumerate(((246, 318, 0.92, -4), (344, 318, 0.92, 5), (296, 316, 0.95, 0), (268, 290, 0.86, -7), (330, 288, 0.86, 6), (300, 262, 0.78, -2))))
        svg += (_onggi(f"{p}-ld", 150, 348, 1.0)
                + leaf + '<path d="M186 318 H414 C 408 342, 366 352, 300 352 C 234 352, 192 342, 186 318 Z" fill="#fbfaf6"/><path d="M206 332 C 250 344, 350 344, 394 332" stroke="#5f8fb5" stroke-width="5" fill="none" stroke-linecap="round"/>')
    else:
        svg += _onggi(f"{p}-l2", 320, 346, 0.62) + _onggi(f"{p}-ld", 150, 350, 1.0)
    svg += "".join(f'<circle id="{p}-bb{i}" cx="{118 + 32 * i}" cy="40" r="{7 + 3 * (i % 2)}" fill="#fff" stroke="#d8b996" stroke-width="3" opacity="0"/>' for i in range(3))

    def rig(t0, d):
        n = max(0, int((d - 1.6) / 2.4) - 1)
        js = [loop(f"#{p}-ld", "y: -5, rotation: 1.4", "0 -278", 0.55, t0 + 0.2, d - 0.2)]
        js += [f'    tl.fromTo("#{p}-bb{i}", {{ y: 12, scale: 0.6, opacity: 0.95 }}, {{ y: -46, scale: 1.15, opacity: 0, svgOrigin: "{118 + 32 * i} 40", duration: 1.6, ease: "sine.out", repeat: {n}, repeatDelay: 0.8, immediateRender: false }}, {t0 + 0.3 + 0.5 * i:.2f});' for i in range(3) if d > 3.2]
        if kimchi:
            js += [loop(f"#{p}-km{i}", "scaleY: 1.07", f"{x} 330", 0.9 + 0.1 * i, t0 + 0.1 * i, d) for i, x in enumerate((246, 344, 296, 268, 330, 300))]
        return js
    return svg, (200, 350), 336, rig


def _kimchi(p, pal):
    return _jar(p, pal, True)


def _steam(p, xs, y):
    return "".join(f'<path id="{p}-st{i}" d="M{x} {y} q 16 -22 0 -44 q -16 -22 0 -44" stroke="#c9bdb0" stroke-width="9" fill="none" stroke-linecap="round" opacity="0"/>' for i, x in enumerate(xs))


def _steam_js(p, k, t0, d):
    n = max(0, int((d - 3.0) / 2.0))  # plume i ends at t0 + 0.5 i + 2 n + 2 <= t0 + d (the last plume starts 1 s late)
    return [f'    tl.fromTo("#{p}-st{i}", {{ y: 10, opacity: 0 }}, {{ y: -34, opacity: 0.9, duration: 1.0, ease: "sine.out", yoyo: true, repeat: {2 * n + 1}, repeatDelay: 0 }}, {t0 + 0.5 * i:.2f});' for i in range(k)]


def _tea(p, pal):
    """A cup of tea or coffee on its saucer, a sprig beside it."""
    a1 = pal[0]
    svg = ('<ellipse cx="190" cy="302" rx="186" ry="13" fill="#000" opacity="0.12"/>' + _steam(p, (120, 170, 220), 100)
           + '<path d="M278 146 C 340 132, 352 214, 262 224" stroke="#f4efe6" stroke-width="22" fill="none" stroke-linecap="round"/>'
           '<path d="M62 122 H288 C 288 214, 262 270, 214 278 H136 C 88 270, 62 214, 62 122 Z" fill="#fbf7ef"/>'
           '<path d="M226 122 H288 C 288 214, 262 270, 214 278 H186 C 222 250, 230 190, 226 122 Z" fill="#e8dfd0"/>'
           '<ellipse cx="175" cy="122" rx="113" ry="22" fill="#efe7d9"/><ellipse id="' + p + '-lq" cx="175" cy="125" rx="98" ry="16" fill="#b9762f"/><ellipse cx="146" cy="121" rx="34" ry="5" fill="#fff" opacity="0.35"/>'
           f'<path d="M70 178 C 120 196, 230 196, 280 178" stroke="{a1}" stroke-width="11" fill="none"/>'
           '<path d="M20 278 H332 C 322 298, 268 304, 176 304 C 84 304, 30 298, 20 278 Z" fill="#fbf7ef"/><path d="M20 278 H332 L326 286 H26 Z" fill="#e8dfd0"/>'
           f'<g id="{p}-lf"><path d="M300 278 C 306 244, 330 222, 372 220 C 368 256, 340 280, 300 278 Z" fill="#6fae5a"/><path d="M296 280 C 318 262, 340 246, 362 230" stroke="#4f8a43" stroke-width="5" fill="none" stroke-linecap="round"/>'
           '<path d="M300 280 C 326 266, 362 268, 384 284 C 360 302, 322 300, 300 280 Z" fill="#86c065"/></g>')

    def rig(t0, d):
        return _steam_js(p, 3, t0, d) + [loop(f"#{p}-lf", "rotation: -5", "300 280", 1.0, t0, d), loop(f"#{p}-lq", "scaleX: 0.95", "175 125", 0.9, t0, d)]
    return svg, (190, 304), 300, rig


def _juice(p, pal):
    """A tall glass of a drink with a straw; ice and bubbles rise in it."""
    a1, a2, _ = pal
    svg = ('<ellipse cx="160" cy="414" rx="150" ry="14" fill="#000" opacity="0.12"/>'
           '<path d="M196 28 L250 14" stroke="#e26d5a" stroke-width="14" stroke-linecap="round"/><path d="M196 28 L158 360" stroke="#e26d5a" stroke-width="14" stroke-linecap="round"/><path d="M194 52 l-3 26 M187 112 l-3 26" stroke="#fff" stroke-width="14" opacity="0.75"/>'
           f'<path d="M66 156 H254 L236 390 C 235 400, 228 406, 218 406 H102 C 92 406, 85 400, 84 390 Z" fill="{a1}"/><path d="M196 156 H254 L236 390 C 235 400, 228 406, 218 406 H176 C 192 330, 198 240, 196 156 Z" fill="{a2}" opacity="0.35"/>'
           f'<ellipse id="{p}-lq" cx="160" cy="156" rx="94" ry="13" fill="#fff" opacity="0.5"/>'
           + "".join(f'<rect id="{p}-ic{i}" x="{x}" y="{y}" width="52" height="48" rx="11" fill="#fff" opacity="0.55" transform="rotate({r} {x + 26} {y + 24})"/>' for i, (x, y, r) in enumerate(((90, 166, 12), (170, 172, -14), (128, 208, 30))))
           + "".join(f'<circle id="{p}-bb{i}" cx="{108 + 26 * i}" cy="384" r="{5 + i % 2 * 3}" fill="#fff" opacity="0"/>' for i in range(5))
           + '<path d="M52 104 H268 L246 392 C 245 406, 234 414, 220 414 H100 C 86 414, 75 406, 74 392 Z" fill="#e6f2f6" fill-opacity="0.28" stroke="#b7d0da" stroke-width="7" stroke-linejoin="round"/>'
           '<path d="M84 180 L96 356" stroke="#fff" stroke-width="13" stroke-linecap="round" opacity="0.5"/>'
           f'<g id="{p}-sl"><circle cx="66" cy="104" r="46" fill="#f2a33a"/><circle cx="66" cy="104" r="37" fill="#fdf1cf"/>'
           + "".join(f'<path d="M66 104 L{66 + 31 * math.cos(math.radians(a - 22)):.1f} {104 + 31 * math.sin(math.radians(a - 22)):.1f} A31 31 0 0 1 {66 + 31 * math.cos(math.radians(a + 22)):.1f} {104 + 31 * math.sin(math.radians(a + 22)):.1f} Z" fill="#f7bb58"/>' for a in range(0, 360, 60)) + '</g>')

    def rig(t0, d):
        n = max(1, int((d - 0.6) / 1.7) - 1)
        js = [f'    tl.fromTo("#{p}-bb{i}", {{ y: 0, opacity: 0.85 }}, {{ y: -190, opacity: 0, duration: 1.6, ease: "none", repeat: {n}, repeatDelay: 0.1 }}, {t0 + 0.3 * i:.2f});' for i in range(5)]
        js += [loop(f"#{p}-ic{i}", "y: 7", f"{x} 200", 0.9 + 0.12 * i, t0 + 0.1 * i, d) for i, x in enumerate((116, 196, 154))]
        return js + [loop(f"#{p}-sl", "rotation: 9", "66 104", 1.2, t0, d)]
    return svg, (160, 414), 404, rig


def _bread(p, pal):
    """A baked loaf on a board, a cut slice in front."""
    svg = ('<ellipse cx="210" cy="292" rx="208" ry="13" fill="#000" opacity="0.12"/>' + _steam(p, (130, 190, 250), 92)
           + '<rect x="8" y="254" width="404" height="28" rx="12" fill="#b88454"/><rect x="8" y="254" width="404" height="11" rx="5.5" fill="#cf9b68"/>'
           f'<g id="{p}-lo"><path d="M40 254 C 14 200, 24 124, 88 112 C 130 84, 262 84, 300 112 C 352 124, 362 200, 336 254 Z" fill="#c97f3a"/>'
           '<path d="M56 190 C 40 150, 62 128, 98 124 C 140 100, 250 100, 288 124 C 316 128, 334 146, 328 178 C 280 146, 116 146, 56 190 Z" fill="#e3a45c"/>'
           '<g stroke="#f8dfae" stroke-width="13" stroke-linecap="round"><path d="M112 124 C 122 136, 128 150, 128 166"/><path d="M178 110 C 188 124, 194 140, 194 158"/><path d="M244 112 C 254 124, 260 142, 260 160"/></g></g>'
           f'<g id="{p}-sc"><path d="M270 256 C 262 224, 264 196, 282 186 C 292 164, 370 164, 380 186 C 398 196, 400 224, 392 256 Z" fill="#c97f3a"/><path d="M282 250 C 276 224, 278 204, 293 196 C 304 178, 358 178, 369 196 C 384 204, 386 224, 380 250 Z" fill="#fbebc8"/>'
           '<g fill="#ecd3a0"><ellipse cx="308" cy="214" rx="8" ry="5"/><ellipse cx="342" cy="206" rx="6" ry="4"/><ellipse cx="356" cy="230" rx="8" ry="5"/><ellipse cx="322" cy="236" rx="6" ry="4"/></g></g>')

    def rig(t0, d):
        return _steam_js(p, 3, t0, d) + [loop(f"#{p}-lo", "scaleY: 1.03, scaleX: 0.99", "188 254", 1.1, t0, d), loop(f"#{p}-sc", "rotation: 1.6", "332 256", 1.0, t0 + 0.2, d - 0.2)]
    return svg, (210, 292), 285, rig


def _crop(p, pal, kind):
    """A fruit vegetable in a planter: strawberries spilling over its edge, a tomato vine on a stake, a pepper plant."""
    roots = []  # where each leaf grows from: it swings about that point

    def leaf(x, y, r, k, col):
        roots.append((x, y))
        if kind == "strawberry":  # three round leaflets
            blade = "".join(f'<path d="M0 -34 C -26 -40, -36 -66, -24 -86 C -18 -96, -8 -98, 0 -94 C 8 -98, 18 -96, 24 -86 C 36 -66, 26 -40, 0 -34 Z" transform="rotate({a} 0 -34)" fill="{col}"/><path d="M0 -36 V-78" transform="rotate({a} 0 -34)" stroke="#4f8a43" stroke-width="4" stroke-linecap="round" opacity="0.6"/>' for a in (-62, 62, 0))
            return f'<g transform="translate({x} {y}) rotate({r}) scale({k * 0.92:.2f})"><path d="M0 0 V-36" stroke="#5f9a4a" stroke-width="6"/>{blade}</g>'
        return (f'<g transform="translate({x} {y}) rotate({r}) scale({k})"><path d="M0 0 C -34 -14, -34 -58, 0 -96 C 34 -58, 34 -14, 0 0 Z" fill="{col}"/><path d="M0 -4 V-62 M0 -26 L-20 -44 M0 -26 L20 -44" stroke="#4f8a43" stroke-width="4" fill="none" stroke-linecap="round" opacity="0.7"/></g>')
    g1, g2 = "#6aa84f", "#86c065"
    if kind == "strawberry":
        back = "".join(f'<g id="{p}-lf{i}">{leaf(x, 262, r, k, c)}</g>' for i, (x, r, k, c) in enumerate(((70, -58, 1.1, g1), (110, -26, 1.45, g2), (170, 4, 1.6, g1), (230, 30, 1.45, g2), (274, 60, 1.1, g1), (140, -12, 1.1, g2), (204, 20, 1.1, g1))))
        flower = "".join(f'<circle cx="{x + 13 * math.cos(math.radians(a)):.1f}" cy="{y + 13 * math.sin(math.radians(a)):.1f}" r="9.5" fill="#fff"/>' for x, y in ((92, 196), (252, 190)) for a in range(0, 360, 72)) + "".join(f'<circle cx="{x}" cy="{y}" r="7" fill="#f2c53d"/>' for x, y in ((92, 196), (252, 190)))
        spots, tie = [(62, 306), (112, 326), (172, 312), (228, 330), (282, 304)], 246
        def fr(x, y):
            return (f'<path d="M{x} {tie} C {x - 5} {tie + 16}, {x - 2} {y - 34}, {x} {y - 28}" stroke="{g1}" stroke-width="5" fill="none"/><path d="M{x} {y + 34} C {x - 26} {y + 14}, {x - 34} {y - 12}, {x - 20} {y - 24} C {x - 8} {y - 30}, {x + 8} {y - 30}, {x + 20} {y - 24} C {x + 34} {y - 12}, {x + 26} {y + 14}, {x} {y + 34} Z" fill="#e0383f"/>'
                    f'<path d="M{x - 24} {y - 24} L{x - 8} {y - 18} L{x} {y - 8} L{x + 8} {y - 18} L{x + 24} {y - 24} L{x} {y - 34} Z" fill="#5f9a4a"/>'
                    + "".join(f'<ellipse cx="{x + a}" cy="{y + b}" rx="2.4" ry="3.6" fill="#fbe08a"/>' for a, b in ((-14, -4), (12, -6), (-6, 8), (8, 10), (0, 22))))
        front, top = "", 122
    elif kind == "tomato":
        back = ('<path d="M170 262 V34" stroke="#b88454" stroke-width="9" stroke-linecap="round"/><path d="M164 262 C 140 220, 200 190, 172 150 C 150 116, 192 92, 172 44" stroke="#5f9a4a" stroke-width="10" fill="none" stroke-linecap="round"/>'
                + "".join(f'<g id="{p}-lf{i}">{leaf(x, y, r, k, c)}</g>' for i, (x, y, r, k, c) in enumerate(((160, 230, -74, 1.05, g1), (184, 214, 70, 1.1, g2), (166, 156, -66, 1.1, g2), (176, 142, 66, 1.05, g1), (168, 90, -56, .95, g1), (178, 84, 56, .95, g2), (172, 54, 2, .8, g1)))))
        spots, tie, flower = [(108, 204), (138, 226), (234, 190), (208, 214), (112, 132), (232, 116)], None, ""
        def fr(x, y):
            return (f'<circle cx="{x}" cy="{y}" r="23" fill="#e2452f"/><ellipse cx="{x - 8}" cy="{y - 8}" rx="7" ry="5" fill="#fff" opacity="0.5"/>'
                    f'<path d="M{x} {y - 14} L{x - 14} {y - 24} M{x} {y - 14} L{x + 14} {y - 24} M{x} {y - 14} V{y - 30} M{x} {y - 14} L{x - 15} {y - 11} M{x} {y - 14} L{x + 15} {y - 11}" stroke="#4f8a43" stroke-width="5" stroke-linecap="round"/>')
        front, top = "", 14
    else:
        back = ('<path d="M170 262 C 166 210, 172 170, 170 120 M170 200 C 140 184, 112 160, 98 128 M170 184 C 202 170, 232 150, 246 116" stroke="#5f9a4a" stroke-width="10" fill="none" stroke-linecap="round"/>'
                + "".join(f'<g id="{p}-lf{i}">{leaf(x, y, r, k, c)}</g>' for i, (x, y, r, k, c) in enumerate(((102, 140, -60, .9, g1), (98, 128, -14, 1.0, g2), (244, 128, 58, .9, g2), (246, 116, 12, 1.0, g1), (166, 128, -28, .95, g1), (174, 124, 24, 1.0, g2), (150, 190, -78, .8, g2), (194, 178, 80, .8, g1)))))
        spots, tie, flower = [(76, 150), (124, 158), (162, 170), (212, 160), (266, 146)], None, ""
        def fr(x, y):
            c, e = ("#5f9a3a", "#86c065") if x == 162 else ("#d63a2c", "#ee7564")
            return (f'<path d="M{x} {y - 22} C {x + 24} {y - 22}, {x + 20} {y + 30}, {x - 4} {y + 70} C {x - 10} {y + 40}, {x - 24} {y - 20}, {x} {y - 22} Z" fill="{c}"/><path d="M{x - 6} {y - 10} C {x - 10} {y + 8}, {x - 6} {y + 24}, {x - 3} {y + 36}" stroke="{e}" stroke-width="6" fill="none" stroke-linecap="round"/>'
                    f'<path d="M{x - 13} {y - 18} C {x - 8} {y - 30}, {x + 8} {y - 30}, {x + 13} {y - 18} Z" fill="#4f8a43"/><path d="M{x} {y - 26} V{y - 38}" stroke="#4f8a43" stroke-width="6" stroke-linecap="round"/>')
        front, top = "", 40
    box = ('<rect x="24" y="250" width="292" height="32" rx="12" fill="#fdf6ea"/><path d="M36 280 H304 L288 392 C 287 402, 280 408, 270 408 H70 C 60 408, 53 402, 52 392 Z" fill="#ece0cd"/>'
           f'<path d="M50 352 H290 L286 380 H54 Z" fill="{pal[0]}" opacity="0.75"/>')
    fruits = "".join(f'<g id="{p}-ft{i}">{fr(x, y)}</g>' for i, (x, y) in enumerate(spots))
    svg = ('<ellipse cx="170" cy="410" rx="156" ry="14" fill="#000" opacity="0.12"/>' + back + '<ellipse cx="170" cy="258" rx="132" ry="12" fill="#6b4a33"/>' + box + flower + fruits + front)

    def rig(t0, d):
        js = [loop(f"#{p}-lf{i}", f"rotation: {5 if i % 2 else -5}", f"{x} {y}", 0.9 + 0.11 * i, t0 + 0.07 * i, d) for i, (x, y) in enumerate(roots)]
        return js + [loop(f"#{p}-ft{i}", f"rotation: {6 if i % 2 else -6}", f"{x} {tie if tie else y - 28}", 0.75 + 0.1 * i, t0 + 0.09 * i, d) for i, (x, y) in enumerate(spots)]
    return svg, (170, 410), 410 - top, rig


def _strawberry(p, pal):
    return _crop(p, pal, "strawberry")


def _tomato(p, pal):
    return _crop(p, pal, "tomato")


def _pepper(p, pal):
    return _crop(p, pal, "pepper")


def _cabbage(p, pal):
    """A napa cabbage growing in its row: outer leaves open and close a little."""
    def out(i, d, vein, col):
        return f'<g id="{p}-lf{i}"><path d="{d}" fill="{col}"/><path d="{vein}" stroke="#eef6d8" stroke-width="10" fill="none" stroke-linecap="round"/></g>'
    svg = ('<ellipse cx="210" cy="330" rx="206" ry="20" fill="#7a5638"/><ellipse cx="210" cy="324" rx="170" ry="12" fill="#94694a"/>'
           + out(0, "M196 322 C 110 330, 24 288, 14 206 C 8 176, 40 160, 66 178 C 110 190, 176 250, 196 322 Z", "M184 312 C 140 268, 92 232, 50 210", "#5f9f4a")
           + out(1, "M224 322 C 310 330, 396 288, 406 206 C 412 176, 380 160, 354 178 C 310 190, 244 250, 224 322 Z", "M236 312 C 280 268, 328 232, 370 210", "#5f9f4a")
           + out(2, "M206 322 C 116 312, 58 220, 84 122 C 92 94, 126 92, 142 114 C 186 160, 208 240, 206 322 Z", "M198 306 C 172 240, 146 184, 116 136", "#7dbb58")
           + out(3, "M214 322 C 304 312, 362 220, 336 122 C 328 94, 294 92, 278 114 C 234 160, 212 240, 214 322 Z", "M222 306 C 248 240, 274 184, 304 136", "#7dbb58")
           + f'<g id="{p}-hd"><path d="M210 322 C 130 316, 112 200, 138 118 C 150 72, 180 48, 210 48 C 240 48, 270 72, 282 118 C 308 200, 290 316, 210 322 Z" fill="#c4e08b"/>'
           '<path d="M210 322 C 160 300, 150 190, 170 116 C 178 84, 194 62, 210 60 C 226 62, 242 84, 250 116 C 270 190, 260 300, 210 322 Z" fill="#e3f0b4"/>'
           '<path d="M210 316 V96 M210 230 C 196 212, 186 194, 182 172 M210 230 C 224 212, 234 194, 238 172 M210 168 C 200 154, 194 140, 192 126 M210 168 C 220 154, 226 140, 228 126" stroke="#fbfdf0" stroke-width="9" fill="none" stroke-linecap="round"/>'
           '<path d="M140 118 C 150 76, 178 50, 210 48 C 196 70, 176 82, 170 116 C 160 108, 150 108, 140 118 Z" fill="#8cc766"/><path d="M280 118 C 270 76, 242 50, 210 48 C 224 70, 244 82, 250 116 C 260 108, 270 108, 280 118 Z" fill="#8cc766"/></g>')

    def rig(t0, d):
        return [loop(f"#{p}-lf{i}", f"rotation: {r}", "210 322", 1.0 + 0.12 * i, t0 + 0.1 * i, d) for i, r in enumerate((-4, 4, -3, 3))] + [loop(f"#{p}-hd", "scaleY: 1.025, scaleX: 0.99", "210 322", 1.2, t0, d)]
    return svg, (210, 338), 292, rig


def _flask(p, pal):
    a1, a2, _ = pal
    svg = ('<ellipse cx="210" cy="374" rx="200" ry="12" fill="#000" opacity="0.12"/>'
           f'<path d="M104 236 L246 236 L290 330 C 298 350, 286 370, 262 370 L88 370 C 64 370, 52 350, 60 330 Z" fill="{a2}" opacity="0.85"/>'
           + "".join(f'<circle id="{p}-fb{i}" cx="{120 + 30 * i}" cy="350" r="{6 + i % 2 * 3}" fill="#fff" opacity="0"/>' for i in range(4))
           + '<path d="M150 40 L200 40 L200 140 L290 330 C 298 350, 286 370, 262 370 L88 370 C 64 370, 52 350, 60 330 L150 140 Z" fill="#e8f4f8" fill-opacity="0.35" stroke="#8fa9b6" stroke-width="7" stroke-linejoin="round"/>'
           '<rect x="140" y="28" width="70" height="18" rx="7" fill="#8fa9b6"/><path d="M160 160 L110 270" stroke="#fff" stroke-width="10" stroke-linecap="round" opacity="0.6"/>'
           '<ellipse cx="360" cy="360" rx="64" ry="17" fill="#e3f0f5" stroke="#8fa9b6" stroke-width="4"/>'
           + "".join(f'<circle id="{p}-ce{i}" cx="{x}" cy="{y}" r="{r}" fill="{a1}" stroke="{a2}" stroke-width="2"/>' for i, (x, y, r) in enumerate(((334, 358, 8), (358, 352, 7), (384, 360, 9), (366, 366, 6)))))

    def rig(t0, d):
        n = max(1, int((d - 0.6) / 1.4) - 1)
        js = [f'    tl.fromTo("#{p}-fb{i}", {{ y: 0, opacity: 0.9 }}, {{ y: -110, opacity: 0, duration: 1.3, ease: "power1.in", repeat: {n}, repeatDelay: 0.1 }}, {t0 + 0.33 * i:.2f});' for i in range(4)]
        js += [loop(f"#{p}-ce{i}", "scale: 1.3", f"{x} {y}", 0.6 + 0.1 * i, t0 + 0.15 * i, d) for i, (x, y) in enumerate(((334, 358), (358, 352), (384, 360), (366, 366)))]
        return js
    return svg, (210, 374), 380, rig


ORCHARD = {"fruit": ("#dd4b3e", "#e25a4b", "#d1423a", 17), "citrus": ("#f59a23", "#f7a93c", "#ea8a14", 17), "pear": ("#d9b45a", "#e2c06c", "#cba247", 20),
           "peach": ("#f59a94", "#f8aca4", "#ec837f", 19), "persimmon": ("#ee7a2b", "#f28a3e", "#df691c", 18), "plum": ("#a83a5e", "#b84a6e", "#962e50", 14)}


def _grown_tree(p, pal, fruit=None):
    """A round tree whose crown sways; with fruit (a key of ORCHARD) it is an orchard tree and one now and then drops into the crate."""
    c0, c1, c2, r = ORCHARD.get(fruit, ORCHARD["fruit"])

    def one(x, y, col):
        extra = ""
        if fruit == "peach":
            extra = f'<path d="M{x + 1} {y - r + 1} C {x - 7} {y - 6}, {x - 6} {y + 6}, {x} {y + r - 2}" stroke="{c2}" stroke-width="3" fill="none"/><path d="M{x + 2} {y - r - 2} q 14 -12 24 -2 q -10 10 -24 2 Z" fill="#569140"/>'
        elif fruit == "persimmon":
            extra = f'<path d="M{x - 13} {y - r + 5} L{x} {y - r - 3} L{x + 13} {y - r + 5} L{x} {y - r + 10} Z" fill="#4f7a34"/>'
        elif fruit == "citrus":
            extra = f'<path d="M{x + 2} {y - r - 1} q 12 -13 23 -4 q -8 11 -23 4 Z" fill="#3f7a35"/>' + "".join(f'<circle cx="{x + a}" cy="{y + b}" r="1.6" fill="{c2}"/>' for a, b in ((5, 6), (-4, 9), (9, -2)))
        elif fruit == "pear":
            extra = "".join(f'<circle cx="{x + a}" cy="{y + b}" r="1.7" fill="#a87f34"/>' for a, b in ((4, 7), (-7, 5), (10, -2), (1, -9), (-2, 13)))
        ry = r * 0.86 if fruit == "persimmon" else r
        return f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{ry:.1f}" fill="{col}"/>{extra}'
    svg = ('<ellipse cx="190" cy="426" rx="180" ry="16" fill="#000" opacity="0.13"/>'
           '<path d="M168 424 C 176 360, 172 310, 168 262 L212 262 C 208 310, 206 360, 216 424 Z" fill="#8a5f3c"/>'
           '<path d="M190 300 C 160 276, 138 262, 116 240 M194 288 C 222 266, 244 254, 264 230" stroke="#8a5f3c" stroke-width="15" fill="none" stroke-linecap="round"/>'
           f'<g id="{p}-cr"><path d="M190 22 C 236 10, 282 36, 292 78 C 340 92, 362 142, 336 186 C 336 238, 282 268, 238 250 C 214 274, 166 274, 142 250 C 94 266, 46 236, 46 186 '
           'C 18 142, 42 92, 90 78 C 98 36, 144 10, 190 22 Z" fill="#6aa84f"/>'
           '<path d="M190 22 C 236 10, 282 36, 292 78 C 340 92, 362 142, 336 186 C 330 160, 306 144, 280 146 C 276 108, 240 86, 204 96 C 184 70, 148 66, 122 82 C 136 40, 160 16, 190 22 Z" fill="#86c065"/>'
           '<path d="M92 176 C 106 164, 124 164, 136 176 M206 208 C 220 196, 238 196, 250 208 M238 132 C 250 122, 266 122, 276 132" stroke="#569140" stroke-width="7" fill="none" stroke-linecap="round"/>')
    spots = [(104, 132), (168, 158), (232, 160), (300, 196), (128, 214), (196, 226), (262, 90)] if fruit else []
    svg += "".join(f'<g id="{p}-ap{i}"><path d="M{x} {y - 15} L{x + 3} {y - 25}" stroke="#6b4a2b" stroke-width="4" stroke-linecap="round"/>{one(x, y, c0)}'
                   f'<ellipse cx="{x - 6}" cy="{y - 6}" rx="5" ry="4" fill="#fff" opacity="0.55"/></g>' for i, (x, y) in enumerate(spots)) + "</g>"
    if fruit:
        svg += (f'<circle id="{p}-fall" cx="292" cy="262" r="{r}" fill="{c0}" opacity="0"/><circle cx="272" cy="372" r="{r}" fill="{c1}"/><circle cx="306" cy="370" r="{r}" fill="{c2}"/><circle cx="336" cy="374" r="{r}" fill="{c1}"/>'
                '<rect x="246" y="376" width="116" height="50" rx="6" fill="#d3a062"/><path d="M246 393 H362 M246 410 H362" stroke="#a9763f" stroke-width="4"/>')

    def rig(t0, d):
        js = [loop(f"#{p}-cr", "rotation: 1.8, scaleY: 1.015", "190 270", 1.3, t0, d)]
        js += [loop(f"#{p}-ap{i}", f"rotation: {9 if i % 2 else -9}", f"{x + 3} {y - 25}", 0.8 + 0.09 * i, t0 + 0.07 * i, d) for i, (x, y) in enumerate(spots)]
        n = int((d - 0.8) / 3.2)
        if fruit and n >= 1:
            js.append(f'    tl.fromTo("#{p}-fall", {{ y: 0, opacity: 1 }}, {{ y: 108, opacity: 1, duration: 0.55, ease: "power2.in", repeat: {n - 1}, repeatDelay: 2.65, immediateRender: false }}, {t0 + 0.7:.2f});')
        return js
    return svg, (190, 426), 416, rig


def _fruit(kind):
    return lambda p, pal: _grown_tree(p, pal, kind)


def _grape(p, pal):
    """Bunches of grapes under a wire between two posts, their vine and broad leaves."""
    def leaf(i, x, y, r, k, col):
        return (f'<g id="{p}-lf{i}"><g transform="translate({x} {y}) rotate({r}) scale({k})"><path d="M0 0 C -22 6, -46 -4, -42 -26 C -58 -36, -50 -62, -30 -60 C -24 -82, 24 -82, 30 -60 C 50 -62, 58 -36, 42 -26 C 46 -4, 22 6, 0 0 Z" fill="{col}"/>'
                '<path d="M0 0 V-58 M0 -16 L-28 -34 M0 -16 L28 -34" stroke="#4f8a43" stroke-width="4" fill="none" stroke-linecap="round" opacity="0.7"/></g></g>')
    leaves = ((66, 96, -30, 1.0, "#6aa84f"), (128, 84, 14, 1.15, "#86c065"), (204, 90, -12, 1.1, "#6aa84f"), (276, 86, 22, 1.15, "#86c065"), (340, 98, 40, 0.95, "#6aa84f"), (170, 100, 170, 0.8, "#86c065"), (246, 104, 190, 0.8, "#6aa84f"))
    spots = ((104, 122, 1.0), (206, 130, 1.12), (308, 120, 1.0))

    def bunch(x, y, k):
        out = '<path d="M0 -26 V6" stroke="#7d8f3a" stroke-width="7" stroke-linecap="round"/>'
        for r, (n, w) in enumerate(((4, 24), (5, 23), (4, 24), (3, 24), (2, 24), (1, 0))):
            for q in range(n):
                cx, cy = (q - (n - 1) / 2) * w, 14 + r * 21
                out += f'<circle cx="{cx:.0f}" cy="{cy}" r="14.5" fill="{"#6a3f94" if (q + r) % 3 else "#7d50a8"}"/><circle cx="{cx - 5:.0f}" cy="{cy - 5}" r="3.6" fill="#fff" opacity="0.5"/>'
        return f'<g transform="translate({x} {y}) scale({k})">{out}</g>'
    svg = ('<ellipse cx="206" cy="410" rx="196" ry="14" fill="#000" opacity="0.12"/><rect x="26" y="44" width="18" height="366" rx="6" fill="#a9763f"/><rect x="368" y="44" width="18" height="366" rx="6" fill="#a9763f"/>'
           '<path d="M34 78 H378 M34 112 H378" stroke="#8d9aa0" stroke-width="4"/><path d="M206 400 C 196 340, 216 260, 200 190 C 196 150, 210 120, 204 92 C 150 74, 90 100, 48 84 M204 92 C 260 70, 320 100, 366 82" stroke="#7a5232" stroke-width="12" fill="none" stroke-linecap="round"/>'
           + "".join(leaf(i, *v) for i, v in enumerate(leaves[:5])) + "".join(f'<g id="{p}-ft{i}">{bunch(*v)}</g>' for i, v in enumerate(spots)) + "".join(leaf(i + 5, *v) for i, v in enumerate(leaves[5:]))
           + '<path d="M150 410 C 160 390, 250 390, 262 410 Z" fill="#8a5f3c"/>')

    def rig(t0, d):
        return ([loop(f"#{p}-lf{i}", f"rotation: {6 if i % 2 else -6}", f"{v[0]} {v[1]}", 0.9 + 0.1 * i, t0 + 0.06 * i, d) for i, v in enumerate(leaves)]
                + [loop(f"#{p}-ft{i}", f"rotation: {4 if i % 2 else -4}", f"{v[0]} {v[1] - 26}", 0.95 + 0.12 * i, t0 + 0.1 * i, d) for i, v in enumerate(spots)])
    return svg, (206, 410), 390, rig


def _melon(p, pal, water=False):
    """Oriental melons (or watermelons) lying among their vines on the ground."""
    def leaf(i, x, y, r, k, col):
        return (f'<g id="{p}-lf{i}"><g transform="translate({x} {y}) rotate({r}) scale({k})"><path d="M0 40 V-24" stroke="#5f9a4a" stroke-width="7"/><path d="M0 -20 C -26 -10, -54 -28, -46 -54 C -56 -76, -32 -98, -12 -90 C -4 -100, 4 -100, 12 -90 C 32 -98, 56 -76, 46 -54 C 54 -28, 26 -10, 0 -20 Z" fill="{col}"/>'
                '<path d="M0 -22 V-80 M0 -40 L-28 -62 M0 -40 L28 -62" stroke="#4f8a43" stroke-width="4" fill="none" stroke-linecap="round" opacity="0.7"/></g></g>')
    leaves = ((70, 210, -42, 1.15, "#6aa84f"), (132, 190, -14, 1.4, "#86c065"), (214, 180, 6, 1.55, "#6aa84f"), (300, 190, 22, 1.4, "#86c065"), (368, 212, 46, 1.15, "#6aa84f"))

    def one(x, y, k, rot):
        if water:
            c, body = f"{p}-wc{x}", '<ellipse cx="0" cy="0" rx="86" ry="74"'
            marks = "".join(f'<path d="M{a} -78 C {a * 1.5:.0f} -40, {a * 1.5 - 8:.0f} 0, {a * 1.5:.0f} 30 S {a} 70, {a} 78" stroke="#23582c" stroke-width="12" fill="none"/>' for a in (-50, -22, 8, 36, 60))
            return f'<g transform="translate({x} {y}) rotate({rot}) scale({k})"><clipPath id="{c}">{body}/></clipPath>{body} fill="#4f9a45"/><g clip-path="url(#{c})">{marks}</g><ellipse cx="-34" cy="-38" rx="20" ry="11" fill="#fff" opacity="0.35" transform="rotate(-30 -34 -38)"/><path d="M0 -72 C 2 -88, 16 -92, 24 -84" stroke="#5f9a4a" stroke-width="7" fill="none" stroke-linecap="round"/></g>'
        c, body = f"{p}-wc{x}", '<ellipse cx="0" cy="0" rx="78" ry="50"'
        marks = "".join(f'<path d="M-80 {a} C -40 {a * 2.3:.0f}, 40 {a * 2.3:.0f}, 80 {a}" stroke="#fff6d8" stroke-width="6" fill="none"/>' for a in (-19, -7, 6, 18))
        return f'<g transform="translate({x} {y}) rotate({rot}) scale({k})"><clipPath id="{c}">{body}/></clipPath>{body} fill="#f7c52b"/><g clip-path="url(#{c})">{marks}<path d="M-80 30 C -40 60, 40 60, 80 30 V60 H-80 Z" fill="#dca514" opacity="0.5"/></g><path d="M76 -2 q 16 -4 22 -14" stroke="#5f9a4a" stroke-width="8" fill="none" stroke-linecap="round"/><circle cx="-76" cy="0" r="6" fill="#c99a1c"/></g>'
    spots = ((124, 238, 0.86, -8), (312, 240, 0.86, 10), (216, 262, 1.05, 0)) if water else ((112, 262, 0.95, -10), (320, 262, 0.95, 168), (216, 284, 1.12, -4))
    svg = ('<ellipse cx="216" cy="338" rx="212" ry="16" fill="#000" opacity="0.12"/><path d="M14 336 C 30 296, 120 284, 216 284 C 312 284, 402 296, 418 336 Z" fill="#8a5f3c"/>'
           '<path d="M36 250 C 90 200, 150 230, 214 196 C 280 226, 340 196, 398 250" stroke="#5f9a4a" stroke-width="9" fill="none" stroke-linecap="round"/>'
           + "".join(leaf(i, *v) for i, v in enumerate(leaves)) + "".join(f'<g id="{p}-ft{i}">{one(*v)}</g>' for i, v in enumerate(spots))
           + "".join(f'<circle cx="{x + 9 * math.cos(math.radians(a)):.1f}" cy="{y + 9 * math.sin(math.radians(a)):.1f}" r="8" fill="#f9d648"/>' for x, y in ((40, 262), (396, 258)) for a in range(0, 360, 72)) + '<circle cx="40" cy="262" r="5" fill="#e09a1a"/><circle cx="396" cy="258" r="5" fill="#e09a1a"/>')

    def rig(t0, d):
        return ([loop(f"#{p}-lf{i}", f"rotation: {5 if i % 2 else -5}", f"{v[0]} {v[1]}", 0.9 + 0.12 * i, t0 + 0.08 * i, d) for i, v in enumerate(leaves)]
                + [loop(f"#{p}-ft{i}", f"rotation: {3 if i % 2 else -3}", f"{v[0]} {v[1] + 50}", 1.0 + 0.1 * i, t0 + 0.1 * i, d) for i, v in enumerate(spots)])
    return svg, (216, 338), 322, rig


def _watermelon(p, pal):
    return _melon(p, pal, True)


def _root(p, pal, ginseng=False):
    """A bed cut open: ginseng roots, or potatoes, in the soil below their leaves."""
    leaves = ((128, 190, -24), (210, 190, 0), (292, 190, 24)) if ginseng else ((116, 190, -20), (164, 190, 8), (256, 190, -8), (304, 190, 20))

    def plant(i, x, y, r):
        if ginseng:  # five leaflets like a hand, red berries on a stalk
            hand = "".join(f'<path d="M0 0 C -17 -22, -15 -58, 0 -78 C 15 -58, 17 -22, 0 0 Z" transform="translate(0 -72) rotate({a})" fill="{"#6aa84f" if a % 60 else "#86c065"}"/>' for a in (-84, 84, -44, 44, 0))
            red = "".join(f'<circle cx="{a}" cy="{b}" r="9" fill="#dd3b36"/>' for a, b in ((-9, -150), (9, -150), (0, -164), (-14, -164), (14, -164), (0, -178))) if i == 1 else ""
            return f'<g transform="translate({x} {y}) rotate({r})"><path d="M0 4 V-74{" V-150" if red else ""}" stroke="#5f9a4a" stroke-width="8" stroke-linecap="round"/>{hand}{red}</g>'
        blades = "".join(f'<path d="M0 0 C -20 -12, -22 -44, 0 -62 C 22 -44, 20 -12, 0 0 Z" transform="translate(0 {b}) rotate({a})" fill="{c}"/>' for a, b, c in ((-68, -36, "#6aa84f"), (68, -36, "#86c065"), (-40, -72, "#86c065"), (40, -72, "#6aa84f"), (0, -92, "#86c065")))
        bloom = "".join(f'<circle cx="{8 * math.cos(math.radians(a)):.1f}" cy="{-160 + 8 * math.sin(math.radians(a)):.1f}" r="8" fill="#fff"/>' for a in range(0, 360, 72)) + '<circle cx="0" cy="-160" r="5" fill="#f2c53d"/>' if i % 2 else ""
        return f'<g transform="translate({x} {y}) rotate({r})"><path d="M0 4 V-96" stroke="#5f9a4a" stroke-width="8" stroke-linecap="round"/>{blades}{bloom}</g>'

    def tuber(x, y, k, rot):
        if ginseng:
            return (f'<g transform="translate({x} {y}) rotate({rot}) scale({k})"><path d="M-9 -8 C -10 6, -26 12, -24 40 C -24 62, -20 74, -26 100 C -30 122, -40 136, -46 150 C -28 142, -16 124, -10 96 C -6 118, -4 142, 2 160 C 8 138, 6 116, 8 94 C 14 116, 28 134, 44 142 C 34 122, 26 98, 24 74 C 26 60, 28 48, 24 34 C 22 14, 10 6, 9 -8 Z" fill="#ecd2a0"/>'
                    '<path d="M-18 26 H-2 M4 38 H20 M-18 54 H-4 M4 66 H18" stroke="#c9a468" stroke-width="4" stroke-linecap="round"/><path d="M-22 60 L-44 76 M24 54 L44 66 M-34 128 L-56 134" stroke="#ecd2a0" stroke-width="5" stroke-linecap="round"/></g>')
        return (f'<g transform="translate({x} {y}) rotate({rot}) scale({k})"><path d="M-44 4 C -46 -24, -18 -34, 6 -30 C 34 -28, 50 -10, 44 12 C 40 32, 12 36, -10 32 C -32 30, -43 22, -44 4 Z" fill="#dcb377"/><path d="M-22 -8 q 6 5 12 0 M10 8 q 6 5 12 0 M8 -16 q 5 4 10 0 M-14 16 q 5 4 10 0" stroke="#a97b42" stroke-width="4" fill="none" stroke-linecap="round"/></g>')
    spots = ((128, 206, 0.98, 6), (210, 206, 1.12, 0), (292, 206, 0.98, -6)) if ginseng else ((112, 268, 0.95, -12), (196, 254, 0.85, 10), (292, 270, 1.0, 6), (152, 336, 1.05, 8), (246, 336, 0.98, -8), (332, 338, 0.72, 14))
    svg = ('<ellipse cx="210" cy="410" rx="204" ry="14" fill="#000" opacity="0.12"/>' + "".join(f'<g id="{p}-lf{i}">{plant(i, *v)}</g>' for i, v in enumerate(leaves))
           + '<path d="M24 196 C 24 184, 40 180, 60 184 C 110 174, 160 188, 210 180 C 262 174, 320 188, 362 182 C 384 180, 396 186, 396 196 V388 C 396 402, 386 410, 372 410 H48 C 34 410, 24 402, 24 388 Z" fill="#7a5238"/>'
           '<path d="M24 196 C 24 184, 40 180, 60 184 C 110 174, 160 188, 210 180 C 262 174, 320 188, 362 182 C 384 180, 396 186, 396 196 V212 C 330 202, 262 216, 210 206 C 150 214, 90 202, 24 214 Z" fill="#94684a"/>'
           + "".join(f'<ellipse cx="{x}" cy="{y}" rx="7" ry="5" fill="#5f3f2a"/>' for x, y in ((52, 246), (372, 250), (60, 372), (364, 388), (210, 392), (46, 310), (380, 316)))
           + ('<path d="M210 226 C 196 246, 190 280, 166 306 M164 210 C 150 226, 130 234, 114 250 M256 210 C 270 226, 280 240, 290 250" stroke="#d9c2a0" stroke-width="4" fill="none"/>' if not ginseng else "")
           + "".join(f'<g id="{p}-ft{i}">{tuber(*v)}</g>' for i, v in enumerate(spots)))

    def rig(t0, d):
        return ([loop(f"#{p}-lf{i}", f"rotation: {5 if i % 2 else -5}", f"{v[0]} {v[1]}", 0.95 + 0.12 * i, t0 + 0.08 * i, d) for i, v in enumerate(leaves)]
                + [loop(f"#{p}-ft{i}", "scaleX: 1.05, scaleY: 1.04", f"{v[0]} {v[1]}", 0.8 + 0.1 * i, t0 + 0.12 * i, d) for i, v in enumerate(spots)])
    return svg, (210, 410), 400 if ginseng else 390, rig


def _ginseng(p, pal):
    return _root(p, pal, True)


def _meter(p, pal):
    """A hand-held meter with its probe in a dish of samples: the bars on its screen settle, the reading is ticked off."""
    a1, a2, _ = pal
    bars = [(118 + 30 * i, h) for i, h in enumerate((34, 58, 46, 78, 64))]
    svg = ('<ellipse cx="236" cy="408" rx="216" ry="13" fill="#000" opacity="0.12"/>'
           '<path d="M262 96 C 330 40, 408 92, 392 176 C 384 220, 372 236, 372 262" fill="none" stroke="#3f4d57" stroke-width="10" stroke-linecap="round"/>'
           # the dish, the samples in it, the probe that dips into them
           '<ellipse cx="372" cy="386" rx="84" ry="22" fill="#cfdde3"/><ellipse cx="372" cy="378" rx="84" ry="22" fill="#eef6f9" stroke="#9fb4bf" stroke-width="4"/>'
           + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y, r, c in ((322, 378, 11, a2), (344, 386, 12, a1), (398, 387, 12, a2), (420, 379, 11, a1), (346, 370, 10, a1), (400, 370, 10, a1), (372, 390, 11, a2)))
           + f'<g id="{p}-pb"><rect x="358" y="252" width="28" height="70" rx="11" fill="#4c5c67"/><rect x="358" y="274" width="28" height="9" fill="{a1}"/><path d="M364 322 H380 L375 374 H369 Z" fill="#aebdc6"/></g>'
           # the body: case, face, screen, knob and keys
           '<rect x="66" y="52" width="224" height="354" rx="40" fill="#3f4d57"/><rect x="76" y="58" width="204" height="336" rx="33" fill="#f7f4ec"/>'
           '<rect x="96" y="82" width="164" height="136" rx="16" fill="#22333d"/><path d="M106 200 H250" stroke="#4b626f" stroke-width="3"/>'
           + "".join(f'<rect id="{p}-br{i}" x="{x}" y="{198 - h}" width="18" height="{h}" rx="5" fill="{a1 if i != 3 else "#8fe0a8"}"/>' for i, (x, h) in enumerate(bars))
           + f'<circle cx="178" cy="286" r="42" fill="#dcd6c8"/><g id="{p}-kn"><circle cx="178" cy="284" r="36" fill="{a1}"/><rect x="172" y="252" width="12" height="34" rx="6" fill="#fff"/></g>'
           '<rect x="104" y="348" width="42" height="22" rx="11" fill="#c9c2b2"/><rect x="157" y="348" width="42" height="22" rx="11" fill="#c9c2b2"/>'
           f'<rect id="{p}-ky" x="210" y="348" width="42" height="22" rx="11" fill="{a2}"/>'
           f'<g id="{p}-ok"><circle cx="284" cy="66" r="34" fill="#3aa66a" stroke="#fff" stroke-width="6"/><path d="M269 67 L280 78 L300 55" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></g>')

    def rig(t0, d):
        js = [loop(f"#{p}-br{i}", f"scaleY: {k}", f"{x + 9} 198", 0.42 + 0.07 * i, t0 + 0.05 * i, d) for i, ((x, _), k) in enumerate(zip(bars, (1.5, 0.55, 1.4, 0.72, 0.6)))]
        js += [loop(f"#{p}-kn", "rotation: 64", "178 284", 1.3, t0, d), loop(f"#{p}-pb", "y: 9", "", 0.9, t0, d), loop(f"#{p}-ky", "opacity: 0.5", "", 0.6, t0, d)]
        return js + [loop(f"#{p}-ok", "scale: 1.1", "284 66", 0.7, t0, d)]
    return svg, (236, 408), 376, rig


def _trap(p, pal):
    """An insect trap on its pole among the leaves, moths circling it."""
    def moth(i, x, y, k, flip=1):
        return (f'<g id="{p}-mo{i}"><g transform="translate({x} {y}) scale({k * flip} {k}) rotate(-14)"><g id="{p}-mw{i}"><path d="M2 -4 C -8 -44, -52 -56, -60 -34 C -66 -14, -34 2, 0 2 Z" fill="#b98a5a"/><path d="M2 -4 C 12 -44, 54 -58, 62 -36 C 68 -14, 36 2, 4 2 Z" fill="#cfa272"/>'
                '<circle cx="-36" cy="-30" r="7" fill="#7a5232"/><circle cx="38" cy="-31" r="7" fill="#7a5232"/></g><ellipse cx="2" cy="4" rx="10" ry="24" fill="#6b4a33"/><circle cx="2" cy="-20" r="10" fill="#7d5a40"/><path d="M-2 -28 Q-10 -42 -20 -42 M6 -28 Q14 -42 24 -42" stroke="#4a3022" stroke-width="3.5" fill="none" stroke-linecap="round"/></g></g>')

    def leaf(i, x, y, r, col):
        return f'<g id="{p}-lf{i}"><path d="M0 0 C -30 -26, -28 -84, 0 -118 C 28 -84, 30 -26, 0 0 Z M0 -4" transform="translate({x} {y}) rotate({r})" fill="{col}"/></g>'
    leaves = ((70, 408, -34, "#6aa84f"), (110, 410, -8, "#86c065"), (276, 410, 10, "#86c065"), (316, 408, 36, "#6aa84f"))
    svg = ('<ellipse cx="194" cy="412" rx="176" ry="14" fill="#000" opacity="0.12"/><rect x="185" y="30" width="16" height="382" rx="6" fill="#a9763f"/>'
           + "".join(leaf(i, *v) for i, v in enumerate(leaves))
           + f'<g id="{p}-bk"><path d="M193 74 V96" stroke="#5a6770" stroke-width="6"/><path d="M106 128 C 116 96, 270 96, 280 128 Z" fill="#3f8f58"/><rect x="100" y="124" width="186" height="14" rx="7" fill="#34774a"/><path d="M132 138 V166 M254 138 V166" stroke="#5a6770" stroke-width="7"/>'
           '<path d="M112 166 H274 L226 204 H160 Z" fill="#f2c53d"/><path d="M130 204 H256 L246 312 C 245 322, 238 328, 228 328 H158 C 148 328, 141 322, 140 312 Z" fill="#eef6f7" opacity="0.94"/><path d="M130 204 H256 L254 222 H132 Z" fill="#cfe0e4"/>'
           + "".join(f'<ellipse cx="{x}" cy="{y}" rx="13" ry="7" fill="#8a6443" transform="rotate({r} {x} {y})"/>' for x, y, r in ((166, 312, 12), (192, 308, -16), (218, 314, 8), (180, 296, 30), (207, 297, -8)))
           + '<path d="M148 232 L154 300" stroke="#fff" stroke-width="8" stroke-linecap="round"/><rect x="184" y="146" width="18" height="16" rx="5" fill="#e2564a"/></g>'
           + moth(0, 66, 92, 0.92) + moth(1, 330, 66, 1.05, -1) + moth(2, 332, 246, 0.8, -1))

    def rig(t0, d):
        js = [loop(f"#{p}-lf{i}", f"rotation: {5 if i % 2 else -5}", f"{v[0]} {v[1]}", 0.9 + 0.12 * i, t0 + 0.08 * i, d) for i, v in enumerate(leaves)]
        js += [loop(f"#{p}-bk", "rotation: 2.5", "193 74", 1.1, t0, d)]
        js += [loop(f"#{p}-mo{i}", pr, "", per, t0 + 0.1 * i, d - 0.1 * i) for i, (pr, per) in enumerate((("x: 34, y: 26", 0.9), ("x: -38, y: 30", 1.05), ("x: -30, y: -26", 0.8)))]
        return js + [loop(f"#{p}-mw{i}", "scaleX: 0.42", "2 0", 0.14, t0, d, "none") for i in range(3)]
    return svg, (194, 412), 392, rig


def _tunnel_house(snow):
    """A vinyl house seen from its gable end; with snow, a brush runs along the ridge and clears the roof."""
    def draw(p, pal):
        a1, a2, _ = pal
        rib = lambda x, y: f"M{140 + x} {88 + y} C {200 + x} {88 + y}, {240 + x} {120 + y}, {240 + x} {170 + y} V{330 + y}"  # noqa: E731
        plants = "".join(f'<path d="M{x} {y} c -4 -24, -26 -34, -36 -32 c 4 18, 18 30, 36 32 c 2 -26, 22 -38, 36 -36 c -4 22, -18 34, -36 36 c -8 -22, -4 -44, 2 -54 c 10 14, 8 36, -2 54 Z" fill="{c}"/>'
                         for x, y, c in ((286, 318, "#6fae5a"), (346, 312, "#82c06a"), (406, 306, "#6fae5a"), (466, 300, "#82c06a")))
        svg = ('<ellipse cx="290" cy="330" rx="292" ry="17" fill="#000" opacity="0.13"/>'
               '<path d="M140 88 L430 58 C 490 58, 530 90, 530 140 V300 L240 330 V170 Z" fill="#dcedf0"/>' + plants +
               '<path d="M140 88 L430 58 C 490 58, 530 90, 530 140 V300 L240 330 V170 Z" fill="#eaf6f8" opacity="0.55"/>'
               '<path d="M206 104 L496 74 C 516 90, 530 112, 530 140 V176 L240 206 V170 C 240 142, 226 118, 206 104 Z" fill="#ffffff" opacity="0.5"/>'
               + "".join(f'<path d="{rib(dx, -round(dx * 30 / 290))}" stroke="#93aab6" stroke-width="6" fill="none"/>' for dx in (72, 145, 217, 290))
               + '<path d="M240 206 L530 176" stroke="#93aab6" stroke-width="4"/>'
               f'<g id="{p}-rl"><path d="M240 322 L530 292 V262 L240 292 Z" fill="#cfe3e8"/><path d="M236 290 L532 260" stroke="#7a909c" stroke-width="12" stroke-linecap="round"/></g>'
               '<path d="M40 330 V170 C 40 120, 80 88, 140 88 C 200 88, 240 120, 240 170 V330 Z" fill="#f4fbfc"/><path d="M58 330 V174 C 58 132, 92 106, 140 106 C 188 106, 222 132, 222 174 V330 Z" fill="#dcedf0"/>'
               '<path d="M66 330 c -2 -26, 6 -44, 14 -52 c 10 14, 10 36, 2 52 Z M206 330 c -2 -26, 2 -44, 8 -52 c 10 14, 10 36, 4 52 Z" fill="#82c06a" opacity="0.7"/>'
               f'<path d="M58 196 H222 M140 106 V196" stroke="#93aab6" stroke-width="5"/><rect x="92" y="204" width="96" height="126" rx="4" fill="{a1}"/><rect x="102" y="214" width="34" height="62" rx="3" fill="#fff" opacity="0.6"/><rect x="144" y="214" width="34" height="62" rx="3" fill="#fff" opacity="0.6"/>'
               '<rect x="134" y="284" width="4" height="22" rx="2" fill="#fff"/><rect x="142" y="284" width="4" height="22" rx="2" fill="#fff"/><path d="M40 330 V170 C 40 120, 80 88, 140 88 C 200 88, 240 120, 240 170 V330" stroke="#7a909c" stroke-width="9" fill="none"/>')
        if snow:
            svg += ('<path d="M36 170 C 34 116, 78 72, 140 70 L430 40 C 492 38, 532 74, 536 128 C 528 140, 516 132, 510 118 C 500 134, 486 118, 480 104 C 440 100, 330 112, 262 122 C 256 146, 240 158, 232 138 C 218 114, 180 104, 140 104 C 100 104, 66 128, 60 158 C 56 178, 40 186, 36 170 Z" fill="#ffffff"/>'
                    '<path d="M262 122 C 330 112, 440 100, 480 104 C 470 92, 440 88, 420 88 C 350 90, 280 100, 226 108 C 246 112, 258 116, 262 122 Z" fill="#dbe7f1"/><path d="M-6 338 C 10 312, 40 312, 60 326 C 74 316, 90 322, 96 338 Z M190 340 C 210 316, 260 316, 300 326 C 380 306, 500 296, 590 334 V340 Z" fill="#ffffff"/>'
                    + "".join(f'<circle id="{p}-cd{i}" cx="{x}" cy="{y}" r="{r_}" fill="#ffffff" opacity="0"/>' for i, (x, y, r_) in enumerate(((300, 130, 13), (352, 126, 9), (404, 120, 14), (458, 116, 10), (500, 122, 12))))
                    + f'<path d="M140 58 L430 28" stroke="#5d6b77" stroke-width="4"/><g id="{p}-br"><path d="M178 38 C 226 40, 262 66, 274 112" stroke="{a2}" stroke-width="13" stroke-linecap="round" fill="none"/>'
                    + "".join(f'<path d="M{x} {y} l {dx} {dy}" stroke="#2f3a44" stroke-width="7" stroke-linecap="round"/>' for x, y, dx, dy in ((186, 48, -3, 18), (204, 52, -5, 18), (221, 60, -8, 17), (236, 70, -11, 15), (249, 83, -14, 13), (259, 98, -16, 10)))
                    + f'<rect x="156" y="30" width="44" height="24" rx="8" fill="{a1}"/><circle cx="168" cy="56" r="7" fill="#2f3a44"/><circle cx="190" cy="54" r="7" fill="#2f3a44"/></g>')
        else:
            svg += ('<path d="M66 178 C 66 142, 96 116, 134 114" stroke="#fff" stroke-width="9" stroke-linecap="round" fill="none"/><g transform="translate(140 151)"><circle r="31" fill="#eef4f6" stroke="#93aab6" stroke-width="5"/>'
                    f'<g id="{p}-fn">' + "".join(f'<path d="M0 0 C -12 -10, -10 -25, 2 -27 C 12 -20, 8 -8, 0 0 Z" fill="#6f8693" transform="rotate({a})"/>' for a in (0, 120, 240)) + '</g><circle r="5" fill="#46565f"/></g>')

        def rig(t0, d):
            if not snow:
                return [loop(f"#{p}-rl", "y: -34", "", 1.4, t0, d), f'    tl.fromTo("#{p}-fn", {{ rotation: 0 }}, {{ rotation: {int(d * 300)}, svgOrigin: "0 0", duration: {d:.2f}, ease: "none" }}, {t0:.2f});']
            js, n = [loop(f"#{p}-br", "x: 224, y: -23", "", 1.6, t0, d)], max(0, int((d - 0.8) / 1.25) - 1)
            return js + [f'    tl.fromTo("#{p}-cd{i}", {{ x: 0, y: 0, opacity: 1 }}, {{ x: {16 + 5 * i}, y: {190 - 6 * i}, opacity: 0.2, duration: 1.05, repeatDelay: 0.2, ease: "power1.in", repeat: {n}, immediateRender: false }}, {t0 + 0.15 * i:.2f});' for i in range(5)]
        return svg, (290, 330), 330, rig
    return draw


def _cream(p, pal):
    """Skin care: an open jar of cream, a dropper bottle, a leaf, a drop about to fall."""
    a1, a2, _ = pal
    svg = ('<ellipse cx="200" cy="384" rx="196" ry="15" fill="#000" opacity="0.13"/>'
           f'<g id="{p}-lf"><path d="M330 372 C 300 300, 330 220, 392 176 C 420 250, 400 330, 330 372 Z" fill="#7fbb5c"/><path d="M332 368 C 344 300, 364 240, 388 186" stroke="#5a9444" stroke-width="5" fill="none"/></g>'
           # dropper bottle
           f'<rect x="232" y="176" width="112" height="206" rx="22" fill="{a1}"/><path d="M232 268 H344 V360 C 344 374, 334 382, 322 382 H254 C 242 382, 232 374, 232 360 Z" fill="{a2}" opacity="0.55"/><rect x="246" y="190" width="14" height="170" rx="7" fill="#fff" opacity="0.4"/>'
           '<rect x="252" y="236" width="74" height="84" rx="8" fill="#fffdf6"/><path d="M289 250 C 304 270, 308 280, 308 288 C 308 299, 299 307, 289 307 C 279 307, 270 299, 270 288 C 270 280, 274 270, 289 250 Z" fill="' + a1 + '"/>'
           '<rect x="262" y="146" width="52" height="34" rx="6" fill="#e9eef1"/><path d="M262 158 H314 M262 168 H314" stroke="#c5d0d6" stroke-width="3"/><path d="M272 146 V96 C 272 74, 304 74, 304 96 V146 Z" fill="#4a5560"/><path d="M280 136 V98" stroke="#7b8791" stroke-width="6" stroke-linecap="round"/>'
           # jar
           '<path d="M18 262 H214 V352 C 214 370, 200 382, 182 382 H50 C 32 382, 18 370, 18 352 Z" fill="#fdfbf5"/><path d="M160 262 H214 V352 C 214 370, 200 382, 182 382 H150 Z" fill="#e8e4d8"/>'
           f'<rect x="18" y="300" width="196" height="40" fill="{a1}" opacity="0.9"/><path d="M40 320 H120 M136 320 H160" stroke="#fff" stroke-width="7" stroke-linecap="round"/>'
           '<rect x="8" y="240" width="216" height="32" rx="12" fill="#dfe5e8"/><rect x="8" y="240" width="216" height="12" rx="6" fill="#f3f6f7"/>'
           f'<g id="{p}-cr"><path d="M22 244 C 26 214, 70 222, 86 204 C 96 190, 92 172, 112 166 C 108 184, 128 188, 142 206 C 160 224, 208 214, 212 244 Z" fill="#fffdf8"/><path d="M58 236 C 86 236, 104 222, 112 200 M112 236 C 140 238, 166 232, 184 226" stroke="#e6dfce" stroke-width="6" stroke-linecap="round" fill="none"/></g>'
           f'<path id="{p}-dp" d="M112 84 C 126 104, 131 114, 131 123 C 131 134, 122 142, 112 142 C 102 142, 93 134, 93 123 C 93 114, 98 104, 112 84 Z" fill="{a1}"/>'
           + "".join(f'<path id="{p}-tw{i}" d="M{x} {y - k} L{x + k * .28:.1f} {y - k * .28:.1f} L{x + k} {y} L{x + k * .28:.1f} {y + k * .28:.1f} L{x} {y + k} L{x - k * .28:.1f} {y + k * .28:.1f} L{x - k} {y} L{x - k * .28:.1f} {y - k * .28:.1f} Z" fill="{a2}"/>' for i, (x, y, k) in enumerate(((40, 170, 20), (182, 116, 26), (364, 110, 18)))))

    def rig(t0, d):
        return [loop(f"#{p}-dp", "y: 18, scaleY: 1.1", "112 84", 0.9, t0, d), loop(f"#{p}-cr", "scaleY: 1.07", "116 244", 1.2, t0, d), loop(f"#{p}-lf", "rotation: 5", "332 370", 1.3, t0, d)] + \
               [loop(f"#{p}-tw{i}", "scale: 0.45, rotation: 45", o, 0.7 + 0.15 * i, t0 + 0.2 * i, d) for i, o in enumerate(("40 170", "182 116", "364 110"))]
    return svg, (200, 384), 330, rig


def _pills(p, pal):
    """A health food or a medicine: the bottle with its label, capsules and tablets before it."""
    a1, a2, _ = pal
    def cap(i, x, y, r):
        return f'<g id="{p}-cp{i}"><g transform="translate({x} {y}) rotate({r})"><rect x="-44" y="-18" width="88" height="36" rx="18" fill="#fffdf6"/><path d="M0 -18 H26 C 50 -18, 50 18, 26 18 H0 Z" fill="{a1 if i % 2 else a2}"/><path d="M-26 -9 H24" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity="0.75"/></g></g>'
    svg = ('<ellipse cx="200" cy="402" rx="190" ry="15" fill="#000" opacity="0.13"/>'
           f'<path d="M104 128 C 82 140, 74 158, 74 182 V368 C 74 388, 86 400, 106 400 H254 C 274 400, 286 388, 286 368 V182 C 286 158, 278 140, 256 128 Z" fill="{a1}"/><path d="M226 128 H256 C 278 140, 286 158, 286 182 V368 C 286 388, 274 400, 254 400 H226 Z" fill="#000" opacity="0.1"/>'
           '<path d="M94 180 V360" stroke="#fff" stroke-width="12" stroke-linecap="round" opacity="0.45"/><path d="M74 208 H286 V340 H74 Z" fill="#fffdf6"/><path d="M226 208 H286 V340 H226 Z" fill="#ece7da"/>'
           f'<circle cx="138" cy="274" r="40" fill="{a2}" opacity="0.28"/><g id="{p}-lf"><path d="M138 304 C 110 282, 112 252, 138 236 C 164 252, 166 282, 138 304 Z" fill="#6fae5a"/><path d="M138 300 V252" stroke="#4d8640" stroke-width="4"/></g><path d="M196 250 H262 M196 274 H250 M196 298 H258" stroke="#c9c2b0" stroke-width="9" stroke-linecap="round"/>'
           f'<g id="{p}-ld"><rect x="92" y="62" width="176" height="70" rx="14" fill="#fbfaf6"/><path d="M92 114 H268 V118 C 268 126, 262 132, 254 132 H106 C 98 132, 92 126, 92 118 Z" fill="#dcd8cc"/>' + "".join(f'<path d="M{x} 74 V106" stroke="#dcd8cc" stroke-width="5" stroke-linecap="round"/>' for x in range(110, 256, 18)) + '</g>'
           + cap(0, 330, 378, -14) + cap(1, 250, 392, 6) + cap(2, 352, 338, 24)
           + f'<g id="{p}-tb"><circle cx="58" cy="380" r="24" fill="#fffdf6"/><path d="M42 380 H74" stroke="#d8d2c2" stroke-width="5" stroke-linecap="round"/></g><circle cx="22" cy="392" r="13" fill="{a2}"/>'
           f'<g id="{p}-pl"><circle cx="330" cy="236" r="34" fill="#fff"/><path d="M330 216 V256 M310 236 H350" stroke="{a1}" stroke-width="13" stroke-linecap="round"/></g>')

    def rig(t0, d):
        return [loop(f"#{p}-ld", "y: -16, rotation: -3", "180 132", 1.0, t0, d), loop(f"#{p}-lf", "scale: 1.1", "138 272", 1.1, t0, d), loop(f"#{p}-pl", "scale: 1.14", "330 236", 0.8, t0, d), loop(f"#{p}-tb", "rotation: 24", "58 380", 1.2, t0, d)] + \
               [loop(f"#{p}-cp{i}", f"y: {-12 - 4 * i}, rotation: {(-1) ** i * 9}", o, 0.75 + 0.12 * i, t0 + 0.15 * i, d) for i, o in enumerate(("330 378", "250 392", "352 338"))]
    return svg, (195, 402), 340, rig


def _sack(p, pal):
    """Fertiliser, compost, soil or feed: a filled sack, its grains poured out with a scoop, a sprout beside it."""
    a1, a2, _ = pal
    svg = ('<ellipse cx="205" cy="400" rx="202" ry="16" fill="#000" opacity="0.13"/>'
           f'<g id="{p}-sk"><path d="M70 96 C 50 180, 40 300, 62 384 C 70 402, 232 402, 242 384 C 262 300, 252 180, 234 96 Z" fill="#f4ead2"/><path d="M196 96 H234 C 252 180, 262 300, 242 384 C 238 392, 216 397, 190 398 C 214 300, 212 190, 196 96 Z" fill="#ddcfae"/>'
           '<path d="M66 60 C 90 74, 104 58, 124 68 C 144 58, 168 74, 186 62 C 206 74, 222 60, 240 62 L234 100 H70 Z" fill="#fbf4e2"/><rect x="62" y="88" width="180" height="16" rx="8" fill="#c79d62"/>'
           f'<path d="M58 160 H246 C 250 210, 251 260, 249 306 H55 C 52 260, 53 210, 58 160 Z" fill="{a1}"/><path d="M206 160 H246 C 250 210, 251 260, 249 306 H208 C 212 256, 211 206, 206 160 Z" fill="#000" opacity="0.1"/>'
           '<circle cx="152" cy="234" r="50" fill="#fffdf6"/><path d="M152 270 V232 M152 246 C 128 246, 118 230, 118 212 C 138 212, 152 224, 152 246 Z M152 236 C 174 236, 186 220, 186 202 C 164 202, 152 216, 152 236 Z" fill="#6fae5a" stroke="#4d8640" stroke-width="4" stroke-linejoin="round"/>'
           '<path d="M88 340 H214 M108 362 H194" stroke="#cbbb95" stroke-width="8" stroke-linecap="round"/></g>'
           '<path d="M206 402 C 226 366, 262 340, 300 340 C 340 340, 380 370, 398 402 Z" fill="#a9763f"/>'
           + "".join(f'<circle cx="{x}" cy="{y}" r="{k}" fill="{c}"/>' for x, y, k, c in ((250, 384, 9, "#c79d62"), (276, 366, 8, "#8a5a36"), (300, 356, 9, "#c79d62"), (326, 368, 8, "#8a5a36"), (300, 384, 10, "#c79d62"), (352, 386, 9, "#c79d62"), (330, 392, 7, "#8a5a36"), (274, 394, 7, "#8a5a36"), (376, 396, 7, "#c79d62")))
           + f'<g id="{p}-sc"><path d="M322 330 L392 236" stroke="#8a5a36" stroke-width="15" stroke-linecap="round"/><path d="M262 322 C 270 294, 310 288, 340 308 C 352 322, 340 350, 318 358 C 290 362, 262 350, 262 322 Z" fill="#b8c5cc"/><path d="M270 320 C 280 304, 308 300, 328 314 C 312 330, 288 334, 270 320 Z" fill="#c79d62"/></g>'
           f'<g id="{p}-gr">' + "".join(f'<circle id="{p}-g{i}" cx="{x}" cy="{y}" r="6" fill="{c}" opacity="0"/>' for i, (x, y, c) in enumerate(((268, 332, "#c79d62"), (280, 338, "#8a5a36"), (258, 338, "#a9763f")))) + '</g>'
           f'<g id="{p}-sp"><path d="M20 402 C 18 372, 20 352, 24 336" stroke="#5a9444" stroke-width="7" stroke-linecap="round" fill="none"/><path d="M23 352 C 4 350, -10 334, -10 314 C 12 314, 24 330, 23 352 Z M24 340 C 26 316, 42 302, 62 302 C 60 324, 46 340, 24 340 Z" fill="#7fbb5c"/></g>')

    def rig(t0, d):
        n = max(0, int((d - 0.6) / 0.9) - 1)
        return [loop(f"#{p}-sc", "rotation: -7, y: -8", "392 236", 0.9, t0, d), loop(f"#{p}-sk", "scaleY: 1.015", "152 400", 1.2, t0, d), loop(f"#{p}-sp", "rotation: 9", "20 402", 1.0, t0, d)] + \
               [f'    tl.fromTo("#{p}-g{i}", {{ y: 0, opacity: 1 }}, {{ y: 52, opacity: 0.3, duration: 0.6, repeatDelay: 0.3, ease: "power1.in", repeat: {n}, immediateRender: false }}, {t0 + 0.2 * i:.2f});' for i in range(3)]
    return svg, (200, 402), 350, rig


def _machine(p, pal):
    """A processing machine: a hopper on top, a drum behind glass, a control panel, goods coming out on a belt."""
    a1, a2, _ = pal
    svg = ('<ellipse cx="262" cy="404" rx="262" ry="15" fill="#000" opacity="0.13"/>'
           '<rect x="64" y="352" width="26" height="50" rx="5" fill="#5d6b77"/><rect x="270" y="352" width="26" height="50" rx="5" fill="#5d6b77"/>'
           # belt
           '<path d="M318 330 H500" stroke="#46525d" stroke-width="30" stroke-linecap="round"/><path d="M318 330 H500" stroke="#7b8894" stroke-width="16" stroke-linecap="round"/>'
           + "".join(f'<circle cx="{x}" cy="330" r="7" fill="#d9e1e6"/>' for x in (328, 372, 416, 460, 496)) + '<path d="M350 346 V400 M470 346 V400" stroke="#5d6b77" stroke-width="12" stroke-linecap="round"/>'
           + "".join(f'<g id="{p}-gd{i}" opacity="0"><rect x="320" y="272" width="44" height="42" rx="7" fill="#d9a665"/><path d="M320 288 H364" stroke="#b57f46" stroke-width="5"/><rect x="336" y="272" width="12" height="16" fill="#f4e3c4"/></g>' for i in range(3))
           # hopper with its fill
           + f'<g id="{p}-hp"><path d="M96 26 H264 L222 104 H138 Z" fill="#c4d0d7"/><path d="M212 26 H264 L222 104 H188 Z" fill="#a9b9c2"/><rect x="88" y="14" width="184" height="18" rx="9" fill="#e3eaee"/><path d="M112 14 C 130 -10, 158 -4, 180 -10 C 204 -4, 232 -8, 248 14 Z" fill="#d9a665"/></g>'
           f'<rect x="40" y="100" width="280" height="258" rx="24" fill="#eef3f5"/><path d="M270 100 H296 C 310 100, 320 110, 320 124 V334 C 320 348, 310 358, 296 358 H270 Z" fill="#d3dde3"/><path d="M40 300 H320 V334 C 320 348, 310 358, 296 358 H64 C 50 358, 40 348, 40 334 Z" fill="{a1}"/>'
           '<circle cx="138" cy="204" r="76" fill="#8fa2ae"/><circle cx="138" cy="204" r="62" fill="#26343e"/>'
           f'<g id="{p}-dm">' + "".join(f'<path d="M138 204 C 132 186, 134 164, 148 150 C 158 164, 154 188, 138 204 Z" fill="{a2}" transform="rotate({a} 138 204)"/>' for a in range(0, 360, 60)) + '<circle cx="138" cy="204" r="13" fill="#eef3f5"/></g><path d="M96 178 C 102 164, 112 156, 124 152" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity="0.7" fill="none"/>'
           '<rect x="230" y="136" width="74" height="54" rx="8" fill="#26343e"/>' + f'<path id="{p}-gr" d="M238 176 L252 164 L266 170 L294 148" stroke="{a1}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
           f'<circle id="{p}-la0" cx="242" cy="214" r="10" fill="#ff7a62"/><circle id="{p}-la1" cx="268" cy="214" r="10" fill="#ffd05c"/><circle id="{p}-la2" cx="294" cy="214" r="10" fill="#6fcf84"/>'
           '<rect x="230" y="240" width="74" height="12" rx="6" fill="#b6c4cc"/><rect x="230" y="262" width="50" height="12" rx="6" fill="#b6c4cc"/><path d="M296 296 H336 V318 H296 Z" fill="#46525d"/>')

    def rig(t0, d):
        n = max(0, int((d - 2.0) / 2.4))
        js = [f'    tl.fromTo("#{p}-dm", {{ rotation: 0 }}, {{ rotation: {int(d * 110)}, svgOrigin: "138 204", duration: {d:.2f}, ease: "none" }}, {t0:.2f});', loop(f"#{p}-hp", "y: 4, rotation: 1", "180 104", 0.24, t0, d)]
        js += [loop(f"#{p}-la{i}", "opacity: 0.3", "", 0.5 + 0.13 * i, t0 + 0.15 * i, d) for i in range(3)]
        return js + [f'    tl.fromTo("#{p}-gd{i}", {{ x: 0, opacity: 1 }}, {{ x: 142, opacity: 1, duration: 2.4, ease: "none", repeat: {n}, immediateRender: false }}, {t0 + 0.8 * i:.2f});' for i in range(3)]
    return svg, (262, 404), 410, rig


def _dna(p, pal):
    """Genes, markers, primers: a double helix that turns, a magnifier over one rung."""
    a1, a2, _ = pal
    rungs, cols = [], (a1, "#ff9f6b", a2, "#f2c53d")
    for i in range(13):
        a = i * math.pi / 6
        rungs.append((26 + 28 * i, 74 * math.cos(a), a))
    pts = lambda sg: [(180 + sg * 74 * math.cos((y - 26) / 28 * math.pi / 6), y) for y in range(14, 376, 6)]  # noqa: E731
    line = lambda q: "M" + " L".join(f"{x:.1f} {y}" for x, y in q)  # noqa: E731
    svg = ('<ellipse cx="180" cy="404" rx="150" ry="14" fill="#000" opacity="0.13"/><g transform="rotate(12 180 200)">'
           + "".join(f'<g id="{p}-rg{i}"><path d="M{180 - w:.1f} {y} H180" stroke="{cols[i % 4]}" stroke-width="13"/><path d="M180 {y} H{180 + w:.1f}" stroke="{cols[(i + 2) % 4]}" stroke-width="13"/></g>' for i, (y, w, _) in enumerate(rungs))
           + f'<path d="{line(pts(-1))}" stroke="#7d8fd1" stroke-width="17" stroke-linecap="round" stroke-linejoin="round" fill="none"/><path d="{line(pts(1))}" stroke="#4f66b5" stroke-width="17" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
           + "".join(f'<circle cx="{180 + sg * w:.1f}" cy="{y}" r="11" fill="{c}"/>' for y, w, _ in rungs for sg, c in ((-1, "#aab7e6"), (1, "#7d8fd1"))) + '</g>'
           f'<g id="{p}-mg"><path d="M296 296 L352 366" stroke="#4a5560" stroke-width="24" stroke-linecap="round"/><circle cx="256" cy="244" r="66" fill="#ffffff" opacity="0.4"/><circle cx="256" cy="244" r="66" fill="none" stroke="#5d6b77" stroke-width="14"/><path d="M216 226 C 222 208, 236 198, 252 196" stroke="#fff" stroke-width="9" stroke-linecap="round" fill="none"/></g>'
           f'<g id="{p}-ok"><circle cx="56" cy="116" r="30" fill="#fff"/><path d="M42 117 L52 128 L71 105" stroke="{a1}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" fill="none"/></g>')

    def rig(t0, d):
        js = [loop(f"#{p}-mg", "x: -34, y: -64", "", 1.5, t0, d), loop(f"#{p}-ok", "scale: 1.14", "56 116", 0.8, t0, d)]
        return js + [loop(f"#{p}-rg{i}", "opacity: 0.35", "", 0.6, t0 + 0.12 * i, d - 0.12 * i) for i in range(13)]
    return svg, (180, 404), 400, rig


def _petri(p, pal):
    """A strain: a culture dish with colonies, its lid ajar, a loop that streaks it, rods drawn large in a bubble."""
    a1, a2, _ = pal
    rng = random.Random(4)
    dots = []
    while len(dots) < 22:
        x, y, k = rng.uniform(60, 330), rng.uniform(268, 344), rng.uniform(5, 13)
        if ((x - 195) / 140) ** 2 + ((y - 306) / 42) ** 2 < 0.86 and all(abs(x - a) > (k + c) * 1.05 or abs(y - b) > (k + c) * 0.6 for a, b, c in dots):
            dots.append((x, y, k))
    rods = ((302, 80, -30), (352, 104, 24), (314, 134, 10), (366, 62, 60))
    svg = ('<ellipse cx="200" cy="396" rx="200" ry="15" fill="#000" opacity="0.13"/>'
           '<path d="M30 306 V340 C 30 372, 104 394, 195 394 C 286 394, 360 372, 360 340 V306 Z" fill="#cfe3ea"/><ellipse cx="195" cy="306" rx="165" ry="54" fill="#eaf6f9"/><ellipse cx="195" cy="308" rx="149" ry="46" fill="#f3e2b8"/>'
           + "".join(f'<ellipse id="{p}-co{i}" cx="{x:.0f}" cy="{y:.0f}" rx="{k:.1f}" ry="{k * .62:.1f}" fill="{(a1, a2, "#fffdf6")[i % 3]}"/>' for i, (x, y, k) in enumerate(dots))
           + '<path d="M36 330 C 60 362, 130 378, 195 378" stroke="#fff" stroke-width="7" stroke-linecap="round" fill="none" opacity="0.8"/>'
           f'<g id="{p}-lp"><path d="M150 292 L58 96" stroke="#8a979f" stroke-width="7" stroke-linecap="round"/><path d="M76 134 L36 48" stroke="#4a5560" stroke-width="20" stroke-linecap="round"/><ellipse cx="156" cy="304" rx="15" ry="11" fill="none" stroke="#8a979f" stroke-width="6"/></g>'
           '<path d="M262 238 L296 172" stroke="#8fa2ae" stroke-width="5" stroke-dasharray="3 13" stroke-linecap="round"/><circle cx="334" cy="98" r="86" fill="#ffffff"/><circle cx="334" cy="98" r="86" fill="none" stroke="' + a1 + '" stroke-width="9"/>'
           + "".join(f'<g id="{p}-ro{i}"><g transform="translate({x} {y}) rotate({r_})"><rect x="-25" y="-11" width="50" height="22" rx="11" fill="{a1 if i % 2 else a2}"/><path d="M-14 -4 H8" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity="0.7"/><path d="M25 0 q 8 -8 14 0 t 12 0" stroke="{a1 if i % 2 else a2}" stroke-width="4" fill="none" stroke-linecap="round"/></g></g>' for i, (x, y, r_) in enumerate(rods)))

    def rig(t0, d):
        js = [loop(f"#{p}-lp", "x: 74, y: 10", "", 1.0, t0, d)]
        js += [loop(f"#{p}-ro{i}", f"rotation: {(-1) ** i * 16}, x: {(-1) ** i * 6}, y: {5 if i % 3 else -5}", f"{x} {y}", 0.7 + 0.11 * i, t0 + 0.1 * i, d) for i, (x, y, _) in enumerate(rods)]
        return js + [loop(f"#{p}-co{i}", "scale: 1.28", f"{x:.0f} {y:.0f}", 0.9 + 0.05 * (i % 6), t0 + 0.06 * i, d - 0.06 * i) for i, (x, y, _) in enumerate(dots) if not i % 2]
    return svg, (200, 396), 385, rig


def _sprayer(p, pal):
    """Crop protection, a cleaner, a disinfectant: a trigger bottle and its mist, a shield over a leaf."""
    a1, a2, _ = pal
    svg = ('<ellipse cx="210" cy="402" rx="200" ry="15" fill="#000" opacity="0.13"/>'
           + "".join(f'<circle id="{p}-m{i}" cx="{x}" cy="{y}" r="{k}" fill="#8fd0ea" opacity="0"/>' for i, (x, y, k) in enumerate(((182, 74, 9), (178, 88, 7), (184, 60, 7), (176, 100, 6), (186, 82, 8), (180, 66, 6))))
           + f'<g id="{p}-hd"><path d="M206 50 H296 C 322 50, 338 66, 340 92 L342 122 H248 V96 H212 C 202 96, 198 90, 198 82 V62 C 198 54, 200 50, 206 50 Z" fill="{a1}"/><rect x="184" y="60" width="22" height="28" rx="5" fill="#46525d"/><path d="M216 62 H292" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity="0.5"/>'
           f'<g id="{p}-tr"><path d="M246 98 C 236 124, 226 136, 212 148 C 222 156, 238 150, 252 128 Z" fill="#46525d"/></g></g><rect x="262" y="118" width="70" height="34" rx="6" fill="#e3eaee"/><path d="M262 130 H332 M262 141 H332" stroke="#c0ccd3" stroke-width="4"/>'
           '<path d="M258 150 H336 C 340 176, 384 190, 384 236 V370 C 384 390, 372 400, 352 400 H242 C 222 400, 210 390, 210 370 V236 C 210 190, 254 176, 258 150 Z" fill="#eef7f9"/>'
           f'<path d="M210 262 C 240 250, 270 274, 300 262 C 330 250, 356 274, 384 262 V370 C 384 390, 372 400, 352 400 H242 C 222 400, 210 390, 210 370 Z" fill="{a2}" opacity="0.6"/><path d="M340 176 C 352 190, 384 202, 384 236 V370 C 384 390, 372 400, 352 400 H336 Z" fill="#000" opacity="0.07"/><rect x="238" y="276" width="118" height="92" rx="12" fill="#fffdf6"/>'
           f'<path d="M297 288 L326 298 V320 C 326 340, 312 352, 297 358 C 282 352, 268 340, 268 320 V298 Z" fill="{a1}"/><path d="M284 322 L294 333 L312 310" stroke="#fff" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
           f'<g id="{p}-lf"><path d="M88 400 C 84 340, 84 300, 90 250" stroke="#5a9444" stroke-width="10" stroke-linecap="round" fill="none"/><path d="M86 330 C 40 336, 6 306, 2 258 C 50 256, 84 286, 86 330 Z" fill="#6fae5a"/><path d="M88 292 C 92 244, 126 216, 168 218 C 168 264, 136 294, 88 292 Z" fill="#86c065"/><path d="M88 262 C 66 232, 68 194, 92 170 C 114 198, 114 236, 88 262 Z" fill="#94cc70"/><path d="M80 324 C 60 308, 40 288, 20 272 M96 286 C 116 262, 136 244, 156 230" stroke="#4d8640" stroke-width="4" stroke-linecap="round" fill="none"/></g>')

    def rig(t0, d):
        n = max(0, int((d - 0.5) / 1.1) - 1)
        js = [loop(f"#{p}-tr", "rotation: -16", "250 100", 0.55, t0, d), loop(f"#{p}-lf", "rotation: 4", "88 400", 1.1, t0, d)]
        return js + [f'    tl.fromTo("#{p}-m{i}", {{ x: 0, y: 0, opacity: 0.95 }}, {{ x: {-96 - 12 * i}, y: {(-20, 44, -48, 92, 14, 66)[i]}, opacity: 0, duration: 0.9, repeatDelay: 0.2, ease: "power2.out", repeat: {n}, immediateRender: false }}, {t0 + 0.04 * i:.2f});' for i in range(6)]
    return svg, (205, 402), 352, rig


def _drone(p, pal):
    """A spraying drone at work over three small crops: the rotors blur round, the body bobs, the mist falls from its nozzles."""
    a1, a2, _ = pal
    crops = "".join(f'<g id="{p}-cp{i}"><path d="M{x} 420 C {x - 6} 396, {x - 34} 386, {x - 46} 362 C {x - 18} 362, {x - 4} 380, {x} 400 C {x + 4} 376, {x + 18} 356, {x + 46} 354 C {x + 36} 384, {x + 8} 394, {x} 420 Z" '
                    f'fill="{"#6aa84f" if i % 2 else "#7fbb5c"}"/><path d="M{x} 420 C {x - 4} 384, {x - 4} 358, {x + 2} 334 C {x + 14} 360, {x + 10} 390, {x} 420 Z" fill="#94cc70"/></g>' for i, x in enumerate((90, 230, 370)))
    svg = '<ellipse cx="230" cy="424" rx="214" ry="14" fill="#000" opacity="0.13"/>' + crops + f'<g id="{p}-dr">'
    svg += "".join(f'<path id="{p}-ms{i}" d="M{x} 196 L{x - 34} 330 L{x + 34} 330 Z" fill="#cfeaf5" opacity="0"/>' for i, x in enumerate((96, 230, 364)))
    svg += "".join(f'<circle id="{p}-dp{i}-{k}" cx="{x - 14 + 14 * k}" cy="206" r="4.5" fill="#6fb9dc" opacity="0"/>' for i, x in enumerate((96, 230, 364)) for k in range(3))
    svg += ('<path d="M64 98 L166 126 M396 98 L294 126" stroke="#4a5560" stroke-width="15" stroke-linecap="round"/>'
            '<path d="M84 186 H376" stroke="#5d6b77" stroke-width="9" stroke-linecap="round"/><path d="M178 158 L170 186 M282 158 L290 186" stroke="#5d6b77" stroke-width="9" stroke-linecap="round"/>'
            + "".join(f'<rect x="{x - 9}" y="182" width="18" height="20" rx="5" fill="#36414b"/>' for x in (96, 230, 364)) +
            f'<rect x="150" y="84" width="160" height="80" rx="30" fill="{a1}"/><path d="M150 114 C 150 97, 163 84, 180 84 H280 C 297 84, 310 97, 310 114 Z" fill="#fff" opacity="0.28"/>'
            f'<rect x="192" y="140" width="76" height="40" rx="12" fill="#eef6f9"/><rect x="192" y="158" width="76" height="22" rx="10" fill="{a2}" opacity="0.55"/>'
            '<circle cx="230" cy="120" r="19" fill="#26303a"/><circle cx="230" cy="120" r="10" fill="#7fd0ea"/><circle cx="225" cy="115" r="4" fill="#fff"/>'
            f'<circle id="{p}-lt" cx="284" cy="112" r="6" fill="#ff6b57"/>')
    for i, x in enumerate((64, 396)):
        svg += (f'<rect x="{x - 9}" y="66" width="18" height="36" rx="6" fill="#36414b"/><ellipse cx="{x}" cy="62" rx="74" ry="11" fill="#9fb2bf" opacity="0.35"/>'
                f'<g id="{p}-tb{i}"><rect x="{x - 72}" y="58" width="144" height="8" rx="4" fill="#4a5560"/></g><circle cx="{x}" cy="62" r="8" fill="#26303a"/>')
    svg += "</g>"

    def rig(t0, d):
        js = [loop(f"#{p}-dr", "y: -12, rotation: 1.6", "230 124", 1.1, t0, d), loop(f"#{p}-lt", "opacity: 0.15", "", 0.45, t0, d)]
        js += [loop(f"#{p}-tb{i}", "scaleX: 0.12", f"{x} 62", 0.11 + 0.01 * i, t0, d, "none") for i, x in enumerate((64, 396))]
        js += [loop(f"#{p}-cp{i}", f"rotation: {5 if i % 2 else -5}", f"{x} 420", 0.8 + 0.12 * i, t0, d) for i, x in enumerate((90, 230, 370))]
        n = int((d - 0.9) / 0.9) - 1
        if n >= 1:
            js += [f'    tl.fromTo("#{p}-ms{i}", {{ opacity: 0 }}, {{ opacity: 0.5, duration: 0.5, ease: "sine.out", immediateRender: false }}, {t0 + 0.3:.2f});' for i in range(3)]
            js += [f'    tl.fromTo("#{p}-dp{i}-{k}", {{ y: 0, x: 0, opacity: 0.95 }}, {{ y: 124, x: {(k - 1) * 17}, opacity: 0.2, duration: 0.8, ease: "power1.in", repeat: {n - 1}, repeatDelay: 0.1, immediateRender: false }}, '
                   f'{t0 + 0.35 + 0.22 * k + 0.08 * i:.2f});' for i in range(3) for k in range(3)]
        return js
    return svg, (230, 424), 384, rig


def _tractor(p, pal):
    """A field tractor in profile, facing left (toward the person): the wheels turn, the body shakes on them, the exhaust puffs."""
    a1, _, _ = pal
    wheels = [(384, 296, 106, 12), (118, 332, 70, 9)]
    svg = ('<ellipse cx="250" cy="402" rx="262" ry="15" fill="#000" opacity="0.14"/>'
           + "".join(f'<circle id="{p}-pf{i}" cx="146" cy="66" r="{11 + 3 * i}" fill="#8f979d" opacity="0"/>' for i in range(3))
           + f'<g id="{p}-bd"><rect x="138" y="76" width="16" height="92" rx="7" fill="#434c54"/>'
           f'<path d="M262 40 H414 C 422 40, 428 46, 428 54 V60 H252 V52 C 252 45, 256 40, 262 40 Z" fill="{a1}"/>'
           '<path d="M270 60 L254 186 M408 60 L424 200" stroke="#434c54" stroke-width="13" stroke-linecap="round"/>'
           '<path d="M276 66 H402 L414 190 H262 Z" fill="#cfe9f2" opacity="0.8"/><path d="M300 72 L284 182 M326 72 L312 182" stroke="#fff" stroke-width="7" opacity="0.6"/>'
           f'<path d="M58 176 C 58 162, 70 154, 84 154 H262 L276 188 H436 C 452 188, 460 200, 460 214 V286 H204 L186 300 H72 C 62 300, 56 292, 56 282 Z" fill="{a1}"/>'
           '<path d="M58 176 C 58 162, 70 154, 84 154 H262 L268 170 H58 Z" fill="#fff" opacity="0.3"/>'
           '<path d="M92 196 H168 M92 214 H168 M92 232 H168" stroke="#26303a" stroke-width="8" stroke-linecap="round" opacity="0.55"/>'
           '<circle cx="66" cy="194" r="12" fill="#ffe9a3"/><path d="M196 300 H300" stroke="#434c54" stroke-width="20" stroke-linecap="round"/>'
           '<path d="M282 250 C 296 196, 346 168, 398 172 C 446 176, 482 206, 494 250" stroke="#434c54" stroke-width="16" fill="none" stroke-linecap="round"/></g>')
    for i, (x, y, r, n) in enumerate(wheels):
        lugs = "".join(f'<rect x="{x - 9}" y="{y - r - 5}" width="18" height="20" rx="4" fill="#1f2429" transform="rotate({360 / n * k:.1f} {x} {y})"/>' for k in range(n))
        svg += (f'<g id="{p}-wh{i}">{lugs}<circle cx="{x}" cy="{y}" r="{r}" fill="#2d343a"/><circle cx="{x}" cy="{y}" r="{r * 0.6:.0f}" fill="#f2c14e"/>'
                + "".join(f'<circle cx="{x}" cy="{y - r * 0.4:.0f}" r="{r * 0.1:.0f}" fill="#b98a22" transform="rotate({72 * k} {x} {y})"/>' for k in range(5))
                + f'<circle cx="{x}" cy="{y}" r="{r * 0.2:.0f}" fill="#8a6414"/></g>')

    def rig(t0, d):
        js = [loop(f"#{p}-bd", "y: -4, rotation: 0.4", "250 300", 0.16, t0, d)]
        js += [f'    tl.fromTo("#{p}-wh{i}", {{ rotation: 0, svgOrigin: "{x} {y}" }}, {{ rotation: {-60 * d * 106 / r:.0f}, svgOrigin: "{x} {y}", duration: {d:.2f}, ease: "none" }}, {t0:.2f});' for i, (x, y, r, _) in enumerate(wheels)]
        n = int((d - 0.6) / 1.5) - 1
        if n >= 1:
            js += [f'    tl.fromTo("#{p}-pf{i}", {{ y: 0, x: 0, opacity: 0.6 }}, {{ y: -70, x: 46, opacity: 0, duration: 1.3, ease: "sine.out", repeat: {n - 1}, repeatDelay: 0.2, immediateRender: false }}, {t0 + 0.2 + 0.5 * i:.2f});' for i in range(3)]
        return js
    return svg, (250, 402), 362, rig


def _truck(p, pal):
    """A refrigerated truck in profile, facing left (toward the person): the wheels turn, cold air slips along the box."""
    a1, a2, _ = pal
    wheels = [(112, 330, 46), (372, 330, 46), (474, 330, 46)]
    flake = "".join(f'<path d="M352 {146 - 46} V146 M340 {146 - 38} L352 {146 - 26} L364 {146 - 38}" transform="rotate({60 * k} 352 146)"/>' for k in range(6))
    svg = ('<ellipse cx="280" cy="378" rx="284" ry="14" fill="#000" opacity="0.14"/>'
           f'<g id="{p}-bd"><rect x="30" y="296" width="512" height="26" rx="8" fill="#434c54"/>'
           '<rect x="176" y="22" width="372" height="272" rx="16" fill="#fbfdfe"/><path d="M176 236 H548 V278 C 548 288, 542 294, 532 294 H192 C 182 294, 176 288, 176 278 Z" fill="#dbe6eb"/>'
           f'<path d="M176 214 H548 V240 H176 Z" fill="{a1}"/><path d="M176 240 H548 V250 H176 Z" fill="{a2}"/>'
           '<path d="M496 22 V294" stroke="#c6d3d9" stroke-width="5"/><rect x="506" y="140" width="9" height="42" rx="4.5" fill="#8d9aa1"/>'
           '<path d="M192 36 H480" stroke="#fff" stroke-width="8" stroke-linecap="round"/>'
           f'<g stroke="{a2}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" fill="none"><g id="{p}-fk">{flake}</g></g>'
           '<rect x="118" y="34" width="64" height="70" rx="12" fill="#c3d0d7"/><circle cx="150" cy="69" r="23" fill="#8d9aa1"/>'
           f'<g id="{p}-fn"><path d="M150 48 V90 M129 69 H171" stroke="#e8eff2" stroke-width="8" stroke-linecap="round"/></g>'
           f'<path d="M22 238 C 22 226, 28 218, 38 214 L62 136 C 66 124, 74 118, 86 118 H166 V298 H34 C 26 298, 22 292, 22 284 Z" fill="{a1}"/>'
           '<path d="M52 212 L74 146 C 76 140, 80 138, 86 138 H108 V212 Z M120 138 H152 V212 H120 Z" fill="#cfe9f2"/><path d="M92 146 L74 204 M138 146 L128 180" stroke="#fff" stroke-width="7" opacity="0.7" stroke-linecap="round"/>'
           '<path d="M114 138 V290 M124 230 H142" stroke="#000" stroke-width="5" opacity="0.18" stroke-linecap="round"/><path d="M22 252 H40 V272 H22 Z" fill="#ffe9a3"/><rect x="14" y="286" width="60" height="18" rx="8" fill="#434c54"/></g>')
    for i, (x, y, r) in enumerate(wheels):
        svg += (f'<path d="M{x - 58} {y - 8} A58 58 0 0 1 {x + 58} {y - 8} Z" fill="#26303a"/><g id="{p}-wh{i}"><circle cx="{x}" cy="{y}" r="{r}" fill="#2d343a"/><circle cx="{x}" cy="{y}" r="26" fill="#d5dde1"/>'
                + "".join(f'<circle cx="{x}" cy="{y - 16}" r="4.5" fill="#7d8a91" transform="rotate({72 * k} {x} {y})"/>' for k in range(5)) + f'<circle cx="{x}" cy="{y}" r="8" fill="#7d8a91"/></g>')
    svg += '<g stroke="#fff" stroke-width="9" stroke-linecap="round" fill="none">' + "".join(f'<path id="{p}-ca{i}" d="M{x} {y} c 26 -14, 44 12, 70 0" opacity="0"/>' for i, (x, y) in enumerate(((560, 90), (566, 150), (556, 206)))) + "</g>"

    def rig(t0, d):
        js = [loop(f"#{p}-bd", "y: -3", "280 300", 0.2, t0, d)]
        js += [f'    tl.fromTo("#{p}-wh{i}", {{ rotation: 0, svgOrigin: "{x} {y}" }}, {{ rotation: {-130 * d:.0f}, svgOrigin: "{x} {y}", duration: {d:.2f}, ease: "none" }}, {t0:.2f});' for i, (x, y, _) in enumerate(wheels)]
        js += [f'    tl.fromTo("#{p}-fn", {{ rotation: 0, svgOrigin: "150 69" }}, {{ rotation: {300 * d:.0f}, svgOrigin: "150 69", duration: {d:.2f}, ease: "none" }}, {t0:.2f});',
               f'    tl.fromTo("#{p}-fk", {{ rotation: 0, svgOrigin: "352 146" }}, {{ rotation: {24 * d:.0f}, svgOrigin: "352 146", duration: {d:.2f}, ease: "none" }}, {t0:.2f});']
        n = int((d - 0.6) / 1.6) - 1
        if n >= 1:
            js += [f'    tl.fromTo("#{p}-ca{i}", {{ x: -30, opacity: 0.9 }}, {{ x: 60, opacity: 0, duration: 1.3, ease: "sine.out", repeat: {n - 1}, repeatDelay: 0.3, immediateRender: false }}, {t0 + 0.2 + 0.4 * i:.2f});' for i in range(3)]
        return js
    return svg, (280, 378), 356, rig


def _flower(p, pal):
    """Pot flowers (chrysanthemums and the like): each bloom sways on its own stem, one bud opens."""
    a1, a2, _ = pal
    blooms = [(96, 150, 50, "#ff9fb8", "#ef6f93"), (302, 138, 52, "#ffd257", "#f0ab2e"), (200, 84, 62, "#fff6fa", "#f3b6ca"), (150, 208, 42, "#ffd257", "#f0ab2e"), (258, 212, 44, "#ff9fb8", "#ef6f93")]

    def head(x, y, r, c, dk):
        ring = lambda n, rr, w, col, off: "".join(f'<ellipse cx="{x}" cy="{y - rr:.0f}" rx="{w:.0f}" ry="{r * 0.3:.0f}" fill="{col}" transform="rotate({360 / n * k + off:.1f} {x} {y})"/>' for k in range(n))  # noqa: E731
        return (ring(14, r * 0.72, r * 0.15, dk, 0) + ring(14, r * 0.66, r * 0.14, c, 12) + ring(10, r * 0.42, r * 0.13, dk, 4) + ring(10, r * 0.36, r * 0.13, c, 20)
                + f'<circle cx="{x}" cy="{y}" r="{r * 0.24:.0f}" fill="#f7c948"/><circle cx="{x}" cy="{y}" r="{r * 0.13:.0f}" fill="#d99a25"/>')
    leaf = lambda x, y, a, k: f'<path d="M0 0 C 16 -34, 52 -40, 84 -22 C 70 6, 34 20, 0 0 Z" fill="{("#5f9c47", "#7fbb5c")[k % 2]}" transform="translate({x} {y}) rotate({a})"/><path d="M8 -4 C 30 -14, 50 -20, 70 -20" stroke="#fff" stroke-width="4" opacity="0.35" fill="none" transform="translate({x} {y}) rotate({a})"/>'  # noqa: E731
    svg = ('<ellipse cx="200" cy="432" rx="150" ry="14" fill="#000" opacity="0.13"/>'
           + "".join(f'<g id="{p}-fl{i}"><path d="M{200 + (x - 200) * 0.25:.0f} 318 C {200 + (x - 200) * 0.4:.0f} 262, {x} {y + r + 40}, {x} {y}" stroke="#4d8640" stroke-width="10" fill="none" stroke-linecap="round"/>{head(x, y, r, c, dk)}</g>' for i, (x, y, r, c, dk) in enumerate(blooms))
           + "".join(leaf(x, y, a, k) for k, (x, y, a) in enumerate(((206, 312, -14), (196, 314, 194), (218, 300, -52), (184, 300, 232), (200, 306, -92), (228, 318, 8), (172, 318, 174))))
           + f'<path d="M112 314 H288 L268 414 C 266 424, 258 430, 248 430 H152 C 142 430, 134 424, 132 414 Z" fill="{a1}"/><path d="M236 314 H288 L268 414 C 266 424, 258 430, 248 430 H214 C 228 396, 236 356, 236 314 Z" fill="#000" opacity="0.1"/>'
           f'<rect x="98" y="292" width="204" height="36" rx="12" fill="{a2}"/><rect x="110" y="299" width="150" height="8" rx="4" fill="#fff" opacity="0.4"/><path d="M200 398 C 174 380, 168 366, 178 356 C 188 348, 198 354, 200 364 C 202 354, 212 348, 222 356 C 232 366, 226 380, 200 398 Z" fill="#fff" opacity="0.75"/>')

    def rig(t0, d):
        return [loop(f"#{p}-fl{i}", f"rotation: {(-4, 4, 2.5, 3.5, -3.5)[i]}", "200 320", 1.0 + 0.13 * i, t0 + 0.05 * i, d - 0.05 * i) for i in range(5)]
    return svg, (200, 432), 412, rig


def _mushroom(p, pal):
    caps = [(90, 250, 70, "#c8743f"), (200, 220, 90, "#b8622f"), (300, 262, 60, "#d68a50")]
    svg = ('<ellipse cx="200" cy="396" rx="200" ry="14" fill="#000" opacity="0.12"/>'
           '<rect x="10" y="300" width="380" height="96" rx="48" fill="#8a5a36"/><ellipse cx="384" cy="348" rx="30" ry="48" fill="#d6a66e"/>'
           '<ellipse cx="384" cy="348" rx="16" ry="28" fill="none" stroke="#8a5a36" stroke-width="5"/>'
           '<path d="M40 330 C 120 322, 220 338, 330 326" stroke="#6b4428" stroke-width="5" fill="none"/>'
           '<path d="M60 366 C 160 358, 240 372, 340 362" stroke="#6b4428" stroke-width="5" fill="none"/>')
    for i, (x, y, r, f) in enumerate(caps):
        svg += (f'<g id="{p}-mu{i}"><path d="M{x - r * 0.28:.0f} 306 C {x - r * 0.3:.0f} {y + 30}, {x - r * 0.2:.0f} {y + 6}, {x - r * 0.18:.0f} {y} '
                f'L{x + r * 0.18:.0f} {y} C {x + r * 0.2:.0f} {y + 6}, {x + r * 0.3:.0f} {y + 30}, {x + r * 0.28:.0f} 306 Z" fill="#f3e6cc"/>'
                f'<path d="M{x - r} {y + 4} C {x - r} {y - r * 0.9:.0f}, {x + r} {y - r * 0.9:.0f}, {x + r} {y + 4} C {x + r * 0.5:.0f} {y + 18}, {x - r * 0.5:.0f} {y + 18}, {x - r} {y + 4} Z" fill="{f}"/>'
                f'<ellipse cx="{x - r * 0.35:.0f}" cy="{y - r * 0.4:.0f}" rx="{r * 0.16:.0f}" ry="{r * 0.1:.0f}" fill="#fff" opacity="0.5"/></g>')
    svg += "".join(f'<circle id="{p}-spo{i}" cx="{120 + 60 * i}" cy="200" r="5" fill="#f7e7c4" opacity="0"/>' for i in range(4))

    def rig(t0, d):
        js = [loop(f"#{p}-mu{i}", "scaleY: 1.05, scaleX: 0.97", f"{x} 306", 0.9 + 0.15 * i, t0 + 0.12 * i, d) for i, (x, _, _, _) in enumerate(caps)]
        n = max(1, int((d - 0.6) / 1.8) - 1)
        js += [f'    tl.fromTo("#{p}-spo{i}", {{ y: 0, x: 0, opacity: 0.9 }}, {{ y: -120, x: {(-1) ** i * 30}, opacity: 0, duration: 1.7, ease: "sine.out", repeat: {n}, repeatDelay: 0.1 }}, {t0 + 0.4 * i:.2f});' for i in range(4)]
        return js
    return svg, (200, 396), 330, rig


def _fish(p, pal):
    a1 = pal[0]
    fish = [(150, 200, 1.0, "#f08a4b"), (270, 280, 0.8, a1), (120, 320, 0.7, "#f2c94c")]
    svg = ('<ellipse cx="210" cy="414" rx="210" ry="14" fill="#000" opacity="0.12"/>'
           '<rect x="20" y="80" width="380" height="320" rx="22" fill="#bfe6f2" opacity="0.65"/>'
           '<rect x="30" y="120" width="360" height="270" rx="14" fill="#7fcbe0"/>'
           '<path d="M30 360 C 120 340, 260 350, 390 336 L390 376 C 390 384, 384 390, 376 390 L44 390 C 36 390, 30 384, 30 376 Z" fill="#e8d3a6"/>'
           '<path d="M330 360 C 320 300, 350 270, 340 220 M350 360 C 360 320, 340 290, 362 250" stroke="#5fae6a" stroke-width="9" fill="none" stroke-linecap="round"/>'
           '<rect x="12" y="70" width="396" height="24" rx="8" fill="#5c7f8f"/><rect x="12" y="396" width="396" height="20" rx="6" fill="#5c7f8f"/>'
           '<rect x="44" y="140" width="14" height="200" rx="7" fill="#fff" opacity="0.35"/>')
    for i, (x, y, k, f) in enumerate(fish):
        svg += (f'<g id="{p}-fi{i}"><g transform="translate({x} {y}) scale({k})"><g id="{p}-ft{i}"><path d="M-46 0 L-80 -26 L-74 0 L-80 26 Z" fill="{f}"/></g>'
                f'<ellipse cx="0" cy="0" rx="52" ry="30" fill="{f}"/><path d="M-8 -28 C 6 -46, 26 -40, 30 -24 Z" fill="{f}"/>'
                '<circle cx="28" cy="-6" r="7" fill="#fff"/><circle cx="30" cy="-6" r="3.5" fill="#2b2320"/></g></g>')
    svg += "".join(f'<circle id="{p}-bu{i}" cx="{200 + 40 * i}" cy="330" r="{5 + i % 2 * 3}" fill="#fff" opacity="0"/>' for i in range(3))

    def rig(t0, d):
        js = []
        for i, (x, y, k, _) in enumerate(fish):
            js.append(loop(f"#{p}-fi{i}", f"x: {(-1) ** i * 26}, y: {6 - 4 * i}", "", 1.3 + 0.2 * i, t0 + 0.1 * i, d))
            js.append(loop(f"#{p}-ft{i}", "scaleY: 0.6", "-46 0", 0.25 + 0.05 * i, t0, d))
        n = max(1, int((d - 0.6) / 1.6) - 1)
        js += [f'    tl.fromTo("#{p}-bu{i}", {{ y: 0, opacity: 0.85 }}, {{ y: -190, opacity: 0, duration: 1.5, ease: "none", repeat: {n}, repeatDelay: 0.1 }}, {t0 + 0.45 * i:.2f});' for i in range(3)]
        return js
    return svg, (210, 414), 350, rig


def _box(p, pal):
    a1, a2, _ = pal
    svg = ('<ellipse cx="210" cy="404" rx="210" ry="14" fill="#000" opacity="0.12"/>'
           + "".join(f'<g id="{p}-jr{i}"><rect x="{100 + 80 * i}" y="120" width="62" height="110" rx="12" fill="{c}"/>'
                     f'<rect x="{96 + 80 * i}" y="104" width="70" height="24" rx="6" fill="#5c4a3c"/>'
                     f'<rect x="{108 + 80 * i}" y="156" width="46" height="44" rx="6" fill="#fffaf0"/></g>'
                     for i, c in enumerate((a1, "#e9a23b", a2)))
           + f'<g id="{p}-fl0"><path d="M60 214 L20 150 L196 150 L210 214 Z" fill="#d8a46a"/></g>'
           + f'<g id="{p}-fl1"><path d="M360 214 L400 150 L224 150 L210 214 Z" fill="#c8945a"/></g>'
           '<path d="M60 210 L360 210 L360 392 C 360 398, 356 402, 350 402 L70 402 C 64 402, 60 398, 60 392 Z" fill="#c8945a"/>'
           '<path d="M60 210 L360 210 L350 236 L70 236 Z" fill="#a9763f"/>'
           '<rect x="150" y="270" width="120" height="70" rx="10" fill="#fffaf0"/><path d="M172 296 H248 M172 316 H230" stroke="#a9763f" stroke-width="7" stroke-linecap="round"/>')

    def rig(t0, d):
        js = [loop(f"#{p}-fl0", "rotation: -6", "60 214", 1.1, t0, d), loop(f"#{p}-fl1", "rotation: 6", "360 214", 1.1, t0 + 0.2, d - 0.2)]
        js += [loop(f"#{p}-jr{i}", "y: -14", "", 0.7 + 0.1 * i, t0 + 0.2 * i, d) for i in range(3)]
        return js
    return svg, (210, 404), 310, rig


def _turbine(p, pal):
    """A wind turbine on its yellow foundation: the rotor turns, a stripe in the palette runs round the tower."""
    a1, a2, _ = pal
    blade = ('<path d="M-8 -8 C -22 -48, -17 -96, -5 -172 C -3 -180, 3 -180, 4 -172 C 9 -110, 10 -50, 8 -8 Z" fill="#fdfefe"/>'
             '<path d="M8 -8 C 10 -50, 9 -110, 4 -172 C 3 -178, 0 -179, -1 -178 C 2 -110, 2 -50, 0 -8 Z" fill="#cfdce4"/>'
             f'<path d="M-9.5 -140 L6.5 -140 L5.5 -156 L-7.5 -156 Z" fill="{a1}"/>')
    rotor = "".join(f'<g transform="rotate({k * 120})">{blade}</g>' for k in range(3))
    svg = ('<ellipse cx="180" cy="520" rx="118" ry="13" fill="#000" opacity="0.14"/>'
           '<path d="M112 520 L124 476 H236 L248 520 Z" fill="#c9cfd3"/><path d="M196 476 H236 L248 520 H200 Z" fill="#aab3b9"/>'
           '<rect x="150" y="416" width="60" height="62" rx="5" fill="#f2b632"/><path d="M186 416 H205 C 208 416, 210 418, 210 421 V473 C 210 476, 208 478, 205 478 H186 Z" fill="#d79a1d"/>'
           '<rect x="136" y="408" width="88" height="11" rx="5" fill="#e0a527"/><path d="M142 408 V386 H218 V408 M161 386 V408 M180 386 V408 M199 386 V408" stroke="#e0a527" stroke-width="4.5" fill="none"/>'
           '<path d="M168 186 H192 L202 408 H158 Z" fill="#f4f8fa"/><path d="M182 186 H192 L202 408 H185 Z" fill="#ccd9e1"/>'
           f'<path d="M162.5 312 H197.700 L198.800 336 H161.300 Z" fill="{a1}"/><path d="M183.5 312 H197.700 L198.800 336 H184 Z" fill="{a2}"/>'
           '<rect x="171" y="378" width="16" height="30" rx="5" fill="#6d7f8b"/>'
           '<rect x="150" y="160" width="72" height="34" rx="14" fill="#e6eef2"/><path d="M150 180 H222 C 221 188, 216 194, 208 194 H164 C 156 194, 151 188, 150 180 Z" fill="#c3d1d9"/>'
           f'<g transform="translate(180 176)"><g id="{p}-tb">{rotor}</g><circle r="17" fill="#eef4f7"/><circle r="8" fill="{a2}"/></g>')

    def rig(t0, d):  # one steady turn every five seconds
        return [f'tl.fromTo("#{p}-tb", {{ rotation: -20 }}, {{ rotation: {round(-20 + 72 * d)}, svgOrigin: "0 0", duration: {d:.2f}, ease: "none", immediateRender: false }}, {t0:.2f});']
    return svg, (180, 524), 524, rig


# the point a callout should touch, in each subject's local units (the glass, not the bottle; the cow's head)
FOCUS = {"cow": (600, 150), "dairy": (600, 150), "pig": (440, 160), "chicken": (200, 220), "duck": (280, 100), "goat": (430, 100), "horse": (500, 110), "dog": (200, 130), "cat": (200, 130),
         "bee": (220, 210), "silkworm": (330, 160), "rice": (160, 190), "wheat": (160, 150), "plant": (150, 130), "tree": (190, 120), "fruit": (232, 160), "drone": (230, 120), "tractor": (160, 200), "beer": (115, 250), "bowl": (180, 130), "tteok": (200, 128), "flask": (175, 300),
         "mushroom": (200, 200), "fish": (150, 200), "box": (210, 170), "kimchi": (300, 310), "jar": (180, 190), "tea": (190, 170), "juice": (175, 230), "bread": (200, 170), "strawberry": (228, 320), "tomato": (222, 200),
         "pepper": (214, 180), "cabbage": (230, 170), "larva": (330, 160), "boar": (440, 160), **{k: (232, 160) for k in ("citrus", "pear", "peach", "persimmon", "plum")},
         "grape": (216, 190), "melon": (240, 270), "watermelon": (240, 240), "ginseng": (220, 270), "potato": (290, 268), "trap": (200, 190), "meter": (178, 150),
         "tunnel": (330, 130), "snowtunnel": (300, 90), "cream": (150, 230), "pills": (180, 160), "sack": (170, 170), "machine": (180, 160), "dna": (220, 130), "petri": (334, 98), "sprayer": (300, 200), "truck": (330, 150), "flower": (200, 130), "meat": (130, 150), "sausage": (208, 122), "turbine": (180, 150)}


def focus(kind, x, y, height):
    """Stage point of the subject's focus when it stands at (x, y) at the given height (as subject() places it)."""
    _, anchor, nat, _ = SUBJECT_FN[kind]("_", ("#000000",) * 3)
    s = height / nat
    fx, fy = FOCUS[kind]
    return x + (fx - anchor[0]) * s, y + (fy - anchor[1]) * s


# drawn width of each animal in its local units: long bodies are limited by width, not height (see fit_height)
WIDTH = {"cow": 690, "dairy": 690, "pig": 510, "chicken": 410, "duck": 380, "goat": 460, "horse": 590, "dog": 410, "cat": 410, "bee": 430, "silkworm": 512, "tree": 340, "fruit": 370, "drone": 480, "tractor": 510, "kimchi": 420, "jar": 420, "tea": 390, "juice": 280, "bread": 420, "strawberry": 400, "tomato": 310, "pepper": 310, "cabbage": 420,
         "larva": 512, "boar": 510, "citrus": 370, "pear": 370, "peach": 370, "persimmon": 370, "plum": 370, "grape": 400, "melon": 424, "watermelon": 424, "ginseng": 408, "potato": 408, "trap": 400, "meter": 396,
         "tunnel": 580, "snowtunnel": 600, "cream": 410, "pills": 400, "sack": 410, "machine": 530, "dna": 340, "petri": 430, "sprayer": 390, "truck": 560, "flower": 350, "meat": 430, "sausage": 430, "turbine": 330}


def fit_height(kind, want, room):
    """The height to draw the subject at: want, or less when it would be wider than room."""
    if kind not in WIDTH:
        return want
    return min(want, room * SUBJECT_FN[kind]("_", ("#000000",) * 3)[2] / WIDTH[kind])


SUBJECT_FN = {"cow": _cow, "dairy": _dairy, "pig": _pig, "chicken": _chicken, "duck": _duck, "goat": _goat, "horse": _horse, "dog": _dog, "cat": _cat,
              "bee": _bee, "silkworm": _silkworm, "rice": _rice, "wheat": _wheat, "plant": _plant, "tree": _grown_tree, "fruit": _fruit("fruit"), "drone": _drone, "tractor": _tractor, "mushroom": _mushroom, "fish": _fish, "beer": _beer, "box": _box,
              "bowl": _bowl, "tteok": _tteok, "flask": _flask, "kimchi": _kimchi, "jar": _jar, "tea": _tea, "juice": _juice, "bread": _bread,
              "strawberry": _strawberry, "tomato": _tomato, "pepper": _pepper, "cabbage": _cabbage,
              **{k: _fruit(k) for k in ("citrus", "pear", "peach", "persimmon", "plum")}, "grape": _grape, "melon": _melon, "watermelon": _watermelon, "ginseng": _ginseng, "potato": _root, "trap": _trap, "meter": _meter, "larva": _larva, "boar": _boar,
              "tunnel": _tunnel_house(False), "snowtunnel": _tunnel_house(True), "cream": _cream, "pills": _pills, "sack": _sack,
              "machine": _machine, "dna": _dna, "petri": _petri, "sprayer": _sprayer, "truck": _truck, "flower": _flower, "meat": _meat, "sausage": _sausage, "turbine": _turbine}


def subject(kind, p, pal, x, y, height):
    """(svg placed at stage (x, y) at about the given height, rig(t0, d) -> js lines, the stage scale origin "x y").
    The placed group is #p-sub, for entrances."""
    svg, anchor, nat, rig = SUBJECT_FN[kind](p, pal)
    s = height / nat
    return place(svg, anchor, x, y, s, f"{p}-sub"), (lambda t0, d: [j for j in rig(t0, d) if j]), f"{x} {y}"


def blinks(sel, origin, t0, d, every=2.3):
    out, t = [], t0 + 0.9
    while t < t0 + d - 0.3:
        out.append(f'    tl.to("{sel}", {{ scaleY: 0.1, svgOrigin: "{origin}", duration: 0.08, yoyo: true, repeat: 1 }}, {t:.2f});')
        t += every
    return out


# ------------------------------------------------------------------------------------------------------------- people
def person(kind, p, pal, x, y, height=520, look=0):
    """A front-facing character standing at stage (x, y). Parts: #p-pp (whole, for hops), #p-up (breathing),
    #p-arm (front arm, pivot at the shoulder), #p-head, #p-eyes. Returns (svg, actions)."""
    a1, a2, a3 = pal
    skin, shade, hair, pants, pdark = "#f7cba6", "#e8ab82", "#3b2a22", "#44527a", "#364264"
    farmer = kind == "farmer"
    sleeve, fold = ("#e2725b", "#c95b46") if farmer else ("#fdfdfa", "#dfe5e9")
    if farmer:  # a work shirt, dungarees, a towel at the neck
        torso = (f'<path d="M58 226 C 64 204, 88 196, 110 196 C 132 196, 156 204, 162 226 L166 392 H54 Z" fill="{sleeve}"/>'
                 '<path d="M72 268 H148 L152 330 L170 400 H50 L68 330 Z" fill="#4a6fa5"/><path d="M132 268 H148 L152 330 L170 400 H140 Z" fill="#3f6092"/>'
                 '<path d="M76 272 L74 204 M144 272 L146 204" stroke="#4a6fa5" stroke-width="13"/><circle cx="77" cy="276" r="6" fill="#f0d27e"/><circle cx="143" cy="276" r="6" fill="#f0d27e"/>'
                 '<path d="M92 292 H128 V312 C 128 322, 120 326, 110 326 C 100 326, 92 322, 92 312 Z" fill="#3b5a8a"/><path d="M50 398 H170" stroke="#3b5a8a" stroke-width="6"/>'
                 '<path d="M80 200 C 92 220, 128 220, 140 200 L146 212 C 130 236, 90 236, 74 212 Z" fill="#fffaf0"/><path d="M96 224 L88 262 L104 262 L108 228 Z" fill="#fffaf0"/><path d="M90 254 H104" stroke="#8fc0dc" stroke-width="5"/>')
    else:  # an open lab coat over a coloured top, a badge on its strap
        torso = (f'<path d="M74 200 H146 V400 H74 Z" fill="{a2}"/><path d="M96 196 L110 218 L124 196 Z" fill="{shade}"/><path d="M74 330 H146 V400 H74 Z" fill="{pants}"/>'
                 f'<path d="M58 226 C 62 206, 80 198, 94 196 L103 300 L98 424 H58 C 50 424, 45 418, 46 410 Z" fill="{sleeve}"/><path d="M162 226 C 158 206, 140 198, 126 196 L117 300 L122 424 H162 C 170 424, 175 418, 174 410 Z" fill="{sleeve}"/>'
                 f'<path d="M148 208 C 156 212, 160 218, 162 226 L174 410 C 175 418, 170 424, 162 424 H146 Z" fill="{fold}" opacity="0.7"/>'
                 f'<path d="M94 196 L82 232 L96 240 L103 300 M126 196 L138 232 L124 240 L117 300" fill="none" stroke="{fold}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<path d="M60 348 H88 M132 348 H160" stroke="{fold}" stroke-width="5" stroke-linecap="round"/><path d="M134 270 H156 V292 C 156 298, 134 298, 134 292 Z" fill="{fold}"/>'
                 f'<rect x="139" y="256" width="6" height="22" rx="3" fill="{a1}"/><rect x="148" y="260" width="5" height="18" rx="2.5" fill="#56707e"/>'
                 f'<path d="M98 204 L110 268 L122 204" fill="none" stroke="#56707e" stroke-width="3.5"/><rect x="96" y="266" width="28" height="36" rx="5" fill="#fff" stroke="#c7d2d9" stroke-width="2.5"/><circle cx="110" cy="279" r="6" fill="{a1}"/><path d="M102 293 H118" stroke="#9fb0ba" stroke-width="3.5"/>')
    # hair: look 0 short, look 1 a bob (drawn in two parts, behind the head and over the brow)
    behind = (f'<path d="M50 128 C 46 70, 174 70, 170 128 C 172 160, 176 186, 164 200 C 150 210, 70 210, 56 200 C 44 186, 48 160, 50 128 Z" fill="{hair}"/>' if look else "")
    if farmer:
        front = ('' if look else f'<path d="M57 122 C 57 104, 66 98, 74 102 L70 140 C 62 138, 57 132, 57 122 Z M163 122 C 163 104, 154 98, 146 102 L150 140 C 158 138, 163 132, 163 122 Z" fill="{hair}"/>')
        front += ('<path d="M60 104 C 84 116, 136 116, 160 104 L158 112 C 136 124, 84 124, 62 112 Z" fill="#a8744c" opacity="0.35"/>'
                  '<path d="M8 100 C 20 76, 60 78, 110 78 C 160 78, 200 76, 212 100 C 190 114, 150 110, 110 110 C 70 110, 30 114, 8 100 Z" fill="#e3bd62"/>'
                  '<path d="M60 90 C 60 34, 160 34, 160 90 C 140 98, 80 98, 60 90 Z" fill="#f0d27e"/><path d="M60 80 C 84 90, 136 90, 160 80 V92 C 136 102, 84 102, 60 92 Z" fill="' + a2 + '"/>'
                  '<path d="M84 52 C 92 46, 104 44, 112 44 M30 96 C 44 88, 56 86, 58 86" stroke="#fbe7ae" stroke-width="6" stroke-linecap="round" fill="none"/>')
    elif look:
        front = (f'<path d="M54 136 C 48 76, 92 64, 116 68 C 152 66, 174 90, 166 138 C 158 118, 146 106, 124 98 C 104 112, 72 112, 62 122 C 58 126, 56 130, 54 136 Z" fill="{hair}"/>'
                 '<path d="M78 86 C 92 76, 116 74, 132 80" stroke="#6b4c3c" stroke-width="7" stroke-linecap="round" fill="none"/>')
    else:
        front = (f'<path d="M55 134 C 44 74, 84 54, 112 62 C 136 50, 178 76, 165 134 C 160 116, 152 106, 140 100 C 122 108, 92 104, 78 98 C 66 106, 60 118, 55 134 Z" fill="{hair}"/>'
                 '<path d="M80 82 C 92 72, 108 70, 122 74" stroke="#6b4c3c" stroke-width="7" stroke-linecap="round" fill="none"/>')
    glasses = ('' if farmer or look else '<g fill="#ffffff" fill-opacity="0.25" stroke="#3a3f47" stroke-width="4"><rect x="74" y="124" width="33" height="29" rx="12"/><rect x="113" y="124" width="33" height="29" rx="12"/></g><path d="M107 136 H113" stroke="#3a3f47" stroke-width="4"/>')

    def arm(xx, gid, extra=""):  # tapered sleeve, cuff, a hand with a thumb; the pointing finger shows only when point() asks
        c = xx + 14
        return (f'<g id="{gid}">{extra}<path d="M{c - 17} 228 C {c - 17} 204, {c + 17} 204, {c + 17} 228 L{c + 13} 346 C {c + 13} 354, {c - 13} 354, {c - 13} 346 Z" fill="{sleeve}" stroke="{fold}" stroke-width="2.5"/>'
                f'<path d="M{c - 12} 336 H{c + 12}" stroke="{fold}" stroke-width="5"/><g id="{gid}-fin" opacity="0"><rect x="{c - 1}" y="368" width="11" height="34" rx="5.5" fill="{skin}"/></g>'
                f'<path d="M{c - 11} 352 H{c + 11} C {c + 16} 366, {c + 14} 386, {c} 386 C {c - 14} 386, {c - 16} 366, {c - 11} 352 Z" fill="{skin}"/>'
                f'<path d="M{c - 9} 360 C {c - 20} 364, {c - 20} 376, {c - 13} 380" stroke="{skin}" stroke-width="9" stroke-linecap="round" fill="none"/></g>')
    clip = ('' if farmer else '<g transform="rotate(7 40 360)"><rect x="6" y="318" width="62" height="84" rx="7" fill="#b98557"/><rect x="12" y="328" width="50" height="68" rx="3" fill="#fff"/>'
            f'<path d="M20 344 H54 M20 358 H48 M20 372 H52" stroke="#c7d2d9" stroke-width="5" stroke-linecap="round"/><rect x="24" y="312" width="26" height="13" rx="5" fill="{a1}"/></g>')
    shoe = lambda c, q: (f'<path d="M{c - 17} 496 H{c + 17} L{c + 18} 520 H{c - 18 - 12 * q} C {c - 20 - 14 * q} 506, {c - 14} 502, {c - 17} 496 Z" fill="{"#5a7a4c" if farmer else "#3a2a22"}"/>'
                         f'<path d="M{c - 20 - 12 * q} 519 H{c + 19}" stroke="{"#46603b" if farmer else "#d9cfc4"}" stroke-width="6" stroke-linecap="round"/>')
    boots = '<rect x="70" y="446" width="36" height="58" rx="8" fill="#5a7a4c"/><rect x="114" y="446" width="36" height="58" rx="8" fill="#5a7a4c"/>' if farmer else ""
    leg = "#4a6fa5" if farmer else pants
    inner = (f'<ellipse cx="110" cy="522" rx="88" ry="11" fill="#000" opacity="0.13"/><g id="{p}-pp">'
             f'<path d="M66 384 H154 L150 500 H117 L111 420 L104 500 H70 Z" fill="{leg}"/><path d="M118 400 L124 500 H150 L154 396 Z" fill="{"#3f6092" if farmer else pdark}" opacity="0.6"/>'
             f'{boots}{shoe(88, 0.6)}{shoe(132, -0.2)}'
             f'<g id="{p}-up">{arm(38, p + "-armb", clip)}{torso}'
             f'<g id="{p}-head">{behind}<path d="M97 170 H123 V200 C 118 210, 102 210, 97 200 Z" fill="{shade}"/>'
             f'<circle cx="57" cy="138" r="11" fill="{skin}"/><circle cx="163" cy="138" r="11" fill="{skin}"/><circle cx="57" cy="138" r="5" fill="{shade}"/><circle cx="163" cy="138" r="5" fill="{shade}"/>'
             f'<path d="M57 126 C 57 86, 82 76, 110 76 C 138 76, 163 86, 163 126 C 163 164, 140 187, 110 187 C 80 187, 57 164, 57 126 Z" fill="{skin}"/>'
             f'<g id="{p}-eyes"><ellipse cx="91" cy="138" rx="6.5" ry="8.5" fill="#2b1d16"/><ellipse cx="129" cy="138" rx="6.5" ry="8.5" fill="#2b1d16"/><circle cx="93" cy="135" r="2.4" fill="#fff"/><circle cx="131" cy="135" r="2.4" fill="#fff"/></g>'
             '<path d="M82 120 Q91 114 99 119 M121 119 Q129 114 138 120" stroke="#3b2a22" stroke-width="4.5" stroke-linecap="round" fill="none"/>'
             f'<path d="M108 146 Q113 152 107 154" stroke="{shade}" stroke-width="4" stroke-linecap="round" fill="none"/>'
             '<ellipse cx="78" cy="157" rx="10" ry="7" fill="#f29a8a" opacity="0.5"/><ellipse cx="142" cy="157" rx="10" ry="7" fill="#f29a8a" opacity="0.5"/>'
             '<path d="M97 163 Q110 180 123 163 Q110 167 97 163 Z" fill="#a8473a" stroke="#a8473a" stroke-width="3" stroke-linejoin="round"/>'
             f'{glasses}{front}</g>{arm(154, p + "-arm")}</g></g>')
    s = height / 530
    svg = place(inner, (110, 524), x, y, s, f"{p}-per")
    o = f"{x} {y}"
    sh = "168 226"

    class Act:
        origin = o
        scale = s

        @staticmethod
        def idle(t0, d):
            return [j for j in [loop(f"#{p}-up", "y: -4", "", 1.2, t0, d), loop(f"#{p}-head", "rotation: 3", "110 196", 1.5, t0 + 0.4, d - 0.4)]
                    + blinks(f"#{p}-eyes", "110 138", t0 + 0.4, d, 2.7) if j]

        @staticmethod
        def wave(t0, n=3):
            return [f'    tl.to("#{p}-arm", {{ rotation: -150, svgOrigin: "{sh}", duration: 0.45, ease: "back.out(1.6)" }}, {t0:.2f});',
                    f'    tl.to("#{p}-arm", {{ rotation: -122, svgOrigin: "{sh}", duration: 0.22, ease: "sine.inOut", yoyo: true, repeat: {2 * n - 1} }}, {t0 + 0.45:.2f});',
                    f'    tl.to("#{p}-arm", {{ rotation: 0, svgOrigin: "{sh}", duration: 0.5, ease: "power2.inOut" }}, {t0 + 0.45 + 0.44 * n + 0.05:.2f});']

        @staticmethod
        def point(t0, angle=-82):
            return [f'    tl.to("#{p}-arm", {{ rotation: {angle}, svgOrigin: "{sh}", duration: 0.5, ease: "back.out(1.4)" }}, {t0:.2f});',
                    f'    tl.to("#{p}-arm-fin", {{ opacity: 1, duration: 0.15 }}, {t0 + 0.1:.2f});']

        @staticmethod
        def hop(t0):
            return [f'    tl.to("#{p}-pp", {{ y: -26, duration: 0.2, ease: "power2.out", yoyo: true, repeat: 1 }}, {t0:.2f});']
    return svg, Act


# -------------------------------------------------------------------------------------------------------------- props
def check(gid, x, y, r=46, color="#3aa66a"):
    return (f'<g id="{gid}" opacity="0"><circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/><circle cx="{x}" cy="{y}" r="{r - 7}" fill="none" stroke="#fff" stroke-width="4" opacity="0.5"/>'
            f'<path d="M{x - r * 0.42:.1f} {y + r * 0.02:.1f} L{x - r * 0.1:.1f} {y + r * 0.34:.1f} L{x + r * 0.46:.1f} {y - r * 0.3:.1f}" stroke="#fff" stroke-width="{r * 0.2:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')


def sparkle(gid, x, y, k=1.0, color="#ffd25a"):
    return (f'<path id="{gid}" opacity="0" d="M{x} {y - 26 * k:.1f} C {x + 4 * k:.1f} {y - 6 * k:.1f}, {x + 6 * k:.1f} {y - 4 * k:.1f}, {x + 26 * k:.1f} {y} '
            f'C {x + 6 * k:.1f} {y + 4 * k:.1f}, {x + 4 * k:.1f} {y + 6 * k:.1f}, {x} {y + 26 * k:.1f} C {x - 4 * k:.1f} {y + 6 * k:.1f}, {x - 6 * k:.1f} {y + 4 * k:.1f}, {x - 26 * k:.1f} {y} '
            f'C {x - 6 * k:.1f} {y - 4 * k:.1f}, {x - 4 * k:.1f} {y - 6 * k:.1f}, {x} {y - 26 * k:.1f} Z" fill="{color}"/>')


def twinkle(gid, x, y, t):
    """A sparkle that pops, turns a little and goes, in 0.8 s."""
    return [f'    tl.fromTo("#{gid}", {{ scale: 0, opacity: 1, rotation: -30, svgOrigin: "{x} {y}" }}, {{ scale: 1, rotation: 0, svgOrigin: "{x} {y}", duration: 0.35, ease: "back.out(2)" }}, {t:.2f});',
            f'    tl.to("#{gid}", {{ scale: 0, opacity: 0, svgOrigin: "{x} {y}", duration: 0.3, ease: "power2.in" }}, {t + 0.5:.2f});']


def pin(gid, x, y, color):
    """A map pin whose tip is at (x, y)."""
    return (f'<g id="{gid}"><ellipse class="psh" cx="{x}" cy="{y + 4}" rx="22" ry="7" fill="#000" opacity="0.15"/>'
            f'<path d="M{x} {y} C {x - 8} {y - 30}, {x - 34} {y - 44}, {x - 34} {y - 72} A 34 34 0 1 1 {x + 34} {y - 72} C {x + 34} {y - 44}, {x + 8} {y - 30}, {x} {y} Z" fill="{color}"/>'
            f'<circle cx="{x}" cy="{y - 72}" r="14" fill="#fff"/></g>')
