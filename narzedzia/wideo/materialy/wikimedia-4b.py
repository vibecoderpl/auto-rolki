"""Krok 4b: pobiera pliki z Commons przez API (iiurlwidth=1920), co najmniej 3 s między rozpoczęciami zapytań, 1920 lub oryginał.
Uzycie: python -I wikimedia-4b.py [id ...]  (domyslnie: wszystkie id commons/upload.wikimedia z mat/alt bez pliku). Wpisuje do meta-4a.json."""
import json, os, re, sys, time, io, urllib.parse, urllib.request, urllib.error
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film_ustawienia import wczytaj
from katalog_4a import katalog
# wspólna biblioteka materiałów (w17): przed pobraniem sprawdzamy, czy źródło już mamy
for _p in Path(__file__).resolve().parents:
    if (_p / "narzedzia-wideo" / "materialy" / "biblioteka.py").is_file():
        sys.path.append(str(_p / "narzedzia-wideo" / "materialy"))
        break
import biblioteka
USTAWIENIA, args = wczytaj(sys.argv[1:])
F = str(USTAWIENIA["folder_filmu"])
OUT = os.path.join(F, "02-research", "pliki")
META = os.path.join(OUT, os.environ.get("META_NAME", "meta-4a.json"))
os.makedirs(OUT, exist_ok=True)
UA = "auto-rolki/1.0 (research script)"
S = json.load(open(os.path.join(F, "04-scenariusz", "sceny.json"), encoding="utf-8"))["sceny"]
P = {p["id"]: p for p in katalog(json.load(open(os.path.join(F, "02-research", "materialy.json"), encoding="utf-8")))}
meta = json.load(open(META, encoding="utf-8")) if os.path.exists(META) else {}


ostatnie = None

def get(u):
    global ostatnie
    if ostatnie is not None:
        time.sleep(max(0, 3 - (time.monotonic() - ostatnie)))
    ostatnie = time.monotonic()
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=15) as response:
        return response.read()


def title_of(url):
    p = urllib.parse.urlparse(url)
    if "commons.wikimedia.org" in p.netloc and "/wiki/" in p.path:
        return urllib.parse.unquote(p.path.split("/wiki/", 1)[1])
    if "upload.wikimedia.org" in p.netloc:
        m = re.match(r"/wikipedia/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/]+)", p.path)
        if m:
            return "File:" + urllib.parse.unquote(m.group(1))
    return None


def info(title):
    api = "https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=url|size|mime&iiurlwidth=1920&titles=" + urllib.parse.quote(title)
    pg = list(json.loads(get(api))["query"]["pages"].values())[0]
    ii = pg.get("imageinfo")
    return ii[0] if ii else None


def members(cat):
    api = "https://commons.wikimedia.org/w/api.php?action=query&format=json&list=categorymembers&cmtype=file&cmlimit=50&cmtitle=" + urllib.parse.quote(cat)
    return [m["title"] for m in json.loads(get(api))["query"]["categorymembers"]]


ids = args
if not ids:
    for x in S:
        for k in ("mat", "alt"):
            i = x[k]
            if i in P and not meta.get(i, {}).get("ok") and title_of(P[i]["url"]) and i not in ids:
                ids.append(i)
print(len(ids), "do pobrania", flush=True)
from PIL import Image
for i in ids:
    if not title_of(P[i]["url"]) or P[i].get("status_4a") == "odrzucone":
        continue
    url = P[i]["url"]
    r = {"ok": False, "url": url}
    lib = biblioteka.obraz(url)
    if lib and lib.suffix.lower() != ".pdf":
        try:
            im = Image.open(lib); im.load()
        except Exception as e:
            print("biblioteka: zły plik, pobieram", i, str(e)[:80], flush=True)
        else:
            ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "GIF": ".gif", "TIFF": ".tif"}.get(im.format, ".img")
            biblioteka.wez(lib, os.path.join(OUT, i + ext))
            meta[i] = {**meta.get(i, {}), "ok": True, "url": url, "plik": i + ext, "w": im.width, "h": im.height,
                       "zrodlo_pliku": str(lib), "nota": "z biblioteki"}
            meta[i].pop("blad", None)
            json.dump(meta, open(META, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
            continue
    try:
        t = title_of(url)
        if t.startswith("Category:"):
            m = [x for x in members(t) if re.search(r"\.(jpe?g|png)$", x, re.I)]
            time.sleep(3)
            r["nota"] = "kategoria, wybrano pierwszy plik: " + (m[0] if m else "?")
            t = m[0]
        ii = info(t)
        if not ii:
            raise RuntimeError("brak imageinfo")
        u = ii.get("thumburl") if ii["width"] > 1920 else ii["url"]
        u = u or ii["url"]
        try:
            data = get(u)
        except urllib.error.HTTPError as error:
            if u == ii["url"] or error.code not in (403, 404, 429):
                raise
            u = ii["url"]
            data = get(u)
        im = Image.open(io.BytesIO(data)); im.load()
        ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "GIF": ".gif", "TIFF": ".tif"}.get(im.format, ".img")
        open(os.path.join(OUT, i + ext), "wb").write(data)
        r.update({"ok": True, "plik": i + ext, "w": im.width, "h": im.height, "zrodlo_pliku": u, "orig": f'{ii["width"]}x{ii["height"]}', "tytul_commons": t})
    except Exception as e:
        r["blad"] = "4b: " + str(e)[:120]
    meta[i] = {**meta.get(i, {}), **r} if r["ok"] else {**meta.get(i, {}), "blad": r["blad"]}
    print("OK " if r["ok"] else "BRAK", i, r.get("w"), r.get("h"), r.get("blad", ""), flush=True)
    json.dump(meta, open(META, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("KONIEC")
