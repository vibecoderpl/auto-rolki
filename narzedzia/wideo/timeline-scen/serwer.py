#!/usr/bin/env python
"""Timeline scen: serwer lokalny. Uruchomienie: python -I serwer.py <sceny.json> [port=8910]"""
import hashlib
import io
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse, parse_qs

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"
EXT_OBR = (".png", ".jpg", ".jpeg", ".webp")
BLOKADA_ZAPISU = threading.Lock()


def log(*a):
    print(*a, flush=True)


# ---------- dane projektu ----------
class Projekt:
    def __init__(self, plik):
        self.plik = Path(plik).resolve()
        self.dir = self.plik.parent

    def wczytaj(self):
        with open(self.plik, "rb") as f:
            return json.loads(f.read().decode("utf-8", errors="replace"))

    def sciezka(self, d, klucz):
        v = d.get(klucz)
        return (self.dir / v).resolve() if v else None

    def korzen(self, d):
        return (self.dir / d.get("korzen", ".")).resolve()

    def wyjscie(self, d):
        return (self.dir / d.get("wyjscie", ".")).resolve()

    def proxy(self, d):
        p = self.sciezka(d, "proxy") or (self.dir / "proxy.mp4")
        return p if p.is_file() else None

    def proxy_wersja(self, d):
        p = self.proxy(d)
        if not p:
            return None
        st = p.stat()
        return f"{st.st_mtime_ns}-{st.st_size}"

    def obrazy_dir(self, d):
        return self.sciezka(d, "obrazy")

    def lista_obrazow(self, d):
        o = self.obrazy_dir(d)
        if not o or not o.is_dir():
            return []
        return sorted({p.stem for p in o.iterdir() if p.suffix.lower() in EXT_OBR}, key=str.lower)

    def plik_obrazu(self, d, nazwa):
        o = self.obrazy_dir(d)
        if not o or nazwa != os.path.basename(nazwa) or not nazwa:
            return None
        for e in EXT_OBR:
            p = o / (nazwa + e)
            if p.is_file():
                return p
        return None


KOPII_MAX = 30
KOPIA_CO_S = 300


def przytnij_kopie(plik: Path):
    """Zostawia 30 najnowszych kopii sceny.*.bak.json (tylko tego pliku)."""
    kop = sorted(plik.parent.glob(f"{plik.stem}.*.bak.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    for stara in kop[KOPII_MAX:]:
        try:
            stara.unlink()
        except OSError:
            pass


def wersja_bajtow(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest()[:16]


def wersja_pliku(plik: Path) -> str:
    try:
        return wersja_bajtow(plik.read_bytes())
    except OSError:
        return ""


class Konflikt(Exception):
    """Plik zmienil sie na dysku (np. agent wypelnil dziury), a edytor ma starsza wersje."""


def zapisz_json(plik: Path, obj, auto=False, baza=None):
    """Atomowy, serializowany zapis UTF-8/LF. Kopia poprzedniej wersji do <nazwa>.<data-godzina>.bak.json;
    autozapis robi kopie najwyzej raz na 5 minut, zawsze zostaje 30 najnowszych.
    baza = wersja pliku, na ktorej pracowal edytor; inna wersja na dysku -> Konflikt (nic nie nadpisujemy)."""
    tekst = (json.dumps(obj, ensure_ascii=False, indent=1) + chr(10)).encode("utf-8")
    with BLOKADA_ZAPISU:
        if plik.exists():
            stary = plik.read_bytes()
            if stary == tekst:
                return {"ok": True, "bez_zmian": True, "wersja": wersja_bajtow(tekst)}
            if baza and wersja_bajtow(stary) != baza:
                raise Konflikt("plik zmieniony poza edytorem")
            kop = list(plik.parent.glob(f"{plik.stem}.*.bak.json"))
            najnowsza = max((p.stat().st_mtime for p in kop), default=0)
            if not auto or time.time() - najnowsza >= KOPIA_CO_S:
                stamp = time.strftime("%Y%m%d-%H%M%S")
                bak = plik.with_name(f"{plik.stem}.{stamp}.bak.json")
                n = 1
                while bak.exists():
                    bak = plik.with_name(f"{plik.stem}.{stamp}-{n}.bak.json")
                    n += 1
                bak.write_bytes(plik.read_bytes())
                przytnij_kopie(plik)
        tmp = plik.with_name(plik.name + f".tmp{os.getpid()}")
        tmp.write_bytes(tekst)
        os.replace(tmp, plik)
    return {"ok": True, "wersja": wersja_bajtow(tekst)}


def waliduj_notatki(obj):
    """Zostawia tylko poprawne notatki {id,t,tekst}, posortowane po czasie."""
    if "notatki" not in obj:
        return
    dl = float(obj.get("dlugosc") or 1e9)
    wyn, uzyte = [], set()
    for x in obj["notatki"] if isinstance(obj["notatki"], list) else []:
        if not isinstance(x, dict) or isinstance(x.get("t"), bool) or not isinstance(x.get("t"), (int, float)):
            continue
        id_ = str(x.get("id") or "")
        if not id_ or id_ in uzyte:
            id_ = f"n{len(uzyte) + 1:02d}"
            while id_ in uzyte:
                id_ += "x"
        uzyte.add(id_)
        wyn.append({**x, "id": id_, "t": round(min(max(float(x["t"]), 0.0), dl), 3), "tekst": str(x.get("tekst") or "")[:500]})
    wyn.sort(key=lambda x: x["t"])
    obj["notatki"] = wyn


def zapisz_notatki_md(plik: Path, obj):
    """Obok sceny.json: notatki.md (notatki z osi posortowane po czasie + uwagi do scen z czasami)."""
    sc = obj.get("sceny", [])
    n = obj.get("notatki") or []

    def scena(t):
        s = next((x for x in sc if x["t0"] <= t < x["t1"]), sc[-1] if sc else None)
        if not s:
            return "(brak)"
        if s.get("typ") == "dziura":
            return f"{s.get('id')} (dziura: {s.get('uwaga') or 'bez opisu'})"
        if s.get("typ") == "k":
            return f"{s.get('id')} ({s.get('k', 'K')})"
        return f"{s.get('id')} ({s.get('obraz', '?')})"

    linie = ["# Notatki na osi czasu", ""]
    if not n:
        linie.append("Brak notatek.")
    for x in n:
        linie.append(f"- {_czas(x['t'])} {chr(8212)} {x['tekst']}")
        linie.append(f"  scena: {scena(x['t'])}")
    uw = [x for x in sc if (x.get("uwaga") or "").strip() and x.get("typ") != "dziura"]
    linie += ["", "# Uwagi do scen", ""]
    if not uw:
        linie.append("Brak uwag.")
    for x in uw:
        nazwa = x.get("k", "K") if x.get("typ") == "k" else x.get("obraz", "?")
        linie.append(f"- {x.get('id')} ({nazwa}), {_czas(x['t0'])}{chr(8211)}{_czas(x['t1'])}:")
        linie += [f"  {l.strip()}" for l in str(x["uwaga"]).splitlines() if l.strip()]
    tekst = (chr(10).join(linie) + chr(10)).encode("utf-8")
    out = plik.parent / "notatki.md"
    with BLOKADA_ZAPISU:
        if out.exists() and out.read_bytes() == tekst:
            return
        tmp = out.with_name(out.name + f".tmp{os.getpid()}")
        tmp.write_bytes(tekst)
        os.replace(tmp, out)


def _czas(t):
    m, sek = divmod(float(t), 60)
    return f"{int(m)}:{sek:04.1f}"


def zapisz_dziury_md(plik: Path, obj):
    """Obok sceny.json: dziury.md z lista dziur dla agenta produkcji."""
    sc = obj.get("sceny", [])

    def nazwa(s):
        if not s:
            return "(brak)"
        if s.get("typ") == "k":
            return f"{s.get('id')} ({s.get('k', 'K')})"
        return f"{s.get('id')} ({s.get('obraz', '?')})"

    d = [(i, s) for i, s in enumerate(sc) if s.get("typ") == "dziura"]
    linie = ["# Dziury do wypełnienia", ""]
    if not d:
        linie.append("Brak dziur.")
    for n, (i, s) in enumerate(d, 1):
        dl = s["t1"] - s["t0"]
        linie.append(f"{n}. {_czas(s['t0'])}–{_czas(s['t1'])} ({dl:.1f} s), {s.get('id')}: {s.get('uwaga') or '(brak opisu)'}")
        linie.append(f"   przed: {nazwa(sc[i - 1] if i > 0 else None)}; po: {nazwa(sc[i + 1] if i + 1 < len(sc) else None)}")
    tekst = (chr(10).join(linie) + chr(10)).encode("utf-8")
    out = plik.parent / "dziury.md"
    with BLOKADA_ZAPISU:
        if out.exists() and out.read_bytes() == tekst:
            return
        tmp = out.with_name(out.name + f".tmp{os.getpid()}")
        tmp.write_bytes(tekst)
        os.replace(tmp, out)


# ---------- fala dzwieku ----------
def klucz_pliku(p: Path, *extra):
    st = p.stat()
    h = hashlib.sha1(f"{p}|{st.st_mtime_ns}|{st.st_size}|{extra}".encode("utf-8")).hexdigest()[:16]
    return h


def licz_fale(wav: Path, punkty=4000):
    CACHE.mkdir(exist_ok=True)
    cp = CACHE / f"fala-{klucz_pliku(wav, punkty)}.json"
    if cp.exists():
        return json.loads(cp.read_text(encoding="utf-8"))
    with wave.open(str(wav), "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        a = np.frombuffer(raw, dtype="<i2")
    elif sw == 4:
        a = (np.frombuffer(raw, dtype="<i4") >> 16).astype(np.int16)
    elif sw == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        a = (b[:, 1].astype(np.int16) | (b[:, 2].astype(np.int16) << 8)).astype(np.int16)
    elif sw == 1:
        a = ((np.frombuffer(raw, dtype=np.uint8).astype(np.int16) - 128) << 8).astype(np.int16)
    else:
        raise ValueError("nieobslugiwany format WAV")
    del raw
    n = len(a) // ch
    a = a[: n * ch]
    idx = (np.linspace(0, n, punkty + 1).astype(np.int64)[:-1]) * ch
    idx = np.unique(idx)
    mx = np.maximum.reduceat(a, idx).astype(np.int32)
    mn = np.minimum.reduceat(a, idx).astype(np.int32)
    pk = np.maximum(mx, -mn).astype(np.float64)
    if pk.max() > 0:
        pk = pk / pk.max()
    wyn = {"dlugosc": n / sr, "punkty": [round(float(x), 3) for x in pk]}
    cp.write_text(json.dumps(wyn), encoding="utf-8")
    return wyn


# ---------- miniatury ----------
def miniatura(plik: Path, szer: int) -> bytes:
    CACHE.mkdir(exist_ok=True)
    cp = CACHE / f"min-{klucz_pliku(plik, szer)}.jpg"
    if cp.exists():
        return cp.read_bytes()
    with Image.open(plik) as im:
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (20, 20, 20))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        h = max(1, round(im.height * szer / im.width))
        im = im.resize((szer, h), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=82)
    data = buf.getvalue()
    tmp = cp.with_name(cp.name + f".{threading.get_ident()}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, cp)
    return data


KLATKI_NARAZ = threading.Semaphore(3)


def klatka_proxy(proxy: Path, t: float, szer: int) -> bytes:
    """Jedna klatka proxy (JPEG), z cache. Uzywane jako miniatury scen specjalnych (K), ktore nie maja obrazu."""
    CACHE.mkdir(exist_ok=True)
    t = round(max(0.0, t), 1)
    cp = CACHE / f"klatka-{klucz_pliku(proxy, t, szer)}.jpg"
    if cp.exists():
        return cp.read_bytes()
    with KLATKI_NARAZ:
        if cp.exists():
            return cp.read_bytes()
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(proxy), "-frames:v", "1",
                            "-vf", f"scale={szer}:-2", "-q:v", "4", "-f", "image2pipe", "-vcodec", "mjpeg", "-"],
                           capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
        if r.returncode != 0 or not r.stdout:
            raise ValueError("ffmpeg: brak klatki " + r.stderr.decode("utf-8", "replace")[-200:])
        tmp = cp.with_name(cp.name + f".{threading.get_ident()}.tmp")
        tmp.write_bytes(r.stdout)
        os.replace(tmp, cp)
        return r.stdout


# ---------- podglad (render w tle) ----------
class Podglad:
    def __init__(self):
        self.lock = threading.Lock()
        self.reset()
        self.n = 0

    def reset(self):
        self.stan = "bezczynny"  # bezczynny|dziala|gotowe|blad|anulowano
        self.postep = 0.0
        self.plik = None
        self.t0 = self.t1 = 0.0
        self.log = ""
        self.proc = None
        self.numer = 0

    def info(self):
        with self.lock:
            return {"stan": self.stan, "postep": round(self.postep, 3), "plik": self.plik,
                    "t0": self.t0, "t1": self.t1, "numer": self.numer, "log": self.log[-600:]}


PODGLAD = Podglad()
RE_KLATKA = re.compile(r"klatka\s+(\d+)\s*/\s*(\d+)")
# stare szablony mogly zjesc backslashe (\t, \v, \b...): przywroc je do postaci znakow
NAPRAW = {"\t": "\\t", "\x0b": "\\v", "\x08": "\\b", "\x0c": "\\f", "\x07": "\\a", "\r": "\\r", "\n": "\\n"}


def napraw_szablon(s):
    return "".join(NAPRAW.get(c, c) for c in s)


def start_podglad(proj: Projekt, t0, t1, klucze=None):
    d = proj.wczytaj()
    szablon = d.get("podglad")
    if not szablon:
        raise ValueError("brak pola 'podglad' w sceny.json")
    korzen, wyj = proj.korzen(d), proj.wyjscie(d)
    fps = float(d.get("fps", 25))
    with PODGLAD.lock:
        if PODGLAD.stan == "dziala":
            raise RuntimeError("podglad juz sie renderuje")
        istn = [int(m.group(1)) for p in wyj.glob("podglad_*.mp4") if (m := re.fullmatch(r"podglad_(\d+)\.mp4", p.name))]
        PODGLAD.n = max([PODGLAD.n] + istn) + 1
        plik = f"podglad_{PODGLAD.n}.mp4"
        # {plik} = pelna sciezka pliku wyjsciowego (w folderze 'wyjscie'), {nazwa} = sama nazwa, {json} = plik scen
        cmd = (napraw_szablon(szablon).replace("{t0}", f"{t0:.3f}").replace("{t1}", f"{t1:.3f}")
               .replace("{plik}", f'"{wyj / plik}"').replace("{nazwa}", plik).replace("{json}", f'"{proj.plik}"'))
        PODGLAD.reset()
        PODGLAD.stan, PODGLAD.plik, PODGLAD.t0, PODGLAD.t1, PODGLAD.numer = "dziala", plik, t0, t1, PODGLAD.n
        PODGLAD.log = "> " + cmd + "\n"
        # silnik czyta sceny z tego samego pliku, ktory edytujemy (SCENY_JSON)
        env = {**os.environ, "SCENY_JSON": str(proj.plik), "PYTHONIOENCODING": "utf-8"}
        proc = subprocess.Popen(cmd, shell=True, cwd=str(korzen), stdout=subprocess.PIPE, env=env,
                                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        PODGLAD.proc = proc
    log("podglad:", cmd)
    od_i = t0 * fps

    def czytaj():
        tail = ""
        while True:
            chunk = proc.stdout.read1(4096) if hasattr(proc.stdout, "read1") else proc.stdout.read(4096)
            if not chunk:
                break
            tail = (tail + chunk.decode("utf-8", errors="replace"))[-3000:]
            m = RE_KLATKA.findall(tail)
            with PODGLAD.lock:
                if m:
                    N, M = int(m[-1][0]), int(m[-1][1])
                    PODGLAD.postep = min(1.0, max(0.0, (N + 1 - od_i) / max(1.0, M - od_i)))
                PODGLAD.log = ("> " + cmd + "\n" + tail)[-1500:]
        kod = proc.wait()
        out = wyj / plik
        rozmiar = out.stat().st_size if out.is_file() else 0
        with PODGLAD.lock:
            if PODGLAD.stan == "anulowano":
                usun_cicho(out)
                return
            if kod == 0 and rozmiar > 2048:
                if isinstance(klucze, dict) and klucze:
                    try:
                        dopisz_render(proj, plik, t0, t1, {str(k): str(v) for k, v in klucze.items()})
                    except Exception as e:  # noqa
                        log("rendery.json:", repr(e))
                PODGLAD.stan, PODGLAD.postep = "gotowe", 1.0
            else:
                PODGLAD.stan = "blad"
                PODGLAD.log += f"\n[kod wyjscia {kod}, plik {rozmiar} B]"
                usun_cicho(out)

    threading.Thread(target=czytaj, daemon=True).start()
    return plik


def usun_cicho(p: Path):
    """Usuwa pusty/uciety plik podgladu (np. 48 B po przerwanym renderze)."""
    for _ in range(10):
        try:
            if p.is_file():
                p.unlink()
            return
        except OSError:
            time.sleep(0.3)


RENDERY_MAX = 60


def plik_renderow(proj: Projekt, d) -> Path:
    return proj.wyjscie(d) / "podglady.json"


def wczytaj_rendery(proj: Projekt, d):
    try:
        lista = json.loads(plik_renderow(proj, d).read_text(encoding="utf-8"))
        return [e for e in lista if isinstance(e, dict) and re.fullmatch(r"podglad_\d+\.mp4", str(e.get("plik", "")))]
    except (OSError, ValueError):
        return []


def dopisz_render(proj: Projekt, plik: str, t0: float, t1: float, klucze: dict):
    """Gotowy render z kluczami scen, ktore pokazuje (edytor uzywa go zamiast proxy, dopoki scena sie nie zmieni)."""
    d = proj.wczytaj()
    wyj = proj.wyjscie(d)
    with BLOKADA_ZAPISU:
        lista = wczytaj_rendery(proj, d) + [{"plik": plik, "t0": t0, "t1": t1, "klucze": klucze, "czas": time.time()}]
        stare, lista = lista[:-RENDERY_MAX], lista[-RENDERY_MAX:]
        zostaja = {e["plik"] for e in lista}
        for e in stare:
            if e["plik"] not in zostaja:
                usun_cicho(wyj / e["plik"])
        tmp = plik_renderow(proj, d).with_name(f"podglady.json.tmp{os.getpid()}")
        tmp.write_text(json.dumps(lista, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, plik_renderow(proj, d))


def anuluj_podglad():
    with PODGLAD.lock:
        if PODGLAD.stan != "dziala" or not PODGLAD.proc:
            return False
        PODGLAD.stan = "anulowano"
        pid = PODGLAD.proc.pid
    # zabijamy WYLACZNIE drzewo procesu uruchomionego przez ten serwer
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    else:
        PODGLAD.proc.kill()
    return True


# ---------- HTTP ----------
class H(BaseHTTPRequestHandler):
    proj: Projekt = None
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *a):
        pass

    def _host_ok(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def odp(self, kod, dane: bytes, typ="application/json; charset=utf-8", extra=None):
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(dane)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(dane)

    def json(self, obj, kod=200):
        self.odp(kod, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def blad(self, kod, msg):
        self.json({"ok": False, "blad": msg}, kod)

    def plik_range(self, p: Path, typ=None):
        size = p.stat().st_size
        typ = typ or mimetypes.guess_type(str(p))[0] or "application/octet-stream"
        rng = self.headers.get("Range")
        a, b, kod = 0, size - 1, 200
        if rng:
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng.strip())
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    a = int(m.group(1))
                    b = int(m.group(2)) if m.group(2) else size - 1
                else:
                    a = max(0, size - int(m.group(2)))
                b = min(b, size - 1)
                if a > b or a >= size:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                kod = 206
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(b - a + 1))
        if kod == 206:
            self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            with open(p, "rb") as f:
                f.seek(a)
                left = b - a + 1
                while left > 0:
                    buf = f.read(min(1 << 20, left))
                    if not buf:
                        break
                    self.wfile.write(buf)
                    left -= len(buf)
        except (ConnectionError, OSError):
            pass

    do_HEAD = lambda self: self.do_GET()

    def do_GET(self):
        if not self._host_ok():
            return self.blad(403, "zly host")
        u = urlparse(self.path)
        path = unquote(u.path)
        q = parse_qs(u.query)
        try:
            if path in ("/", "/index.html"):
                return self.odp(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
            if path == "/api/dane":
                return self.api_dane()
            if path == "/api/fala":
                d = self.proj.wczytaj()
                wav = self.proj.sciezka(d, "audio")
                if not wav or not wav.is_file():
                    return self.blad(404, "brak pliku audio")
                return self.json(licz_fale(wav))
            if path == "/audio":
                d = self.proj.wczytaj()
                wav = self.proj.sciezka(d, "audio")
                if not wav or not wav.is_file():
                    return self.blad(404, "brak pliku audio")
                return self.plik_range(wav)
            if path == "/proxy":
                d = self.proj.wczytaj()
                p = self.proj.proxy(d)
                if not p:
                    return self.blad(404, "brak proxy")
                return self.plik_range(p, "video/mp4")
            if path.startswith("/miniatura/") and path.endswith(".jpg"):
                nazwa = path[len("/miniatura/"):-4]
                d = self.proj.wczytaj()
                p = self.proj.plik_obrazu(d, nazwa)
                if not p:
                    return self.blad(404, "brak obrazu")
                szer = max(40, min(1280, int((q.get("w") or ["160"])[0])))
                return self.odp(200, miniatura(p, szer), "image/jpeg", {"Cache-Control": "max-age=3600"})
            if path == "/klatka":
                d = self.proj.wczytaj()
                p = self.proj.proxy(d)
                if not p:
                    return self.blad(404, "brak proxy")
                t = float((q.get("t") or ["0"])[0])
                szer = max(40, min(640, int((q.get("w") or ["192"])[0])))
                return self.odp(200, klatka_proxy(p, t, szer), "image/jpeg", {"Cache-Control": "max-age=3600"})
            if path.startswith("/podglad/"):
                nazwa = path[len("/podglad/"):]
                if not re.fullmatch(r"podglad_\d+\.mp4", nazwa):
                    return self.blad(404, "?")
                d = self.proj.wczytaj()
                p = self.proj.wyjscie(d) / nazwa
                if not p.is_file():
                    return self.blad(404, "brak pliku")
                return self.plik_range(p, "video/mp4")
            if path == "/api/podglad/stan":
                return self.json(PODGLAD.info())
            if path == "/api/podglady":
                d = self.proj.wczytaj()
                wyj = self.proj.wyjscie(d)
                return self.json({"rendery": [e for e in wczytaj_rendery(self.proj, d) if (wyj / e["plik"]).is_file()]})
            if path == "/api/wersja":
                return self.json({"wersja": wersja_pliku(self.proj.plik)})
            return self.blad(404, "nie ma")
        except (ConnectionError, BrokenPipeError):
            pass
        except Exception as e:  # noqa
            log("BLAD GET", path, repr(e))
            try:
                self.blad(500, str(e))
            except Exception:
                pass

    def api_dane(self):
        d = self.proj.wczytaj()
        mapa, tekst = {"dropy": [], "zdania": [], "bity": []}, []
        pm = self.proj.sciezka(d, "mapa")
        if pm and pm.is_file():
            try:
                mapa = json.loads(pm.read_bytes().decode("utf-8", errors="replace"))
            except Exception as e:
                log("mapa nieczytelna", e)
        pt = self.proj.sciezka(d, "tekst")
        if pt and pt.is_file():
            try:
                t = json.loads(pt.read_bytes().decode("utf-8", errors="replace"))
                if isinstance(t, dict):
                    t = t.get("segments") or t.get("segmenty") or []
                tekst = [{"start": x.get("start"), "end": x.get("end"), "text": x.get("text", "")}
                         for x in t if isinstance(x, dict)]
            except Exception as e:
                log("tekst nieczytelny", e)
        self.json({"wersja": wersja_pliku(self.proj.plik), "dane": d, "mapa": {"dropy": mapa.get("dropy", []), "zdania": mapa.get("zdania", []),
                                         "bity": mapa.get("bity", [])},
                   "tekst": tekst, "proxy_ok": bool(self.proj.proxy(d)), "proxy_wersja": self.proj.proxy_wersja(d), "obrazy": self.proj.lista_obrazow(d), "plik": self.proj.plik.name})

    def tresc(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n).decode("utf-8")) if n else {}

    def do_POST(self):
        if not self._host_ok():
            return self.blad(403, "zly host")
        path = urlparse(self.path).path
        try:
            b = self.tresc()
            qs = parse_qs(urlparse(self.path).query or "")
            auto = (qs.get("auto") or [""])[0] == "1"
            baza = (qs.get("baza") or [""])[0] or None
            if path == "/api/zapisz":
                if not isinstance(b, dict) or not isinstance(b.get("sceny"), list):
                    return self.blad(400, "brak listy scen")
                waliduj_notatki(b)
                r = zapisz_json(self.proj.plik, b, auto, baza)
                zapisz_dziury_md(self.proj.plik, b)
                zapisz_notatki_md(self.proj.plik, b)
                log("zapisano", self.proj.plik, r)
                return self.json(r)
            if path == "/api/podglad":
                t0, t1 = float(b["t0"]), float(b["t1"])
                if not (t1 > t0 >= 0):
                    return self.blad(400, "zly zakres")
                d = b.get("dane")
                wersja = None
                if isinstance(d, dict) and isinstance(d.get("sceny"), list):
                    waliduj_notatki(d)
                    wersja = zapisz_json(self.proj.plik, d, True, b.get("baza") or None).get("wersja")
                    zapisz_dziury_md(self.proj.plik, d)
                    zapisz_notatki_md(self.proj.plik, d)
                try:
                    plik = start_podglad(self.proj, t0, t1, b.get("klucze"))
                except RuntimeError as e:
                    return self.blad(409, str(e))
                return self.json({"ok": True, "plik": plik, "wersja": wersja})
            if path == "/api/podglad/anuluj":
                return self.json({"ok": anuluj_podglad()})
            return self.blad(404, "nie ma")
        except Konflikt as e:
            self.json({"ok": False, "konflikt": True, "blad": str(e), "wersja": wersja_pliku(self.proj.plik)}, 409)
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            self.blad(400, f"zle dane: {e}")
        except Exception as e:  # noqa
            log("BLAD POST", path, repr(e))
            self.blad(500, str(e))


def main():
    if len(sys.argv) < 2:
        print("Uzycie: python -I serwer.py <sceny.json> [port=8910]")
        sys.exit(1)
    plik = Path(sys.argv[1])
    if not plik.is_file():
        print("Nie ma pliku:", plik)
        sys.exit(1)
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8910
    H.proj = Projekt(plik)
    class Serwer(ThreadingHTTPServer):
        def handle_error(self, request, client_address):
            if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
                return  # przegladarka zerwala polaczenie: to nie blad
            super().handle_error(request, client_address)

    srv = Serwer(("127.0.0.1", port), H)
    srv.daemon_threads = True
    log(f"Timeline scen: http://127.0.0.1:{port}/  ({H.proj.plik})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
