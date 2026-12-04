"""Porównuje dwie rolki (przed / po): długość, różnica klatek co 1 s, arkusz klatek.

python checks/compare.py przed.mp4 po.mp4 --out folder   -> folder/porownanie.md, folder/arkusz.png
Tylko informuje: zmiana obrazu po ulepszeniu jest oczekiwana. Kod wyjścia 1 tylko, gdy pliku nie da się odczytać.
CI uruchamia ten plik z gałęzi bazowej, więc PR nie może go podmienić.
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TW, TH = 108, 192


def probe(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(p)],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def frames(p, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", f"fps=1,scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def psnr(a, b):
    mse = float(np.mean((a.astype(np.float32) - b.astype(np.float32)) ** 2))
    return 99.0 if mse == 0 else 10 * math.log10(255 ** 2 / mse)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    try:
        pb, pa = probe(a.before), probe(a.after)
    except subprocess.CalledProcessError as e:
        print(f"Nie mogę odczytać pliku: {e}", file=sys.stderr)
        return 1
    db, da = float(pb["format"]["duration"]), float(pa["format"]["duration"])
    fb, fa = frames(a.before, TW, TH), frames(a.after, TW, TH)
    n = min(len(fb), len(fa))
    per = [psnr(fb[i], fa[i]) for i in range(n)]
    changed = [i for i, v in enumerate(per) if v < 35]
    sheet = Image.new("RGB", (max(len(fb), len(fa)) * TW, TH * 2), (0, 0, 0))
    for row, fr in enumerate((fb, fa)):
        for i, f in enumerate(fr):
            sheet.paste(Image.fromarray(f), (i * TW, row * TH))
    sheet.save(out / "arkusz.png")
    verdict = "bez zmian w obrazie" if not changed else f"obraz zmieniony w {len(changed)} z {n} s: {changed[:12]}"
    md = "\n".join([
        "### Próbka: przed / po",
        "",
        "| | przed | po |",
        "|---|---|---|",
        f"| długość | {db:.2f} s | {da:.2f} s |",
        f"| rozmiar | {int(pb['format']['size']) // 1024} KB | {int(pa['format']['size']) // 1024} KB |",
        "",
        f"Średni PSNR klatek co 1 s: {np.mean(per):.1f} dB (≥35 dB = praktycznie bez zmian). Wynik: {verdict}.",
        "",
        "Arkusz klatek (góra: przed, dół: po): `arkusz.png` w artefaktach CI albo w `praca/porownanie/`.",
    ])
    (out / "porownanie.md").write_text(md + "\n", encoding="utf-8", newline="\n")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
