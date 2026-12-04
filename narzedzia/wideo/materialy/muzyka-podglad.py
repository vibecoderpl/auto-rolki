"""Podgląd muzyki do odsłuchu przez Gemini: z każdego MP3 3 fragmenty po 20 s (początek, środek, koniec) sklejone w 60 s
+ pomiar głośności (LUFS, zakres, szczyty) ffmpeg. Dzieli na porcje po N plików (folder porcja-K).
Użycie: python -I muzyka-podglad.py <folder_mp3> <folder_wyjścia> [N=10]"""
import json, os, re, subprocess, sys, glob
src, out = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 10
pl = sorted(glob.glob(os.path.join(src, '*.mp3'))); meta = {}
for k, p in enumerate(pl):
    d = os.path.join(out, f'porcja-{k // N + 1}'); os.makedirs(d, exist_ok=True)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)
    starts = [min(5, dur * .05), dur / 2 - 10, max(0, dur - 25)]
    o = os.path.join(d, os.path.basename(p))
    flt = ''.join(f'[0:a]atrim={s:.1f}:{s + 20:.1f},asetpts=PTS-STARTPTS[a{i}];' for i, s in enumerate(starts)) + '[a0][a1][a2]concat=n=3:v=0:a=1[o]'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', p, '-filter_complex', flt, '-map', '[o]', '-b:a', '128k', o])
    r = subprocess.run(['ffmpeg', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, errors='replace').stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', r); LRA = re.findall(r'LRA:\s+([\d.]+) LU', r)
    meta[os.path.basename(p)] = {'dlugosc_s': round(dur), 'lufs': float(I[-1]) if I else None, 'zakres_LU': float(LRA[-1]) if LRA else None, 'porcja': k // N + 1}
json.dump(meta, open(os.path.join(out, 'pomiar.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print(len(pl), 'plików,', (len(pl) - 1) // N + 1, 'porcji')
