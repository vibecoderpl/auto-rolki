"""Klipy, których nie dało się pobrać fragmentem: pobiera cały film (do 1080p, wymaga deno, jeden plik na wideo) i wycina scenę ffmpeg.
Czyta 04-scenariusz/sceny.json (pola wideo z &t=, czas), pomija istniejące 05-timeline/klipy/<nr>.mp4. Przerwa 20 s między pobraniami.
Użycie (z folderu film): python -I klipy-calosc.py"""
import json, os, re, subprocess, sys, time, glob
WYS = os.environ.get('KLIPY_H', '1080')  # wysokosc pobierania (kubica 27.11: 360 do podgladu)
PAUZA = int(os.environ.get('KLIPY_PAUZA', '20'))  # przerwa miedzy filmami, s
CZEKAJ = int(os.environ.get('KLIPY_CZEKAJ', '0'))  # przy blokadzie: czekaj N s i ponow, maks. KLIPY_PROBY razy
PROBY = int(os.environ.get('KLIPY_PROBY', '4'))
from pathlib import Path
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
# wspólna biblioteka materiałów (w17): przed pobraniem sprawdzamy, czy źródło już mamy
for _p in Path(__file__).resolve().parents:
    if (_p / "narzedzia-wideo" / "materialy" / "biblioteka.py").is_file():
        sys.path.append(str(_p / "narzedzia-wideo" / "materialy"))
        break
import biblioteka
USTAWIENIA, args = wczytaj(sys.argv[1:])
# yt-dlp potrzebuje silnika JS (deno), inaczej YouTube daje tylko część formatów (22.11)
_d = glob.glob(os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\WinGet\Packages\DenoLand.Deno*'))
if _d: os.environ['PATH'] = _d[0] + os.pathsep + os.environ['PATH']
sys.stdout.reconfigure(encoding='utf-8')
YT = str(USTAWIENIA["yt_dlp"])
FILM = USTAWIENIA["folder_filmu"]
K = FILM / '05-timeline/klipy'; C = os.path.join(K, 'calosc'); os.makedirs(C, exist_ok=True)
S = json.load(open(FILM / '04-scenariusz/sceny.json', encoding='utf-8'))['sceny']
def pobierz(v, src):
    """True, gdy plik jest. Blokada YouTube: czeka CZEKAJ s i ponawia (maks. PROBY)."""
    for proba in range(PROBY + 1):
        r = subprocess.run([YT, '--ignore-config', '--no-playlist', '--retries', '0', '--extractor-retries', '0', '--socket-timeout', '20', '-f', f'bv*[height<={WYS}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={WYS}]+ba/b[height<={WYS}]/b', '--merge-output-format', 'mp4', '-o', src, f'https://www.youtube.com/watch?v={v}'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=1800)
        if os.path.exists(src):
            time.sleep(PAUZA)
            return True
        blad = (r.stderr or "").strip()
        print("BRAK", v, blad[-400:].replace(chr(10), " "), flush=True)
        if re.search(r"429|sign in|not a bot|captcha|too many requests", blad, re.I):
            if CZEKAJ and proba < PROBY:
                print(f"blokada YouTube, czekam {CZEKAJ} s (proba {proba + 1}/{PROBY})", flush=True)
                time.sleep(CZEKAJ)
                continue
            print("STOP: blokada YouTube", flush=True)
            return None
        time.sleep(PAUZA)
        return False
    return None


# zadania: (nr, url z &t=, czas, wyjscie); pole wideo = klip ze sceny, tlo_wideo = nagranie jako tlo (czas z tlo_czas)
ZAD = []
for s in S:
    if s.get('wideo'):
        ZAD.append((s['nr'], s['wideo'], float(s.get('czas') or 10) + 4, s['nr'] + '.mp4'))
    if s.get('tlo_wideo'):
        ZAD.append((s['nr'], s['tlo_wideo'], float(s.get('tlo_czas') or 12) + 2, s['nr'] + '-tlo.mp4'))
stop = False
for nr, w, d, nazwa in ZAD:
    out = os.path.join(K, nazwa)
    if os.path.exists(out): continue
    v = re.search(r'(?:v=|youtu\.be/)([\w-]{11})', w).group(1); t = int(re.search(r'[?&]t=(\d+)', w).group(1))
    src = os.path.join(C, v + '.mp4')
    if not os.path.exists(src):
        lib = biblioteka.wideo(f'https://www.youtube.com/watch?v={v}', int(WYS))
        if lib:
            biblioteka.wez(lib, src)
    if not os.path.exists(src):
        if stop: continue
        ok = pobierz(v, src)
        if ok is None:
            stop = True
            continue
        if not ok: continue
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(max(0, t - 2)), '-i', src, '-t', str(d), '-c:v', 'libx264', '-preset', 'veryfast', '-c:a', 'aac', out])
    print('OK' if os.path.exists(out) else 'BLAD CIECIA', nr, v, t, flush=True)
print('KONIEC')
