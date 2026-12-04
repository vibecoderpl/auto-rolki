"""Wspólna biblioteka materiałów (nagrania, zdjęcia, podglądy, stykówki) z jednym indeksem.

Folder: $BIBLIOTEKA_DIR (domyślnie <repo>/biblioteka-materialow)/<film>/... ; indeks: <biblioteka>/indeks.jsonl (jedna linia = jedno źródło).
Pole wpisu: id, url, autor, tytul, platforma, wysokosc, dlugosc_s, pliki (ścieżki względem biblioteki), momenty
[{od, do, co, sila}], filmy (w jakich filmach użyte), dodano.

Użycie:
  python -I -X utf8 biblioteka.py szukaj <fraza> [...]     # szuka w tytule, autorze, url i opisach momentów
  python -I -X utf8 biblioteka.py url <adres>             # czy to źródło już jest (przed pobraniem!)
  python -I -X utf8 biblioteka.py dodaj <plik.jsonl>      # dopisuje / scala wpisy (klucz: url)
  python -I -X utf8 biblioteka.py stan                    # liczba źródeł, momentów, rozmiar
Zasada: przed pobraniem nagrania sprawdź `url`; po filmie dopisz jego źródła (`dodaj`) i przenieś pliki do <film>/.

Wersja 2 (27.11.2026): skrypty pobierające importują ten plik i same sprawdzają bibliotekę:
  znajdz(url) -> pliki źródła, które są na dysku;  wideo(url, min_wys) -> całe nagranie albo None;
  obraz(url) -> zdjęcie / PDF albo None;  wez(src, cel) -> kopia do folderu filmu.
`BIBLIOTEKA_DIR` (zmienna środowiskowa) podmienia folder biblioteki w testach.
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

B = Path(os.environ.get("BIBLIOTEKA_DIR") or Path(__file__).resolve().parents[3] / "biblioteka-materialow")
IDX = B / "indeks.jsonl"


def norm(u):
    u = (u or "").strip()
    if "youtu.be/" in u:
        u = "https://www.youtube.com/watch?v=" + u.split("youtu.be/")[1].split("?")[0]
    h = urlsplit(u).netloc.lower()
    if "youtube.com" not in h:                     # inne strony: parametry po „&” rozróżniają pliki
        return u.rstrip("/")
    v = parse_qs(urlsplit(u).query).get("v")
    if v:
        return "https://www.youtube.com/watch?v=" + v[0]
    return u.split("&")[0].rstrip("/")


def platforma(u):
    h = urlsplit(u).netloc.lower()
    for k, v in (("youtube", "YouTube"), ("youtu.be", "YouTube"), ("bilibili", "Bilibili"), ("weibo", "Weibo"),
                 ("douyin", "Douyin"), ("kuaishou", "Kuaishou"), ("xiaohongshu", "Xiaohongshu")):
        if k in h:
            return v
    return h or "?"


def wczytaj():
    if not IDX.exists():
        return []
    return [json.loads(l) for l in IDX.read_text(encoding="utf-8").splitlines() if l.strip()]


def zapisz(wpisy):
    B.mkdir(exist_ok=True)
    tmp = IDX.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(w, ensure_ascii=False) + "\n" for w in wpisy), encoding="utf-8", newline="\n")
    os.replace(tmp, IDX)


def scal(wpisy, nowe):
    po_url = {norm(w["url"]): w for w in wpisy if w.get("url")}
    for n in nowe:
        n["url"] = norm(n.get("url"))
        n.setdefault("platforma", platforma(n["url"]))
        n.setdefault("dodano", time.strftime("%Y-%m-%d"))
        s = po_url.get(n["url"])
        if not s:
            wpisy.append(n)
            po_url[n["url"]] = n
            continue
        for k in ("pliki", "filmy"):
            s[k] = sorted(set(s.get(k, [])) | set(n.get(k, [])))
        znane = {(m.get("od"), m.get("do")) for m in s.get("momenty", [])}
        s.setdefault("momenty", []).extend(m for m in n.get("momenty", []) if (m.get("od"), m.get("do")) not in znane)
        for k, v in n.items():
            if v and not s.get(k):
                s[k] = v
    return wpisy


OBRAZY = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff", ".pdf"}
FILMOWE = {".mp4", ".webm", ".mkv", ".mov", ".m4v"}


def wpis(url):
    u = norm(url)
    return next((w for w in wczytaj() if u and norm(w.get("url")) == u), None)


def znajdz(url):
    """Pliki tego źródła, które naprawdę są na dysku (ścieżki z indeksu bez pliku pomijamy)."""
    w = wpis(url)
    return [p for p in (B / x for x in (w or {}).get("pliki", [])) if p.is_file()]


def _info(p):
    """(czas s, wysokość) nagrania albo None, gdy ffprobe go nie czyta."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "format=duration:stream=height",
                        "-of", "json", str(p)], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        return float(d["format"]["duration"]), int(d["streams"][0]["height"])
    except (ValueError, KeyError, IndexError):
        return None


def wideo(url, min_wys=0):
    """CAŁE nagranie (nie wycinek: długość jak w indeksie, tolerancja 2 s) o wysokości co najmniej `min_wys`
    (nie więcej niż ma oryginał). Najwyższa jakość, przy remisie mp4. Wpis bez `dlugosc_s` = None (nie da się sprawdzić)."""
    w = wpis(url)
    if not w or not w.get("dlugosc_s"):
        return None
    prog = min(min_wys, w.get("wysokosc") or min_wys)
    dobre = []
    for p in znajdz(url):
        if p.suffix.lower() in FILMOWE:
            i = _info(p)
            if i and i[0] >= w["dlugosc_s"] - 2 and i[1] >= prog - 8:
                dobre.append((i[1], p.suffix.lower() == ".mp4", p))
    return max(dobre, key=lambda d: d[:2])[2] if dobre else None


def obraz(url):
    """Zdjęcie albo PDF źródła (bez stykówek i podglądów) albo None."""
    dobre = [p for p in znajdz(url) if p.suffix.lower() in OBRAZY and not {"stykowki", "360"} & set(p.relative_to(B).parts)]
    return max(dobre, key=lambda p: p.stat().st_size) if dobre else None


def wez(src, cel):
    """Kopia (nie łącze: skrypty filmu mogą nadpisać swój plik, biblioteka ma zostać nietknięta)."""
    tmp = Path(str(cel) + ".z-biblioteki")
    shutil.copyfile(src, tmp)
    os.replace(tmp, cel)
    print(f"z biblioteki: {Path(src).relative_to(B).as_posix()} -> {Path(cel).name}", flush=True)


def main(a):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not a or a[0] == "stan":
        w = wczytaj()
        roz = sum(f.stat().st_size for f in B.rglob("*") if f.is_file()) / 1e9 if B.exists() else 0
        print(f"źródeł: {len(w)}, momentów: {sum(len(x.get('momenty', [])) for x in w)}, filmy: "
              f"{sorted({f for x in w for f in x.get('filmy', [])})}, rozmiar: {roz:.1f} GB")
    elif a[0] == "szukaj":
        frazy = [f.lower() for f in a[1:]]
        for w in wczytaj():
            tekst = " ".join([w.get("tytul") or "", w.get("autor") or "", w.get("url") or ""] +
                             [m.get("co") or "" for m in w.get("momenty", [])]).lower()
            if all(f in tekst for f in frazy):
                ms = [f"{m['od']}-{m['do']}s {m.get('co', '')[:50]}" for m in w.get("momenty", [])
                      if all(f in (m.get("co") or "").lower() for f in frazy)][:3]
                print(f"{w['id']} | {w.get('platforma')} | {w.get('autor')} | {(w.get('tytul') or '')[:60]} | {w['url']}")
                for p in w.get("pliki", [])[:3]:
                    print("    plik:", p)
                for m in ms:
                    print("    moment:", m)
    elif a[0] == "url":
        u = norm(a[1])
        hit = [w for w in wczytaj() if norm(w.get("url")) == u]
        print(json.dumps(hit[0], ensure_ascii=False, indent=1) if hit else "BRAK – można pobrać")
    elif a[0] == "dodaj":
        nowe = [json.loads(l) for l in Path(a[1]).read_text(encoding="utf-8").splitlines() if l.strip()]
        w = scal(wczytaj(), nowe)
        zapisz(w)
        print(f"indeks: {len(w)} źródeł")
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
