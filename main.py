#!/usr/bin/env python3
"""One Image: Rain Starts the Second the Laundry Goes Out.

Stdlib-only rasterizer (math, os, struct, zlib). No PIL / numpy / fonts.
Draws at 2x supersampling, box-downsamples, writes one 1024x1024 PNG.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
W2 = W * SS
H2 = H * SS
INK = (38, 42, 58)
buf = bytearray(W2 * H2 * 3)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------- low-level rasterizer (coords in 1024 space) ----------
def hline(x0, x1, y, c, alpha=255):
    """Horizontal span in supersampled pixels."""
    if y < 0 or y >= H2:
        return
    x0 = max(0, int(x0)); x1 = min(W2 - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W2 + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[i:i + n * 3] = bytes(c) * n
    else:
        a = alpha / 255.0
        for k in range(n):
            j = i + k * 3
            buf[j] = int(buf[j] * (1 - a) + c[0] * a)
            buf[j + 1] = int(buf[j + 1] * (1 - a) + c[1] * a)
            buf[j + 2] = int(buf[j + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c, alpha=255):
    for y in range(int(y0 * SS), int(y1 * SS)):
        hline(x0 * SS, x1 * SS - 1, y, c, alpha)


def ellipse(cx, cy, rx, ry, c, alpha=255, rot=0.0):
    if rot:
        ca, sa = math.cos(rot), math.sin(rot)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        eyt = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        for yy in range(int((cy - eyt) * SS), int((cy + eyt) * SS) + 1):
            y = yy / SS - cy
            # solve quadratic in x for rotated ellipse row span
            # ((x ca + y sa)/rx)^2 + ((-x sa + y ca)/ry)^2 = 1
            A = (ca / rx) ** 2 + (sa / ry) ** 2
            B = 2 * y * (ca * sa / rx ** 2 - sa * ca / ry ** 2)
            C = (y * sa / rx) ** 2 + (y * ca / ry) ** 2 - 1
            disc = B * B - 4 * A * C
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            xa = (-B - sq) / (2 * A); xb = (-B + sq) / (2 * A)
            hline((cx + xa) * SS, (cx + xb) * SS, yy, c, alpha)
        return
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        y = yy / SS - cy
        t = 1.0 - (y / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        hline((cx - dx) * SS, (cx + dx) * SS, yy, c, alpha)


def disk(cx, cy, r, c, alpha=255):
    ellipse(cx, cy, r, r, c, alpha)


def line(x0, y0, x1, y1, c, w=6, alpha=255):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        disk(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2.0, c, alpha)


def polyline(pts, c, w=6, closed=False):
    n = len(pts)
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        a = pts[i]; b = pts[(i + 1) % n]
        line(a[0], a[1], b[0], b[1], c, w)
    for p in pts:
        disk(p[0], p[1], w / 2.0, c)


def polygon(pts, c, outline=None, ow=7):
    ys = [p[1] for p in pts]
    n = len(pts)
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(xs[i] * SS, xs[i + 1] * SS, yy, c)
    if outline:
        polyline(pts, outline, ow, closed=True)


def arc(cx, cy, rx, ry, start, end, c, w=7):
    """PIL-style angles: degrees, 0 at 3 o'clock, clockwise (y down)."""
    if end < start:
        end += 360
    sweep = math.radians(end - start)
    steps = max(8, int(max(rx, ry) * sweep / max(1.0, w * 0.35)))
    prev = None
    for i in range(steps + 1):
        a = math.radians(start) + sweep * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], c, w)
        prev = p


def ellipse_o(cx, cy, rx, ry, c, outline=INK, ow=7):
    ellipse(cx, cy, rx, ry, c)
    if outline:
        arc(cx, cy, rx, ry, 0, 360, outline, ow)


def sector(cx, cy, rx, ry, start, end, c):
    """Wedge of an ellipse between two PIL-style angles (for canopy stripes)."""
    pts = [(cx, cy)]
    steps = 24
    for i in range(steps + 1):
        a = math.radians(start + (end - start) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polygon(pts, c)


def pieslice(cx, cy, rx, ry, start, end, c, outline=None, ow=7):
    if end < start:
        end += 360
    pts = [(cx, cy)]
    steps = 48
    for i in range(steps + 1):
        a = math.radians(start + (end - start) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polygon(pts, c)
    if outline:
        arc(cx, cy, rx, ry, start, end, outline, ow)
        line(pts[1][0], pts[1][1], pts[-1][0], pts[-1][1], outline, ow)


# ---------- scene helpers ----------
def drop(cx, cy, s, fill=(45, 145, 255)):
    polygon([(cx, cy - s * 2.1), (cx - s, cy + s * 0.35),
             (cx + s, cy + s * 0.35)], fill)
    ellipse(cx, cy + s * 0.45, s, s, fill)
    ellipse(cx - s * 0.25, cy + s * 0.45, s * 0.2, s * 0.3, (190, 230, 255))


def splash(cx, cy, s=34):
    for ang in (-70, -40, -12, 18, 48, 75):
        a = math.radians(ang - 90)
        x2, y2 = cx + math.cos(a) * s, cy + math.sin(a) * s * 0.75
        line(cx, cy, x2, y2, (45, 145, 255), 7)
        disk(x2, y2, 6, (45, 145, 255))
    arc(cx, cy + 1, s * 0.7, 9, 0, 360, (45, 145, 255), 6)


def pin(x, y):
    rect(x - 8, y - 24, x + 8, y + 22, (255, 190, 60))
    polyline([(x - 8, y - 24), (x + 8, y - 24), (x + 8, y + 22),
              (x - 8, y + 22)], INK, 4, closed=True)
    line(x, y - 20, x, y + 18, INK, 3)


def shirt(x, y, w, h, colour, stripe=None):
    pts = [(x + w * 0.28, y), (x + w * 0.72, y),
           (x + w, y + h * 0.28), (x + w * 0.80, y + h * 0.48),
           (x + w * 0.80, y + h), (x + w * 0.20, y + h),
           (x + w * 0.20, y + h * 0.48), (x, y + h * 0.28)]
    polygon(pts, colour, INK, 7)
    arc(x + w * 0.5, y + h * 0.04, w * 0.16, h * 0.14, 0, 180, INK, 6)
    if stripe:
        rect(x + w * 0.20, y + h * 0.62, x + w * 0.80, y + h * 0.76, stripe)
        line(x + w * 0.20, y + h * 0.62, x + w * 0.80, y + h * 0.62, INK, 4)
        line(x + w * 0.20, y + h * 0.76, x + w * 0.80, y + h * 0.76, INK, 4)
    pin(x + w * 0.30, y - 4)
    pin(x + w * 0.70, y - 4)


def draw():
    # ---- sky: sunny gradient + storm gloom from the right ----
    for y in range(880):
        c = lerp((105, 195, 240), (255, 240, 175), y / 880)
        rect(0, y, W, y + 1, c)
    for x in range(430, W, 8):
        t = (x - 430) / (W - 430)
        rect(x, 0, min(W, x + 8), 700, (70, 85, 115), int(150 * t))

    # ---- smug sun, top-left ----
    sx, sy = 148, 138
    for i in range(12):
        a = i * math.pi / 6
        line(sx + math.cos(a) * 96, sy + math.sin(a) * 96,
             sx + math.cos(a) * 132, sy + math.sin(a) * 132, (255, 175, 35), 13)
    ellipse_o(sx, sy, 88, 88, (255, 205, 45), INK, 7)
    arc(sx - 36, sy - 18, 22, 20, 15, 165, INK, 7)   # closed smug eye
    arc(sx + 36, sy - 18, 22, 20, 15, 165, INK, 7)
    arc(sx + 7, sy + 33, 35, 25, 10, 120, INK, 7)    # smirk
    ellipse(sx - 55, sy + 34, 17, 12, (255, 160, 90))
    ellipse(sx + 57, sy + 34, 15, 12, (255, 160, 90))

    # ---- huge grinning storm cloud over the laundry ----
    cloud = (52, 66, 92)
    for cx, cy, rx, ry in [(580, 80, 180, 170), (785, 75, 195, 195),
                           (960, 80, 170, 160), (645, 170, 175, 130),
                           (880, 160, 180, 130)]:
        ellipse(cx, cy, rx, ry, cloud)
    ellipse(615, 210, 165, 90, (72, 88, 116))
    ellipse(855, 202, 175, 92, (72, 88, 116))
    for ex in (665, 790):                            # eyes on the washing
        ellipse_o(ex, 150, 42, 42, (255, 255, 255), INK, 6)
        ellipse(ex, 166, 17, 18, INK)
        ellipse(ex - 1, 159, 6, 7, (255, 255, 255))
    arc(736, 208, 64, 40, 15, 150, (255, 255, 255), 9)  # sly grin

    # ---- hedge + ground ----
    for hx in range(-40, 1060, 118):
        ellipse_o(hx + 85, 817, 85, 75, (58, 150, 78), INK, 5)
    for hx in range(20, 1060, 118):
        ellipse_o(hx + 65, 779, 65, 63, (76, 172, 88), INK, 5)
    rect(0, 862, W, H, (78, 175, 82))
    ellipse(200, 890, 420, 90, (96, 195, 92))
    ellipse(880, 902, 360, 88, (66, 162, 76))
    for i in range(46):
        gx = (i * 173) % 1010 + 8
        gy = 900 + (i * 67) % 105
        line(gx, gy, gx - 7, gy - 26, (35, 125, 50), 5)
        line(gx + 8, gy, gx + 15, gy - 22, (35, 125, 50), 5)
    for fx, fy, fc in [(90, 940, (255, 105, 150)), (330, 975, (255, 220, 70)),
                       (520, 930, (255, 255, 255)), (955, 965, (255, 105, 150))]:
        for k in range(5):
            a = k * 2 * math.pi / 5
            disk(fx + math.cos(a) * 13, fy + math.sin(a) * 13, 9, fc)
        disk(fx, fy, 8, (255, 170, 40))

    # ---- clothesline ----
    line(86, 352, 86, 892, (120, 78, 45), 20)
    line(948, 292, 948, 892, (120, 78, 45), 20)

    def line_y(x):
        t = (x - 86) / (948 - 86)
        return 352 + (292 - 352) * t + 46 * 4 * t * (1 - t)

    polyline([(x, line_y(x)) for x in range(86, 949, 24)], INK, 6)

    # sheet
    sx0, sy0 = 128, line_y(215)
    sheet = [(sx0, sy0), (sx0 + 185, line_y(313) - 6)]
    for i in range(6, -1, -1):
        sheet.append((sx0 + i * 185 / 6, sy0 + 238 + (16 if i % 2 else -4)))
    polygon(sheet, (255, 252, 240), INK, 7)
    for i, yy in enumerate((70, 118, 166)):
        line(sx0 + 12, sy0 + yy, sx0 + 173, sy0 + yy - 8,
             (110, 185, 240) if i % 2 == 0 else (255, 150, 170), 13)
    pin(sx0 + 22, sy0 - 2); pin(sx0 + 162, sy0 - 8)
    # red shirt
    shirt(338, line_y(415), 168, 205, (238, 64, 64), stripe=(255, 235, 120))
    # teal trousers
    tx, ty = 522, line_y(580)
    polygon([(tx, ty), (tx + 128, ty - 8), (tx + 120, ty + 228),
             (tx + 76, ty + 228), (tx + 62, ty + 92), (tx + 48, ty + 228),
             (tx + 6, ty + 228)], (25, 165, 170), INK, 7)
    rect(tx, ty, tx + 128, ty + 34, (18, 120, 130))
    line(tx, ty + 34, tx + 128, ty + 26, INK, 5)
    pin(tx + 20, ty - 2); pin(tx + 108, ty - 10)
    # underwear
    ux, uy = 664, line_y(722)
    polygon([(ux, uy), (ux + 122, uy - 8), (ux + 114, uy + 98),
             (ux + 82, uy + 76), (ux + 61, uy + 92), (ux + 40, uy + 76),
             (ux + 8, uy + 98)], (255, 255, 255), INK, 7)
    rect(ux, uy - 2, ux + 122, uy + 28, (238, 64, 64))
    line(ux, uy + 28, ux + 122, uy + 20, INK, 5)
    arc(ux + 32, uy + 72, 24, 28, 20, 160, INK, 5)
    arc(ux + 90, uy + 72, 24, 28, 20, 160, INK, 5)
    pin(ux + 20, uy - 4); pin(ux + 102, uy - 12)
    # socks
    for kx, ky, col, band in [(806, line_y(828), (255, 130, 180), (255, 255, 255)),
                              (874, line_y(896), (255, 190, 45), (140, 85, 220))]:
        polygon([(kx, ky), (kx + 44, ky - 5), (kx + 44, ky + 74),
                 (kx + 80, ky + 102), (kx + 72, ky + 134),
                 (kx + 22, ky + 124), (kx, ky + 98)], col, INK, 7)
        rect(kx, ky - 2, kx + 44, ky + 22, band)
        line(kx, ky + 22, kx + 44, ky + 17, INK, 4)
        pin(kx + 22, ky - 7)

    # ---- owner with empty basket, face tilted up ----
    ox, oy = 712, 668
    polygon([(ox - 118, 1024), (ox - 104, 790), (ox - 52, 752),
             (ox + 66, 752), (ox + 118, 792), (ox + 130, 1024)],
            (140, 85, 220), INK, 7)
    rect(ox - 108, 902, ox + 122, 940, (255, 205, 45))
    line(ox - 96, 806, ox - 150, 918, (140, 85, 220), 46)
    line(ox + 104, 806, ox + 158, 912, (140, 85, 220), 46)
    ellipse_o(ox - 116, oy + 20, 16, 26, (255, 205, 165), INK, 6)
    ellipse_o(ox + 116, oy + 20, 16, 26, (255, 205, 165), INK, 6)
    ellipse_o(ox, oy, 112, 118, (255, 205, 165), INK, 8)
    # hair cap: top arc + curved hairline high on the forehead (brows show)
    hair = []
    for i in range(25):
        a = math.radians(180 + 180 * i / 24)
        hair.append((ox + 114 * math.cos(a), oy - 52 + 76 * math.sin(a)))
    for i in range(24, -1, -1):
        t = i / 24
        hair.append((ox - 108 + 216 * t,
                     oy - 58 - 26 * math.sin(math.pi * t) + 10 * t))
    polygon(hair, (92, 58, 36))
    arc(ox, oy - 52, 114, 76, 180, 360, INK, 6)
    polyline(hair[25:], INK, 5)
    for ex in (ox - 48, ox + 48):                    # wide eyes looking up
        ellipse_o(ex, oy - 5, 34, 39, (255, 255, 255), INK, 6)
        ellipse(ex, oy - 27, 14, 15, INK)
        ellipse(ex, oy - 34, 5, 6, (255, 255, 255))
    arc(ox - 49, oy - 64, 39, 24, 200, 345, INK, 10)  # brow raised
    line(ox + 14, oy - 56, ox + 84, oy - 62, INK, 10)
    line(ox + 4, oy + 6, ox - 8, oy + 38, INK, 6)
    line(ox - 8, oy + 38, ox + 12, oy + 40, INK, 6)
    line(ox - 42, oy + 78, ox + 44, oy + 74, INK, 9)  # tight flat mouth
    line(ox + 44, oy + 74, ox + 58, oy + 86, INK, 7)
    ellipse(ox - 72, oy + 56, 20, 14, (255, 165, 140))
    ellipse(ox + 75, oy + 56, 19, 14, (255, 165, 140))
    ellipse_o(ox - 150, 918, 28, 26, (255, 205, 165), INK, 6)
    ellipse_o(ox + 158, 912, 28, 26, (255, 205, 165), INK, 6)
    bx, by = ox, 918                                  # empty basket
    polygon([(bx - 168, by), (bx + 168, by), (bx + 128, by + 104),
             (bx - 128, by + 104)], (245, 170, 80), INK, 7)
    ellipse_o(bx, by + 2, 168, 32, (255, 225, 170), INK, 7)
    ellipse(bx, by + 2, 138, 20, (214, 145, 70))
    for i in range(-3, 4):
        line(bx + i * 42, by + 26, bx + i * 34, by + 98, (170, 105, 45), 8)
    line(bx - 152, by + 58, bx + 152, by + 58, (170, 105, 45), 8)

    # ---- cat dry under its own umbrella, smirking ----
    cx, cy = 232, 818
    ellipse_o(cx, cy + 92, 78, 58, (70, 72, 92), INK, 7)
    ellipse(cx, cy + 112, 34, 34, (150, 152, 175))
    ellipse_o(cx - 45, cy + 142, 27, 14, (70, 72, 92), INK, 6)
    ellipse_o(cx + 45, cy + 142, 27, 14, (70, 72, 92), INK, 6)
    line(cx + 59, cy + 88, cx + 6, cy - 108, INK, 9)  # stick, behind head
    ellipse_o(cx, cy + 10, 72, 72, (70, 72, 92), INK, 7)
    polygon([(cx - 62, cy - 44), (cx - 52, cy - 96), (cx - 16, cy - 60)],
            (70, 72, 92), INK, 6)
    polygon([(cx + 62, cy - 44), (cx + 52, cy - 96), (cx + 16, cy - 60)],
            (70, 72, 92), INK, 6)
    polygon([(cx - 52, cy - 58), (cx - 47, cy - 82), (cx - 28, cy - 60)],
            (255, 160, 190))
    polygon([(cx + 52, cy - 58), (cx + 47, cy - 82), (cx + 28, cy - 60)],
            (255, 160, 190))
    arc(cx - 28, cy - 18, 18, 16, 15, 165, (255, 255, 255), 7)
    arc(cx + 28, cy - 18, 18, 16, 15, 165, (255, 255, 255), 7)
    polygon([(cx - 8, cy + 8), (cx + 8, cy + 8), (cx, cy + 20)], (255, 140, 170))
    arc(cx + 18, cy + 28, 24, 16, 0, 130, (255, 255, 255), 7)  # smirk
    for sgn in (-1, 1):
        line(cx + sgn * 30, cy + 14, cx + sgn * 78, cy + 6, (255, 255, 255), 4)
        line(cx + sgn * 30, cy + 26, cx + sgn * 76, cy + 32, (255, 255, 255), 4)
    arc(cx + 95, cy + 55, 43, 37, 300, 130, (70, 72, 92), 20)  # tail
    for i in range(6):                                # canopy wedge stripes
        sector(cx + 6, cy - 108, 144, 80, 180 + i * 30, 210 + i * 30,
               (255, 235, 120) if i % 2 else (238, 64, 64))
    arc(cx + 6, cy - 108, 144, 80, 180, 360, INK, 7)
    line(cx - 138, cy - 108, cx + 150, cy - 108, INK, 7)
    for i in range(5):
        arc(cx - 109 + i * 58, cy - 108, 29, 20, 0, 180, INK, 6)
    line(cx + 6, cy - 188, cx + 6, cy - 214, INK, 8)
    ellipse_o(cx + 6, cy - 216, 10, 10, (255, 205, 45), INK, 5)
    ellipse_o(cx + 59, cy + 95, 19, 17, (70, 72, 92), INK, 6)

    # ---- first FAT drops, only over the laundry ----
    drop(432, 292, 27); drop(585, 262, 20); drop(640, 300, 16)
    drop(852, 240, 23); drop(512, 438, 17); drop(655, 470, 18)
    drop(905, 428, 18); drop(788, 478, 15)
    drop(ox + 2, oy - 168, 25)                        # straight for his nose
    splash(408, line_y(415) + 88, 36)
    splash(562, ty + 128, 27)
    splash(ox + 2, oy + 42, 13)                       # landed on the nose

    # ---- puddle just forming ----
    ellipse_o(456, 973, 104, 25, (120, 195, 245), INK, 5)
    arc(456, 973, 54, 14, 0, 360, (255, 255, 255), 5)
    arc(458, 973, 20, 8, 0, 360, (255, 255, 255), 4)


# ---------- PNG writer ----------
def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * W2 * 3
        r1 = (2 * y + 1) * W2 * 3
        row = bytearray(W * 3)
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; o = 3 * x
            row[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            row[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            row[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
        raw += row

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 6)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out = os.environ.get("OUTPUT", "/output/entry.png")
    try:
        d = os.path.dirname(os.path.abspath(out))
        os.makedirs(d, exist_ok=True)
        write_png(out)
    except OSError:
        write_png("entry.png")


if __name__ == "__main__":
    main()
