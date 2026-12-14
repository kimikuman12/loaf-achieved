#!/usr/bin/env python3
"""Loaf Achieved — a flour-dusted robot proudly holding its first sourdough.

Drawn entirely with PIL primitives (supersampled 3x, then downscaled) so the
entry is a single self-contained program: it writes entry.png (1024x1024)
into MAKEFUN_OUTPUT_DIR, falling back to ./out when the variable is unset.

Composition notes (the joke, readable at thumbnail size):
  * the loaf is wider than the robot and droops over its hands like it is
    melting — the robot is beaming anyway;
  * a white flour handprint sits squarely on its chest, proof of work;
  * a tilted chef hat, flour speckles everywhere, one foot skidding out
    from under the weight, and two curls of steam shaped like applause.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 3                      # supersample factor
W = H = 1024               # final size (<= 1024x1024 per the brief)

# palette — warm bakery, storybook outlines
INK = (74, 44, 26)         # dark cocoa outline
CREAM = (250, 238, 214)
ENAMEL = (246, 231, 199)   # robot head
TEAL = (79, 125, 122)      # robot body
TEAL_DK = (56, 94, 93)
TEAL_LT = (112, 158, 152)
SCREEN = (52, 44, 48)      # face screen
AMBER = (255, 183, 77)     # eyes / lamp glow
BLUSH = (240, 140, 120)
CRUST = (196, 116, 52)     # sourdough crust
CRUST_DK = (158, 82, 34)
CRUST_LT = (232, 164, 92)
CRUMB = (250, 226, 178)    # pale scoring slashes
FLOUR = (255, 252, 244)


def sc(v):
    return v * S


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def capsule(d, p0, p1, width, fill):
    d.line([sc(p0[0]), sc(p0[1]), sc(p1[0]), sc(p1[1])],
           fill=fill, width=int(sc(width)))
    r = width / 2
    for x, y in (p0, p1):
        d.ellipse(box(x - r, y - r, x + r, y + r), fill=fill)


def polyline(d, pts, width, fill):
    for a, b in zip(pts, pts[1:]):
        capsule(d, a, b, width, fill)


def bezier(p0, p1, p2, p3, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def sparkle(d, cx, cy, r, fill):
    pts = []
    for i in range(8):
        ang = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.34
        pts.append((sc(cx + rad * math.cos(ang)), sc(cy + rad * math.sin(ang))))
    d.polygon(pts, fill=fill)


def steam_curl(base, img, x, y, height, lean, width=13):
    """A soft S-curl of steam, drawn on its own layer and blurred."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = []
    for i in range(41):
        t = i / 40
        px = x + lean * math.sin(t * math.pi * 1.6) * (0.4 + 0.6 * t)
        py = y - height * t
        pts.append((px, py))
    for a, b in zip(pts, pts[1:]):
        t = (y - a[1]) / height
        capsule(d, a, b, width * (1 - 0.45 * t), (255, 250, 238, int(215 * (1 - t * 0.75))))
    layer = layer.filter(ImageFilter.GaussianBlur(sc(3)))
    base.alpha_composite(layer)


def background(img):
    d = ImageDraw.Draw(img)
    top, mid, bot = (252, 231, 196), (246, 205, 155), (222, 158, 104)
    for y in range(H):
        t = y / H
        c = lerp(top, mid, t * 2) if t < 0.5 else lerp(mid, bot, (t - 0.5) * 2)
        d.line([0, sc(y), sc(W), sc(y)], fill=c, width=S)
    # big soft arch of window light behind the robot (negative space)
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(26, 0, -1):
        r = 300 + i * 9
        gd.ellipse(box(512 - r, 500 - r * 1.08, 512 + r, 500 + r * 1.08),
                   fill=(255, 244, 214, 7))
    gd.ellipse(box(512 - 308, 500 - 333, 512 + 308, 500 + 333),
               fill=(255, 246, 220, 90))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(sc(6))))
    d = ImageDraw.Draw(img)
    # faint arch outline, like a bakery window frame
    d.arc(box(512 - 322, 500 - 348, 512 + 322, 500 + 348), 180, 360,
          fill=(196, 138, 88), width=int(sc(5)))
    capsule(d, (190, 498), (190, 852), 5, (196, 138, 88))
    capsule(d, (834, 498), (834, 852), 5, (196, 138, 88))
    # two pendant lamps, small, in the upper corners
    for cx in (128, 896):
        capsule(d, (cx, 0), (cx, 92), 5, INK)
        d.polygon([(sc(cx - 44), sc(140)), (sc(cx + 44), sc(140)),
                   (sc(cx + 18), sc(92)), (sc(cx - 18), sc(92))],
                  fill=(150, 84, 52), outline=INK, width=int(sc(4)))
        d.ellipse(box(cx - 15, 132, cx + 15, 162), fill=AMBER, outline=INK,
                  width=int(sc(4)))
    # floor + soft contact shadow
    d.ellipse(box(140, 838, 884, 972), fill=(205, 138, 84))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse(box(252, 862, 772, 946), fill=(90, 48, 24, 110))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(sc(10))))


def loaf(img):
    """The oversized, drooping sourdough — wider than the robot."""
    d = ImageDraw.Draw(img)
    # silhouette: a tall domed boule whose ends droop past the hands,
    # the left end hanging lower than the right (it is winning)
    pts = []
    pts += bezier((212, 806), (188, 700), (252, 596), (368, 562))   # left flank
    pts += bezier((368, 562), (448, 536), (580, 536), (660, 564))   # dome
    pts += bezier((660, 564), (772, 600), (834, 692), (816, 782))   # right flank
    pts += bezier((816, 782), (742, 756), (640, 732), (512, 734))   # underside R
    pts += bezier((512, 734), (386, 736), (286, 766), (212, 806))   # underside L
    d.polygon([(sc(x), sc(y)) for x, y in pts], fill=CRUST,
              outline=INK, width=int(sc(7)))
    # baked gradient: darker base band, glowing top
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse(box(220, 620, 804, 900), fill=CRUST_DK + (120,))
    ld.ellipse(box(290, 500, 734, 720), fill=CRUST_LT + (150,))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon([(sc(x), sc(y)) for x, y in pts], fill=255)
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"),
              (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.line([(sc(x), sc(y)) for x, y in pts + [pts[0]]], fill=INK,
           width=int(sc(7)), joint="curve")
    # flour dusting across the top
    rng = random.Random(7)
    dust = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(dust)
    for _ in range(90):
        x = rng.gauss(512, 175)
        y = 592 + rng.gauss(0, 26) + 72 * ((x - 512) / 318) ** 2
        r = rng.uniform(6, 26)
        dd.ellipse(box(x - r, y - r * 0.45, x + r, y + r * 0.45),
                   fill=FLOUR + (rng.randint(36, 105),))
    dust.putalpha(dust.split()[3].point(lambda a: a))
    img.paste(Image.alpha_composite(img.convert("RGBA"), dust).convert("RGB"),
              (0, 0), mask)
    d = ImageDraw.Draw(img)
    # three pale scoring slashes, curved leaf shapes opening like a grin
    for cx, cy in ((368, 640), (512, 614), (656, 640)):
        slash = bezier((cx - 56, cy + 30), (cx - 26, cy - 14),
                       (cx + 24, cy - 30), (cx + 56, cy - 22), n=20)
        for i, (a, b) in enumerate(zip(slash, slash[1:])):
            taper = math.sin(math.pi * (i + 0.5) / len(slash))
            capsule(d, a, b, 6 + 26 * taper, CRUMB)
        lip = [(x, y + 20) for x, y in slash[3:-3]]
        polyline(d, lip, 6, CRUST_DK)
    # crackle speckles on the crust
    for _ in range(70):
        x = rng.uniform(250, 774)
        y = rng.uniform(600, 780)
        if ((x - 512) / 310) ** 2 + ((y - 672) / 130) ** 2 < 0.92:
            r = rng.uniform(2.5, 6)
            d.ellipse(box(x - r, y - r, x + r, y + r), fill=CRUST_DK)


def robot(img):
    d = ImageDraw.Draw(img)
    # legs: one planted, one skidding out under the weight
    capsule(d, (448, 756), (438, 852), 46, TEAL_DK)
    capsule(d, (576, 756), (652, 838), 46, TEAL_DK)
    # feet (chunky boots); the skidding one tips up at the toe
    d.rounded_rectangle(box(368, 842, 508, 896), radius=sc(26),
                        fill=(150, 84, 52), outline=INK, width=int(sc(6)))
    d.polygon([(sc(600), sc(856)), (sc(734), sc(832)), (sc(744), sc(868)),
               (sc(618), sc(894))], fill=(150, 84, 52), outline=INK,
              width=int(sc(6)))
    # skid marks
    for i, yy in enumerate((884, 904, 924)):
        capsule(d, (700 + i * 16, yy), (792 + i * 16, yy), 6, (170, 108, 66))
    # body
    d.rounded_rectangle(box(368, 408, 656, 788), radius=sc(72),
                        fill=TEAL, outline=INK, width=int(sc(7)))
    d.rounded_rectangle(box(404, 444, 620, 752), radius=sc(52),
                        fill=TEAL_LT)
    # belly panel + rivets + a little heart gauge, pegged at full
    d.rounded_rectangle(box(440, 560, 584, 724), radius=sc(36),
                        fill=CREAM, outline=INK, width=int(sc(5)))
    for x, y in ((392, 436), (632, 436), (392, 760), (632, 760)):
        d.ellipse(box(x - 9, y - 9, x + 9, y + 9), fill=AMBER, outline=INK,
                  width=int(sc(4)))
    hx, hy, hr = 512, 648, 30
    heart = [(hx, hy + hr * 1.15),
             (hx - hr * 1.25, hy - hr * 0.1), (hx - hr * 0.62, hy - hr * 0.95),
             (hx, hy - hr * 0.35), (hx + hr * 0.62, hy - hr * 0.95),
             (hx + hr * 1.25, hy - hr * 0.1)]
    d.polygon([(sc(x), sc(y)) for x, y in heart], fill=(214, 84, 74),
              outline=INK, width=int(sc(5)))
    # arms: tube limbs from the shoulders, elbows out, reaching forward
    # under the loaf (the loaf, drawn next, covers the wrists; hands after)
    for shoulder, elbow, wrist in (((372, 515), (300, 612), (318, 752)),
                                   ((652, 515), (724, 612), (706, 728))):
        polyline(d, [shoulder, elbow, wrist], 54, INK)
        polyline(d, [shoulder, elbow, wrist], 41, TEAL)
        d.ellipse(box(shoulder[0] - 17, shoulder[1] - 17,
                      shoulder[0] + 17, shoulder[1] + 17), fill=AMBER,
                  outline=INK, width=int(sc(4)))
    # THE flour handprint, square on the chest above the loaf
    hand = Image.new("RGBA", img.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hand)
    palm = (512, 512)
    hd.ellipse(box(palm[0] - 34, palm[1] - 30, palm[0] + 34, palm[1] + 38),
               fill=FLOUR + (235,))
    for ang, ln, wd in ((-58, 52, 17), (-30, 64, 18), (-4, 68, 18),
                        (24, 58, 17), (62, 44, 16)):
        a = math.radians(ang - 90)
        tip = (palm[0] + ln * math.cos(a), palm[1] - 18 + ln * math.sin(a))
        capsule(hd, (palm[0], palm[1] - 16), tip, wd, FLOUR + (235,))
    img.alpha_composite(hand.filter(ImageFilter.GaussianBlur(sc(1.6))))
    d = ImageDraw.Draw(img)
    # neck + head
    d.rectangle(box(478, 386, 546, 428), fill=TEAL_DK, outline=INK,
                width=int(sc(5)))
    for cx in (352, 672):                       # ear knobs
        d.ellipse(box(cx - 30, 268, cx + 30, 328), fill=AMBER, outline=INK,
                  width=int(sc(6)))
        d.ellipse(box(cx - 12, 286, cx + 12, 310), fill=CRUST)
    d.rounded_rectangle(box(356, 168, 668, 410), radius=sc(84),
                        fill=ENAMEL, outline=INK, width=int(sc(7)))
    # face screen
    d.rounded_rectangle(box(392, 210, 632, 372), radius=sc(58),
                        fill=SCREEN)
    # eyes: wide, pupils slid toward the drooping loaf, brows up in triumph
    for cx in (462, 562):
        d.ellipse(box(cx - 34, 248, cx + 34, 316), fill=(255, 248, 230))
        d.ellipse(box(cx - 15, 278, cx + 19, 312), fill=INK)
        d.ellipse(box(cx - 6, 284, cx + 6, 296), fill=(255, 255, 255))
        d.arc(box(cx - 38, 222, cx + 38, 262), 200, 340, fill=AMBER,
              width=int(sc(9)))
    # wobbly proud grin
    d.arc(box(472, 300, 552, 362), 15, 165, fill=AMBER, width=int(sc(10)))
    capsule(d, (472, 330), (460, 318), 9, AMBER)
    capsule(d, (552, 330), (564, 318), 9, AMBER)
    # blush
    for cx in (424, 600):
        bl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(bl).ellipse(box(cx - 26, 316, cx + 26, 344),
                                   fill=BLUSH + (150,))
        img.alpha_composite(bl.filter(ImageFilter.GaussianBlur(sc(4))))
    d = ImageDraw.Draw(img)
    # tilted chef hat, flour-dusted, sliding over one ear
    hat = Image.new("RGBA", (sc(420), sc(300)), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hat)
    for cx, cy, r in ((150, 150, 86), (230, 108, 98), (310, 150, 84),
                      (196, 168, 82), (272, 168, 80)):
        hd.ellipse([sc(cx - r), sc(cy - r), sc(cx + r), sc(cy + r)],
                   fill=FLOUR + (255,), outline=INK + (255,), width=int(sc(6)))
    hd.rounded_rectangle([sc(118), sc(196), sc(344), sc(262)], radius=sc(24),
                         fill=(240, 228, 204, 255), outline=INK + (255,),
                         width=int(sc(6)))
    hat = hat.rotate(11, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(hat, (sc(512) - hat.width // 2, sc(118) - hat.height // 2))


def hands_and_flour(img):
    d = ImageDraw.Draw(img)
    # hands cupped under the loaf's sagging underside, fingertips just
    # curling up its front — the loaf is resting on them, barely
    for cx, cy in ((318, 782), (706, 758)):
        for i in range(3):
            fx = cx + (i - 1) * 30
            capsule(d, (fx, cy - 6), (fx, cy - 58), 21, ENAMEL)
        d.ellipse(box(cx - 48, cy - 34, cx + 48, cy + 42), fill=ENAMEL,
                  outline=INK, width=int(sc(6)))
        for i in range(3):
            fx = cx + (i - 1) * 30
            capsule(d, (fx, cy - 30), (fx, cy - 56), 21, ENAMEL)
            d.arc(box(fx - 11, cy - 68, fx + 11, cy - 44), 180, 360,
                  fill=INK, width=int(sc(4)))
        for gx in (cx - 15, cx + 15):      # finger separations
            capsule(d, (gx, cy - 52), (gx, cy - 26), 4, INK)
    # flour speckles: on the robot, the hat, and drifting in the air
    rng = random.Random(42)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for _ in range(170):
        if rng.random() < 0.72:      # clustered on head/body/loaf
            x = rng.gauss(512, 165)
            y = rng.uniform(150, 790)
            r = rng.uniform(2, 7)
            alpha = rng.randint(90, 225)
        else:                        # a few drifting motes, kept faint
            x = rng.uniform(90, 934)
            y = rng.uniform(90, 860)
            r = rng.uniform(1.6, 4.2)
            alpha = rng.randint(45, 110)
        ld.ellipse(box(x - r, y - r, x + r, y + r), fill=FLOUR + (alpha,))
    # a dusting handprint smudge on one cheek of the loaf
    img.alpha_composite(layer)
    # sparkles of triumph
    d = ImageDraw.Draw(img)
    for cx, cy, r in ((196, 300, 30), (828, 300, 30), (238, 470, 20),
                      (786, 470, 20)):
        sparkle(d, cx, cy, r, (255, 196, 84))
    # one bead of effort flying off
    d.ellipse(box(676, 196, 706, 238), fill=(140, 200, 220), outline=INK,
              width=int(sc(4)))
    d.polygon([(sc(676), sc(214)), (sc(691), sc(178)), (sc(706), sc(214))],
              fill=(140, 200, 220), outline=INK, width=int(sc(4)))


def main():
    img = Image.new("RGBA", (sc(W), sc(H)), CREAM + (255,))
    background(img)
    robot(img)          # body/head; arms end where the loaf will cover them
    loaf(img)           # oversized loaf in front of the belly
    hands_and_flour(img)
    # steam last, curling up either side of the face
    steam_curl(img, img, 262, 580, 220, 26)
    steam_curl(img, img, 762, 580, 220, -26)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "out")
    os.makedirs(out_dir, exist_ok=True)
    final = img.convert("RGB").resize((W, H), Image.LANCZOS)
    path = os.path.join(out_dir, "entry.png")
    final.save(path, "PNG", optimize=True)
    print(f"wrote {path} ({final.width}x{final.height}, "
          f"{os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
