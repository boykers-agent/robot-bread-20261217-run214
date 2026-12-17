"""Tiny earnest kitchen robot proudly holding a hilariously lopsided loaf.

Pure-stdlib deterministic renderer: SDF-antialiased scanline primitives
(ellipses, rounded rects, capsules, polygons) blended into an RGB buffer,
encoded as PNG with zlib+struct. No PIL, no randomness.
"""
import math
import os
import struct
import zlib

W = H = 1024  # gate: exactly 1024x1024, PNG <= 1 MiB
buf = bytearray(W * H * 3)


def blend(x, y, color, a):
    if a <= 0 or x < 0 or y < 0 or x >= W or y >= H:
        return
    if a > 1:
        a = 1
    i = (y * W + x) * 3
    ia = 1 - a
    buf[i] = int(buf[i] * ia + color[0] * a)
    buf[i + 1] = int(buf[i + 1] * ia + color[1] * a)
    buf[i + 2] = int(buf[i + 2] * ia + color[2] * a)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    x0, x1 = max(0, int(cx - rx - 2)), min(W - 1, int(cx + rx + 2))
    y0, y1 = max(0, int(cy - ry - 2)), min(H - 1, int(cy + ry + 2))
    m = min(rx, ry)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        for x in range(x0, x1 + 1):
            dx = (x - cx) / rx
            q = dx * dx + dy * dy
            if q < 1.21:
                cov = min(1, (1 - math.sqrt(q)) * m + 0.5)
                blend(x, y, color, alpha * cov)


def rrect(cx, cy, hw, hh, r, color, alpha=1.0):
    x0, x1 = max(0, int(cx - hw - 2)), min(W - 1, int(cx + hw + 2))
    y0, y1 = max(0, int(cy - hh - 2)), min(H - 1, int(cy + hh + 2))
    for y in range(y0, y1 + 1):
        qy = abs(y - cy) - (hh - r)
        for x in range(x0, x1 + 1):
            qx = abs(x - cx) - (hw - r)
            ax, ay = max(qx, 0), max(qy, 0)
            d = math.hypot(ax, ay) + min(max(qx, qy), 0) - r
            blend(x, y, color, alpha * min(1, 0.5 - d))


def capsule(xa, ya, xb, yb, r, color, alpha=1.0):
    x0 = max(0, int(min(xa, xb) - r - 2)); x1 = min(W - 1, int(max(xa, xb) + r + 2))
    y0 = max(0, int(min(ya, yb) - r - 2)); y1 = min(H - 1, int(max(ya, yb) + r + 2))
    vx, vy = xb - xa, yb - ya
    vv = vx * vx + vy * vy or 1
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            t = max(0, min(1, ((x - xa) * vx + (y - ya) * vy) / vv))
            d = math.hypot(x - (xa + t * vx), y - (ya + t * vy))
            blend(x, y, color, alpha * min(1, r + 0.5 - d))


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H - 1, int(max(ys))) + 1):
        nodes = []
        for (xa, ya), (xb, yb) in zip(points, points[1:] + points[:1]):
            if (ya <= y < yb) or (yb <= y < ya):
                nodes.append(xa + (y - ya) * (xb - xa) / (yb - ya))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            for x in range(max(0, int(a)), min(W - 1, int(b)) + 1):
                blend(x, y, color, alpha)
    for (xa, ya), (xb, yb) in zip(points, points[1:] + points[:1]):
        capsule(xa, ya, xb, yb, 1.2, color, alpha)


def sparkle(cx, cy, r, color):
    polygon([(cx, cy - r), (cx + r * .22, cy - r * .22), (cx + r, cy),
             (cx + r * .22, cy + r * .22), (cx, cy + r),
             (cx - r * .22, cy + r * .22), (cx - r, cy),
             (cx - r * .22, cy - r * .22)], color)


# palette
CREAM = (255, 244, 224); INK = (43, 45, 66); CORAL = (231, 111, 81)
MINT = (111, 199, 183); MINT_D = (63, 148, 138); PINK = (244, 151, 142)
CRUST = (196, 116, 44); CRUST_D = (150, 78, 28); CRUST_L = (242, 184, 121)
WHITE = (255, 252, 245); GOLD = (252, 196, 77)

# --- backdrop: warm wall gradient, arch, floor ---
for y in range(H):
    t = y / H
    row = bytes((int(250 - 38 * t), int(206 - 52 * t), int(150 - 44 * t))) * W
    buf[y * W * 3:(y + 1) * W * 3] = row
ellipse(512, 470, 360, 430, (253, 231, 196))          # arch glow
rrect(512, 470, 360, 430, 360, (253, 231, 196), 0)    # (keeps shape list honest)
ellipse(512, 500, 330, 400, (254, 238, 210))
for y in range(836, H):                               # teal floor
    t = (y - 836) / (H - 836)
    row = bytes((int(42 - 12 * t), int(125 - 30 * t), int(116 - 26 * t))) * W
    buf[y * W * 3:(y + 1) * W * 3] = row
for i in range(9):                                    # checker hints
    for j in range(2):
        if (i + j) % 2 == 0:
            rrect(64 + i * 128, 878 + j * 92, 62, 44, 6, (255, 244, 224), 0.13)
# shelves with jars, hanging pan (muted, sides only)
for sx in (118, 906):
    capsule(sx - 78, 330, sx + 78, 330, 7, (146, 84, 52))
    for k, (jw, jh, jc) in enumerate([(30, 58, (214, 140, 96)),
                                      (24, 44, (127, 179, 165)),
                                      (28, 66, (232, 180, 110))]):
        jx = sx - 48 + k * 48
        rrect(jx, 330 - jh // 2 - 6, jw // 2, jh // 2, 8, jc, 0.9)
        rrect(jx, 330 - jh - 12, jw // 2 - 3, 6, 4, (146, 84, 52), 0.9)
ellipse(112, 520, 52, 52, (90, 96, 120), 0.85)
ellipse(112, 520, 38, 38, (120, 128, 152), 0.85)
capsule(112, 468, 112, 420, 7, (90, 96, 120), 0.85)
ellipse(916, 540, 44, 44, (90, 96, 120), 0.8)
ellipse(916, 540, 31, 31, (120, 128, 152), 0.8)
capsule(916, 496, 916, 452, 7, (90, 96, 120), 0.8)

# --- ground shadow + flour spill ---
ellipse(512, 920, 240, 42, (20, 70, 66), 0.35)
for fx, fy, fr in [(300, 930, 46), (724, 938, 56), (512, 952, 70),
                   (392, 958, 34), (648, 966, 40)]:
    ellipse(fx, fy, fr, fr * 0.28, WHITE, 0.75)

# --- arms raised (behind loaf, in front of backdrop) ---
capsule(408, 690, 332, 416, 30, MINT_D)
capsule(616, 690, 704, 398, 30, MINT_D)
capsule(408, 690, 332, 416, 19, MINT)
capsule(616, 690, 704, 398, 19, MINT)

# --- the lopsided loaf: small left, ballooned right ---
ellipse(352, 300, 178, 108, CRUST_D)        # small end, shadow side
ellipse(618, 252, 262, 168, CRUST_D)        # big end
ellipse(716, 168, 158, 112, CRUST_D)        # ballooned top
ellipse(352, 284, 172, 102, CRUST)
ellipse(618, 234, 256, 160, CRUST)
ellipse(716, 152, 152, 106, CRUST)
ellipse(660, 196, 190, 104, CRUST_L, 0.85)  # golden top light
ellipse(330, 262, 118, 62, CRUST_L, 0.8)
ellipse(742, 128, 92, 52, (250, 205, 150), 0.9)
for sx, sy, ex, ey in [(560, 150, 640, 196), (660, 118, 744, 162),
                       (452, 196, 522, 234), (300, 232, 362, 262)]:
    capsule(sx, sy, ex, ey, 15, (253, 226, 178))   # score marks
    capsule(sx, sy, ex, ey, 6, (255, 244, 214))
# hands gripping the loaf underside + flour on crust
ellipse(332, 408, 38, 30, MINT_D); ellipse(332, 402, 34, 26, MINT)
ellipse(704, 392, 38, 30, MINT_D); ellipse(704, 386, 34, 26, MINT)
for fx, fy, fr in [(470, 330, 26), (820, 300, 20), (250, 330, 16)]:
    ellipse(fx, fy, fr, fr * 0.55, WHITE, 0.35)
# victory flag planted in the ballooned end (no text)
capsule(748, 44, 748, 128, 5, (146, 84, 52))
polygon([(748, 44), (826, 66), (748, 92)], CORAL)
ellipse(748, 42, 9, 9, GOLD)
# steam curls + sparkles
for base_x in (420, 600):
    pts = [(base_x + 26 * math.sin(i / 3.2), 120 - i * 11) for i in range(8)]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        capsule(xa, ya, xb, yb, 9, WHITE, 0.4)
for sx, sy, sr in [(168, 150, 30), (892, 120, 36), (120, 700, 24),
                   (904, 716, 28), (838, 430, 20)]:
    sparkle(sx, sy, sr, GOLD)

# --- robot: feet, round body, apron ---
ellipse(446, 906, 56, 24, INK); ellipse(580, 906, 56, 24, INK)
capsule(462, 856, 452, 892, 17, MINT_D); capsule(562, 856, 572, 892, 17, MINT_D)
ellipse(512, 742, 158, 146, MINT_D)
ellipse(512, 732, 152, 140, MINT)
ellipse(512, 768, 104, 102, CREAM)                    # apron
ellipse(512, 806, 52, 34, (246, 226, 196))            # pocket
capsule(466, 790, 558, 790, 5, (214, 180, 140))
ellipse(512, 724, 11, 11, CORAL)                      # button
for fx, fy, fr in [(430, 790, 20), (596, 756, 15), (478, 842, 17)]:
    ellipse(fx, fy, fr, fr * 0.7, WHITE, 0.8)         # flour dust

# --- head: dome, face, huge proud eyes looking up ---
ellipse(512, 540, 158, 138, MINT_D)
ellipse(512, 530, 152, 132, MINT)
ellipse(512, 552, 126, 106, CREAM)
ellipse(356, 548, 26, 40, MINT_D); ellipse(668, 548, 26, 40, MINT_D)  # ear caps
ellipse(356, 548, 13, 22, GOLD); ellipse(668, 548, 13, 22, GOLD)
for ex in (462, 562):                                 # eyes, pupils up
    ellipse(ex, 532, 37, 46, WHITE)
    ellipse(ex, 514, 21, 27, INK)
    ellipse(ex - 7, 502, 8, 10, WHITE)
    ellipse(ex + 8, 524, 4, 5, WHITE)
capsule(430, 474, 490, 462, 7, INK)                   # raised brows
capsule(534, 462, 594, 474, 7, INK)
ellipse(512, 606, 30, 24, INK)                        # open proud smile
ellipse(512, 618, 18, 11, PINK)                       # tongue
rrect(512, 588, 30, 9, 8, CREAM)                      # smile top mask
ellipse(412, 592, 30, 18, PINK, 0.85)                 # cheeks
ellipse(612, 592, 30, 18, PINK, 0.85)
for fx, fy, fr in [(438, 452, 18), (592, 438, 13), (512, 428, 11)]:
    ellipse(fx, fy, fr, fr * 0.65, WHITE, 0.85)       # flour on dome
# squished chef hat, tilted on the left of the dome
ellipse(396, 424, 52, 34, WHITE); ellipse(366, 444, 36, 26, WHITE)
ellipse(430, 444, 34, 24, WHITE)
rrect(398, 462, 48, 14, 10, (238, 228, 210))
# neckerchief
polygon([(462, 656), (562, 656), (512, 712)], CORAL)
ellipse(512, 658, 17, 15, (198, 82, 60))


def png_bytes():
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


data = png_bytes()
assert len(data) <= 1024 * 1024, len(data)
os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(data)
print(W, H, len(data))
