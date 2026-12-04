"""Czy wideo naprawdę istnieje (bez modelu). sprawdz.py patrzy tylko na kod HTTP, a YouTube daje 200 także dla nieistniejącego id.
Użycie: python wideo-zyje.py [--film FOLDER]   (czyta i nadpisuje 02-research/wszystko.jsonl, kopia .przed-zyje)
Dla typ wideo/wywiad dopisuje "wideo_zyje": true|false|null i "wideo_tytul":
- YouTube: oEmbed (400/401/404 = nie istnieje albo prywatne),
- Bilibili: api.bilibili.com/x/web-interface/view (code 0 = istnieje), odstęp 4 s, przy 412 przerwa 60 s, a gdy dalej 412, reszta Bilibili = null,
- pozycje już sprawdzone yt-dlp (bez_logowania true) = true, inne platformy = null.
Wynik zapisuje po każdej pozycji, więc przerwany przebieg można wznowić (pomija pozycje z wideo_zyje true/false; null sprawdza ponownie)."""
import json, os, re, sys, time, shutil, urllib.request, urllib.error, urllib.parse
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
for _parent in Path(__file__).resolve().parents:
    _n = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_n / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_n)); break
from film_ustawienia import wczytaj
USTAWIENIA, _ = wczytaj(sys.argv[1:])
P = os.path.join(str(USTAWIENIA['folder_filmu']), '02-research', 'wszystko.jsonl')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'

def get(u, ref=None):
    h = {'User-Agent': UA}
    if ref: h['Referer'] = ref
    with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=20) as r:
        return r.status, r.read().decode('utf-8', 'replace')

def yt(u):
    try:
        _, body = get('https://www.youtube.com/oembed?format=json&url=' + urllib.parse.quote(u, safe=''))
        return True, json.loads(body).get('title')
    except urllib.error.HTTPError as e:
        return (False, None) if e.code in (400, 401, 403, 404) else (None, None)
    except Exception:
        return None, None

BILI_STOP = False  # Bilibili ogranicza IP (412) -> reszta Bilibili = null, ponowić później
def bili(u):
    global BILI_STOP
    if BILI_STOP: return None, None
    m = re.search(r'(BV[0-9A-Za-z]{10})', u); a = re.search(r'/av(\d+)', u)
    if not (m or a): return None, None
    q = f'bvid={m.group(1)}' if m else f'aid={a.group(1)}'
    for proba in range(2):
        try:
            _, body = get('https://api.bilibili.com/x/web-interface/view?' + q, 'https://www.bilibili.com/')
            d = json.loads(body)
            if d.get('code') == 0: return True, d['data'].get('title')
            if d.get('code') in (-404, 62002, 62004, 62012): return False, None
            if d.get('code') == -412: raise urllib.error.HTTPError(u, 412, '', None, None)
            return None, None
        except urllib.error.HTTPError as e:
            if e.code == 412:
                print('412, przerwa 60 s', flush=True); time.sleep(60); continue
            return None, None
        except Exception:
            return None, None
    BILI_STOP = True; print('Bilibili 412 dalej: reszta Bilibili = null (ponów później)', flush=True)
    return None, None

rows = [json.loads(l) for l in open(P, encoding='utf-8')]
if not os.path.exists(P + '.przed-zyje'): shutil.copy(P, P + '.przed-zyje')
def zapisz():
    with open(P, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
from collections import Counter
c = Counter()
for i, r in enumerate(rows):
    if r.get('typ') not in ('wideo', 'wywiad') or r.get('wideo_zyje') is not None: continue
    u = r.get('url') or ''
    if r.get('bez_logowania') is True: r['wideo_zyje'] = True
    elif 'youtube.com' in u or 'youtu.be' in u: r['wideo_zyje'], r['wideo_tytul'] = yt(u); time.sleep(1)
    elif 'bilibili.com' in u or 'b23.tv' in u: r['wideo_zyje'], r['wideo_tytul'] = bili(u); time.sleep(4)
    else: r['wideo_zyje'] = None
    c[r['wideo_zyje']] += 1
    print(i, r['wideo_zyje'], u, flush=True)
    zapisz()
zapisz()
print('wideo_zyje', dict(c))
