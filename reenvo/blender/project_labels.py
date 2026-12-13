"""Project the exploded-view label anchors to screen space (headless bpy).

python project_labels.py <first> <last> <camera> <res_x> <res_y> <out.json>
Writes {frame: {"ex": explode, "labels": [[text, u_px, v_px], ...]}}
"""
import bpy, sys, os, json
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
a, b, cam, rx, ry, out = sys.argv[-6:]
a, b, rx, ry = int(a), int(b), int(rx), int(ry)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "reenvo_machine.blend"))
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = rx, ry
camo = bpy.data.objects[cam]
anchors = sorted([o for o in bpy.data.objects if o.name.startswith("anchor_")], key=lambda o: o.name)
ctrl = bpy.data.objects["CTRL_explode"]
res = {}
for f in range(a, b + 1):
    sc.frame_set(f)
    labels = []
    for an in anchors:
        co = world_to_camera_view(sc, camo, an.matrix_world.translation)
        if co.z > 0:
            labels.append([an["label"], co.x * rx, (1 - co.y) * ry])
    res[f] = {"ex": float(ctrl["explode"]), "labels": labels, "rx": rx, "ry": ry}
json.dump(res, open(out, "w"))
print("wrote", out, len(res))
