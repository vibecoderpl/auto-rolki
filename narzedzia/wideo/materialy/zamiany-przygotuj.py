"""Przygotowuje zadanie zamian dla Gemini (Hydrogen Medium): sceny z zakazanymi obrazami + pula pobranych zdjęć.
Zakazane = metadane z bankiem zdjęć (getty, alamy…) ORAZ id podane w pliku (np. znaki.json z kontroli wzrokowej).
Użycie (z folderu film): python -I zamiany-przygotuj.py [--film FOLDER] <folder_zadania> [znaki.json ...]"""
import json, re, os, sys
from pathlib import Path
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import __file__ as ustawienia_py, wczytaj
USTAWIENIA, args = wczytaj(sys.argv[1:])
out = args[0]; os.makedirs(out, exist_ok=True)
FILM = USTAWIENIA["folder_filmu"]
ban = set()
for p in args[1:]: ban |= {x['id'] for x in json.load(open(p, encoding='utf-8'))}
M = json.load(open(FILM / '02-research/materialy.json', encoding='utf-8'))['pozycje']; m = {p['id']: p for p in M}
d = json.load(open(FILM / '04-scenariusz/sceny.json', encoding='utf-8'))
rx = re.compile(r'getty|alamy|shutterstock|istock|corbis|dreamstime|depositphotos', re.I)
def zly(i):
    x = m.get(i)
    return bool(x) and (i in ban or bool(rx.search(' '.join(str(x.get(f) or '') for f in ('url', 'autor', 'uwaga', 'plik', 'zrodlo')))))
used = {s.get('mat') for s in d['sceny']}
sc = [{'nr': s['nr'], 'rozdzial': s['rozdzial'], 'tekst': s.get('tekst'), 'mat': s.get('mat'), 'mat_znak_wodny': zly(s.get('mat')),
       'alt': s.get('alt'), 'alt_znak_wodny': zly(s.get('alt'))} for s in d['sceny'] if zly(s.get('mat')) or zly(s.get('alt'))]
pula = [{'id': p['id'], 'okres': p.get('okres'), 'opis': p.get('opis'), 'data': p.get('data'), 'autor': p.get('autor'), 'wymiary': p.get('wymiary'),
         'jakosc': p.get('jakosc'), 'uzyte_w_filmie': p['id'] in used}
        for p in M if p.get('plik') and (FILM / p['plik']).exists() and not zly(p['id']) and p.get('typ') in ('zdjecie', 'archiwum') and not p.get('powtorka_z')]
json.dump(sc, open(os.path.join(out, 'sceny-ze-znakiem.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump(pula, open(os.path.join(out, 'pula.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
szablon = Path(__file__).with_name("zamiany-prompt.md")
if not szablon.is_file():
    szablon = Path(ustawienia_py).with_name("materialy") / szablon.name
prompt = szablon.read_text(encoding="utf-8").replace("{bohater_miejscownik}", USTAWIENIA["bohater_miejscownik"])
(Path(out) / szablon.name).write_text(prompt, encoding="utf-8", newline="\n")
print(len(sc), 'scen', len(pula), 'w puli', [x['nr'] for x in sc])
