"""Serwer timeline'u: serwuje folder 05-timeline filmu (z obsługą Range dla klipów) i zapisuje wybory.json.
Tylko biblioteka standardowa, tylko 127.0.0.1 na porcie z film.json.
  GET  /wybory  -> zawartość wybory.json ({} gdy brak pliku)
  POST /wybory  -> zapis atomowy po sprawdzeniu JSON-a, kształtu i rozmiaru
  GET  /oryginal/<id> -> oryginał zdjęcia po id materiału (mapa id -> ścieżka w oryginaly.json, robi ją gen-timeline.py);
                         tylko prawdziwe pliki obrazów (JPEG/PNG/GIF/WEBP) wewnątrz folderu projektu
Format: { "<nr>": {"zdjecie": "glowne"|"alt", "uwaga": "..."} }  (każde pole opcjonalne)"""
import http.server, json, os, re, sys, tempfile, threading, time
from urllib.parse import unquote, urlsplit
from pathlib import Path
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
USTAWIENIA, args = wczytaj(sys.argv[1:])

FILM = USTAWIENIA["folder_filmu"]
H = FILM / "05-timeline"
PORT = USTAWIENIA["port_timeline"]
URL = f"http://127.0.0.1:{PORT}/timeline.html"
WYBORY = os.path.join(H, "wybory.json")
ORYGINALY = os.path.join(H, "oryginaly.json")
ROOT = os.path.realpath(FILM.parent)
MAX_BAJTOW = 512 * 1024
MAX_UWAGA = 5000
HOSTY = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
ORIGINY = {f"http://{h}" for h in HOSTY}
LOCK = threading.Lock()


def sprawdz(dane):
    """Zwraca tekst błędu albo None."""
    if not isinstance(dane, dict) or len(dane) > 2000:
        return "oczekiwany obiekt {nr: {...}}"
    for nr, w in dane.items():
        if not isinstance(nr, str) or not 0 < len(nr) <= 8 or not isinstance(w, dict):
            return f"zły wpis: {str(nr)[:20]}"
        if set(w) - {"zdjecie", "uwaga"}:
            return f"nieznane pola w {nr}"
        if "zdjecie" in w and w["zdjecie"] not in ("glowne", "alt"):
            return f"zdjecie w {nr}: tylko glowne albo alt"
        if "uwaga" in w and (not isinstance(w["uwaga"], str) or len(w["uwaga"]) > MAX_UWAGA):
            return f"uwaga w {nr}: tekst do {MAX_UWAGA} znaków"
    return None


def typ_obrazu(p):
    """Typ po początku pliku (nie po rozszerzeniu: są pliki .img); None = to nie jest obraz."""
    try:
        with open(p, "rb") as f:
            g = f.read(12)
    except OSError:
        return None
    if g.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if g.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if g.startswith(b"GIF8"):
        return "image/gif"
    if g[:4] == b"RIFF" and g[8:12] == b"WEBP":
        return "image/webp"
    if g[4:8] == b"ftyp" and g[8:12] in (b"avif", b"avis"):
        return "image/avif"
    return None


_mapa = {"t": None, "d": {}}


def mapa_oryginalow():
    try:
        t = os.path.getmtime(ORYGINALY)
    except OSError:
        return {}
    if t != _mapa["t"]:
        try:
            with open(ORYGINALY, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        _mapa.update(t=t, d=d if isinstance(d, dict) else {})
    return _mapa["d"]


def sciezka_oryginalu(mid, mapa=None):
    """(plik, typ) dla id materiału albo None. Tylko id z mapy, plik musi leżeć w ROOT i być obrazem."""
    if not isinstance(mid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,80}", mid):
        return None
    rel = (mapa if mapa is not None else mapa_oryginalow()).get(mid)
    if not isinstance(rel, str):
        return None
    p = os.path.realpath(os.path.join(ROOT, rel))
    try:
        if os.path.commonpath([ROOT, p]) != ROOT:
            return None
    except ValueError:  # inny dysk
        return None
    if not os.path.isfile(p):
        return None
    typ = typ_obrazu(p)
    return (p, typ) if typ else None


def zapisz(dane):
    tekst = json.dumps(dane, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    with LOCK:
        fd, tmp = tempfile.mkstemp(dir=H, prefix=".wybory-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                f.write(tekst)
                f.flush()
                os.fsync(f.fileno())
            for proba in range(8):  # Windows bywa chwilowo blokuje plik docelowy
                try:
                    os.replace(tmp, WYBORY)
                    return
                except PermissionError:
                    if proba == 7:
                        raise
                    time.sleep(0.05)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)


class Serwer(http.server.ThreadingHTTPServer):
    allow_reuse_address = False  # Windows: inaczej drugi serwer wszedłby na ten sam port
    daemon_threads = True


class Obsluga(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".mp4": "video/mp4", ".mp3": "audio/mpeg", ".html": "text/html; charset=utf-8",
                      ".json": "application/json; charset=utf-8"}

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=H, **kw)

    def log_message(self, fmt, *args):
        pass

    def odpowiedz(self, kod, ciag, typ="application/json; charset=utf-8"):
        b = ciag.encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(b)

    def zle_zrodlo(self):
        """Ochrona przed cudzą stroną (DNS rebinding / POST z innej domeny)."""
        if self.headers.get("Host", "") not in HOSTY:
            return True
        o = self.headers.get("Origin")
        return o is not None and o not in ORIGINY

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if self.zle_zrodlo():
            return self.odpowiedz(403, '{"blad":"zle zrodlo"}')
        sciezka = urlsplit(self.path).path
        if sciezka == "/":
            self.send_response(302)
            self.send_header("Location", "/timeline.html")
            self.end_headers()
            return
        if sciezka.startswith("/oryginal/"):
            r = sciezka_oryginalu(unquote(sciezka[len("/oryginal/"):]))
            if not r:
                return self.odpowiedz(404, '{"blad":"brak"}')
            return self.plik(r[0], r[1], "private, max-age=600")
        if sciezka == "/wybory":
            try:
                with open(WYBORY, encoding="utf-8") as f:
                    return self.odpowiedz(200, f.read())
            except FileNotFoundError:
                return self.odpowiedz(200, "{}")
        if os.path.basename(sciezka).startswith(".wybory-"):
            return self.odpowiedz(404, '{"blad":"brak"}')
        self.plik()

    def plik(self, p=None, typ=None, cache="no-store"):
        if p is None:
            p = self.translate_path(self.path)  # odcina .. i parametry
        if not os.path.isfile(p):
            return self.odpowiedz(404, '{"blad":"brak pliku"}')
        rozmiar = os.path.getsize(p)
        start, koniec, kod = 0, rozmiar - 1, 200
        r = self.headers.get("Range")
        if r:
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", r.strip())
            if m and (m[1] or m[2]):
                if m[1]:
                    start = int(m[1])
                    koniec = min(int(m[2]), rozmiar - 1) if m[2] else rozmiar - 1
                else:
                    start, koniec = max(0, rozmiar - int(m[2])), rozmiar - 1
                if start > koniec or start >= rozmiar:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{rozmiar}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                kod = 206
        self.send_response(kod)
        self.send_header("Content-Type", typ or self.guess_type(p))
        self.send_header("Content-Length", str(koniec - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", cache)
        if kod == 206:
            self.send_header("Content-Range", f"bytes {start}-{koniec}/{rozmiar}")
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            with open(p, "rb") as f:
                f.seek(start)
                reszta = koniec - start + 1
                while reszta > 0:
                    kawalek = f.read(min(65536, reszta))
                    if not kawalek:
                        break
                    self.wfile.write(kawalek)
                    reszta -= len(kawalek)
        except (ConnectionError, OSError):
            pass  # przeglądarka przerwała (np. przewinięcie klipu)

    def do_POST(self):
        if self.zle_zrodlo():
            return self.odpowiedz(403, '{"blad":"zle zrodlo"}')
        if urlsplit(self.path).path != "/wybory":
            return self.odpowiedz(404, '{"blad":"brak"}')
        try:
            n = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self.odpowiedz(411, '{"blad":"brak Content-Length"}')
        if n < 0 or n > MAX_BAJTOW:
            return self.odpowiedz(413, '{"blad":"za duze"}')
        try:
            dane = json.loads(self.rfile.read(n).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self.odpowiedz(400, '{"blad":"to nie jest JSON"}')
        blad = sprawdz(dane)
        if blad:
            return self.odpowiedz(400, json.dumps({"blad": blad}, ensure_ascii=False))
        try:
            zapisz(dane)
        except OSError as e:
            return self.odpowiedz(500, json.dumps({"blad": f"zapis: {e}"}, ensure_ascii=False))
        self.odpowiedz(200, '{"ok":true}')


if __name__ == "__main__":
    if args == ["--adres"]:
        print(URL)
        sys.exit(0)
    if args:
        raise SystemExit("Użycie: serwer.py [--film FOLDER] [--adres]")
    H.mkdir(exist_ok=True)
    try:
        s = Serwer(("127.0.0.1", PORT), Obsluga)
    except OSError as e:
        print(f"Port {PORT} zajęty: {e}", file=sys.stderr)
        sys.exit(1)
    print(f"{URL}  (Ctrl+C kończy)")
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
