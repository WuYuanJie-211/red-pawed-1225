#!/usr/bin/env python3
"""Caught Red-Pawed: The Guilty Dog Christmas Picture (fix round).

Pure standard library only. Procedural 1024x1024 scene drawn at 2x,
box-downsampled for smooth edges, PNG encoded by hand (zlib+struct)
to /output/entry.png. Deterministic, no randomness.

Read at thumbnail size: a big dog doing feigned innocence (raised brows,
whistling mouth) while its pupils slide toward the mess, gravy crumbs
and a smear on its muzzle, one front paw planted on the rug and the
other still on the bitten turkey, wrecked dinner behind. Caption denies it.
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
buf = bytearray(W * H * 3)

WALL_TOP = (255, 236, 196)
WALL_BOT = (252, 216, 164)
WALL_MID = (253, 224, 178)
FLOOR = (182, 122, 70)
FLOOR_D = (150, 94, 52)
RUG = (190, 38, 50)
RUG_D = (148, 26, 40)
GREEN = (30, 116, 58)
GREEN_D = (18, 84, 42)
GREEN_L = (70, 166, 92)
SPROUT = (128, 178, 92)          # matte, pale: food, not a bauble
SPROUT_D = (78, 128, 58)
RED = (218, 40, 48)
RED_D = (168, 24, 38)
GOLD = (252, 194, 64)
WHITE = (255, 252, 246)
BLACK = (38, 30, 28)
TAN = (226, 168, 100)
TAN_L = (240, 190, 128)
TAN_D = (196, 132, 68)
OUTLINE = (110, 66, 34)
BROWN = (128, 78, 42)
BROWN_D = (94, 54, 30)
MUZZLE = (255, 236, 204)
TURKEY = (168, 84, 34)           # darker, richer roast: separates from dog
TURKEY_D = (122, 54, 22)
TURKEY_L = (206, 122, 58)
MEAT = (255, 230, 194)
GRAVY = (104, 54, 22)            # dark enough to survive thumbnail
GRAVY_L = (134, 76, 36)
PUDDING = (154, 98, 62)          # lightened against the red rug
PUDDING_D = (118, 70, 42)
BLUE = (70, 140, 224)
PINK = (250, 158, 148)
CARROT = (248, 126, 40)
PLATE = (255, 255, 255)
PLATE_RIM = (96, 140, 200)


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


def sprout(x, y, r=26):
    """Matte sprout: overlapping flat leaves, faint cross, no highlight."""
    circle(x - r * 0.34, y + r * 0.18, r * 0.72, SPROUT_D)
    circle(x + r * 0.34, y + r * 0.18, r * 0.72, SPROUT_D)
    circle(x, y - r * 0.3, r * 0.74, SPROUT_D)
    circle(x - r * 0.34, y + r * 0.18, r * 0.6, SPROUT)
    circle(x + r * 0.34, y + r * 0.18, r * 0.6, (142, 190, 104))
    circle(x, y - r * 0.3, r * 0.62, (156, 200, 116))
    line(x - r * 0.5, y + r * 0.1, x + r * 0.5, y + r * 0.1, 4, SPROUT_D)
    line(x, y - r * 0.55, x, y + r * 0.6, 4, SPROUT_D)


def bauble(x, y, r, c):
    """Shiny bauble: tree / wreath / garland only, never food."""
    circle(x, y, r, c)
    circle(x - r * 0.35, y - r * 0.35, r * 0.3, WHITE)


def carrot(x, y, deg, s=1.0):
    a = math.radians(deg)
    rot_ellipse(x, y, 50 * s, 16 * s, deg, CARROT)
    rot_ellipse(x + 14 * s * math.cos(a), y + 14 * s * math.sin(a),
                30 * s, 9 * s, deg, (252, 156, 76))
    tx, ty = x - 50 * s * math.cos(a), y - 50 * s * math.sin(a)
    for da in (-32, 0, 32):
        b = a + math.pi + math.radians(da)
        line(tx, ty, tx + 30 * s * math.cos(b), ty + 30 * s * math.sin(b),
             9 * s, GREEN)


# ------------------------------------------------------------------ room
def background():
    for i in range(24):
        t = i / 23
        c = tuple(int(WALL_TOP[j] + (WALL_BOT[j] - WALL_TOP[j]) * t)
                  for j in range(3))
        rect(0, i * 26, 1024, 27, c)
    rect(0, 606, 1024, 15, (218, 168, 110))
    rect(0, 621, 1024, 403, FLOOR)
    for i, y in enumerate(range(672, 1024, 56)):
        rect(0, y, 1024, 5, FLOOR_D)
        for x in range((i * 211) % 340, 1024, 340):
            rect(x, y - 51, 5, 51, FLOOR_D)
    ellipse(522, 866, 492, 138, RUG_D)
    ellipse(522, 866, 458, 120, RUG)
    ellipse(522, 866, 392, 94, (202, 54, 62))
    for i in range(28):
        a = i * math.pi / 14
        circle(522 + 424 * math.cos(a), 866 + 106 * math.sin(a), 7, GOLD)
    # garland hugging the top edge: no empty band
    for swag in range(3):
        x0 = swag * 352 - 24
        for i in range(41):
            t = i / 40
            x = x0 + t * 364
            y = 2 + math.sin(t * math.pi) * 50
            circle(x, y, 16, GREEN_D if i % 2 else GREEN)
            if i % 4 == 2:
                bauble(x, y + 11, 9,
                       [RED, GOLD, BLUE, (255, 124, 182)][(i // 4 + swag) % 4])
    # wreath, upper right, supporting cue only
    for i in range(22):
        a = i * math.pi / 11
        circle(918 + 62 * math.cos(a), 158 + 62 * math.sin(a), 21,
               GREEN_D if i % 2 else GREEN)
    for i in range(8):
        a = i * math.pi / 4 + 0.4
        bauble(918 + 62 * math.cos(a), 158 + 62 * math.sin(a), 10,
               RED if i % 2 else GOLD)
    poly([(918, 216), (884, 190), (888, 232)], RED)
    poly([(918, 216), (954, 194), (950, 236)], RED_D)
    circle(918, 216, 12, RED_D)


def tree():
    cx = 112
    rect(cx - 14, 600, 28, 56, BROWN_D)
    for i, (top, half) in enumerate([(78, 80), (150, 122), (230, 164),
                                     (318, 204)]):
        poly([(cx, top), (cx - half, top + 178), (cx + half, top + 178)],
             GREEN_D if i % 2 else GREEN)
        for k in range(9):
            circle(cx - half * 0.88 + k * half * 0.22, top + 168, 19,
                   GREEN_L if k % 2 else GREEN)
    for i, (x, y) in enumerate([(cx - 30, 226), (cx + 42, 282),
                                 (cx - 64, 362), (cx + 12, 404),
                                 (cx + 80, 450), (cx - 22, 500),
                                 (cx - 96, 518), (cx + 50, 556)]):
        bauble(x, y, 16, [RED, GOLD, BLUE, (255, 124, 182)][i % 4])
    for i in range(22):
        circle(cx + math.sin(i * 2.35) * (24 + i * 5.0), 192 + i * 17, 6, GOLD)
    star(cx + 14, 62, 42, 18, 26, GOLD)
    star(cx + 14, 62, 28, 12, 26, (255, 218, 116))
    rect(24, 676, 100, 72, BLUE)
    rect(64, 676, 20, 72, GOLD)
    rect(24, 705, 100, 15, GOLD)
    rot_ellipse(60, 670, 17, 9, -28, GOLD)
    rot_ellipse(90, 670, 17, 9, 28, GOLD)
    circle(75, 674, 8, (255, 220, 130))
    poly([(140, 712), (226, 694), (234, 718), (148, 736)], RED)
    rect(158, 732, 80, 44, RED_D)
    rect(190, 732, 16, 44, WHITE)
    for x, y, c in [(282, 736, RED), (92, 792, RED)]:
        bauble(x, y, 15, c)


# ------------------------------------------------------- ruined dinner
def dinner():
    # table legs
    rect(662, 700, 28, 132, BROWN_D)
    rect(950, 684, 28, 132, BROWN_D)
    # tablecloth YANKED: top tilted, left corner pulled down toward dog
    poly([(612, 552), (1006, 512), (1018, 612), (640, 652), (588, 706)],
         (255, 240, 222))
    poly([(640, 652), (1018, 612), (1018, 700), (654, 728), (588, 706)], WHITE)
    poly([(654, 728), (1018, 700), (1018, 722), (658, 750)], RED)
    line(640, 652, 588, 706, 8, (232, 216, 196))       # yank crease
    # one clear gravy flood across the cloth, one drip off the front
    ellipse(872, 612, 98, 20, GRAVY)
    ellipse(782, 624, 62, 14, GRAVY_L)
    ellipse(892, 650, 9, 28, GRAVY)
    # platter with a clear rim, fully inside the frame
    ellipse(812, 544, 172, 42, PLATE_RIM)
    ellipse(812, 538, 162, 37, PLATE)
    ellipse(812, 538, 128, 27, (232, 238, 246))
    # THE TURKEY: dark rich roast, dark outline, wholly in frame
    ellipse(812, 458, 146, 96, TURKEY_D)
    ellipse(812, 454, 138, 89, TURKEY)
    ellipse(776, 420, 92, 50, TURKEY_L)
    ellipse(742, 406, 42, 20, (232, 164, 96))
    rot_ellipse(700, 508, 54, 31, -28, TURKEY_D)       # drumsticks
    rot_ellipse(926, 508, 54, 31, 28, TURKEY_D)
    rot_ellipse(700, 504, 46, 25, -28, TURKEY)
    rot_ellipse(926, 504, 46, 25, 28, TURKEY)
    line(664, 530, 640, 552, 15, WHITE)                # bones, in frame
    line(962, 530, 984, 550, 15, WHITE)
    circle(636, 556, 13, WHITE)
    circle(988, 554, 13, WHITE)
    # one HUGE bite out of the top-right silhouette: pale meat first (dark
    # rim under it), then wall-colour scallops re-cut it, leaving a meat
    # crescent; dark scallop strokes outline the bite so the pale meat
    # never blends into the cream wall, even at thumbnail size
    for x, y, r in [(902, 420, 34), (930, 456, 28), (878, 396, 26)]:
        circle(x, y, r + 7, TURKEY_D)
        circle(x, y, r, MEAT)
    for x, y, r in [(940, 384, 54), (976, 434, 46), (902, 360, 40)]:
        circle(x, y, r, WALL_MID)
    # upended gravy boat on the floor, centre foreground + big spill
    ellipse(688, 866, 124, 30, GRAVY)
    ellipse(648, 858, 64, 16, GRAVY_L)
    ellipse(738, 874, 46, 12, GRAVY_L)
    arc(624, 824, 30, 80, 285, 12, PLATE_RIM)          # handle, clear of dog
    poly([(620, 800), (740, 774), (766, 818), (712, 852), (636, 848)],
         PLATE_RIM)
    poly([(630, 802), (734, 782), (754, 818), (708, 842), (644, 840)], PLATE)
    ellipse(690, 808, 48, 17, GRAVY)                   # gravy still inside
    poly([(740, 774), (788, 754), (766, 796)], PLATE_RIM)  # spout
    poly([(742, 780), (778, 764), (762, 794)], PLATE)
    # squashed Christmas pudding on the rug, right: flattened and slumped
    ellipse(872, 792, 112, 25, PLATE_RIM)
    ellipse(872, 786, 102, 22, PLATE)
    ellipse(872, 774, 100, 29, PUDDING_D)
    ellipse(868, 766, 94, 26, PUDDING)
    ellipse(844, 752, 60, 16, WHITE)                   # icing slumped off
    ellipse(912, 770, 34, 13, WHITE)
    ellipse(806, 776, 26, 11, WHITE)
    for x in (828, 858, 888):
        circle(x, 740, 12, RED)
        circle(x - 4, 736, 4, WHITE)
    rot_ellipse(800, 738, 24, 11, -30, GREEN)
    rot_ellipse(920, 740, 24, 11, 30, GREEN)
    # one big shattered plate, foreground right, below the pudding
    for pts in [[(838, 856), (974, 832), (930, 912)],
                [(930, 918), (1006, 906), (976, 948)]]:
        poly([(x, y + 7) for x, y in pts], PLATE_RIM)
        poly(pts, PLATE)
        line(pts[0][0] + 16, pts[0][1] + 10, pts[1][0] - 22, pts[1][1] + 12,
             6, PLATE_RIM)
    # only big, spaced-out mess cues left on the table: two carrots with
    # clear air between them and everything else, one matte sprout
    carrot(800, 656, 24, 1.15)
    carrot(716, 742, -24, 1.05)
    sprout(972, 700, 28)


def pawprint(x, y, deg, s=1.0):
    a = math.radians(deg)
    rot_ellipse(x, y, 23 * s, 17 * s, deg, GRAVY)
    for dx, dy in [(-23, -18), (0, -26), (23, -18)]:
        circle(x + (dx * math.cos(a) - dy * math.sin(a)) * s,
               y + (dx * math.sin(a) + dy * math.cos(a)) * s, 9 * s, GRAVY)


# ------------------------------------------------------------------- dog
def raised_arm():
    """Arm drawn BEFORE the body so its shoulder is buried: no extra nub."""
    line(500, 700, 728, 478, 78, OUTLINE)
    line(500, 700, 728, 478, 68, TAN)


def paw_on_turkey():
    """BIG paw planted flat ON the turkey's flank: four fat toe bumps
    along the top, deep toe grooves, gravy only on the underside with
    drips down the bird, thick dark outline separating paw from bird so
    the toes still read at thumbnail size."""
    for dx in (-55, -19, 19, 55):                      # toes first
        ellipse(758 + dx, 436, 22, 29, OUTLINE)
        ellipse(758 + dx, 436, 18, 25, TAN_L)
    ellipse(758, 472, 82, 52, OUTLINE)
    ellipse(758, 472, 76, 46, TAN_L)
    for dx in (-37, 0, 37):                            # toe grooves
        line(758 + dx, 428, 758 + dx, 456, 7, TAN_D)
    ellipse(758, 502, 62, 20, GRAVY)                   # gravy underside
    circle(704, 504, 16, GRAVY)
    circle(812, 500, 14, GRAVY)
    line(782, 514, 788, 552, 15, GRAVY)                # drips down the bird
    circle(789, 562, 12, GRAVY)
    line(732, 516, 728, 544, 12, GRAVY_L)
    circle(727, 552, 10, GRAVY_L)


def dog():
    # sitting body, cream belly, haunches, hind paws
    ellipse(398, 736, 212, 184, TAN)
    ellipse(398, 772, 134, 136, MUZZLE)
    rot_ellipse(240, 850, 100, 46, -14, TAN_D)
    rot_ellipse(560, 850, 100, 46, 14, TAN_D)
    for cx in (234, 568):
        ellipse(cx, 894, 70, 36, TAN)
        for dx in (-36, 0, 36):
            line(cx + dx, 876, cx + dx, 902, 6, TAN_D)
    # the other front leg, planted on the rug in front of the body: the
    # shoulder is a fat blob buried in the tan chest above the belly, the
    # leg slants down the belly's left edge with a dark outline where it
    # crosses the cream, and ends in a wide flat paw with toes on the rug
    # (the raised front paw is the one still on the turkey)
    rot_ellipse(314, 668, 58, 78, 14, TAN)             # shoulder in chest
    line(318, 660, 302, 856, 82, OUTLINE)
    line(318, 660, 302, 856, 62, TAN)
    rot_ellipse(312, 650, 54, 68, 14, TAN)             # re-bury the top cap
    ellipse(302, 886, 62, 32, TAN_L)                   # flat paw on rug
    for i in range(12):                                # paw sole outline
        a1 = math.radians(8 + i * 13.7)
        a2 = math.radians(8 + (i + 1) * 13.7)
        line(302 + 60 * math.cos(a1), 886 + 31 * math.sin(a1),
             302 + 60 * math.cos(a2), 886 + 31 * math.sin(a2), 7, OUTLINE)
    for dx in (-32, 0, 32):
        line(302 + dx, 866, 302 + dx, 892, 7, TAN_D)
    # ears pinned flat back
    rot_ellipse(188, 392, 66, 158, 17, BROWN)
    rot_ellipse(608, 392, 66, 158, -17, BROWN)
    rot_ellipse(205, 404, 38, 116, 17, BROWN_D)
    rot_ellipse(591, 404, 38, 116, -17, BROWN_D)
    # huge head, filling the frame
    ellipse(398, 362, 236, 206, TAN)
    ellipse(398, 296, 208, 146, TAN_L)
    # Santa hat flopping sideways
    for i in range(13):
        t = i / 12
        x = 278 + t * 336
        y = 226 - math.sin(t * math.pi * 0.82) * 112 + t * t * 70
        circle(x, y, 64 - t * 31, RED)
    circle(638, 202, 43, WHITE)
    circle(624, 188, 14, (240, 238, 232))
    rot_ellipse(410, 230, 178, 34, -6, WHITE)
    # muzzle + nose
    ellipse(398, 474, 136, 90, MUZZLE)
    ellipse(398, 430, 49, 34, BLACK)
    ellipse(380, 416, 17, 9, (118, 108, 108))
    line(398, 460, 398, 482, 7, BROWN_D)
    # gravy evidence as crumbs + smear, NOT one solid blob: a smaller
    # asymmetric smear on the right cheek/chin, a thin streak dragged
    # left under the mouth, and distinct crumb dots scattered over the
    # muzzle and chin; the mouth stays clean and readable above it
    rot_ellipse(472, 530, 54, 20, 18, GRAVY)
    ellipse(438, 554, 48, 18, GRAVY)
    rot_ellipse(356, 540, 38, 9, -14, GRAVY_L)
    circle(494, 492, 13, GRAVY)
    line(458, 568, 461, 590, 11, GRAVY)
    circle(462, 597, 9, GRAVY)
    for x, y, r in [(322, 512, 9), (344, 560, 10), (392, 570, 9),
                    (414, 528, 8), (508, 530, 10), (300, 542, 8),
                    (372, 556, 7), (486, 562, 8)]:
        circle(x, y, r, GRAVY)
        circle(x - 2, y - 2, max(3, r // 3), GRAVY_L)
    # feigned innocence: a tiny whistling mouth, off-centre on clean
    # muzzle, as if it has never seen a turkey in its life
    ellipse(366, 502, 16, 19, BROWN_D)
    ellipse(366, 502, 10, 13, (84, 44, 32))
    line(388, 494, 402, 488, 6, BROWN_D)               # tiny smile tick
    # big sweet puppy eyes, but the pupils still slide hard toward the
    # mess on the right: the face says innocent, the eyes confess
    for cx in (306, 490):
        ellipse(cx, 348, 62, 66, WHITE)
        arc(cx, 348, 62, 180, 360, 6, TAN_D)
        circle(cx + 38, 358, 25, BLACK)                # hard side-eye
        circle(cx + 47, 348, 9, WHITE)
        circle(cx + 30, 372, 5, WHITE)
    # brows raised high in innocent arcs under the brim, no worried slant
    arc(306, 352, 78, 205, 335, 14, BROWN_D)
    arc(490, 352, 78, 205, 335, 14, BROWN_D)
    ellipse(232, 454, 36, 20, PINK)
    ellipse(564, 454, 36, 20, PINK)
    for x, y in [(160, 300), (662, 312)]:              # two small drops
        poly([(x, y - 26), (x - 14, y + 10), (x + 14, y + 10)], BLUE)
        circle(x, y + 9, 14, BLUE)
        circle(x - 4, y + 3, 5, WHITE)
    sprout(620, 316, 25)                               # evidence on the ear


# --------------------------------------------------------------- caption
# Bold smooth stroke lettering (rounded line joins), not a pixel font.
GLYPHS = {
    "I": [[(0.5, 0), (0.5, 1)], [(0.12, 0), (0.88, 0)], [(0.12, 1), (0.88, 1)]],
    "W": [[(0, 0), (0.22, 1), (0.5, 0.32), (0.78, 1), (1, 0)]],
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.66), (0.76, 0.66)]],
    "S": [[(0.86, 0.16), (0.56, 0.0), (0.22, 0.1), (0.14, 0.34), (0.48, 0.5),
           (0.84, 0.64), (0.8, 0.9), (0.46, 1.0), (0.12, 0.88)]],
    "F": [[(0.88, 0), (0.14, 0), (0.14, 1)], [(0.14, 0.5), (0.72, 0.5)]],
    "R": [[(0.14, 1), (0.14, 0), (0.64, 0), (0.86, 0.2), (0.64, 0.48),
           (0.14, 0.48)], [(0.48, 0.48), (0.9, 1)]],
    "M": [[(0, 1), (0, 0), (0.5, 0.56), (1, 0), (1, 1)]],
    "E": [[(0.88, 0), (0.14, 0), (0.14, 1), (0.88, 1)], [(0.14, 0.5), (0.72, 0.5)]],
    "D": [[(0.14, 0), (0.14, 1)],
          [(0.14, 0), (0.58, 0), (0.9, 0.3), (0.9, 0.7), (0.58, 1), (0.14, 1)]],
    " ": [],
}


def caption():
    text = "I WAS FRAMED."
    cw, ch, gap = 46, 62, 17
    total = len(text) * cw + (len(text) - 1) * gap
    bx, by, bw, bh = 512 - total / 2 - 40, 918, total + 80, 90
    rect(bx + 45, by, bw - 90, bh, RED_D)
    rect(bx, by + 45, bw, bh - 90, RED_D)
    for cx, cy in [(bx + 45, by + 45), (bx + bw - 45, by + 45),
                   (bx + 45, by + bh - 45), (bx + bw - 45, by + bh - 45)]:
        circle(cx, cy, 45, RED_D)
    rect(bx + 45, by + 7, bw - 90, bh - 14, RED)
    rect(bx + 7, by + 45, bw - 14, bh - 90, RED)
    for cx, cy in [(bx + 45, by + 45), (bx + bw - 45, by + 45),
                   (bx + 45, by + bh - 45), (bx + bw - 45, by + bh - 45)]:
        circle(cx, cy, 38, RED)
    x = 512 - total / 2
    y = by + (bh - ch) / 2
    for chrc in text:
        if chrc == ".":
            circle(x + cw / 2, y + ch - 7, 9, WHITE)
        for stroke in GLYPHS.get(chrc, []):
            pts = [(x + px * cw, y + py * ch) for px, py in stroke]
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                line(x1, y1 + 3, x2, y2 + 3, 15, RED_D)   # soft shadow
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                line(x1, y1, x2, y2, 14, WHITE)
        x += cw + gap


def render():
    background()
    tree()
    dinner()
    raised_arm()        # behind body: shoulder buried, no stray limb
    dog()
    paw_on_turkey()     # on top of the bird, outlined
    pawprint(786, 902, 24, 0.95)
    caption()
    out = bytearray(1024 * 1024 * 3)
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
