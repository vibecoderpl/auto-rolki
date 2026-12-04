"""Krok 1-2b: szuka powtórek po treści obrazu (dHash 16x16), nie po URL-u.
Użycie: python -I powtorki.py wyjscie.json folder1 [folder2 ...]
Wynik: lista par {a, b, odl, rozm_a, rozm_b}; odl <= 20 z 256 bitów = prawie na pewno ten sam kadr."""
import json, os, sys
from PIL import Image
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film_ustawienia import wczytaj
from katalog_4a import katalog
sys.stdout.reconfigure(encoding="utf-8")
if "--wybrane" in sys.argv:
    ustawienia, args = wczytaj(sys.argv[1:])
    film = ustawienia["folder_filmu"]
    out, = [arg for arg in args if arg != "--wybrane"]
    sceny = json.loads((film / "04-scenariusz/sceny.json").read_text(encoding="utf-8"))["sceny"]
    ids = {s.get(k) for s in sceny for k in ("mat", "alt")}
    mat = katalog(json.loads((film / "02-research/materialy.json").read_text(encoding="utf-8")))
    pliki = [film / x["plik"] for x in mat if x["id"] in ids and x.get("plik")]
else:
    out, *dirs = sys.argv[1:]
    pliki = [p for d in dirs for p in sorted(Path(d).iterdir())]

def dhash(path, n=16):
    im = Image.open(path)
    im.seek(0)
    im = im.convert("L").resize((n + 1, n), Image.LANCZOS)
    px = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
    return sum(1 << i for i, (a, b) in enumerate((px[r * (n + 1) + c], px[r * (n + 1) + c + 1]) for r in range(n) for c in range(n)) if a > b)

H = []
for path in sorted(set(pliki)):
    if not path.is_file() or path.suffix.lower() in {".json", ".md", ".txt", ".pdf"}:
        continue
    try:
        with Image.open(path) as im:
            size = f"{im.width}x{im.height}"
        H.append((path.parent.name + "/" + path.name, dhash(path), size))
    except (OSError, ValueError) as error:
        print("pomijam", path.name, str(error)[:50])
pary = []
for i in range(len(H)):
    for j in range(i + 1, len(H)):
        o = bin(H[i][1] ^ H[j][1]).count("1")
        if o <= 20:
            pary.append({"a": H[i][0], "b": H[j][0], "odl": o, "rozm_a": H[i][2], "rozm_b": H[j][2]})
json.dump(sorted(pary, key=lambda p: p["odl"]), open(out, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print(len(H), "obrazów,", len(pary), "par podobnych")
for p in pary:
    print(p["odl"], p["a"], p["rozm_a"], "<->", p["b"], p["rozm_b"])
