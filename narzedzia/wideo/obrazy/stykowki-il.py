"""Stykówki ilustracji do kontroli wzrokowej: siatka 2x3, podpis = nr sceny + zdanie lektora.
Użycie (z folderu film): python -I stykowki-il.py <folder_ilustracji> <folder_wyjścia> [--plate]  (czyta 04-scenariusz/sceny.json)"""
import json, os, sys, textwrap
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
suf = "_plate" if "--plate" in sys.argv else ""
S = {s['nr']: s for s in json.load(open('04-scenariusz/sceny.json', encoding='utf-8'))['sceny']}
nrs = [f[:-len(suf) - 4] for f in sorted(os.listdir(src)) if f.endswith(suf + '.png') and (suf or '_plate' not in f)]
W, H, C, R, CAP = 800, 450, 2, 3, 96
try: f1 = ImageFont.truetype('arial.ttf', 30); f2 = ImageFont.truetype('arial.ttf', 22)
except Exception: f1 = f2 = ImageFont.load_default()
n = 0
for k in range(0, len(nrs), C * R):
    sh = Image.new('RGB', (W * C, (H + CAP) * R), 'white'); d = ImageDraw.Draw(sh)
    for j, nr in enumerate(nrs[k:k + C * R]):
        im = Image.open(os.path.join(src, nr + suf + '.png')).convert('RGB'); im.thumbnail((W, H))
        x, y = (j % C) * W, (j // C) * (H + CAP)
        sh.paste(im, (x, y + CAP)); d.text((x + 6, y + 2), f'scena {nr}', fill='red', font=f1)
        t = textwrap.fill(S.get(nr, {}).get('tekst', ''), 62)[:140]
        d.text((x + 150 if False else x + 6, y + 36), t, fill='black', font=f2)
    n += 1; sh.save(os.path.join(out, f'arkusz-{n:02d}.jpg'), quality=88)
print(len(nrs), 'obrazów,', n, 'arkuszy')
