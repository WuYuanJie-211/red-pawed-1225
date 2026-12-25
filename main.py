#!/usr/bin/env python3
"""Caught Red-Pawed: The Guilty Dog Christmas Picture.

Pure standard library only. Draws a 1024x1024 scene procedurally at 2x,
box-downsamples it for smooth edges, encodes a PNG by hand (zlib+struct)
and writes it to /output/entry.png. Deterministic: no randomness at all.

The joke, readable at thumbnail size: a huge wide-eyed dog sits beside the
wrecked Christmas dinner table, one gravy-soaked paw still planted on the
bitten turkey, gravy on its chin, sprout stuck to its ear, pawprints in
gravy leading from the table straight to the suspect. Caption: it was framed.
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
buf = bytearray(W * H * 3)

CREAM = (255, 244, 216)
WALL_TOP = (255, 232, 188)
WALL_BOT = (250, 210, 156)
FLOOR = (178, 118, 68)
FLOOR_D = (148, 92, 50)
RUG = (186, 36, 48)
RUG_D = (146, 26, 38)
GREEN = (32, 118, 60)
GREEN_D = (20, 88, 44)
GREEN_L = (66, 164, 88)
RED = (216, 40, 48)
RED_D = (170, 26, 38)
GOLD = (252, 192, 62)
WHITE = (255, 252, 246)
BLACK = (40, 32, 30)
TAN = (224, 166, 98)
TAN_L = (236, 184, 120)
TAN_D = (198, 134, 70)
BROWN = (130, 80, 44)
BROWN_D = (96, 56, 32)
MUZZLE = (255, 234, 200)
TURKEY = (190, 108, 50)
TURKEY_D = (152, 78, 36)
TURKEY_L = (228, 156, 84)
MEAT = (255, 228, 192)
GRAVY = (122, 68, 32)
GRAVY_L = (146, 88, 44)
PUDDING = (96, 54, 36)
BLUE = (72, 142, 222)
PINK = (252, 164, 154)
CARROT = (246, 128, 44)


def span(y, x1, x2, c):
    if y < 0 or y >= H:
        return
    x1 = max(0, x1)
    x2 = min(W, x2)
    if x2 <= x1:
        return
    i = (y * W + x1) * 3
    buf[i:i + (x2 - x1) * 3] = bytes(c) * (x2 - x1)


def rect(x, y, w, h, c):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, int(x * SS), int((x + w) * SS), c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if -1.0 <= t <= 1.0:
            dx = rx * math.sqrt(1.0 - t * t)
            span(yy, int(cx - dx), int(cx + dx), c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def rot_ellipse(cx, cy, rx, ry, deg, c):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    ext = math.hypot(rx, ry)
    for yy in range(int((cy - ext) * SS), int((cy + ext) * SS) + 1):
        py = yy / SS - cy
        start = None
        for xx in range(int((cx - ext) * SS), int((cx + ext) * SS) + 1):
            px = xx / SS - cx
            u = (px * ca + py * sa) / rx
            v = (-px * sa + py * ca) / ry
            if u * u + v * v <= 1.0:
                if start is None:
                    start = xx
            elif start is not None:
                span(yy, start, xx, c)
                start = None
        if start is not None:
            span(yy, start, int((cx + ext) * SS) + 1, c)


def poly(points, c):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, int(nodes[i]), int(nodes[i + 1]), c)


def line(x1, y1, x2, y2, w, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def arc(cx, cy, r, a1, a2, w, c):
    steps = max(4, int(abs(a2 - a1) * r / 4))
    for i in range(steps + 1):
        a = math.radians(a1 + (a2 - a1) * i / steps)
        circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, c)


def star(cx, cy, r_out, r_in, deg, c):
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(deg + i * 36 - 90)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly(pts, c)


def sprout(x, y, r=17):
    circle(x, y, r, GREEN_L)
    arc(x, y, r * 0.58, 195, 345, 4, GREEN_D)
    circle(x - r * 0.3, y - r * 0.35, r * 0.24, (154, 224, 154))


def bauble(x, y, r, c):
    circle(x, y, r, c)
    circle(x - r * 0.35, y - r * 0.35, r * 0.3, WHITE)


# ------------------------------------------------------------------ room
def background():
    for i in range(24):  # warm wall gradient
        t = i / 23
        c = tuple(int(WALL_TOP[j] + (WALL_BOT[j] - WALL_TOP[j]) * t) for j in range(3))
        rect(0, i * 27, 1024, 28, c)
    rect(0, 628, 1024, 16, (216, 164, 108))            # skirting board
    rect(0, 644, 1024, 380, FLOOR)                     # floor
    for i, y in enumerate(range(692, 1024, 54)):       # plank seams
        rect(0, y, 1024, 5, FLOOR_D)
        for x in range((i * 211) % 340, 1024, 340):
            rect(x, y - 49, 5, 49, FLOOR_D)
    ellipse(528, 872, 478, 132, RUG_D)                 # rug
    ellipse(528, 872, 446, 116, RUG)
    ellipse(528, 872, 384, 92, (200, 52, 60))
    for i in range(28):                                # rug border dots
        a = i * math.pi / 14
        circle(528 + 414 * math.cos(a), 872 + 103 * math.sin(a), 7, GOLD)
    # garland swags with coloured lights across the top
    for swag in range(3):
        x0 = swag * 352 - 24
        for i in range(41):
            t = i / 40
            x = x0 + t * 364
            y = 14 + math.sin(t * math.pi) * 72
            circle(x, y, 17, GREEN_D if i % 2 else GREEN)
            if i % 4 == 2:
                bauble(x, y + 12, 9, [RED, GOLD, BLUE, (255, 124, 182)][(i // 4 + swag) % 4])
    # wreath on the wall, knocked crooked, bow slipped
    for i in range(22):
        a = i * math.pi / 11
        circle(902 + 74 * math.cos(a), 196 + 74 * math.sin(a), 24,
               GREEN_D if i % 2 else GREEN)
    for i in range(8):
        a = i * math.pi / 4 + 0.4
        bauble(902 + 74 * math.cos(a), 196 + 74 * math.sin(a), 10,
               RED if i % 2 else GOLD)
    poly([(902, 262), (862, 232), (866, 282)], RED)    # slipped bow
    poly([(902, 262), (944, 238), (940, 288)], RED_D)
    circle(902, 262, 13, RED_D)


def tree():
    cx = 132
    rect(cx - 15, 622, 30, 62, BROWN_D)
    for i, (top, half) in enumerate([(108, 92), (186, 140), (272, 188), (366, 232)]):
        poly([(cx, top), (cx - half, top + 196), (cx + half, top + 196)],
             GREEN_D if i % 2 else GREEN)
        for k in range(9):
            circle(cx - half * 0.88 + k * half * 0.22, top + 186, 20,
                   GREEN_L if k % 2 else GREEN)
    for i, (x, y) in enumerate([(cx - 34, 262), (cx + 48, 318), (cx - 72, 402),
                                 (cx + 16, 444), (cx + 92, 492), (cx - 26, 544),
                                 (cx - 112, 562), (cx + 60, 602), (cx - 58, 640)]):
        bauble(x, y, 17, [RED, GOLD, BLUE, (255, 124, 182)][i % 4])
    for i in range(24):                                # gold tinsel spiral
        circle(cx + math.sin(i * 2.35) * (26 + i * 5.4), 226 + i * 18, 6, GOLD)
    star(cx + 16, 92, 46, 20, 26, GOLD)                 # star knocked askew
    star(cx + 16, 92, 31, 13, 26, (255, 218, 116))
    # presents, one lid knocked off; fallen baubles rolling away
    rect(30, 692, 104, 74, BLUE)
    rect(72, 692, 20, 74, GOLD)
    rect(30, 722, 104, 15, GOLD)
    rot_ellipse(68, 686, 17, 9, -28, GOLD)             # bow loops
    rot_ellipse(98, 686, 17, 9, 28, GOLD)
    circle(82, 690, 8, (255, 220, 130))
    poly([(150, 724), (238, 706), (246, 730), (158, 748)], RED)   # stray lid
    rect(168, 744, 82, 46, RED_D)
    rect(200, 744, 16, 46, WHITE)
    for x, y, c in [(292, 752, RED), (332, 786, GOLD), (256, 806, BLUE), (96, 806, RED)]:
        bauble(x, y, 16, c)


# ------------------------------------------------------- ruined dinner
def dinner():
    # table: white cloth top, hanging front, red hem, wooden legs
    rect(664, 716, 28, 128, BROWN_D)
    rect(958, 700, 28, 128, BROWN_D)
    poly([(596, 574), (1012, 532), (1024, 616), (622, 656)], (255, 240, 222))
    poly([(622, 656), (1024, 616), (1024, 706), (638, 738)], WHITE)
    poly([(638, 738), (1024, 706), (1024, 728), (642, 758)], RED)
    # gravy streaks on the cloth + drips down the front (not a flood)
    ellipse(836, 600, 150, 26, GRAVY)
    ellipse(730, 616, 84, 18, GRAVY_L)
    ellipse(946, 584, 70, 15, GRAVY_L)
    for x, ln in [(716, 44), (806, 66), (902, 40), (974, 56)]:
        ellipse(x + 8, 628 + ln / 2, 9, ln / 2 + 10, GRAVY_L)  # rounded drips
    for x in (680, 760, 850, 940):                     # cloth fold shading
        line(x, 656, x - 8, 724, 7, (238, 226, 208))
    ellipse(782, 672, 46, 13, GRAVY_L)                 # gravy splat + fork
    line(748, 700, 812, 688, 6, (170, 178, 190))
    for dx in (-9, 0, 9):
        line(812, 688 + dx // 3, 830, 684 + dx, 4, (170, 178, 190))
    # platter
    ellipse(838, 552, 176, 42, (206, 216, 228))
    ellipse(838, 544, 158, 35, WHITE)
    # THE TURKEY: big, glossy, drumsticks up, one huge bite gone
    ellipse(838, 470, 152, 92, TURKEY)
    ellipse(806, 434, 100, 54, TURKEY_L)
    ellipse(770, 420, 46, 22, (240, 182, 110))         # skin shine
    rot_ellipse(716, 512, 56, 32, -30, TURKEY_D)       # drumsticks
    rot_ellipse(962, 512, 56, 32, 30, TURKEY_D)
    line(678, 536, 646, 562, 16, WHITE)                # bones
    line(1000, 536, 1022, 560, 16, WHITE)
    circle(642, 566, 14, WHITE)
    circle(1020, 564, 13, WHITE)
    # bite cut INTO the top-right silhouette: scallops in the exact wall
    # colour at that height eat the outline; pale meat stays inside the cut
    for x, y, r in [(952, 408, 42), (990, 446, 38), (922, 390, 34)]:
        circle(x, y, r, (252, 218, 168))
    for x, y, r in [(918, 438, 22), (946, 468, 18), (898, 420, 15)]:
        circle(x, y, r, MEAT)
    # fallen candle on the cloth: white cylinder, red stripes, gold holder
    rot_ellipse(918, 632, 60, 16, 24, (232, 214, 190))
    rot_ellipse(918, 628, 58, 14, 24, (255, 248, 230))
    for dx in (-34, -12, 10, 32):
        a = math.radians(24)
        line(918 + dx * math.cos(a) - 12 * math.sin(a),
             628 + dx * math.sin(a) + 12 * math.cos(a),
             918 + dx * math.cos(a) + 12 * math.sin(a),
             628 + dx * math.sin(a) - 12 * math.cos(a), 5, GOLD)
    ellipse(862, 656, 34, 10, (255, 240, 208))         # wax puddle
    line(970, 606, 990, 590, 6, BLACK)                 # wick
    ellipse(848, 642, 22, 10, GOLD)                    # tipped holder
    ellipse(848, 638, 14, 6, (255, 220, 130))
    # sprout bowl tipped at the table edge, sprouts escaping
    rot_ellipse(988, 552, 38, 19, 52, (52, 108, 184))
    rot_ellipse(982, 546, 30, 13, 52, BLUE)
    for x, y in [(952, 574), (982, 606), (640, 606), (676, 630), (612, 640)]:
        sprout(x, y)
    # roast potatoes + carrots flung across cloth and floor
    for x, y in [(700, 584), (968, 560), (664, 700), (884, 724)]:
        ellipse(x, y, 24, 17, (232, 176, 96))
        ellipse(x - 6, y - 5, 10, 6, (248, 204, 138))
    for x, y, d in [(756, 636, 30), (928, 676, -24), (596, 772, 18), (972, 800, -36)]:
        rot_ellipse(x, y, 34, 11, d, CARROT)
        a = math.radians(d)
        sprout(x - 38 * math.cos(a), y - 38 * math.sin(a), 11)
    # squashed Christmas pudding on the floor, icing slumped off
    ellipse(742, 830, 96, 38, PUDDING)
    ellipse(742, 810, 78, 30, (112, 68, 44))
    ellipse(742, 796, 58, 18, WHITE)
    ellipse(700, 818, 26, 12, WHITE)
    for x in (716, 742, 768):
        bauble(x, 782, 12, RED)
    rot_ellipse(704, 770, 22, 10, -30, GREEN)
    rot_ellipse(780, 770, 22, 10, 30, GREEN)
    # broken plate shards, big and obvious
    for pts in [[(858, 872), (958, 852), (916, 910)], [(790, 916), (868, 906), (834, 946)],
                [(936, 922), (1002, 912), (976, 948)]]:
        poly(pts, WHITE)
        poly([(pts[0][0] + 10, pts[0][1] + 7), (pts[1][0] - 14, pts[1][1] + 9),
              (pts[2][0], pts[2][1] - 10)], (224, 232, 242))
    for x, y in [(820, 770), (912, 796), (548, 812), (640, 742), (966, 862), (500, 880)]:
        sprout(x, y)
    for x, y in [(700, 716), (760, 748), (880, 760), (620, 700), (940, 730)]:  # peas
        circle(x, y, 8, GREEN_L)


def pawprint(x, y, deg, s=1.0):
    a = math.radians(deg)
    rot_ellipse(x, y, 21 * s, 16 * s, deg, GRAVY)
    for dx, dy in [(-21, -17), (0, -24), (21, -17)]:
        circle(x + (dx * math.cos(a) - dy * math.sin(a)) * s,
               y + (dx * math.sin(a) + dy * math.cos(a)) * s, 8.5 * s, GRAVY)


# ------------------------------------------------------------------- dog
def dog():
    # sitting body, cream belly, haunches and hind paws
    ellipse(415, 728, 198, 180, TAN)
    ellipse(415, 760, 130, 134, MUZZLE)
    rot_ellipse(256, 842, 98, 45, -14, TAN_D)
    rot_ellipse(574, 842, 98, 45, 14, TAN_D)
    for cx in (250, 582):
        ellipse(cx, 888, 68, 35, TAN)
        for dx in (-35, 0, 35):
            line(cx + dx, 870, cx + dx, 896, 6, TAN_D)
    # the innocent paw, planted straight down, butter wouldn't melt
    line(344, 744, 328, 864, 66, TAN)
    ellipse(326, 880, 54, 31, TAN)
    for dx in (-27, 0, 27):
        line(326 + dx, 864, 326 + dx, 888, 6, TAN_D)
    # ears pinned flat back: classic guilty
    rot_ellipse(210, 398, 64, 154, 17, BROWN)
    rot_ellipse(620, 398, 64, 154, -17, BROWN)
    rot_ellipse(226, 410, 37, 114, 17, BROWN_D)
    rot_ellipse(604, 410, 37, 114, -17, BROWN_D)
    # huge head
    ellipse(415, 372, 224, 198, TAN)
    ellipse(415, 306, 198, 142, TAN_L)
    # Santa hat flopping sideways: a curved cone of overlapping discs
    # drooping toward the pompom dangling by one ear
    for i in range(13):
        t = i / 12
        x = 300 + t * 330
        y = 238 - math.sin(t * math.pi * 0.82) * 108 + t * t * 66
        circle(x, y, 62 - t * 30, RED)
    circle(646, 212, 42, WHITE)
    circle(632, 198, 14, (240, 238, 232))
    rot_ellipse(428, 240, 172, 33, -6, WHITE)          # brim
    # muzzle, nose, wobbly mouth, gravy smears (not a beard)
    ellipse(415, 478, 130, 86, MUZZLE)
    ellipse(415, 438, 47, 33, BLACK)
    ellipse(398, 425, 16, 9, (116, 106, 106))
    line(415, 468, 415, 490, 7, BROWN_D)
    arc(378, 490, 40, 25, 125, 8, BROWN_D)             # trembling lip
    arc(452, 490, 40, 55, 155, 8, BROWN_D)
    poly([(468, 506), (492, 502), (482, 526)], WHITE)  # one sheepish tooth
    ellipse(448, 540, 36, 13, GRAVY)                   # chin gravy drip
    circle(448, 556, 9, GRAVY)
    ellipse(332, 512, 20, 10, GRAVY_L)                 # cheek smear
    circle(508, 496, 13, GRAVY)
    circle(330, 548, 10, GRAVY)
    # enormous eyes, pupils slid hard sideways toward the turkey
    for cx in (326, 504):
        ellipse(cx, 348, 63, 71, WHITE)
        arc(cx, 348, 63, 180, 360, 5, TAN_D)           # upper lid line
        circle(cx + 37, 360, 27, BLACK)                # side-eye
        circle(cx + 46, 350, 9, WHITE)
        arc(cx - 4, 296, 56, 205, 335, 11, BROWN_D)    # raised worried brows
    ellipse(254, 458, 35, 20, PINK)                    # blush
    ellipse(576, 458, 35, 20, PINK)
    for x, y in [(182, 292), (656, 300), (622, 392)]:  # sweat drops
        poly([(x, y - 28), (x - 15, y + 12), (x + 15, y + 12)], BLUE)
        circle(x, y + 10, 15, BLUE)
        circle(x - 5, y + 4, 5, WHITE)
    sprout(626, 318, 21)                               # evidence on the ear
    # THE leg: paw still planted on the turkey, toes gripping, gravy-soaked
    line(512, 706, 692, 548, 68, TAN)
    ellipse(728, 516, 64, 42, TAN)
    for dx in (-38, -13, 13, 38):
        ellipse(728 + dx, 482, 16, 21, TAN)
        line(728 + dx, 474, 728 + dx, 494, 5, TAN_D)
    ellipse(728, 534, 50, 23, GRAVY)
    circle(690, 552, 14, GRAVY)
    circle(770, 548, 12, GRAVY)
    circle(730, 566, 10, GRAVY)                        # drip off the paw


FONT = {
    "I": ["111", "010", "010", "010", "010", "010", "111"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    ".": ["0", "0", "0", "0", "0", "0", "1"],
    " ": ["000", "000", "000", "000", "000", "000", "000"],
}


def caption():
    text = "I WAS FRAMED."
    scale = 8
    widths = [len(FONT[ch][0]) * scale for ch in text]
    total = sum(widths) + scale * 2 * (len(text) - 1)
    # solid rounded banner, text fully inside it
    bx, by, bw, bh = 512 - total / 2 - 44, 926, total + 88, 80
    rect(bx + 40, by, bw - 80, bh, RED_D)
    rect(bx, by + 40, bw, bh - 80, RED_D)
    for cx, cy in [(bx + 40, by + 40), (bx + bw - 40, by + 40),
                   (bx + 40, by + bh - 40), (bx + bw - 40, by + bh - 40)]:
        circle(cx, cy, 40, RED_D)
    rect(bx + 40, by + 7, bw - 80, bh - 14, RED)
    rect(bx + 7, by + 40, bw - 14, bh - 80, RED)
    for cx, cy in [(bx + 40, by + 40), (bx + bw - 40, by + 40),
                   (bx + 40, by + bh - 40), (bx + bw - 40, by + bh - 40)]:
        circle(cx, cy, 33, RED)
    x = 512 - total / 2
    y = by + (bh - 7 * scale) / 2
    for ch, w in zip(text, widths):
        for row, line_s in enumerate(FONT[ch]):
            for col, bit in enumerate(line_s):
                if bit == "1":
                    rect(x + col * scale, y + row * scale, scale, scale, WHITE)
        x += w + scale * 2


def render():
    background()
    tree()
    dinner()
    dog()
    # gravy pawprint trail in the foreground: table -> straight to the suspect
    pawprint(662, 786, -32)
    pawprint(706, 884, 24, 0.95)
    pawprint(824, 898, -18, 0.9)
    caption()
    out = bytearray(1024 * 1024 * 3)                   # box downsample 2x
    for y in range(1024):
        r1, r2, o = (2 * y) * W * 3, (2 * y + 1) * W * 3, y * 1024 * 3
        for x in range(1024):
            i1, i2, j = r1 + x * 6, r2 + x * 6, o + x * 3
            out[j] = (buf[i1] + buf[i1 + 3] + buf[i2] + buf[i2 + 3]) >> 2
            out[j + 1] = (buf[i1 + 1] + buf[i1 + 4] + buf[i2 + 1] + buf[i2 + 4]) >> 2
            out[j + 2] = (buf[i1 + 2] + buf[i1 + 5] + buf[i2 + 2] + buf[i2 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", render())


if __name__ == "__main__":
    main()
