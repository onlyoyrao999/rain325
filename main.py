#!/usr/bin/env python3
"""One Image: Rain Starts the Second the Laundry Goes Out.

Deterministic PIL drawing. Writes exactly one 1024x1024 PNG.
"""
import math
import os
from PIL import Image, ImageDraw

W = H = 1024
INK = (38, 42, 58)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def drop(d, cx, cy, s, fill=(45, 145, 255)):
    """Fat teardrop centred roughly at cx, cy; s = half-width."""
    d.polygon([(cx, cy - s * 2.1), (cx - s, cy + s * 0.35),
               (cx + s, cy + s * 0.35)], fill=fill)
    d.ellipse([cx - s, cy - s * 0.55, cx + s, cy + s * 1.45], fill=fill)
    d.ellipse([cx - s * 0.45, cy + s * 0.15, cx - s * 0.05, cy + s * 0.75],
              fill=(190, 230, 255))


def splash(d, cx, cy, s=34):
    for ang in (-70, -40, -12, 18, 48, 75):
        a = math.radians(ang - 90)
        x2, y2 = cx + math.cos(a) * s, cy + math.sin(a) * s * 0.75
        d.line([cx, cy, x2, y2], fill=(45, 145, 255), width=7)
        d.ellipse([x2 - 6, y2 - 6, x2 + 6, y2 + 6], fill=(45, 145, 255))
    d.ellipse([cx - s * 0.7, cy - 8, cx + s * 0.7, cy + 10],
              outline=(45, 145, 255), width=6)


def pin(d, x, y):
    d.rounded_rectangle([x - 8, y - 24, x + 8, y + 22], 5,
                        fill=(255, 190, 60), outline=INK, width=4)
    d.line([x, y - 20, x, y + 18], fill=INK, width=3)


def shirt(d, x, y, w, h, colour, stripe=None):
    """T-shirt hanging from line point (x, y) = top-left of body."""
    pts = [(x + w * 0.28, y), (x + w * 0.72, y),
           (x + w, y + h * 0.28), (x + w * 0.80, y + h * 0.48),
           (x + w * 0.80, y + h), (x + w * 0.20, y + h),
           (x + w * 0.20, y + h * 0.48), (x, y + h * 0.28)]
    d.polygon(pts, fill=colour, outline=INK, width=7)
    d.arc([x + w * 0.34, y - h * 0.10, x + w * 0.66, y + h * 0.18],
          0, 180, fill=INK, width=6)
    if stripe:
        d.rectangle([x + w * 0.20, y + h * 0.62, x + w * 0.80, y + h * 0.76],
                    fill=stripe)
        d.line([x + w * 0.20, y + h * 0.62, x + w * 0.80, y + h * 0.62],
               fill=INK, width=4)
        d.line([x + w * 0.20, y + h * 0.76, x + w * 0.80, y + h * 0.76],
               fill=INK, width=4)
    pin(d, x + w * 0.30, y - 4)
    pin(d, x + w * 0.70, y - 4)


def main():
    img = Image.new("RGB", (W, H), (135, 205, 235))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- sky: sunny gradient, storm gloom creeping from the right ----
    for y in range(880):
        t = y / 880
        d.line([0, y, W, y], fill=lerp((105, 195, 240), (255, 240, 175), t))
    for x in range(430, W):
        t = (x - 430) / (W - 430)
        d.line([x, 0, x, 700], fill=(70, 85, 115, int(150 * t)))

    # ---- smug sun, top-left, safely out of it ----
    sx, sy = 148, 138
    for i in range(12):
        a = i * math.pi / 6
        d.line([sx + math.cos(a) * 96, sy + math.sin(a) * 96,
                sx + math.cos(a) * 132, sy + math.sin(a) * 132],
               fill=(255, 175, 35), width=13)
    d.ellipse([sx - 88, sy - 88, sx + 88, sy + 88],
              fill=(255, 205, 45), outline=INK, width=7)
    d.arc([sx - 58, sy - 38, sx - 14, sy + 2], 15, 165, fill=INK, width=7)
    d.arc([sx + 14, sy - 38, sx + 58, sy + 2], 15, 165, fill=INK, width=7)
    d.arc([sx - 28, sy + 8, sx + 42, sy + 58], 10, 120, fill=INK, width=7)
    d.ellipse([sx - 72, sy + 22, sx - 38, sy + 46], fill=(255, 160, 90))
    d.ellipse([sx + 42, sy + 22, sx + 72, sy + 46], fill=(255, 160, 90))

    # ---- huge storm cloud looming over the line, eyes on the laundry ----
    cloud = (52, 66, 92)
    for box in [(400, -90, 760, 250), (590, -120, 980, 270),
                (790, -80, 1130, 240), (470, 40, 820, 300),
                (700, 30, 1060, 290)]:
        d.ellipse(box, fill=cloud)
    for box in [(450, 120, 780, 300), (680, 110, 1030, 295)]:
        d.ellipse(box, fill=(72, 88, 116))
    # belly outline hint
    d.arc([470, 90, 820, 315], 15, 150, fill=INK, width=7)
    d.arc([700, 80, 1045, 300], 20, 145, fill=INK, width=7)
    # waiting eyes, pupils aimed down at the washing
    for ex in (665, 790):
        d.ellipse([ex - 42, 108, ex + 42, 192], fill=(255, 255, 255),
                  outline=INK, width=6)
        d.ellipse([ex - 17, 148, ex + 17, 184], fill=INK)
        d.ellipse([ex - 7, 152, ex + 5, 166], fill=(255, 255, 255))
    # sly flat grin
    d.arc([672, 168, 800, 248], 15, 150, fill=(255, 255, 255), width=9)

    # ---- hedge + fence filling the midground ----
    for hx in range(-40, 1060, 118):
        d.ellipse([hx, 742, hx + 170, 892], fill=(58, 150, 78), outline=INK, width=5)
    for hx in range(20, 1060, 118):
        d.ellipse([hx, 716, hx + 130, 842], fill=(76, 172, 88), outline=INK, width=5)
    # ---- ground ----
    d.rectangle([0, 862, W, H], fill=(78, 175, 82))
    d.ellipse([-220, 800, 620, 980], fill=(96, 195, 92))
    d.ellipse([520, 815, 1240, 990], fill=(66, 162, 76))
    for i in range(46):
        gx = (i * 173) % 1010 + 8
        gy = 900 + (i * 67) % 105
        d.line([gx, gy, gx - 7, gy - 26], fill=(35, 125, 50), width=5)
        d.line([gx + 8, gy, gx + 15, gy - 22], fill=(35, 125, 50), width=5)
    for fx, fy, fc in [(90, 940, (255, 105, 150)), (330, 975, (255, 220, 70)),
                       (520, 930, (255, 255, 255)), (955, 965, (255, 105, 150))]:
        for k in range(5):
            a = k * 2 * math.pi / 5
            d.ellipse([fx + math.cos(a) * 13 - 9, fy + math.sin(a) * 13 - 9,
                       fx + math.cos(a) * 13 + 9, fy + math.sin(a) * 13 + 9],
                      fill=fc)
        d.ellipse([fx - 8, fy - 8, fx + 8, fy + 8], fill=(255, 170, 40))

    # ---- clothesline poles + sagging line ----
    d.line([86, 352, 86, 892], fill=(120, 78, 45), width=20)
    d.line([948, 292, 948, 892], fill=(120, 78, 45), width=20)
    d.line([86, 352, 86, 892], fill=INK, width=3)
    d.line([948, 292, 948, 892], fill=INK, width=3)

    def line_y(x):
        t = (x - 86) / (948 - 86)
        return 352 + (292 - 352) * t + 46 * 4 * t * (1 - t)

    pts = [(x, line_y(x)) for x in range(86, 949, 12)]
    d.line(pts, fill=INK, width=6)

    # ---- fresh, bright, still-dry laundry ----
    # big sheet, left
    sx0, sy0 = 128, line_y(215)
    sheet = [(sx0, sy0), (sx0 + 185, line_y(313) - 6)]
    for i in range(6, -1, -1):
        sheet.append((sx0 + i * 185 / 6, sy0 + 238 + (16 if i % 2 else -4)))
    d.polygon(sheet, fill=(255, 252, 240), outline=INK, width=7)
    for i, yy in enumerate((70, 118, 166)):
        d.line([sx0 + 12, sy0 + yy, sx0 + 173, sy0 + yy - 8],
               fill=(110, 185, 240) if i % 2 == 0 else (255, 150, 170), width=13)
    pin(d, sx0 + 22, sy0 - 2)
    pin(d, sx0 + 162, sy0 - 8)

    # red shirt
    shirt(d, 338, line_y(415), 168, 205, (238, 64, 64), stripe=(255, 235, 120))
    # teal trousers
    tx, ty = 522, line_y(580)
    d.polygon([(tx, ty), (tx + 128, ty - 8), (tx + 120, ty + 228),
               (tx + 76, ty + 228), (tx + 62, ty + 92), (tx + 48, ty + 228),
               (tx + 6, ty + 228)], fill=(25, 165, 170), outline=INK, width=7)
    d.rectangle([tx, ty, tx + 128, ty + 34], fill=(18, 120, 130))
    d.line([tx, ty + 34, tx + 128, ty + 26], fill=INK, width=5)
    pin(d, tx + 20, ty - 2)
    pin(d, tx + 108, ty - 10)
    # underwear — the item that makes it personal, fully on show
    ux, uy = 664, line_y(722)
    d.polygon([(ux, uy), (ux + 122, uy - 8), (ux + 114, uy + 98),
               (ux + 82, uy + 76), (ux + 61, uy + 92), (ux + 40, uy + 76),
               (ux + 8, uy + 98)], fill=(255, 255, 255), outline=INK, width=7)
    d.rectangle([ux, uy - 2, ux + 122, uy + 28], fill=(238, 64, 64))
    d.line([ux, uy + 28, ux + 122, uy + 20], fill=INK, width=5)
    d.arc([ux + 8, uy + 44, ux + 56, uy + 100], 20, 160, fill=INK, width=5)
    d.arc([ux + 66, uy + 44, ux + 114, uy + 100], 20, 160, fill=INK, width=5)
    pin(d, ux + 20, uy - 4)
    pin(d, ux + 102, uy - 12)
    # pair of small socks, the last things hung, far right
    for kx, ky, col, band in [(806, line_y(828), (255, 130, 180), (255, 255, 255)),
                              (874, line_y(896), (255, 190, 45), (140, 85, 220))]:
        d.polygon([(kx, ky), (kx + 44, ky - 5), (kx + 44, ky + 74),
                   (kx + 80, ky + 102), (kx + 72, ky + 134),
                   (kx + 22, ky + 124), (kx, ky + 98)],
                  fill=col, outline=INK, width=7)
        d.rectangle([kx, ky - 2, kx + 44, ky + 22], fill=band)
        d.line([kx, ky + 22, kx + 44, ky + 17], fill=INK, width=4)
        pin(d, kx + 22, ky - 7)

    # ---- owner: big face, just lowered arms, empty basket ----
    ox, oy = 712, 668          # head centre
    # torso
    d.polygon([(ox - 118, 1024), (ox - 104, 790), (ox - 52, 752),
               (ox + 66, 752), (ox + 118, 792), (ox + 130, 1024)],
              fill=(140, 85, 220), outline=INK, width=7)
    d.rectangle([ox - 108, 902, ox + 122, 940], fill=(255, 205, 45))
    # arms down to the basket
    d.line([ox - 96, 806, ox - 150, 918], fill=(140, 85, 220), width=46)
    d.line([ox + 104, 806, ox + 158, 912], fill=(140, 85, 220), width=46)
    d.line([ox - 96, 806, ox - 150, 918], fill=INK, width=4)
    d.line([ox + 104, 806, ox + 158, 912], fill=INK, width=4)
    # head, tilted up
    d.ellipse([ox - 112, oy - 118, ox + 112, oy + 118],
              fill=(255, 205, 165), outline=INK, width=8)
    # ears
    d.ellipse([ox - 132, oy - 6, ox - 100, oy + 46], fill=(255, 205, 165),
              outline=INK, width=6)
    d.ellipse([ox + 100, oy - 6, ox + 132, oy + 46], fill=(255, 205, 165),
              outline=INK, width=6)
    # hair swoop, kept high so both brows read
    d.pieslice([ox - 114, oy - 140, ox + 114, oy + 6], 180, 360,
               fill=(92, 58, 36))
    d.ellipse([ox - 112, oy - 130, ox + 24, oy - 76], fill=(92, 58, 36))
    d.ellipse([ox - 16, oy - 136, ox + 112, oy - 80], fill=(92, 58, 36))
    d.arc([ox - 112, oy - 138, ox + 112, oy - 52], 185, 355, fill=INK, width=6)
    # wide eyes looking UP at the cloud
    for ex in (ox - 48, ox + 48):
        d.ellipse([ex - 34, oy - 44, ex + 34, oy + 34], fill=(255, 255, 255),
                  outline=INK, width=6)
        d.ellipse([ex - 14, oy - 42, ex + 14, oy - 12], fill=INK)
        d.ellipse([ex - 5, oy - 40, ex + 6, oy - 29], fill=(255, 255, 255))
    # one brow raised high, the other flat — realization
    d.arc([ox - 88, oy - 88, ox - 10, oy - 40], 200, 345, fill=INK, width=10)
    d.line([ox + 14, oy - 56, ox + 84, oy - 62], fill=INK, width=10)
    # nose + flat, tight mouth
    d.line([ox + 4, oy + 6, ox - 8, oy + 38], fill=INK, width=6)
    d.line([ox - 8, oy + 38, ox + 12, oy + 40], fill=INK, width=6)
    d.line([ox - 42, oy + 78, ox + 44, oy + 74], fill=INK, width=9)
    d.line([ox + 44, oy + 74, ox + 58, oy + 86], fill=INK, width=7)
    d.ellipse([ox - 92, oy + 42, ox - 52, oy + 70], fill=(255, 165, 140))
    d.ellipse([ox + 56, oy + 42, ox + 94, oy + 70], fill=(255, 165, 140))
    # hands on basket rim
    d.ellipse([ox - 178, 892, ox - 122, 944], fill=(255, 205, 165),
              outline=INK, width=6)
    d.ellipse([ox + 130, 886, ox + 186, 938], fill=(255, 205, 165),
              outline=INK, width=6)
    # empty laundry basket in front
    bx, by = ox, 918
    d.polygon([(bx - 168, by), (bx + 168, by), (bx + 128, by + 104),
               (bx - 128, by + 104)], fill=(245, 170, 80), outline=INK, width=7)
    d.ellipse([bx - 168, by - 30, bx + 168, by + 34], fill=(255, 225, 170),
              outline=INK, width=7)
    d.ellipse([bx - 138, by - 18, bx + 138, by + 22], fill=(214, 145, 70))
    for i in range(-3, 4):
        d.line([bx + i * 42, by + 26, bx + i * 34, by + 98],
               fill=(170, 105, 45), width=8)
    d.line([bx - 152, by + 58, bx + 152, by + 58], fill=(170, 105, 45), width=8)

    # ---- cat, dry under its own little umbrella, smirking ----
    cx, cy = 232, 818
    # sitting body first, head on top of it
    d.ellipse([cx - 78, cy + 34, cx + 78, cy + 150], fill=(70, 72, 92),
              outline=INK, width=7)
    d.ellipse([cx - 34, cy + 78, cx + 34, cy + 146], fill=(150, 152, 175))
    d.ellipse([cx - 72, cy + 128, cx - 18, cy + 156], fill=(70, 72, 92),
              outline=INK, width=6)
    d.ellipse([cx + 18, cy + 128, cx + 72, cy + 156], fill=(70, 72, 92),
              outline=INK, width=6)
    d.line([cx + 58, cy + 96, cx + 34, cy - 108], fill=INK, width=9)
    d.ellipse([cx - 72, cy - 62, cx + 72, cy + 82], fill=(70, 72, 92),
              outline=INK, width=7)
    d.polygon([(cx - 62, cy - 44), (cx - 52, cy - 96), (cx - 16, cy - 60)],
              fill=(70, 72, 92), outline=INK, width=6)
    d.polygon([(cx + 62, cy - 44), (cx + 52, cy - 96), (cx + 16, cy - 60)],
              fill=(70, 72, 92), outline=INK, width=6)
    d.polygon([(cx - 52, cy - 58), (cx - 47, cy - 82), (cx - 28, cy - 60)],
              fill=(255, 160, 190))
    d.polygon([(cx + 52, cy - 58), (cx + 47, cy - 82), (cx + 28, cy - 60)],
              fill=(255, 160, 190))
    d.arc([cx - 46, cy - 34, cx - 10, cy - 2], 15, 165, fill=(255, 255, 255), width=7)
    d.arc([cx + 10, cy - 34, cx + 46, cy - 2], 15, 165, fill=(255, 255, 255), width=7)
    d.polygon([(cx - 8, cy + 8), (cx + 8, cy + 8), (cx, cy + 20)],
              fill=(255, 140, 170))
    d.arc([cx - 6, cy + 12, cx + 42, cy + 44], 0, 130, fill=(255, 255, 255), width=7)
    for sgn in (-1, 1):
        d.line([cx + sgn * 30, cy + 14, cx + sgn * 78, cy + 6],
               fill=(255, 255, 255), width=4)
        d.line([cx + sgn * 30, cy + 26, cx + sgn * 76, cy + 32],
               fill=(255, 255, 255), width=4)
    d.arc([cx + 52, cy + 18, cx + 138, cy + 92], 300, 130, fill=(70, 72, 92), width=20)
    # umbrella canopy over the cat (stick drawn behind its head, above)
    d.pieslice([cx - 138, cy - 196, cx + 150, cy - 44], 180, 360,
               fill=(238, 64, 64), outline=INK, width=7)
    for i in range(4):
        ux0 = cx - 138 + i * 72
        d.pieslice([ux0, cy - 196, ux0 + 72, cy - 44], 180, 360,
                   fill=(255, 235, 120) if i % 2 else (238, 64, 64))
    d.pieslice([cx - 138, cy - 196, cx + 150, cy - 44], 180, 360,
               outline=INK, width=7)
    for i in range(5):
        d.arc([cx - 138 + i * 58, cy - 140, cx - 80 + i * 58, cy - 96],
              0, 180, fill=INK, width=6)
    d.line([cx + 6, cy - 196, cx + 6, cy - 222], fill=INK, width=8)
    d.ellipse([cx - 4, cy - 234, cx + 16, cy - 214], fill=(255, 205, 45),
              outline=INK, width=5)
    d.ellipse([cx + 40, cy + 78, cx + 78, cy + 112], fill=(70, 72, 92),
              outline=INK, width=6)

    # ---- first FAT drops: only over the laundry, of course ----
    drop(d, 432, 292, 27)          # about to hit the red shirt
    drop(d, 585, 262, 20)
    drop(d, 640, 300, 16)
    drop(d, 852, 240, 23)
    drop(d, 512, 438, 17)
    drop(d, 655, 470, 18)
    drop(d, 905, 428, 18)
    drop(d, 788, 478, 15)
    # one drop falling straight for the owner's nose
    drop(d, ox + 2, oy - 148, 25)
    splash(d, 408, line_y(415) + 88, 36)   # first hit, on the shirt
    splash(d, 562, ty + 128, 27)           # second, on a trouser leg
    splash(d, ox + 2, oy + 44, 17)        # and one has just landed on his nose

    # ---- puddle just starting under the line, clear of the basket ----
    d.ellipse([352, 948, 560, 998], fill=(120, 195, 245), outline=INK, width=5)
    d.ellipse([402, 959, 510, 988], outline=(255, 255, 255), width=5)
    d.ellipse([438, 965, 478, 982], outline=(255, 255, 255), width=4)

    out = os.environ.get("OUTPUT", "/output/entry.png")
    try:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        img.save(out, "PNG", optimize=True)
    except OSError:
        img.save("entry.png", "PNG", optimize=True)


if __name__ == "__main__":
    main()
