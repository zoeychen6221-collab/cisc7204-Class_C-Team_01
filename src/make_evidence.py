"""Render one evidence panel from the *real* run log (no invented content)."""
from PIL import Image, ImageDraw, ImageFont
import common

log = (common.OUT / "wp4_B.log").read_text().strip().splitlines()
tail = log[-13:]

W, H = 2200, 1240
BG = (16, 18, 20)
BAR = (32, 35, 38)
TXT = (222, 226, 230)
GREEN = (126, 210, 160)
GREY = (140, 148, 156)
ACC = (15, 118, 110)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, 74], fill=BAR)
for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
    d.ellipse([28 + i * 34, 26, 48 + i * 34, 46], fill=c)

def font(size, bold=False):
    for path in ["/System/Library/Fonts/Menlo.ttc",
                 "/System/Library/Fonts/Supplemental/Courier New.ttf"]:
        try:
            return ImageFont.truetype(path, size, index=0)
        except Exception:
            continue
    return ImageFont.load_default()

f_title = font(26)
f_body = font(28)
f_small = font(21)

d.text((150, 24), "output/wp4_B.log  —  Dataset B · 5-fold grouped CV × 2 seeds", font=f_title, fill=TXT)

cols = [46, 150, 330, 620, 800, 990, 1200]
head = ["cohort", "horizon", "model", "AUC", "SD", "PR-AUC", "Brier"]
y = 112
for i, h in enumerate(head):
    d.text((cols[i], y), h, font=f_small, fill=GREY)
y += 40
for line in tail:
    parts = line.split()
    if len(parts) != 7:
        continue
    colour = GREEN if parts[2] == "histgb" else TXT
    for i, v in enumerate(parts):
        d.text((cols[i], y), v, font=f_body, fill=colour)
    y += 40

y += 24
d.line([40, y, W - 40, y], fill=(60, 64, 68), width=2)
y += 28
footer = "48 model fits in total (2 cohorts × 3 horizons × 4 families × 2 seeds)   ·   student-grouped folds in B"
d.text((40, y), footer, font=f_small, fill=GREY)
y += 34
d.text((40, y), "Regenerated from data/raw by: python3 src/wp4_models.py B", font=f_small, fill=ACC)
img.save(common.FIG / "evidence_run.png")
print("saved", common.FIG / "evidence_run.png", img.size)
