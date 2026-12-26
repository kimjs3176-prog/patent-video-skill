"""What a template's details look like for one patent: the shapes of its things, the side they stand on, the order of its middle scenes,
and whether its drawings are shown as a blueprint. Chosen by the patent's content where the content says something, else by a number
made from the application number, so two patents rarely look alike and the same patent is built the same every time.

A new version of the same patent looks different: `produce.py --look new` gives it the next number (data/looks/), `--look 0` the
first one again. content "look": {"seed": 3, "k-base": "round"} fixes one patent by hand; AXES lists the names and what they can be.
"""
import hashlib
import os

AXES = {
    # every template of the list below
    "figures": ("plain", "blueprint"),  # the drawings' scene: the template's own, or white lines on a blue sheet (line drawings only)
    "flow": ("figures-last", "figures-first", "points-first"),  # where the drawings stand among results and strengths
    "underline": ("line", "marker", "none"),  # the key words of a title: a line drawn under them, a highlighter over them, plain
    "pen": ("marker", "line"),  # how the claim's phrases are marked (quote)
    "cut": ("stay", "fall"),  # a step this patent does without (versus): it fades to a ghost where it stands, or sinks out of the row
    # K isometric
    "k-ground": ("rhombs", "dots", "stripes", "plus"),
    "k-base": ("slab", "round", "step", "tiles"),
    "k-place": ("sides", "corner"), "k-flip": ("no", "yes"),
    "k-facts": ("layers", "discs", "blocks", "stairs"),
    "k-column": ("block", "drum", "slices"),
    "k-tile": ("slab", "disc", "cube"),
    "k-isle": ("square", "round"), "k-uses": ("things", "cubes"),
    # J illustrated
    "j-side": ("right", "left"), "j-steps": ("posts", "rope", "wave"), "j-board": ("right", "left"),
    "j-figures": ("pins", "rope", "frames"), "j-points": ("around", "beside"), "j-uses": ("pins", "steps"),
    # A
    "s-stage": ("black", "tint", "grid", "stars", "beams"),
    # signature: the show room, the shape of the result columns, the side the hero stands on
    "s-room": ("slats", "arches", "horizon", "halo"), "s-column": ("prism", "segments", "glass"), "s-side": ("right", "left"),
}
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def look_file(appno):
    """data/looks/<application number>: the number of the patent's look, when it has been given another one."""
    return os.path.join(_ROOT, "data", "looks", str(appno))


def _kept(appno):
    try:
        with open(look_file(appno), encoding="utf-8") as fh:
            return int(fh.read())
    except (OSError, ValueError):
        return 0


def own(c):
    return c["look"] if isinstance(c.get("look"), dict) else {}


def number(c):
    """Which version of this patent's video it is: 0 the first."""
    n = own(c).get("seed", _kept(c.get("appno")))
    return n if isinstance(n, int) and not isinstance(n, bool) else 0


def renew(appno, n=None):
    """Give the patent its next look (or look n) and keep it (look_file); returns the number."""
    n = _kept(appno) + 1 if n is None else n
    path = look_file(appno)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(str(n))
    return n


def pick(c, axis, options=None):
    """One of the axis' options for this patent. The next version (number + 1) always gets another one."""
    options = tuple(options or AXES[axis])
    if own(c).get(axis) in options:
        return own(c)[axis]
    h = int(hashlib.sha1(f'{c.get("appno", "")}:{axis}'.encode()).hexdigest()[:8], 16)
    return options[(h + number(c)) % len(options)]


def problems(c):
    """(errors, warnings) of "look"."""
    lk = c.get("look")
    if lk is None:
        return [], []
    if not isinstance(lk, dict):
        return ['look: {"seed": 1, "k-base": "round"} 같은 객체여야 함'], []
    errs = []
    for k, v in lk.items():
        if k == "seed":
            if not isinstance(v, int) or isinstance(v, bool) or v < 0:
                errs.append(f"look.seed: 0 이상의 정수여야 함({v!r})")
        elif k not in AXES:
            errs.append(f"look.{k}: 없는 항목 ({', '.join(AXES)})")
        elif v not in AXES[k]:
            errs.append(f"look.{k} 잘못됨: {v!r} - {'|'.join(AXES[k])}")
    return errs, []


def reorder(slots, how):
    """The slots with the drawings' scene (…-figures, -quote, -versus or -explain) and the strengths (…-points) moved; every scene keeps its length
    and the overlap with the one before it."""
    at = {f.split("-")[-1]: i for i, (_, f, _, _) in enumerate(slots)}
    fig = next((at[k] for k in ("figures", "quote", "versus", "explain") if k in at), None)
    if how == "figures-last" or fig is None or "proof" not in at:
        return slots
    order = list(range(len(slots)))
    if how == "figures-first":
        order.insert(order.index(at["proof"]), order.pop(order.index(fig)))
    elif "points" in at:
        order.insert(order.index(fig), order.pop(order.index(at["points"])))
    over = round(slots[0][2] + slots[0][3] - slots[1][2], 2)
    out, t = [], slots[0][2]
    for i in order:
        sid, f, _, du = slots[i]
        out.append((sid, f, round(t, 2), du))
        t += du - over
    return out


def underline(c, sel, t, col, last=0.8):
    """(css, js) that draw a line under (or a highlighter over) the key words of a title."""
    how = pick(c, "underline")
    if how == "none":
        return "", ""
    band, at = ("11%", "96%") if how == "line" else ("40%", "84%")
    css = f"\n    {sel} {{ background: linear-gradient({col}, {col}) no-repeat 0 {at} / 0% {band}; }}"
    return css, f'    tl.fromTo("{sel}", {{ backgroundSize: "0% {band}" }}, {{ backgroundSize: "100% {band}", duration: {last}, ease: "power2.inOut" }}, {t:.2f});'


def stage(c, pal, html, room=False):
    """A's black stage (its plain and its signature scenes) with this patent's backdrop, and a line drawn under each scene's title. room: the scene has
    the signature's show room behind it (showstage.py), only the line is drawn."""
    import re
    from build import rgba
    from build_def import darken
    how, b = "black" if room else pick(c, "s-stage"), pal[1]
    dots = "background-image: radial-gradient(circle, rgba(255, 255, 255, 0.075) 1.5px, rgba(255, 255, 255, 0) 2.2px); background-size: 48px 48px; background-position: 24px 12px;"
    deep = f"background: linear-gradient(150deg, {darken(b, 0.8)} 0%, #050507 62%);"
    if how == "tint":
        html = html.replace("background: #000;", deep, 1)
    elif how == "grid":
        ln = rgba("#ffffff", 0.1)
        html = html.replace(dots, f"background-image: linear-gradient({ln} 1px, transparent 1px), linear-gradient(90deg, {ln} 1px, transparent 1px); background-size: 96px 96px; background-position: 0 -12px;", 1)
    elif how == "stars":
        spots = ((120, 90, .85), (310, 240, .4), (505, 60, .55), (640, 330, .8), (820, 170, .4), (60, 380, .5), (430, 420, .6))
        html = html.replace(dots, "background-image: " + ", ".join(f"radial-gradient(circle at {x}px {y}px, rgba(255, 255, 255, {o}) 1.6px, rgba(255, 255, 255, 0) 2.6px)" for x, y, o in spots) + "; background-size: 900px 480px;", 1)
    elif how == "beams":
        html = html.replace(dots, f"background-image: repeating-linear-gradient(115deg, {rgba(b, 0.0)} 0px, {rgba(b, 0.0)} 180px, {rgba(b, 0.2)} 260px, {rgba(b, 0.0)} 340px); background-size: 100% 100%;", 1)
    pen = pick(c, "underline")
    m = re.search(r'<div id="(\w+)-title"><span class="tm">', html)
    if m and pen != "none":
        sid = m[1]
        look = "height: 6px" if pen == "line" else "height: 0.42em; opacity: 0.38"
        html = html.replace(m[0], f'<div id="{sid}-title"><i id="{sid}-ul" style="position: absolute; left: 0; bottom: 0.1em; width: 100%; {look}; border-radius: 3px; background: linear-gradient(90deg, {pal[0]}, {pal[1]}); transform-origin: 0% 50%"></i><span class="tm" style="position: relative">', 1)
        html = html.replace(f'    tl.fromTo("#{sid}-title .tm"', f'    tl.fromTo("#{sid}-ul", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.8, ease: "power2.inOut" }}, 1.0);\n    tl.fromTo("#{sid}-title .tm"', 1)
    return html
