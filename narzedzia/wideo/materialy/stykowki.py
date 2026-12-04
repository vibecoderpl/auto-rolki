"""Stykówki do wzrokowej kontroli (np. znaki wodne): wszystkie obrazy mat/alt ze sceny.json, siatka 4x3, podpis = id.
Podpis = id | lata rozdziału, w którym obraz stoi (do kontroli „zdjęcie z tego czasu”).
Użycie (z folderu film): python -I stykowki.py <folder_wyjścia> [--tylko-mat] [--wszystkie]"""
import json, os, sys, textwrap
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film_ustawienia import wczytaj
from katalog_4a import katalog
USTAWIENIA, args = wczytaj(sys.argv[1:])
F = str(USTAWIENIA["folder_filmu"])
out = Path(F) / args[0]; os.makedirs(out, exist_ok=True)
M = {p['id']: p for p in katalog(json.load(open(Path(F) / '02-research/materialy.json', encoding='utf-8')))}
D = json.loads((Path(F) / '04-scenariusz/sceny.json').read_text(encoding='utf-8'))
S = D['sceny']
PL = {str(r[0]): r[1] for r in D['plan']}
zakresy = D.get('lata_rozdzialow_4a', {})
import re as _re
ids = []; lata = {}
for s in S:
    for k in ('mat',) if '--tylko-mat' in args else ('mat', 'alt'):
        i = s.get(k)
        if i in M and M[i].get('plik') and (Path(F) / M[i]['plik']).is_file():
            if i not in ids: ids.append(i)
            m = _re.search(r'\((\d{4}(?:[–-](?:[IVX]+ )?\d{4})?)\)', PL.get(str(s['rozdzial']), ''))
            rozdzial = str(s['rozdzial'])
            zakres = zakresy.get(rozdzial) or (m.group(1) if m else rozdzial)
            lata.setdefault(i, set()).add(zakres)
if '--wszystkie' in args:
    for i, p in M.items():
        if i not in lata and p.get('plik') and (Path(F) / p['plik']).is_file():
            ids.append(i)
            lata[i] = {'poza wyborem'}
W, H, C, R = 480, 360, 4, 3
try: f = ImageFont.truetype('arial.ttf', 17)
except Exception: f = ImageFont.load_default()
naglowek = 54
n = 0
for k in range(0, len(ids), C * R):
    sh = Image.new('RGB', (W * C, (H + naglowek) * R), 'white'); d = ImageDraw.Draw(sh)
    for j, i in enumerate(ids[k:k + C * R]):
        try:
            im = Image.open(Path(F) / M[i]['plik']); im.seek(0); im = im.convert('RGB'); im.thumbnail((W, H))
        except Exception: continue
        x, y = (j % C) * W, (j // C) * (H + naglowek)
        sh.paste(im, (x + (W - im.width) // 2, y + naglowek)); d.text((x + 6, y + 1), i + ' | kadr: ' + str(M[i].get('data_kadru_4a') or M[i].get('data') or '?'), fill='red', font=f)
        zakres = 'rozdziały: ' + ', '.join(sorted(lata.get(i, [])))
        for numer, wiersz in enumerate(textwrap.wrap(zakres, width=49)[:2]):
            d.text((x + 6, y + 17 + 17 * numer), wiersz, fill='red', font=f)
    n += 1; sh.save(os.path.join(out, f'arkusz-{n:02d}.jpg'), quality=85)
print(len(ids), 'obrazów,', n, 'arkuszy')
