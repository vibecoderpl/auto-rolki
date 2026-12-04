"""yt-dlp: wyszukiwanie po hasłach (bez modelu). Użycie: python ytszukaj.py hasla.txt wynik.jsonl [n_na_haslo]
Każda linia hasla.txt: <okres>\t<hasło>. Wynik: jedna linia JSON na film (bez powtórek)."""
import sys, json, subprocess
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from pathlib import Path
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
USTAWIENIA, args = wczytaj(sys.argv[1:])
YTDLP = str(USTAWIENIA["yt_dlp"])
src, out = args[0], args[1]
n = int(args[2]) if len(args) > 2 else 8
seen = {}
for line in open(src, encoding='utf-8'):
    line = line.strip()
    if not line or '\t' not in line: continue
    okres, haslo = line.split('\t', 1)
    bili = haslo.startswith('bili:')
    zapytanie = f"bilisearch{n}:{haslo[5:].strip()}" if bili else f"ytsearch{n}:{haslo}"
    opcje = ["-j", "--no-warnings", "--ignore-errors"] if bili else ["--flat-playlist", "-j", "--no-warnings"]
    r = subprocess.run([YTDLP, zapytanie, *opcje],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    for l in r.stdout.splitlines():
        try: d = json.loads(l)
        except Exception: continue
        vid = d.get('id')
        if not vid: continue
        if vid in seen:
            seen[vid]['hasla'].append(haslo); continue
        seen[vid] = {"okres": okres, "id": vid, "url": (d.get('webpage_url') if bili else f"https://www.youtube.com/watch?v={vid}"),
                     "platforma": "bilibili" if bili else "youtube",
                     "tytul": d.get('title'), "kanal": d.get('channel') or d.get('uploader'),
                     "dlugosc_s": d.get('duration'), "wyswietlenia": d.get('view_count'), "hasla": [haslo]}
    print(okres, haslo, len(seen), flush=True)
with open(out, 'w', encoding='utf-8') as f:
    for v in seen.values(): f.write(json.dumps(v, ensure_ascii=False) + '\n')
print('razem', len(seen))
