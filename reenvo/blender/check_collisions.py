"""Interference check over one machine beat (headless bpy).

python check_collisions.py [first] [last] [step]
For every sampled frame, tests each MOVING rigid body (pivot sub-tree or cup)
against every other solid in the scene with BVH triangle overlap, and reports
pairs that intersect. Intended contacts (cup on rails, cup in pocket, finger
pads on cups, fork under cup, pawls under the rim, roller on cam) are listed
separately so they can be reviewed.
"""
import bpy, sys, os
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
args = [int(a) for a in sys.argv[1:] if a.lstrip('-').isdigit()]
a, b, st = (args + [121, 240, 2][len(args):])[:3] if args else (121, 240, 2)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "reenvo_machine.blend"))
sc = bpy.context.scene

MOVERS = ("beam_carriage", "lift1", "lift2", "lift3", "lift4", "in_flip_pivot",
          "out_flip_pivot", "ejector", "in_gate_pin_0", "in_gate_pin_1")
SKIP = ("hose", "spray_", "cyclorama", "studio_floor", "dosing", "air_", "anchor_", "cut_")


def body_of(o):
    """Return the moving rigid body an object belongs to (or None = fixed)."""
    if o.name.startswith("cup_"):
        return o.name
    p = o
    while p is not None:
        if p.name in MOVERS or p.name.endswith("_flap") or p.name.startswith("finger_shaft_"):
            return p.name
        p = p.parent
    return None


solids = [o for o in sc.objects if o.type in ('MESH', 'CURVE', 'FONT') and not o.name.startswith(SKIP)
          and not any(s in o.name for s in SKIP)]
INTENDED = [("cup_", "rails_cup"), ("cup_", "_flip_arm"), ("cup_", "_flap_body"), ("cup_", "_slat_liner"),
            ("cup_", "finger_shaft"), ("cup_", "ejector_rod_fork"), ("cup_", "stack_spring_pawls"),
            ("cup_", "cup_"), ("in_flap_body", "in_flap_cam"), ("_flap_body", "_hinge_bosses"),
            ("_flap_body", "_flip_arm"), ("in_gate_pin", "in_chute"), ("in_gate_pin", "in_gate_solenoid"),
            ("cup_", "in_gate_pin"), ("lift", "sump_tray"), ("finger_shaft", "beam_carriage_frame"),
            ("lift", "_guided_cylinder"), ("beam_rod_32", "beam_drive_cylinder"), ("ejector_rod_fork", "ejector_cylinder"),
            ("_flip_arm", "_flange_bearing"), ("_flip_arm", "_gearmotor"), ("beam_carriage_frame", "mgn12_guides"),
            ("finger_rotary_actuators", "finger_shaft"), ("cup_", "stack_column"), ("cup_", "dispenser_tower"),
            ("cup_", "in_chute"), ("cup_", "drop_funnel"), ("cup_", "tower_collars"), ("cup_", "stack_pawl_ring"),
            ("beam_carriage_frame", "beam_rod_32"), ("finger_rotary_actuators", "beam_carriage_frame"),
            ("lift", "mid_deck_plate")]


def _m(pat, n):
    return n.startswith("cup_") if pat == "cup_" else pat in n   # "cup_" means a cup, not e.g. rails_cup_316


def intended(n1, n2):
    for x, y in INTENDED:
        if (_m(x, n1) and _m(y, n2)) or (_m(x, n2) and _m(y, n1)):
            return True
    return False


hits, ok_contacts = {}, {}
for f in range(a, b + 1, st):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    trees = {}
    for o in solids:
        if o.hide_render:
            continue
        ev = o.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except Exception:
            continue
        if me is None or len(me.polygons) == 0:
            ev.to_mesh_clear(); continue
        mw = o.matrix_world
        me.calc_loop_triangles()
        verts = [mw @ v.co for v in me.vertices]
        polys = [tuple(t.vertices) for t in me.loop_triangles]
        ev.to_mesh_clear()
        trees[o.name] = (BVHTree.FromPolygons(verts, polys, epsilon=0.0), body_of(o))
    names = list(trees)
    for i, n1 in enumerate(names):
        t1, b1 = trees[n1]
        for n2 in names[i + 1:]:
            t2, b2 = trees[n2]
            if b1 is None and b2 is None:
                continue            # both fixed
            if b1 is not None and b1 == b2:
                continue            # same rigid body
            if t1.overlap(t2):
                key = tuple(sorted((n1, n2)))
                d = ok_contacts if intended(n1, n2) else hits
                d.setdefault(key, []).append(f)

print("\n=== UNINTENDED INTERSECTIONS (frames) ===")
for k, v in sorted(hits.items()):
    print(f"{k[0]:38s} x {k[1]:38s} frames {v[0]}..{v[-1]} ({len(v)})")
print(f"total unintended pairs: {len(hits)}")
print("\n=== intended contacts (review) ===")
for k, v in sorted(ok_contacts.items()):
    print(f"{k[0]:38s} x {k[1]:38s} ({len(v)} samples)")
