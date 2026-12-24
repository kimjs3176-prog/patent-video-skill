"""Isometric drawing for template K: everything is built here from boxes, cylinders and extruded pictograms, no picture files.

The world: x runs to the lower right, y to the lower left, z up, in units of u px. Seen are the top, the left (y+) and the right (x+)
face of a thing, in three tones of one colour. Things further back are drawn first (the caller's order)."""
import math
import re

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
                + f'<path d="M{cx - r:.1f} {cy:.1f}A{r:.1f} {r * .577:.1f} 0 0 0 {cx + r:.1f} {cy:.1f}L{cx + t:.1f} {cy - h * u:.1f}V{cy - (h + .7) * u:.1f}H{cx - t:.1f}V{cy - h * u:.1f}z" fill="#dcecf7" fill-opacity="0.5" stroke="{darken(STEEL, .12)}" stroke-width="{.055 * u:.1f}" stroke-linejoin="round" />'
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

    # ---- more things (same footprint), so a patent's world shows what the patent is about
    def disc_y(self, x, z, y0, y1, r, col, gid=""):
        """A round body lying along y: its end looks to the lower left."""
        ring = [(x + r * math.cos(2 * math.pi * q / 28), z + r * math.sin(2 * math.pi * q / 28)) for q in range(28)]
        out = ""
        for q in range(28):  # the mantle, strip by strip, light from above
            (xa, za), (xb, zb) = ring[q], ring[(q + 1) % 28]
            nx, nz = math.cos(2 * math.pi * (q + .5) / 28), math.sin(2 * math.pi * (q + .5) / 28)
            if nx + nz > -.05:
                k = max(0, .30 * nx - .22 * nz + .06)
                tone = darken(col, k) if nz < .75 else tint(col, .12)
                out += self.poly(tone, (xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za), extra=f' stroke="{tone}" stroke-width="1"')
        return out + f'<polygon points="{self.pts(*[(a, y1, b) for a, b in ring])}" fill="{tint(col, .18)}" />'

    def blade(self, x, y, z, h, lean, col, w=5):
        a, b, m = self.p(x, y, z), self.p(x, y, z + h), lean * self.u
        return f'<path d="M{a[0]:.1f} {a[1]:.1f}Q{a[0]:.1f} {(a[1] + b[1]) / 2:.1f} {b[0] + m:.1f} {b[1]:.1f}" fill="none" stroke="{col}" stroke-width="{w * self.u / 46:.1f}" stroke-linecap="round" />'

    def paddy(self, x, y, z, i, col=GREEN, top="#a7d8ea"):
        """A flooded field with rows of ripe rice; another top: a dry one with barley or millet."""
        out = self.box(x, y, z, 2.6, 2.6, .28, SOIL, top)
        for r in range(4):
            for q in range(4):
                gx, gy = x + .4 + .6 * q, y + .4 + .6 * r
                for lean, tone in ((-.18, darken(GREEN, .08)), (0, GREEN), (.2, "#d9b13f")):
                    out += self.blade(gx, gy, z + .28, .78, lean, tone)
                e = self.p(gx, gy, z + 1.0)
                out += f'<circle cx="{e[0] + .22 * self.u:.1f}" cy="{e[1]:.1f}" r="{.085 * self.u:.1f}" fill="#e2bd4e" />'
        return out

    def grainfield(self, x, y, z, i, col=GREEN):
        return self.paddy(x, y, z, i, col, tint(SOIL, .18))

    def planter(self, x, y, z, i, col=GREEN):
        """A raised tray full of sprouts."""
        out = self.shadow(x, y, 2.6, 2.6) + self.box(x, y, z, 2.6, 2.6, .75, "#f1f4f8") + self.poly(SOIL, (x + .15, y + .15, z + .75), (x + 2.45, y + .15, z + .75), (x + 2.45, y + 2.45, z + .75), (x + .15, y + 2.45, z + .75))
        for r in range(5):
            for q in range(5):
                gx, gy = x + .35 + .47 * q, y + .35 + .47 * r
                out += self.blade(gx, gy, z + .75, .75, -.13, darken(GREEN, .12)) + self.blade(gx, gy, z + .75, .85, .13, tint(GREEN, .15 * ((q + r) % 2)))
        return out

    def rapeseed(self, x, y, z, i, col="#f6cf2f"):
        """A bed of rape in flower."""
        out = self.box(x + .1, y + .1, z, 2.4, 2.4, .5, "#e4ebf3") + self.poly(SOIL, (x + .25, y + .25, z + .5), (x + 2.35, y + .25, z + .5), (x + 2.35, y + 2.35, z + .5), (x + .25, y + 2.35, z + .5))
        n = 0
        for a in range(4):
            for b in range(4):
                px, py, h = x + .5 + a * .53, y + .5 + b * .53, 1.15 + (a * 5 + b * 3) % 4 * .14
                for lean in (-.24, .24):
                    out += self.blade(px, py, z + .5, h * .62, lean, GREEN, 9)
                out += self.blade(px, py, z + .5, h, 0, darken(GREEN, .15), 6)
                cx, cy = self.p(px, py, z + .5 + h)
                r = .1 * self.u
                for dx, dy, k in ((-1.25, .9, .9), (1.25, .9, .9), (-.7, -.2, 1), (.75, -.1, 1), (0, -1.1, 1.05), (0, .6, 1.15)):
                    out += f'<circle cx="{cx + dx * r:.1f}" cy="{cy + dy * r:.1f}" r="{r * k:.1f}" fill="{(col, tint(col, .3), darken(col, .1))[n % 3]}" />'
                    n += 1
        return out

    def berries(self, x, y, z, i, col="#e5484d"):
        """A growing bench: leaves on top, fruit hanging over its edge."""
        out = self.shadow(x, y + .5, 2.6, 1.6)
        for a, b in ((.15, .6), (2.2, .6), (.15, 1.8), (2.2, 1.8)):
            out += self.box(x + a, y + b, z, .16, .16, 1.2, "#c5cfdb", edge=False)
        out += self.box(x, y + .5, z + 1.2, 2.6, 1.6, .5, "#f3f6fa")
        for k in range(8):
            out += self.ball(x + .35 + .62 * (k % 4), y + .9 + .75 * (k // 4), z + 1.95, .42, tint(GREEN, .08 * (k % 3)), f"{i}-l{k}")
        for k in range(4):
            out += self.ball(x + .35 + .62 * k, y + 2.18, z + 1.38 - .12 * (k % 2), .21, col, f"{i}-r{k}")
        for k in range(2):
            out += self.ball(x + 2.68, y + 1.7 - .65 * k, z + 1.4 - .1 * k, .21, col, f"{i}-s{k}")
        return out

    def cabbages(self, x, y, z, i, col="#8cc152"):
        out = self.box(x, y, z, 2.6, 2.6, .3, SOIL)
        for r in range(2):
            for q in range(2):
                gx, gy = x + .72 + 1.16 * q, y + .72 + 1.16 * r
                for k, (dx, dy) in enumerate(((-.3, 0), (0, -.3), (.3, .05), (.02, .32))):
                    out += self.ball(gx + dx, gy + dy, z + .5, .4, darken(col, .1 + .05 * (k % 2)), f"{i}-o{r}{q}{k}")
                out += self.ball(gx, gy, z + .78, .43, tint(col, .3), f"{i}-c{r}{q}")
        return out

    def bales(self, x, y, z, i, col="#dcb667"):
        """Three round bales of straw."""
        out = self.shadow(x, y + .3, 2.6, 2.0)
        for bx, bz in ((.65, .64), (1.95, .64), (1.3, 1.76)):
            out += self.disc_y(x + bx, z + bz, y + .4, y + 2.2, .64, col)
            for r in (.45, .26, .1):
                pts = [(x + bx + r * math.cos(math.pi * q / 10), y + 2.2, z + bz + r * math.sin(math.pi * q / 10)) for q in range(21)]
                out += f'<polyline points="{self.pts(*pts)}" fill="none" stroke="{darken(col, .22)}" stroke-width="2.5" />'
        return out

    def sacks(self, x, y, z, i, col="#e9dcc0"):
        """Full sacks, one on two."""
        out = self.shadow(x, y + .3, 2.5, 2.0)
        for k, (a, b, h) in enumerate(((.62, .75, 0), (1.85, 1.05, 0), (1.2, 1.35, .95))):
            cx, cy = self.p(x + a, y + b, z + h)
            u = self.u
            out += (f'<defs><linearGradient id="{i}-k{k}"><stop offset="0" stop-color="{darken(col, .06)}" /><stop offset="0.4" stop-color="{tint(col, .35)}" /><stop offset="1" stop-color="{darken(col, .22)}" /></linearGradient></defs>'
                    f'<path d="M{cx - .82 * u:.1f} {cy - .1 * u:.1f}Q{cx - .98 * u:.1f} {cy - .85 * u:.1f} {cx - .3 * u:.1f} {cy - 1.12 * u:.1f}L{cx - .42 * u:.1f} {cy - 1.42 * u:.1f}Q{cx:.1f} {cy - 1.52 * u:.1f} {cx + .42 * u:.1f} {cy - 1.42 * u:.1f}L{cx + .3 * u:.1f} {cy - 1.12 * u:.1f}Q{cx + .98 * u:.1f} {cy - .85 * u:.1f} {cx + .82 * u:.1f} {cy - .1 * u:.1f}Q{cx:.1f} {cy + .32 * u:.1f} {cx - .82 * u:.1f} {cy - .1 * u:.1f}z" fill="url(#{i}-k{k})" />'
                    f'<path d="M{cx - .32 * u:.1f} {cy - 1.13 * u:.1f}H{cx + .32 * u:.1f}" stroke="{darken(col, .5)}" stroke-width="{.09 * u:.1f}" stroke-linecap="round" />')
        return out

    def pallet(self, x, y, z, i, col="#d9a870"):
        """Cartons on a pallet, one on top."""
        out = self.shadow(x, y, 2.5, 2.5) + self.box(x, y, z, 2.5, 2.5, .22, darken(WOOD, .1))
        for a, b, h in ((0, 0, .22), (1.27, 0, .22), (0, 1.27, .22), (1.27, 1.27, .22), (.62, .62, 1.27)):
            out += self.box(x + a, y + b, z + h, 1.2, 1.2, 1.02, col) + self.poly("#f4e3c6", (x + a + .5, y + b, z + h + 1.02), (x + a + .72, y + b, z + h + 1.02), (x + a + .72, y + b + 1.2, z + h + 1.02), (x + a + .5, y + b + 1.2, z + h + 1.02))
            out += self.poly("#e4cba3", (x + a + .5, y + b + 1.2, z + h + .62), (x + a + .72, y + b + 1.2, z + h + .62), (x + a + .72, y + b + 1.2, z + h + 1.02), (x + a + .5, y + b + 1.2, z + h + 1.02))
        return out

    def bowl(self, x, y, z, i, col, fill="#fffdf4"):
        """A bowl heaped with rice, or with what the patent makes."""
        a, b, u = x + 1.3, y + 1.3, self.u
        cx, cy = self.p(a, b, z)
        r, h = 1.25 * 1.2247 * u, 1.15 * u
        out = (self.ring(a + .4, b - .15, z, 1.0, INK, ' opacity="0.12"') + self.cyl(a, b, z, .55, .16, darken(col, .1), gid=f"{i}-ft")
               + f'<defs><linearGradient id="{i}-bw"><stop offset="0" stop-color="{darken(col, .06)}" /><stop offset="0.35" stop-color="{tint(col, .3)}" /><stop offset="1" stop-color="{darken(col, .3)}" /></linearGradient></defs>'
               f'<path d="M{cx - r:.1f} {cy - h:.1f}C{cx - r:.1f} {cy - .1 * u:.1f} {cx - .75 * u:.1f} {cy + .32 * u:.1f} {cx:.1f} {cy + .34 * u:.1f}S{cx + r:.1f} {cy - .1 * u:.1f} {cx + r:.1f} {cy - h:.1f}z" fill="url(#{i}-bw)" />'
               + self.ring(a, b, z + 1.15, 1.25, tint(col, .55)) + self.ring(a, b, z + 1.15, 1.1, darken(fill, .1)))
        for k, (dx, dy, dz) in enumerate(((-.5, -.5, .1), (.1, -.65, .1), (.55, -.35, .1), (-.65, .1, .1), (0, -.1, .42), (.55, .3, .1), (-.25, .5, .18), (.25, .55, .1))):
            out += self.ball(a + dx, b + dy, z + 1.2 + dz, .42, fill, f"{i}-g{k}")
        return out

    def bottle(self, x, y, z, i, col):
        a, b = x + 1.3, y + 1.3
        cx, cy = self.p(a, b, z)
        u = self.u
        out = self.ring(a + .4, b - .15, z, .95, INK, ' opacity="0.12"') + self.cyl(a, b, z, .8, 1.75, col, gid=f"{i}-b")
        r, t, y0, y1 = .8 * 1.2247 * u, .3 * 1.2247 * u, cy - 1.75 * u, cy - 2.35 * u
        out += (f'<path d="M{cx - r:.1f} {y0:.1f}C{cx - r:.1f} {y0 - .35 * u:.1f} {cx - t:.1f} {y1 + .25 * u:.1f} {cx - t:.1f} {y1:.1f}H{cx + t:.1f}C{cx + t:.1f} {y1 + .25 * u:.1f} {cx + r:.1f} {y0 - .35 * u:.1f} {cx + r:.1f} {y0:.1f}A{r:.1f} {r * .577:.1f} 0 0 1 {cx - r:.1f} {y0:.1f}z" fill="url(#{i}-b)" />')
        out += self.cyl(a, b, z + 2.35, .33, .42, "#f4f6fa", "#ffffff", gid=f"{i}-c")
        lab = [(a + .81 * math.cos(q), b + .81 * math.sin(q)) for q in (1.75, 1.35, .95, .55, .15, -.15)]
        return out + self.poly("#ffffff", *[(p, q, z + .5) for p, q in lab], *[(p, q, z + 1.3) for p, q in reversed(lab)], extra=' opacity="0.92"')

    def pills(self, x, y, z, i, col):
        """A jar of capsules, two lying in front."""
        a, b = x + 1.0, y + 1.0
        out = self.ring(a + .4, b - .15, z, 1.0, INK, ' opacity="0.12"') + self.cyl(a, b, z, .85, 1.6, "#f6f8fb", gid=f"{i}-j") + self.cyl(a, b, z + 1.6, .9, .4, col, gid=f"{i}-l")
        band = [(a + .86 * math.cos(q), b + .86 * math.sin(q)) for q in (2.1, 1.7, 1.3, .9, .5, .1, -.3)]
        out += self.poly(col, *[(p, q, z + .45) for p, q in band], *[(p, q, z + 1.0) for p, q in reversed(band)])
        for k, (px, py) in enumerate(((1.35, 2.35), (2.3, 1.5))):
            c0, c1 = self.p(x + px, y + py, z + .22), self.p(x + px + .55, y + py, z + .22)
            m = (c0[0] + c1[0]) / 2, (c0[1] + c1[1]) / 2
            w = .42 * self.u
            out += (f'<path d="M{c0[0]:.1f} {c0[1]:.1f}L{c1[0]:.1f} {c1[1]:.1f}" stroke="{col}" stroke-width="{w:.1f}" stroke-linecap="round" />'
                    f'<path d="M{m[0]:.1f} {m[1]:.1f}L{c1[0]:.1f} {c1[1]:.1f}" stroke="#ffffff" stroke-width="{w:.1f}" stroke-linecap="round" /><path d="M{m[0]:.1f} {m[1]:.1f}L{m[0] + .5:.1f} {m[1] + .3:.1f}" stroke="{tint(col, .3)}" stroke-width="{w:.1f}" />')
        return out

    def cooker(self, x, y, z, i, col):
        """Stacked bamboo steamers with rice cakes on top."""
        a, b = x + 1.3, y + 1.3
        out = self.ring(a + .4, b - .15, z, 1.3, INK, ' opacity="0.12"')
        for k in range(3):
            out += self.cyl(a, b, z + .58 * k, 1.22, .5, "#d8a765" if k % 2 == 0 else "#cf9a58", "#edcf9b", gid=f"{i}-s{k}")
        out += self.ring(a, b, z + 1.66, 1.02, "#f8ecd4")
        for k, (dx, dy) in enumerate(((-.62, -.4), (.05, -.62), (-.45, .3), (.25, .1))):
            out += self.box(a + dx, b + dy, z + 1.68, .52, .4, .3, ("#ffffff", tint(col, .45))[k % 2])
        return out

    def tank(self, x, y, z, i, col, body=STEEL):
        """A steel tank on legs with a dial and a pipe."""
        a, b = x + 1.3, y + 1.3
        out = self.ring(a + .5, b - .2, z, 1.2, INK, ' opacity="0.12"')
        for dx, dy in ((-.7, .3), (.3, -.7), (.62, .62)):
            out += self.box(a + dx - .08, b + dy - .08, z, .16, .16, .6, darken(body, .25), edge=False)
        out += self.cyl(a, b, z + .5, 1.05, 2.0, body, gid=f"{i}-t") + self.cyl(a, b, z + 2.5, .42, .28, darken(body, .1), gid=f"{i}-n")
        for h in (.95, 2.1):
            cx, cy = self.p(a, b, z + h)
            rx = 1.05 * 1.2247 * self.u
            out += f'<path d="M{cx - rx:.1f} {cy:.1f}A{rx:.1f} {rx * .577:.1f} 0 0 0 {cx + rx:.1f} {cy:.1f}" fill="none" stroke="{col}" stroke-width="{.14 * self.u:.1f}" />'
        cx, cy = self.p(a + .75, b + .75, z + 1.62)
        r = .36 * self.u
        return out + (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#ffffff" stroke="{darken(body, .35)}" stroke-width="{.07 * self.u:.1f}" />'
                      f'<path d="M{cx:.1f} {cy:.1f}L{cx + r * .55:.1f} {cy - r * .5:.1f}" stroke="{darken(col, .1)}" stroke-width="{.08 * self.u:.1f}" stroke-linecap="round" />')

    def coldroom(self, x, y, z, i, col="#5aa9e6"):
        """A cold store: a door, a snow sign, a fan on the roof."""
        out = self.shadow(x, y, 2.5, 2.2) + self.box(x, y, z, 2.5, 2.2, 2.0, "#e8f3fb") + self.poly(tint(col, .55), (x + .25, y + 2.2, z), (x + 1.2, y + 2.2, z), (x + 1.2, y + 2.2, z + 1.5), (x + .25, y + 2.2, z + 1.5))
        out += self.poly("#ffffff", (x + 1.05, y + 2.2, z + .6), (x + 1.12, y + 2.2, z + .6), (x + 1.12, y + 2.2, z + .95), (x + 1.05, y + 2.2, z + .95))
        out += self.mark("snow", x + 2.5, y + 1.1, z + 1.1, 1.2, col, darken(col, .3), "right", 4, f"{i}-m")
        return out + self.box(x + .5, y + .4, z + 2.0, 1.2, 1.0, .4, "#c9d6e2") + self.ring(x + 1.1, y + .9, z + 2.4, .36, "#7e92a8") + self.ring(x + 1.1, y + .9, z + 2.4, .12, "#dfe8f0")

    def lorry(self, x, y, z, i, col):
        """A delivery truck driving to the lower right."""
        out = self.shadow(x, y + .5, 2.7, 1.4)
        for wx in (.5, 2.15):
            out += self.disc_y(x + wx, z + .28, y + .55, y + .8, .28, "#3a4454")
        out += self.box(x, y + .5, z + .28, 1.75, 1.35, 1.55, tint(col, .82)) + self.poly(col, (x, y + 1.85, z + .75), (x + 1.75, y + 1.85, z + .75), (x + 1.75, y + 1.85, z + 1.15), (x, y + 1.85, z + 1.15))
        out += self.box(x + 1.82, y + .55, z + .28, .8, 1.25, 1.1, col)
        out += self.poly("#d6ecf8", (x + 2.62, y + .67, z + .78), (x + 2.62, y + 1.68, z + .78), (x + 2.62, y + 1.68, z + 1.25), (x + 2.62, y + .67, z + 1.25)) + self.poly("#c4e0f0", (x + 1.98, y + 1.8, z + .8), (x + 2.5, y + 1.8, z + .8), (x + 2.5, y + 1.8, z + 1.25), (x + 1.98, y + 1.8, z + 1.25))
        for wx in (.5, 2.15):
            out += self.disc_y(x + wx, z + .28, y + 1.65, y + 1.92, .28, "#3a4454")
            c = self.p(x + wx, y + 1.92, z + .28)
            out += f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{.11 * self.u:.1f}" fill="#d5dde6" />'
        return out

    def beast(self, x, y, z, i, coat, patch, big=1.0, horns=False):
        """A farm animal of blocks, looking to the lower right."""
        k = big
        out = self.shadow(x, y + .7, 2.3 * k, 1.0 * k)

        def b(px, py, pz, a, w, h, col):
            return self.box(x + px * k, y + .6 + py * k, z + pz * k, a * k, w * k, h * k, col, edge=False)
        hoof = darken(coat, .35)
        for px, py in ((.1, .05), (1.45, .05), (.1, .7), (1.45, .7)):
            out += b(px, py, 0, .26, .26, .62, hoof if py < .5 else darken(coat, .12))
        out += b(0, 0, .6, 1.8, 1.02, .95, coat)
        if patch:
            for a, c, h0, h1 in ((.2, .75, .85, 1.35), (1.1, 1.5, .7, 1.1)):
                out += self.poly(patch, *[(x + px * k, y + .6 + 1.02 * k, z + pz * k) for px, pz in ((a, h0), (c, h0), (c, h1), (a, h1))])
            out += self.poly(tint(patch, .1), *[(x + px * k, y + .6 + py * k, z + 1.55 * k) for px, py in ((.35, .2), (1.0, .2), (1.0, .7), (.35, .7))])
        out += b(1.72, .18, 1.05, .72, .66, .7, coat) + b(2.4, .26, 1.08, .2, .5, .34, "#f0b3a4")
        out += b(1.8, .02, 1.62, .16, .2, .2, darken(coat, .12)) + b(1.8, .8, 1.62, .16, .2, .2, darken(coat, .12))
        if horns:
            out += b(1.98, .16, 1.75, .12, .12, .24, "#efe3c4") + b(1.98, .72, 1.75, .12, .12, .24, "#efe3c4")
        e = self.p(x + 2.2 * k, y + .6 + .84 * k, z + 1.52 * k)
        return out + f'<circle cx="{e[0]:.1f}" cy="{e[1]:.1f}" r="{.07 * k * self.u:.1f}" fill="{INK}" />'

    def cow(self, x, y, z, i, col="#c98a4b"):
        return self.beast(x, y, z, i, col, "", horns=True)

    def dairy(self, x, y, z, i):
        return self.beast(x, y, z, i, "#f7f7f4", "#3b4252")

    def pig(self, x, y, z, i):
        return self.beast(x + .2, y + .1, z, i, "#f3b0ac", "", .86)

    def hens(self, x, y, z, i):
        out = ""
        for k, (a, b) in enumerate(((.1, .1), (1.4, .5), (.4, 1.6))):
            px, py = x + a, y + b
            out += (self.shadow(px, py, .8, .6) + self.box(px + .3, py + .2, z, .1, .1, .25, "#e8a33a", edge=False) + self.box(px, py, z + .22, .85, .6, .55, "#fbfaf5", edge=False)
                    + self.box(px + .62, py + .12, z + .7, .36, .36, .45, "#fbfaf5", edge=False) + self.box(px + .7, py + .24, z + 1.15, .22, .12, .16, "#e5484d", edge=False) + self.box(px + .98, py + .22, z + .85, .14, .16, .1, "#e8a33a", edge=False))
        return out

    def station(self, x, y, z, i, col):
        """A measuring mast: a panel, a cup on its arm, a control box."""
        a, b = x + 1.0, y + 1.0
        out = self.shadow(x + .3, y + 1.2, 1.6, 1.0) + self.cyl(a, b, z, .09, 3.0, "#b8c4d2", gid=f"{i}-p")
        out += self.poly("#2f4d86", (a - .9, b + .5, z + 1.9), (a + .7, b + .5, z + 1.9), (a + .7, b - .4, z + 2.55), (a - .9, b - .4, z + 2.55), extra=f' stroke="#ffffff" stroke-width="{.07 * self.u:.1f}"')
        for k in (1, 2, 3):
            q = a - .9 + .4 * k
            s, e = self.p(q, b + .5, z + 1.9), self.p(q, b - .4, z + 2.55)
            out += f'<path d="M{s[0]:.1f} {s[1]:.1f}L{e[0]:.1f} {e[1]:.1f}" stroke="#8fb0e0" stroke-width="2" />'
        out += self.cyl(a, b, z + 3.0, .3, .12, col, gid=f"{i}-h") + self.ball(a, b, z + 3.3, .24, tint(col, .15), f"{i}-b")
        out += self.box(x + .5, y + 1.35, z, 1.5, .9, 1.3, "#eef2f7") + self.poly(INK, (x + .68, y + 2.25, z + .55), (x + 1.82, y + 2.25, z + .55), (x + 1.82, y + 2.25, z + 1.12), (x + .68, y + 2.25, z + 1.12))
        return out + f'<polyline points="{self.pts((x + .78, y + 2.25, z + .7), (x + 1.1, y + 2.25, z + .92), (x + 1.4, y + 2.25, z + .78), (x + 1.72, y + 2.25, z + 1.0))}" fill="none" stroke="{tint(col, .3)}" stroke-width="{.07 * self.u:.1f}" stroke-linecap="round" stroke-linejoin="round" />'

    def roots(self, x, y, z, i, col="#d9a066"):
        """A jar with a ginseng root in clear liquid."""
        a, b, u = x + 1.3, y + 1.3, self.u
        cx, cy = self.p(a, b, z)
        r = .95 * 1.2247 * u
        out = self.ring(a + .4, b - .15, z, 1.05, INK, ' opacity="0.12"') + f'<g opacity="0.55">{self.cyl(a, b, z, .95, 2.1, "#f3dfb4", "#fdf3da", gid=f"{i}-j")}</g>'
        s = .1 * u
        out += (f'<g fill="none" stroke="{col}" stroke-linecap="round"><path d="M{cx:.1f} {cy - 1.75 * u:.1f}C{cx + .1 * u:.1f} {cy - 1.3 * u:.1f} {cx - .1 * u:.1f} {cy - .9 * u:.1f} {cx:.1f} {cy - .55 * u:.1f}" stroke-width="{.42 * u:.1f}" />'
                f'<path d="M{cx - .05 * u:.1f} {cy - .7 * u:.1f}Q{cx - .2 * u:.1f} {cy - .3 * u:.1f} {cx - .5 * u:.1f} {cy + .05 * u:.1f}M{cx + .05 * u:.1f} {cy - .7 * u:.1f}Q{cx + .2 * u:.1f} {cy - .3 * u:.1f} {cx + .42 * u:.1f} {cy + .1 * u:.1f}" stroke-width="{.2 * u:.1f}" />'
                f'<path d="M{cx - .1 * u:.1f} {cy - 1.3 * u:.1f}Q{cx - .4 * u:.1f} {cy - 1.1 * u:.1f} {cx - .62 * u:.1f} {cy - .75 * u:.1f}M{cx + .1 * u:.1f} {cy - 1.25 * u:.1f}Q{cx + .4 * u:.1f} {cy - 1.05 * u:.1f} {cx + .6 * u:.1f} {cy - .7 * u:.1f}" stroke-width="{s:.1f}" /></g>')
        out += f'<path d="M{cx - r * .74:.1f} {cy - 1.95 * u:.1f}V{cy - .1 * u:.1f}" stroke="#ffffff" stroke-width="{.13 * u:.1f}" stroke-linecap="round" opacity="0.8" />'
        return out + self.cyl(a, b, z + 2.1, .82, .35, "#c0392b", gid=f"{i}-l")

    def dishes(self, x, y, z, i, col):
        """Culture dishes with colonies."""
        out = ""
        for k, (a, b) in enumerate(((.75, .75), (1.9, 1.2), (.85, 1.95))):
            px, py = x + a, y + b
            out += self.ring(px + .15, py - .05, z, .78, INK, ' opacity="0.10"') + self.cyl(px, py, z, .7, .24, "#e8eff6", "#ffffff", gid=f"{i}-d{k}") + self.ring(px, py, z + .24, .6, tint(col, .7))
            for q, (dx, dy) in enumerate(((-.25, -.1), (.1, -.3), (.22, .12), (-.12, .28), (.0, .02))):
                out += self.ring(px + dx, py + dy, z + .24, .07 + .03 * ((q + k) % 3), darken(col, .05))
        return out

    def mushrooms(self, x, y, z, i, col="#c98a5a"):
        out = self.shadow(x, y + .5, 2.6, 1.7) + self.box(x, y + .4, z, 2.6, 1.8, .7, "#8a6a4e")
        for k, (a, b, h, r) in enumerate(((.55, .8, .8, .46), (1.4, .75, 1.15, .6), (2.1, 1.0, .7, .42), (.9, 1.65, .55, .4), (1.8, 1.75, .6, .44))):
            out += self.cyl(x + a, y + b, z + .7, .16, h, "#f4ead9", gid=f"{i}-s{k}")
            cx, cy = self.p(x + a, y + b, z + .7 + h)
            rx = r * 1.2247 * self.u
            out += f'<path d="M{cx - rx:.1f} {cy:.1f}A{rx:.1f} {rx * 1.05:.1f} 0 0 1 {cx + rx:.1f} {cy:.1f}A{rx:.1f} {rx * .45:.1f} 0 0 1 {cx - rx:.1f} {cy:.1f}z" fill="{(col, darken(col, .1))[k % 2]}" /><ellipse cx="{cx - rx * .3:.1f}" cy="{cy - rx * .5:.1f}" rx="{rx * .25:.1f}" ry="{rx * .14:.1f}" fill="#ffffff" opacity="0.4" />'
        return out

    def drone(self, x, y, z, i, col):
        """A spraying drone over its field."""
        out, h = self.crops(x, y, z, i + "f"), z + 2.1
        for a, b in ((.3, .3), (2.3, .3), (.3, 2.3), (2.3, 2.3)):
            s, e = self.p(x + 1.3, y + 1.3, h + .2), self.p(x + a, y + b, h + .35)
            out += f'<path d="M{s[0]:.1f} {s[1]:.1f}L{e[0]:.1f} {e[1]:.1f}" stroke="#56657a" stroke-width="{.13 * self.u:.1f}" stroke-linecap="round" />' + self.ring(x + a, y + b, h + .45, .52, "#8fa2b8", ' opacity="0.45"') + self.ring(x + a, y + b, h + .45, .1, INK)
        return out + self.box(x + .85, y + .85, h, .9, .9, .45, col)

    def tractor(self, x, y, z, i, col):
        out = self.shadow(x, y + .5, 2.6, 1.5) + self.disc_y(x + .7, z + .62, y + .35, y + .65, .62, "#39424f") + self.disc_y(x + 2.1, z + .4, y + .45, y + .7, .4, "#39424f")
        out += self.box(x + .3, y + .65, z + .55, 2.2, .95, .6, col) + self.box(x + .3, y + .65, z + 1.15, 1.0, .95, .95, "#d6ecf8") + self.box(x + .22, y + .57, z + 2.1, 1.16, 1.1, .14, col) + self.cyl(x + 2.0, y + 1.1, z + 1.15, .07, .7, "#56657a", gid=f"{i}-e")
        for wx, r in ((.7, .62), (2.1, .4)):
            out += self.disc_y(x + wx, z + r, y + 1.6, y + 1.95, r, "#39424f")
            c = self.p(x + wx, y + 1.95, z + r)
            out += f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r * .42 * self.u:.1f}" fill="#f2c94c" />'
        return out

    def pond(self, x, y, z, i, col="#ef8354"):
        out = self.box(x, y, z, 2.6, 2.6, .35, "#c7ced8", "#dfe5ec") + self.poly("#8fd0e8", (x + .2, y + .2, z + .35), (x + 2.4, y + .2, z + .35), (x + 2.4, y + 2.4, z + .35), (x + .2, y + 2.4, z + .35))
        return out + self.mark("fish", x + 1.3, y + 1.3, z + .35, 1.7, col, darken(col, .3), "top", 5, f"{i}-m")

    # ---- what stands on a machine, so that a mill is not an oven: on (x, y, z), 3.2 x 2.6 wide
    def rig(self, kind, x, y, z, i, col):
        a, b = x + 1.75, y + 1.2
        if kind == "hopper":  # a funnel: what is ground, cut or mixed goes in here
            q0, q1 = [(a - .45, b - .45), (a + .45, b - .45), (a + .45, b + .45), (a - .45, b + .45)], [(a - 1.05, b - 1.05), (a + 1.05, b - 1.05), (a + 1.05, b + 1.05), (a - 1.05, b + 1.05)]
            out = self.poly(darken(col, .12), (*q0[3], z), (*q0[2], z), (*q1[2], z + 1.2), (*q1[3], z + 1.2)) + self.poly(darken(col, .27), (*q0[1], z), (*q0[2], z), (*q1[2], z + 1.2), (*q1[1], z + 1.2))
            out += self.poly(tint(col, .3), *[(*q, z + 1.2) for q in q1]) + self.poly(darken(col, .35), *[(a + (p - a) * .82, b + (q - b) * .82, z + 1.2) for p, q in q1])
            for k, (dx, dy) in enumerate(((-.4, -.35), (.2, -.45), (.45, .1), (-.15, .15), (-.5, .35), (.2, .5))):
                out += self.ball(a + dx, b + dy, z + 1.22, .3, "#ecd9a8", f"{i}-h{k}")
            return out
        if kind == "basin":  # a wash basin with a tap
            out = self.box(a - 1.25, b - 1.0, z, 2.5, 2.0, .7, "#e3eaf2") + self.poly("#7fc8e8", (a - 1.08, b - .83, z + .7), (a + 1.08, b - .83, z + .7), (a + 1.08, b + .83, z + .7), (a - 1.08, b + .83, z + .7))
            for r, q in ((.62, .5), (.36, .7)):
                out += self.ring(a, b, z + .7, r, "none", f' stroke="#ffffff" stroke-width="3" opacity="{q}"')
            s, e, f = self.p(a - .9, b - .9, z + .7), self.p(a - .9, b - .9, z + 1.7), self.p(a - .1, b - .9, z + 1.55)
            return out + f'<path d="M{s[0]:.1f} {s[1]:.1f}V{e[1]:.1f}Q{e[0]:.1f} {e[1] - .25 * self.u:.1f} {f[0]:.1f} {f[1]:.1f}v{.3 * self.u:.1f}" fill="none" stroke="#93a2b8" stroke-width="{.2 * self.u:.1f}" stroke-linecap="round" stroke-linejoin="round" />'
        if kind == "kiln":  # an oven's flues and its glow
            out = self.box(a - 1.2, b - .9, z, 2.4, 1.8, .55, darken(col, .05))
            for k, (dx, h) in enumerate(((-.55, 1.3), (.45, .95))):
                out += self.cyl(a + dx, b, z + .55, .3, h, "#dfe6ee", gid=f"{i}-f{k}") + self.ring(a + dx, b, z + .55 + h, .2, "#5d6b80")
            q = self.p(a + 1.2, b, z + .28)
            return out + f'<ellipse cx="{q[0]:.1f}" cy="{q[1]:.1f}" rx="{.2 * self.u:.1f}" ry="{.16 * self.u:.1f}" fill="#ffb74d" />'
        if kind == "still":  # a tank: extraction, fermentation, concentration
            return self.cyl(a, b, z, .95, 1.3, "#cfd9e4", gid=f"{i}-s") + self.cyl(a, b, z + 1.3, .35, .35, col, gid=f"{i}-c")
        if kind == "chill":  # a cooler's fan
            return self.box(a - 1.15, b - .95, z, 2.3, 1.9, .75, "#dcecf8") + self.ring(a, b, z + .75, .75, "#7e92a8") + "".join(self.poly("#f4f9fd", (a, b, z + .75), (a + .62 * math.cos(q), b + .62 * math.sin(q), z + .75), (a + .62 * math.cos(q + .55), b + .62 * math.sin(q + .55), z + .75)) for q in (0, 1.57, 3.14, 4.71)) + self.ring(a, b, z + .75, .14, INK)
        if kind == "bed":  # a tray of plants
            out = self.box(a - 1.2, b - 1.0, z, 2.4, 2.0, .45, SOIL)
            for k in range(9):
                gx, gy = a - .8 + .8 * (k % 3), b - .65 + .65 * (k // 3)
                out += self.blade(gx, gy, z + .45, .8, -.16, darken(GREEN, .1), 7) + self.blade(gx, gy, z + .45, .9, .16, GREEN, 7)
            return out
        if kind == "mast":  # an antenna that sends
            out = self.box(a - .8, b - .6, z, 1.6, 1.2, .4, "#c9d6e2") + self.cyl(a, b, z + .4, .08, 1.3, "#93a2b8", gid=f"{i}-m") + self.ball(a, b, z + 1.85, .2, col, f"{i}-b")
            cx, cy = self.p(a, b, z + 1.85)
            return out + "".join(f'<path d="M{cx + s * r * .7:.1f} {cy - r * .7:.1f}A{r:.1f} {r:.1f} 0 0 {1 if s > 0 else 0} {cx + s * r * .7:.1f} {cy + r * .7:.1f}" fill="none" stroke="{col}" stroke-width="5" stroke-linecap="round" opacity="{o}" />' for s in (-1, 1) for r, o in ((.45 * self.u, .9), (.75 * self.u, .5)))
        # the inspection dome: selecting, measuring, anything else
        out = self.box(a - 1.1, b - .9, z, 2.2, 1.8, .3, "#dbe3ec")
        cx, cy = self.p(a, b, z + .3)
        r = .85 * self.u
        return out + f'<path d="M{cx - r:.1f} {cy:.1f}A{r:.1f} {r:.1f} 0 0 1 {cx + r:.1f} {cy:.1f}A{r:.1f} {r * .5:.1f} 0 0 1 {cx - r:.1f} {cy:.1f}z" fill="{tint(col, .35)}" opacity="0.85" /><path d="M{cx - r * .6:.1f} {cy - r * .35:.1f}Q{cx - r * .45:.1f} {cy - r * .75:.1f} {cx - r * .1:.1f} {cy - r * .82:.1f}" fill="none" stroke="#ffffff" stroke-width="{.1 * self.u:.1f}" stroke-linecap="round" />'


# what stands at the left, the back right, the front, the right and the back left of the platform, by the subject's place (illust.cast)
SETS = {"field": ("tunnel", "tree", "crops", "house", "tree"), "greenhouse": ("tunnel", "silo", "crops", "tree", "tree"), "farm": ("house", "tree", "crops", "silo", "tree"),
        "home": ("jar", "machine", "crate", "tree", "crate"), "factory": ("works", "silo", "crate", "machine", "tree"), "lab": ("flask", "machine", "tubes", "jar", "tree"),
        "sea": ("crate", "machine", "jar", "silo", "tree")}
ALIAS = {"forest": "field", "winter": "greenhouse", "smartfarm": "greenhouse", "kitchen": "home", "brewery": "home", "barn": "farm"}


def set_of(world):
    return SETS.get(ALIAS.get(world, world), SETS["field"])


# the colour of what lies in the crate when the patent is about that fruit or vegetable (illust.cast's subject); else the palette's
CROP = {"grape": "#7b55c7", "strawberry": "#e5484d", "tomato": "#e4572e", "pepper": "#d93a2b", "citrus": "#f59a23", "pear": "#d9b64a", "peach": "#f59b8b",
        "persimmon": "#ee7a22", "plum": "#8e3b6e", "cabbage": "#8cc152", "melon": "#a9c96a", "watermelon": "#3f8f4f", "potato": "#c9a066", "fruit": "#dd4b3e", "button": "#fffaf0"}


# which rig stands on a step's machine, by the step's pictogram
RIGS = {"gear": "hopper", "bowl": "hopper", "tool": "hopper", "seed": "hopper", "rice": "hopper", "water": "basin", "drop": "basin", "spray": "basin", "sun": "kiln", "thermo": "kiln", "cookpot": "kiln", "bolt": "kiln", "gauge": "still",
        "flask": "still", "filter": "still", "beer": "still", "bottle": "still", "clock": "still", "snow": "chill", "fan": "chill", "sprout": "bed", "leaf": "bed", "tree": "bed", "flower": "bed", "tractor": "bed", "sensor": "mast", "chip": "mast", "wifi": "mast", "phone": "mast"}
# the thing in the middle of the platform, by what the patent is about (illust.cast's subject), and how high it stands; else the cube
CORE = {"rice": "paddy", "wheat": "grainfield", "plant": "planter", "strawberry": "berries", "tomato": "berries", "pepper": "berries", "cabbage": "cabbages", "sack": "bales", "ginseng": "roots", "cow": "cow", "dairy": "dairy", "pig": "pig", "boar": "pig",
        "chicken": "hens", "duck": "hens", "tteok": "cooker", "bowl": "bowl", "meter": "station", "flask": "flask", "petri": "dishes", "pills": "pills", "cream": "jar", "mushroom": "mushrooms", "button": "mushrooms", "fish": "pond", "tractor": "tractor",
        "drone": "drone", "truck": "lorry", "tunnel": "tunnel", "snowtunnel": "tunnel", "jar": "jar", "kimchi": "jar", "tea": "bowl", "juice": "bottle", "beer": "bottle", "tree": "tree", "box": "pallet", "machine": "machine", "fruit": "crate",
        "citrus": "crate", "pear": "crate", "peach": "crate", "persimmon": "crate", "plum": "crate", "grape": "crate", "melon": "crate", "watermelon": "crate", "potato": "crate"}
HIGH = {"rapeseed": 2.2, "paddy": 1.3, "grainfield": 1.3, "planter": 1.8, "berries": 2.5, "cabbages": 1.4, "bales": 2.6, "sacks": 2.3, "roots": 2.5, "cow": 2.1, "dairy": 1.9, "pig": 1.7, "hens": 1.3, "cooker": 2.1, "bowl": 2.0, "station": 3.6, "flask": 2.8, "dishes": .5,
        "pills": 2.1, "jar": 2.1, "mushrooms": 2.5, "pond": .6, "tractor": 2.3, "drone": 2.8, "lorry": 1.9, "tunnel": 1.8, "bottle": 2.8, "tree": 3.3, "pallet": 2.4, "machine": 2.1, "crate": 1.5, "coldroom": 2.5, "tank": 2.8, "works": 3.0, "house": 2.5,
        "silo": 4.0, "tubes": 2.0, "crops": .9}
LOW = ("crops", "crate", "tubes", "bales", "sacks", "planter", "paddy", "grainfield", "cabbages", "dishes", "hens", "pond", "bowl", "lorry", "pallet", "berries")  # may stand in front of the middle
# the thing that shows a use or a step, by its pictogram
THING = {"factory": "works", "truck": "lorry", "animal": "cow", "pig": "pig", "milk": "dairy", "egg": "hens", "flask": "flask", "cell": "dishes", "microscope": "dishes", "virus": "dishes", "dna": "tubes", "vaccine": "tubes", "bottle": "bottle",
         "capsule": "pills", "bowl": "bowl", "cookpot": "cooker", "cup": "jar", "sprout": "planter", "leaf": "planter", "seed": "sacks", "rice": "paddy", "recycle": "bales", "snow": "coldroom", "basket": "crate", "apple": "crate", "box": "pallet",
         "tractor": "tractor", "home": "tunnel", "tree": "tree", "mushroom": "mushrooms", "fish": "pond", "drone": "drone", "sensor": "station", "chart": "machine", "phone": "machine", "chip": "machine", "spray": "tank", "filter": "tank", "water": "tank",
         "beer": "tank", "drop": "bottle", "sun": "crops", "flower": "planter", "carrot": "crate", "meat": "coldroom", "bread": "cooker", "pot": "jar", "gauge": "tank", "gear": "machine", "heart": "pills"}


def subject_of(c):
    """illust.cast's subject, but white caps for button mushrooms (양송이, 팽이): the brown ones are shiitake."""
    import illust
    s = illust.cast(c)[1]
    return "button" if s == "mushroom" and re.search("양송이|팽이버섯|백색", " ".join(str(c.get(k) or "") for k in ("title", "sub"))) else s


def cast_of(place, subject, icons):
    """The five things round the middle, (left, back right, front, right, back left): what the patent's uses and steps are about first
    (icons, the most telling first), then what the place always has. No thing twice, nor the one in the middle."""
    core, base = CORE.get(subject, ""), set_of(place)
    want = []
    for k in [THING.get(n) for n in icons] + list(base):
        if k and k not in want and k != core:
            want.append(k)
    low = [k for k in want if k in LOW]
    if core == "grainfield":  # no flooded field beside a dry one
        want = [k for k in want if k != "paddy"]
        low = [k for k in low if k != "paddy"]
    front = low[0] if low else "crops" if core != "crops" else "crate"
    rest = [k for k in want if k != front] + [k for k in ("tree", "silo", "machine") if k not in want]
    rest = rest[:3] + (["tree"] if "tree" not in rest[:3] and core != "tree" else rest[3:4])  # a tree somewhere: the scene breathes
    return rest[0], rest[1], front, rest[2], rest[3]


def prop(iso, kind, x, y, z, gid, pal, subject=""):
    if kind in ("tree", "crops", "tunnel", "silo", "paddy", "grainfield", "planter", "rapeseed", "cabbages", "bales", "sacks", "pallet", "coldroom", "cow", "dairy", "pig", "hens", "roots", "pond"):
        return getattr(iso, kind)(x, y, z, gid)
    if kind == "mushrooms":
        return iso.mushrooms(x, y, z, gid, CROP.get(subject, "#c98a5a"))
    if kind == "berries":
        return iso.berries(x, y, z, gid, CROP.get(subject, "#e5484d"))
    if kind == "tubes":
        return iso.tubes(x, y, z, gid, pal)
    return getattr(iso, kind)(x, y, z, gid, {"crate": CROP.get(subject, pal[0]), "jar": pal[2]}.get(kind, pal[1]))
