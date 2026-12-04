"""Arkusz z gotowego filmu 25 fps. Jedna próbka na 35 klatek (1,4 s)."""
from fonty import sciezka as _font  # czcionki bez ścieżek Windows (render/fonty.py)
import argparse
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, STOPKA = 384, 216, 21
KROK = 35
FONT = ImageFont.truetype(_font("segoeui.ttf"), 15)


def arkusz(klatki, przesuniecie, kolumny):
    wiersze = (len(klatki) + kolumny - 1) // kolumny
    obraz = Image.new("RGB", (kolumny * W, wiersze * (H + STOPKA)), "#14171d")
    draw = ImageDraw.Draw(obraz)
    for j, klatka in enumerate(klatki):
        x, y = j % kolumny * W, j // kolumny * (H + STOPKA)
        obraz.paste(klatka, (x, y))
        t = (przesuniecie + j) * KROK / 25
        draw.text((x + 8, y + H), f"{int(t // 60):02d}:{t % 60:04.1f}", fill="#f1f0eb", font=FONT)
    return obraz


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mp4", type=Path)
    ap.add_argument("wyjscie", type=Path)
    a = ap.parse_args()
    if a.wyjscie.exists():
        raise SystemExit(f"Zachowaj istniejący arkusz przed nowym zapisem: {a.wyjscie}")
    filtr = f"select=not(mod(n\\,{KROK})),scale={W}:{H}:flags=area"
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(a.mp4), "-map", "0:v:0", "-vf", filtr,
                        "-fps_mode", "passthrough", "-c:v", "rawvideo", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                       capture_output=True, check=True)
    krok = W * H * 3
    obrazy = [Image.frombytes("RGB", (W, H), r.stdout[i:i+krok])
              for i in range(0, len(r.stdout), krok)]
    arkusz(obrazy, 0, 8).save(a.wyjscie, quality=91, subsampling=0)
    folder = a.wyjscie.with_name(a.wyjscie.stem + "-strony")
    folder.mkdir()
    for a in range(0, len(obrazy), 20):
        arkusz(obrazy[a:a+20], a, 5).save(folder / f"{a//20+1:02d}.jpg", quality=89)
    print(f"{len(obrazy)} klatek co {KROK / 25:.1f} s")


if __name__ == "__main__":
    main()
