#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

Pure-stdlib flat-vector cartoon rendered with a tiny scanline rasterizer
at 2x supersampling. No text, letters or numerals anywhere in the image:
the clock face carries tick marks and hands only.
"""
import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = 1024 * S
H = 1024 * S
buf = bytearray(W * H * 3)


def C(hexstr):
    return (int(hexstr[1:3], 16), int(hexstr[3:5], 16), int(hexstr[5:7], 16))


def put_span(y, x0, x1, col):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def poly(pts, col):
    """Scanline polygon fill. pts in design coords (1024 space)."""
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)) + 1)
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]
            x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            put_span(y, int(math.ceil(xs[i] - 0.5)), int(math.floor(xs[i + 1] - 0.5)), col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            dy = (yy + 0.5) / S - cy
            t = 1.0 - (dy / ry) ** 2
            if t < 0:
                continue
            dx = rx * math.sqrt(t)
            put_span(yy, int(math.ceil((cx - dx) * S - 0.5)),
                     int(math.floor((cx + dx) * S - 0.5)), col)
    else:
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(56):
            t = 2 * math.pi * i / 56
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        poly(pts, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def ring(cx, cy, rx, ry, w, col, rot=0.0):
    ellipse(cx, cy, rx, ry, col, rot)


def line(x1, y1, x2, y2, w, col):
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    circle(x1, y1, w / 2, col)
    circle(x2, y2, w / 2, col)


def polyline(pts, w, col):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col)


def arc(cx, cy, rx, ry, a0, a1, w, col, rot=0.0):
    pts = []
    steps = max(8, int(abs(a1 - a0) / 6))
    ra = math.radians(rot)
    ca, sa = math.cos(ra), math.sin(ra)
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    polyline(pts, w, col)


def rrect(x, y, w, h, r, col):
    poly([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
          (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)], col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + w - r, y + h - r), (x + r, y + h - r)):
        circle(cx, cy, r, col)


def tri(p1, p2, p3, col):
    poly([p1, p2, p3], col)


INK = C('#26202b')


def outlined_ellipse(cx, cy, rx, ry, col, w=7, rot=0.0, ink=INK):
    ellipse(cx, cy, rx + w / 2, ry + w / 2, ink, rot)
    ellipse(cx, cy, rx - w / 2, ry - w / 2, col, rot)


# ---------------------------------------------------------------- scene
def draw():
    # wall gradient (deep teal night-morning)
    top, bot = C('#123c52'), C('#2b7d8f')
    for y in range(H):
        t = y / H
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        put_span(y, 0, W - 1, col)
    # faint stars / dots on wall
    for (x, y, r) in [(70, 90, 5), (300, 60, 4), (520, 110, 5), (160, 220, 4),
                      (60, 380, 4), (950, 420, 4), (640, 60, 4)]:
        circle(x, y, r, C('#9fd4dd'))

    # window with sunrise, top right
    rrect(712, 52, 262, 300, 26, INK)
    rrect(726, 66, 234, 272, 18, C('#ffd98a'))
    # sky bands
    poly([(726, 66), (960, 66), (960, 170), (726, 170)], C('#ffb36b'))
    poly([(726, 66), (960, 66), (960, 118), (726, 118)], C('#ff8f5e'))
    circle(843, 252, 62, C('#fff3b0'))          # sun
    circle(843, 252, 62, C('#fff3b0'))
    hill = [(726, 338)] + [(843 + 117 * math.cos(math.radians(a)),
                             338 - 40 * math.sin(math.radians(a)))
                            for a in range(180, -1, -15)] + [(960, 338)]
    poly(hill, C('#7fb069'))  # hill, clipped to the window
    line(843, 66, 843, 338, 12, INK)            # mullions
    line(726, 202, 960, 202, 12, INK)
    rrect(712, 52, 262, 300, 26, (0, 0, 0)) if False else None
    # window frame redraw edges
    arc(843, 202, 131, 150, 180, 360, 0, INK) if False else None
    poly([(712, 52), (974, 52), (974, 66), (712, 66)], INK)
    poly([(712, 338), (974, 338), (974, 352), (712, 352)], INK)
    poly([(712, 52), (726, 52), (726, 352), (712, 352)], INK)
    poly([(960, 52), (974, 52), (974, 352), (960, 352)], INK)
    # curtains
    poly([(712, 52), (786, 52), (752, 300), (712, 352)], C('#c94f6d'))
    poly([(974, 52), (900, 52), (934, 300), (974, 352)], C('#c94f6d'))
    poly([(712, 52), (786, 52), (778, 92), (712, 92)], C('#a83a55'))
    poly([(974, 52), (900, 52), (908, 92), (974, 92)], C('#a83a55'))

    # floor
    poly([(0, 800), (1024, 800), (1024, 1024), (0, 1024)], C('#8a5a3b'))
    poly([(0, 800), (1024, 800), (1024, 822), (0, 822)], C('#6f452b'))
    for x in range(-200, 1100, 180):
        line(x, 1024, x + 130, 822, 6, C('#77492e'))

    # rug under cat
    ellipse(590, 880, 430, 108, INK)
    ellipse(590, 876, 420, 100, C('#7c3f8c'))
    ellipse(590, 876, 350, 78, C('#9b59a8'))
    ellipse(590, 876, 275, 56, C('#7c3f8c'))

    # pillow under cat head
    ellipse(408, 640, 215, 92, INK, rot=-6)
    ellipse(408, 634, 205, 84, C('#f4e3c1'), rot=-6)
    ellipse(408, 622, 170, 60, C('#fff6e0'), rot=-6)
    for (x, y) in [(270, 610), (330, 648), (500, 600), (545, 642)]:
        circle(x, y, 9, C('#e8cfa0'))

    # ================= CAT (huge, centre-right, belly-up sprawl) =====
    ORANGE = C('#f58a2a')
    ORANGE_D = C('#d96d14')
    STRIPE = C('#c2570d')
    CREAM = C('#ffe8c8')
    # tail wrapping around front
    arc(700, 760, 300, 120, -15, 165, 64, INK)
    arc(700, 760, 300, 120, -15, 165, 50, ORANGE)
    for a in (25, 55, 85, 115, 145):
        t = math.radians(a)
        x, y = 700 + 300 * math.cos(t), 760 + 120 * math.sin(t)
        line(x, y - 20, x, y + 20, 15, STRIPE)
    ellipse(408, 838, 58, 34, INK, rot=18)      # tail tip
    ellipse(408, 834, 50, 27, CREAM, rot=18)

    # body: giant oval tilted
    outlined_ellipse(650, 660, 320, 215, ORANGE, 9, rot=-8)
    # haunch shading
    ellipse(845, 720, 130, 105, ORANGE_D, rot=-18)
    ellipse(845, 712, 118, 95, ORANGE, rot=-18)
    # cream belly
    ellipse(640, 700, 205, 128, CREAM, rot=-8)
    ellipse(620, 682, 165, 98, C('#fff3da'), rot=-8)
    # belly stripes (curved)
    for (cx, cy, rx, ry) in [(520, 640, 60, 34), (650, 615, 66, 36),
                             (775, 645, 58, 32)]:
        arc(cx, cy, rx, ry, 200, 340, 13, STRIPE)
    # back stripes
    for (x, y, a) in [(575, 492, 78), (675, 478, 88), (775, 500, 98),
                      (858, 556, 112)]:
        t = math.radians(a)
        line(x, y, x + 46 * math.cos(t), y + 46 * math.sin(t), 17, STRIPE)

    # hind paw kicked up in the air (right), toes splayed
    line(880, 620, 945, 500, 74, INK)
    line(880, 620, 945, 500, 60, ORANGE)
    outlined_ellipse(952, 478, 52, 62, ORANGE, 8, rot=18)
    for (x, y) in [(922, 442), (952, 430), (982, 444)]:
        outlined_ellipse(x, y, 17, 24, ORANGE, 6, rot=(x - 952) // 2)
        ellipse(x, y + 3, 8, 12, C('#ffb3c1'))
    ellipse(952, 492, 26, 30, C('#ffb3c1'))     # main pad
    # other hind foot flopped at bottom right
    outlined_ellipse(905, 845, 78, 42, ORANGE, 8, rot=-12)
    for dx in (-38, 0, 38):
        line(905 + dx, 822, 905 + dx, 852, 8, STRIPE)
    ellipse(905, 852, 34, 18, C('#ffb3c1'), rot=-12)

    # front paw draped over toward the clock (muffling a bell) - drawn
    # later, over the clock. Upper front paw curled on belly:
    line(540, 600, 600, 690, 66, INK)
    line(540, 600, 600, 690, 53, ORANGE)
    outlined_ellipse(612, 706, 44, 38, ORANGE, 8, rot=24)
    for dx in (-20, 2, 24):
        line(612 + dx, 684, 612 + dx + 6, 712, 7, STRIPE)

    # ---- head, resting left on pillow, blissful
    # ears
    tri((318, 452), (300, 340), (408, 408), INK)
    tri((330, 440), (320, 362), (396, 408), ORANGE)
    tri((340, 428), (336, 382), (382, 410), C('#ffb3c1'))
    # far ear folded flat (sleeping through it)
    tri((520, 420), (640, 368), (566, 492), INK)
    tri((528, 428), (612, 388), (560, 478), ORANGE_D)
    tri((540, 432), (592, 404), (556, 462), C('#ffb3c1'))
    outlined_ellipse(448, 520, 168, 142, ORANGE, 9, rot=-6)
    # forehead stripes
    for (x, y) in [(408, 398), (452, 390), (496, 400)]:
        line(x, y, x - 4, y + 42, 14, STRIPE)
    # cheek fluff
    tri((300, 560), (252, 596), (312, 612), ORANGE)
    tri((592, 548), (642, 578), (584, 606), ORANGE)
    # muzzle
    ellipse(448, 592, 96, 62, CREAM)
    ellipse(448, 582, 80, 50, C('#fff3da'))
    # closed blissful eyes (happy arcs)
    arc(378, 512, 40, 30, 15, 165, 13, INK)
    arc(518, 512, 40, 30, 15, 165, 13, INK)
    # raised contented brows
    arc(378, 478, 34, 20, 200, 330, 9, STRIPE)
    arc(518, 478, 34, 20, 210, 340, 9, STRIPE)
    # nose + tiny open snore mouth with tongue
    tri((430, 556), (466, 556), (448, 578), C('#e85d75'))
    arc(448, 578, 30, 24, 10, 170, 9, INK)
    ellipse(448, 612, 22, 15, C('#e85d75'))
    ellipse(448, 606, 22, 10, C('#ff8fa3'))
    # whiskers drooping
    for (x1, y1, x2, y2) in [(352, 580, 268, 566), (352, 600, 272, 606),
                             (544, 580, 628, 566), (544, 600, 624, 606)]:
        line(x1, y1, x2, y2, 6, C('#fff6e0'))
    # pink foam earplug in near ear + spare plug dangling on a string
    ellipse(352, 416, 25, 32, INK, rot=-18)
    ellipse(352, 414, 20, 27, C('#ff5d8f'), rot=-18)
    ellipse(346, 402, 9, 13, C('#ff9eb8'), rot=-18)
    arc(352, 444, 46, 60, 300, 60, 5, C('#ffd166'))
    ellipse(398, 500, 15, 20, INK, rot=14)
    ellipse(398, 498, 11, 16, C('#ff5d8f'), rot=14)

    # dream bubble above head: a fish (no letters!)
    for (x, y, r) in [(300, 330, 13), (262, 292, 19), (222, 246, 26)]:
        outlined_ellipse(x, y, r, r * 0.85, C('#eaf7fb'), 5)
    outlined_ellipse(196, 168, 118, 84, C('#eaf7fb'), 6)
    ellipse(158, 138, 52, 26, C('#ffffff'), rot=-18)
    # fish inside dream
    tri((238, 168), (292, 128), (292, 208), C('#4cc9f0'))
    outlined_ellipse(196, 168, 62, 40, C('#4cc9f0'), 6)
    ellipse(176, 156, 34, 20, C('#90e0ef'), rot=-14)
    circle(162, 158, 8, INK)
    circle(165, 155, 3, C('#ffffff'))
    arc(140, 176, 16, 12, 300, 60, 6, INK)
    arc(212, 168, 22, 30, 250, 110, 7, C('#4361ee'))
    for (x, y, r) in [(120, 118, 7), (104, 142, 5), (268, 106, 6)]:
        circle(x, y, r, C('#90e0ef'))

    # ================= CLOCK (small, left, losing its mind) ==========
    # stool it stands/jumps on
    poly([(96, 838), (300, 838), (322, 876), (74, 876)], INK)
    poly([(104, 842), (292, 842), (310, 870), (86, 870)], C('#5d9c59'))
    line(118, 876, 104, 958, 20, INK)
    line(278, 876, 292, 958, 20, INK)
    line(112, 922, 286, 922, 12, C('#4a7d46'))

    CX, CY, CR = 198, 652, 118      # clock centre / radius
    RED = C('#d93a2e')
    RED_D = C('#b02a20')
    GOLD = C('#ffc93c')
    # motion / shake arcs around body
    for (rx, a0, a1) in [(150, 130, 215), (172, 140, 205),
                         (150, -35, 40), (172, -25, 30)]:
        arc(CX, CY, rx, rx, a0, a1, 10, C('#ffd166'))
    # legs mid-jump, kicking
    line(CX - 52, CY + 104, CX - 92, CY + 168, 26, INK)
    line(CX - 52, CY + 104, CX - 92, CY + 168, 17, RED_D)
    ellipse(CX - 104, CY + 178, 34, 16, INK, rot=-16)
    ellipse(CX - 104, CY + 174, 30, 13, C('#4361ee'), rot=-16)
    line(CX + 56, CY + 104, CX + 96, CY + 150, 26, INK)
    line(CX + 56, CY + 104, CX + 96, CY + 150, 17, RED_D)
    ellipse(CX + 108, CY + 158, 34, 16, INK, rot=14)
    ellipse(CX + 108, CY + 154, 30, 13, C('#4361ee'), rot=14)

    # four frantic arms (behind body) -------------------------------
    # arm 1 (upper left): cymbal crashing
    line(CX - 96, CY - 40, 68, 462, 24, INK)
    line(CX - 96, CY - 40, 68, 462, 15, RED)
    ellipse(68, 438, 50, 50, INK)
    ellipse(68, 438, 44, 44, GOLD)
    ellipse(68, 438, 28, 28, C('#ffd166'))
    circle(68, 438, 11, C('#e0a81e'))
    # arm 2 (lower left): feather tickling toward cat paw/belly
    line(CX - 104, CY + 46, 84, 760, 24, INK)
    line(CX - 104, CY + 46, 84, 760, 15, RED)
    # arm 3 (upper right): megaphone aimed at cat's ear
    line(CX + 100, CY - 52, 240, 551, 24, INK)
    line(CX + 100, CY - 52, 240, 551, 15, RED)
    # arm 4 (lower right): spray bottle squirting the cat
    line(CX + 104, CY + 52, 306, 774, 24, INK)
    line(CX + 104, CY + 52, 306, 774, 15, RED)

    # bells + hammer (behind top of body)
    line(CX - 66, CY - 96, CX - 104, CY - 148, 18, INK)
    line(CX + 66, CY - 96, CX + 104, CY - 148, 18, INK)
    ellipse(CX - 122, CY - 162, 56, 44, INK, rot=-32)
    ellipse(CX - 122, CY - 166, 50, 38, GOLD, rot=-32)
    ellipse(CX - 140, CY - 182, 24, 14, C('#ffe29a'), rot=-32)
    ellipse(CX + 122, CY - 162, 56, 44, INK, rot=32)
    ellipse(CX + 122, CY - 166, 50, 38, GOLD, rot=32)
    ellipse(CX + 104, CY - 182, 24, 14, C('#ffe29a'), rot=32)
    # hammer mid-swing
    line(CX, CY - 112, CX + 44, CY - 186, 14, INK)
    circle(CX + 50, CY - 194, 20, INK)
    circle(CX + 50, CY - 196, 16, RED)
    # ringing arcs off bells
    arc(CX - 122, CY - 162, 78, 64, 170, 285, 9, C('#ffd166'))
    arc(CX - 122, CY - 162, 100, 84, 180, 275, 9, C('#ffb36b'))
    arc(CX + 122, CY - 162, 78, 64, 255, 370, 9, C('#ffd166'))

    # body
    outlined_ellipse(CX, CY, CR, CR, RED, 10)
    ellipse(CX - 40, CY - 62, 52, 30, C('#f0665a'), rot=-32)   # sheen
    outlined_ellipse(CX, CY, CR - 26, CR - 26, C('#fff6e0'), 7)
    # tick marks only (NO numerals)
    for i in range(12):
        a = math.radians(i * 30)
        r1 = CR - 44 if i % 3 == 0 else CR - 40
        wdt = 11 if i % 3 == 0 else 7
        line(CX + r1 * math.sin(a), CY - r1 * math.cos(a),
             CX + (CR - 32) * math.sin(a), CY - (CR - 32) * math.cos(a),
             wdt, INK)
    # hands: just past seven, trembling (double ghost hand)
    line(CX, CY, CX - 44, CY + 40, 15, C('#ffb3c1'))
    line(CX, CY, CX - 40, CY + 44, 15, INK)        # hour hand ~7
    line(CX, CY, CX + 14, CY - 72, 11, INK)        # minute hand
    line(CX, CY, CX + 52, CY + 56, 6, RED)         # second hand
    circle(CX, CY, 13, INK)
    circle(CX, CY, 7, GOLD)
    # bulging eyes staring at cat (upper face)
    for ex in (CX - 40, CX + 40):
        outlined_ellipse(ex, CY - 52, 27, 31, C('#ffffff'), 6)
        circle(ex + 11, CY - 50, 11, INK)
        circle(ex + 15, CY - 55, 4, C('#ffffff'))
    # furious brows
    line(CX - 70, CY - 96, CX - 16, CY - 78, 13, INK)
    line(CX + 70, CY - 96, CX + 16, CY - 78, 13, INK)
    # popping vein
    arc(CX - 84, CY - 66, 16, 22, 250, 470, 8, C('#4361ee'))
    line(CX - 84, CY - 88, CX - 84, CY - 66, 8, C('#4361ee'))
    # wide shouting mouth (lower face)
    outlined_ellipse(CX + 6, CY + 58, 40, 34, C('#7a1f1f'), 7)
    ellipse(CX + 6, CY + 74, 26, 15, C('#e85d75'))
    poly([(CX - 30, CY + 34), (CX + 42, CY + 34), (CX + 36, CY + 50),
          (CX - 24, CY + 50)], C('#ffffff'))
    # sweat drops flying
    for (x, y, a) in [(64, 430, -30), (330, 420, 30), (44, 580, -50),
                      (352, 640, 50)]:
        ellipse(x, y, 13, 20, INK, rot=a)
        ellipse(x, y, 10, 17, C('#4cc9f0'), rot=a)
        circle(x - 3, y - 5, 4, C('#caf0f8'))

    # megaphone in upper-right hand, aimed at cat's plugged ear
    poly([(238, 528), (238, 574), (302, 606), (302, 496)], INK)
    poly([(245, 534), (245, 568), (296, 596), (296, 506)], C('#4361ee'))
    ellipse(302, 551, 17, 56, INK)
    ellipse(302, 551, 12, 49, C('#90e0ef'))
    ellipse(302, 551, 6, 32, C('#4361ee'))
    rrect(216, 537, 30, 28, 8, INK)
    circle(238, 551, 16, INK)                   # gripping hand
    circle(238, 551, 11, RED)
    # sound waves from megaphone bouncing off the earplug
    for (rx, col) in [(34, C('#ffd166')), (62, C('#ffb36b'))]:
        arc(316, 551, rx, rx * 0.95, -48, 48, 10, col)

    # spray bottle in lower-right hand + droplets arcing to cat belly
    rrect(288, 748, 52, 78, 14, INK)
    rrect(295, 755, 38, 64, 10, C('#4cc9f0'))
    poly([(304, 748), (304, 726), (356, 716), (358, 736), (326, 748)], INK)
    line(326, 732, 306, 772, 10, INK)           # trigger
    circle(306, 774, 16, INK)
    circle(306, 774, 11, RED)
    for (x, y, r) in [(392, 706, 9), (434, 692, 8), (476, 686, 9),
                      (516, 690, 8), (408, 734, 7), (452, 724, 7),
                      (496, 722, 7)]:
        circle(x, y, r, C('#4cc9f0'))
        circle(x - 3, y - 3, 3, C('#caf0f8'))

    # big soft feather in lower-left hand, tickling toward the cat
    ellipse(164, 806, 100, 42, INK, rot=38)
    ellipse(164, 802, 94, 37, C('#eda4ba'), rot=38)
    ellipse(150, 792, 64, 23, C('#f6c6d4'), rot=38)
    line(84, 760, 232, 862, 8, C('#fff6e0'))    # shaft over the vane
    for t in range(5):
        fx, fy = 118 + t * 20, 788 + t * 15
        line(fx, fy, fx - 30, fy + 30, 6, C('#e07a97'))
    circle(84, 760, 16, INK)
    circle(84, 760, 11, RED)

    # cat's other front paw curled cosily under its chin
    outlined_ellipse(398, 656, 58, 42, ORANGE, 8, rot=-14)
    for dx in (-32, -4, 24):
        line(398 + dx, 632, 398 + dx - 4, 662, 8, STRIPE)
    ellipse(398, 668, 28, 16, C('#ffb3c1'), rot=-14)

    # props on floor: spilled coffee + dropped trumpet (already tried!)
    ellipse(452, 946, 92, 24, C('#5b3a24'))
    ellipse(452, 942, 78, 19, C('#7a4a2b'))
    rrect(398, 896, 54, 44, 10, INK)
    rrect(405, 903, 40, 30, 7, C('#ffffff'))
    arc(452, 918, 20, 16, -80, 80, 9, INK)
    ellipse(425, 903, 20, 7, C('#7a4a2b'))
    # trumpet lying abandoned
    line(700, 952, 852, 928, 20, INK)
    line(700, 952, 852, 928, 13, GOLD)
    poly([(852, 928), (918, 892), (918, 956)], INK)
    poly([(856, 928), (910, 900), (910, 950)], C('#ffd166'))
    for x in (742, 782, 822):
        circle(x, 940 - (x - 742) // 8, 13, INK)
        circle(x, 938 - (x - 742) // 8, 9, C('#e0a81e'))
    # tiny second alarm clock face-down, exhausted (tried and failed)
    outlined_ellipse(596, 940, 46, 30, C('#4361ee'), 7, rot=-10)
    ellipse(566, 914, 22, 16, GOLD, rot=-30)
    ellipse(626, 910, 22, 16, GOLD, rot=30)
    arc(596, 932, 26, 16, 200, 340, 7, INK)
    line(578, 968, 566, 988, 12, INK)
    line(614, 968, 628, 986, 12, INK)


def downscale():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        i0 = (2 * y) * W * 3
        i1 = (2 * y + 1) * W * 3
        j = y * 3072
        for x in range(1024):
            a = i0 + x * 6
            b = i1 + x * 6
            out[j] = (buf[a] + buf[a + 3] + buf[b] + buf[b + 3]) >> 2
            out[j + 1] = (buf[a + 1] + buf[a + 4] + buf[b + 1] + buf[b + 4]) >> 2
            out[j + 2] = (buf[a + 2] + buf[a + 5] + buf[b + 2] + buf[b + 5]) >> 2
            j += 3
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    for y in range(1024):
        raw.append(1)  # Sub filter
        row = rgb[y * 3072:(y + 1) * 3072]
        enc = bytearray(3072)
        for i, v in enumerate(row):
            enc[i] = (v - row[i - 3]) & 0xFF if i >= 3 else v
        raw += enc

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
           chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downscale()
    out = '/output/entry.png' if os.path.isdir('/output') else 'entry.png'
    n = write_png(out, rgb)
    assert 0 < n <= 1048576, n  # RULES cap: entry.png at most 1 MiB
    print(out, n)


if __name__ == '__main__':
    main()
