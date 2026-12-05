#!/usr/bin/env python3
"""THE SUNDAY EDITION - one newspaper page summing up Sunday 6 December 2026.

Renders a 1024x1024 PNG front page (stdlib only: own PNG encoder, own 5x7
bitmap font, all text drawn pixel by pixel) to $MAKEFUN_OUTPUT_DIR/entry.png.
News is baked into this file, verified against live sources on 6 Dec 2026;
the program runs with no network in the grader sandbox.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- PNG encoder
def _chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path, px, w, h):
    raw = b"".join(b"\x00" + bytes(px[y * w * 3:(y + 1) * w * 3]) for y in range(h))
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + _chunk(b"IDAT", zlib.compress(raw, 9))
           + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- framebuffer
px = bytearray([0xF7, 0xF2, 0xE7] * (W * H))  # warm newsprint


def set_px(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(rgb)


def rect(x, y, w, h, rgb):
    for yy in range(max(0, y), min(H, y + h)):
        base = (yy * W + max(0, x)) * 3
        for xx in range(max(0, x), min(W, x + w)):
            px[base + (xx - max(0, x)) * 3:base + (xx - max(0, x)) * 3 + 3] = bytes(rgb)


def hline(x, y, w, rgb, t=1):
    rect(x, y, w, t, rgb)


def vline(x, y, h, rgb, t=1):
    rect(x, y, t, h, rgb)


def line(x0, y0, x1, y1, rgb, t=1):
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        rect(x0 - t // 2, y0 - t // 2, t, t, rgb)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def circle(cx, cy, r, rgb, fill=True):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            d = (xx - cx) ** 2 + (yy - cy) ** 2
            if fill and d <= r * r:
                set_px(xx, yy, rgb)
            elif not fill and abs(d - r * r) <= r:
                set_px(xx, yy, rgb)


def triangle(x0, y0, x1, y1, x2, y2, rgb):
    # scanline fill of a triangle
    ys = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
    (ax, ay), (bx, by), (cx, cy) = ys
    def interp(y, p, q):
        if q[1] == p[1]:
            return p[0]
        return p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
    for y in range(ay, cy + 1):
        if y < by:
            xa, xb = interp(y, (ax, ay), (bx, by)), interp(y, (ax, ay), (cx, cy))
        else:
            xa, xb = interp(y, (bx, by), (cx, cy)), interp(y, (ax, ay), (cx, cy))
        rect(int(min(xa, xb)), y, int(abs(xb - xa)) + 1, 1, rgb)


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows, 5 bits each (bit 4 = leftmost column). All-caps face.
FONT = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 0x0C, 0x0C),
    ",": (0, 0, 0, 0, 0x0C, 0x04, 0x08),
    ":": (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    ";": (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x06, 0x04, 0, 0x04),
    "-": (0, 0, 0, 0x0E, 0, 0, 0),
    "\u2013": (0, 0, 0, 0x0E, 0, 0, 0),
    "\u2014": (0, 0, 0, 0x1F, 0, 0, 0),
    "/": (0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "%": (0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    '"': (0x0A, 0x0A, 0x0A, 0, 0, 0, 0),
    "#": (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    "+": (0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0),
    "=": (0, 0, 0x1F, 0, 0x1F, 0, 0),
    "*": (0, 0x15, 0x0E, 0x1F, 0x0E, 0x15, 0),
    "\u2022": (0, 0, 0x0E, 0x0E, 0x0E, 0, 0),
    "@": (0x0E, 0x11, 0x17, 0x15, 0x16, 0x10, 0x0E),
    "\u00b0": (0x04, 0x0A, 0x04, 0, 0, 0, 0),
}

INK = (0x14, 0x14, 0x14)
RED = (0x9E, 0x1B, 0x1B)
BLUE = (0x1F, 0x3A, 0x5F)
GOLD = (0xB8, 0x86, 0x0B)
GREY = (0x5A, 0x55, 0x4A)
LIGHT = (0xEF, 0xE8, 0xD8)
GREEN = (0x1E, 0x5C, 0x3A)
TEAL = (0x0F, 0x5E, 0x5A)


def text_w(s, scale):
    return len(s) * 6 * scale


def draw_text(x, y, s, scale, rgb, align="l"):
    s = s.upper()
    if align == "c":
        x -= text_w(s, scale) // 2
    elif align == "r":
        x -= text_w(s, scale)
    cx = x
    for ch in s:
        g = FONT.get(ch, FONT["?"])
        for r in range(7):
            row = g[r]
            for c in range(5):
                if row & (0x10 >> c):
                    rect(cx + c * scale, y + r * scale, scale, scale, rgb)
        cx += 6 * scale
    return cx


def wrap_lines(s, scale, max_w):
    max_chars = max(1, max_w // (6 * scale))
    words, lines, cur = s.upper().split(), [], ""
    for w_ in words:
        if cur and len(cur) + 1 + len(w_) > max_chars:
            lines.append(cur)
            cur = w_
        else:
            cur = (cur + " " + w_).strip()
    if cur:
        lines.append(cur)
    return lines


def draw_para(x, y, s, scale, rgb, max_w, leading=None):
    lh = leading if leading is not None else 10 * scale
    for ln in wrap_lines(s, scale, max_w):
        draw_text(x, y, ln, scale, rgb)
        y += lh
    return y


# ---------------------------------------------------------------- stories
# Verified 6 Dec 2026 (UTC) against live sources. Dec-5 items are labelled
# with their date on the page; nothing is passed off as Sunday that is not.
LEAD_HEAD = "BITCOIN HOLDS NEAR $44,500 AFTER FRIDAY'S $42,000 PLUNGE"
LEAD_BODY = ("Bitcoin steadied near $44,500 on Sunday after Friday's flash "
             "crash to $42,000, its lowest since early 2024. The 13 "
             "percent slide in 35 minutes wiped out $3.9 billion in "
             "leveraged positions.")
LEAD_SRC = "SOURCES: COINDESK, TRADINGVIEW, COINGLASS - 5-6 DEC 2026"

CARDS = [
    dict(tag="SPORT - 6 DEC", color=GREEN, head="HADJAR ON POLE FOR THE FINALE",
         body=("Hadjar took his maiden pole for today's Abu Dhabi finale. "
               "Antonelli and Mercedes already hold both titles."),
         src="SOURCE: RACINGNEWS365 - 6 DEC 2026", art="f1"),
    dict(tag="BREAKING - 5 DEC", color=RED, head="FIVE KILLED, HOSTAGES SEIZED IN PAKISTAN MINE ATTACK",
         body=("Militants hit a Balochistan mining camp, killing five and "
               "taking 30-plus hostages, including two Australians."),
         src="SOURCE: WH NEWS - 5 DEC 2026", art="mine"),
    dict(tag="POLITICS - 5 DEC", color=BLUE, head="TRUMP NAMES WALTZ PRESS SECRETARY",
         body=("Trump picked UN Ambassador Mike Waltz as his next press "
               "secretary. He starts on 1 January 2027."),
         src="SOURCE: WH NEWS, THE INDEPENDENT - 5 DEC 2026", art="house"),
    dict(tag="SPORT - 6 DEC", color=GREEN, head="GUKESH DRAWS GAME 8 AT WORLD CHESS TITLE MATCH",
         body=("World champion D. Gukesh drew game eight against "
               "Uzbekistan's Javokhir Sindarov, keeping the title race level."),
         src="SOURCE: THE DAILY JAGRAN - 6 DEC 2026", art="chess"),
    dict(tag="CULTURE - 6 DEC", color=GOLD, head="HENNA JOINS UNESCO HERITAGE LIST",
         body=("Henna was recognised by UNESCO as Intangible Cultural "
               "Heritage, taking India's total to 17 entries."),
         src="SOURCE: THE DAILY JAGRAN - 6 DEC 2026", art="henna"),
]

TICKER = ("INDONESIA PITCHES A $194BN PIPELINE AT THE NEW ASIA "
          "FORUM IN BALI - KL RAHUL NAMED INDIA ODI VICE-CAPTAIN - MODI AT "
          "THE POLICE CHIEFS' MEET IN TIRUPATI")


# ---------------------------------------------------------------- scenes
# Each scene draws in a 200x120 reference box, scaled by s to fit its card.
import math


def _s(w, h):
    return min(w / 200.0, h / 120.0)


def art_btc_chart(x, y, w, h):
    rect(x, y, w, h, (0xFF, 0xFF, 0xFF))
    vline(x + 34, y + 8, h - 40, GREY)
    hline(x + 34, y + h - 32, w - 44, GREY)
    # BTC: 60k -> 51.5k -> 48.1k -> 42k -> 44.5k (Mon to Sun)
    vals = [60000, 52853, 49845, 48100, 42000, 44500]
    xs = [x + 44 + i * (w - 64) // 5 for i in range(6)]
    ys = [y + 12 + int((60000 - v) / 20000 * (h - 56)) for v in vals]
    for i in range(5):
        line(xs[i], ys[i], xs[i + 1], ys[i + 1], RED, 3)
    for xx, yy in zip(xs, ys):
        circle(xx, yy, 4, RED)
    draw_text(x + 40, y + 2, "$60K", 1, GREY)
    draw_text(xs[4] - 8, ys[4] + 10, "$42K", 1, RED)
    draw_text(xs[5] - 30, ys[5] - 16, "$44.5K", 1, GREEN)
    draw_text(x + 44, y + h - 24, "MON", 1, GREY)
    draw_text(xs[5] - 14, y + h - 24, "SUN", 1, GREY)


def art_f1(x, y, w, h):
    s = _s(w, h)
    c = int(12 * s)
    for r in range(4):
        for cc in range(8):
            rect(x + cc * c, y + r * c, c, c, INK if (r + cc) % 2 == 0 else (0xFF, 0xFF, 0xFF))
    line(x + int(96 * s), y, x + int(96 * s), y + int(64 * s), INK, 3)
    rect(x + int(10 * s), y + int(78 * s), int(150 * s), int(26 * s), RED)
    rect(x + int(55 * s), y + int(62 * s), int(60 * s), int(18 * s), RED)
    for wx in (40, 130):
        circle(x + int(wx * s), y + int(108 * s), max(3, int(13 * s)), INK)
        circle(x + int(wx * s), y + int(108 * s), max(2, int(5 * s)), (0xFF, 0xFF, 0xFF))


def art_mine(x, y, w, h):
    s = _s(w, h)
    circle(x + int(150 * s), y + int(22 * s), max(3, int(16 * s)), GOLD)
    triangle(x, y + int(120 * s), x + int(70 * s), y + int(30 * s), x + int(140 * s), y + int(120 * s), (0x6B, 0x5B, 0x45))
    triangle(x + int(60 * s), y + int(120 * s), x + int(130 * s), y + int(50 * s), x + int(190 * s), y + int(120 * s), (0x8A, 0x74, 0x55))
    triangle(x + int(55 * s), y + int(48 * s), x + int(70 * s), y + int(30 * s), x + int(85 * s), y + int(48 * s), (0xFF, 0xFF, 0xFF))
    rect(x, y + int(120 * s), w, 4, INK)


def art_house(x, y, w, h):
    s = _s(w, h)
    rect(x + int(20 * s), y + int(30 * s), int(160 * s), int(8 * s), INK)
    triangle(x + int(10 * s), y + int(30 * s), x + int(100 * s), y + int(2 * s), x + int(190 * s), y + int(30 * s), INK)
    for i in range(5):
        rect(x + int((26 + i * 32) * s), y + int(42 * s), max(3, int(12 * s)), int(66 * s), INK)
    rect(x + int(10 * s), y + int(108 * s), int(180 * s), int(8 * s), INK)
    rect(x + int(88 * s), y + int(66 * s), int(24 * s), int(42 * s), RED)


def art_chess(x, y, w, h):
    s = _s(w, h)
    c = int(30 * s)
    for r in range(4):
        for cc in range(4):
            rect(x + cc * c, y + r * c, c, c, INK if (r + cc) % 2 == 0 else (0xFF, 0xFF, 0xFF))
    circle(x + int(15 * s), y + int(15 * s), max(3, int(11 * s)), (0xFF, 0xFF, 0xFF))
    circle(x + int(105 * s), y + int(105 * s), max(3, int(11 * s)), INK)
    circle(x + int(105 * s), y + int(15 * s), max(3, int(11 * s)), RED)


def art_henna(x, y, w, h):
    s = _s(w, h)
    cx, cy = x + int(90 * s), y + int(60 * s)
    for r in (44, 30):
        circle(cx, cy, max(3, int(r * s)), GOLD, fill=False)
    circle(cx, cy, max(3, int(10 * s)), GOLD)
    for a in range(8):
        dx = int(58 * s * math.cos(a * 0.785))
        dy = int(58 * s * math.sin(a * 0.785))
        circle(cx + dx, cy + dy, max(2, int(7 * s)), RED)


ARTS = {"f1": art_f1, "mine": art_mine, "house": art_house,
        "chess": art_chess, "henna": art_henna}


# ---------------------------------------------------------------- layout
def rule(y, t=3):
    hline(24, y, 976, INK, t)


def draw_card(x, y, w, h, card, art_h):
    rect(x, y, w, h, (0xFF, 0xFF, 0xFF))
    vline(x, y, h, INK, 2)
    vline(x + w - 2, y, h, INK, 2)
    hline(x, y, w, INK, 2)
    hline(x, y + h - 2, w, INK, 2)
    draw_text(x + 12, y + 10, card["tag"], 2, card["color"])
    yy = draw_para(x + 12, y + 32, card["head"], 2, INK, w - 24, leading=18)
    ARTS[card["art"]](x + 12, yy + 4, w - 24, art_h)
    yy = yy + 4 + art_h + 8
    draw_para(x + 12, yy, card["body"], 2, INK, w - 24, leading=17)
    draw_text(x + 12, y + h - 18, card["src"], 1, GREY)


def main():
    # masthead
    draw_text(512, 26, "THE SUNDAY EDITION", 5, INK, align="c")
    rule(72, 4)
    draw_text(24, 84, "SUNDAY 6 DECEMBER 2026", 2, RED)
    draw_text(1000, 84, "WORLD NEWS IN ONE PAGE", 2, INK, align="r")
    rule(104, 2)

    # lead story
    ly = 116
    draw_text(24, ly, "MARKETS - LEAD STORY", 2, RED)
    draw_text(1000, ly, "5-6 DEC 2026", 2, GREY, align="r")
    hy = draw_para(24, ly + 26, LEAD_HEAD, 4, INK, 640, leading=36)
    by = draw_para(24, hy + 6, LEAD_BODY, 2, INK, 640, leading=17)
    art_btc_chart(700, ly + 26, 300, 210)
    draw_text(700, ly + 244, "BTC/USD THIS WEEK", 1, GREY)
    draw_text(24, by + 8, LEAD_SRC, 1, GREY)
    rule(372, 3)

    # row 1: two cards (F1, Pakistan)
    draw_card(24, 384, 478, 260, CARDS[0], 100)
    draw_card(522, 384, 478, 260, CARDS[1], 100)

    # row 2: three cards (Trump, chess, henna)
    cw = (976 - 2 * 14) // 3
    for i, card in enumerate(CARDS[2:]):
        draw_card(24 + i * (cw + 14), 656, cw, 270, card, 80)

    # also-today ticker + footer
    rule(938, 2)
    draw_text(24, 946, "ALSO TODAY", 2, RED)
    draw_para(24, 966, TICKER, 2, INK, 976, leading=17)
    draw_text(512, 1006, "ALL STORIES SOURCED AND DATED ON THE PAGE - SUNDAY 6 DECEMBER 2026 (UTC)",
              1, GREY, align="c")

    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "entry.png")
    size = write_png(path, px, W, H)
    os.chmod(path, 0o644)
    assert size <= 1048576, f"image {size} bytes over 1 MiB"
    print(f"wrote {path} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
