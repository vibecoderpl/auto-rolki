"""Krok 4a: pobiera mat+alt ze sceny.json do 02-research/pliki/<id>.<ext>. Uzycie: python -I pobierz-4a.py [id ...]
Hosty rownolegle, w obrebie hosta po kolei z przerwa. Meta: 02-research/pliki/meta-4a.json"""
import json, os, re, sys, time, io, urllib.parse, urllib.request, threading, collections
from concurrent.futures import ThreadPoolExecutor
from html import unescape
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
os.makedirs(OUT, exist_ok=True)
META = os.path.join(OUT, os.environ.get("META_NAME", "meta-4a.json"))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
sc = json.load(open(os.path.join(F, "04-scenariusz", "sceny.json"), encoding="utf-8"))["sceny"]
P = {p["id"]: p for p in katalog(json.load(open(os.path.join(F, "02-research", "materialy.json"), encoding="utf-8")))}
ids = []
for x in sc:
    for k in ("mat", "alt"):
        if x[k] and x[k] in P and x[k] not in ids:
            ids.append(x[k])
if args:
    ids = args
meta = json.load(open(META, encoding="utf-8")) if os.path.exists(META) else {}
WATERMARK_HOSTS = ("gettyimages", "alamy", "shutterstock", "imago-images", "apimages")
lock = threading.Lock()
hostlock = collections.defaultdict(threading.Lock)


def get(url, ref=None, timeout=15):
    source = urllib.parse.urlparse(ref or url)
    headers = {
        "User-Agent": UA,
        "Referer": f"{source.scheme}://{source.netloc}/",
        "Accept": "image/avif,image/webp,image/png,image/jpeg,text/html,*/*",
        "Accept-Language": "en",
    }
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(), response.headers.get("Content-Type", "")


def kandydaci(url):
    c = []
    p = urllib.parse.urlparse(url)
    low = p.path.lower()
    if p.hostname in ("commons.wikimedia.org", "upload.wikimedia.org"):
        return []
    if re.search(r"\.(jpe?g|png|gif|webp|tiff?|pdf)$", low):
        m = re.sub(r"-\d{2,4}x\d{2,4}(\.(?:jpe?g|png|webp))", r"\1", url)
        if m != url:
            c.append(m)
        c.append(url)
        return c
    d, ct = get(url)
    if ct.startswith(("image/", "application/pdf")) or d.startswith(b"%PDF"):
        return [url]
    h = d.decode("utf-8", "ignore")
    og = re.findall(r'<meta[^>]+(?:property|name)=["\'](?:og:image(?::url)?|twitter:image(?::src)?)["\'][^>]*content=["\']([^"\']+)', h, re.I)
    og += re.findall(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\']', h, re.I)
    for o in og:
        o = urllib.parse.urljoin(url, unescape(o))
        o2 = re.sub(r"-\d{2,4}x\d{2,4}(\.(?:jpe?g|png|webp))", r"\1", o)
        if o2 != o:
            c.append(o2)
        c.append(o)
    best = []
    for ss in re.findall(r'srcset=["\']([^"\']+)["\']', h):
        for part in ss.split(","):
            bits = part.strip().split()
            if len(bits) == 2 and bits[1].endswith("w"):
                try:
                    best.append((int(bits[1][:-1]), urllib.parse.urljoin(url, unescape(bits[0]))))
                except ValueError:
                    pass
    for w, u in sorted(best, reverse=True)[:5]:
        c.append(u)
    for href in re.findall(r'href=["\']([^"\']+)["\'][^>]*>\s*(?:original|full resolution)', h, re.I):
        c.append(urllib.parse.urljoin(url, unescape(href)))
    out = []
    for x in c:
        if x not in out:
            out.append(x)
    return out


def zapisz(i, data, u):
    from PIL import Image
    if data[:4] == b"%PDF":
        import fitz
        open(os.path.join(OUT, i + ".pdf"), "wb").write(data)
        doc = fitz.open(stream=data, filetype="pdf")
        nr_strony = int(P[i].get("strona_4a", 1))
        pg = doc[nr_strony - 1]
        z = min(4.0, 3000 / max(pg.rect.width, pg.rect.height))
        pix = pg.get_pixmap(matrix=fitz.Matrix(z, z))
        pix.save(os.path.join(OUT, i + ".png"))
        return i + ".png", pix.width, pix.height, f"PDF {len(doc)} str., render str. {nr_strony}"
    im = Image.open(io.BytesIO(data))
    im.load()
    ext = {"JPEG": ".jpg", "PNG": ".png", "GIF": ".gif", "WEBP": ".webp", "TIFF": ".tif"}.get((im.format or "").upper(), ".img")
    open(os.path.join(OUT, i + ext), "wb").write(data)
    return i + ext, im.width, im.height, ""


def one(i):
    if meta.get(i, {}).get("ok") and os.path.exists(os.path.join(OUT, meta[i]["plik"])):
        return
    from PIL import Image
    url = P[i]["url"]
    host = urllib.parse.urlparse(url).netloc
    if any(bad in host for bad in WATERMARK_HOSTS) or P[i].get("znak_wodny") or P[i].get("status_4a") == "odrzucone":
        print("POMIJAM", i, "katalog lub domena znaku wodnego", flush=True)
        return
    if host in ("commons.wikimedia.org", "upload.wikimedia.org", "www.youtube.com", "youtu.be"):
        return
    lib = biblioteka.obraz(url)
    if lib:
        try:
            f, w, h, n = zapisz(i, lib.read_bytes(), url)
        except Exception as e:
            print("biblioteka: zły plik, pobieram", i, str(e)[:80], flush=True)
        else:
            with lock:
                meta[i] = {"ok": True, "url": url, "plik": f, "w": w, "h": h, "zrodlo_pliku": str(lib), "nota": "z biblioteki"}
                print("z biblioteki", i, f"{w}x{h}", flush=True)
                json.dump(meta, open(META, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
            return
    with hostlock[host]:
        r = {"ok": False, "url": url}
        best = None
        try:
            cands = kandydaci(url)
        except Exception as e:
            cands = []
            r["blad"] = "strona: " + str(e)[:100]
        for u in cands[:10]:
            try:
                hostname = urllib.parse.urlsplit(u).hostname
                if hostname in ("commons.wikimedia.org", "upload.wikimedia.org", "thumb.wikimedia.org"):
                    continue  # Oryginały i 1920 px pobiera wikimedia-4b.py.
                if any(mark in (hostname or "") for mark in WATERMARK_HOSTS):
                    continue
                time.sleep(1.2)
                data, _ = get(u, ref=url)
                if data[:4] == b"%PDF":
                    best = (data, u, 10**9)
                    break
                im = Image.open(io.BytesIO(data))
                im.load()
                px = im.width * im.height
                if best is None or px > best[2]:
                    best = (data, u, px)
            except Exception as e:
                r["blad"] = str(e)[:100]
        if best:
            try:
                f, w, h, n = zapisz(i, best[0], best[1])
                r.update({"ok": True, "plik": f, "w": w, "h": h, "zrodlo_pliku": best[1], "nota": n})
                r.pop("blad", None)
            except Exception as e:
                r["blad"] = "zapis: " + str(e)[:100]
        if not r["ok"] and not r.get("blad"):
            r["blad"] = "strona bez właściwego odsyłacza do obrazu"
        time.sleep(0.5)
    with lock:
        meta[i] = r
        print("OK " if r["ok"] else "BRAK", i, host, f'{r.get("w")}x{r.get("h")}' if r["ok"] else r.get("blad", ""), flush=True)
        json.dump(meta, open(META, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)


with ThreadPoolExecutor(6) as ex:
    list(ex.map(one, ids))
print("KONIEC", sum(1 for i in ids if meta.get(i, {}).get("ok")), "z", len(ids))
