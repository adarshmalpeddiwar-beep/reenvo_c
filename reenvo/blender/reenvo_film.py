"""reenvo - Apple-style multi-shot product film, built entirely in Blender.

python reenvo_film.py            (Blender's Python, or the `bpy` pip wheel)

Rebuilds the parametric machine from reenvo_machine.py, then:
  * scene "reenvo": 14 shots baked back-to-back on one timeline. Each shot has its own camera
    (slow dolly / orbit, depth of field), its own mechanism time-base (slow motion), cut-away
    and explode values. Timeline markers switch the cameras.
  * scene "film": a Video Sequence Editor edit of those shots with title cards, captions,
    exploded-view callouts (dot + leader line + label, tracked to the parts), fades through
    white and an H.264 output. Switch to the "film" scene and press play.
Writes reenvo_film.blend. render_film.py renders the shots and encodes the edit.
Resolution: env FILM_RES (default 1280x720).
"""
import os, runpy, math

HERE = os.path.dirname(os.path.abspath(__file__))
RX, RY = (int(v) for v in os.environ.get("FILM_RES", "1280x720").split("x"))


def sm(x):
    x = 0.0 if x < 0 else 1.0 if x > 1 else x
    return x * x * (3 - 2 * x)


def ramp(a, b, v0=0.0, v1=1.0):
    return lambda u: v0 + (v1 - v0) * sm((u - a) / (b - a))


def const(v):
    return lambda u: v


# ----------------------------------------------------------------------------------------------
# Shot list. Positions in mm (machine: x 0-900 left->right, y 0-380 front->back, z up).
# t0 / rate: mechanism time (s) at the shot's first frame and mechanism seconds per film second.
# One beat = 5 s: drop .20-.33, chute release .42-.47, infeed flip .48-.62, beam stroke .00-.26,
# lifts .30-.40, process .42-.84, outfeed flip .42-.62, eject .62-.76, cup taken .20-.50.
# ----------------------------------------------------------------------------------------------
SHOTS = [
    dict(name="01_hero", dur=4.5, t0=2.6, rate=0.5, cut=const(0), ex=const(0), lens=50, fstop=5.6,
         cam=[(0, (-820, -2550, 700), (450, 190, 560)), (1, (-560, -2200, 760), (450, 190, 580))]),
    dict(name="02_tower", dur=3.0, t0=7.6, rate=0.3, cut=const(0), ex=const(0), lens=75, fstop=2.8,
         cam=[(0, (1060, -520, 1140), (720, 190, 1000)), (1, (930, -560, 1110), (712, 190, 990))]),
    dict(name="03_drop", dur=3.5, t0=5.6, rate=0.5, cut=const(0), ex=const(0), lens=45, fstop=4.0,
         cam=[(0, (-40, -560, 1330), (200, 190, 905)), (1, (60, -520, 1270), (205, 190, 890))],
         cap=("Drop it in.", "Any reusable cup up to 86 mm across.")),
    dict(name="04_reveal", dur=4.5, t0=10.0, rate=1.0, cut=ramp(0.08, 0.72), ex=const(0), lens=40, fstop=None,
         cam=[(0, (450, -1750, 860), (450, 190, 560)), (1, (130, -1300, 800), (430, 190, 560))],
         cap=("Inside, a complete wash line.", "Wash  ·  Rinse  ·  UV-C  ·  Dry")),
    dict(name="05_infeed", dur=4.5, t0=11.9, rate=0.31, cut=const(1), ex=const(0), lens=40, fstop=2.8,
         cam=[(0, (10, -500, 770), (200, 190, 640)), (1, (100, -440, 710), (210, 190, 610))],
         cap=("Turned mouth-down.", "A clamp wheel sets the cup on the rails.")),
    dict(name="06_beam", dur=4.0, t0=14.7, rate=0.55, cut=const(1), ex=const(0), lens=30, fstop=4.0,
         cam=[(0, (40, -360, 520), (430, 190, 515)), (1, (130, -330, 535), (470, 190, 515))],
         cap=("Moved by a walking beam.", "One 104 mm step per cycle.")),
    dict(name="07_wash", dur=3.5, t0=6.7, rate=0.57, cut=const(1), ex=const(0), lens=45, fstop=2.8,
         cam=[(0, (270, -440, 650), (340, 190, 560)), (1, (380, -410, 625), (370, 190, 560))],
         cap=("Washed at 60 °C. Rinsed at 85 °C.", "Spray balls inside, nozzles outside.")),
    dict(name="08_uv", dur=3.0, t0=12.3, rate=0.5, cut=const(1), ex=const(0), lens=50, fstop=2.8,
         cam=[(0, (480, -420, 610), (512, 190, 560)), (1, (565, -395, 595), (520, 190, 560))],
         cap=("Sterilised by UV-C light.", "265 nm LEDs, inside and out.")),
    dict(name="09_dry", dur=3.0, t0=17.4, rate=0.5, cut=const(1), ex=const(0), lens=40, fstop=3.5,
         cam=[(0, (640, -450, 720), (605, 190, 640)), (1, (700, -420, 690), (612, 190, 620))],
         cap=("Dried with filtered hot air.", "HEPA H13, heated and blown by an EC fan.")),
    dict(name="10_outfeed", dur=5.0, t0=6.9, rate=0.46, cut=const(1), ex=const(0), lens=38, fstop=4.0,
         cam=[(0, (990, -580, 810), (720, 190, 720)), (1, (900, -620, 860), (720, 190, 765))],
         cap=("Turned upright. Stacked.", "A fork lifts it past spring pawls into the tower.")),
    dict(name="11_take", dur=3.5, t0=10.8, rate=0.51, cut=const(0), ex=const(0), lens=55, fstop=3.2,
         cam=[(0, (1060, -520, 1260), (720, 190, 1085)), (1, (990, -540, 1230), (720, 190, 1100))],
         cap=("Clean, dry, ready.", "Take one from the top.")),
    dict(name="12_explode", dur=9.0, t0=2.5, rate=0.3, cut=const(1), ex=ramp(0.04, 0.50), lens=32, fstop=None,
         interp='BEZIER', callouts=(0.56, 1.0),
         cam=[(0, (-480, -2050, 1150), (450, 190, 560)), (0.5, (-300, -3300, 1800), (450, -200, 640)),
              (1, (1150, -3250, 1780), (450, -250, 640))]),
    dict(name="13_detail", dur=4.5, t0=5.0, rate=0.3, cut=const(1), ex=const(1), lens=45, fstop=4.0,
         cam=[(0, (1450, -1650, 1350), (470, -60, 700)), (1, (950, -1950, 1150), (460, -110, 650))],
         cap=("Industrial parts. Serviceable design.", "316 stainless, PEEK and silicone in the wet zone.")),
    dict(name="14_assemble", dur=5.0, t0=0.5, rate=0.5, cut=ramp(0.62, 0.92, 1, 0), ex=ramp(0.0, 0.6, 1, 0),
         lens=42, fstop=None, interp='BEZIER',
         cam=[(0, (-450, -2800, 1550), (450, 0, 600)), (1, (-420, -2050, 760), (450, 190, 490))]),
]

# edit: (kind, payload) in order; cards are VSE-only (no 3-D render)
CARD_A = (3.2, [("reenvo", 0.56, 118, "brand"), ("Every cup. Clean again.", 0.42, 46, "ink")])
CARD_B = (2.8, [("Every part, engineered.", 0.53, 60, "ink"),
                ("12 sub-assemblies. Real, off-the-shelf components.", 0.44, 30, "sub")])
CARD_END = (4.5, [("reenvo", 0.60, 118, "brand"), ("Drop. Wash. Sterilise. Dry.", 0.46, 46, "ink"),
                  ("Smart Hygiene  ·  concept study", 0.37, 26, "sub")])
EDIT = [("card", CARD_A), ("fadein", None)] + [("shot", i) for i in range(11)] + \
       [("fadeout", None), ("card", CARD_B), ("fadein", None)] + [("shot", i) for i in range(11, 14)] + \
       [("fadeout", None), ("card", CARD_END)]

C_INK, C_SUB, C_GREEN, C_BG = (29, 29, 31), (110, 110, 115), (12, 140, 82), (245, 245, 247)
FONT_DIR = "/usr/share/fonts/opentype/inter/"


def lin(c, a=1.0):
    """sRGB 0-255 -> the display-referred 0-1 RGBA the sequencer expects (view transform: Standard)."""
    return (c[0] / 255, c[1] / 255, c[2] / 255, a)


def hook(G):
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view

    MM, FPS, COLL = G["MM"], G["FPS"], G["COLL"]
    S3 = G["SC"]
    S3.name = "reenvo"
    S3.render.resolution_x, S3.render.resolution_y = RX, RY

    # ---------------- 3-D timeline ----------------
    f = 1
    for sh in SHOTS:
        n = int(round(sh["dur"] * FPS))
        sh["f0"], sh["n"] = f, n
        for i in range(n):
            u = i / (n - 1)
            G["pose_frame"](f + i, sh["t0"] + sh["rate"] * i / FPS)
            G["kprop"]("explode", f + i, sh["ex"](u))
            G["kprop"]("cut", f + i, sh["cut"](u))
        # camera
        cd = bpy.data.cameras.new("cam_" + sh["name"])
        cd.lens = sh["lens"]
        cd.clip_start, cd.clip_end = 0.02, 60
        co = bpy.data.objects.new("cam_" + sh["name"], cd)
        COLL.objects.link(co)
        tg = bpy.data.objects.new("cam_" + sh["name"] + "_target", None)
        COLL.objects.link(tg)
        tg.empty_display_size = 0.05
        c = co.constraints.new('TRACK_TO')
        c.target, c.track_axis, c.up_axis = tg, 'TRACK_NEGATIVE_Z', 'UP_Y'
        for u, loc, tgt in sh["cam"]:
            fr = f + round(u * (n - 1))
            co.location = Vector(loc) * MM
            co.keyframe_insert("location", frame=fr)
            tg.location = Vector(tgt) * MM
            tg.keyframe_insert("location", frame=fr)
        for ob in (co, tg):
            for fc in ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, "fcurves") else \
                    [fc for l in ob.animation_data.action.layers for s in l.strips
                     for cb in s.channelbags for fc in cb.fcurves]:
                for kp in fc.keyframe_points:
                    kp.interpolation = sh.get("interp", 'LINEAR')
        if sh["fstop"]:
            cd.dof.use_dof = True
            cd.dof.focus_object = tg
            cd.dof.aperture_fstop = sh["fstop"]
            cd.dof.aperture_blades = 7
        m = S3.timeline_markers.new(sh["name"], frame=f)
        m.camera = co
        sh["cam_ob"] = co
        f += n
    S3.frame_start, S3.frame_end = 1, f - 1
    S3.camera = SHOTS[0]["cam_ob"]

    # ---------------- exploded-view callout tracks ----------------
    anchors = G["label_objs"]
    for sh in SHOTS:
        if not sh.get("callouts"):
            continue
        a, b = sh["callouts"]
        i0, i1 = int(a * (sh["n"] - 1)), sh["n"] - 1
        cam = sh["cam_ob"]
        track = {}
        for i in range(i0, i1 + 1):
            S3.frame_set(sh["f0"] + i)
            for an in anchors:
                p = world_to_camera_view(S3, cam, an.matrix_world.translation)
                track.setdefault(an["label"], []).append((p.x * RX, p.y * RY))
        # fixed label offset per callout (chosen on the middle frame, nudged so labels never overlap)
        mid = (i1 - i0) // 2
        s = RX / 1280
        used, offs = [], {}
        for txt in sorted(track, key=lambda k: -track[k][mid][1]):
            u, v = track[txt][mid]
            left = u < RX * 0.5
            tx, ty = u + (-80 if left else 80) * s, min(RY - 40 * s, max(40 * s, v + 38 * s))
            for (ux, uy) in used:
                if abs(ty - uy) < 30 * s and abs(tx - ux) < 330 * s:
                    ty = uy - 32 * s
            used.append((tx, ty))
            offs[txt] = (tx - u, ty - v, left)
        sh["track"], sh["offs"], sh["i0"] = track, offs, i0

    # ---------------- VSE edit ----------------
    ED = bpy.data.scenes.new("film")
    ED.render.fps = FPS
    ED.render.resolution_x, ED.render.resolution_y, ED.render.resolution_percentage = RX, RY, 100
    ED.view_settings.view_transform = 'Standard'
    if hasattr(ED.render.image_settings, "media_type"):
        ED.render.image_settings.media_type = 'VIDEO'
    ED.render.image_settings.file_format = 'FFMPEG'
    ED.render.ffmpeg.format = 'MPEG4'
    ED.render.ffmpeg.codec = 'H264'
    ED.render.ffmpeg.constant_rate_factor = 'HIGH'
    ED.render.ffmpeg.ffmpeg_preset = 'GOOD'
    ED.render.filepath = "//reenvo_film.mp4"
    SEQ = ED.sequence_editor_create()
    S = SEQ.strips
    fonts = {k: bpy.data.fonts.load(FONT_DIR + v) for k, v in
             (("disp", "InterDisplay-SemiBold.otf"), ("bold", "InterDisplay-Bold.otf"),
              ("reg", "Inter-Regular.otf"), ("med", "Inter-Medium.otf"))}
    for fo in fonts.values():
        fo.pack()
    s = RX / 1280

    def fade(st, fs, fe, fi=10, fo=10, peak=1.0):
        st.blend_type = 'ALPHA_OVER'
        for fr, v in ((fs, 0.0), (fs + fi, peak), (fe - fo, peak), (fe, 0.0)):
            st.blend_alpha = v
            st.keyframe_insert("blend_alpha", frame=fr)

    def text(name, ch, fs, fe, txt, size, col, x, y, font="disp", ax='LEFT', ay='CENTER', box=False,
             fi=10, fo=10, a=1.0):
        st = S.new_effect(name, 'TEXT', ch, frame_start=fs, length=fe - fs)
        st.text, st.font, st.font_size = txt, fonts[font], size * s
        st.color = lin(col)
        st.location = (x, y)
        st.anchor_x, st.anchor_y, st.alignment_x = ax, ay, ax
        st.wrap_width = 1.0
        if box:
            st.use_box = True
            st.box_color = lin((255, 255, 255), 0.82)
            st.box_margin = 0.007
            st.box_roundness = 0.35
        fade(st, fs, fe, fi, fo, a)
        return st

    e = 1
    shot_pos = {}
    fade_in_next = False
    pending_out = []
    for kind, val in EDIT:
        if kind == "card":
            dur, lines = val
            n = int(round(dur * FPS))
            for k, (txt, y, size, style) in enumerate(lines):
                font = "bold" if style == "brand" else "disp" if style == "ink" else "reg"
                col = C_GREEN if style == "brand" else C_INK if style == "ink" else C_SUB
                text(f"card_{e}_{k}", 5 + k, e + 4 + 8 * k, e + n - 2, txt, size, col, 0.5, y, font, ax='CENTER',
                     fi=14, fo=12)
            e += n
        elif kind == "fadein":
            fade_in_next = True
        elif kind == "fadeout":
            pending_out.append(last)
        else:
            sh = SHOTS[val]
            st = S.new_scene(sh["name"], S3, 2, frame_start=e - (sh["f0"] - 1))
            st.frame_offset_start = sh["f0"] - 1
            st.frame_final_duration = sh["n"]
            st.scene_camera = sh["cam_ob"]
            st["src_f0"] = sh["f0"]
            st.blend_type = 'ALPHA_OVER'
            shot_pos[sh["name"]] = e
            if fade_in_next:
                for fr, v in ((e, 0.0), (e + 12, 1.0)):
                    st.blend_alpha = v
                    st.keyframe_insert("blend_alpha", frame=fr)
                fade_in_next = False
            last = (st, e, sh["n"])
            # caption
            if sh.get("cap"):
                head, sub = sh["cap"]
                fs, fe = e + 8, e + sh["n"] - 4
                text(f"cap_{sh['name']}", 3, fs, fe, head, 40, C_INK, 0.055, 0.172, "disp", box=True, fi=12, fo=10)
                text(f"sub_{sh['name']}", 4, fs + 6, fe, sub, 21, C_SUB, 0.055, 0.095, "reg", box=True, fi=12, fo=10)
            # exploded-view callouts
            if sh.get("track"):
                fs = e + sh["i0"]
                fe = e + sh["n"]
                for k, (txt, pts) in enumerate(sorted(sh["track"].items())):
                    dx, dy, left = sh["offs"][txt]
                    ch = 10 + 3 * k
                    dot = S.new_image(f"co_dot_{k}", os.path.join(HERE, "film_assets", "dot.png"), ch, fs,
                                      fit_method='ORIGINAL')
                    dot.directory = "//film_assets/"
                    dot.frame_final_duration = fe - fs
                    dot.transform.scale_x = dot.transform.scale_y = 13 * s / 48
                    ln = S.new_effect(f"co_line_{k}", 'COLOR', ch + 1, frame_start=fs, length=fe - fs)
                    ln.color = lin(C_INK)[:3]
                    lb = text(f"co_lbl_{k}", ch + 2, fs, fe, txt, 15, C_INK, 0, 0, "med",
                              ax='RIGHT' if left else 'LEFT', box=True, fi=10, fo=8)
                    lb.box_margin = 0.0045
                    L = math.hypot(dx, dy)
                    for j, (u, v) in enumerate(pts):
                        fr = fs + j
                        dot.transform.offset_x, dot.transform.offset_y = u - RX / 2, v - RY / 2
                        dot.transform.keyframe_insert("offset_x", frame=fr)
                        dot.transform.keyframe_insert("offset_y", frame=fr)
                        ln.transform.offset_x = u + dx / 2 - RX / 2
                        ln.transform.offset_y = v + dy / 2 - RY / 2
                        ln.transform.keyframe_insert("offset_x", frame=fr)
                        ln.transform.keyframe_insert("offset_y", frame=fr)
                        lb.location = ((u + dx + (-8 if left else 8) * s) / RX, (v + dy) / RY)
                        lb.keyframe_insert("location", frame=fr)
                    ln.transform.scale_x, ln.transform.scale_y = L / RX, 1.4 * s / RY
                    ln.transform.rotation = math.atan2(dy, dx)
                    fade(dot, fs, fe, 10, 8)
                    fade(ln, fs, fe, 10, 8)
            e += sh["n"]
    for st, e0, n in pending_out:
        for fr, v in ((e0 + n - 12, 1.0), (e0 + n, 0.0)):
            st.blend_alpha = v
            st.keyframe_insert("blend_alpha", frame=fr)
    bg = S.new_effect("background", 'COLOR', 1, frame_start=1, length=e - 1)
    bg.color = lin(C_BG)[:3]
    ED.frame_start, ED.frame_end = 1, e - 1
    # all keys in the edit are per-frame or simple fades: linear
    ad = ED.animation_data
    act = ad.action
    fcs = act.fcurves if hasattr(act, "fcurves") else \
        [fc for l in act.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'

    S3.frame_set(1)
    out = os.path.join(HERE, "reenvo_film.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print("SAVED", out, "3-D frames:", S3.frame_end, "edit frames:", ED.frame_end,
          "shots:", [(sh["name"], sh["f0"], sh["n"]) for sh in SHOTS])


runpy.run_path(os.path.join(HERE, "reenvo_machine.py"),
               init_globals={"FILM": True, "FILM_HOOK": hook}, run_name="__main__")
