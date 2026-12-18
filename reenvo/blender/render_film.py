"""Render the reenvo film (headless bpy, Cycles CPU).

python render_film.py shots <frames_dir/> [samples] [first last]
    Renders scene "reenvo" (all 14 shots; markers switch the cameras) to PNG frames f_0001.png ...
    Existing frames are skipped, so an interrupted render can simply be restarted.
python render_film.py edit <frames_dir/> <out.mp4> [first last]
    Swaps the edit's scene strips for those PNG frames (same names, so the fades stay keyed)
    and renders scene "film" (titles, captions, callouts, fades) to H.264 with Blender's FFmpeg.
"""
import bpy, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
mode, frames = argv[0], os.path.abspath(argv[1])
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "reenvo_film.blend"))

if mode == "shots":
    sc = bpy.data.scenes["reenvo"]
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(argv[2]) if len(argv) > 2 else 8
    if len(argv) > 4:
        sc.frame_start, sc.frame_end = int(argv[3]), int(argv[4])
    sc.frame_step = int(os.environ.get("FSTEP", "1"))
    if "RES" in os.environ:
        sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in os.environ["RES"].split("x"))
    sc.render.image_settings.file_format = 'PNG'
    sc.render.use_overwrite = False
    sc.render.use_placeholder = True
    sc.render.filepath = os.path.join(frames, "f_")
    with bpy.context.temp_override(scene=sc):
        bpy.ops.render.render(animation=True, scene=sc.name)
else:
    out = os.path.abspath(argv[2])
    ed = bpy.data.scenes["film"]
    S = ed.sequence_editor.strips
    for st in [s for s in ed.sequence_editor.strips_all if s.type == 'SCENE']:
        name, ch, fs, n, f0 = st.name, st.channel, st.frame_final_start, st.frame_final_duration, st["src_f0"]
        S.remove(st)
        im = S.new_image(name, os.path.join(frames, f"f_{f0:04d}.png"), ch, fs, fit_method='FIT')
        for k in range(1, n):
            im.elements.append(f"f_{f0 + k:04d}.png")
        im.blend_type = 'ALPHA_OVER'
    if len(argv) > 4:
        ed.frame_start, ed.frame_end = int(argv[3]), int(argv[4])
    ed.render.filepath = out
    with bpy.context.temp_override(scene=ed):
        bpy.ops.render.render(animation=True, scene=ed.name)
    print("WROTE", out)
