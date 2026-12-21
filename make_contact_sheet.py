"""Create a compact preview contact sheet from actual Blender renders."""
from pathlib import Path
import json
from PIL import Image, ImageOps, ImageDraw, ImageFont

root = Path(__file__).resolve().parent / 'output'
review = root / 'Human_Peasant_review'
report = json.loads((review / 'review_report.json').read_text(encoding='utf-8'))
if report['status'] != 'RENDERED' or len(report['views']) != 8:
    raise RuntimeError('Expected eight completed render views')
labels = ['Front', 'Back', 'Left', 'Right', 'Top', 'Bottom', 'Front 3/4', 'Back 3/4']
size, gap, heading = 320, 12, 52
sheet = Image.new('RGB', (4 * size + 5 * gap, 2 * (size + 24) + 3 * gap + heading), '#e9edf1')
draw = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype('DejaVuSans.ttf', 16)
    titlefont = ImageFont.truetype('DejaVuSans.ttf', 24)
except OSError:
    font = titlefont = ImageFont.load_default()
draw.text((gap, 12), 'Human Peasant | actual GLB render | rest pose', font=titlefont, fill='#152231')
for i, (name, label) in enumerate(zip(report['views'], labels)):
    with Image.open(review / name) as im:
        frame = ImageOps.pad(im.convert('RGB'), (size, size), color='#777777')
    x = gap + (i % 4) * (size + gap)
    y = heading + gap + (i // 4) * (size + 24 + gap)
    sheet.paste(frame, (x, y))
    draw.text((x + 3, y + size + 2), label, font=font, fill='#152231')
sheet.save(root / 'preview_8_views.jpg', quality=88, optimize=True)
print('Saved:', root / 'preview_8_views.jpg')
