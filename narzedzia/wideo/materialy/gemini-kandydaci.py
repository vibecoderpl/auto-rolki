"""Krok 4b: wczytuje wynik.md z Gemini (braki-4b), dopisuje pozycje g4b-NNN do materialy.json i pobiera pliki spoza Wikimedii
(Wikimedie pobiera wikimedia-4b.py). Zapisuje 02-research/braki-4b/okres-1/mapa.json (scena -> id). Uzycie: python -I gemini-4b.py [folder_wzgledem_film] [prefiks_id]"""
import json, os, sys, io, time, urllib.parse, urllib.request
from pathlib import Path
# wspólna biblioteka materiałów (w17): przed pobraniem sprawdzamy, czy źródło już mamy
for _p in Path(__file__).resolve().parents:
    if (_p / "narzedzia-wideo" / "materialy" / "biblioteka.py").is_file():
        sys.path.append(str(_p / "narzedzia-wideo" / "materialy"))
        break
import biblioteka
sys.stdout.reconfigure(encoding="utf-8")
F = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(F, sys.argv[1]) if len(sys.argv) > 1 else os.path.join(F, "02-research", "braki-4b", "okres-1")
PRE = sys.argv[2] if len(sys.argv) > 2 else "g4b"
MJ = os.path.join(F, "02-research", "materialy.json")
OUT = os.path.join(F, "02-research", "pliki")
META = os.path.join(OUT, "meta-4b.json")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
M = json.load(open(MJ, encoding="utf-8"))
meta = json.load(open(META, encoding="utf-8")) if os.path.exists(META) else {}
L = [json.loads(l) for l in open(os.path.join(D, "wynik.md"), encoding="utf-8").read().splitlines() if l.startswith("{")]
byurl = {p["url"]: p["id"] for p in M["pozycje"] if p["id"].startswith(PRE + "-")}
mapa = {}
n = len(byurl)
for x in L:
    u = x["url"]
    if u not in byurl:
        n += 1
        i = f"{PRE}-{n:03d}"
        byurl[u] = i
        M["pozycje"].append({"okres": "braki", "typ": "zdjecie", "opis": x["opis"], "data": x.get("data"), "url": u, "autor": x.get("autor"), "link": "NIEZNANY", "kto": "[G]", "narzedzia": ["gemini-4b"], "id": i, "wymiary_gemini": x.get("wymiary")})
    mapa.setdefault(x["scena"], []).append(byurl[u])
json.dump(M, open(MJ, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump(mapa, open(os.path.join(D, "mapa.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
from PIL import Image
for p in M["pozycje"]:
    i = p["id"]
    if not i.startswith(PRE + "-") or meta.get(i, {}).get("ok"):
        continue
    u = p["url"]
    if "wikimedia.org" in u:
        continue
    lib = biblioteka.obraz(u)
    if lib and lib.suffix.lower() != ".pdf":
        try:
            im = Image.open(lib); im.load()
        except Exception as e:
            print("biblioteka: zły plik, pobieram", i, str(e)[:80], flush=True)
        else:
            ext = {"JPEG": ".jpg", "PNG": ".png", "GIF": ".gif", "WEBP": ".webp"}.get(im.format, ".img")
            biblioteka.wez(lib, os.path.join(OUT, i + ext))
            meta[i] = {"ok": True, "url": u, "plik": i + ext, "w": im.width, "h": im.height, "zrodlo_pliku": str(lib), "nota": "z biblioteki"}
            json.dump(meta, open(META, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
            continue
    try:
        time.sleep(1.2)
        h = urllib.parse.urlparse(u)
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA, "Referer": f"{h.scheme}://{h.netloc}/", "Accept": "image/*,*/*"}), timeout=60)
        data = r.read()
        im = Image.open(io.BytesIO(data)); im.load()
        ext = {"JPEG": ".jpg", "PNG": ".png", "GIF": ".gif", "WEBP": ".webp"}.get(im.format, ".img")
        open(os.path.join(OUT, i + ext), "wb").write(data)
        meta[i] = {"ok": True, "url": u, "plik": i + ext, "w": im.width, "h": im.height, "zrodlo_pliku": u}
        print("OK ", i, h.netloc, im.width, im.height, flush=True)
    except Exception as e:
        meta[i] = {"ok": False, "url": u, "blad": str(e)[:100]}
        print("BRAK", i, u[:80], str(e)[:80], flush=True)
    json.dump(meta, open(META, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("KONIEC")
