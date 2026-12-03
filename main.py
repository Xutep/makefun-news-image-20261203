# SPDX-License-Identifier: MIT
"""make.fun entry: news-image-20261203.

Draws a one-page newspaper front page that sums up the world news of
Thursday 3 December 2026 and writes it to $MAKEFUN_OUTPUT_DIR/entry.png
(a 1024x1024 PNG, well under 1 MiB).

Everything is drawn procedurally with the Python standard library only:
a tiny 5x7 bitmap font, a small canvas of RGB pixels and a minimal PNG
encoder. No network, no randomness, no timestamps: two runs write the
same bytes.

News shown (all first reported on 3 December 2026, checked against the
day's wire summaries):
  * Kim Jong Un's state visit to Beijing ends; Xi Jinping welcomes Kim
    and pledges stronger economic and diplomatic ties.
  * Three Russian missiles strike Poland; Warsaw asks NATO allies to
    help intercept missiles over Ukraine.
  * A Russian missile kills six at a Kharkiv bus station; at least 17
    people are dead across Ukraine in one day.
  * Nvidia chief Jensen Huang faces US lawmakers probing how the firm's
    advanced AI chips reached China.
  * The UAE pulls out of the US-led Sudan peace group as efforts to end
    the war falter.
  * A boat capsizes off Mauritania: at least 50 migrants dead, dozens
    missing. Trump seeks a $1.5 trillion defence budget. The Epstein
    files bill heads to the President. Chess: Gukesh draws Game 7 and
    Sindarov still leads. 3 December is the International Day of
    Persons with Disabilities.
"""

import os
import struct
import zlib

# ---------------------------------------------------------------- font
# 5x7 bitmap font. Each glyph is 7 strings of 5 characters ('1' = ink).
# Written out by hand for this entry: A-Z, a-z, 0-9 and punctuation.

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
}

FONT.update({
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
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
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
})

# ---------------------------------------------------------------- canvas

W, H = 1024, 1024

PAPER = (246, 241, 227)   # warm newsprint
INK = (22, 22, 22)        # near-black text
NAVY = (22, 35, 63)       # masthead, rules
GOLD = (212, 160, 23)     # masthead date
WHITE = (255, 253, 246)   # panel fill
BODY = (51, 51, 51)       # body text
RED = (185, 28, 28)
BLUE = (29, 78, 216)
TEAL = (15, 118, 110)
ORANGE = (194, 65, 12)


class Canvas:
    """A flat RGB pixel buffer with tiny drawing helpers."""

    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)
        self.fill_rect(0, 0, width, height, bg)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = color

    def hline(self, x, y, w, color, t=1):
        self.fill_rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.fill_rect(x, y, t, h, color)

    def rect(self, x, y, w, h, color, t=2):
        self.hline(x, y, w, color, t)
        self.hline(x, y + h - t, w, color, t)
        self.vline(x, y, h, color, t)
        self.vline(x + w - t, y, h, color, t)

    def circle(self, cx, cy, r, color, filled=False, t=3):
        # Midpoint circle; filled by scanline, outline by ring.
        if filled:
            for dy in range(-r, r + 1):
                dx = int((r * r - dy * dy) ** 0.5)
                self.hline(cx - dx, cy + dy, 2 * dx + 1, color)
            return
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            for k in range(t):
                self.set(cx - dx + k, cy + dy, color)
                self.set(cx + dx - k, cy + dy, color)

    def text(self, x, y, s, scale, color):
        """Draw string s with its top-left at (x, y). Returns width used."""
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(
                            cx + col * scale, y + row * scale,
                            scale, scale, color)
            cx += 6 * scale
        return cx - x

    def text_width(self, s, scale):
        return len(s) * 6 * scale

    def text_centered(self, cx, y, s, scale, color):
        self.text(cx - self.text_width(s, scale) // 2, y, s, scale, color)


def wrap(text, max_chars):
    """Greedy word wrap to lines of at most max_chars characters."""
    lines, cur = [], ""
    for word in text.split(" "):
        nxt = word if not cur else cur + " " + word
        if len(nxt) <= max_chars:
            cur = nxt
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_block(cv, x, y, lines, scale, color, leading=None):
    """Draw lines of text; returns the y just below the last line."""
    if leading is None:
        leading = 7 * scale + 4
    for line in lines:
        cv.text(x, y, line, scale, color)
        y += leading
    return y


# ------------------------------------------------------------------- png

def encode_png(cv):
    """Minimal deterministic PNG encoder (8-bit RGB, no filtering)."""
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 6)

    def chunk(kind, payload):
        out = struct.pack(">I", len(payload)) + kind + payload
        return out + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    return png


# ----------------------------------------------------------------- layout

def draw_globe(cv, cx, cy, r):
    """A simple wireframe globe with two marked capitals."""
    cv.circle(cx, cy, r, NAVY, filled=False, t=4)
    # Meridians and parallels (chords of the circle).
    for frac, horizontal in ((0.0, True), (0.45, True), (-0.45, True)):
        dy = int(r * frac)
        dx = int((r * r - dy * dy) ** 0.5)
        cv.hline(cx - dx, cy + dy, 2 * dx + 1, NAVY, 3)
    for frac in (0.0, 0.55, -0.55):
        dx = int(r * frac)
        dy = int((r * r - dx * dx) ** 0.5)
        cv.vline(cx + dx, cy - dy, 2 * dy + 1, NAVY, 3)
    # Beijing and Pyongyang, two red dots on the globe's east side.
    cv.circle(cx + 52, cy - 18, 7, RED, filled=True)
    cv.circle(cx + 66, cy - 30, 5, RED, filled=True)
    # Label sits below the globe, clear of its outline.
    cv.text_centered(cx, cy + r + 10, "BEIJING", 2, NAVY)


def draw_panel(cv, x, y, w, h, tag, tag_color, headline, body):
    """One news panel: coloured tag bar, headline, body text."""
    cv.fill_rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, h, NAVY, 2)
    cv.fill_rect(x, y, w, 28, tag_color)
    cv.text(x + 12, y + 7, tag, 2, WHITE)
    hy = y + 40
    for line in wrap(headline, (w - 24) // 18):
        cv.text(x + 12, hy, line, 3, NAVY)
        hy += 25
    by = hy + 6
    max_chars = (w - 24) // 12
    text_block(cv, x + 12, by, wrap(body, max_chars), 2, BODY)


def draw_page():
    cv = Canvas(W, H, PAPER)
    # Outer frame.
    cv.rect(8, 8, W - 16, H - 16, NAVY, 4)

    # ---- masthead -------------------------------------------------
    cv.fill_rect(24, 24, 976, 126, NAVY)
    cv.text_centered(512, 42, "THE WORLD IN ONE PAGE", 5, WHITE)
    cv.hline(64, 106, 896, GOLD, 3)
    cv.text_centered(512, 118, "THURSDAY, 3 DECEMBER 2026", 3, GOLD)

    # ---- lead story ----------------------------------------------
    cv.text(24, 170, "LEAD STORY - ASIA", 2, RED)
    cv.text(24, 196, "KIM AND XI MEET IN BEIJING", 4, NAVY)
    lead = (
        "China's Xi Jinping welcomes North Korea's Kim Jong Un in Beijing "
        "and pledges stronger economic and diplomatic ties as Kim's state "
        "visit ends."
    )
    text_block(cv, 24, 252, wrap(lead, 58), 2, BODY)
    second = (
        "Kim arrived by special train on 1 December for talks on trade "
        "and regional security."
    )
    text_block(cv, 24, 340, wrap(second, 58), 2, BODY)
    draw_globe(cv, 872, 300, 92)
    cv.hline(24, 440, 976, NAVY, 3)

    # ---- four story panels ---------------------------------------
    px, py = 24, 464
    pw, ph = 478, 190
    panels = [
        ("EUROPE - WAR", RED,
         "MISSILES HIT POLAND",
         "Three Russian missiles strike Poland. Warsaw asks NATO allies "
         "to help intercept missiles over Ukraine."),
        ("UKRAINE", BLUE,
         "KHARKIV BUS STATION HIT",
         "A Russian missile kills six at a Kharkiv bus station; at least "
         "17 people are dead across Ukraine in one day."),
        ("UNITED STATES - TECH", TEAL,
         "HUANG FACES CONGRESS",
         "Nvidia chief Jensen Huang faces US lawmakers probing how the "
         "firm's advanced AI chips reached China."),
        ("MIDDLE EAST - AFRICA", ORANGE,
         "UAE QUITS SUDAN TALKS",
         "The Emirates pull out of the US-led Sudan peace group as "
         "efforts to end the war falter."),
    ]
    for i, (tag, color, headline, body) in enumerate(panels):
        x = px + (i % 2) * (pw + 20)
        y = py + (i // 2) * (ph + 20)
        draw_panel(cv, x, y, pw, ph, tag, color, headline, body)

    # ---- ticker: the rest of the day ------------------------------
    cv.fill_rect(24, 884, 976, 104, NAVY)
    ticker = [
        "ALSO TODAY: Boat capsizes off Mauritania - 50 migrants dead,",
        "dozens missing. Trump seeks a $1.5 trillion defence budget.",
        "Epstein files bill heads to the President. Chess: Gukesh draws",
        "Game 7, Sindarov still leads. 3 Dec is International Day of",
        "Persons with Disabilities.",
    ]
    text_block(cv, 40, 892, ticker, 2, WHITE, leading=18)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    png = encode_png(draw_page())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes)" % (path, len(png)))


if __name__ == "__main__":
    main()
