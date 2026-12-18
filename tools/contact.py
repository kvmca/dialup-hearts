"""Puts every theme's preview.png on one sheet: docs/all.png."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
COLS, TW, TH, LABEL = 4, 480, 270, 30

folders = sorted(p for p in (ROOT / "themes").iterdir() if (p / "preview.png").exists())
rows = -(-len(folders) // COLS)
sheet = Image.new("RGB", (COLS * TW, rows * (TH + LABEL)), "#111111")
d = ImageDraw.Draw(sheet)
for i, f in enumerate(folders):
    x, y = (i % COLS) * TW, (i // COLS) * (TH + LABEL)
    sheet.paste(Image.open(f / "preview.png").convert("RGB").resize((TW, TH)), (x, y))
    d.text((x + 10, y + TH + 8), f.name, fill="#eeeeee")
(ROOT / "docs").mkdir(exist_ok=True)
sheet.save(ROOT / "docs" / "all.png", optimize=True)
print(len(folders), "previews")
