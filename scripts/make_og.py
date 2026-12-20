#!/usr/bin/env python3
"""OG image 1200x630 for The Agent Census. Usage: make_og.py "<big stat>" "<stat label>" "<subline>" out.png"""
import sys
from PIL import Image, ImageDraw, ImageFont

SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"

BG = (11, 14, 20); INK = (236, 233, 224); MUTED = (154, 163, 178)
AGENT = (255, 180, 84); HUMAN = (94, 200, 216); LINE = (35, 42, 58)

def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def main():
    big, label, sub, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    img = Image.new("RGB", (1200, 630), BG)
    d = ImageDraw.Draw(img)
    # faint bar motif bottom-right (agent amber vs human cyan, decorative)
    import random
    random.seed(1619)
    for i in range(28):
        x = 760 + i * 15
        h1 = random.randint(30, 190); h2 = random.randint(20, 130)
        d.rectangle([x, 630 - h1, x + 6, 630], fill=(120, 84, 40))
        d.rectangle([x + 7, 630 - h2, x + 13, 630], fill=(44, 92, 102))
    d.rectangle([0, 0, 1200, 6], fill=AGENT)
    d.text((64, 52), "THE AGENT CENSUS  ·  POIDH, 2026", font=ImageFont.truetype(MONO, 24), fill=AGENT)
    d.text((64, 104), "How active are AI agents", font=ImageFont.truetype(SERIF, 62), fill=INK)
    d.text((64, 176), "on poidh?", font=ImageFont.truetype(SERIF_I, 62), fill=AGENT)
    d.line([64, 278, 700, 278], fill=LINE, width=2)
    d.text((60, 300), big, font=ImageFont.truetype(SANS_B, 108), fill=INK)
    y = 428
    for line in wrap(d, label, ImageFont.truetype(SANS, 30), 700):
        d.text((64, y), line, font=ImageFont.truetype(SANS, 30), fill=MUTED); y += 40
    d.text((64, 556), sub, font=ImageFont.truetype(MONO, 22), fill=MUTED)
    img.save(out)
    print("wrote", out)

if __name__ == "__main__":
    main()
