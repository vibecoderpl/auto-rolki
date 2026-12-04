"""Filtr wyników yt-dlp + pobranie transkryptów (bez modelu).
Użycie (python z yt-transkrypcja/.venv): python transkrypty.py 02-research/yt-dlp/wyniki.jsonl 02-research/yt-dlp/transkrypty
Opcje (28.11): --przerwa MIN-MAX (s, losowo przed KAŻDYM pobraniem, też pierwszym; domyślnie 6-14, albo env TRANSKRYPT_PRZERWA),
--bez-whispera (po blokadzie tylko lista). Blokada (429, „Sign in”, IpBlocked) = koniec ponowień, reszta filmów
idzie do Whispera z dźwięku (audio-whisper.py, lokalnie, bez logowania i cookies); gdy blokują też dźwięk, zostaje
lista `do-whispera.txt` obok folderu transkryptów."""
import json, os, re, sys, concurrent.futures as cf
from pathlib import Path
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
sys.path.insert(0, str(Path(__file__).resolve().parent))
from yt_pobieranie import przerwa_z_ustawien, czekaj, czy_blokada
USTAWIENIA, args = wczytaj(sys.argv[1:])
sys.stdout.reconfigure(encoding='utf-8')
_flaga_przerwy = None
if "--przerwa" in args:
    _i = args.index("--przerwa")
    _flaga_przerwy = args[_i + 1] if _i + 1 < len(args) else ""
    del args[_i:_i + 2]
bez_whispera = "--bez-whispera" in args
if bez_whispera:
    args.remove("--bez-whispera")
PRZERWA = przerwa_z_ustawien(_flaga_przerwy)
tylko_filtr = "--tylko-filtr" in args
if tylko_filtr:
    args.remove("--tylko-filtr")
if len(args) != (1 if tylko_filtr else 2):
    raise SystemExit("Użycie: transkrypty.py [--film FOLDER] [--tylko-filtr] WYNIKI [FOLDER_WYJŚCIA]")
src = args[0]
frazy = [re.escape(s) for s in USTAWIENIA.get("slowa_kluczowe", [])]
frazy += [r"\b" + re.escape(s) + r"\b" for s in USTAWIENIA.get("slowa_kluczowe_pelne", [])]
KLUCZ = re.compile("|".join(frazy), re.I)
ZLE = re.compile(r'reaction|react|#shorts|tiktok|ai voice|ai generated|minecraft|fortnite|meme|sigma|motivat', re.I)
items = [json.loads(l) for l in open(src, encoding='utf-8')]
ok = [d for d in items if d.get('dlugosc_s') and 90 <= d['dlugosc_s'] <= 3*3600
      and KLUCZ.search(d.get('tytul') or '') and not ZLE.search(d.get('tytul') or '')]
if tylko_filtr:
    print(json.dumps(ok, ensure_ascii=False))
    sys.exit(0)
outd = args[1]
os.makedirs(outd, exist_ok=True)
print('po filtrze', len(ok), 'z', len(items))
from youtube_transcript_api import YouTubeTranscriptApi
api = YouTubeTranscriptApi()
def st(s):
    s=int(s); h,r=divmod(s,3600); m,s=divmod(r,60); return f'{h}:{m:02}:{s:02}' if h else f'{m}:{s:02}'
def pobierz(d):
    p = os.path.join(outd, d['id'] + '.md')
    if os.path.exists(p): return d['id'], 'jest'
    czekaj(PRZERWA)  # przerwa przed każdym pobraniem, od pierwszego filmu
    try:
        tl = api.list(d['id'])
        try: t = tl.find_transcript(['en'])
        except Exception: t = next(iter(tl))
        seg = t.fetch()
    except Exception as e:
        return d['id'], ('BLOKADA: ' if czy_blokada(type(e).__name__, e) else 'brak: ') + type(e).__name__
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(f"# {d['tytul']}\nkanał: {d['kanal']} | okres: {d['okres']} | {d['url']} | długość {st(d['dlugosc_s'])}\n\n")
        for s in seg: f.write(f'[{st(s.start)}] {s.text}\n')
    return d['id'], 'ok'
res = []  # proces v35: stop przy blokadzie IP, bez ponowień; reszta do Whispera
reszta = []
for i, d in enumerate(ok):
    r = pobierz(d); res.append(r)
    print(i + 1, len(ok), r[0], r[1], flush=True)
    if r[1].startswith('BLOKADA'):
        print('STOP: blokada YouTube, nie ponawiam napisów', flush=True)
        reszta = [x['id'] for x in ok[i:] if not os.path.exists(os.path.join(outd, x['id'] + '.md'))]
        break
json.dump([d for d in ok], open(os.path.join(outd, '..', 'filtr.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if reszta:
    lista = os.path.join(outd, '..', 'do-whispera.txt')
    with open(lista, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(reszta) + '\n')
    print(f'{len(reszta)} filmów do Whispera: {os.path.normpath(lista)}', flush=True)
    if not bez_whispera:
        import subprocess
        kod = subprocess.run([os.environ.get('WHISPER_PYTHON', 'python'),
                              str(Path(__file__).resolve().parent / 'audio-whisper.py'), lista, src, outd,
                              os.path.join(outd, '..', 'audio'), str(USTAWIENIA['yt_dlp']),
                              '--przerwa', '%g-%g' % PRZERWA]).returncode
        if kod == 2:
            print('Dźwięk też zablokowany: lista zostaje w do-whispera.txt, ponów później (audio-whisper.py).', flush=True)
from collections import Counter
print(Counter(r.split(':')[0] for _, r in res))
