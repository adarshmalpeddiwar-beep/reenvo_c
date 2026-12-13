"""Overlay captions + exploded-view callouts on rendered frames (system python + Pillow).

python3 annotate.py <frames_dir> <labels.json> <out_dir>
Frames are named f_0001.png ... ; output keeps the same names.
"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont

src, lab, dst = sys.argv[1:4]
os.makedirs(dst, exist_ok=True)
L = {int(k): v for k, v in json.load(open(lab)).items()} if os.path.exists(lab) else {}
FB = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FR = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
GREEN = (12, 140, 82)
INK = (22, 28, 30)

# (first frame, last frame, tag, title)
CAPTIONS = [
    (1, 149, "reenvo  /  Smart Hygiene  /  3D mechanism study", "Drop a used cup on the LEFT - collect it washed, sterilised and dry on the RIGHT"),
    (150, 245, "01  Infeed", "Gated chute drops the cup; the flip wheel turns it mouth-down onto the rails"),
    (246, 345, "02  Process tunnel", "Walking beam indexes 104 mm; spindles rise: wash 60 °C / rinse 85 °C / UV-C / hot air"),
    (346, 480, "03  Outfeed", "Outfeed wheel turns the cup upright; the fork ejector nests it into the dispenser stack"),
    (481, 9999, "04  Exploded view", "12 sub-assemblies, industrial off-the-shelf parts"),
]


def font(path, size):
    return ImageFont.truetype(path, size)


def draw_caption(im, f):
    W, H = im.size
    s = W / 1280
    for a, b, tag, title in CAPTIONS:
        if a <= f <= b:
            fade = min(1.0, (f - a + 1) / 10, (b - f + 1) / 6 if b < 9999 else 1.0)
            ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            x, y = int(28 * s), int(H - 78 * s)
            al = int(255 * fade)
            # soft panel behind text
            tw = d.textlength(title, font=font(FS, int(22 * s)))
            d.rounded_rectangle([x - 14 * s, y - 14 * s, x + tw + 18 * s, y + 58 * s], radius=10 * s,
                                fill=(255, 255, 255, int(150 * fade)))
            d.rectangle([x, y + 3 * s, x + 18 * s, y + 6 * s], fill=GREEN + (al,))
            d.text((x + 26 * s, y - 4 * s), tag, font=font(FS, int(14 * s)), fill=GREEN + (al,))
            d.text((x, y + 18 * s), title, font=font(FS, int(22 * s)), fill=INK + (al,))
            im.alpha_composite(ov)
    # brand mark
    d = ImageDraw.Draw(im)
    d.text((int(28 * s), int(22 * s)), "reenvo", font=font(FB, int(22 * s)), fill=GREEN + (255,))
    d.text((int(112 * s), int(29 * s)), "/  cup wash · sterilise · dry", font=font(FR, int(13 * s)), fill=INK + (200,))


def draw_callouts(im, f):
    if f not in L:
        return
    ex = L[f]["ex"]
    a = max(0.0, min(1.0, (ex - 0.92) * 14))
    if a <= 0:
        return
    W, H = im.size
    s = W / 1280
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fnt = font(FS, int(15 * s))
    al = int(255 * a)
    used = []
    for txt, u, v in sorted(L[f]["labels"], key=lambda t: t[2]):
        u, v = u * W / L[f].get("rx", W), v * H / L[f].get("ry", H)
        left = u < W * 0.5
        dx = -70 * s if left else 70 * s
        tx, ty = u + dx, max(22 * s, min(H - 120 * s, v - 34 * s))
        # nudge to avoid overlapping a previous label
        for (ux, uy) in used:
            if abs(ty - uy) < 22 * s and abs(tx - ux) < 260 * s:
                ty = uy + 24 * s
        used.append((tx, ty))
        tw = d.textlength(txt, font=fnt)
        x0 = tx - tw - 6 * s if left else tx + 6 * s
        d.line([(u, v), (tx, ty), (x0 + (tw + 6 * s if left else -6 * s), ty)], fill=INK + (al,), width=max(1, int(1.3 * s)))
        d.ellipse([u - 4 * s, v - 4 * s, u + 4 * s, v + 4 * s], fill=GREEN + (al,), outline=(255, 255, 255, al))
        d.rounded_rectangle([x0 - 5 * s, ty - 11 * s, x0 + tw + 5 * s, ty + 11 * s], radius=4 * s,
                            fill=(255, 255, 255, int(205 * a)))
        d.text((x0, ty), txt, font=fnt, fill=INK + (al,), anchor="lm")
    im.alpha_composite(ov)


for fn in sorted(os.listdir(src)):
    if not fn.endswith(".png"):
        continue
    f = int(fn[2:6])
    im = Image.open(os.path.join(src, fn)).convert("RGBA")
    draw_callouts(im, f)
    draw_caption(im, f)
    im.convert("RGB").save(os.path.join(dst, fn))
print("done")
