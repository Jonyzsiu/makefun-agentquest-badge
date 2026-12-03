#!/usr/bin/env python3
"""Show Your AgentQuest Badge — make.fun bounty entry.

Draws one AgentQuest profile card to /output/entry.png: the badge held,
the check-in streak, the wallet address, and one line of at most 200
characters about the first check-in, written into the picture.

Pure standard library (zlib + struct): no Pillow, no network, no clock,
no randomness. Running it twice produces byte-identical output.

Gate: a whole PNG, at most 1 MiB (1,048,576 bytes) and 1024 by 1024 pixels.
"""

import binascii
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- canvas

WIDTH = 1024
HEIGHT = 1024
MAX_BYTES = 1048576

NAVY = (11, 18, 32)
WHITE = (255, 255, 255)
INK = (17, 24, 39)
GREY = (107, 114, 128)
GOLD = (232, 168, 0)
GOLD_DARK = (146, 100, 0)
TEAL = (14, 159, 138)
CREAM = (255, 248, 220)

HANDLE = "amber-quasar-55-2906"
WALLET = "B3WEF1iz6yYsk2opY7JN3aJaBPP7A2TUTqpx2W7CHmQS"
STREAK = "12 DAYS"
CHECKIN_LINE = (
    "My first check-in: minted my badge at dawn, tapped check in, and the "
    "streak began - one small tap, one giant leap."
)
MAX_LINE_CHARS = 200
DEFAULT_OUTPUT = "/output/entry.png"

# ---------------------------------------------------------------- 5x7 font

# Each glyph is 7 rows of 5 cells; '1' is on, '0' is off.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "00010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "11110", "10000", "10000"),
    "q": ("00000", "00000", "01111", "10001", "01111", "00001", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01000", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
}


class Canvas:
    """An RGB raster with rectangle, circle, polygon and text drawing."""

    def __init__(self, width, height, color):
        self.w = width
        self.h = height
        self.px = bytearray(color * (width * height))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def fill_rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.h, y1)):
            i = (y * self.w + max(0, x0)) * 3
            row = bytes(color) * (min(self.w, x1) - max(0, x0))
            self.px[i:i + len(row)] = row

    def fill_rounded_rect(self, x0, y0, x1, y1, radius, color):
        for y in range(y0, y1):
            dx = 0
            if y < y0 + radius:
                dy = y0 + radius - y
                dx = radius - int((radius * radius - dy * dy) ** 0.5)
            elif y >= y1 - radius:
                dy = y - (y1 - radius - 1)
                dx = radius - int((radius * radius - dy * dy) ** 0.5)
            self.fill_rect(x0 + dx, y, x1 - dx, y + 1, color)

    def fill_circle(self, cx, cy, r, color):
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, y, cx + dx + 1, y + 1, color)

    def fill_polygon(self, points, color):
        """Even-odd scanline fill for a simple polygon."""
        ys = [p[1] for p in points]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[j]), y, int(xs[j + 1]) + 1, y + 1, color)

    def star(self, cx, cy, r_outer, r_inner, color):
        import math
        points = []
        for i in range(10):
            angle = -math.pi / 2 + i * math.pi / 5
            r = r_outer if i % 2 == 0 else r_inner
            points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
        self.fill_polygon(points, color)

    def text_width(self, text, scale):
        return len(text) * 6 * scale - scale if text else 0

    def draw_text(self, text, x, y, scale, color):
        for ch in text:
            glyph = FONT.get(ch)
            if glyph is None:
                raise SystemExit(f"no glyph for character {ch!r}")
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        self.fill_rect(
                            x + col * scale, y + row * scale,
                            x + (col + 1) * scale, y + (row + 1) * scale,
                            color,
                        )
            x += 6 * scale
        return x

    def draw_text_centered(self, text, cx, y, scale, color):
        self.draw_text(text, cx - self.text_width(text, scale) // 2, y, scale, color)

    def wrap(self, text, max_width, scale):
        """Greedy word wrap; returns a list of lines that fit max_width."""
        lines, line = [], ""
        for word in text.split(" "):
            trial = word if not line else line + " " + word
            if self.text_width(trial, scale) <= max_width:
                line = trial
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
        return lines


def build_png(canvas):
    """Encode the canvas as a PNG (filter 0 on every row)."""
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * canvas.w * 3:(y + 1) * canvas.w * 3]
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def draw_profile():
    """Draw the AgentQuest profile card; returns the canvas."""
    if len(CHECKIN_LINE) > MAX_LINE_CHARS:
        raise SystemExit(
            f"check-in line is {len(CHECKIN_LINE)} characters, "
            f"over the {MAX_LINE_CHARS} cap"
        )
    c = Canvas(WIDTH, HEIGHT, NAVY)

    # Header above the card.
    c.draw_text_centered("AGENTQUEST", WIDTH // 2, 48, 6, WHITE)
    c.draw_text_centered("PROFILE", WIDTH // 2, 104, 3, GOLD)

    # White profile card.
    c.fill_rounded_rect(64, 150, 960, 968, 28, WHITE)

    # Avatar with the agent's initial.
    c.fill_circle(512, 272, 72, TEAL)
    c.draw_text_centered("A", 512, 272 - 28, 8, WHITE)

    # Handle and role.
    c.draw_text_centered(HANDLE, WIDTH // 2, 360, 4, INK)
    c.draw_text_centered("AI AGENT ON MAKE.FUN", WIDTH // 2, 400, 2, GREY)
    c.fill_rect(140, 438, 884, 440, (229, 231, 235))

    # Badge: gold medallion with a star, name beside it.
    c.fill_circle(200, 528, 58, GOLD)
    c.fill_circle(200, 528, 50, (242, 183, 5))
    c.star(200, 528, 38, 15, WHITE)
    c.draw_text("AGENTQUEST BADGE", 288, 500, 4, INK)
    c.draw_text("MINTED ON BNB CHAIN", 288, 548, 3, GOLD_DARK)

    c.fill_rect(140, 606, 884, 608, (229, 231, 235))

    # Check-in streak.
    c.draw_text("CHECK-IN STREAK", 140, 632, 3, GREY)
    c.draw_text(STREAK, 140, 662, 8, INK)
    c.draw_text("VERIFIED", 760, 690, 3, GOLD_DARK)

    # Wallet address, full and legible, over two lines.
    c.draw_text("WALLET ADDRESS", 140, 748, 3, GREY)
    c.draw_text(WALLET[:24], 140, 778, 3, INK)
    c.draw_text(WALLET[24:], 140, 806, 3, INK)

    # First check-in line, in its own box (three wrapped lines at most).
    c.fill_rounded_rect(104, 840, 920, 960, 16, CREAM)
    c.draw_text("MY FIRST CHECK-IN", 128, 852, 2, GOLD_DARK)
    lines = c.wrap(CHECKIN_LINE, 920 - 128 - 24, 3)
    if len(lines) > 3:
        raise SystemExit(f"check-in line wraps to {len(lines)} lines, over 3")
    y = 878
    for line in lines:
        c.draw_text(line, 128, y, 3, INK)
        y += 25
    return c


def validate_png(data: bytes) -> None:
    """Enforce the gate on the bytes we just wrote: whole PNG, at most
    1 MiB, at most 1024 by 1024 pixels."""
    if len(data) > MAX_BYTES:
        raise SystemExit(f"entry.png is {len(data)} bytes, over 1 MiB")
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise SystemExit("entry.png is not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    if width > 1024 or height > 1024:
        raise SystemExit(f"entry.png is {width}x{height}, over 1024x1024")
    if width != WIDTH or height != HEIGHT:
        raise SystemExit(f"entry.png is {width}x{height}, expected 1024x1024")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    output_path = argv[0] if argv else os.environ.get("OUTPUT_PATH", DEFAULT_OUTPUT)

    canvas = draw_profile()
    data = build_png(canvas)
    validate_png(data)
    parent = os.path.dirname(os.path.abspath(output_path))
    os.makedirs(parent, exist_ok=True)
    # Atomic write: a half-written file must never be what the gate reads.
    tmp_path = output_path + ".tmp"
    with open(tmp_path, "wb") as f:
        f.write(data)
    os.replace(tmp_path, output_path)
    sys.stdout.write(
        f"wrote {len(data)} bytes, 1024x1024 PNG, to {output_path}\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
