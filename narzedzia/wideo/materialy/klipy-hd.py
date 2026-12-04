"""Podmiana klipów na wersje w najlepszej jakości (do 1080p), z tym samym fragmentem co obecny klip.
Dla każdego 05-timeline/klipy/<nr>.mp4: pobiera cały film (bv*[height<=1080]) do klipy/calosc-hd/,
szuka dokładnego miejsca obecnego klipu korelacją dźwięku (okno ±60 s wokół &t=), wycina ten sam odcinek
na GPU (h264_amf) do klipy/hd/<nr>.mp4. Obecnych plików nie rusza. Raport: klipy/hd/raport.json.
Użycie (z folderu film): python -I klipy-hd.py [nr ...]"""
import json, os, re, subprocess, sys, time, glob
from pathlib import Path
import numpy as np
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
_d = glob.glob(os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\WinGet\Packages\DenoLand.Deno*'))
if _d: os.environ['PATH'] = _d[0] + os.pathsep + os.environ['PATH']
sys.stdout.reconfigure(encoding='utf-8')
YT = str(USTAWIENIA["yt_dlp"]); FILM = USTAWIENIA["folder_filmu"]
K = FILM / '05-timeline/klipy'; C = K / 'calosc-hd'; H = K / 'hd'
C.mkdir(exist_ok=True); H.mkdir(exist_ok=True)
SR = 8000
S = {s['nr']: s for s in json.load(open(FILM / '04-scenariusz/sceny.json', encoding='utf-8'))['sceny'] if s.get('wideo')}
wybrane = [a for a in args if not a.startswith('-')] or sorted(p.stem for p in K.glob('*.mp4'))
raport_p = H / 'raport.json'
raport = json.load(open(raport_p, encoding='utf-8')) if raport_p.exists() else {}


def audio(p, ss=None, t=None):
    cmd = ['ffmpeg', '-v', 'error']
    if ss is not None: cmd += ['-ss', str(ss)]
    if t is not None: cmd += ['-t', str(t)]
    cmd += ['-i', str(p), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, dtype='<f4')


def dlugosc(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)],
                                capture_output=True, text=True).stdout)


def rozdz(p):
    return subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(p)],
                          capture_output=True, text=True).stdout.strip()


for nr in wybrane:
    stary = K / f'{nr}.mp4'; nowy = H / f'{nr}.mp4'
    if nowy.exists() or nr not in S or not stary.exists():
        if nr not in S: print('POMIJAM (brak w sceny.json)', nr, flush=True)
        continue
    w = S[nr]['wideo']
    v = re.search(r'(?:v=|youtu\.be/)([\w-]{11})', w).group(1)
    t = int((re.search(r'[?&]t=(\d+)', w) or re.search(r'()', '0')).group(1) or 0)
    src = C / f'{v}.mp4'
    if not src.exists():
        lib = biblioteka.wideo(f'https://www.youtube.com/watch?v={v}', 1080)
        if lib:
            biblioteka.wez(lib, src)
    if not src.exists():
        r = subprocess.run([YT, '--ignore-config', '--no-playlist', '--retries', '3', '--socket-timeout', '30',
                            '-f', 'bv*[height<=1080][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]/b',
                            '--merge-output-format', 'mp4', '-o', str(src), f'https://www.youtube.com/watch?v={v}'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=3600)
        if not src.exists():
            blad = (r.stderr or '').strip()
            print('BRAK', nr, v, blad[-400:].replace('\n', ' '), flush=True)
            if re.search(r'429|sign in|not a bot|captcha|too many requests', blad, re.I):
                print('STOP: blokada YouTube', flush=True); break
            time.sleep(20); continue
        time.sleep(20)
    d = dlugosc(stary)
    a_stary = audio(stary)
    okno0 = max(0, t - 60)
    a_src = audio(src, okno0, 120 + d)
    # korelacja przez FFT
    n = 1 << int(np.ceil(np.log2(len(a_src) + len(a_stary))))
    kor = np.fft.irfft(np.fft.rfft(a_src, n) * np.conj(np.fft.rfft(a_stary, n)), n)[:len(a_src) - len(a_stary) + 1]
    norma = np.sqrt(np.convolve(a_src ** 2, np.ones(len(a_stary)), 'valid')) * np.linalg.norm(a_stary) + 1e-9
    kn = kor / norma
    i = int(np.argmax(kn)); start = okno0 + i / SR; pewnosc = float(kn[i])
    if pewnosc < 0.5:
        print('NIEPEWNE', nr, v, f'start {start:.2f}', f'kor {pewnosc:.2f}', '(nie wycinam)', flush=True)
        raport[nr] = {'wideo': v, 'start': round(start, 3), 'korelacja': round(pewnosc, 3), 'status': 'niepewne'}
        continue
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{start:.3f}', '-i', str(src), '-t', f'{d:.3f}',
                    '-c:v', 'h264_amf', '-quality', 'quality', '-rc', 'cqp', '-qp_i', '18', '-qp_p', '20',
                    '-c:a', 'aac', '-b:a', '192k', str(nowy)])
    ok = nowy.exists()
    raport[nr] = {'wideo': v, 'start': round(start, 3), 'dlugosc': round(d, 3), 'korelacja': round(pewnosc, 3),
                  'stara': rozdz(stary), 'nowa': rozdz(nowy) if ok else None, 'status': 'ok' if ok else 'blad ciecia'}
    print('OK' if ok else 'BLAD CIECIA', nr, v, raport[nr]['nowa'], f'kor {pewnosc:.2f}', flush=True)
    json.dump(raport, open(raport_p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump(raport, open(raport_p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('KONIEC')
