"""
reenvo · Smart Hygiene - reusable-cup wash / sterilise / dry machine
Parametric Blender model (Blender 5.x, runs headless as `bpy`).

  python reenvo_machine.py                -> builds the scene, saves reenvo_machine.blend

All dimensions are in millimetres in this file and converted to metres (MM).
World frame: +X = left -> right (LEFT used-cup infeed, RIGHT fresh-cup outlet),
+Y = front -> back, +Z = up. Floor at z = 0.

Mechanism (every sub-assembly is an industrial building block with a long
track record; see README.md for the patent references behind each one):
  1  Gated drop chute + IR through-beam      (cup-dispenser escapements)
  2  Infeed flip wheel, 180 deg oscillating  (star-wheel / container inverter)
     NEMA17 + 10:1 planetary, cam-latched retention flap
  3  Walking-beam "finger" transfer          (pawl / finger indexing conveyors)
     Ø32x125 cylinder on 2x MGN12 guides, 2 finger shafts swung 90 deg by
     rotary actuators so fingers clear the cups on the return stroke
  4  Spindle lifts x4 (guided Ø25x100 cyl)   (glass-washer rising spray spindle)
     wash 60 C detergent / rinse 85 C fresh / UV-C 265 nm rod / HEPA hot air
  5  Outfeed flip wheel + one-way gate       (same as 2, mirrored)
  6  Pneumatic fork ejector + 3 spring pawls (bottom-loading nesting stacker)
  7  Utilities bay: rinse boiler, wash tank, multistage pump, drain pump,
     dosing pump, inlet valves, oil-free compressor, PLC + DIN rail
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
FILM = globals().get("FILM", False)       # set by reenvo_film.py (multi-shot film timeline)
MM = 0.001
FONT_PATH = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

# ---------------------------------------------------------------- layout (mm)
W, D, H = 900, 380, 900             # cabinet outer
YC = 190                            # cup centre line (depth)
XS = [200, 304, 408, 512, 616, 720]  # load, wash, rinse, UV-C, dry, unload
PITCH = 104
ZR = 500                            # rail top = cup rim when mouth-down
CUP_H, CUP_R0, CUP_R1 = 92, 30, 43
WZ = 620                            # flip-wheel axis height
ARM_Y = 267                         # flip-arm plane
RC = 74                             # cup centre radius in pocket
ZF = 512                            # finger shaft height
YF = (YC - 56, YC + 56)             # finger shafts front/back
STROKE = 121.6                      # beam stroke = pitch + 17.6 pickup gap
TIP0 = 478                          # spindle head top, down
LIFT = 100                          # spindle stroke
PAWL_Z = 838                        # stack retaining pawls (rim level)
NEST = 24                           # nesting pitch of cups
FPS, T = 24, 5.0                    # beat length (s) - animation speed
NB = 4                              # beats animated
F_MECH = int(NB * T * FPS)          # 480
F_END = 660

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
SC.unit_settings.system = 'METRIC'
SC.render.fps = FPS
SC.frame_start, SC.frame_end = 1, F_END
COLL = SC.collection
try:
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
except Exception:
    pass

FONT = bpy.data.fonts.load(FONT_PATH) if os.path.exists(FONT_PATH) else None

# ---------------------------------------------------------------- materials
MATS = {}
def mat(name, col, metal=0.0, rough=0.5, trans=0.0, emit=None, estr=0.0,
        coat=0.0, alpha=1.0, ior=1.45):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
        b.inputs["IOR"].default_value = ior
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.15
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    m.diffuse_color = (*col, 1)
    MATS[name] = m
    return m

WHITE  = mat("white_powdercoat", (0.82, 0.83, 0.83), rough=0.38, coat=0.25)
WHITE2 = mat("white_abs", (0.90, 0.90, 0.89), rough=0.45)
GREYP  = mat("grey_plastic", (0.30, 0.31, 0.33), rough=0.5)
DARK   = mat("black_plastic", (0.025, 0.026, 0.028), rough=0.42)
RUBBER = mat("rubber", (0.02, 0.02, 0.02), rough=0.8)
ALU    = mat("alu_anodised", (0.80, 0.81, 0.83), metal=1.0, rough=0.33)
ALUD   = mat("alu_dark", (0.22, 0.23, 0.25), metal=1.0, rough=0.38)
SS     = mat("ss316_polished", (0.78, 0.78, 0.77), metal=1.0, rough=0.18)
SSB    = mat("ss304_brushed", (0.70, 0.70, 0.69), metal=1.0, rough=0.34)
STEEL  = mat("steel_zinc", (0.55, 0.56, 0.57), metal=1.0, rough=0.3)
MOTOR  = mat("motor_black", (0.05, 0.05, 0.055), metal=0.6, rough=0.45)
PEEK   = mat("peek_natural", (0.74, 0.62, 0.42), rough=0.45)
SILI   = mat("silicone_blue", (0.10, 0.42, 0.70), rough=0.6)
PU_B   = mat("pu_tube_blue", (0.05, 0.30, 0.85), rough=0.35)
PU_K   = mat("pu_tube_black", (0.03, 0.03, 0.03), rough=0.4)
HOSE   = mat("hose_reinforced", (0.85, 0.86, 0.86), rough=0.3, trans=0.3)
BRASS  = mat("brass", (0.85, 0.62, 0.30), metal=1.0, rough=0.3)
COPPER = mat("copper", (0.85, 0.45, 0.28), metal=1.0, rough=0.3)
GREEN  = mat("brand_green", (0.04, 0.48, 0.28), rough=0.4)
ORANGE = mat("signal_orange", (0.95, 0.40, 0.08), rough=0.45)
RED    = mat("signal_red", (0.75, 0.05, 0.04), rough=0.45)
YELLOW = mat("signal_yellow", (0.95, 0.75, 0.10), rough=0.45)
BLUEP  = mat("valve_blue", (0.08, 0.22, 0.55), rough=0.4)
PCB    = mat("pcb", (0.04, 0.25, 0.12), rough=0.5)
HEPA   = mat("hepa_media", (0.93, 0.93, 0.88), rough=0.9)
GLASS  = mat("clear_pc", (0.95, 0.97, 0.98), rough=0.03, trans=1.0, ior=1.5)
SMOKE  = mat("smoked_glass", (0.20, 0.22, 0.24), rough=0.05, trans=1.0, ior=1.5)
CURT   = mat("pvc_curtain", (0.80, 0.86, 0.90), rough=0.25, trans=0.6)
SCREEN = mat("hmi_screen", (0.02, 0.03, 0.03), rough=0.15, emit=(0.12, 0.75, 0.45), estr=0.0)
UVLED  = mat("uv_led", (0.35, 0.20, 0.80), rough=0.3, emit=(0.45, 0.25, 1.0), estr=0.2)
HEAT   = mat("heater_coil", (0.35, 0.2, 0.15), metal=0.8, rough=0.4, emit=(1.0, 0.28, 0.05), estr=0.0)
SPRAYW = mat("spray_wash", (0.85, 0.92, 1.0), rough=0.1, emit=(0.70, 0.85, 1.0), estr=0.25, alpha=0.16)
SPRAYR = mat("spray_rinse", (0.65, 0.85, 1.0), rough=0.1, emit=(0.45, 0.75, 1.0), estr=0.25, alpha=0.16)
LED_G  = mat("led_green", (0.1, 0.9, 0.3), emit=(0.1, 1.0, 0.3), estr=6.0)
LED_R  = mat("led_red", (0.9, 0.1, 0.1), emit=(1.0, 0.1, 0.05), estr=6.0)
FLOOR  = mat("studio_floor", (0.78, 0.79, 0.80), rough=0.65)
CUPMATS = [mat("cup_teal", (0.10, 0.45, 0.52), rough=0.28, coat=0.3),
           mat("cup_orange", (0.92, 0.38, 0.12), rough=0.28, coat=0.3),
           mat("cup_cream", (0.92, 0.84, 0.62), rough=0.28, coat=0.3),
           mat("cup_sage", (0.50, 0.64, 0.52), rough=0.28, coat=0.3),
           mat("cup_charcoal", (0.10, 0.11, 0.12), rough=0.28, coat=0.3)]

# ---------------------------------------------------------------- empties
PW = {}   # world position (mm) of every empty / part origin

def E(name, w=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.03
    COLL.objects.link(ob)
    w = Vector(w)
    if parent is not None:
        ob.parent = parent
        ob.location = (w - PW[parent.name]) * MM
    else:
        ob.location = w * MM
    PW[ob.name] = w
    return ob

# ---------------------------------------------------------------- part builder
TMP = bpy.data.meshes.new("_tmp")
ZUP = Vector((0, 0, 1))

def rot_to(d):
    d = Vector(d).normalized()
    if (d - ZUP).length < 1e-9:
        return Matrix.Identity(4)
    if (d + ZUP).length < 1e-9:
        return Matrix.Rotation(math.pi, 4, 'X')
    return ZUP.rotation_difference(d).to_matrix().to_4x4()

AX = {'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1),
      '-X': (-1, 0, 0), '-Y': (0, -1, 0), '-Z': (0, 0, -1)}

class Part:
    """Collects primitives (world mm) into one mesh object."""
    def __init__(s, name, parent=None, origin=None):
        s.name, s.parent = name, parent
        s.o = Vector(origin) if origin is not None else (PW[parent.name].copy() if parent else Vector())
        s.bm = bmesh.new()
        s.mats = []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def _add(s, tb, m, c, R=None):
        T = Matrix.Translation((Vector(c) - s.o) * MM) @ (R or Matrix.Identity(4)) @ Matrix.Scale(MM, 4)
        bmesh.ops.transform(tb, matrix=T, verts=tb.verts[:])
        mi = s._mi(m)
        for f in tb.faces:
            f.material_index = mi
        tb.to_mesh(TMP)
        tb.free()
        s.bm.from_mesh(TMP)
        return s

    def box(s, x0, x1, y0, y1, z0, z1, m, bev=0.8, R=None, c=None):
        """Axis box from world extents. With R, extents are local about c."""
        tb = bmesh.new()
        sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        bmesh.ops.create_cube(tb, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1)))
        if bev > 0:
            b = min(bev, sx / 2.2, sy / 2.2, sz / 2.2)
            bmesh.ops.bevel(tb, geom=tb.verts[:] + tb.edges[:], offset=b, segments=3,
                            affect='EDGES', profile=0.5, clamp_overlap=True)
        cc = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        if R is not None:
            T = Matrix.Translation(cc) ; bmesh.ops.transform(tb, matrix=T, verts=tb.verts[:])
            return s._add(tb, m, c, R)
        return s._add(tb, m, cc)

    def bx(s, c, size, m, bev=0.8, d=None):
        """Box by centre + size (local x,y,z), optionally rotated so local Z -> d."""
        sx, sy, sz = size
        tb = bmesh.new()
        bmesh.ops.create_cube(tb, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1)))
        if bev > 0:
            b = min(bev, sx / 2.2, sy / 2.2, sz / 2.2)
            bmesh.ops.bevel(tb, geom=tb.verts[:] + tb.edges[:], offset=b, segments=3,
                            affect='EDGES', profile=0.5, clamp_overlap=True)
        R = d if isinstance(d, Matrix) else (rot_to(AX.get(d, d)) if d is not None else None)
        return s._add(tb, m, c, R)

    def cyl(s, c, r, h, m, d='Z', seg=32, r2=None):
        tb = bmesh.new()
        bmesh.ops.create_cone(tb, cap_ends=True, cap_tris=False, segments=seg,
                              radius1=r, radius2=(r if r2 is None else r2), depth=h)
        R = d if isinstance(d, Matrix) else rot_to(AX.get(d, d) if isinstance(d, str) else d)
        return s._add(tb, m, c, R)

    def lathe(s, prof, c, m, d='Z', seg=48, closed=False):
        tb = bmesh.new()
        vs = [tb.verts.new((r, 0, z)) for r, z in prof]
        es = [tb.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
        if closed:
            es.append(tb.edges.new((vs[-1], vs[0])))
        bmesh.ops.spin(tb, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1),
                       angle=2 * math.pi, steps=seg, use_duplicate=False)
        bmesh.ops.remove_doubles(tb, verts=tb.verts[:], dist=1e-4)
        bmesh.ops.recalc_face_normals(tb, faces=tb.faces[:])
        R = d if isinstance(d, Matrix) else rot_to(AX.get(d, d) if isinstance(d, str) else d)
        return s._add(tb, m, c, R)

    def prism(s, pts, L, c, m, d='Z'):
        """Extrude 2D polygon (local XY, mm) by L along local Z, starting at c."""
        tb = bmesh.new()
        vs = [tb.verts.new((x, y, 0)) for x, y in pts]
        f = tb.faces.new(vs)
        r = bmesh.ops.extrude_face_region(tb, geom=[f])
        nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(tb, verts=nv, vec=(0, 0, L))
        bmesh.ops.recalc_face_normals(tb, faces=tb.faces[:])
        R = d if isinstance(d, Matrix) else rot_to(AX.get(d, d) if isinstance(d, str) else d)
        return s._add(tb, m, c, R)

    def done(s, smooth=35, wn=True):
        bm = s.bm
        bm.normal_update()
        ca = math.cos(math.radians(smooth))
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            lf = e.link_faces
            if len(lf) != 2 or lf[0].normal.dot(lf[1].normal) < ca:
                e.smooth = False
        me = bpy.data.meshes.new(s.name)
        bm.to_mesh(me)
        bm.free()
        for m in s.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(s.name, me)
        COLL.objects.link(ob)
        if s.parent is not None:
            ob.parent = s.parent
            ob.location = (s.o - PW[s.parent.name]) * MM
        else:
            ob.location = s.o * MM
        PW[ob.name] = s.o.copy()
        if wn:
            mod = ob.modifiers.new("wnorm", 'WEIGHTED_NORMAL')
            mod.keep_sharp = True
        return ob


def cut(ob, cutter_parts):
    """Boolean-difference cutter Parts out of object ob (applied)."""
    cs = []
    for cp in cutter_parts:
        c = cp.done(wn=False)
        c.parent = None
        c.location = cp.o * MM
        cs.append(c)
        mod = ob.modifiers.new("cut", 'BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.object = c
        mod.solver = 'EXACT'
        mod.use_self = True
        mod.use_hole_tolerant = True
    # move the weighted-normal modifier (if any) last
    if "wnorm" in ob.modifiers:
        wn = ob.modifiers["wnorm"]
        ob.modifiers.remove(wn)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    for c in cs:
        bpy.data.meshes.remove(c.data)
    m = ob.modifiers.new("wnorm", 'WEIGHTED_NORMAL')
    m.keep_sharp = True
    return ob


def hose(name, pts, r, m, parent=None, res=4):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r * MM
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    o = PW[parent.name] if parent else Vector()
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = (Vector(p) - o) * MM
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.materials.append(m)
    ob = bpy.data.objects.new(name, cu)
    COLL.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def text(name, body, size, w, m, parent=None, rot=(90, 0, 0), align='CENTER', ext=0.4):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    if FONT:
        cu.font = FONT
    cu.size = size * MM
    cu.extrude = ext * MM
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.materials.append(m)
    ob = bpy.data.objects.new(name, cu)
    COLL.objects.link(ob)
    o = PW[parent.name] if parent else Vector()
    if parent:
        ob.parent = parent
    ob.location = (Vector(w) - o) * MM
    ob.rotation_euler = [math.radians(a) for a in rot]
    PW[ob.name] = Vector(w)
    return ob

# ---------------------------------------------------------------- re-usable components

def tslot_profile(a=30):
    h = a / 2
    k = a / 30
    side = [(h, -h), (h, -4 * k), (h - 2 * k, -4 * k), (h - 2 * k, -7.5 * k), (h - 6 * k, -7.5 * k),
            (h - 8.5 * k, -4.5 * k), (h - 8.5 * k, 4.5 * k), (h - 6 * k, 7.5 * k), (h - 2 * k, 7.5 * k),
            (h - 2 * k, 4 * k), (h, 4 * k)]
    pts = []
    for q in range(4):
        c, s_ = math.cos(q * math.pi / 2), math.sin(q * math.pi / 2)
        pts += [(x * c - y * s_, x * s_ + y * c) for x, y in side]
    return pts

TSLOT = tslot_profile(30)

def extrusion(P, p0, axis, L, a=30):
    """30x30 T-slot aluminium profile from p0 along axis (X/Y/Z) for L mm."""
    P.prism(TSLOT, L, p0, ALU, d=axis)
    # end caps (black)
    end = Vector(p0) + Vector(AX[axis]) * L
    for c in (Vector(p0), end):
        P.bx(c, (a + 0.4, a + 0.4, 1.2), DARK, bev=0.3, d=axis)


def nema17(P, c, d, L=40):
    """NEMA17 stepper (42 sq) + 10:1 planetary gearbox, body from c along d."""
    dv = Vector(AX[d])
    P.bx(c + dv * (L / 2 + 6), (42, 42, L - 12), MOTOR, bev=4, d=d)
    P.bx(c + dv * 3, (42.4, 42.4, 6), ALUD, bev=2.5, d=d)
    P.bx(c + dv * (L - 3), (42.4, 42.4, 6), ALUD, bev=2.5, d=d)
    P.bx(c + dv * (L + 3) + Vector((0, 0, 14)), (12, 8, 6), DARK, bev=0.5, d=d)       # connector
    P.cyl(c - dv * 16, 18, 32, ALUD, d=d)                                              # gearbox
    P.bx(c - dv * 33.5, (42, 42, 3), ALUD, bev=1.5, d=d)                               # gearbox flange
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        off = Matrix.Rotation(0, 3, 'Z')
        q = rot_to(AX[d]).to_3x3() @ Vector((math.cos(a) * 22, math.sin(a) * 22, 0))
        P.cyl(c + dv * L + q, 2.6, 2, STEEL, d=d, seg=12)                              # screws


def pneu_cyl(P, c, d, L, bore=32, ports=True):
    """ISO-15552 / compact profile cylinder body (square tube, caps, tie rods)."""
    dv = Vector(AX[d])
    a = bore + 12
    P.bx(c + dv * (L / 2), (a, a, L - 16), ALU, bev=3, d=d)
    P.bx(c + dv * 5, (a + 2, a + 2, 10), ALUD, bev=3, d=d)
    P.bx(c + dv * (L - 5), (a + 2, a + 2, 10), ALUD, bev=3, d=d)
    R3 = rot_to(AX[d]).to_3x3()
    for i in range(4):
        ang = math.pi / 4 + i * math.pi / 2
        q = R3 @ Vector((math.cos(ang) * a * 0.5, math.sin(ang) * a * 0.5, 0))
        P.cyl(c + dv * (L / 2) + q, 2.2, L + 4, STEEL, d=d, seg=12)
        P.cyl(c + dv * (L + 2.5) + q, 3.4, 3, STEEL, d=d, seg=6)
    if ports:
        side = R3 @ Vector((0, -1, 0))
        for zz in (6, L - 6):
            pc = c + dv * zz + side * (a / 2 + 1)
            P.cyl(pc + side * 4, 5, 8, BRASS, d=side, seg=6)
            P.cyl(pc + side * 11, 5.5, 7, BLUEP, d=side, seg=20)
        # reed switch on a tie-rod
        P.bx(c + dv * (L * 0.3) + R3 @ Vector((a * 0.5 + 1, 0, 0)), (6, 5, 22), RED, bev=1, d=d)


def fitting(P, c, d, m=BLUEP):
    dv = Vector(AX[d]) if isinstance(d, str) else Vector(d)
    P.cyl(c, 4.5, 6, BRASS, d=dv, seg=6)
    P.cyl(c + dv * 6, 5.5, 6, m, d=dv, seg=16)


def flange_bearing(P, c, d, bore=10):
    """KFL-type 2-bolt flange bearing."""
    R3 = rot_to(AX[d]).to_3x3()
    dv = Vector(AX[d])
    P.bx(c, (64, 30, 8), STEEL, bev=6, d=d)
    P.lathe([(bore / 2, -4), (17, -4), (17, 9), (bore / 2 + 3, 12), (bore / 2, 12)], c, STEEL, d=d, closed=True)
    for sx in (-24, 24):
        P.cyl(c + R3 @ Vector((sx, 0, 0)) - dv * 0, 4.5, 11, STEEL, d=d, seg=6)


def pillow(P, c, along='X'):
    """Small pillow-block bearing (SFP-type) holding a shaft along 'along'."""
    P.box(c[0] - 18, c[0] + 18, c[1] - 8, c[1] + 8, c[2] - 16, c[2] - 10, STEEL, bev=1.5)
    P.cyl(c, 11, 12, STEEL, d=along)
    P.cyl(c, 7.5, 13, DARK, d=along)


def mgn12_rail(P, x0, x1, y, z):
    P.box(x0, x1, y - 6, y + 6, z, z + 8, SS, bev=0.6)
    n = int((x1 - x0) // 25)
    for i in range(n):
        P.cyl((x0 + 12.5 + i * 25, y, z + 8.05), 3.2, 0.3, DARK, seg=12)


def mgn12_block(P, x, y, z):
    P.box(x - 17, x + 17, y - 13.5, y + 13.5, z + 3, z + 13, SS, bev=1)
    P.box(x - 20, x - 17, y - 12.5, y + 12.5, z + 3.5, z + 12, RED, bev=0.6)
    P.box(x + 17, x + 20, y - 12.5, y + 12.5, z + 3.5, z + 12, RED, bev=0.6)
    P.cyl((x - 21, y, z + 8), 1.5, 3, BRASS, d='X', seg=8)


# ======================================================================
#                              GROUPS (explode roots)
# ======================================================================
CTRL = E("CTRL_explode", (0, 0, 0))
CTRL["explode"] = 0.0
CTRL["cut"] = 0.0
CTRL.empty_display_size = 0.15

EXPLODE = {}   # name -> (offset mm, start)
def G(name, off=(0, 0, 0), start=0.0, cut=None):
    g = E(name)
    EXPLODE[g.name] = (Vector(off), start, cut)
    return g

G_frame  = G("G_frame")
G_lid    = G("G_lid",     (0, 0, 700), 0.00)
G_sideL  = G("G_sideL",   (-760, 200, 0), 0.02)
G_sideR  = G("G_sideR",   (760, 200, 0), 0.02)
G_back   = G("G_back",    (0, 700, 0), 0.04)
G_front  = G("G_front",   (0, 0, 0), 0.0, cut=(0, -40, -980))
G_disp   = G("G_disp",    (200, 0, 420), 0.08)
G_tunnel = G("G_tunnel",  (0, 80, 330), 0.10)
G_dry    = G("G_dry",     (-60, 200, 560), 0.12)
G_wash   = G("G_wash",    (0, 220, 170), 0.16)
G_uv     = G("G_uv",      (0, 220, 170), 0.16)
G_in     = G("G_in",      (-460, -250, 80), 0.18)
G_out    = G("G_out",     (460, -250, 80), 0.18)
G_beam   = G("G_beam",    (0, -520, -30), 0.22)
G_util   = G("G_util",    (0, -900, 0), 0.24)
G_lift   = G("G_lift",    (0, -300, -40), 0.28)
G_rails  = G("G_rails",   (0, 0, 40), 0.30)
G_cups   = G("G_cups")

# ======================================================================
# 1. FRAME - 30x30 T-slot extrusion skeleton, mid deck, feet
# ======================================================================
def build_frame():
    P = Part("frame_extrusions", G_frame)
    xs, ys = (17, W - 17), (17, D - 17)
    for x in xs:
        for y in ys:
            extrusion(P, (x, y, 52), 'Z', 820)
    for z in (67, 281, 857):
        for y in ys:
            extrusion(P, (32, y, z), 'X', W - 64)
        for x in xs:
            extrusion(P, (x, 32, z), 'Y', D - 64)
    extrusion(P, (470, D - 17, 82), 'Z', 760)            # back mid post
    extrusion(P, (32, D - 17, 560), 'X', W - 64)        # back rail under the gearmotors
    # corner brackets
    for x in xs:
        for y in ys:
            for z in (82, 296, 842):
                sx = 1 if x < W / 2 else -1
                P.box(x + sx * 15, x + sx * 35, y - 12, y + 12, z, z + 4, ALUD, bev=0.8)
    P.done()

    P = Part("mid_deck_plate", G_frame)
    P.box(32, W - 32, 32, D - 32, 290, 296, SSB, bev=0.6)
    P.done()
    P = Part("base_tray", G_frame)
    P.box(32, W - 32, 32, D - 32, 80, 84, SSB, bev=0.6)
    P.done()

    P = Part("levelling_feet", G_frame)
    for x in (40, W - 40):
        for y in (40, D - 40):
            P.cyl((x, y, 46), 6, 18, STEEL, seg=16)
            P.cyl((x, y, 38), 9, 5, STEEL, seg=6)
            P.lathe([(0, 0), (22, 0), (22, 6), (16, 12), (8, 14), (0, 14)], (x, y, 0), RUBBER)
            P.cyl((x, y, 52), 13, 4, ALUD, seg=24)
    P.done()

    # rail stands for the MGN12 guides + walking-beam cylinder bracket
    P = Part("guide_stands", G_frame)
    for x in (242, 440, 640):
        for y in YF:
            z0 = 424 if 252 < x < 668 else 296
            P.box(x - 10, x + 10, y - 9, y + 9, z0, 466, SS, bev=1)
            P.box(x - 18, x + 18, y - 14, y + 14, z0, z0 + 5, SS, bev=1)
    P.done()

# ======================================================================
# 2. SHELL - white powder-coated skins, lid with drop recess, front
# ======================================================================
def build_shell():
    # ---- lid with drop recess + tower hole
    P = Part("lid", G_lid)
    P.box(0, W, 0, D, 888, 900, WHITE, bev=3)
    lid = P.done()
    c1 = Part("cut_recess", origin=(200, 190, 880)); c1.box(92, 308, 82, 298, 850, 920, WHITE, bev=6)
    c2 = Part("cut_tower", origin=(720, 190, 880)); c2.cyl((720, 190, 894), 55, 60, WHITE, seg=64)
    cut(lid, [c1, c2])

    P = Part("drop_recess_tray", G_lid)
    P.box(92, 308, 82, 85, 862, 899, SSB, bev=0.5)
    P.box(92, 308, 295, 298, 862, 899, SSB, bev=0.5)
    P.box(92, 95, 82, 298, 862, 899, SSB, bev=0.5)
    P.box(305, 308, 82, 298, 862, 899, SSB, bev=0.5)
    P.box(92, 308, 82, 298, 860, 864, SSB, bev=0.5)
    tray = P.done()
    cuts = []
    g = Part("cut_grill", origin=(200, 190, 862))
    for i in range(-8, 9):
        x = 200 + i * 11
        if abs(i) <= 5:
            g.box(x - 2.5, x + 2.5, 92, 125, 850, 880, WHITE, bev=0)
            g.box(x - 2.5, x + 2.5, 255, 288, 850, 880, WHITE, bev=0)
        else:
            g.box(x - 2.5, x + 2.5, 92, 288, 850, 880, WHITE, bev=0)
    g.cyl((200, 190, 862), 50, 30, WHITE, seg=64)
    cut(tray, [g])
    P = Part("drop_funnel", G_lid)
    P.lathe([(49, 0), (51, 0), (78, 22), (76, 22), (49, 2)], (200, 190, 838), SS, seg=64, closed=True)
    P.done()
    text("lid_drop_label", "DROP USED CUP", 9, (200, 76, 900.6), GREEN, G_lid, rot=(0, 0, 0))
    text("lid_take_label", "TAKE FRESH CUP", 9, (720, 112, 900.6), GREEN, G_lid, rot=(0, 0, 0))

    # ---- side panels with louvres
    for side, g, x0 in (("L", G_sideL, 0), ("R", G_sideR, W - 2)):
        P = Part(f"side_panel_{side}", g)
        P.box(x0, x0 + 2, 0, D, 40, 888, WHITE, bev=0.8)
        sp = P.done()
        cc = Part(f"cut_louvre_{side}", origin=(x0, 190, 150))
        for i in range(8):
            z = 110 + i * 18
            cc.box(x0 - 5, x0 + 7, 120, 260, z, z + 6, WHITE, bev=0)
        cut(sp, [cc])
    # ---- back panel with service ports
    P = Part("back_panel", G_back)
    P.box(0, W, D - 2, D, 40, 888, WHITE, bev=0.8)
    P.done()
    P = Part("back_ports", G_back)
    for i, (x, m) in enumerate(((120, BLUEP), (170, RED), (220, GREYP))):
        P.cyl((x, D + 6, 150), 9, 12, BRASS, d='Y', seg=6)
        P.cyl((x, D + 14, 150), 10, 6, m, d='Y', seg=24)
    P.bx((300, D + 4, 150), (60, 8, 40), DARK, bev=2, d='Y')          # IEC power inlet + switch
    P.bx((300, D + 8.5, 150), (14, 2, 10), RED, bev=0.5, d='Y')
    P.done()
    # ---- plinth
    P = Part("plinth", G_frame)
    P.box(20, W - 20, 20, D - 20, 26, 40, GREYP, bev=1.5)
    P.done()

    # ---- front (cut-away group)
    P = Part("front_lower_door", G_front)
    P.box(2, W - 2, 0, 2, 40, 300, WHITE, bev=0.8)
    P.box(380, 520, -6, 0, 248, 262, ALUD, bev=3)                     # handle
    P.done()
    P = Part("front_upper_panel", G_front)
    P.box(2, W - 2, 0, 2, 302, 888, WHITE, bev=0.8)
    up = P.done()
    cw = Part("cut_window", origin=(440, 0, 600))
    cw.box(140, 660, -5, 6, 470, 800, WHITE, bev=12)
    cut(up, [cw])
    P = Part("front_window", G_front)
    P.box(140, 660, 1.0, 3.0, 470, 800, SMOKE, bev=10)
    P.done()
    text("brand_reenvo", "reenvo", 46, (100, -0.6, 850), GREEN, G_front, align='LEFT', ext=1.0)
    text("brand_sub", "Smart Hygiene", 16, (300, -0.6, 846), GREYP, G_front, align='LEFT', ext=0.6)
    text("brand_flow", "LEFT  ·  USED   →   INTERNAL WASH CYCLE   →   RIGHT  ·  FRESH",
         13, (450, -0.6, 440), GREYP, G_front, ext=0.5)
    P = Part("hmi_bezel", G_front)
    P.box(700, 870, -8, 0, 330, 420, DARK, bev=4)
    P.done()
    P = Part("hmi_screen", G_front)
    P.box(708, 862, -8.6, -7.6, 338, 412, SCREEN, bev=1)
    P.done()
    text("hmi_text", "CYCLE 12 s  ·  85 °C  ·  UV OK", 7, (785, -9.2, 376), WHITE2, G_front, ext=0.2)
    P = Part("status_leds", G_front)
    P.cyl((690, -1, 400), 3, 3, LED_G, d='Y', seg=16)
    P.cyl((690, -1, 388), 3, 3, LED_R, d='Y', seg=16)
    P.done()

# ======================================================================
# 3. WET TUNNEL - 316 hood, back wall, end walls, sump, curtains
# ======================================================================
def build_tunnel():
    P = Part("tunnel_hood", G_tunnel)
    P.box(258, 662, 60, 320, 726, 730, SS, bev=0.6)
    P.box(258, 662, 316, 320, 432, 726, SSB, bev=0.4)          # back wall
    P.box(258, 662, 60, 64, 700, 726, SS, bev=0.4)             # front upper lip
    hood = P.done()
    for x0, nm in ((258, "L"), (658, "R")):
        P = Part(f"tunnel_end_{nm}", G_tunnel)
        P.box(x0, x0 + 4, 60, 320, 432, 726, SS, bev=0.4)
        ew = P.done()
        cc = Part(f"cut_end_{nm}", origin=(x0, YC, 550))
        cc.box(x0 - 5, x0 + 9, YC - 50, YC + 50, 488, 606, WHITE, bev=8)        # cup port
        cc.box(x0 - 5, x0 + 9, YF[0] - 16, YF[1] + 16, 452, 562, WHITE, bev=4)  # beam / finger passage (fingers swing up)
        cut(ew, [cc])
    # sump: sloped floor, lip walls, drain, spindle seal bosses
    P = Part("sump_tray", G_tunnel)
    P.box(258, 662, 60, 320, 420, 424, SS, bev=0.5)
    P.box(258, 662, 60, 63, 424, 452, SS, bev=0.5)
    P.lathe([(0, 0), (30, 0), (30, 3), (14, -20), (14, -40), (0, -40)], (460, 110, 420), SS, seg=32)
    for x in XS[1:5]:
        P.lathe([(9, 0), (16, 0), (16, 14), (9, 14)], (x, YC, 424), SS, seg=32, closed=True)
        P.lathe([(8.2, 0), (10, 0), (10, 16), (8.2, 16)], (x, YC, 424), DARK, seg=32, closed=True)  # lip seal
    P.done()
    # PVC strip curtains between stations
    P = Part("strip_curtains", G_tunnel)
    for x in (356, 460, 564):
        for i in range(12):
            y = 66 + i * 20.8
            P.box(x - 0.8, x + 0.8, y, y + 19, 604, 726, CURT, bev=0.3)
    P.done()
    P = Part("curtain_rods", G_tunnel)
    for x in (356, 460, 564):
        P.cyl((x, 190, 722), 3, 256, SS, d='Y', seg=16)
    P.done()
    # tunnel LED strip (service light)
    P = Part("tunnel_light", G_tunnel)
    P.box(270, 650, 300, 312, 716, 724, ALUD, bev=1)
    P.done()

# ======================================================================
# 4. RAILS + cup side guides
# ======================================================================
def build_rails():
    P = Part("rails_cup_316", G_rails)
    for y0, y1 in ((YC - 44, YC - 34), (YC + 34, YC + 44)):
        P.box(150, 770, y0, y1, ZR - 6, ZR, SS, bev=1.2)
    for yy in (YC - 39, YC + 39):
        P.box(457, 463, yy - 3, yy + 3, 424, ZR - 6, SS, bev=1)          # mid post (between carriage blocks)
        for xp in (214, 740):                                             # posts to mid deck under the flip stations
            P.box(xp, xp + 6, yy - 3, yy + 3, 296, ZR - 6, SS, bev=1)
            P.box(xp - 6, xp + 12, yy - 8, yy + 8, 296, 300, SS, bev=0.8)
        for x0 in (262, 646):                                             # hangers welded to tunnel end walls
            P.box(x0, x0 + 12, yy - 5, yy + 5, ZR - 12, ZR - 6, SS, bev=1)
    P.done()
    P = Part("rails_side_guides", G_rails)
    for y in (YC - 52, YC + 52):
        P.cyl((460, y, 566), 4, 400, SS, d='X', seg=20)
        for x in (276, 644):
            P.box(x - 4, x + 4, y - 4 if y > YC else y - 30, y + 30 if y > YC else y + 4, 562, 570, SS, bev=1)
    P.done()

# ======================================================================
# 5. WALKING BEAM - carriage, finger shafts, rotary actuators, drive cyl
# ======================================================================
BEAM = {}
def build_beam():
    P = Part("mgn12_guides", G_beam)
    for y in YF:
        mgn12_rail(P, 230, 660, y, 466)
    P.done()
    # drive cylinder (fixed) behind tunnel back wall, rod pointing -X
    P = Part("beam_drive_cylinder_32x125", G_beam)
    pneu_cyl(P, Vector((415, 345, 480)), '-X', 180, bore=32)   # adjustable air cushions both ends
    P.box(408, 428, 330, 362, 440, 458, ALUD, bev=1)          # foot mount
    P.box(408, 428, 360, 366, 440, 500, ALUD, bev=1)
    P.done()

    car = E("beam_carriage", (0, 0, 0), G_beam)
    BEAM['car'] = car
    P = Part("beam_carriage_frame", car)
    for y in YF:
        P.box(70, 600, y - 10, y + 10, 479, 487, SS, bev=1)     # carriage bars
        for x in (262, 500):
            mgn12_block(P, x, y, 466)
        for x in (90, 330, 590):
            pillow(P, (x, y, ZF), 'X')
            P.box(x - 6, x + 6, y - 10, y + 10, 487, 496, SS, bev=0.8)
    P.box(70, 90, YF[0] - 10, 362, 452, 462, SS, bev=1)          # tie bar under rails
    for y in YF:
        P.box(70, 90, y - 10, y + 10, 462, 479, SS, bev=1)
    P.box(70, 90, 330, 362, 462, 500, SS, bev=1)                  # rod bracket
    P.done()
    P = Part("beam_rod_32", car)
    P.cyl((170, 345, 480), 6, 140, SS, d='X', seg=24)            # piston rod (moves w/ carriage)
    P.lathe([(0, 0), (11, 0), (11, 18), (6, 24), (0, 24)], (82, 345, 480), STEEL, d='X')   # rod-eye
    P.cyl((86, 345, 480), 4, 40, STEEL, d='Y', seg=16)           # clevis pin
    P.done()
    # rotary actuators at left end
    P = Part("finger_rotary_actuators", car)
    for y in YF:
        P.box(36, 64, y - 10, y + 10, 487, 499, ALU, bev=2)          # mount on carriage bar
        P.cyl((50, y, ZF), 11, 28, ALUD, d='X', seg=32)               # Ø22 rotary vane actuator
        P.cyl((50, y, ZF), 11.5, 4, ALU, d='X', seg=32)
        sg = -1 if y < YC else 1
        fitting(P, Vector((30, y + 5, ZF)), (-1, 0, 0))
        fitting(P, Vector((30, y - 5, ZF)), (-1, 0, 0))
    P.done()
    # finger shafts (rotate about X)
    for k, y in enumerate(YF):
        sh = E(f"finger_shaft_{'F' if k == 0 else 'B'}", (0, y, ZF), car)
        BEAM[f"sh{k}"] = sh
        P = Part(f"finger_shaft_{'F' if k == 0 else 'B'}_body", sh)
        P.cyl((330, y, ZF), 6, 530, SS, d='X', seg=24)
        sgn = 1 if k == 0 else -1
        for i in range(5):
            x = XS[i] - 52
            P.box(x - 9, x + 9, y - 10, y + 10, ZF - 9, ZF + 9, SS, bev=1.5)      # clamp hub
            yt = YC - sgn * 22
            P.box(x - 4, x + 4, min(y, yt), max(y, yt), ZF - 6, ZF + 6, SS, bev=1.5)  # finger
            py0, py1 = (yt - 12, yt) if k == 0 else (yt, yt + 12)
            P.box(x + 4, x + 7, py0, py1, ZF - 7, ZF + 7, PEEK, bev=1)              # PEEK push pad
            P.cyl((x, y, ZF), 2.5, 22, STEEL, d='Z', seg=8)                     # clamp screw
        P.done()

# ======================================================================
# 6. SPINDLE LIFTS x4 - guided cylinders under mid deck, spindles, heads
# ======================================================================
LIFTS = []
SPRAY = []
def build_lifts():
    for s in range(1, 5):
        x = XS[s]
        P = Part(f"lift{s}_guided_cylinder_25x100", G_lift)
        pneu_cyl(P, Vector((x, YC, 285)), '-Z', 100, bore=25)
        P.box(x - 30, x + 30, YC - 30, YC + 30, 284, 290, ALUD, bev=1)   # mount flange
        for dy in (-24, 24):
            P.lathe([(5, 0), (9, 0), (9, 18), (5, 18)], (x, YC + dy, 272), STEEL, seg=24, closed=True)  # linear bushings
        P.done()
        lf = E(f"lift{s}", (x, YC, 0), G_lift)
        LIFTS.append(lf)
        P = Part(f"lift{s}_spindle", lf)
        P.cyl((x, YC, 296), 6, 30, SS, seg=24)                    # rod
        P.box(x - 34, x + 34, YC - 12, YC + 12, 300, 310, SS, bev=1.5)  # guide plate
        for dy in (-24, 24):
            P.cyl((x, YC + dy, 255), 5, 110, SS, seg=20)          # guide rods
            P.cyl((x, YC + dy, 199), 8, 6, STEEL, seg=20)         # stop collar
        P.lathe([(0, 0), (11, 0), (11, 8), (8, 12), (8, 18), (0, 18)], (x, YC, 310), SS, seg=32)  # rotary union
        fitting(P, Vector((x + 11, YC, 318)), 'X', BRASS)
        P.cyl((x, YC, 390), 8, 150, SS, seg=32)                   # hollow spindle Ø16
        if s in (1, 2):                                            # spray ball heads
            P.lathe([(8, 0), (8, 4), (11, 8), (12, 12), (9, 17), (4, 19), (0, 19)], (x, YC, 461), SS, seg=32)
            for i in range(10):
                a = i * 2 * math.pi / 10
                P.cyl((x + 11.2 * math.cos(a), YC + 11.2 * math.sin(a), 472), 1.4, 1.5, DARK,
                      d=(math.cos(a), math.sin(a), 0.6), seg=8)
            P.cyl((x, YC, 480.2), 1.5, 1, DARK, seg=8)
        elif s == 3:                                               # UV-C LED rod in quartz sleeve
            P.lathe([(8, 0), (10, 0), (10, 6), (8, 6)], (x, YC, 462), SS, seg=32, closed=True)
            P.done()
            P = Part("lift3_uv_rod", lf)
            P.lathe([(7, 0), (7, 70), (5, 76), (0, 77)], (x, YC, 401), UVLED, seg=32)
        else:                                                      # dry: air nozzle
            P.lathe([(8, 0), (10, 4), (10, 14), (6, 18), (0, 18)], (x, YC, 462), ALU, seg=32)
            for i in range(6):
                a = i * math.pi / 3
                P.box(x + 9.5 * math.cos(a) - 1, x + 9.5 * math.cos(a) + 1, YC + 9.5 * math.sin(a) - 1,
                      YC + 9.5 * math.sin(a) + 1, 466, 476, DARK, bev=0)
        P.done()
        # supply hose loop from union down into the bay
        hose(f"lift{s}_supply_hose", [(x + 23, YC, 318), (x + 50, YC, 300), (x + 56, YC - 40, 240),
                                     (x + 40, YC - 70, 200)], 5, HOSE, lf)

# ======================================================================
# 7. WASH / RINSE spray manifolds (stations 1, 2)
# ======================================================================
def spray_cone(name, base, dvec, L, r, m, parent):
    P = Part(name, parent, origin=base)
    P.lathe([(0.5, 0), (r, L), (r * 0.6, L * 1.02), (0, L)], base, m, d=dvec, seg=24)
    ob = P.done(wn=False)
    SPRAY.append(ob)
    return ob

def build_wash():
    for s, mspray in ((1, SPRAYW), (2, SPRAYR)):
        x = XS[s]
        P = Part(f"spray_risers_st{s}", G_wash)
        for y, sgn in ((105, 1), (275, -1)):
            P.cyl((x, y, 560), 6, 260, SS, seg=24)                     # Ø12 riser
            P.lathe([(6, 0), (12, 0), (12, 3), (8, 5), (6, 5)], (x, y, 432), SS, seg=32, closed=True)  # bulkhead
            for z in (520, 552, 584):
                P.cyl((x, y + sgn * 8, z), 4.5, 10, SS, d='Y', seg=6)     # nozzle body (hex)
                P.lathe([(0, 0), (4, 0), (3.2, 6), (0, 6)], (x, y + sgn * 13, z), BRASS, d=(0, sgn, 0), seg=16)
        # overhead manifold + tri-clamp
        P.cyl((x, YC, 700), 6, 230, SS, d='Y', seg=24)
        P.cyl((x, YC, 676), 5, 48, SS, seg=24)
        P.lathe([(0, 0), (9, 0), (9, 6), (0, 10)], (x, YC, 646), BRASS, d='-Z', seg=24)
        P.lathe([(6, 0), (16, 0), (16, 6), (6, 6)], (x, 300, 700), SS, d='Y', seg=32, closed=True)  # tri-clamp ferrule
        P.lathe([(14, -1), (19, -1), (19, 8), (14, 8)], (x, 300, 700), STEEL, d='Y', seg=32, closed=True)
        P.done()
        P = Part(f"supply_pipes_st{s}", G_wash)
        P.cyl((x, 105, 410), 6, 30, SS, seg=24)
        P.cyl((x, 275, 410), 6, 30, SS, seg=24)
        P.done()
        for y, sgn in ((105, 1), (275, -1)):
            for z in (520, 552, 584):
                spray_cone(f"spray_st{s}_{y}_{z}", Vector((x, y + sgn * 19, z)), (0, sgn, 0.0),
                           max(30, abs(YC - y) - 42), 14, mspray, G_wash)
        spray_cone(f"spray_st{s}_top", Vector((x, YC, 640)), (0, 0, -1), 46, 26, mspray, G_wash)
    # wash/rinse supply hoses to bay
    hose("hose_wash_supply", [(XS[1], 105, 396), (XS[1], 100, 330), (500, 120, 270), (515, 110, 250)], 7, HOSE, G_wash)
    hose("hose_rinse_supply", [(XS[2], 275, 396), (XS[2], 280, 330), (380, 300, 260), (300, 290, 236)], 7, HOSE, G_wash)

# ======================================================================
# 8. UV-C station (3)
# ======================================================================
UV = {}
def build_uv():
    x = XS[3]
    P = Part("uvc_led_bars", G_uv)
    for y, sgn in ((110, 1), (270, -1)):
        P.box(x - 30, x + 30, y - sgn * 4 - 3, y - sgn * 4 + 3, 504, 596, ALUD, bev=1)    # PCB carrier
        for i in range(9):                                                              # heat-sink fins
            yy = y - sgn * (8 + i * 2.6)
            P.box(x - 30, x + 30, yy - 0.6, yy + 0.6, 504, 596, ALU, bev=0.2)
        P.box(x - 34, x + 34, y - 14, y + 14, 498, 504, ALUD, bev=1)
        P.box(x - 34, x + 34, y - 14, y + 14, 596, 602, ALUD, bev=1)
        P.cyl((x, y, 640), 5, 76, DARK, seg=16)                                        # cable conduit
    P.done()
    P = Part("uvc_led_emitters", G_uv)
    for y, sgn in ((110, 1), (270, -1)):
        P.box(x - 26, x + 26, y - 0.5, y + 0.5, 508, 592, PCB, bev=0)
        for i in range(6):
            for j in range(2):
                P.box(x - 14 + j * 28 - 3.5, x - 14 + j * 28 + 3.5, y + sgn * 0.5, y + sgn * 2.5,
                      516 + i * 14 - 3.5, 516 + i * 14 + 3.5, UVLED, bev=0.6)
    UV['leds'] = P.done()
    P = Part("uvc_reflectors", G_uv)
    for sx in (-1, 1):
        P.box(x + sx * 50 - 0.8, x + sx * 50 + 0.8, 112, 268, 604, 700, SS, bev=0.3)     # light baffles
    P.box(x - 50, x + 50, 112, 268, 700, 702, SS, bev=0.3)
    P.done()
    text("uv_warning", "UV-C", 10, (x, 63.5, 660), YELLOW, G_uv, ext=0.3)
    lamp = bpy.data.lights.new("uv_glow", 'POINT')
    lamp.color = (0.55, 0.3, 1.0)
    lamp.energy = 0.0
    lamp.shadow_soft_size = 0.03
    lo = bpy.data.objects.new("uv_glow", lamp)
    COLL.objects.link(lo)
    lo.parent = G_uv
    lo.location = Vector((x, YC, 560)) * MM
    UV['lamp'] = lamp

# ======================================================================
# 9. DRYER station (4) - air knives, ducts, heater, HEPA, EC blower
# ======================================================================
def build_dry():
    x = XS[4]
    P = Part("air_knives", G_dry)
    for y, sgn in ((112, 1), (268, -1)):
        P.box(x - 22, x + 22, y - 10, y + 10, 500, 600, ALU, bev=2)
        P.box(x - 1, x + 1, y + sgn * 10, y + sgn * 10.6, 506, 594, DARK, bev=0)        # slot nozzle
        P.box(x - 16, x + 16, y - 9, y + 9, 600, 740, ALU, bev=2)                       # duct riser
    P.box(x - 20, x + 20, 103, 277, 740, 770, ALU, bev=2)                                # plenum
    P.done()
    P = Part("dryer_heater_duct", G_dry)
    P.box(x - 60, x + 40, 160, 220, 770, 810, SSB, bev=2)
    P.done()
    P = Part("dryer_heater_coil", G_dry)
    for i in range(7):
        P.cyl((x - 50 + i * 13, 190, 790), 2, 56, HEAT, d='Y', seg=12)
    P.done()
    P = Part("hepa_h13_box", G_dry)
    P.box(x - 170, x - 60, 140, 240, 770, 830, WHITE2, bev=2)
    P.box(x - 168, x - 62, 139, 141, 772, 828, ALUD, bev=0.5)
    for i in range(20):
        xx = x - 165 + i * 5
        P.box(xx - 0.4, xx + 0.4, 136, 140, 774, 826, HEPA, bev=0)            # pleats
    P.done()
    text("hepa_label", "H13", 9, (x - 115, 138.5, 800), GREYP, G_dry, ext=0.2)
    P = Part("ec_blower", G_dry)
    P.lathe([(0, 0), (48, 0), (52, 6), (52, 54), (48, 60), (0, 60)], (x - 250, 190, 770), WHITE2, d='Z', seg=48)   # volute
    P.box(x - 250, x - 170, 160, 220, 774, 820, WHITE2, bev=4)                     # outlet
    P.lathe([(0, 0), (30, 0), (30, 30), (26, 34), (0, 34)], (x - 250, 190, 830), MOTOR, seg=32)   # EC motor
    P.cyl((x - 250, 190, 866), 8, 6, ALUD, seg=24)
    P.bx(Vector((x - 220, 190, 846)), (24, 18, 12), DARK, bev=2)
    P.done()

# ======================================================================
# 10. FLIP WHEELS (infeed / outfeed) - shared pocket design
# ======================================================================
FLIP = {}
def flip_pocket(pv, WX, tag, outfeed):
    """Pocket built pointing +Z (pivot rotation 0). Local hub = (WX, ARM_Y, WZ).
    Everything that sweeps past the walking-beam fingers stays above local z 66 / outside the
    finger bands; the cup rim is carried by the fixed rails at the bottom (3 mm radial float)."""
    yb = ARM_Y
    P = Part(f"{tag}_flip_arm", pv)
    P.cyl((WX, yb, WZ), 32, 10, SS, d='Y', seg=48)                       # hub disc
    P.box(WX - 12, WX + 12, yb - 5, yb + 5, WZ, WZ + 112, SS, bev=2)     # arm 24x10 (torque ~0.3 N.m)
    P.box(WX - 40, WX + 40, yb - 5, yb + 5, WZ + 96, WZ + 112, SS, bev=3)
    P.cyl((WX, yb + 22, WZ), 5, 50, SS, d='Y', seg=24)                   # shaft Ø10
    P.lathe([(0, 0), (12, 0), (12, 22), (0, 22)], (WX, yb + 25, WZ), ALU, d='Y', seg=32)  # jaw coupling
    P.box(WX - 8, WX + 8, YC - 40, yb - 5, WZ + 20, WZ + 25, PEEK, bev=1)  # seat rib (PEEK)
    P.box(WX - 26, WX + 26, YC + 20, YC + 30, WZ + 20, WZ + 25, PEEK, bev=1)
    # rigid slat (silicone-lined) on the driving side
    sx = 1 if not outfeed else -1      # infeed: trailing slat local +x; outfeed: leading slat local -x
    x0, x1 = sorted((WX + sx * 41, WX + sx * 44))
    P.box(x0, x1, YC - 30, YC + 46, WZ + 26, WZ + 92, PEEK, bev=1.2)
    P.box(x0, x1, YC + 40, yb - 5, WZ + 26, WZ + 66, PEEK, bev=1.2)      # web to arm (kept low: clears raised fingers)
    g0, g1 = sorted((WX, WX + sx * 44))
    P.box(g0, g1, yb - 5, yb + 5, WZ + 26, WZ + 40, SS, bev=1.5)         # gusset in the arm plane carries the slat
    P.done()
    P = Part(f"{tag}_slat_liner", pv)
    l0, l1 = sorted((WX + sx * 39, WX + sx * 41))
    P.box(l0, l1, YC - 26, YC + 40, WZ + 34, WZ + 90, SILI, bev=0.5)
    P.done()
    # retention gate on the other side: swing gate on a RADIAL hinge pin just inside the arm.
    # It opens sideways along the arm plane, so it never sweeps into the cup path or the fingers.
    hx = WX - sx * 36                  # pad bears on the cup wall: spring-loaded clamp gate
    yh = yb - 11
    fl = E(f"{tag}_flap", (hx, yh, WZ + 50), pv)
    P = Part(f"{tag}_flap_body", fl)
    P.box(hx - 2, hx + 2, YC - 6, yh - 4, WZ + 42, WZ + 60, PEEK, bev=0.8)            # gate plate
    p0, p1 = sorted((hx + sx * 2, hx + sx * 4))
    P.box(p0, p1, YC - 4, YC + 50, WZ + 45, WZ + 57, SILI, bev=0.5)                   # silicone pad
    P.cyl((hx, yh, WZ + 48), 4, 12, SS, d='Z', seg=20)                                 # knuckle
    P.box(hx - 1.5, hx + 1.5, yh - 5, yh - 2, WZ + 42, WZ + 54, PEEK, bev=0.4)          # web
    if not outfeed:
        P.box(min(hx, hx + 16), max(hx, hx + 16), yh - 2, yh + 2, WZ + 42, WZ + 45, SS, bev=0.6)   # cam lever
        P.cyl((hx + 16, yh, WZ + 49), 5, 6, DARK, d='Z', seg=24)                                    # follower roller
    P.done()
    P = Part(f"{tag}_hinge_bosses", pv)
    P.cyl((hx, yh, WZ + 49), 2, 26, SS, d='Z', seg=12)                                  # hinge pin
    for z0, z1 in ((WZ + 36, WZ + 41), (WZ + 57, WZ + 62)):
        P.box(hx - 5, hx + 5, yh - 4, yh + 4, z0, z1, SS, bev=0.8)
        b0, b1 = sorted((hx, WX - sx * 10))
        P.box(b0, b1, yh, yb - 3, z0, z1, SS, bev=0.8)                                  # bracket to arm
    P.lathe([(4.5, 0), (6.5, 0), (6.5, 2.5), (4.5, 2.5)], (hx, yh, WZ + 54.5), STEEL, d='Z', seg=16, closed=True)  # torsion spring
    P.done()
    return fl


def flip_drive(g, WX, tag):
    """Fixed: NEMA17 gearmotor on back frame, flange bearing, home sensor."""
    P = Part(f"{tag}_gearmotor_nema17_10to1", g)
    nema17(P, Vector((WX, 334, WZ)), 'Y', 40)
    P.box(WX - 34, WX + 34, 314, 318, WZ - 34, WZ + 34, ALU, bev=1.5)       # motor plate
    P.box(WX - 34, WX + 34, 318, D - 32, WZ - 45, WZ - 39, ALU, bev=1)      # bracket to back rail
    P.box(WX - 34, WX + 34, 314, 318, WZ - 45, WZ - 34, ALU, bev=1)
    P.done()
    P = Part(f"{tag}_flange_bearing", g)
    flange_bearing(P, Vector((WX, 300, WZ)), '-Y')
    P.box(WX - 40, WX + 40, 304, 308, WZ - 20, WZ + 20, ALU, bev=1.5)
    P.box(WX - 40, WX + 40, 304, 314, WZ - 24, WZ - 20, ALU, bev=1)
    P.done()
    P = Part(f"{tag}_home_sensor_M8", g)
    P.cyl((WX + 44, 290, WZ + 26), 4, 28, STEEL, d='Y', seg=16)
    P.cyl((WX + 44, 304, WZ + 26), 4.2, 4, DARK, d='Y', seg=16)
    P.box(WX + 36, WX + 52, 300, 306, WZ + 18, WZ + 34, ALU, bev=1)
    P.done()


def build_infeed():
    WX = XS[0]
    flip_drive(G_in, WX, "in")
    pv = E("in_flip_pivot", (WX, ARM_Y, WZ), G_in)
    fl = flip_pocket(pv, WX, "in", outfeed=False)
    FLIP['in'], FLIP['in_flap'] = pv, fl
    # fixed cam that opens the flap at the bottom position
    P = Part("in_flap_cam", G_in)                      # pushes the follower when the pocket is at the bottom
    P.box(WX + 26, WX + 31, ARM_Y + 3, ARM_Y + 17, WZ - 64, WZ - 46, SS, bev=1)      # cam block (roller rides its face)
    P.box(WX + 26, WX + 58, ARM_Y + 13, ARM_Y + 17, WZ - 68, WZ - 42, SS, bev=0.5)   # bracket bolted to tunnel end wall
    P.done()
    # chute, gate solenoids, IR through-beam
    P = Part("in_chute", G_in)
    P.lathe([(48, 0), (50, 0), (50, 92), (48, 92)], (WX, YC, 746), SS, seg=64, closed=True)
    P.lathe([(50, 0), (58, 0), (58, 4), (50, 4)], (WX, YC, 834), SS, seg=64, closed=True)
    P.done()
    P = Part("in_chute_brackets", G_in)
    for sx in (-1, 1):
        P.box(WX + sx * 50, WX + sx * 64, YC - 8, YC + 8, 780, 790, SS, bev=1)
        P.box(WX + sx * 60, WX + sx * 64, YC - 8, YC + 8, 780, 856, SS, bev=1)
    P.done()
    for k, y in enumerate((YC - 52, YC + 52)):
        sgn = -1 if k == 0 else 1
        P = Part(f"in_gate_solenoid_{k}", G_in)
        P.box(WX - 14, WX + 14, y + sgn * 8, y + sgn * 48, 752, 780, DARK, bev=2)
        P.box(WX - 16, WX + 16, y + sgn * 6, y + sgn * 9, 750, 782, STEEL, bev=0.8)
        P.done()
        pin = E(f"in_gate_pin_{k}", (WX, y, 0), G_in)
        FLIP[f'pin{k}'] = (pin, sgn)
        P = Part(f"in_gate_pin_{k}_body", pin)
        P.cyl((WX, y - sgn * 2, 766), 3.5, 34, SS, d='Y', seg=16)
        P.done()
    P = Part("in_ir_throughbeam", G_in)
    for sx in (-1, 1):
        P.box(WX + sx * 52, WX + sx * 70, YC - 8, YC + 8, 812, 828, DARK, bev=2)
        P.cyl((WX + sx * 51.5, YC, 820), 3, 2, LED_R if sx < 0 else DARK, d='X', seg=16)
    P.done()


def build_outfeed():
    WX = XS[5]
    flip_drive(G_out, WX, "out")
    pv = E("out_flip_pivot", (WX, ARM_Y, WZ), G_out)
    fl = flip_pocket(pv, WX, "out", outfeed=True)
    FLIP['out'], FLIP['out_flap'] = pv, fl
    # gate stop (prevents flap opening outward)
    # ejector: fixed cylinder in front, moving rod + fork
    P = Part("ejector_cylinder_20x130", G_out)
    pneu_cyl(P, Vector((WX, 80, 470)), 'Z', 170, bore=20)
    P.box(WX - 22, WX + 22, 60, 64, 470, 650, ALU, bev=1)
    P.box(WX - 22, WX + 22, 34, 64, 470, 476, ALU, bev=1)
    P.done()
    ej = E("ejector", (WX, 80, 0), G_out)
    FLIP['ej'] = ej
    P = Part("ejector_rod_fork", ej)
    P.cyl((WX, 80, 620), 5, 40, SS, seg=24)
    P.box(WX - 10, WX + 10, 70, 140, 624, 632, SS, bev=1.5)
    P.box(WX - 16, WX + 16, 134, 146, 624, 632, SS, bev=1.5)
    for sx in (-12, 12):
        P.box(WX + sx - 3, WX + sx + 3, 140, 204, 626, 633, PEEK, bev=1)
    P.done()
    # photo-eye at station 5
    P = Part("out_photo_eye", G_out)
    P.box(WX + 60, WX + 80, 40, 60, 520, 540, DARK, bev=2)
    P.cyl((WX + 70, 61, 530), 4, 2, LED_G, d='Y', seg=16)
    P.done()


def build_dispenser():
    WX = XS[5]
    P = Part("stack_column_316", G_disp)
    P.lathe([(48, 0), (50, 0), (50, 128), (48, 128)], (WX, YC, 760), SS, seg=64, closed=True)
    col = P.done()
    cc = Part("cut_fork_slot", origin=(WX, 120, 770))
    cc.box(WX - 18, WX + 18, 100, 150, 750, 790, WHITE, bev=0)
    cut(col, [cc])
    P = Part("stack_pawl_ring", G_disp)
    P.lathe([(50, 0), (64, 0), (64, 18), (50, 18)], (WX, YC, PAWL_Z - 12), ALU, seg=64, closed=True)
    for i in range(3):
        a = math.radians(90 + i * 120)
        cx, cy = WX + 58 * math.cos(a), YC + 58 * math.sin(a)
        P.bx(Vector((cx, cy, PAWL_Z + 10)), (14, 10, 10), ALUD, bev=1.5, d=Matrix.Rotation(a, 4, 'Z'))
    P.done()
    P = Part("stack_spring_pawls", G_disp)
    for i in range(3):
        a = math.radians(90 + i * 120)
        R = Matrix.Rotation(a, 4, 'Z')
        cx, cy = WX + 46.5 * math.cos(a), YC + 46.5 * math.sin(a)
        P.bx(Vector((cx, cy, PAWL_Z - 2)), (6, 9, 10), PEEK, bev=1, d=R)
    P.done()
    P = Part("dispenser_tower_pc", G_disp)
    P.lathe([(50, 0), (53, 0), (53, 112), (50, 112)], (WX, YC, 900), GLASS, seg=64, closed=True)
    P.done()
    P = Part("tower_collars", G_disp)
    P.lathe([(53, 0), (68, 0), (68, 10), (53, 10)], (WX, YC, 899), WHITE2, seg=64, closed=True)
    P.lathe([(50, 0), (60, 0), (60, 6), (53, 10), (50, 10)], (WX, YC, 1008), WHITE2, seg=64, closed=True)
    P.done()
    P = Part("stack_level_sensor", G_disp)
    P.box(WX - 8, WX + 8, YC + 60, YC + 64, 980, 1030, WHITE2, bev=1)
    P.box(WX - 10, WX + 10, YC + 48, YC + 66, 1030, 1044, DARK, bev=2)
    P.done()

# ======================================================================
# 11. UTILITIES BAY - tanks, pumps, valves, air, electrics
# ======================================================================
def build_utilities():
    # rinse boiler (horizontal 316, dished heads) + heater flange + saddles
    P = Part("rinse_boiler_316_8L", G_util)
    prof = [(0, 0), (40, 2), (62, 10), (70, 26), (70, 354), (62, 370), (40, 378), (0, 380)]
    P.lathe(prof, (60, 290, 160), SSB, d='X', seg=48)
    for x in (110, 390):
        P.box(x - 10, x + 10, 230, 350, 84, 110, SSB, bev=1)
    P.done()
    P = Part("boiler_heater_3kW", G_util)
    P.cyl((448, 290, 160), 30, 16, BRASS, d='X', seg=6)
    P.bx(Vector((476, 290, 160)), (40, 50, 40), DARK, bev=4, d='X')       # terminal box
    P.cyl((300, 345, 160), 7, 30, BRASS, d='Y', seg=6)                     # PT100
    P.cyl((200, 345, 160), 9, 24, RED, d='Y', seg=24)                      # safety cut-out
    P.cyl((250, 290, 232), 10, 14, BRASS, seg=6)                           # outlet
    P.done()
    # wash tank with heater + level float
    P = Part("wash_tank_316", G_util)
    P.box(470, 640, 230, 350, 84, 240, SSB, bev=6)
    P.cyl((555, 290, 250), 30, 20, SSB, seg=32)
    P.cyl((640, 290, 140), 8, 20, BRASS, d='X', seg=6)
    P.done()
    # multistage vertical pump (wash) - motor with cooling fins
    P = Part("wash_pump_multistage", G_util)
    px, py = 515, 110
    P.box(px - 40, px + 40, py - 32, py + 32, 84, 100, ALUD, bev=3)
    for i in range(5):
        P.lathe([(0, 0), (28, 0), (30, 4), (30, 12), (28, 16), (0, 16)], (px, py, 100 + i * 15), SS, seg=32)
    P.cyl((px - 34, py, 112), 9, 18, SS, d='X', seg=24)
    P.cyl((px, py, 182), 24, 10, ALUD, seg=32)
    P.cyl((px, py, 222), 32, 70, MOTOR, seg=48)
    for i in range(16):
        a = i * 2 * math.pi / 16
        P.bx(Vector((px + 33 * math.cos(a), py + 33 * math.sin(a), 222)), (3, 3, 64), MOTOR, bev=0.5,
             d=Matrix.Rotation(a, 4, 'Z'))
    P.cyl((px, py, 262), 28, 10, DARK, seg=32)
    P.bx(Vector((px, py - 38, 230)), (36, 14, 30), MOTOR, bev=2)
    P.done()
    # drain pump
    P = Part("drain_pump", G_util)
    P.lathe([(0, 0), (30, 0), (30, 40), (0, 40)], (615, 100, 84), DARK, seg=32)
    P.cyl((615, 100, 140), 24, 32, MOTOR, seg=32)
    P.cyl((645, 100, 104), 9, 30, DARK, d='X', seg=24)
    P.done()
    # detergent canister + peristaltic dosing pump
    P = Part("detergent_canister_5L", G_util)
    P.box(60, 170, 50, 170, 84, 250, mat("hdpe_blue", (0.18, 0.40, 0.75), rough=0.5), bev=10)
    P.cyl((140, 110, 262), 16, 24, WHITE2, seg=32)
    P.box(70, 100, 60, 160, 246, 254, mat("hdpe_blue", (0.18, 0.40, 0.75)), bev=3)
    P.done()
    P = Part("peristaltic_dosing_pump", G_util)
    P.box(190, 250, 50, 100, 170, 230, WHITE2, bev=5)
    P.cyl((220, 48, 200), 22, 8, mat("clear_cover", (0.7, 0.75, 0.8), rough=0.1, trans=0.5), d='Y', seg=32)
    P.box(185, 255, 95, 100, 150, 240, SS, bev=1)
    P.done()
    hose("dosing_tube", [(220, 46, 180), (200, 40, 260), (150, 110, 268)], 2.5, HOSE, G_util)
    hose("dosing_out", [(220, 46, 222), (300, 60, 260), (470, 200, 250)], 2.5, HOSE, G_util)
    # inlet solenoid valves + check + regulator on manifold
    P = Part("inlet_valve_manifold", G_util)
    P.cyl((350, 85, 110), 10, 190, BRASS, d='X', seg=24)
    for i, x in enumerate((290, 340, 390)):
        P.box(x - 14, x + 14, 70, 100, 120, 150, BRASS, bev=2)
        P.box(x - 16, x + 16, 68, 102, 150, 190, DARK, bev=3)
        P.box(x - 6, x + 6, 60, 68, 160, 176, GREYP, bev=1)
    P.lathe([(0, 0), (16, 0), (16, 20), (0, 20)], (440, 85, 100), BRASS, seg=24)   # PRV
    P.cyl((440, 85, 128), 12, 16, BLUEP, seg=24)
    P.done()
    # oil-free compressor + air tank + FRL
    P = Part("air_compressor_oilfree", G_util)
    P.lathe([(0, 0), (40, 6), (55, 20), (55, 140), (40, 154), (0, 160)], (690, 295, 160), mat("tank_red", (0.6, 0.06, 0.05), rough=0.35, metal=0.3), d='X', seg=40)
    P.box(700, 840, 250, 340, 84, 96, STEEL, bev=2)
    P.cyl((780, 255, 250), 34, 70, MOTOR, d='X', seg=40)
    P.bx(Vector((730, 255, 250)), (40, 50, 50), ALU, bev=4)
    P.cyl((730, 255, 282), 16, 14, ALU, seg=32)
    P.done()
    P = Part("frl_unit", G_util)
    P.box(820, 860, 220, 240, 150, 240, BLUEP, bev=3)
    P.lathe([(0, 0), (14, 0), (14, 40), (10, 50), (0, 50)], (840, 230, 100), mat("bowl", (0.85, 0.9, 0.95), rough=0.1, trans=0.6), seg=32)
    P.cyl((840, 230, 248), 12, 8, WHITE2, seg=32)
    P.done()
    # pneumatic valve island on mid-deck (5/2 solenoid x7)
    P = Part("valve_island_5_2", G_util)
    P.box(40, 270, 312, 352, 296, 304, ALU, bev=1.5)
    for i in range(7):
        x = 55 + i * 30
        P.box(x - 12, x + 12, 314, 350, 304, 330, DARK, bev=2)
        P.box(x - 8, x + 8, 316, 330, 330, 348, BLUEP, bev=2)
        P.cyl((x, 314, 340), 2, 2, LED_G, d='Y', seg=12)
        for dz in (310, 322):
            fitting(P, Vector((x, 312, dz)), '-Y')
    P.done()
    # electrics: DIN rail with PSU, PLC, relays, contactors, terminal blocks
    P = Part("electrical_panel", G_util)
    P.box(680, 870, 196, 200, 90, 284, ALU, bev=1)                # back plate
    for z in (130, 200, 255):
        P.box(690, 860, 190, 196, z - 4, z + 4, STEEL, bev=0.5)  # DIN rails
    P.box(690, 760, 150, 190, 100, 160, ALU, bev=3)              # 24V PSU
    for i in range(12):
        P.box(692 + i * 5.6, 694 + i * 5.6, 149, 151, 106, 154, DARK, bev=0)
    P.box(770, 850, 160, 190, 180, 222, WHITE2, bev=2)           # PLC CPU
    P.box(772, 790, 158, 160, 196, 214, DARK, bev=0.5)
    P.box(690, 762, 160, 190, 180, 222, WHITE2, bev=2)           # IO module
    for i in range(6):
        P.box(690 + i * 12, 700 + i * 12, 164, 190, 232, 278, GREYP, bev=1)   # relays / SSRs
    for i in range(3):
        P.box(770 + i * 28, 794 + i * 28, 156, 190, 232, 280, GREYP, bev=2)  # contactors
        P.box(774 + i * 28, 790 + i * 28, 154, 156, 262, 272, YELLOW, bev=0.5)
    for i in range(20):
        P.box(770 + i * 4.2, 773.6 + i * 4.2, 166, 190, 104, 150, mat("term_grey", (0.55, 0.57, 0.6)), bev=0.4) if i < 18 else None   # terminal blocks
    P.done()
    P = Part("panel_leds", G_util)
    P.cyl((780, 158, 205), 1.5, 1, LED_G, d='Y', seg=8)
    P.cyl((786, 158, 205), 1.5, 1, LED_G, d='Y', seg=8)
    P.cyl((700, 149, 120), 1.5, 1, LED_G, d='Y', seg=8)
    P.done()
    # plumbing between bay components
    hose("hose_boiler_to_rinse", [(250, 290, 240), (260, 280, 262), (300, 290, 236)], 7, HOSE, G_util)
    hose("hose_tank_to_pump", [(555, 230, 120), (540, 170, 112), (481, 110, 112)], 8, HOSE, G_util)
    hose("hose_sump_return", [(460, 110, 380), (470, 150, 300), (555, 290, 262)], 9, HOSE, G_util)
    hose("hose_drain", [(660, 100, 104), (690, 120, 70), (720, 300, 70), (840, 370, 70)], 8, PU_K, G_util)
    hose("air_main", [(840, 230, 252), (700, 300, 286), (260, 340, 300)], 3, PU_B, G_util)
    # pneumatic tubes from island to actuators
    for i, (x, y, z) in enumerate([(XS[1] + 23, YC - 24, 280), (XS[2] + 23, YC - 24, 280),
                                   (XS[3] + 23, YC - 24, 280), (XS[4] + 23, YC - 24, 280)]):
        hose(f"air_lift{i+1}", [(55 + i * 30, 300, 310), (100 + i * 60, 240, 300), (x, y, z)], 2, PU_B, G_util)

# ======================================================================
# 12. CUPS
# ======================================================================
CUP_PROF = [(0, -44.5), (25, -44.5), (28.5, -46), (30.2, -45.4), (30.6, -43.5), (42.4, 42.6),
            (43.4, 44.0), (43.6, 45.3), (42.8, 46), (41.6, 45.6), (41.0, 44.2), (40.6, 42.6),
            (28.6, -41.8), (27.4, -42.8), (0, -42.8)]
CUPS = {}
def build_cups():
    P = Part("cup_mesh_src", None, origin=(0, 0, 0))
    P.lathe(CUP_PROF, (0, 0, 0), CUPMATS[0], seg=64)
    src = P.done(smooth=40)
    me = src.data
    bpy.data.objects.remove(src)
    for k in range(-9, NB):
        ob = bpy.data.objects.new(f"cup_{k+10:02d}", me)
        COLL.objects.link(ob)
        ob.parent = G_cups
        ob.material_slots[0].link = 'OBJECT'
        ob.material_slots[0].material = CUPMATS[k % len(CUPMATS)]
        ob.modifiers.new("wnorm", 'WEIGHTED_NORMAL').keep_sharp = True
        CUPS[k] = ob

# ======================================================================
# build everything
# ======================================================================
build_frame(); build_shell(); build_tunnel(); build_rails(); build_beam()
build_lifts(); build_wash(); build_uv(); build_dry()
build_infeed(); build_outfeed(); build_dispenser(); build_utilities(); build_cups()

# ======================================================================
# explode / cut-away drivers
# ======================================================================
def add_driver(ob, path, idx, expr):
    fc = ob.driver_add(path, idx)
    d = fc.driver
    d.type = 'SCRIPTED'
    for nm in ("ex", "cut"):
        v = d.variables.new()
        v.name = nm
        v.type = 'SINGLE_PROP'
        v.targets[0].id = CTRL
        v.targets[0].data_path = f'["{"explode" if nm == "ex" else "cut"}"]'
    d.expression = expr

for name, (off, a, cutv) in EXPLODE.items():
    ob = bpy.data.objects[name]
    for i in range(3):
        terms = []
        if off[i]:
            terms.append(f"min(max((ex-{a:.2f})/0.55,0),1)*{off[i]*MM:.4f}")
        if cutv and cutv[i]:
            terms.append(f"cut*{cutv[i]*MM:.4f}")
        if terms:
            add_driver(ob, "location", i, "+".join(terms))

# exploded-view labels (face the camera, scale in when exploded)
LABELS = [("Infeed flip wheel + gated chute", G_in, (200, 190, 846)),
          ("Walking-beam finger transfer", G_beam, (250, 134, 512)),
          ("Spindle lifts x4 (guided cylinders)", G_lift, (408, 190, 240)),
          ("Wash 60 °C / rinse 85 °C sprays", G_wash, (304, 105, 600)),
          ("UV-C 265 nm LED station", G_uv, (512, 104, 560)),
          ("HEPA hot-air dryer + EC blower", G_dry, (366, 190, 800)),
          ("Outfeed flip wheel + fork ejector", G_out, (720, 80, 600)),
          ("Nesting dispenser, spring pawls", G_disp, (720, 140, 960)),
          ("Utilities: boiler, pumps, air, PLC", G_util, (300, 230, 200)),
          ("316 wet tunnel + sump", G_tunnel, (460, 60, 728)),
          ("30x30 aluminium frame", G_frame, (17, 17, 600)),
          ("Lid with drop recess", G_lid, (450, 190, 900))]
# anchors for the 2-D callouts drawn over the exploded-view frames (see annotate.py)
label_objs = []
for i, (txt, g, w) in enumerate(LABELS):
    an = E(f"anchor_{i:02d}", w, g)
    an["label"] = txt
    label_objs.append(an)

# ======================================================================
# animation (baked keyframes, beat = 5 s)
# ======================================================================
def cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def sm(x):
    x = cl(x)
    return x * x * (3 - 2 * x)

def seg(p, a, b):
    return sm((p - a) / (b - a))

def carriage(p):  return STROKE * (seg(p, 0, .26) - seg(p, .34, .50))
def fingers(p):   return (math.pi / 2) * (seg(p, .26, .34) - seg(p, .62, .70))
def lift(p):      return LIFT * (seg(p, .30, .40) - seg(p, .86, .96))
def theta_in(p):  return math.pi * (1 - seg(p, .27, .40) + seg(p, .48, .62))
def phi_out(p):   return math.pi * (seg(p, .42, .62) - seg(p, .88, 1.0))
def eject(p):     return 120 * (seg(p, .62, .76) - seg(p, .78, .90))
def process(p):   return seg(p, .42, .46) - seg(p, .80, .84)
def gate(p):      return seg(p, .40, .42) - seg(p, .47, .50)


def rim_dist(d):
    """Rim distance from the flip hub vs angle d from the bottom. Clamped in the pocket the cup
    seats on the PEEK rib (117); at the bottom the clamp opens and the rim rests on the rails (120).
    While the rim is still over the rails the rail band (|dy|>=34, chord 26.3) lifts it slightly."""
    s = 117 + 3 * (1 - sm(d / 0.31))
    if d < 1.0:
        s = min(s, (120 - 26.3 * math.sin(d)) / math.cos(d))
    return s


def new_rim(p):
    """rim height of the cup being ejected into the stack (beat phase p)."""
    e = eject(p)
    base = 645 + max(0.0, e - 12)
    if p > .76:
        base = max(PAWL_Z - CUP_H, 633 + e) if p < .90 else PAWL_Z - CUP_H
    return base + CUP_H


def cup_pose(k, t):
    b = int(t // T)
    p = t / T - b
    d = b - k
    up, down = 0.0, math.pi
    if d < 0:
        return None
    if d == 0:                                       # infeed beat
        if p < .20:
            return None
        if p < .33:
            u = (p - .20) / .13
            return Vector((XS[0], YC, 1080 - 262 * u * u)), up, 1
        if p < .42:
            return Vector((XS[0], YC, 818)), up, 1
        if p < .47:
            u = (p - .42) / .05
            return Vector((XS[0], YC, 818 - 127 * u * u)), up, 1
        th = theta_in(p) if p >= .48 else 0.0
        rc = rim_dist(math.pi - th) - CUP_H / 2
        return Vector((XS[0] - rc * math.sin(th), YC, WZ + rc * math.cos(th))), -th, 1
    if d <= 5:
        x = XS[d - 1] + cl(carriage(p) - 17.6, 0, PITCH) if p < .34 else XS[d]
        if d == 5 and p >= .34:
            ph = phi_out(p) if p < .62 else math.pi
            if p < .62:
                rc = rim_dist(ph) - CUP_H / 2
                return Vector((XS[5] + rc * math.sin(ph), YC, WZ - rc * math.cos(ph))), math.pi - ph, 1
            r = new_rim(p)
            return Vector((XS[5], YC, r - CUP_H / 2)), up, 1
        return Vector((x, YC, ZR + CUP_H / 2)), down, 1
    # in stack
    j = d - 5
    if j > 6:
        return None
    rest = PAWL_Z + NEST * (j - 1)
    if j == 6:
        if p < .2:
            return Vector((XS[5], YC, rest - CUP_H / 2)), up, 1
        if p > .5:
            return None
        u1, u2 = sm((p - .2) / .18), sm((p - .38) / .12)
        return Vector((XS[5], YC - 240 * u2, rest - CUP_H / 2 + 170 * u1 + 60 * u2)), up, 1
    nr = new_rim(p)
    if p < .76:
        r = max(rest, nr + NEST * j)
    else:
        r = max(PAWL_Z + NEST * j, nr + NEST * j)
    return Vector((XS[5], YC, r - CUP_H / 2)), up, 1


def key(ob, path, f, idx=-1):
    ob.keyframe_insert(path, frame=f, index=idx)

pin0, s0 = FLIP['pin0']
pin1, s1 = FLIP['pin1']
uv_bsdf = UVLED.node_tree.nodes["Principled BSDF"]
heat_bsdf = HEAT.node_tree.nodes["Principled BSDF"]
scr_bsdf = SCREEN.node_tree.nodes["Principled BSDF"]
scr_bsdf.inputs["Emission Strength"].default_value = 1.6

prev_vis = {}
def pose_frame(f, t):
    """Pose and key every moving part for frame f at mechanism time t (s)."""
    b = int(t // T)
    p = t / T - b
    car = BEAM['car']
    car.location.x = carriage(p) * MM; key(car, "location", f, 0)
    fa = fingers(p)
    BEAM['sh0'].rotation_euler.x = fa;  key(BEAM['sh0'], "rotation_euler", f, 0)
    BEAM['sh1'].rotation_euler.x = -fa; key(BEAM['sh1'], "rotation_euler", f, 0)
    for lf in LIFTS:
        lf.location.z = lift(p) * MM; key(lf, "location", f, 2)
    th = theta_in(p)
    FLIP['in'].rotation_euler.y = -th; key(FLIP['in'], "rotation_euler", f, 1)
    FLIP['in_flap'].rotation_euler.z = math.radians(88) * sm((th - 0.9 * math.pi) / (0.08 * math.pi))
    key(FLIP['in_flap'], "rotation_euler", f, 2)
    ph = phi_out(p)
    FLIP['out'].rotation_euler.y = math.pi - ph; key(FLIP['out'], "rotation_euler", f, 1)
    # one-way gate pushed open by the incoming cup (outfeed pocket at bottom)
    cx = XS[4] + cl(carriage(p) - 17.6, 0, PITCH) if p < .30 else XS[5]
    op = cl((cx - 628) / 22) * cl((718 - cx) / 14) if p < .30 else 0.0
    FLIP['out_flap'].rotation_euler.z = -math.radians(65) * sm(op)
    key(FLIP['out_flap'], "rotation_euler", f, 2)
    FLIP['ej'].location.z = eject(p) * MM; key(FLIP['ej'], "location", f, 2)
    g = gate(p)
    pin0.location.y = (PW[pin0.name].y + s0 * 22 * g - PW[G_in.name].y) * MM; key(pin0, "location", f, 1)
    pin1.location.y = (PW[pin1.name].y + s1 * 22 * g - PW[G_in.name].y) * MM; key(pin1, "location", f, 1)
    pr = process(p)
    for sp in SPRAY:
        sc = max(pr, 0.001)
        sp.scale = (sc, sc, sc); key(sp, "scale", f)
    uv_bsdf.inputs["Emission Strength"].default_value = 0.2 + 28 * pr
    uv_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    UV['lamp'].energy = 25 * pr
    UV['lamp'].keyframe_insert("energy", frame=f)
    heat_bsdf.inputs["Emission Strength"].default_value = 0.3 + 6 * pr
    heat_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    for k, ob in CUPS.items():
        pose = cup_pose(k, t)
        vis = pose is not None
        if vis:
            loc, ry, _ = pose
            ob.location = loc * MM
            ob.rotation_euler = (0, ry, 0)
            key(ob, "location", f); key(ob, "rotation_euler", f, 1)
        if prev_vis.get(k) != vis:
            ob.hide_render = not vis
            ob.hide_viewport = not vis
            ob.keyframe_insert("hide_render", frame=f)
            ob.keyframe_insert("hide_viewport", frame=f)
            prev_vis[k] = vis


if not FILM:
    for f in range(1, F_MECH + 2):
        pose_frame(f, (f - 1) / FPS)

# explode / cut keys
def kprop(prop, f, v):
    CTRL[prop] = v
    CTRL.keyframe_insert(f'["{prop}"]', frame=f)
if not FILM:
    kprop("cut", 1, 0.0); kprop("cut", 30, 0.0); kprop("cut", 70, 1.0); kprop("cut", F_END, 1.0)
    kprop("explode", 1, 0.0); kprop("explode", 492, 0.0); kprop("explode", 576, 1.0); kprop("explode", F_END, 1.0)

# ======================================================================
# studio: floor, cyclorama, lights, world, cameras
# ======================================================================
def build_studio():
    P = Part("studio_floor", None, origin=(450, 0, 0))
    P.box(-30000, 30000, -30000, 9000, -10, 0, FLOOR, bev=0)
    P.done(wn=False)
    # cyclorama sweep behind
    me = bpy.data.meshes.new("cyclorama")
    bm = bmesh.new()
    rows = []
    for i in range(13):
        a = i / 12 * math.pi / 2
        y = 5000 + 3500 * math.sin(a)
        z = 3500 - 3500 * math.cos(a)
        rows.append([bm.verts.new((x * MM, y * MM, z * MM)) for x in (-30000, 30000)])
    rows.append([bm.verts.new((x * MM, 8500 * MM, 20000 * MM)) for x in (-30000, 30000)])
    for i in range(len(rows) - 1):
        bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me); bm.free()
    me.materials.append(FLOOR)
    cy = bpy.data.objects.new("cyclorama", me)
    COLL.objects.link(cy)

    def area(name, loc, energy, size, target, color=(1, 1, 1)):
        l = bpy.data.lights.new(name, 'AREA')
        l.energy, l.size, l.color = energy, size, color
        l.shape = 'DISK'
        o = bpy.data.objects.new(name, l)
        COLL.objects.link(o)
        o.location = loc
        o.visible_camera = False
        o.visible_glossy = False
        c = o.constraints.new('TRACK_TO')
        c.target = target
        c.track_axis = 'TRACK_NEGATIVE_Z'
        c.up_axis = 'UP_Y'
        return o
    tgt = E("light_target", (450, 190, 500))
    area("key", (-1.6, -2.2, 2.8), 260, 2.2, tgt, (1.0, 0.97, 0.93))
    area("fill", (2.6, -1.6, 1.4), 70, 2.5, tgt, (0.92, 0.96, 1.0))
    area("rim", (0.6, 2.2, 2.6), 160, 1.5, tgt)
    area("inner", (0.45, -0.9, 0.62), 12, 0.6, tgt)
    w = bpy.data.worlds.new("studio")
    SC.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.78, 0.79, 0.80, 1)
    bg.inputs[1].default_value = 0.30

build_studio()

CAMS = {}
def camera(name, loc_mm, tgt_mm, lens=50, moves=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start, cd.clip_end = 0.02, 50
    co = bpy.data.objects.new(name, cd)
    COLL.objects.link(co)
    co.location = Vector(loc_mm) * MM
    tg = E(name + "_target", tgt_mm)
    c = co.constraints.new('TRACK_TO')
    c.target = tg
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'
    if moves:
        for f, l, tt in moves:
            co.location = Vector(l) * MM
            co.keyframe_insert("location", frame=f)
            tg.location = Vector(tt) * MM
            tg.keyframe_insert("location", frame=f)
    CAMS[name] = co
    return co

if not FILM:
    camera("cam_hero", (-900, -1900, 1350), (450, 190, 520), 42,
           moves=[(1, (-1000, -1950, 1400), (450, 190, 520)), (150, (-500, -2050, 1150), (450, 190, 540))])
    camera("cam_infeed", (60, -620, 860), (210, 190, 650), 35,
           moves=[(150, (20, -700, 900), (205, 190, 660)), (246, (110, -600, 800), (225, 190, 620))])
    camera("cam_process", (430, -760, 820), (460, 190, 540), 38,
           moves=[(246, (330, -780, 840), (440, 190, 540)), (346, (560, -740, 800), (480, 190, 540))])
    camera("cam_outfeed", (900, -700, 780), (700, 190, 760), 30,
           moves=[(346, (960, -760, 760), (700, 190, 720)), (481, (820, -700, 820), (710, 190, 800))])
    camera("cam_explode", (-1700, -2900, 2000), (450, 0, 520), 30,
           moves=[(481, (-650, -2100, 1250), (450, 190, 520)), (580, (-650, -3300, 1750), (450, -250, 640)),
                  (F_END, (1250, -3300, 1750), (450, -250, 640))])
    for f, cam in ((1, "cam_hero"), (150, "cam_infeed"), (246, "cam_process"),
                   (346, "cam_outfeed"), (481, "cam_explode")):
        m = SC.timeline_markers.new(cam, frame=f)
        m.camera = CAMS[cam]
    SC.camera = CAMS["cam_hero"]

# ======================================================================
# render settings
# ======================================================================
R = SC.render
R.engine = 'CYCLES'
SC.cycles.device = 'CPU'
SC.cycles.samples = 24
SC.cycles.use_adaptive_sampling = True
SC.cycles.adaptive_threshold = 0.05
SC.cycles.use_denoising = True
SC.cycles.max_bounces = 6
SC.cycles.transmission_bounces = 6
SC.cycles.glossy_bounces = 3
SC.cycles.diffuse_bounces = 2
SC.cycles.caustics_reflective = False
SC.cycles.caustics_refractive = False
SC.cycles.blur_glossy = 1.0
R.use_persistent_data = True
R.resolution_x, R.resolution_y = 1280, 720
R.resolution_percentage = 100
R.film_transparent = False
SC.view_settings.view_transform = 'AgX'
try:
    SC.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass

SC.frame_set(1)
if FILM:
    FILM_HOOK(globals())          # builds the film timeline + edit and saves reenvo_film.blend
    raise SystemExit(0)
out = os.path.join(HERE, "reenvo_machine.blend")
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("SAVED", out, "objects:", len(bpy.data.objects))
