"""Wydluza probke: kompresja (dzwiek dluzej mocny) + pogłos (naturalne wybrzmienie) do ~6 s.
Uzycie: python wydluz.py wejscie.mp3 wyjscie.mp3 [dlugosc_s=6] [poglos_s=3.2] [mokry=0.45]"""
import subprocess, sys, numpy as np
from scipy.signal import fftconvolve
we, wy = sys.argv[1], sys.argv[2]
DL = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
RT = float(sys.argv[4]) if len(sys.argv) > 4 else 3.2
MOK = float(sys.argv[5]) if len(sys.argv) > 5 else 0.45
SR = 48000
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", we, "-af",
                      "acompressor=threshold=0.06:ratio=8:attack=8:release=1500:makeup=5",
                      "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
x = np.vstack([x, np.zeros((int(DL * SR) - len(x) if len(x) < DL * SR else 0, 2))])
rng = np.random.default_rng(7)
n = int(RT * SR); t = np.arange(n) / SR
ir = rng.standard_normal((n, 2)) * np.exp(-6.9 * t / RT)[:, None]       # -60 dB po RT
ir[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]
ir /= np.sqrt((ir ** 2).sum(0))
mok = np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1)
y = (1 - MOK) * x + MOK * mok * 2.2
y = y[:int(DL * SR)]
f = int(0.3 * SR); y[-f:] *= np.linspace(1, 0, f)[:, None]
y /= np.abs(y).max() / 0.9
p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-af", "loudnorm=I=-14:TP=-1:LRA=11", "-ar", str(SR), "-b:a", "192k", wy],
                   input=y.astype(np.float32).tobytes())
