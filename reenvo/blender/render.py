"""Render helper for reenvo_machine.blend (headless bpy).

python render.py still  <frame> <camera> <out.png> [samples] [res_x res_y]
python render.py anim   <start> <end> <out_dir/> [samples] [res_x res_y]
"""
import bpy, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]
mode = argv[0]
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "reenvo_machine.blend"))
sc = bpy.context.scene
sc.cycles.device = 'CPU'
if mode == "still":
    frame, cam, out = int(argv[1]), argv[2], argv[3]
    spp = int(argv[4]) if len(argv) > 4 else 96
    if len(argv) > 6:
        sc.render.resolution_x, sc.render.resolution_y = int(argv[5]), int(argv[6])
    for m in list(sc.timeline_markers):       # markers would override the camera
        sc.timeline_markers.remove(m)
    sc.camera = bpy.data.objects[cam]
    sc.cycles.samples = spp
    sc.frame_set(frame)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
else:
    a, b, outdir = int(argv[1]), int(argv[2]), argv[3]
    spp = int(argv[4]) if len(argv) > 4 else 24
    if len(argv) > 6:
        sc.render.resolution_x, sc.render.resolution_y = int(argv[5]), int(argv[6])
    sc.cycles.samples = spp
    sc.frame_start, sc.frame_end = a, b
    sc.frame_step = int(os.environ.get('FSTEP', '1'))
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = os.path.join(outdir, "f_")
    bpy.ops.render.render(animation=True)
