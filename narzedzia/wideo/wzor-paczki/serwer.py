"""WZÓR serwera strony oceny paczki (narzedzia-wideo/wzor-paczki, poprawiony 28.11). Skopiuj do 07-publikacja filmu i zmień
tylko stałe w sekcji USTAWIENIA FILMU (nazwa, port, prefiks zmiennych, ścieżka filmu). Port domyślnie 8840.
  GET  /wybory -> zawartość wybor.json ({} gdy brak)
  POST /wybory -> zapis atomowy po sprawdzeniu JSON-a i kształtu
Lista dozwolonych plików miniaturek jest liczona z paczka.json PRZY KAŻDYM żądaniu (nowe miniaturki działają bez restartu);
zabezpieczenie ścieżek jest to samo: tylko /ocena.html, /miniatura_<K>.jpg i /podglady/miniatura_<K>.jpg, klucz K pasuje do wzorca.
Format: {"tytul": "...", "wlasny": "...", "miniatury": ["B", ...], "uwagi": "...", "glowna": "B"}"""
import http.server
import hashlib
import json
import os
import re
import sys
from pathlib import Path
import tempfile
import threading
import time
from urllib.parse import urlsplit

H = os.path.dirname(os.path.abspath(__file__))
# --- USTAWIENIA FILMU (zmień przy kopiowaniu) ---
PREFIKS = "OCENA"  # zmienne środowiska: <PREFIKS>_PORT, <PREFIKS>_WYBOR
PORT = int(os.environ.get(PREFIKS + "_PORT", "8840"))
FILM = Path(H).parent / "06-produkcja" / "film" / "film.mp4"
# --- koniec ustawień ---
WYBOR = os.path.abspath(os.environ.get(PREFIKS + "_WYBOR") or os.path.join(H, "wybor.json"))
KLUCZ = re.compile(r"[A-Z][0-9]{0,2}")
_OSTATNIA = {"paczka": {"miniatury": [], "tytul": ""}}


def paczka():
    """paczka.json czytany przy każdym żądaniu; przy błędzie odczytu (np. plik w trakcie zapisu) ostatni dobry odczyt."""
    try:
        with open(os.path.join(H, "paczka.json"), encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get("miniatury"), list):
            _OSTATNIA["paczka"] = d
    except (OSError, ValueError):
        pass
    return _OSTATNIA["paczka"]


def miniatury():
    """Dozwolone klucze miniaturek z aktualnej paczka.json."""
    return {k for k in paczka()["miniatury"] if isinstance(k, str) and KLUCZ.fullmatch(k)}


def pliki_miniatur():
    return {f"/miniatura_{k}.jpg" for k in miniatury()}


def dozwolone():
    p = pliki_miniatur()
    return {"/ocena.html", *p, *(f"/podglady{x}" for x in p)}


HOSTY = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
ORIGINY = {f"http://{h}" for h in HOSTY}
LOCK = threading.Lock()


def odczytaj():
    try:
        with open(WYBOR, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "{}"


def etag(wybor):
    return '"' + hashlib.sha256(wybor.encode("utf-8")).hexdigest() + '"'


def sprawdz(d):
    """Tekst błędu albo None."""
    if not isinstance(d, dict) or set(d) - {"tytul", "wlasny", "miniatury", "uwagi", "glowna", "opis"}:
        return "zły kształt"
    for k, mx in (("tytul", 100), ("wlasny", 100), ("uwagi", 5000), ("opis", 5000)):
        if k in d and (not isinstance(d[k], str) or len(d[k]) > mx):
            return f"{k}: tekst do {mx} znaków"
    m = d.get("miniatury", [])
    dozw = miniatury()
    if (not isinstance(m, list)
            or any(not isinstance(x, str) or x not in dozw for x in m)
            or len(set(m)) != len(m)):
        return "miniatury: wybierz różne warianty z paczki"
    g = d.get("glowna")
    if g is not None and (not isinstance(g, str) or g not in dozw):
        return "glowna: wybierz wariant z paczki"
    return None


def zapisz(d):
    tekst = json.dumps(d, ensure_ascii=False, indent=1) + "\n"
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(WYBOR), prefix=".wybor-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(tekst)
            f.flush()
            os.fsync(f.fileno())
        for i in range(8):
            try:
                os.replace(tmp, WYBOR)
                return
            except PermissionError:
                if i == 7:
                    raise
                time.sleep(0.05)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


class Serwer(http.server.ThreadingHTTPServer):
    allow_reuse_address = False
    daemon_threads = True


class Obsluga(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=H, **kw)

    def log_message(self, fmt, *args):
        pass

    def odp(self, kod, ciag, wersja=None):
        b = ciag.encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        if wersja is not None:
            self.send_header("ETag", wersja)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(b)

    def z_rozszerzenia(self):
        return re.fullmatch(r"chrome-extension://[a-p]{32}", self.headers.get("Origin", "")) is not None

    def zle_zrodlo(self, odczyt=False):
        if self.headers.get("Host", "") not in HOSTY:
            return True
        o = self.headers.get("Origin")
        if self.z_rozszerzenia():
            sciezka = urlsplit(self.path).path
            return sciezka != "/wybory" and not (odczyt and sciezka in pliki_miniatur())
        return o is not None and o not in ORIGINY

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if self.zle_zrodlo(odczyt=True):
            return self.odp(403, '{"blad":"zle zrodlo"}')
        s = urlsplit(self.path).path
        if s == "/":
            self.send_response(302)
            self.send_header("Location", "/ocena.html")
            self.end_headers()
            return
        if s == "/wybory":
            wybor = odczytaj()
            wersja = etag(wybor)  # ETag z pliku (POST porównuje If-Match z plikiem)
            try:  # rozszerzenie wymaga tytułu: domyślnie pierwszy tytuł paczki
                d = json.loads(wybor)
                if not (d.get("wlasny") or d.get("tytul")):
                    d["tytul"] = paczka()["tytul"]
                    wybor = json.dumps(d, ensure_ascii=False, indent=1)
            except (ValueError, OSError, KeyError):
                pass
            return self.odp(200, wybor, wersja=wersja)
        if s == "/film.mp4":
            return self.wyslij_film()
        if s not in dozwolone():
            return self.odp(404, '{"blad":"brak"}')
        super().do_HEAD() if self.command == "HEAD" else super().do_GET()

    def wyslij_film(self):
        try:
            plik = FILM.open("rb")
        except FileNotFoundError:
            return self.odp(404, '{"blad":"brak filmu"}')
        with plik:
            rozmiar = os.fstat(plik.fileno()).st_size
            poczatek, koniec = 0, rozmiar - 1
            zakres = self.headers.get("Range")
            if zakres:
                dopasowanie = re.fullmatch(r"bytes=([0-9]{0,20})-([0-9]{0,20})", zakres)
                if dopasowanie:
                    lewy, prawy = dopasowanie.groups()
                    if lewy:
                        poczatek = int(lewy)
                        koniec = min(koniec, int(prawy)) if prawy else koniec
                    elif prawy:
                        poczatek = max(0, rozmiar - int(prawy))
                    else:
                        poczatek = rozmiar
                if not dopasowanie or poczatek > koniec:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{rozmiar}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
            pozostalo = koniec - poczatek + 1
            self.send_response(206 if zakres else 200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(pozostalo))
            if zakres:
                self.send_header("Content-Range", f"bytes {poczatek}-{koniec}/{rozmiar}")
            self.end_headers()
            if self.command == "HEAD":
                return
            plik.seek(poczatek)
            try:
                while pozostalo:
                    blok = plik.read(min(pozostalo, 256 * 1024))
                    if not blok:
                        break
                    self.wfile.write(blok)
                    pozostalo -= len(blok)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

    def do_POST(self):
        if self.zle_zrodlo():
            return self.odp(403, '{"blad":"zle zrodlo"}')
        if urlsplit(self.path).path != "/wybory":
            return self.odp(404, '{"blad":"brak"}')
        try:
            n = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self.odp(411, '{"blad":"brak Content-Length"}')
        if not 0 <= n <= 64 * 1024:
            return self.odp(413, '{"blad":"za duze"}')
        try:
            d = json.loads(self.rfile.read(n).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self.odp(400, '{"blad":"to nie jest JSON"}')
        rozszerzenie = self.z_rozszerzenia()
        if rozszerzenie and (not isinstance(d, dict) or set(d) not in ({"miniatury"}, {"glowna"})):
            return self.odp(403, '{"blad":"rozszerzenie może zmieniać miniatury lub główną"}')
        b = sprawdz(d)
        if b:
            return self.odp(400, json.dumps({"blad": b}, ensure_ascii=False))
        try:
            with LOCK:
                aktualny = odczytaj()
                oczekiwany = self.headers.get("If-Match")
                if oczekiwany is not None and oczekiwany != etag(aktualny):
                    return self.odp(412, '{"blad":"wybór się zmienił"}')
                nowy = {**json.loads(aktualny), **d}
                glowna = nowy.get("glowna")
                if glowna is not None and glowna not in nowy.get("miniatury", []):
                    if "glowna" in d:
                        return self.odp(400, '{"blad":"główna musi być zaznaczona"}')
                    nowy["glowna"] = None
                zapisz(nowy)
        except (OSError, ValueError, TypeError) as e:
            return self.odp(500, json.dumps({"blad": f"zapis: {e}"}, ensure_ascii=False))
        self.odp(200, json.dumps({"ok": True, "glowna": nowy.get("glowna")}))


if __name__ == "__main__":
    try:
        s = Serwer(("127.0.0.1", PORT), Obsluga)
    except OSError as e:
        print(f"Port {PORT} zajęty: {e}", file=sys.stderr)
        sys.exit(1)
    print(f"http://127.0.0.1:{PORT}/ocena.html  (Ctrl+C kończy)")
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        s.server_close()
