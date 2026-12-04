"""Nakłada zamiany.json (od Gemini) na 04-scenariusz/sceny.json; kopia sceny.przed-<nazwa>.json.
Użycie (z folderu film): python -I zamiany-naloz.py <zamiany.json> <nazwa>"""
import json, sys, shutil
z = {x['nr']: x for x in json.load(open(sys.argv[1], encoding='utf-8'))}
p = '04-scenariusz/sceny.json'; shutil.copy(p, f'04-scenariusz/sceny.przed-{sys.argv[2]}.json')
d = json.load(open(p, encoding='utf-8')); n = 0
for s in d['sceny']:
    x = z.get(s['nr'])
    if not x: continue
    s['mat'], s['alt'] = x['mat'], x.get('alt')
    if x['mat'] == 'ilustracja' and x.get('opis_ilustracji'): s['opis'] = x['opis_ilustracji']
    s['zamiana_' + sys.argv[2]] = x.get('powod') or ''; n += 1
json.dump(d, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('zamieniono', n)
