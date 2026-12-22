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

import random

WORLDS = ("farm", "field", "greenhouse", "forest", "sea", "home", "smartfarm", "brewery", "factory", "kitchen", "lab")
SUBJECTS = ("cow", "rice", "plant", "mushroom", "fish", "beer", "box", "bowl", "tteok", "flask")
PEOPLE = ("farmer", "researcher")
INDOOR = ("home", "smartfarm", "brewery", "factory", "kitchen", "lab")
GROUND = 780  # stage y where the floor / ground starts
FLOOR = 1210  # the drawings run on below the 1080 px frame: with captions on, the scene is lifted and the ground still fills the foot


# hero icon (content "hero") -> the world, subject and person of the story; content "illust" overrides any of the three
# (the patent's field: livestock, rice and field crops, horticulture, forest products, fisheries, home devices, smart
# farming, brewing, food processing, cooking, bio/lab)
_CAST = [
    (("animal",), ("farm", "cow", "farmer")),
    (("rice", "seed", "tractor", "sun", "water"), ("field", "rice", "farmer")),
    (("sprout", "leaf", "bee"), ("greenhouse", "plant", "farmer")),
    (("mushroom",), ("forest", "mushroom", "farmer")),
    (("fish",), ("sea", "fish", "farmer")),
    (("pot", "home"), ("home", "plant", "researcher")),
    (("sensor", "chip", "fan", "snow", "drop"), ("smartfarm", "plant", "researcher")),
    (("beer", "cup"), ("brewery", "beer", "researcher")),
    (("factory", "box", "gear", "bottle", "coins"), ("factory", "box", "researcher")),
    (("bowl", "cookpot", "fork"), ("kitchen", "bowl", "researcher")),
]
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
    s0, s1, s2 = rnd.choice(SKIES)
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
    still = kind == "kitchen" or kind in props

    def ambient(t0, d):
        js = []
        n = 3 if kind not in INDOOR else 0 if kind == "smartfarm" else 2  # (no window among the racks)
        for i in range(n):
            js.append(f'    tl.fromTo("#{p}-cl{i}", {{ x: 0 }}, {{ x: {60 + 30 * i}, duration: {d:.2f}, ease: "none" }}, {t0:.2f});')
        if kind not in INDOOR:
            js.append(loop(f"#{p}-sun", "scale: 1.12", f"{sun[0]} {sun[1]}", 1.3, t0, d))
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
def _cow(p, pal):
    svg = (f'<ellipse cx="340" cy="398" rx="300" ry="22" fill="#000" opacity="0.12"/>'
           f'<g id="{p}-tail"><path d="M74 100 C 40 120, 32 190, 40 250" fill="none" stroke="#9a5326" stroke-width="10" stroke-linecap="round"/>'
           '<path d="M40 240 C 22 252, 26 290, 40 296 C 56 290, 60 254, 40 240 Z" fill="#6e3615"/></g>'
           '<rect x="128" y="250" width="38" height="132" rx="14" fill="#8a4720"/><rect x="430" y="250" width="38" height="132" rx="14" fill="#8a4720"/>'
           '<rect x="128" y="362" width="38" height="24" rx="6" fill="#3d2214"/><rect x="430" y="362" width="38" height="24" rx="6" fill="#3d2214"/>'
           f'<g id="{p}-body"><path d="M70 120 C 70 74, 118 58, 190 62 L 300 58 C 360 54, 420 52, 470 72 C 520 92, 540 130, 536 180 L 532 238 C 530 280, 500 300, 456 302 L 160 304 C 108 304, 76 280, 72 236 Z" fill="#b5652e"/>'
           '<path d="M100 270 C 160 300, 420 300, 520 262 L 516 268 C 500 296, 470 304, 440 304 L 160 304 C 130 304, 108 292, 100 270 Z" fill="#9a5326"/>'
           '<path d="M150 90 C 230 70, 360 70, 450 86" fill="none" stroke="#c97a40" stroke-width="16" stroke-linecap="round" opacity=".7"/></g>'
           '<rect x="168" y="262" width="42" height="132" rx="14" fill="#a85b28"/><rect x="470" y="262" width="42" height="132" rx="14" fill="#a85b28"/>'
           '<rect x="168" y="374" width="42" height="24" rx="6" fill="#3d2214"/><rect x="470" y="374" width="42" height="24" rx="6" fill="#3d2214"/>'
           f'<g id="{p}-chead"><path d="M520 96 C 540 70, 600 64, 640 82 C 668 96, 676 130, 680 168 L 690 222 C 694 250, 676 268, 648 268 L 612 268 C 584 268, 566 252, 560 228 L 540 160 Z" fill="#b5652e"/>'
           '<path d="M528 92 C 520 74, 512 66, 498 64 C 512 58, 534 64, 544 84 Z" fill="#efe0c0"/><path d="M640 80 C 652 60, 664 54, 680 54 C 668 62, 660 72, 656 88 Z" fill="#efe0c0"/>'
           '<path d="M528 110 C 496 96, 470 110, 470 124 C 488 136, 516 134, 540 124 Z" fill="#9a5326"/><path d="M520 114 C 500 108, 484 114, 482 122 C 496 128, 512 126, 526 122 Z" fill="#e7a68a"/>'
           '<ellipse cx="640" cy="232" rx="50" ry="40" fill="#e3b394"/><ellipse cx="626" cy="236" rx="7" ry="10" fill="#6e3a24"/><ellipse cx="660" cy="236" rx="7" ry="10" fill="#6e3a24"/>'
           f'<g id="{p}-eye"><ellipse cx="616" cy="148" rx="10" ry="12" fill="#2b170c"/><circle cx="619" cy="144" r="3.5" fill="#fff"/></g></g>')

    def rig(t0, d):
        return [loop(f"#{p}-tail", "rotation: 14", "74 100", 0.55, t0, d), loop(f"#{p}-chead", "rotation: 5", "545 130", 0.9, t0 + 0.3, d - 0.3),
                loop(f"#{p}-body", "scaleY: 0.985", "300 304", 0.7, t0, d)] + blinks(f"#{p}-eye", "616 148", t0, d)
    return svg, (340, 398), 400, rig


def _rice(p, pal):
    svg = '<ellipse cx="160" cy="392" rx="170" ry="26" fill="#7fb7c9"/><ellipse cx="160" cy="386" rx="130" ry="12" fill="#a9d6e2"/>'
    xs = (60, 110, 160, 210, 260)
    for i, x in enumerate(xs):
        top = 150 + (i % 2) * 24
        gr = ""
        for k in range(7):
            t = k / 6
            gx = (1 - t) ** 2 * (x + 10) + 2 * (1 - t) * t * (x + 46) + t * t * (x + 56)
            gy = (1 - t) ** 2 * top + 2 * (1 - t) * t * (top - 10) + t * t * (top + 64)
            gr += f'<ellipse cx="{gx:.1f}" cy="{gy:.1f}" rx="7" ry="11" fill="{"#e9c357" if k % 2 else "#f2d272"}" transform="rotate({20 + 60 * t:.0f} {gx:.1f} {gy:.1f})"/>'
        svg += (f'<g id="{p}-s{i}"><path d="M{x} 384 C {x} 300, {x + 6} 220, {x + 10} {top}" stroke="#7fae4c" stroke-width="8" fill="none" stroke-linecap="round"/>'
                f'<path d="M{x} 364 C {x - 40} 304, {x - 60} 254, {x - 70} 204 C {x - 40} 254, {x - 14} 304, {x + 4} 354 Z" fill="#8cbf55"/>'
                f'<path d="M{x} 334 C {x + 40} 274, {x + 60} 234, {x + 72} 194 C {x + 46} 244, {x + 20} 294, {x + 2} 329 Z" fill="#9fcb62"/>'
                f'<path d="M{x + 10} {top} Q {x + 46} {top - 10} {x + 56} {top + 64}" stroke="#c9a53a" stroke-width="4" fill="none"/>{gr}</g>')

    def rig(t0, d):
        return [loop(f"#{p}-s{i}", f"rotation: {4 if i % 2 else -4}", f"{x} 384", 0.9 + 0.13 * i, t0 + 0.1 * i, d - 0.1 * i) for i, x in enumerate(xs)]
    return svg, (160, 410), 400, rig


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


# the point a callout should touch, in each subject's local units (the glass, not the bottle; the cow's head)
FOCUS = {"cow": (600, 150), "rice": (160, 190), "plant": (150, 130), "beer": (115, 250), "bowl": (180, 130), "tteok": (200, 128), "flask": (175, 300),
         "mushroom": (200, 200), "fish": (150, 200), "box": (210, 170)}


def focus(kind, x, y, height):
    """Stage point of the subject's focus when it stands at (x, y) at the given height (as subject() places it)."""
    _, anchor, nat, _ = SUBJECT_FN[kind]("_", ("#000000",) * 3)
    s = height / nat
    fx, fy = FOCUS[kind]
    return x + (fx - anchor[0]) * s, y + (fy - anchor[1]) * s


SUBJECT_FN = {"cow": _cow, "rice": _rice, "plant": _plant, "mushroom": _mushroom, "fish": _fish, "beer": _beer, "box": _box,
              "bowl": _bowl, "tteok": _tteok, "flask": _flask}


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
