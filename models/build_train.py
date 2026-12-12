"""Realistic Indian Railways WAP-7 + LHB coaches + platform in Blender (run: python build_train.py out_dir)."""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Euler
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = bpy.data.collections.new('Train'); sc.collection.children.link(col)

# ---------- materials (PBR) ----------
def mat(name, rgb, metal=0.0, rough=0.5, coat=0.0, emit=None, trans=0.0, ior=1.45, bump=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.05
    if trans: b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = 25
    if bump:  # fine procedural surface noise
        n = m.node_tree.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump[0]; bm = m.node_tree.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = bump[1]
        m.node_tree.links.new(n.outputs['Fac'], bm.inputs['Height']); m.node_tree.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m
RGB = lambda h: tuple(((h >> s) & 255) / 255 for s in (16, 8, 0))
lin = lambda c: tuple(x ** 2.2 for x in c)
M = {
 'blue': mat('Loco_Blue_Paint', lin(RGB(0x1d57a8)), 0.0, 0.28, coat=0.8),
 'white': mat('Loco_White_Paint', lin(RGB(0xe9e9e4)), 0.0, 0.3, coat=0.8),
 'yellow': mat('Safety_Yellow', lin(RGB(0xf0b400)), 0.0, 0.35, coat=0.5),
 'red': mat('Coach_Red_Paint', lin(RGB(0x9c1c1c)), 0.0, 0.3, coat=0.8),
 'cream': mat('Coach_Cream', lin(RGB(0xe8dcb4)), 0.0, 0.35, coat=0.4),
 'roof': mat('Coach_Roof', lin(RGB(0x9aa0a6)), 0.6, 0.45),
 'steel': mat('Brushed_Steel', lin(RGB(0xb7bcc2)), 1.0, 0.32, bump=(300, 0.05)),
 'darksteel': mat('Dark_Steel', lin(RGB(0x2b2e33)), 1.0, 0.45, bump=(200, 0.08)),
 'rail': mat('Rail_Steel', lin(RGB(0x8a8d90)), 1.0, 0.38, bump=(150, 0.06)),
 'wheel': mat('Wheel_Steel', lin(RGB(0x55585c)), 1.0, 0.4, bump=(120, 0.1)),
 'rubber': mat('Rubber', lin(RGB(0x0d0d0e)), 0.0, 0.85),
 'glass': mat('Glass', lin(RGB(0xaed0e0)), 0.0, 0.03, trans=1.0, ior=1.5),
 'cabglass': mat('Cab_Glass', lin(RGB(0x10161c)), 0.0, 0.04, coat=1.0),
 'lamp': mat('Headlight', (1, 0.95, 0.8), 0, 0.2, emit=(1, 0.95, 0.75)),
 'redlamp': mat('Tail_Lamp', (1, 0.05, 0.03), 0, 0.3, emit=(1, 0.05, 0.03)),
 'concrete': mat('Platform_Concrete', lin(RGB(0xa6a39b)), 0.0, 0.85, bump=(40, 0.25)),
 'tile': mat('Platform_Edge', lin(RGB(0xb9b4a8)), 0.0, 0.6, bump=(25, 0.1)),
 'roofsheet': mat('Roof_Sheet', lin(RGB(0x8c3b2e)), 0.4, 0.5, bump=(60, 0.12)),
 'pillar': mat('Pillar_Teal', lin(RGB(0x145a6e)), 0.2, 0.45),
 'wood': mat('Bench_Wood', lin(RGB(0x6a3f22)), 0.0, 0.6, bump=(80, 0.15)),
 'ballast': mat('Ballast', lin(RGB(0x6f6d68)), 0.0, 0.95, bump=(180, 1.0)),
 'sleeper': mat('Concrete_Sleeper', lin(RGB(0x8f8d88)), 0.0, 0.8, bump=(70, 0.2)),
 'grass': mat('Grass', lin(RGB(0x4d7a2f)), 0.0, 0.9, bump=(90, 0.6)),
 'copper': mat('Copper_Wire', lin(RGB(0xb87333)), 1.0, 0.3),
 'carbon': mat('Carbon_Strip', (0.02, 0.02, 0.02), 0, 0.8),
 'text': mat('Lettering', (0.95, 0.95, 0.9), 0, 0.5),
 'board': mat('Signboard', lin(RGB(0xf2c200)), 0, 0.4),
}

def link(o):
    col.objects.link(o); return o
def prim(name, verts, faces, m):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); o = bpy.data.objects.new(name, me); me.materials.append(m); return link(o)
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
def bevel(o, w=0.04, seg=2):
    md = o.modifiers.new('Bevel', 'BEVEL'); md.width = w; md.segments = seg; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(35)
def box(name, size, loc, m, b=0.03, seg=2, rot=(0, 0, 0)):
    h = [s / 2 for s in size]; v = [(x * h[0], y * h[1], z * h[2]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = prim(name, v, f, m); o.location = loc; o.rotation_euler = rot
    if b: bevel(o, b, seg)
    return o
def cyl(name, r, depth, loc, m, axis='Y', seg=32, b=0):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=depth); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); me.materials.append(m); link(o); o.location = loc; o.rotation_euler = {'X': (0, math.pi / 2, 0), 'Y': (math.pi / 2, 0, 0), 'Z': (0, 0, 0)}[axis]; smooth(o)
    if b: bevel(o, b, 2)
    return o
def beam(name, p1, p2, t, m, depth=None):
    p1, p2 = Vector(p1), Vector(p2); d = p2 - p1; L = d.length; o = box(name, (L, depth or t, t), (p1 + p2) / 2, m, b=min(t, depth or t) * 0.2, seg=1)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((1, 0, 0)).rotation_difference(d); return o
def text(s, loc, size, rot, m=None):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.align_x = 'CENTER'; c.extrude = 0.004; o = bpy.data.objects.new('Text_' + s[:10], c); o.location = loc; o.rotation_euler = rot; c.materials.append(m or M['text']); return link(o)

GAUGE = 1.676
# ---------- environment: ground, ballast, rails, sleepers ----------
box('Grass', (260, 90, 0.2), (55, 0, -0.6), M['grass'], b=0)
box('Ballast_bed', (230, 4.4, 0.55), (55, 0, -0.12), M['ballast'], b=0.12, seg=2).rotation_euler = (0, 0, 0)
for sgn in (-1, 1):
    y = sgn * GAUGE / 2
    box('Rail_foot', (230, 0.15, 0.03), (55, y, 0.17), M['rail'], b=0.005, seg=1)
    box('Rail_web', (230, 0.03, 0.12), (55, y, 0.24), M['rail'], b=0, seg=1)
    box('Rail_head', (230, 0.07, 0.05), (55, y, 0.325), M['rail'], b=0.012, seg=2)
sl = box('Sleeper', (0.26, 2.6, 0.22), (-60, 0, 0.1), M['sleeper'], b=0.025); ar = sl.modifiers.new('Array', 'ARRAY'); ar.count = 380; ar.relative_offset_displace = (0, 0, 0); ar.use_constant_offset = True; ar.use_relative_offset = False; ar.constant_offset_displace = (0.6, 0, 0)
# ---------- platform with shed ----------
PY = 5.6
box('Platform', (150, 8.0, 1.0), (62, PY, 0.45), M['concrete'], b=0.02)
box('Platform_Edge_Coping', (150, 0.55, 0.14), (62, PY - 3.75, 0.97), M['tile'], b=0.02)
box('Yellow_Safety_Line', (150, 0.22, 0.012), (62, PY - 3.2, 0.972), M['yellow'], b=0)
for i in range(31):
    x = -10 + i * 5
    box('Tactile_pad', (0.5, 0.5, 0.012), (x, PY - 3.2, 0.975), M['yellow'], b=0) if i % 3 == 0 else None
for i in range(19):
    x = -8 + i * 8
    box('Pillar', (0.3, 0.3, 4.6), (x, PY + 2.2, 3.3), M['pillar'], b=0.02)
    beam('Bracket', (x, PY + 2.2, 5.3), (x, PY - 1.5, 5.9), 0.14, M['pillar'])
box('Shed_Roof', (150, 6.5, 0.12), (62, PY - 0.4, 5.9), M['roofsheet'], b=0.02, rot=(0.0, 0.0, 0.0))
box('Shed_Fascia', (150, 0.06, 0.4), (62, PY - 3.65, 5.78), M['white'], b=0.01)
box('Station_Wall', (150, 0.4, 3.6), (62, PY + 4.0, 2.8), mat('Wall', lin(RGB(0xd8c9a0)), 0, 0.8, bump=(30, 0.2)), b=0.02)
for i in range(7):
    x = 2 + i * 20
    box('Bench_seat', (2.0, 0.5, 0.06), (x, PY + 2.7, 1.45), M['wood'], b=0.01); box('Bench_back', (2.0, 0.06, 0.4), (x, PY + 2.95, 1.7), M['wood'], b=0.01)
    for dx in (-0.85, 0.85): box('Bench_leg', (0.06, 0.45, 0.45), (x + dx, PY + 2.7, 1.22), M['darksteel'], b=0)
    box('Signboard', (3.2, 0.06, 0.8), (x + 10, PY + 3.7, 3.3), M['board'], b=0.02); text('TIRUNELVELI JN', (x + 10, PY + 3.65, 3.2), 0.38, (math.pi / 2, 0, math.pi), mat('Black', (0.02, 0.02, 0.02), 0, 0.6))
# ---------- overhead electrification ----------
for i in range(6):
    x = -12 + i * 50
    box('OHE_Mast', (0.3, 0.3, 7.2), (x, -3.2, 3.5), M['darksteel'], b=0.02)
    beam('OHE_Cantilever', (x, -3.2, 6.4), (x, 0.0, 6.1), 0.12, M['steel']); beam('OHE_Tie', (x, -3.2, 5.2), (x, -0.1, 6.0), 0.07, M['steel'])
    cyl('OHE_Insulator', 0.07, 0.4, (x, -0.4, 6.05), M['cream'], 'Y')
cyl('Catenary_wire', 0.012, 240, (55, 0, 5.6), M['copper'], 'X', seg=8); cyl('Messenger_wire', 0.01, 240, (55, 0, 6.15), M['steel'], 'X', seg=8)

# ---------- bogie ----------
def bogie(x0, axles, tag, motors=True):
    for ax in axles:
        x = x0 + ax
        for sgn in (-1, 1):
            y = sgn * GAUGE / 2
            cyl(f'Wheel_{tag}', 0.53, 0.13, (x, y, 0.53), M['wheel'], 'Y', seg=48); cyl('Flange', 0.58, 0.03, (x, y - sgn * 0.075, 0.53), M['wheel'], 'Y', seg=48)
            cyl('Hub', 0.2, 0.17, (x, y + sgn * 0.01, 0.53), M['darksteel'], 'Y', seg=24)
            for k in range(8):
                a = k * math.pi / 4; o = box('Spoke', (0.05, 0.02, 0.4), (x + 0.28 * math.sin(a), y + sgn * 0.07, 0.53 + 0.28 * math.cos(a)), M['darksteel'], b=0); o.rotation_euler = (0, -a, 0)
            cyl('Axlebox', 0.16, 0.2, (x, sgn * 0.98, 0.53), M['darksteel'], 'Y', seg=16)
        cyl('Axle', 0.11, 2.1, (x, 0, 0.53), M['steel'], 'Y', seg=16)
        if motors: box('Traction_motor', (0.7, 0.8, 0.55), (x + 0.38, 0, 0.55), M['darksteel'], b=0.06)
    xs = [x0 + a for a in axles]; xm = (min(xs) + max(xs)) / 2; L = max(xs) - min(xs) + 1.0
    for sgn in (-1, 1):
        box('Bogie_sideframe', (L, 0.14, 0.34), (xm, sgn * 1.12, 0.95), M['darksteel'], b=0.05)
        for ax in axles: cyl('Coil_spring', 0.13, 0.35, (x0 + ax, sgn * 1.05, 0.82), M['yellow'], 'Z', seg=16)
    box('Bogie_bolster', (0.6, 2.3, 0.3), (xm, 0, 1.05), M['darksteel'], b=0.05)

# ---------- WAP-7 locomotive ----------
def loco(x0):
    L, W = 20.6, 3.02; cx = x0 + L / 2; zb = 0.95
    prof = [(-10.3, 0.0), (10.3, 0.0), (10.3, 1.75), (9.6, 2.7), (8.9, 3.05), (8.0, 3.18), (7.0, 3.18), (6.5, 2.95), (-6.5, 2.95), (-7.0, 3.18), (-8.0, 3.18), (-8.9, 3.05), (-9.6, 2.7), (-10.3, 1.75)]
    # hood (lower) and cab (higher) profile: a two-level extruded outline
    v, f = [], []; n = len(prof)
    for y in (-W / 2, W / 2):
        for (px, pz) in prof: v.append((px, y, zb + pz))
    f.append(tuple(range(n))[::-1]); f.append(tuple(range(n, 2 * n)))
    for i in range(n): j = (i + 1) % n; f.append((i, j, j + n, i + n))
    body = prim('WAP7_Body', v, f, M['blue']); body.location = (cx, 0, 0); bevel(body, 0.1, 4)
    # side valance and white band
    for sgn in (-1, 1):
        box('White_Band', (16.2, 0.012, 0.28), (cx, sgn * (W / 2 + 0.008), zb + 1.55), M['white'], b=0)
        box('Yellow_Band', (16.2, 0.012, 0.1), (cx, sgn * (W / 2 + 0.009), zb + 1.28), M['yellow'], b=0)
        for k in range(6):  # louvred grills
            gx = cx - 5.4 + k * 1.9; box('Louvre_panel', (1.2, 0.03, 0.85), (gx, sgn * (W / 2 + 0.02), zb + 2.2 - 0.25), M['darksteel'], b=0.015)
            for q in range(7): box('Louvre_slat', (1.1, 0.045, 0.018), (gx, sgn * (W / 2 + 0.04), zb + 1.9 + q * 0.105), M['steel'], b=0)
        for ex in (-9.0, 9.0):  # cab side windows + door
            box('Cab_side_window', (0.95, 0.04, 0.78), (cx + ex * 0.97, sgn * (W / 2 + 0.01), zb + 2.45), M['cabglass'], b=0.03)
        for ex in (-7.2, 7.2): box('Cab_door', (0.9, 0.025, 2.15), (cx + ex, sgn * (W / 2 + 0.01), zb + 1.2), M['darksteel'], b=0.03)
        box('Underframe_skirt', (17.0, 0.03, 0.45), (cx, sgn * (W / 2 - 0.15), zb - 0.05), M['darksteel'], b=0.02)
        text('WAP-7', (cx - 0.1, sgn * (W / 2 + 0.03), zb + 1.55 - 0.1), 0.2, (math.pi / 2, 0, 0 if sgn < 0 else math.pi))
        text('30281', (cx + 3.2, sgn * (W / 2 + 0.03), zb + 1.55 - 0.1), 0.2, (math.pi / 2, 0, 0 if sgn < 0 else math.pi))
    box('Underframe', (19.2, 2.7, 0.35), (cx, 0, zb - 0.1), M['darksteel'], b=0.04)
    # cab ends: windscreens, lamps, buffers, couplers
    for end in (-1, 1):
        xe = cx + end * (L / 2)
        wsx = xe - end * 0.52; 
        for dy in (-0.62, 0.62):
            w = box('Windscreen', (0.05, 0.98, 0.78), (wsx - end * 0.085, dy, zb + 2.35), M['cabglass'], b=0.03); w.rotation_euler = (0, end * 0.0, 0)
        box('Wiper', (0.02, 0.5, 0.02), (wsx - end * 0.12, -0.62, zb + 2.0), M['darksteel'], b=0)
        box('Front_apron', (0.12, W - 0.1, 0.35), (xe + end * 0.01, 0, zb + 0.25), M['yellow'], b=0.03)
        for dy in (-1.0, 1.0): cyl('Headlamp', 0.14, 0.1, (xe - end * 0.04, dy, zb + 1.82), M['lamp'], 'X', seg=24)
        cyl('Headlight_main', 0.17, 0.1, (xe - end * 0.05, 0, zb + 2.95), M['lamp'], 'X', seg=24)
        for dy in (-0.55, 0.55): cyl('Marker_lamp', 0.05, 0.06, (xe - end * 0.04, dy, zb + 1.45), M['redlamp'], 'X', seg=12)
        for dy in (-0.95, 0.95):
            cyl('Buffer_stock', 0.09, 0.4, (xe + end * 0.35, dy, zb + 0.0), M['steel'], 'X', seg=16); cyl('Buffer_head', 0.2, 0.06, (xe + end * 0.58, dy, zb + 0.0), M['steel'], 'X', seg=24)
        cyl('Screw_coupling', 0.07, 0.5, (xe + end * 0.4, 0, zb + 0.0), M['darksteel'], 'X', seg=12); cyl('Coupler_hook', 0.12, 0.12, (xe + end * 0.7, 0, zb + 0.0), M['darksteel'], 'Z', seg=12)
        for dy in (-0.7, 0.7): cyl('Air_hose', 0.04, 0.35, (xe + end * 0.15, dy, zb - 0.28), M['rubber'], 'Z', seg=8)
        box('Handrail_front', (0.04, 2.1, 0.04), (xe + end * 0.14, 0, zb + 1.03), M['steel'], b=0.01)
    # roof: pantographs, insulators, HV equipment
    zr = zb + 3.18
    for px in (-3.6, 3.6):
        xp = cx + px
        for dy in (-0.6, 0.6): cyl('Pantograph_insulator', 0.1, 0.4, (xp + 0.7, dy, zr + 0.2), M['cream'], 'Z', seg=16); cyl('Insulator_rib', 0.14, 0.04, (xp + 0.7, dy, zr + 0.14), M['cream'], 'Z', seg=16)
        box('Pantograph_base', (2.0, 1.5, 0.08), (xp, 0, zr + 0.45), M['darksteel'], b=0.02)
        for dy in (-0.42, 0.42):
            beam('Pan_lower', (xp + 0.7, dy, zr + 0.5), (xp - 0.1, dy, zr + 1.75), 0.07, M['steel'])
            beam('Pan_upper', (xp - 0.1, dy, zr + 1.75), (xp + 0.7, dy, zr + 2.95 + 0.3), 0.06, M['steel'])
            beam('Pan_rod', (xp - 0.5, dy, zr + 0.5), (xp - 0.18, dy, zr + 1.6), 0.03, M['steel'])
        box('Pan_head', (0.1, 1.9, 0.07), (xp + 0.7, 0, zr + 3.28 - 0.0), M['steel'], b=0.01); box('Pan_carbon', (0.3, 1.8, 0.04), (xp + 0.7, 0, zr + 3.33), M['carbon'], b=0.005)
        box('Pan_horn_a', (0.1, 0.04, 0.12), (xp + 0.7, 0.95, zr + 3.3), M['steel'], b=0); box('Pan_horn_b', (0.1, 0.04, 0.12), (xp + 0.7, -0.95, zr + 3.3), M['steel'], b=0)
    cyl('HV_bushing', 0.18, 0.8, (cx, 0, zr + 0.4), M['cream'], 'Z', seg=24); cyl('HV_bushing_ribs', 0.24, 0.05, (cx, 0, zr + 0.3), M['cream'], 'Z', seg=24); cyl('HV_bushing_ribs2', 0.24, 0.05, (cx, 0, zr + 0.55), M['cream'], 'Z', seg=24)
    box('Roof_equipment_a', (2.3, 1.7, 0.45), (cx - 1.6, 0, zr + 0.22), M['roof'], b=0.06); box('Roof_equipment_b', (2.3, 1.7, 0.45), (cx + 1.6, 0, zr + 0.22), M['roof'], b=0.06)
    for end in (-1, 1): box('Cab_roof_vent', (0.7, 0.7, 0.14), (cx + end * 8.4, 0, zr + 0.07), M['darksteel'], b=0.03)
    box('Roof_walkway', (11, 0.6, 0.03), (cx, 0, zr + 0.01), M['darksteel'], b=0)
    # underframe tanks
    cyl('Main_reservoir', 0.28, 2.6, (cx - 1.5, 0.0, zb - 0.45), M['darksteel'], 'Y', seg=24) if False else None
    box('Battery_box', (1.8, 1.1, 0.5), (cx + 2.4, 0.9, zb - 0.55), M['darksteel'], b=0.05); box('Air_tank', (2.4, 0.55, 0.55), (cx - 2.6, -0.9, zb - 0.55), M['darksteel'], b=0.2)
    # bogies: Co-Co
    bogie(cx - 6.0, (-1.4, 0, 1.4), 'L', True); bogie(cx + 6.0, (-1.4, 0, 1.4), 'L', True)
    return x0 + L

# ---------- LHB coach ----------
def coach(x0, idx):
    L, W, zb = 23.54, 3.24, 0.95; cx = x0 + L / 2
    box('LHB_Shell', (L, W, 2.75), (cx, 0, zb + 1.5), M['red'], b=0.16, seg=4)
    box('LHB_Roof', (L - 0.2, W - 0.55, 0.2), (cx, 0, zb + 3.02), M['roof'], b=0.1, seg=3)
    box('Roof_pod_a', (3.4, 1.2, 0.34), (cx - 5.5, 0, zb + 3.22), M['roof'], b=0.1); box('Roof_pod_b', (3.4, 1.2, 0.34), (cx + 5.5, 0, zb + 3.22), M['roof'], b=0.1)
    box('Under_floor', (L - 3, W - 0.5, 0.5), (cx, 0, zb + 0.0), M['darksteel'], b=0.05); box('Water_tank', (3.0, 1.0, 0.45), (cx - 4, 0, zb - 0.45), M['darksteel'], b=0.1); box('Battery', (1.6, 0.9, 0.5), (cx + 4, 0, zb - 0.45), M['darksteel'], b=0.05)
    for sgn in (-1, 1):
        ys = sgn * (W / 2 + 0.005)
        box('Cream_Stripe', (L - 0.3, 0.012, 0.32), (cx, ys, zb + 1.1), M['cream'], b=0); box('Yellow_Stripe', (L - 0.3, 0.012, 0.09), (cx, ys, zb + 0.4), M['yellow'], b=0)
        for k in range(10):
            wx = cx - 8.6 + k * 1.82
            box('Window_frame', (1.2, 0.03, 0.88), (wx, ys, zb + 1.85), M['darksteel'], b=0.04); box('Window_glass', (1.12, 0.04, 0.8), (wx, ys + sgn * 0.005, zb + 1.85), M['glass'], b=0.03)
        for dx in (-10.2, 10.2):
            box('Door', (0.95, 0.03, 2.15), (cx + dx, ys, zb + 1.25), M['darksteel'], b=0.04); box('Door_glass', (0.55, 0.04, 0.6), (cx + dx, ys + sgn * 0.005, zb + 1.9), M['glass'], b=0.03); box('Door_handle', (0.04, 0.05, 0.3), (cx + dx + 0.3, ys + sgn * 0.03, zb + 1.2), M['steel'], b=0)
            box('Grab_handle', (0.03, 0.04, 1.2), (cx + dx - 0.55, ys + sgn * 0.04, zb + 1.3), M['steel'], b=0.01)
        text('INDIAN RAILWAYS', (cx, ys + sgn * 0.01, zb + 1.1 - 0.1), 0.17, (math.pi / 2, 0, 0 if sgn < 0 else math.pi))
        text(f'S{idx + 1}', (cx + 6.5, ys + sgn * 0.01, zb + 2.55), 0.22, (math.pi / 2, 0, 0 if sgn < 0 else math.pi))
        box('Skirt_panel', (L - 4, 0.03, 0.4), (cx, ys, zb - 0.1), M['darksteel'], b=0.02)
    for end in (-1, 1):
        xe = cx + end * L / 2
        box('Gangway_rubber', (0.28, W - 0.55, 2.55), (xe + end * 0.14, 0, zb + 1.35), M['rubber'], b=0.05); box('Gangway_frame', (0.06, W - 0.4, 2.65), (xe + end * 0.3, 0, zb + 1.35), M['darksteel'], b=0.02)
        for dy in (-0.9, 0.9): cyl('Buffer', 0.17, 0.06, (xe + end * 0.5, dy, zb + 0.15), M['steel'], 'X', seg=20); cyl('Buffer_stock', 0.08, 0.4, (xe + end * 0.28, dy, zb + 0.15), M['steel'], 'X', seg=12)
        cyl('CBC_coupler', 0.16, 0.3, (xe + end * 0.35, 0, zb - 0.1), M['darksteel'], 'X', seg=12)
        if idx == 3 and end == 1: box('Tail_board', (0.05, 0.6, 0.3), (xe + 0.05, 0, zb + 2.4), M['redlamp'], b=0.02)
    bogie(cx - 8.5, (-1.2, 1.2), f'C{idx}', False); bogie(cx + 8.5, (-1.2, 1.2), f'C{idx}', False)
    for bx in (-8.5, 8.5): box('Bogie_frame_center', (3.4, 0.14, 0.2), (cx + bx, 0, 0.9), M['darksteel'], b=0.04)
    return x0 + L + 0.7

x = loco(0.0) + 0.8
for i in range(4): x = coach(x, i)

# ---------- world, light, camera ----------
w = bpy.data.worlds.new('Sky'); sc.world = w; w.use_nodes = True; sky = w.node_tree.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'; sky.sun_elevation = math.radians(28); sky.sun_rotation = math.radians(115); sky.altitude = 40; sky.air_density = 1.0; sky.aerosol_density = 1.2
w.node_tree.links.new(sky.outputs['Color'], w.node_tree.nodes['Background'].inputs['Color']); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 2.2; sun.angle = math.radians(0.8); so = bpy.data.objects.new('Sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(62), 0, math.radians(-25))
cam = bpy.data.cameras.new('Camera'); cam.lens = 38; cam.dof.use_dof = True; cam.dof.aperture_fstop = 9.0
co = bpy.data.objects.new('Camera', cam); sc.collection.objects.link(co); sc.camera = co
def aim(o, tgt): o.rotation_euler = (Vector(tgt) - o.location).to_track_quat('-Z', 'Y').to_euler()
co.location = (-12.5, -7.2, 2.1); aim(co, (7.0, 0.0, 2.6)); cam.dof.focus_distance = (Vector((7, 0, 2.6)) - co.location).length
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('SAMPLES', 48)); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6
sc.render.resolution_x = int(os.environ.get('RX', 1600)); sc.render.resolution_y = int(os.environ.get('RY', 900)); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXPO', -2.4))
sc.render.filepath = os.path.join(OUT, 'preview_front.png')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'Indian_Railways_WAP7_Realistic.blend'))
if os.environ.get('RENDER', '1') == '1':
    bpy.ops.render.render(write_still=True)
    co.location = (-30, -9.0, 3.4); aim(co, (30, 0, 2.0)); cam.dof.focus_distance = 60; sc.render.filepath = os.path.join(OUT, 'preview_side.png'); bpy.ops.render.render(write_still=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'Indian_Railways_WAP7_Realistic.glb'), export_format='GLB')
print('DONE')
