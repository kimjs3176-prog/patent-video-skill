"""Isometric drawing for template K: everything is built here from boxes, cylinders and extruded pictograms, no picture files.

The world: x runs to the lower right, y to the lower left, z up, in units of u px. Seen are the top, the left (y+) and the right (x+)
face of a thing, in three tones of one colour. Things further back are drawn first (the caller's order)."""
import math

from build_def import darken, tint
from icons import ICONS

C = math.cos(math.radians(30))
INK = "#1b2433"
GREEN, SOIL, WOOD, STEEL, GLASS = "#63b56b", "#a9805c", "#c99a63", "#b9c5d4", "#bfe3f2"


class Iso:
    def __init__(self, ox, oy, u):
        self.ox, self.oy, self.u = ox, oy, u

    def p(self, x, y, z=0.0):
        return self.ox + (x - y) * C * self.u, self.oy + ((x + y) * 0.5 - z) * self.u

    def pts(self, *ps):
        return " ".join("%.1f,%.1f" % self.p(*q) for q in ps)

    def poly(self, col, *ps, extra=""):
        return f'<polygon points="{self.pts(*ps)}" fill="{col}"{extra} />'

    # ---- solids
    def box(self, x, y, z, a, b, h, col, top=None, edge=True):
        """a along x, b along y, h up."""
        line = f' stroke="{tint(top or col, 0.55)}" stroke-width="2" stroke-linejoin="round"' if edge else ""
        return (self.poly(darken(col, 0.12), (x, y + b, z), (x + a, y + b, z), (x + a, y + b, z + h), (x, y + b, z + h))
                + self.poly(darken(col, 0.27), (x + a, y, z), (x + a, y + b, z), (x + a, y + b, z + h), (x + a, y, z + h))
                + self.poly(top or tint(col, 0.16), (x, y, z + h), (x + a, y, z + h), (x + a, y + b, z + h), (x, y + b, z + h), extra=line))

    def shadow(self, x, y, a, b, k=0.35):
        """The shade a thing throws on the floor, to its right."""
        return self.poly(INK, (x + a, y + b, 0), (x + a + k * a, y + b - k * b * 0.4, 0), (x + a + k * a, y - k * b * 0.2, 0), (x + a, y, 0), extra=' opacity="0.09"')

    def ring(self, x, y, z, r, col, extra=""):
        cx, cy = self.p(x, y, z)
        return f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{r * 1.2247 * self.u:.1f}" ry="{r * 0.7071 * self.u:.1f}" fill="{col}"{extra} />'

    def cyl(self, x, y, z, r, h, col, top=None, gid=""):
        """A round body, lit from the left. gid: a unique name for its shading."""
        cx, cy = self.p(x, y, z)
        rx, ry, hh = r * 1.2247 * self.u, r * 0.7071 * self.u, h * self.u
        shade = (f'<linearGradient id="{gid}"><stop offset="0" stop-color="{darken(col, 0.1)}" /><stop offset="0.35" stop-color="{tint(col, 0.22)}" /><stop offset="1" stop-color="{darken(col, 0.28)}" /></linearGradient>')
        return (f'<defs>{shade}</defs><path d="M{cx - rx:.1f} {cy - hh:.1f}V{cy:.1f}A{rx:.1f} {ry:.1f} 0 0 0 {cx + rx:.1f} {cy:.1f}V{cy - hh:.1f}z" fill="url(#{gid})" />'
                + self.ring(x, y, z + h, r, top or tint(col, 0.3)))

    def ball(self, x, y, z, r, col, gid):
        cx, cy = self.p(x, y, z)
        return (f'<defs><radialGradient id="{gid}" cx="0.36" cy="0.3" r="0.8"><stop offset="0" stop-color="{tint(col, 0.45)}" /><stop offset="0.55" stop-color="{col}" /><stop offset="1" stop-color="{darken(col, 0.28)}" /></radialGradient></defs>'
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * self.u:.1f}" fill="url(#{gid})" />')

    # ---- pictograms with thickness
    def mark(self, name, x, y, z, size, col, side, face="top", deep=10, gid="", sw=2.1):
        """The pictogram lying on a top face ("top"), or standing and looking to the lower left ("left") or right ("right"), deep px thick."""
        fill, line = ICONS.get(name, ICONS["spark"])
        k, cc = size * self.u / 24, C
        ox, oy = self.p(x, y, z)
        if face == "top":
            m, dx, dy = (cc, .5, -cc, .5), 0, -1
            # upright as it is read from below: the icon's own right goes to the lower right, its bottom to the lower left
        elif face == "left":
            m, dx, dy = (cc, .5, 0, 1), -cc, .5
        else:
            m, dx, dy = (cc, -.5, 0, 1), cc, .5
        body = f'<g id="{gid}">' + (f'<path d="{fill}" stroke="none" />' if fill and face != "top" else "") + f'<path d="{line}" fill="none" /></g>'

        def lay(i, tone, w, inside=1):
            return (f'<use href="#{gid}" transform="matrix({m[0] * k:.4f} {m[1] * k:.4f} {m[2] * k:.4f} {m[3] * k:.4f} {ox + dx * i:.1f} {oy + dy * i:.1f}) translate(-12 -12)" '
                    f'fill="{tone}" fill-opacity="{inside}" stroke="{tone}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" />')
        n = max(2, round(deep / 1.6))
        return f"<defs>{body}</defs>" + "".join(lay(deep * i / n, side, sw) for i in range(n)) + lay(deep, col, sw, 0.22)  # its outline in front, its inside in shade: read as a drawing, not as a blot

    # ---- things that stand about; each on a footprint of 2.6 x 2.6 from (x, y)
    def tree(self, x, y, z, i, col=GREEN):
        a, b = x + 1.3, y + 1.3
        return (self.ring(a + .35, b - .1, z, 1.0, INK, ' opacity="0.12"') + self.cyl(a, b, z, .14, .9, WOOD, gid=f"{i}-t")
                + self.ball(a, b, z + 1.75, 1.0, col, f"{i}-a") + self.ball(a + .3, b - .3, z + 2.55, .72, tint(col, .12), f"{i}-b"))

    def crops(self, x, y, z, i, col=GREEN):
        out = self.box(x, y, z, 2.6, 2.6, .3, SOIL)
        for r in range(3):
            for q in range(3):
                out += self.ball(x + .5 + .8 * q, y + .5 + .8 * r, z + .55, .3, tint(col, .1 * ((q + r) % 2)), f"{i}-{r}{q}")
        return out

    def house(self, x, y, z, i, col):
        """A barn: a box under a gable roof whose ridge runs along y."""
        a, b, h, t = 2.4, 2.5, 1.4, 1.0
        roof = darken(col, .05)
        return (self.shadow(x, y, a, b) + self.box(x, y, z, a, b, h, "#f3efe6", edge=False)
                + self.poly(darken("#f3efe6", .12), (x, y + b, z + h), (x + a, y + b, z + h), (x + a / 2, y + b, z + h + t))
                + self.poly(tint(roof, .15), (x - .12, y + b + .15, z + h - .1), (x + a / 2, y + b + .15, z + h + t), (x + a / 2, y - .1, z + h + t), (x - .12, y - .1, z + h - .1))
                + self.poly(darken(roof, .18), (x + a + .12, y + b + .15, z + h - .1), (x + a / 2, y + b + .15, z + h + t), (x + a / 2, y - .1, z + h + t), (x + a + .12, y - .1, z + h - .1))
                + self.poly(darken(col, .3), (x + .8, y + b, z), (x + 1.6, y + b, z), (x + 1.6, y + b, z + .95), (x + .8, y + b, z + .95)))

    def tunnel(self, x, y, z, i, col=GLASS):
        """A greenhouse: hoops along y under clear film, a row of green inside."""
        out, a, b = self.shadow(x, y, 2.4, 2.8) + self.box(x, y, z, 2.4, 2.8, .12, SOIL, edge=False), 2.4, 2.8
        for k in range(4):
            out += self.ball(x + 1.2, y + .4 + .65 * k, z + .5, .34, GREEN, f"{i}-g{k}")
        arc = [(x + a / 2 - a / 2 * math.cos(math.pi * q / 14), z + .1 + 1.55 * math.sin(math.pi * q / 14)) for q in range(15)]
        front = self.pts(*[(p, y + b, h) for p, h in arc])
        out += f'<polygon points="{self.pts(*[(p, y + b, h) for p, h in arc[5:]], *[(p, y, h) for p, h in reversed(arc[5:])])}" fill="{darken(col, .12)}" opacity="0.55" />'
        out += f'<polygon points="{self.pts(*[(p, y + b, h) for p, h in arc[:7]], *[(p, y, h) for p, h in reversed(arc[:7])])}" fill="{tint(col, .4)}" opacity="0.6" />'
        out += f'<polygon points="{front}" fill="{col}" opacity="0.5" />'
        for k in range(4):
            out += f'<polyline points="{self.pts(*[(p, y + b * k / 3, h) for p, h in arc])}" fill="none" stroke="#ffffff" stroke-width="3" opacity="0.9" />'
        return out

    def silo(self, x, y, z, i, col=STEEL):
        a, b = x + 1.3, y + 1.3
        cx, cy = self.p(a, b, z + 3.2)
        rx = 1.0 * 1.2247 * self.u
        bands = "".join(f'<path d="M{cx - rx:.1f} {cy + h * self.u:.1f}A{rx:.1f} {rx * .577:.1f} 0 0 0 {cx + rx:.1f} {cy + h * self.u:.1f}" fill="none" stroke="{darken(col, .2)}" stroke-width="2" />' for h in (.8, 1.6, 2.4))
        return (self.ring(a + .5, b - .2, z, 1.15, INK, ' opacity="0.12"') + self.cyl(a, b, z, 1.0, 3.2, col, gid=f"{i}-s") + bands
                + f'<path d="M{cx - rx:.1f} {cy:.1f}A{rx:.1f} {rx * .577:.1f} 0 0 0 {cx + rx:.1f} {cy:.1f}L{cx:.1f} {cy - rx * .85:.1f}z" fill="{tint(col, .35)}" />')

    def crate(self, x, y, z, i, col):
        """A wooden crate of round things."""
        out = self.shadow(x + .2, y + .2, 2.1, 2.1) + self.box(x + .2, y + .2, z, 2.1, 2.1, .95, WOOD)
        for k in (.32, .64):
            out += f'<polyline points="{self.pts((x + .2, y + 2.3, z + k), (x + 2.3, y + 2.3, z + k), (x + 2.3, y + .2, z + k))}" fill="none" stroke="{darken(WOOD, .4)}" stroke-width="3" opacity="0.6" />'
        for r in range(3):
            for q in range(3):
                out += self.ball(x + .6 + .64 * q, y + .6 + .64 * r, z + 1.1, .36, col, f"{i}-{r}{q}")
        return out

    def machine(self, x, y, z, i, col, h=2.0):
        """A cabinet with a lit panel."""
        a, b = 2.2, 1.9
        out = self.shadow(x, y, a, b) + self.box(x, y, z, a, b, h, "#eef2f7") + (
            self.poly(darken(col, .05), (x, y + b, z), (x + a, y + b, z), (x + a, y + b, z + h * .22), (x, y + b, z + h * .22))
            + self.poly(darken(col, .22), (x + a, y, z), (x + a, y + b, z), (x + a, y + b, z + h * .22), (x + a, y, z + h * .22)))
        out += self.poly(INK, (x + .3, y + b, z + h * .48), (x + 1.4, y + b, z + h * .48), (x + 1.4, y + b, z + h * .86), (x + .3, y + b, z + h * .86))
        out += f'<polyline points="{self.pts((x + .42, y + b, z + h * .58), (x + .7, y + b, z + h * .7), (x + .95, y + b, z + h * .62), (x + 1.28, y + b, z + h * .78))}" fill="none" stroke="{tint(col, .3)}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" />'
        cx, cy = self.p(x + 1.8, y + b, z + h * .75)
        return out + f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{.13 * self.u:.1f}" fill="{col}" />'

    def flask(self, x, y, z, i, col):
        """A conical flask with a little liquid."""
        a, b = x + 1.3, y + 1.3
        cx, cy = self.p(a, b, z)
        r, t, h, u = 1.05 * 1.2247 * self.u, .3 * 1.2247 * self.u, 2.0, self.u
        k = .45
        rl = r + (t - r) * k
        return (self.ring(a + .4, b - .15, z, 1.1, INK, ' opacity="0.12"')
                + f'<path d="M{cx - r:.1f} {cy:.1f}A{r:.1f} {r * .577:.1f} 0 0 0 {cx + r:.1f} {cy:.1f}L{cx + rl:.1f} {cy - h * u * k:.1f}H{cx - rl:.1f}z" fill="{col}" />'
                + f'<ellipse cx="{cx:.1f}" cy="{cy - h * u * k:.1f}" rx="{rl:.1f}" ry="{rl * .577:.1f}" fill="{tint(col, .35)}" />'
                + f'<path d="M{cx - r:.1f} {cy:.1f}A{r:.1f} {r * .577:.1f} 0 0 0 {cx + r:.1f} {cy:.1f}L{cx + t:.1f} {cy - h * u:.1f}V{cy - (h + .7) * u:.1f}H{cx - t:.1f}V{cy - h * u:.1f}z" fill="#ffffff" opacity="0.32" />'
                + f'<path d="M{cx - r * .72:.1f} {cy - .1 * u:.1f}L{cx - t * .7:.1f} {cy - h * u:.1f}" stroke="#ffffff" stroke-width="6" stroke-linecap="round" opacity="0.7" />'
                + f'<ellipse cx="{cx:.1f}" cy="{cy - (h + .7) * u:.1f}" rx="{t * 1.25:.1f}" ry="{t * .72:.1f}" fill="#ffffff" stroke="{darken(STEEL, .1)}" stroke-width="3" />')

    def tubes(self, x, y, z, i, cols):
        """A rack of test tubes."""
        out = self.shadow(x, y + .5, 2.6, 1.2) + self.box(x, y + .5, z, 2.6, 1.2, .55, "#e6ebf2")
        for k in range(4):
            col = cols[k % len(cols)]
            out += self.cyl(x + .4 + .6 * k, y + 1.1, z + .55, .2, .9, col, gid=f"{i}-{k}") + self.cyl(x + .4 + .6 * k, y + 1.1, z + 1.45, .2, .5, "#f7fafd", "#ffffff", gid=f"{i}-w{k}")
        return out

    def jar(self, x, y, z, i, col):
        a, b = x + 1.3, y + 1.3
        return (self.ring(a + .4, b - .15, z, 1.1, INK, ' opacity="0.12"') + self.cyl(a, b, z, .95, 1.7, col, gid=f"{i}-j") + self.cyl(a, b, z + 1.7, .8, .35, WOOD, gid=f"{i}-l")
                + self.poly("#ffffff", *[(a + .95 * math.cos(q) * 1.0, b + .95 * math.sin(q), z + v) for q, v in ((1.2, .5), (.35, .5), (.35, 1.2), (1.2, 1.2))], extra=' opacity="0.9"'))

    def works(self, x, y, z, i, col):
        """A factory with a saw-tooth roof and a stack."""
        out = self.shadow(x, y, 2.6, 2.4) + self.cyl(x + .5, y + .45, z, .28, 3.0, "#e6ebf2", gid=f"{i}-c") + self.box(x, y + .7, z, 2.6, 1.7, 1.3, "#f3f5f8", edge=False)
        for k in range(3):
            s = x + .867 * k
            out += self.poly(darken(col, .1), (s, y + 2.4, z + 1.3), (s + .867, y + 2.4, z + 1.3), (s, y + 2.4, z + 1.95))
            out += self.poly(tint(col, .12), (s, y + 2.4, z + 1.95), (s + .867, y + 2.4, z + 1.3), (s + .867, y + .7, z + 1.3), (s, y + .7, z + 1.95))
        for k in range(3):
            out += self.poly(tint(col, .55), (x + .25 + .8 * k, y + 2.4, z + .4), (x + .75 + .8 * k, y + 2.4, z + .4), (x + .75 + .8 * k, y + 2.4, z + .95), (x + .25 + .8 * k, y + 2.4, z + .95))
        return out


# what stands at the left, the back right, the front, the right and the back left of the platform, by the subject's place (illust.cast)
SETS = {"field": ("tunnel", "tree", "crops", "house", "tree"), "greenhouse": ("tunnel", "silo", "crops", "tree", "tree"), "farm": ("house", "tree", "crops", "silo", "tree"),
        "home": ("jar", "machine", "crate", "tree", "crate"), "factory": ("works", "silo", "crate", "machine", "tree"), "lab": ("flask", "machine", "tubes", "jar", "tree"),
        "sea": ("crate", "machine", "jar", "silo", "tree")}
ALIAS = {"forest": "field", "winter": "greenhouse", "smartfarm": "greenhouse", "kitchen": "home", "brewery": "home", "barn": "farm"}


def set_of(world):
    return SETS.get(ALIAS.get(world, world), SETS["field"])


# the colour of what lies in the crate when the patent is about that fruit or vegetable (illust.cast's subject); else the palette's
CROP = {"grape": "#7b55c7", "strawberry": "#e5484d", "tomato": "#e4572e", "pepper": "#d93a2b", "citrus": "#f59a23", "pear": "#d9b64a", "peach": "#f59b8b",
        "persimmon": "#ee7a22", "plum": "#8e3b6e", "cabbage": "#8cc152", "melon": "#a9c96a", "watermelon": "#3f8f4f", "potato": "#c9a066", "fruit": "#dd4b3e"}


def prop(iso, kind, x, y, z, gid, pal, subject=""):
    if kind in ("tree", "crops", "tunnel", "silo"):
        return getattr(iso, kind)(x, y, z, gid)
    if kind == "tubes":
        return iso.tubes(x, y, z, gid, pal)
    return getattr(iso, kind)(x, y, z, gid, {"crate": CROP.get(subject, pal[0]), "jar": pal[2]}.get(kind, pal[1]))
