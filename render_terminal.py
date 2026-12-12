"""Render results/run_log.txt as a terminal-style PNG (results/terminal_output.png).

The image shows the REAL output saved by main.py - nothing is typed in by hand.
Usage:  python scripts/render_terminal.py "python main.py"
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
command = sys.argv[1] if len(sys.argv) > 1 else "python main.py"
lines = (root / "results" / "run_log.txt").read_text(encoding="utf-8").rstrip().splitlines()

FONT_SIZE = 17
font = None
for name in ["DejaVuSansMono.ttf", "Menlo.ttc", "Consolas.ttf", "Courier New.ttf", "LiberationMono-Regular.ttf"]:
    try:
        font = ImageFont.truetype(name, FONT_SIZE)
        break
    except OSError:
        continue
if font is None:
    font = ImageFont.load_default()

char_w = font.getlength("M")
line_h = FONT_SIZE + 7
pad, bar_h = 22, 38
width = int(max(max(len(l) for l in lines), len(command) + 2) * char_w + 2 * pad)
width = max(width, 900)
height = int(bar_h + pad * 2 + line_h * (len(lines) + 2))

img = Image.new("RGB", (width, height), (30, 30, 34))
d = ImageDraw.Draw(img)
d.rectangle([0, 0, width, bar_h], fill=(52, 52, 58))
for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
    d.ellipse([16 + i * 24, 12, 28 + i * 24, 24], fill=c)
d.text((width // 2 - 30, 10), "Terminal", fill=(190, 190, 195), font=font)

y = bar_h + pad
d.text((pad, y), "$ " + command, fill=(120, 220, 120), font=font)
y += line_h * 1.4
for line in lines:
    color = (230, 230, 230)
    if line.startswith("=="):
        color = (110, 200, 255)
    elif line.lower().startswith("best"):
        color = (255, 214, 102)
    d.text((pad, y), line, fill=color, font=font)
    y += line_h

out = root / "results" / "terminal_output.png"
img.save(out)
print(f"Saved {out}")
