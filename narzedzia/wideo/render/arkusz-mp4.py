"""Arkusze kontrolne z GOTOWEGO pliku wideo (W7): klatka co `krok` s, siatka 4x4, czas na każdej klatce.
python arkusz-mp4.py <plik.mp4> <folder_wyjscia> [krok=2] [prefiks=ark]
Zapisuje <folder>/<prefiks>-NN.jpg. Bez przeliczania klatek silnikiem (szybkie, ffmpeg)."""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

plik, out = Path(sys.argv[1]), Path(sys.argv[2])
krok = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
pref = sys.argv[4] if len(sys.argv) > 4 else "ark"
out.mkdir(parents=True, exist_ok=True)
W, H, KOL, WIER = 480, 270, 4, 4
try:
    font = ImageFont.truetype("arial.ttf", 26)
except OSError:
    font = ImageFont.load_default()
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(plik), "-vf", f"fps=1/{krok},scale={W}:{H}",
                    str(Path(tmp) / "k%05d.jpg")], check=True)
    kl = sorted(Path(tmp).glob("k*.jpg"))
    na = KOL * WIER
    for a in range(0, len(kl), na):
        ark = Image.new("RGB", (W * KOL, H * WIER), (0, 0, 0))
        for j, p in enumerate(kl[a:a + na]):
            im = Image.open(p).convert("RGB")
            t = (a + j) * krok
            ImageDraw.Draw(im).text((8, H - 34), f"{int(t // 60)}:{t % 60:04.1f}", font=font, fill=(255, 255, 0),
                                    stroke_width=2, stroke_fill=(0, 0, 0))
            ark.paste(im, ((j % KOL) * W, (j // KOL) * H))
        ark.save(out / f"{pref}-{a // na + 1:02d}.jpg", quality=85)
    print(f"{len(kl)} klatek, {(len(kl) + na - 1) // na} arkuszy -> {out}")
