#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot hoists its first lopsided sourdough.

Stdlib-only flat-vector renderer. Draws at 2x and box-downscales to a
1024x1024 PNG at /output/entry.png (falls back to ./output/entry.png).
Deterministic: no randomness, no clock, no network.
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
px = bytearray(W * H * 3)


def C(hexstr):
    return (int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16))


def blend_span(y, x0, x1, col, alpha):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    base = (y * W + x0) * 3
    if alpha >= 255:
        row = bytes(col) * (x1 - x0 + 1)
        px[base:base + len(row)] = row
    else:
        ia = 255 - alpha
        r, g, b = col
        for i in range(base, base + (x1 - x0 + 1) * 3, 3):
            px[i] = (r * alpha + px[i] * ia) // 255
            px[i + 1] = (g * alpha + px[i + 1] * ia) // 255
            px[i + 2] = (b * alpha + px[i + 2] * ia) // 255


def S(v):
    return int(round(v * SS))


def rect(x, y, w, h, col, alpha=255):
    for yy in range(S(y), S(y + h)):
        blend_span(yy, S(x), S(x + w) - 1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    for yy in range(S(cy - ry), S(cy + ry) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        blend_span(yy, S(cx - dx), S(cx + dx), col, alpha)


def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)


def polygon(pts, col, alpha=255):
    ys = [p[1] for p in pts]
    n = len(pts)
    for yy in range(S(min(ys)), S(max(ys)) + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            blend_span(yy, S(xs[i]), S(xs[i + 1]), col, alpha)


def smooth_closed(pts, samples=14):
    """Catmull-Rom through closed control points."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    return out


def blob(pts, col, alpha=255):
    polygon(smooth_closed(pts), col, alpha)


def capsule(x1, y1, x2, y2, r, col, alpha=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / max(2.0, r * 0.45)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col, alpha)


def stroke(pts, r, col, alpha=255):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, col, alpha)


def arc(cx, cy, r, a0, a1, width, col, alpha=255):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
            cy + r * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]
    stroke(pts, width / 2, col, alpha)


def quad(p0, p1, p2, r, col, alpha=255):
    pts = []
    for i in range(25):
        t = i / 24
        pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    stroke(pts, r, col, alpha)


def rounded_rect(x, y, w, h, r, col, alpha=255):
    rect(x + r, y, w - 2 * r, h, col, alpha)
    rect(x, y + r, w, h - 2 * r, col, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r), (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col, alpha)


def rot_rect(cx, cy, w, h, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
            for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


# palette
INK = C("4a2c20")
CREAM = C("fff3dd")
WHITE = C("ffffff")
TEAL = C("2e8b8b")
TEAL_D = C("1f6366")
TEAL_L = C("63c2bb")
SCREEN = C("26324a")
AMBER = C("ffc94d")
RED = C("d9534a")
RED_D = C("b23a34")
PINK = C("f49a8a")
WOOD = C("a96b3f")
WOOD_D = C("7d4c28")
WOOD_L = C("c98d55")
CRUST = C("c97a30")
CRUST_D = C("9e5a20")
CRUST_L = C("eda95c")
SCORE = C("f7dcb0")


def flour_splat(cx, cy, scale, alpha=220):
    for dx, dy, r in ((0, 0, 16), (-16, 5, 10), (15, 6, 11), (-6, -11, 9), (9, -9, 8), (22, -3, 6), (-24, -2, 6)):
        circle(cx + dx * scale, cy + dy * scale, r * scale, WHITE, alpha)


def draw():
    # ---- warm kitchen backdrop: vertical gradient + arched niche ----
    top, bot = C("f9dfae"), C("ec9a66")
    for yy in range(H):
        t = yy / H
        col = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
        blend_span(yy, 0, W - 1, col, 255)
    # arch niche
    ellipse(512, 430, 405, 405, C("f4b183"))
    rect(107, 430, 810, 470, C("f4b183"))
    ellipse(512, 430, 368, 368, C("fbe7c3"))
    rect(144, 430, 736, 470, C("fbe7c3"))
    # sun glow behind the loaf
    for r, a in ((330, 26), (260, 34), (195, 42)):
        circle(512, 300, r, C("fff0c0"), a)
    # string lights
    for side in (-1, 1):
        pts = []
        for i in range(21):
            t = i / 20
            x = 512 + side * (60 + 430 * t)
            y = 14 + 84 * t + 34 * math.sin(math.pi * t)
            pts.append((x, y))
        stroke(pts, 2.2, C("8a5a3a"), 200)
        for i in range(1, 20, 2):
            x, y = pts[i]
            circle(x, y + 10, 13, AMBER, 70)
            circle(x, y + 10, 6.5, C("ffe29a"))
    # hanging pan + utensils, kept to the edges
    capsule(96, 300, 96, 352, 5, INK)
    circle(96, 408, 56, C("5d6b7a"))
    circle(96, 408, 44, C("7d8b99"))
    ellipse(82, 392, 16, 10, C("aebbc6"), 160)
    capsule(928, 300, 928, 372, 5, INK)
    ellipse(928, 424, 30, 52, WOOD_L)
    ellipse(928, 424, 19, 40, WOOD)

    # ---- counter ----
    rect(0, 862, 1024, 162, WOOD_D)
    rect(0, 838, 1024, 34, WOOD_L)
    rect(0, 838, 1024, 7, C("e0aa6e"))
    for i in range(7):
        rect(60 + i * 150, 905, 96, 9, C("6b3f20"), 150)
    for dx in (120, 392, 664):
        rounded_rect(dx, 892, 240, 112, 16, C("6b3f20"), 120)
        rounded_rect(dx + 12, 904, 216, 88, 12, WOOD_D)
        circle(dx + 216, 948, 8, C("f2c14e"))
    # towel hanging on the counter front
    polygon([(838, 872), (916, 872), (908, 972), (846, 972)], CREAM)
    rect(844, 930, 66, 10, RED, 220)
    rect(846, 950, 62, 8, RED, 180)
    # checked cloth runner under the robot
    for i in range(12):
        if i % 2 == 0:
            rect(212 + i * 50, 852, 50, 20, RED, 215)
    rect(212, 852, 600, 20, WHITE, 60)
    ellipse(512, 884, 255, 30, C("5e3517"), 90)
    ellipse(512, 880, 215, 24, C("5e3517"), 90)

    # ---- arms (behind body, raised to the board) ----
    for side in (-1, 1):
        sh = (512 + side * 138, 648)
        el = (512 + side * 238, 512)
        hd = (512 + side * 222, 348)
        capsule(sh[0], sh[1], el[0], el[1], 34, INK)
        capsule(el[0], el[1], hd[0], hd[1], 30, INK)
        capsule(sh[0], sh[1], el[0], el[1], 27, TEAL)
        capsule(el[0], el[1], hd[0], hd[1], 23, TEAL)
        capsule(sh[0] - side * 8, sh[1] - 6, el[0] - side * 8, el[1] - 6, 9, TEAL_L, 170)
        circle(el[0], el[1], 30, TEAL_D)
        circle(el[0], el[1], 13, C("f2c14e"))
        circle(sh[0], sh[1], 40, TEAL_D)
        circle(sh[0], sh[1], 16, C("f2c14e"))

    # ---- legs and shoes ----
    for side in (-1, 1):
        capsule(512 + side * 82, 800, 512 + side * 96, 856, 30, TEAL_D)
        ellipse(512 + side * 104, 866, 58, 22, INK)
        ellipse(512 + side * 104, 858, 56, 20, RED)
        ellipse(512 + side * 88, 850, 22, 8, C("f0857c"), 200)

    # ---- body ----
    body = smooth_closed([(372, 640), (440, 600), (584, 600), (652, 640),
                          (672, 770), (640, 848), (384, 848), (352, 770)])
    polygon([(x + (x - 512) * 0.035, y + (y - 724) * 0.045) for x, y in body], INK)
    polygon(body, TEAL)
    ellipse(430, 700, 42, 95, TEAL_L, 120)
    # neckerchief
    polygon([(448, 606), (576, 606), (512, 672)], RED)
    polygon([(448, 606), (576, 606), (512, 640)], RED_D)
    circle(512, 618, 15, C("f2c14e"))
    # apron
    apron = smooth_closed([(438, 648), (586, 648), (612, 760), (600, 842), (424, 842), (412, 760)])
    polygon(apron, CREAM)
    capsule(452, 648, 470, 606, 9, CREAM)
    capsule(572, 648, 554, 606, 9, CREAM)
    rect(424, 812, 176, 16, RED, 230)
    rounded_rect(472, 756, 80, 48, 12, C("f3e2c2"))
    capsule(532, 770, 552, 730, 6, WOOD_D)
    ellipse(556, 722, 13, 17, WOOD_L)
    stroke([(472, 768), (552, 768)], 4, C("d9bd8f"))
    for dx in range(482, 548, 14):
        capsule(dx, 796, dx + 7, 796, 2.5, C("d9bd8f"))
    blob([(512, 724), (494, 706), (500, 690), (512, 700), (524, 690), (530, 706)], RED)
    flour_splat(456, 726, 0.95, 225)
    flour_splat(566, 788, 0.8, 200)
    flour_splat(512, 668, 0.65, 190)

    # ---- head ----
    ellipse(512, 502, 178, 152, INK)
    ellipse(512, 498, 170, 145, C("f6e7cd"))
    ellipse(438, 430, 78, 52, WHITE, 130)
    # ear knobs
    for side in (-1, 1):
        circle(512 + side * 172, 512, 30, INK)
        circle(512 + side * 172, 512, 24, C("f2c14e"))
        circle(512 + side * 172, 512, 10, RED)
    # face screen
    ellipse(512, 512, 136, 110, INK)
    ellipse(512, 510, 129, 104, SCREEN)
    ellipse(462, 452, 62, 30, C("46587a"), 150)
    # flour dusting across the face
    flour_splat(428, 452, 1.0, 225)
    flour_splat(596, 566, 0.7, 190)
    circle(548, 438, 9, WHITE, 200)
    circle(578, 452, 6, WHITE, 180)
    # eyes: one wide and glowing, one squinting with pride
    circle(458, 502, 34, AMBER, 80)
    circle(458, 502, 25, AMBER)
    circle(466, 493, 9, WHITE)
    circle(449, 512, 4.5, WHITE, 220)
    arc(566, 508, 25, math.radians(195), math.radians(345), 11, AMBER)
    # proud brows
    quad((428, 458), (458, 444), (488, 456), 6, C("f6e7cd"))
    quad((538, 456), (566, 442), (594, 454), 6, C("f6e7cd"))
    # cheeks + smile
    ellipse(420, 552, 24, 14, PINK, 190)
    ellipse(604, 552, 24, 14, PINK, 190)
    arc(512, 538, 36, math.radians(25), math.radians(155), 10, CREAM)
    circle(512, 574, 7, PINK, 160)
    # tiny chef hat, knocked sideways by the flour fight
    for cx, cy, r in ((368, 386, 36), (406, 364, 42), (442, 384, 34), (404, 396, 38)):
        circle(cx, cy, r + 5, INK)
    for cx, cy, r in ((368, 386, 36), (406, 364, 42), (442, 384, 34), (404, 396, 38)):
        circle(cx, cy, r, WHITE)
    ellipse(394, 366, 28, 16, C("e8eef4"), 200)
    polygon(rot_rect(404, 420, 104, 30, -10), INK)
    polygon(rot_rect(404, 418, 97, 23, -10), C("eef3f7"))
    for px_ in (376, 404, 432):
        capsule(px_, 368, px_ - 6, 402, 3.5, C("cfdce8"), 220)
    flour_splat(424, 378, 0.6, 160)

    # ---- board, tilted, held overhead like a trophy ----
    board = rot_rect(512, 316, 672, 36, 4)
    polygon([(x, y + 7) for x, y in board], INK)
    polygon(board, WOOD)
    polygon(rot_rect(512, 308, 672, 12, 4), WOOD_L)
    for off in (-190, -60, 80, 210):
        quad((512 + off - 70, 322 + off * 0.07), (512 + off, 316 + off * 0.07),
             (512 + off + 70, 322 + off * 0.07), 3, WOOD_D, 170)
    circle(206, 296, 11, WOOD_D)
    circle(206, 296, 6, C("fbe7c3"))
    # mitten hands gripping under the board
    for side in (-1, 1):
        hx, hy = 512 + side * 222, 342
        circle(hx, hy, 34, INK)
        circle(hx, hy, 28, CREAM)
        for f in (-1, 0, 1):
            circle(hx + f * 17, hy - 24, 11, CREAM)
        flour_splat(hx, hy + 4, 0.55, 210)

    # ---- the loaf: tall proud dome, right end sagging off the board ----
    loaf = [(240, 302), (238, 228), (296, 150), (404, 100), (522, 108),
            (628, 146), (716, 202), (796, 246), (836, 330), (800, 378),
            (752, 322), (712, 302), (560, 308), (392, 306)]
    outline = smooth_closed(loaf)
    polygon([(x + (x - 512) * 0.022, y + (y - 220) * 0.05) for x, y in outline], INK)
    polygon(outline, CRUST)
    inner = [(x + (512 - x) * 0.06, y + (215 - y) * 0.10 - 6) for x, y in loaf]
    blob(inner, CRUST_L)
    ellipse(420, 168, 130, 52, C("f7c47e"), 150)
    ellipse(742, 268, 52, 34, CRUST_D, 70)
    # scoring slashes
    for (x, y, ln) in ((330, 200, 92), (438, 156, 104), (548, 162, 94), (646, 202, 76)):
        quad((x - ln / 2, y + 24), (x - 4, y - 6), (x + ln / 2, y - 20), 9, CRUST_D, 190)
        quad((x - ln / 2, y + 20), (x - 4, y - 10), (x + ln / 2, y - 24), 6, SCORE)
    for sx, sy in ((300, 262), (470, 262), (648, 262), (610, 214)):
        ellipse(sx, sy, 9, 4, CRUST_D, 70)
    quad((262, 296), (512, 316), (716, 296), 9, CRUST_D, 160)
    # flour dusting on the crust
    flour_splat(392, 140, 1.2, 215)
    flour_splat(596, 150, 0.9, 190)
    flour_splat(300, 232, 0.75, 180)
    # a drip of dough about to fall from the sagging end
    capsule(806, 362, 806, 398, 11, CRUST)
    circle(806, 408, 13, CRUST_L)
    circle(801, 403, 4.5, SCORE)
    # victory flag planted in the peak
    capsule(440, 110, 440, 40, 4.5, WOOD_D)
    polygon([(440, 40), (530, 58), (440, 82)], RED)
    polygon([(440, 40), (530, 58), (440, 58)], RED_D)
    heart = [(466, 68), (454, 56), (460, 46), (470, 52), (480, 46), (486, 56), (474, 68)]
    blob(heart, WHITE)
    # steam curls
    for x, flip in ((330, 1), (640, -1)):
        quad((x, 96), (x + 26 * flip, 66), (x, 40), 6, WHITE, 150)
        quad((x + 44 * flip, 104), (x + 66 * flip, 78), (x + 44 * flip, 54), 5, WHITE, 110)

    # ---- flour cloud + falling specks ----
    for cx, cy, r, a in ((186, 330, 42, 52), (230, 360, 34, 46), (848, 372, 40, 52),
                         (812, 406, 30, 42), (292, 424, 26, 34), (732, 444, 26, 34)):
        circle(cx, cy, r, WHITE, a)
        circle(cx - r * 0.5, cy + 8, r * 0.62, WHITE, a)
        circle(cx + r * 0.5, cy + 8, r * 0.62, WHITE, a)
    specks = [(250, 470), (300, 540), (215, 590), (760, 520), (800, 610), (700, 640),
              (180, 700), (845, 720), (350, 380), (672, 372), (262, 660), (780, 452)]
    for i, (x, y) in enumerate(specks):
        circle(x, y, 4 + (i % 3) * 2, WHITE, 190)

    # ---- counter props: flour bowl + rolling pin ----
    ellipse(168, 856, 86, 20, C("5e3517"), 90)
    blob([(92, 800), (244, 800), (222, 856), (114, 856)], TEAL_D)
    ellipse(168, 800, 76, 17, TEAL)
    ellipse(168, 796, 66, 14, WHITE)
    blob([(128, 796), (152, 764), (186, 764), (208, 796)], WHITE)
    flour_splat(168, 846, 0.8, 170)
    capsule(788, 832, 918, 808, 21, C("8a5a30"))
    capsule(788, 828, 918, 804, 19, WOOD_L)
    capsule(748, 838, 790, 829, 10, WOOD_D)
    capsule(916, 807, 958, 798, 10, WOOD_D)
    flour_splat(852, 814, 0.85, 190)
    flour_splat(300, 866, 0.9, 150)
    flour_splat(716, 868, 0.75, 140)


def downscale():
    out = bytearray(1024 * 1024 * 3)
    stride = W * 3
    for y in range(1024):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            out[o] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[o + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[o + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
            o += 3
    return out


def write_png(path, rgb):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * 1024 * 3:(y + 1) * 1024 * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    rgb = downscale()
    try:
        os.makedirs("/output", exist_ok=True)
        write_png("/output/entry.png", rgb)
    except OSError:
        os.makedirs("output", exist_ok=True)
        write_png(os.path.join("output", "entry.png"), rgb)


if __name__ == "__main__":
    main()
