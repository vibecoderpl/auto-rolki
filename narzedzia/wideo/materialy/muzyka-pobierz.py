"""Muzyka z YouTube Audio Library bez przeglądarki: szuka utworu na YouTube (yt-dlp ytsearch), wybiera wynik
z tytułem i wykonawcą w nazwie/kanale i długością zgodną (±15 s), pobiera sam dźwięk (m4a/opus).
Wejście: muzyka.json od Gemini [{rozdzial, utwory:[{tytul, wykonawca, dlugosc}]}]. Wyjście: <folder>/<tytul>.m4a + pobrane.json.
Użycie: python -I muzyka-pobierz.py <muzyka.json> <folder_wyjścia>"""
import json, os, re, subprocess, sys, glob, time
from pathlib import Path
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
USTAWIENIA, args = wczytaj(sys.argv[1:])
sys.stdout.reconfigure(encoding='utf-8')
_d = glob.glob(os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\WinGet\Packages\DenoLand.Deno*'))
if _d: os.environ['PATH'] = _d[0] + os.pathsep + os.environ['PATH']
YT = str(USTAWIENIA["yt_dlp"])
src, out = args[0], args[1]; os.makedirs(out, exist_ok=True)
def norm(s): return re.sub(r'[^a-z0-9]', '', (s or '').lower())
def sek(s):
    try: m, x = s.split(':'); return int(m) * 60 + int(x)
    except Exception: return None
utw = {}
for r in json.load(open(src, encoding='utf-8')):
    for u in r.get('utwory', []): utw.setdefault(u['tytul'], u)
wynik = {}
for t, u in utw.items():
    plik = os.path.join(out, re.sub(r'[^\w\- ]', '', t).strip() + '.m4a')
    if os.path.exists(plik): wynik[t] = {'plik': plik, 'ok': True}; continue
    r = subprocess.run([YT, f"ytsearch8:{t} {u['wykonawca']}", '--flat-playlist', '-j', '--no-warnings'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    dl = sek(u.get('dlugosc')); best = None
    for l in r.stdout.splitlines():
        try: v = json.loads(l)
        except Exception: continue
        nazwa = norm(v.get('title')); kanal = norm(v.get('channel') or v.get('uploader'))
        if norm(t) not in nazwa: continue
        if norm(u['wykonawca']) not in nazwa + kanal: continue
        d = v.get('duration') or 0
        if dl and abs(d - dl) > 15: continue
        if re.search(r'1 ?hour|10 ?hours|loop|extended|slowed|remix|reverb', v.get('title') or '', re.I): continue
        best = v; break
    if not best: print('BRAK', t, '-', u['wykonawca'], flush=True); wynik[t] = {'ok': False}; time.sleep(3); continue
    subprocess.run([YT, '-f', 'ba[ext=m4a]/ba', '-o', plik, f"https://www.youtube.com/watch?v={best['id']}"], capture_output=True, text=True, encoding='utf-8', errors='replace')
    ok = os.path.exists(plik)
    wynik[t] = {'ok': ok, 'plik': plik, 'yt': best['id'], 'tytul_yt': best.get('title'), 'kanal': best.get('channel'), 'dlugosc_s': best.get('duration')}
    print('OK ' if ok else 'BLAD', t, '<-', best.get('title'), '|', best.get('channel'), best.get('duration'), flush=True); time.sleep(5)
json.dump(wynik, open(os.path.join(out, 'pobrane.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('pobrane', sum(1 for w in wynik.values() if w['ok']), '/', len(wynik))
