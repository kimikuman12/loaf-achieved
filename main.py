#!/usr/bin/env python3
"""Loaf Achieved - a proud teal robot holding an oversized sourdough.

Pure Python standard library only (no PIL / numpy): a small deterministic
scanline rasterizer (ellipses, polygons, rounded rects, capsule strokes)
renders at 2x supersampling, box-downsamples, and writes entry.png with a
hand-rolled PNG encoder (zlib + struct).
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor
W = SIZE * SS
H = SIZE * SS

# ---------------------------------------------------------------- palette
CREAM      = (247, 232, 201)   # warm bakery background
CREAM_HI   = (252, 242, 219)
CREAM_LO   = (240, 216, 176)
HALO       = (250, 238, 210)
SHADOW     = (232, 205, 162)
INK        = (23, 55, 54)      # thick outline colour
TEAL       = (47, 168, 160)
TEAL_DARK  = (32, 133, 128)
TEAL_DEEP  = (23, 73, 79)      # face screen
TEAL_PALE  = (140, 216, 207)
ORANGE     = (238, 138, 60)
ORANGE_DK  = (204, 105, 38)
WHITE      = (255, 253, 248)
FLOUR      = (255, 251, 240)
CHEEK      = (244, 150, 138)
CRUST      = (201, 118, 46)    # sourdough crust
CRUST_DK   = (160, 86, 30)
CRUST_HI   = (226, 156, 76)
SCORE      = (250, 226, 182)   # pale scored slash
STEAM      = (255, 255, 255)
STEAM_EDGE = (214, 200, 178)


# ---------------------------------------------------------------- canvas
class Canvas:
    """RGB framebuffer with scanline span fills. Coordinates are given in
    final-image (1024) space and scaled by SS internally."""

    def __init__(self):
        self.buf = bytearray(W * H * 3)
        self._bytes = {}

    def _cb(self, color):
        b = self._bytes.get(color)
        if b is None:
            b = bytes(color)
            self._bytes[color] = b
        return b

    def span(self, y, x0, x1, color):
        """Fill one internal-resolution row span [x0, x1)."""
        if y < 0 or y >= H:
            return
        if x0 < 0:
            x0 = 0
        if x1 > W:
            x1 = W
        if x1 <= x0:
            return
        i = (y * W + x0) * 3
        self.buf[i:i + (x1 - x0) * 3] = self._cb(color) * (x1 - x0)

    def gradient_bg(self, top, bottom):
        for y in range(H):
            t = y / (H - 1)
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t + 0.5)
                      for i in range(3))
            self.span(y, 0, W, c)

    # -- shapes (1024-space inputs) --------------------------------------
    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        if rot == 0.0:
            y0 = int(math.floor(cy - ry))
            y1 = int(math.ceil(cy + ry))
            for y in range(y0, y1 + 1):
                dy = (y + 0.5 - cy) / ry
                if dy * dy >= 1.0:
                    continue
                dx = rx * math.sqrt(1.0 - dy * dy)
                self.span(y, int(math.floor(cx - dx)),
                          int(math.ceil(cx + dx)), color)
            return
        # rotated ellipse: solve the quadratic per scanline
        ca, sa = math.cos(rot), math.sin(rot)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        yext = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        # A x^2 + B x + C = 0 in offset coords (u = x-cx, v = y-cy)
        a = (ca / rx) ** 2 + (sa / ry) ** 2
        for y in range(int(math.floor(cy - yext)),
                       int(math.ceil(cy + yext)) + 1):
            v = y + 0.5 - cy
            b = 2.0 * v * ca * sa * (1.0 / rx ** 2 - 1.0 / ry ** 2)
            c = (sa * v / rx) ** 2 + (ca * v / ry) ** 2 - 1.0
            disc = b * b - 4.0 * a * c
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            u0 = (-b - sq) / (2.0 * a)
            u1 = (-b + sq) / (2.0 * a)
            self.span(y, int(math.floor(cx + u0)),
                      int(math.ceil(cx + u1)), color)
        _ = ext

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y0 = int(math.floor(min(ys)))
        y1 = int(math.ceil(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                    xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, int(math.floor(xs[i])),
                          int(math.ceil(xs[i + 1])), color)

    def rounded_rect(self, x0, y0, x1, y1, r, color, rot=0.0, pivot=None):
        pts = []
        corners = [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                   (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]
        for cx, cy, a0 in corners:
            for k in range(9):
                a = math.radians(a0 + k * 11.25)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        if rot:
            px, py = pivot
            ca, sa = math.cos(rot), math.sin(rot)
            pts = [(px + (x - px) * ca - (y - py) * sa,
                    py + (x - px) * sa + (y - py) * ca) for x, y in pts]
        self.polygon(pts, color)

    def capsule(self, p1, p2, width, color):
        """Thick line segment: stamp circles along it."""
        x1, y1 = p1
        x2, y2 = p2
        dist = math.hypot(x2 - x1, y2 - y1)
        step = max(1.5, width / 5.0)
        n = max(1, int(dist / step))
        for i in range(n + 1):
            t = i / n
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2.0, color)

    def polyline(self, pts, width, color):
        for i in range(len(pts) - 1):
            self.capsule(pts[i], pts[i + 1], width, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        """Thick arc; angles in degrees, 0 = +x, positive clockwise (y down)."""
        steps = max(8, int(abs(a1 - a0) / 4))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.capsule(prev, p, width, color)
            prev = p


# ---------------------------------------------------------------- helpers
def bezier(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        x = (u ** 3 * p0[0] + 3 * u * u * t * p1[0]
             + 3 * u * t * t * p2[0] + t ** 3 * p3[0])
        y = (u ** 3 * p0[1] + 3 * u * u * t * p1[1]
             + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
        pts.append((x, y))
    return pts


def rotate_pts(pts, pivot, ang):
    px, py = pivot
    ca, sa = math.cos(ang), math.sin(ang)
    return [(px + (x - px) * ca - (y - py) * sa,
             py + (x - px) * sa + (y - py) * ca) for x, y in pts]


class Rng:
    """Deterministic LCG so every render is byte-identical."""
    def __init__(self, seed=20261214):
        self.s = seed

    def next(self):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return self.s / 0x7FFFFFFF

    def range(self, lo, hi):
        return lo + (hi - lo) * self.next()


# ---------------------------------------------------------------- scene
def draw(cv):
    rng = Rng()

    # background: warm cream, halo disc, floor shadow, flour specks
    cv.gradient_bg(CREAM_HI, CREAM_LO)
    cv.circle(512, 505, 392, HALO)
    cv.ellipse(512, 918, 330, 42, SHADOW)
    for _ in range(70):
        x = rng.range(40, 984)
        y = rng.range(40, 970)
        if math.hypot(x - 512, y - 505) < 400:
            continue
        cv.circle(x, y, rng.range(2.5, 5.5), (243, 222, 186))

    # ---- legs and shoes (behind loaf, feet peek out below it)
    for sx in (438, 586):
        cv.rounded_rect(sx - 34, 800, sx + 34, 892, 26, INK)
        cv.rounded_rect(sx - 25, 800, sx + 25, 892, 20, TEAL_DARK)
        cv.ellipse(sx, 900, 66, 30, INK)
        cv.ellipse(sx, 896, 57, 23, ORANGE)
        cv.ellipse(sx - 18, 888, 22, 8, (250, 176, 110))

    # ---- arms reaching out and down to cradle the loaf
    for side in (-1, 1):
        shoulder = (512 + side * 118, 575)
        elbow = (512 + side * 238, 655)
        wrist = (512 + side * 292, 760)
        path = (bezier(shoulder, (512 + side * 205, 600),
                       (512 + side * 252, 640), elbow, 16)
                + bezier(elbow, (512 + side * 272, 705),
                         (512 + side * 288, 735), wrist, 16)[1:])
        cv.polyline(path, 78, INK)
        cv.polyline(path, 60, TEAL)
        # elbow joint ring
        cv.circle(elbow[0], elbow[1], 33, TEAL_DARK)
        cv.circle(elbow[0], elbow[1], 33 - 9, TEAL)

    # ---- body
    cv.rounded_rect(372, 505, 652, 850, 74, INK)
    cv.rounded_rect(382, 515, 642, 840, 66, TEAL)
    # belly panel
    cv.rounded_rect(430, 545, 594, 700, 52, TEAL_DARK)
    cv.rounded_rect(439, 554, 585, 691, 45, (122, 196, 186))

    # ---- flour handprint on the chest (palm + splayed fingers + thumb)
    hx, hy = 508, 602
    fingers = [(-54, -44, 13), (-21, -60, 14), (14, -58, 14),
               (50, -40, 12), (-70, 4, 12)]   # dx, dy, radius (last=thumb)
    for dx, dy, r in fingers:
        cv.capsule((hx + dx * 0.5, hy - 14), (hx + dx, hy + dy), r * 1.35,
                   FLOUR)
    cv.ellipse(hx, hy, 40, 38, FLOUR)
    # a few flour flecks around the print
    for _ in range(16):
        a = rng.range(0, 6.283)
        d = rng.range(58, 92)
        cv.circle(hx + d * math.cos(a), hy - 20 + d * math.sin(a) * 0.8,
                  rng.range(2.5, 5), FLOUR)

    # ---- neck + head
    cv.rounded_rect(478, 478, 546, 540, 16, INK)
    cv.rounded_rect(486, 478, 538, 532, 12, TEAL_DARK)
    # ear knobs
    for side in (-1, 1):
        ex = 512 + side * 168
        cv.circle(ex, 382, 40, INK)
        cv.circle(ex, 382, 31, ORANGE)
        cv.circle(ex, 382, 14, ORANGE_DK)
    # head shell
    cv.rounded_rect(348, 248, 676, 508, 86, INK)
    cv.rounded_rect(358, 258, 666, 498, 78, TEAL)
    # face screen
    cv.rounded_rect(388, 292, 636, 468, 62, INK)
    cv.rounded_rect(397, 301, 627, 459, 55, TEAL_DEEP)

    # proud face: raised brows, happy closed-arc eyes, open smile, cheeks
    for side in (-1, 1):
        ex = 512 + side * 66
        cv.arc(ex, 352, 34, 205, 335, 13, (190, 235, 228))   # brow
        cv.arc(ex, 398, 36, 195, 345, 17, WHITE)             # ∩ eye
        cv.ellipse(512 + side * 104, 428, 26, 15, CHEEK)     # cheek
    # proud open grin: thick smile arc with a tongue peeking out
    cv.arc(512, 406, 36, 22, 158, 15, WHITE)
    cv.ellipse(512, 449, 19, 12, INK)
    cv.ellipse(512, 448, 15, 9, (240, 120, 110))
    # flour smudge on one cheek of the screen
    cv.ellipse(376, 448, 10, 16, FLOUR, rot=0.4)
    cv.circle(366, 418, 6, FLOUR)

    # ---- tilted chef hat (rotated -13 degrees about its band centre)
    pivot = (512, 274)
    ang = math.radians(-13)
    puffs = [(428, 210, 66), (512, 172, 82), (596, 210, 66),
             (470, 192, 70), (554, 192, 70)]
    puffs_r = []
    for cx, cy, r in puffs:
        (rx_, ry_), = rotate_pts([(cx, cy)], pivot, ang)
        puffs_r.append((rx_, ry_, r))
    for cx, cy, r in puffs_r:
        cv.circle(cx, cy, r + 9, INK)
    for cx, cy, r in puffs_r:
        cv.circle(cx, cy, r, WHITE)
        cv.ellipse(cx + r * 0.22, cy + r * 0.30, r * 0.52, r * 0.34,
                   WHITE, rot=ang)
    # hat band
    cv.rounded_rect(398, 234, 626, 300, 30, INK, rot=ang, pivot=pivot)
    cv.rounded_rect(407, 243, 617, 291, 24, WHITE, rot=ang, pivot=pivot)
    band_line = rotate_pts([(418, 280), (606, 280)], pivot, ang)
    cv.capsule(band_line[0], band_line[1], 7, (222, 228, 230))

    # ---- steam curls rising from both ends of the loaf
    for side in (-1, 1):
        base_x = 512 + side * 252
        pts = []
        for i in range(41):
            t = i / 40.0
            y = 676 - t * 224
            x = base_x + side * (math.sin(t * 5.2) * 30 * (0.35 + t)
                                 + t * 26)
            pts.append((x, y))
        cv.polyline(pts, 30, STEAM_EDGE)
        cv.polyline(pts, 20, STEAM)

    # ---- the oversized drooping sourdough (wider than the robot)
    top = bezier((176, 764), (238, 652), (380, 630), (512, 638), 36)
    top += bezier((512, 638), (644, 630), (786, 652), (848, 764), 36)[1:]
    right = bezier((848, 764), (864, 822), (838, 858), (768, 860), 20)
    bottom = bezier((768, 860), (652, 902), (372, 902), (256, 860), 36)
    left = bezier((256, 860), (186, 858), (160, 822), (176, 764), 20)
    loaf = top + right[1:] + bottom[1:] + left[1:]
    # outline: same blob scaled about its centroid
    cx0, cy0 = 512, 758
    outline = [(cx0 + (x - cx0) * 1.022, cy0 + (y - cy0) * 1.055)
               for x, y in loaf]
    cv.polygon(outline, (122, 64, 24))
    cv.polygon(loaf, CRUST)
    # baked shading: darker lower band, golden top dome
    lower = [(cx0 + (x - cx0) * 0.985, cy0 + (y - cy0) * 0.97 + 26)
             for x, y in loaf]
    cv.polygon(lower, CRUST_DK)
    cv.polygon(loaf, CRUST)  # restore, then lay the dome highlight inside
    dome = bezier((252, 736), (320, 656), (430, 644), (512, 650), 30)
    dome += bezier((512, 650), (594, 644), (704, 656), (772, 736), 30)[1:]
    dome += bezier((772, 736), (640, 700), (384, 700), (252, 736), 30)[1:]
    cv.polygon(dome, CRUST_HI)
    # sag crease where the loaf droops over the arms
    for side in (-1, 1):
        crease = bezier((512 + side * 300, 726), (512 + side * 322, 780),
                        (512 + side * 306, 824), (512 + side * 262, 844), 24)
        cv.polyline(crease, 10, CRUST_DK)
    # scored slashes: pale diagonal capsules with a dark lip
    for sx, sy in ((356, 706), (512, 690), (668, 706)):
        cv.capsule((sx - 37, sy + 22), (sx + 37, sy - 14), 37, CRUST_DK)
        cv.capsule((sx - 37, sy + 17), (sx + 37, sy - 19), 30, SCORE)
    # flour dusting on the crust
    for _ in range(55):
        x = rng.range(220, 804)
        y = rng.range(652, 852)
        # keep specks roughly inside the loaf blob
        if ((x - 512) / 330.0) ** 2 + ((y - 758) / 112.0) ** 2 > 0.92:
            continue
        cv.circle(x, y, rng.range(2.0, 4.6), (252, 238, 214))

    # ---- hands gripping the loaf edges, fingers over the crust
    for side in (-1, 1):
        hx2, hy2 = 512 + side * 300, 772
        cv.circle(hx2, hy2, 47, INK)
        cv.circle(hx2, hy2, 38, TEAL)
        for k in range(3):
            fx = hx2 - side * (6 + k * 4)
            fy = hy2 - 34 + k * 30
            cv.capsule((fx, fy), (fx - side * 44, fy + 6), 25, INK)
            cv.capsule((fx, fy), (fx - side * 44, fy + 6), 17, TEAL)
        cv.circle(hx2 + side * 10, hy2 - 12, 12, TEAL_PALE)

    # a few flour puffs drifting at the base
    for px, py, pr in ((196, 902, 20), (238, 918, 14), (828, 902, 20),
                       (786, 918, 14)):
        cv.circle(px, py, pr, FLOUR)
        cv.circle(px + pr, py + 4, pr * 0.7, FLOUR)


# ---------------------------------------------------------------- output
def downsample(buf):
    """Box-downsample the SS x SS framebuffer to SIZE x SIZE RGB rows."""
    rows = []
    stride = W * 3
    for y in range(SIZE):
        r0 = (y * SS) * stride
        r1 = r0 + stride
        row = bytearray(SIZE * 3)
        for x in range(SIZE):
            i = x * SS * 3
            o = x * 3
            row[o] = (buf[r0 + i] + buf[r0 + i + 3]
                      + buf[r1 + i] + buf[r1 + i + 3] + 2) >> 2
            row[o + 1] = (buf[r0 + i + 1] + buf[r0 + i + 4]
                          + buf[r1 + i + 1] + buf[r1 + i + 4] + 2) >> 2
            row[o + 2] = (buf[r0 + i + 2] + buf[r0 + i + 5]
                          + buf[r1 + i + 2] + buf[r1 + i + 5] + 2) >> 2
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2,
                                        0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "out"
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas()
    draw(cv)
    rows = downsample(cv.buf)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, rows)
    print(f"wrote {path} ({SIZE}x{SIZE}, {size} bytes)")


if __name__ == "__main__":
    main()
