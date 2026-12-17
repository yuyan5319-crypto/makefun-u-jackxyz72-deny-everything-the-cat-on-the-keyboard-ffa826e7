#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One-frame gag, drawn from scratch with a tiny supersampling rasterizer
(standard library only, so it runs anywhere): a huge orange tabby caught
sitting on a keyboard, one paw still planted on the keys, the other raised
in denial, gibberish glowing on the monitor behind it -- already SENT.
Writes a 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).
"""
import math
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

W = H = 1024
SS = 2                      # supersample factor, box-downsampled at the end
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

# ---------------------------------------------------------------- palette
INK    = (43, 30, 32)       # warm near-black outline
WALL   = (38, 105, 112)     # deep teal room
WALL2  = (30, 88, 96)
DESK   = (122, 74, 43)
DESK2  = (102, 60, 34)
FRAME  = (32, 38, 52)       # monitor / keyboard shell
SCREEN = (190, 242, 255)    # glowing screen
SCRINK = (24, 70, 110)      # typed gibberish
RED    = (214, 48, 49)
CAT    = (245, 155, 60)     # orange tabby
CATD   = (217, 111, 30)     # stripes / shading
CREAM  = (255, 241, 214)
PINK   = (244, 130, 150)
KEY    = (232, 238, 247)
KEY2   = (178, 193, 214)
YEL    = (255, 205, 66)
WHITE  = (255, 255, 255)
SWEAT  = (110, 200, 245)


def _span(y, x0, x1, col):
    """Fill one supersampled scanline span."""
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, x0 * SS, x1 * SS, col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, (cx - dx) * SS, (cx + dx) * SS, col)


def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        xs = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            if (ay <= y < by) or (by <= y < ay):
                xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i] * SS, xs[i + 1] * SS, col)


def line(x0, y0, x1, y1, width, col):
    """Thick round-capped line: stamp discs along the segment."""
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist * SS / 2))
    r = width / 2
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, col)


def polyline(pts, width, col):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], width, col)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, col)


def outlined_ellipse(cx, cy, rx, ry, col, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, col)


# ---------------------------------------------------------------- 5x7 font
FONT = {
    'A': "01110 10001 10001 11111 10001 10001 10001",
    'B': "11110 10001 10001 11110 10001 10001 11110",
    'C': "01110 10001 10000 10000 10000 10001 01110",
    'D': "11100 10010 10001 10001 10001 10010 11100",
    'E': "11111 10000 10000 11110 10000 10000 11111",
    'F': "11111 10000 10000 11110 10000 10000 10000",
    'G': "01110 10001 10000 10111 10001 10001 01111",
    'H': "10001 10001 10001 11111 10001 10001 10001",
    'I': "01110 00100 00100 00100 00100 00100 01110",
    'J': "00111 00010 00010 00010 00010 10010 01100",
    'K': "10001 10010 10100 11000 10100 10010 10001",
    'L': "10000 10000 10000 10000 10000 10000 11111",
    'M': "10001 11011 10101 10101 10001 10001 10001",
    'N': "10001 11001 10101 10011 10001 10001 10001",
    'O': "01110 10001 10001 10001 10001 10001 01110",
    'P': "11110 10001 10001 11110 10000 10000 10000",
    'Q': "01110 10001 10001 10001 10101 10010 01101",
    'R': "11110 10001 10001 11110 10100 10010 10001",
    'S': "01111 10000 10000 01110 00001 00001 11110",
    'T': "11111 00100 00100 00100 00100 00100 00100",
    'U': "10001 10001 10001 10001 10001 10001 01110",
    'V': "10001 10001 10001 10001 10001 01010 00100",
    'W': "10001 10001 10001 10101 10101 10101 01010",
    'X': "10001 01010 00100 00100 00100 01010 10001",
    'Y': "10001 10001 01010 00100 00100 00100 00100",
    'Z': "11111 00001 00010 00100 01000 10000 11111",
    '0': "01110 10001 10011 10101 11001 10001 01110",
    '1': "00100 01100 00100 00100 00100 00100 01110",
    '2': "01110 10001 00001 00110 01000 10000 11111",
    '3': "11111 00010 00100 00010 00001 10001 01110",
    '4': "00010 00110 01010 10010 11111 00010 00010",
    '5': "11111 10000 11110 00001 00001 10001 01110",
    '6': "00110 01000 10000 11110 10001 10001 01110",
    '7': "11111 00001 00010 00100 01000 01000 01000",
    '8': "01110 10001 10001 01110 10001 10001 01110",
    '9': "01110 10001 10001 01111 00001 00010 01100",
    '!': "00100 00100 00100 00100 00100 00000 00100",
    "'": "00100 00100 01000 00000 00000 00000 00000",
    ';': "00000 00100 00100 00000 00100 00100 01000",
    ':': "00000 00100 00100 00000 00100 00100 00000",
    '.': "00000 00000 00000 00000 00000 00000 00100",
    ',': "00000 00000 00000 00000 00100 00100 01000",
    '-': "00000 00000 00000 01110 00000 00000 00000",
    '?': "01110 10001 00001 00110 00100 00000 00100",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
}


ADVANCE = {"'": 3, '!': 4, ';': 4, ':': 4, '.': 4, ',': 4, ' ': 4}


def text(x, y, s, scale, col):
    """Blocky display text; (x, y) is the top-left, scale = px per font cell.
    Narrow punctuation gets a narrow advance so WASN'T doesn't gape."""
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == '1':
                    rect(cx + col_i * scale, y + row_i * scale,
                         cx + (col_i + 1) * scale - 1,
                         y + (row_i + 1) * scale - 1, col)
        cx += ADVANCE.get(ch, 6) * scale
    return cx - x - scale          # drawn width


def text_w(s, scale):
    return sum(ADVANCE.get(c, 6) for c in s.upper()) * scale - scale


# ---------------------------------------------------------------- scene
def draw():
    # room: wall + desk
    rect(0, 0, W, H, WALL)
    rect(0, 0, W, 120, WALL2)
    rect(0, 856, W, H, DESK)
    rect(0, 856, W, 872, DESK2)

    # ---- monitor, glowing with the crime -------------------------------
    rrect(38, 62, 812, 592, 26, INK)
    rrect(48, 72, 802, 582, 20, FRAME)
    rect(76, 100, 774, 520, SCREEN)
    rect(76, 100, 774, 146, (150, 220, 245))          # title bar
    for i, c in enumerate((RED, YEL, (90, 200, 120))):
        ellipse(104 + i * 40, 123, 11, 11, c)
    text(240, 108, "MAIL - NEW MESSAGE", 4, SCRINK)
    lines = ["DEAR BOSS,", "ASDFGHJKL;;;;", "QWERTYUIOP!!!!", "ZXCVBNM12345"]
    for i, ln in enumerate(lines):
        text(100, 162 + i * 58, ln, 6, SCRINK)
    # the twist: it already sent -- stamp low-left where the head can't hide it
    rrect(34, 452, 262, 536, 14, WHITE)
    rrect(42, 460, 254, 528, 10, RED)
    text(64, 478, "SENT!", 6, WHITE)
    rect(360, 548, 490, 592, FRAME)                    # stand neck
    rrect(300, 584, 550, 606, 10, FRAME)

    # ---- keyboard (cat sits on it) --------------------------------------
    poly([(26, 1024), (998, 1024), (912, 786), (112, 786)], INK)
    poly([(40, 1014), (984, 1014), (904, 796), (120, 796)], FRAME)
    rows = [(814, 58), (876, 64), (944, 72)]           # (top y, key height)
    accents = {(0, 0): RED, (0, 11): YEL, (1, 11): RED, (2, 0): YEL}

    def key_row(r_i):
        ky, kh = rows[r_i]
        inset = 128 - r_i * 30
        n = 12
        kw = (W - 2 * inset) / n
        for k in range(n):
            kx = inset + k * kw
            col = accents.get((r_i, k), KEY if (k + r_i) % 2 else KEY2)
            rrect(kx + 4, ky, kx + kw - 4, ky + kh - 8, 8, col)

    for r_i in range(3):
        key_row(r_i)

    # ---- tail curled along the desk, tip flicking up at the right -------
    tail = [(660, 962), (800, 972), (896, 940), (932, 866), (918, 800)]
    polyline(tail, 58, INK)
    polyline(tail, 44, CAT)
    for a, b in (((828, 950), (844, 986)), ((912, 896), (946, 906))):
        line(a[0], a[1], b[0], b[1], 14, CATD)         # tail stripes
    ellipse(918, 800, 24, 24, CREAM)                   # cream tail tip

    # ---- body sitting squarely on the keys ------------------------------
    outlined_ellipse(500, 822, 272, 196, CAT, 8)
    ellipse(500, 872, 168, 128, CREAM)                 # belly
    for sx in (300, 700):                              # flank stripes
        polyline([(sx, 740), (sx + (26 if sx < 500 else -26), 820)], 20, CATD)
    key_row(2)   # front row again, in front of the belly: keyboard reads
                 # at thumbnail size, cat plainly planted on top of it

    # ---- ears ------------------------------------------------------------
    for ex, flip in ((318, 1), (682, -1)):
        poly([(ex - 92 * flip, 420), (ex + 30 * flip, 196), (ex + 118 * flip, 392)], INK)
        poly([(ex - 74 * flip, 408), (ex + 28 * flip, 226), (ex + 98 * flip, 384)], CAT)
        poly([(ex - 40 * flip, 392), (ex + 28 * flip, 272), (ex + 70 * flip, 372)], PINK)

    # ---- head: the innocent denying face --------------------------------
    outlined_ellipse(500, 512, 262, 238, CAT, 8)
    for i, sx in enumerate((428, 500, 572)):           # forehead stripes
        polyline([(sx, 292), (sx, 352)], 22, CATD)
    ellipse(500, 640, 150, 96, CREAM)                  # muzzle
    ellipse(338, 612, 44, 26, PINK)                    # blush
    ellipse(662, 612, 44, 26, PINK)

    # huge eyes, pupils slid sideways toward the viewer: "who, me?"
    for ex in (402, 598):
        outlined_ellipse(ex, 500, 66, 84, WHITE, 6)
        ellipse(ex - 24, 472, 30, 40, INK)             # pupil, up-and-away
        ellipse(ex - 34, 452, 11, 14, WHITE)           # highlight
        ellipse(ex - 12, 492, 5, 7, WHITE)
    # raised innocent brows
    polyline([(336, 396), (402, 372), (468, 392)], 15, INK)
    polyline([(532, 392), (598, 372), (664, 396)], 15, INK)

    poly([(472, 596), (528, 596), (500, 626)], PINK)   # nose
    outlined_ellipse(500, 662, 20, 25, (120, 45, 45), 5)   # tiny "o" mouth
    for sgn in (-1, 1):                                # whiskers
        for dy, tilt in ((-26, -14), (0, 0), (26, 14)):
            line(500 + sgn * 128, 624 + dy, 500 + sgn * 300, 624 + dy + tilt,
                 6, WHITE)

    # sweat drop of the caught
    poly([(788, 300), (752, 378), (824, 378)], SWEAT)
    ellipse(788, 382, 37, 34, SWEAT)
    ellipse(776, 372, 10, 14, WHITE)

    # ---- raised paw: the universal "wasn't me" ---------------------------
    polyline([(712, 772), (782, 716), (822, 646)], 96, INK)
    polyline([(712, 772), (782, 716), (822, 646)], 80, CAT)
    outlined_ellipse(836, 588, 66, 76, CAT, 7)         # palm up, facing viewer
    for tx in (792, 836, 880):                         # toe beans
        ellipse(tx, 540, 17, 22, PINK)
    ellipse(836, 600, 30, 26, PINK)                    # main pad
    for a in (-0.7, -0.25, 0.25, 0.7):                 # denial motion ticks
        line(836 + 104 * math.sin(a), 588 - 104 * math.cos(a),
             836 + 140 * math.sin(a), 588 - 140 * math.cos(a), 11, YEL)

    # ---- planted paw, still on the keys ----------------------------------
    polyline([(338, 812), (300, 872), (286, 922)], 100, INK)
    polyline([(338, 812), (300, 872), (286, 922)], 84, CAT)
    outlined_ellipse(282, 940, 78, 52, CAT, 7)         # paw squashing keys
    for tx in (238, 282, 326):
        line(tx, 912, tx, 946, 7, CATD)                # toe separations
    for dx, dy in ((-96, -70), (0, -96), (96, -70)):   # impact burst
        line(282 + dx * 0.55, 930 + dy * 0.55, 282 + dx, 930 + dy, 11, YEL)
    # two keycaps popped clean off
    for kx, ky, ch in ((150, 742, 'A'), (196, 690, ';')):
        rrect(kx, ky, kx + 56, ky + 56, 10, INK)
        rrect(kx + 5, ky + 5, kx + 51, ky + 51, 8, KEY)
        text(kx + 16, ky + 12, ch, 5, SCRINK)

    # ---- speech bubble: the denial ---------------------------------------
    poly([(640, 150), (716, 150), (668, 232)], INK)
    poly([(648, 142), (706, 142), (668, 214)], WHITE)
    rrect(548, 26, 996, 158, 34, INK)
    rrect(556, 34, 988, 150, 28, WHITE)
    msg = "WASN'T ME!"
    text(772 - text_w(msg, 7) // 2, 62, msg, 7, INK)


# ---------------------------------------------------------------- PNG out
def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)                                  # filter: none
        top = (2 * y) * SW * 3
        bot = (2 * y + 1) * SW * 3
        for x in range(W):
            i = top + 2 * x * 3
            j = bot + 2 * x * 3
            raw += bytes(((buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) // 4,
                          (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) // 4,
                          (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) // 4))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw()
    out = os.path.join(out_dir, "entry.png")
    size = write_png(out)
    # gate self-check: 1024x1024 PNG, at most 1 MiB, readable back
    with open(out, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    w, h = struct.unpack(">II", head[16:24])
    assert (w, h) == (1024, 1024), (w, h)
    assert 0 < size <= 1_048_576, size
    print(f"wrote {out}: {w}x{h}, {size} bytes")


if __name__ == "__main__":
    main()
