"""Arkusz kontrolny co `krok` s (v4: sprawdzenie tempa i warstw). python arkusz.py <rozdz> <od> <do> [krok] [plik.jpg]"""
import os
import sys
from multiprocessing import Pool

if __name__ == "__main__":
    os.environ["ARKUSZ"] = "|".join(sys.argv[1:])
_A = os.environ["ARKUSZ"].split("|")
ROZ, OD, DO = _A[0], float(_A[1]), float(_A[2])
KROK = float(_A[3]) if len(_A) > 3 else 1.0
OUT = _A[4] if len(_A) > 4 else "arkusz.jpg"
sys.argv = ["film.py", ROZ]
import film as F  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402


def kl(t):
    im = Image.fromarray(F.klatka(int(round(t * F.FPS)))).resize((640, 360))
    ImageDraw.Draw(im).text((8, 320), f"{t:.1f}s", font=ImageFont.truetype(F.FONT, 30), fill=(255, 255, 0))
    return im


if __name__ == "__main__":
    ts, t = [], OD
    while t < DO:
        ts.append(t)
        t += KROK
    with Pool(int(os.environ.get("FILM_PROC", 8))) as p:
        kaf = p.map(kl, ts)
    ark = Image.new("RGB", (640 * 4, 360 * ((len(kaf) + 3) // 4)))
    for j, k in enumerate(kaf):
        ark.paste(k, ((j % 4) * 640, (j // 4) * 360))
    ark.save(OUT, quality=80)
    print(OUT, len(kaf))
