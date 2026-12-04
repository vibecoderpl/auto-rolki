"""Własne efekty kreskówkowe (synteza, bez licencji obcych): pop, whoosh, boing, stuk, ding, flip.
python sfx-synteza.py <folder_wyjscia>"""
import sys, os, wave
import numpy as np
SR = 48000; rng = np.random.default_rng(7)
def zapisz(p, x):
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    with wave.open(p, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
def t(d): return np.arange(int(d * SR)) / SR
def pop():
    s = t(0.09); f = 900 * np.exp(-s * 30) + 250; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-s * 45)
def whoosh(d=0.35):
    s = t(d); n = rng.normal(size=len(s)); env = np.sin(np.pi * s / d) ** 2
    from numpy.fft import rfft, irfft
    X = rfft(n); fr = np.fft.rfftfreq(len(n), 1 / SR); X *= np.exp(-((fr - 1800) / 1500) ** 2); return irfft(X, len(n)) * env
def boing():
    s = t(0.5); f = 180 + 140 * np.sin(2 * np.pi * 11 * s) * np.exp(-s * 5); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-s * 6)
def stuk():
    s = t(0.25); return (np.sin(2 * np.pi * 70 * s) * 1.0 + rng.normal(size=len(s)) * 0.3 * np.exp(-s * 60)) * np.exp(-s * 18)
def ding():
    s = t(0.8); return sum(np.sin(2 * np.pi * f * s) * a for f, a in ((1320, 1), (2640, 0.4), (3960, 0.15))) * np.exp(-s * 6)
def flip():
    return np.concatenate([whoosh(0.18), np.zeros(int(0.02 * SR)), pop()[:int(0.06 * SR)] * 0.6])
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for n, fn in dict(pop=pop, whoosh=whoosh, boing=boing, stuk=stuk, ding=ding, flip=flip).items(): zapisz(os.path.join(out, n + '.wav'), fn())
print('OK', out)
