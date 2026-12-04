"""Przedłuża utwór, który wygasa przed końcem montażu: w `ciecie` (s) wraca o 8-20 s w miejsce z najbardziej
podobnym przebiegiem uderzeń, z przenikaniem 0,6 s. Wynik: WAV do ciecia + powtórzony fragment.
python -I -X utf8 muzyka_przedluz.py <utwor> <wynik.wav> <ciecie_s>
"""
import subprocess
import sys

import numpy as np

SR = 48000


def przedluz(utwor, ciecie):
    """utwor: float32 (n, 2) przy 48 kHz; ciecie: s, przed początkiem wygaszania, min. 24 s."""
    krok = SR // 100
    mono = utwor[: len(utwor) // krok * krok].mean(1)
    e = np.sqrt((mono.reshape(-1, krok) ** 2).mean(1))
    o = np.maximum(np.diff(e, prepend=e[0]), 0)
    c = round(ciecie * 100)
    wzor = o[c - 400:c]

    def zgodnosc(d):
        x = o[c - d - 400:c - d]
        return np.dot(wzor, x) / (np.linalg.norm(wzor) * np.linalg.norm(x) + 1e-9)

    d = max(range(800, min(2001, c - 400)), key=zgodnosc) / 100
    print(f"muzyka: w {ciecie} s powrót o {d:.2f} s")
    n = int(0.6 * SR)
    i, j = round(ciecie * SR), round((ciecie - d) * SR)
    w = np.linspace(0, np.pi / 2, n, dtype=np.float32)[:, None]
    szew = utwor[i - n:i] * np.cos(w) + utwor[j - n:j] * np.sin(w)
    return np.concatenate([utwor[:i - n], szew, utwor[j:i]])


if __name__ == "__main__":
    src, out, ciecie = sys.argv[1], sys.argv[2], float(sys.argv[3])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    y = przedluz(np.frombuffer(raw, np.float32).reshape(-1, 2), ciecie)
    subprocess.run(["ffmpeg", "-v", "error", "-n", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", out],
                   input=y.astype(np.float32).tobytes(), check=True)
