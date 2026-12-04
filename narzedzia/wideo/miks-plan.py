"""Miks dźwięku według planu (W11): muzyka przyciszana pod głosem, głosy, efekty; potem dźwięk do wideo.
python miks-plan.py <plan-dzwieku.json> <wideo_bez_dzwieku.mp4> <wynik.mp4>
plan: {"dl": 24.0,
       "muzyka": {"plik": "...mp3", "start": 0.0, "g": 0.55, "pod_glosem": 0.16, "wyciszenie_koniec": 0.0},
       "glosy":   [{"t": 1.5, "plik": "glosy/01-gpt.mp3", "g": 1.0}],
       "efekty":  [{"t": 0.0, "plik": "sfx/whoosh.wav", "g": 0.5}]}
Ścieżki względne liczone od folderu planu. Kontrola: wypisuje głośność co sekundę (RMS dB) i szczyt.
"""
import sys, os, json, subprocess, io, wave
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
SR = 48000


def wczytaj(p, start=0.0, dl=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(start), '-i', p]
    if dl: cmd += ['-t', str(dl)]
    raw = subprocess.run(cmd + ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def dodaj(buf, x, t, g):
    i = int(t * SR); j = min(len(buf), i + len(x))
    if j > i: buf[i:j] += x[:j - i] * g


def main():
    plan_p, wideo, wynik = sys.argv[1:4]
    base = os.path.dirname(os.path.abspath(plan_p)); P = json.load(open(plan_p, encoding='utf-8'))
    R = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    n = int(P['dl'] * SR)
    glos = np.zeros((n, 2), np.float32); efekty = np.zeros((n, 2), np.float32)
    for g in P.get('glosy', []): dodaj(glos, wczytaj(R(g['plik'])), g['t'], g.get('g', 1.0))
    for e in P.get('efekty', []): dodaj(efekty, wczytaj(R(e['plik'])), e['t'], e.get('g', 0.5))
    M = P['muzyka']; muz = np.zeros((n, 2), np.float32)
    dodaj(muz, wczytaj(R(M['plik']), M.get('start', 0.0), P['dl']), 0.0, 1.0)
    # przyciszanie: obwiednia głosu (atak 40 ms, puszczenie 350 ms)
    env = np.abs(glos).max(1); okno = int(0.02 * SR)
    env = np.convolve(env, np.ones(okno) / okno, 'same') > 0.01
    gain = np.where(env, M.get('pod_glosem', 0.16), M.get('g', 0.55)).astype(np.float32)
    a, r = np.exp(-1 / (0.04 * SR)), np.exp(-1 / (0.35 * SR)); out = np.empty_like(gain); s = gain[0]
    for i in range(n):
        c = a if gain[i] < s else r; s = c * s + (1 - c) * gain[i]; out[i] = s
    wk = M.get('wyciszenie_koniec', 0.0)
    if wk: out[-int(wk * SR):] *= np.linspace(1, 0, int(wk * SR))
    miks = glos + efekty + muz * out[:, None]
    szczyt = np.abs(miks).max()
    if szczyt > 0.95: miks *= 0.95 / szczyt
    for s in range(int(P['dl'])):
        x = miks[s * SR:(s + 1) * SR]; print(f'{s:>3}s {20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9):6.1f} dB')
    print(f'szczyt przed limitem {szczyt:.2f}')
    wav = os.path.splitext(wynik)[0] + '.wav'
    with wave.open(wav, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(miks, -1, 1) * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wideo, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', wynik], check=True)
    print('OK', wynik)


if __name__ == '__main__':
    main()
