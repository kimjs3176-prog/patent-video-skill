"""Blender (bpy) source of template N's props (assets/vendor/props.js): models each prop of the dioramas, bakes ambient
occlusion into its vertex colours with Cycles on the CPU (the prop standing on a ground plane, so it darkens where it meets
the ground), and writes all of them as one JS file that s3d.js reads without a loader.

A prop is built around the origin, Z up, 1 unit about 1.5 m. Faces coloured ACC take the film's accent colour at render
time (their bake is the shade alone); a group named "<prop>.glass" is drawn translucent and is not baked.

Run: python3 props.py ../../assets/vendor/props.js      (pip install bpy==5.3.1; Blender is GPL, used only to make the data)
"""
import json
import math
import sys

import bpy

OUT = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
groups = {}  # prop -> [objects]
ACC = (1.0, 0.0, 1.0)  # a colour no prop has: marks the faces that take the accent
WHITE, STEEL, DARK, WOOD, SOIL = (0.93, 0.94, 0.96), (0.55, 0.60, 0.68), (0.16, 0.18, 0.22), (0.62, 0.45, 0.30), (0.46, 0.33, 0.24)
LEAF, LEAF2, GLASSB, RED, ROOF, TAN = (0.22, 0.58, 0.36), (0.30, 0.68, 0.42), (0.36, 0.52, 0.70), (0.74, 0.32, 0.27), (0.42, 0.46, 0.55), (0.82, 0.68, 0.46)
G = None  # the prop being built


def reg(o, col):
    o["col"] = col
    groups.setdefault(G, []).append(o)
    return o


def box(col, size, loc, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        m = o.modifiers.new("b", "BEVEL")
        m.width, m.segments = bevel, 1
        bpy.ops.object.modifier_apply(modifier="b")
    return reg(o, col)


def cyl(col, r, h, loc, rot=(0, 0, 0), verts=12, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r if r2 is None else r2, depth=h, location=loc, rotation=rot)
    return reg(bpy.context.active_object, col)


def ico(col, r, loc, scale=(1, 1, 1), sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.active_object
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    return reg(o, col)


def mesh(col, verts, faces):
    me = bpy.data.meshes.new("m")
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new("m", me)
    scene.collection.objects.link(o)
    return reg(o, col)


def gable(col, w, d, z, rise, over=0.08):
    """A two-sided roof over a w x d footprint, its ridge along x."""
    x, y = w / 2 + over, d / 2 + over
    mesh(col, [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z), (-x, 0, z + rise), (x, 0, z + rise)], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)])


def wheel(x, y, r, w=0.16):
    cyl(DARK, r, w, (x, y, r), (math.pi / 2, 0, 0), 12)
    cyl(WHITE, r * 0.45, w + 0.02, (x, y, r), (math.pi / 2, 0, 0), 8)


def prop(name):
    global G
    G = name


# ---------------------------------------------------------------- the props
prop("greenhouse")
LEN, R, WALL = 5.0, 1.25, 0.45
arc = [(R * math.cos(math.pi * (1 - i / 8)), WALL + R * math.sin(math.pi * (1 - i / 8))) for i in range(9)]
hoop = [(-R, 0.0)] + arc + [(R, 0.0)]
for k in range(7):
    x = -LEN / 2 + k * LEN / 6
    for (y0, z0), (y1, z1) in zip(hoop, hoop[1:]):
        ln = math.hypot(y1 - y0, z1 - z0)
        box(WHITE, (0.06, ln + 0.03, 0.06), (x, (y0 + y1) / 2, (z0 + z1) / 2), (math.atan2(z1 - z0, y1 - y0), 0, 0))
for y, z in ((-R, WALL), (R, WALL), (0, WALL + R)):
    box(WHITE, (LEN, 0.05, 0.05), (0, y, z))
box((0.70, 0.64, 0.58), (LEN, 2 * R, 0.04), (0, 0, 0.02))
for y in (-0.6, 0.6):
    box(SOIL, (LEN - 0.6, 0.6, 0.18), (0, y, 0.11))
    for i in range(9):
        cyl(LEAF2 if i % 2 else LEAF, 0.17, 0.3, (-LEN / 2 + 0.6 + i * (LEN - 1.2) / 8, y, 0.35), verts=6, r2=0.03)
box(ACC, (0.05, 0.7, 1.0), (LEN / 2 + 0.01, 0, 0.5))
prop("greenhouse.glass")
sk = [(sx * LEN / 2, y, z) for sx in (-1, 1) for (y, z) in hoop]
n = len(hoop)
mesh(WHITE, sk, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [tuple(range(n)), tuple(range(n, 2 * n))])

prop("shed")
box((0.86, 0.72, 0.56), (1.5, 1.2, 0.9), (0, 0, 0.45))
gable(RED, 1.5, 1.2, 0.9, 0.5)
box(DARK, (0.4, 0.03, 0.6), (-0.2, -0.6, 0.3))
box(GLASSB, (0.3, 0.03, 0.26), (0.42, -0.6, 0.55))

prop("tank")
cyl(WHITE, 0.62, 1.5, (0, 0, 0.95), verts=14)
cyl(WHITE, 0.62, 0.3, (0, 0, 1.85), verts=14, r2=0.12)
cyl(ACC, 0.64, 0.14, (0, 0, 1.25), verts=14)
for a in range(4):
    box(STEEL, (0.08, 0.08, 0.3), (0.45 * math.cos(a * math.pi / 2 + 0.78), 0.45 * math.sin(a * math.pi / 2 + 0.78), 0.15))
box(STEEL, (0.06, 0.2, 1.5), (0.66, 0, 0.85))
cyl(STEEL, 0.07, 0.9, (-0.9, 0, 0.3), (0, math.pi / 2, 0), 8)

prop("crates")
for x, y, z in ((0, 0, 0), (0.62, 0.05, 0), (0.3, 0.6, 0), (0.28, 0.06, 0.42), (-0.55, 0.5, 0)):
    box(WOOD, (0.55, 0.5, 0.36), (x - 0.2, y - 0.3, z + 0.2), bevel=0.02)
    if z or x < 0:
        for i in range(4):
            ico(ACC, 0.11, (x - 0.33 + 0.26 * (i % 2), y - 0.42 + 0.24 * (i // 2), z + 0.42))

prop("truck")
box(ACC, (0.7, 0.9, 0.75), (0.95, 0, 0.62), bevel=0.05)
box(GLASSB, (0.04, 0.74, 0.3), (1.31, 0, 0.78))
box(WHITE, (1.7, 0.98, 1.0), (-0.3, 0, 0.78), bevel=0.03)
box(STEEL, (2.5, 0.8, 0.12), (0.05, 0, 0.26))
for x in (0.9, -0.75):
    for y in (-0.48, 0.48):
        wheel(x, y, 0.24)

prop("tree")
cyl(WOOD, 0.1, 0.9, (0, 0, 0.45), verts=7)
ico(LEAF, 0.62, (0, 0, 1.25), (1, 1, 0.92))
ico(LEAF2, 0.42, (0.28, 0.12, 1.72))
ico(LEAF, 0.36, (-0.32, -0.1, 1.6))

prop("fruit")
cyl(WOOD, 0.09, 0.8, (0, 0, 0.4), verts=7)
ico(LEAF, 0.7, (0, 0, 1.2), (1, 1, 0.8))
for i in range(9):
    a = i * 2.4
    ico(ACC, 0.1, (0.62 * math.cos(a), 0.62 * math.sin(a), 1.0 + 0.09 * (i % 5)))

prop("machine")
box(STEEL, (1.3, 0.9, 0.12), (0, 0, 0.06))
box(ACC, (1.0, 0.7, 0.7), (-0.05, 0, 0.47), bevel=0.04)
cyl(WHITE, 0.4, 0.4, (-0.2, 0, 1.02), verts=4, r2=0.14, rot=(math.pi, 0, math.pi / 4))
box(DARK, (0.03, 0.4, 0.3), (0.46, 0, 0.55))
box(WHITE, (0.5, 0.3, 0.1), (0.62, 0, 0.3))
cyl(STEEL, 0.07, 0.5, (0.3, -0.25, 1.05), verts=8)

prop("beds")
for k in range(4):
    y = -0.9 + k * 0.6
    box(SOIL, (4.2, 0.42, 0.14), (0, y, 0.07))
    for i in range(11):
        cyl(LEAF2 if (i + k) % 2 else LEAF, 0.16, 0.26, (-1.9 + i * 0.38, y, 0.27), verts=6, r2=0.03)

prop("tractor")
box(ACC, (0.9, 0.5, 0.4), (0.35, 0, 0.6), bevel=0.04)
box(ACC, (0.6, 0.62, 0.3), (-0.4, 0, 0.5))
box(GLASSB, (0.55, 0.56, 0.5), (-0.4, 0, 0.92))
box(DARK, (0.62, 0.62, 0.05), (-0.4, 0, 1.19))
cyl(DARK, 0.04, 0.4, (0.6, 0.15, 0.98), verts=6)
for y in (-0.4, 0.4):
    wheel(-0.45, y, 0.42, 0.2)
    wheel(0.6, y * 0.9, 0.24, 0.14)

prop("barn")
box(RED, (3.2, 2.2, 1.3), (0, 0, 0.65))
x, y = 1.68, 1.18
mesh(ROOF, [(-x, -y, 1.3), (x, -y, 1.3), (x, y, 1.3), (-x, y, 1.3), (-x, -0.6, 1.95), (x, -0.6, 1.95), (x, 0.6, 1.95), (-x, 0.6, 1.95), (-x, 0, 2.2), (x, 0, 2.2)],
     [(0, 1, 5, 4), (4, 5, 9, 8), (8, 9, 6, 7), (7, 6, 2, 3), (0, 4, 8, 7, 3), (1, 2, 6, 9, 5), (0, 3, 2, 1)])
box(WHITE, (0.04, 0.9, 1.0), (1.61, 0, 0.5))
box(RED, (0.05, 0.08, 1.2), (1.63, 0, 0.5), (0.74, 0, 0))
box(RED, (0.05, 0.08, 1.2), (1.63, 0, 0.5), (-0.74, 0, 0))
for i in range(3):
    box(WHITE, (0.4, 0.04, 0.36), (-1.0 + i, -1.11, 0.75))

prop("silo")
cyl(WHITE, 0.6, 2.4, (0, 0, 1.2), verts=14)
ico(STEEL, 0.6, (0, 0, 2.4), (1, 1, 0.55), sub=2)
for z in (0.7, 1.5):
    cyl(ACC, 0.62, 0.1, (0, 0, z), verts=14)
box(STEEL, (0.06, 0.2, 2.4), (0.64, 0, 1.2))

prop("fence")
W2, D2 = 1.7, 1.0
for i in range(8):
    for y in (-D2, D2):
        box(WOOD, (0.07, 0.07, 0.5), (-W2 + i * 2 * W2 / 7, y, 0.25))
for i in range(1, 4):
    for x in (-W2, W2):
        box(WOOD, (0.07, 0.07, 0.5), (x, -D2 + i * 2 * D2 / 4, 0.25))
for z in (0.2, 0.4):
    for y in (-D2, D2):
        box(WOOD, (2 * W2, 0.04, 0.05), (0, y, z))
    for x in (-W2, W2):
        box(WOOD, (0.04, 2 * D2, 0.05), (x, 0, z))

prop("cow")
box(WHITE, (0.8, 0.34, 0.36), (0, 0, 0.5), bevel=0.05)
box(DARK, (0.3, 0.35, 0.2), (-0.12, 0, 0.6))
box(DARK, (0.2, 0.2, 0.37), (0.28, 0.08, 0.5))
box(WHITE, (0.26, 0.24, 0.24), (0.5, 0, 0.66), bevel=0.04)
box((0.95, 0.72, 0.70), (0.1, 0.18, 0.12), (0.66, 0, 0.6))
for x in (-0.3, 0.3):
    for y in (-0.11, 0.11):
        box(WHITE, (0.09, 0.09, 0.34), (x, y, 0.17))

prop("factory")
box(WHITE, (3.6, 2.3, 1.4), (0, 0, 0.7))
for k in range(3):
    x0, x1 = -1.8 + k * 1.2, -0.6 + k * 1.2
    mesh(ROOF, [(x0, -1.15, 1.4), (x1, -1.15, 1.4), (x1, 1.15, 1.4), (x0, 1.15, 1.4), (x0, -1.15, 1.95), (x0, 1.15, 1.95)], [(1, 2, 5, 4), (0, 4, 5, 3), (0, 1, 4), (3, 5, 2), (0, 3, 2, 1)])
    box(GLASSB, (0.03, 2.0, 0.34), (x0 + 0.02, 0, 1.66))
cyl(STEEL, 0.2, 2.6, (1.35, 0.75, 1.3), verts=10, r2=0.15)
cyl(ACC, 0.215, 0.2, (1.35, 0.75, 2.2), verts=10)
box(ACC, (0.9, 0.04, 0.9), (-0.9, -1.16, 0.45))
for i in range(3):
    box(GLASSB, (0.5, 0.04, 0.3), (0.2 + i * 0.6, -1.16, 0.85))

prop("warehouse")
box((0.86, 0.88, 0.92), (3.2, 2.1, 1.3), (0, 0, 0.65))
gable(ROOF, 3.2, 2.1, 1.3, 0.45)
for i in range(2):
    box(ACC, (0.04, 0.7, 0.9), (1.61, -0.5 + i * 1.0, 0.45))
box(STEEL, (0.5, 1.9, 0.1), (1.85, 0, 0.05))

prop("lab")
box(WHITE, (3.2, 2.2, 1.1), (0, 0, 0.55), bevel=0.03)
box(WHITE, (1.8, 1.8, 0.9), (-0.6, 0, 1.55), bevel=0.03)
box(GLASSB, (2.6, 0.04, 0.4), (0, -1.11, 0.62))
box(GLASSB, (1.4, 0.04, 0.36), (-0.6, -0.91, 1.6))
box(GLASSB, (0.04, 1.6, 0.4), (1.61, 0, 0.62))
box(ACC, (3.24, 2.24, 0.08), (0, 0, 1.1))
box(STEEL, (0.5, 0.5, 0.3), (0.95, 0.4, 1.28))
cyl(STEEL, 0.05, 0.8, (-1.2, 0.6, 2.4), verts=6)
ico(ACC, 0.12, (-1.2, 0.6, 2.85))

# ---------------------------------------------------------------- join each prop, bake AO per vertex, export
names = list(groups)
STEP = 20.0  # the props stand in a row for the bake, far enough apart not to shade each other
joined = {}
for k, name in enumerate(names):
    objs = groups[name]
    for o in objs:
        att = o.data.color_attributes.new("base", "FLOAT_COLOR", "CORNER")
        for d in att.data:
            d.color = tuple(o["col"]) + (1.0,)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if not name.endswith(".glass"):
        bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.mesh.quads_convert_to_tris(quad_method="BEAUTY", ngon_method="BEAUTY")
    bpy.ops.object.mode_set(mode="OBJECT")
    o.location.x = k * STEP
    joined[name] = o
bpy.ops.mesh.primitive_plane_add(size=STEP * (len(names) + 2), location=(STEP * len(names) / 2, 0, 0))
ground = bpy.context.active_object

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 48
scene.render.bake.target = "VERTEX_COLORS"
scene.world = bpy.data.worlds.new("w")
for name, o in joined.items():
    if name.endswith(".glass"):
        o.hide_render = True
        continue
    me = o.data
    me.color_attributes.active_color = me.color_attributes.new("ao", "FLOAT_COLOR", "CORNER")
    me.materials.append(bpy.data.materials.new(name))
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="AO")

out = {}
for k, name in enumerate(names):
    o = joined[name]
    me = o.data
    base = me.color_attributes["base"].data
    ao = me.color_attributes["ao"].data if "ao" in me.color_attributes else None
    P, N, C, M = [], [], [], []
    for poly in me.polygons:
        nrm = poly.normal
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            P += [round(v.x * 1000), round(v.z * 1000), round(-v.y * 1000)]  # Blender Z-up → three.js Y-up
            N += [round(nrm.x * 127), round(nrm.z * 127), round(-nrm.y * 127)]
            b = base[li].color
            acc = b[0] > 0.99 and b[1] < 0.01 and b[2] > 0.99
            s = 1.0 if ao is None else 0.42 + 0.58 * min(1.0, ao[li].color[0] * 1.15)
            C += [round(255 * min(1, (1.0 if acc else b[i]) * s)) for i in range(3)]
            M.append(1 if acc else 0)
    out[name] = {"p": P, "n": N, "c": C}
    if any(M):
        out[name]["m"] = M
    print(name, len(P) // 9, "tris")
open(OUT, "w").write("/* baked by toolkit/3d-src/blender/props.py - do not edit */\nwindow.__S3D_PROPS=" + json.dumps(out, separators=(",", ":")) + ";\n")
