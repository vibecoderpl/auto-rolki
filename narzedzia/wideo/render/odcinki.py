"""Render rozdziału odcinkami: każde ujęcie z osi czasu (OS) to osobny odcinek MP4 (H.264) w pamięci `<rozdz>/odcinki/`.
Przy kolejnym renderze przeliczane są tylko odcinki, których odcisk się zmienił; reszta jest brana z pamięci,
obraz sklejany bez ponownego kodowania (ffmpeg concat, -c copy; surowy .h264 tracił znaczniki czasu i dźwięk), dźwięk to jeden miks całego rozdziału (jak w film.py).

    python odcinki.py <rozdz|prolog> [--suchy] [--wymus] [--wyjscie PLIK.mp4]

  --suchy    tylko pokaż, które odcinki trzeba przeliczyć
  --wymus    przelicz wszystkie odcinki
  --zachowaj-odcinki  zachowaj wcześniejsze pliki i dane diagnostyczne renderu
  --wyjscie  zapisz film pod inną ścieżką (domyślnie jak film.py: <rozdz>/rozdz-N.mp4)

Dodatek do film.py (film.py niczego tu nie zmienia; `python film.py N` działa jak wcześniej).

Odcisk odcinka = rozwiązana konfiguracja ujęcia (czasy warstw już w sekundach), jego t0/t1, numery klatek
(i0, i1), indeks na osi, KONIEC rozdziału, W/H/FPS, kod silnika (film, elementy, mapa i silnik.py z narzedzia/wideo/render) + czcionki,
treść plików wskazanych w konfiguracji (tło, warstwy, odbitki, klipy cytatów; cały katalog póz, gdy jest postać).
Dodatkowo każdy worker zapisuje pliki faktycznie otwarte przy renderze klatek odcinka (Image.open, np.load, open);
lista z ich hashami leży obok odcinka i też musi się zgadzać, inaczej odcinek liczy się od nowa.

Dlaczego odcinek = ujęcie i nic nie przecieka między nimi: film.klatka(i) wybiera jedno ujęcie (ktora(t)) i rysuje
tylko z niego; nie ma przenikań między ujęciami (biurko_ab dzieje się wewnątrz jednego ujęcia). Zależności od
pozycji globalnej (ziarno_fx(i) używa globalnego numeru klatki, ściemnienie na początku i końcu używa t i KONIEC)
są w odcisku: i0, i1, t0, KONIEC. Zmiana długości dowolnej sceny przesuwa oś, więc zmienia odcisk wszystkich
dalszych odcinków (a KONIEC: wszystkich) = w praktyce pełny render. Nigdy nie zostaje stary odcinek.

Kafle map (wspolne/mapy/kafle) nie wchodzą do odcisku statycznego: są niezmienną pamięcią OSM (trafiają tylko
do listy plików otwartych, gdy worker je czyta).
"""
import builtins
from collections import Counter
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

if __name__ == "__main__":
    os.environ["ODCINKI"] = "|".join(sys.argv[1:])
_A = os.environ["ODCINKI"].split("|")
sys.argv = ["film.py", _A[0]]
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
import film as F  # noqa: E402

WERSJA = "odcinki-1"
OD = F.R_ / "odcinki"
TRANSPORT = os.environ.get("FILM_TRANSPORT", "auto")
if TRANSPORT not in {"auto", "dx11", "rgb24", "yuv420p"}:
    raise SystemExit("FILM_TRANSPORT: auto, dx11, yuv420p albo rgb24")
FORMAT = TRANSPORT
if FORMAT == "auto":
    FORMAT = "dx11" if os.name == "nt" else "yuv420p"
if not F.G.GPU_WL:
    FORMAT = "rgb24"


def wybierz_format(fmt):
    if F.G.GPU_WL:
        kontekst = F.G.kontekst()
        if kontekst is not None:
            kontekst.format_wyjscia = fmt
            kontekst.blad_transportu = None


# ---------- rejestr plików otwieranych w workerze ----------
_OTWARTE = set()


def _zapisz(p):
    try:
        q = Path(p).resolve()
    except (TypeError, ValueError, OSError):
        return
    if q.is_file() and not str(q).startswith(str(OD.resolve())):
        _OTWARTE.add(str(q))


def _lapacz():
    io, ld, op = Image.open, np.load, builtins.open

    def im_open(fp, *a, **k):
        if isinstance(fp, (str, Path)):
            _zapisz(fp)
        return io(fp, *a, **k)

    def np_load(f, *a, **k):
        if isinstance(f, (str, Path)):
            _zapisz(f)
        return ld(f, *a, **k)

    def b_open(f, mode="r", *a, **k):
        if isinstance(f, (str, Path)) and "r" in mode and "+" not in mode:
            _zapisz(f)
        return op(f, mode, *a, **k)

    Image.open, np.load, builtins.open = im_open, np_load, b_open


if __name__ != "__main__":          # worker (spawn): łap otwierane pliki
    _lapacz()


def kl(i):
    _OTWARTE.clear()
    fr, pomiar = F.klatka_z_pomiarem(i)
    return fr, _OTWARTE.copy(), pomiar


# ---------- odcisk ----------
_H = {}


def hplik(p):
    p = Path(p)
    st = p.stat()
    k = (str(p), st.st_size, st.st_mtime_ns)
    if k not in _H:
        h = hashlib.sha1()
        with builtins.open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        _H[k] = h.hexdigest()
    return _H[k]


def hkatalog(d):
    return hashlib.sha1("".join(f"{q.name}:{hplik(q)}" for q in sorted(Path(d).glob("*")) if q.is_file()).encode()).hexdigest()


def silnik_hash():
    import mapa
    pl = [Path(m.__file__) for m in (F, F.silnik, F.E, mapa, F.G)] + [Path(__file__), Path(__file__).with_name("amf_dx11.py")]          # silnik.py leży w narzedzia/wideo/render
    pl += [Path(f) for f in sorted({F.FONT, F.FONT_SERIF, F.FONT_SERIF_B, F.E.SERIF, F.E.SERIF_B, F.E.REKA})]
    return hashlib.sha1("".join(f"{p.name}:{hplik(p)}" for p in pl).encode()).hexdigest()


def pliki_konfiguracji(s):
    out = set()

    def idz(v):
        if isinstance(v, dict):
            for x in v.values():
                idz(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                idz(x)
        elif isinstance(v, (str, Path)) and len(str(v)) < 400:
            for c in (Path(v), F.WAR / str(v), F.R_ / str(v)):
                try:
                    if c.is_file():
                        out.add(str(c.resolve()))
                except OSError:
                    pass
    idz(s)
    return out


def odcisk(j, s, t0, t1, i0, i1, sh):
    deps = {p: hplik(p) for p in sorted(pliki_konfiguracji(s))}
    extra = {}
    if s.get("postac") or s["typ"] in ("biurko", "biurko_ab"):
        extra["pozy"] = hkatalog(F.POZY)
    if s["typ"] == "cytat":
        extra["klip"] = hplik(F.zrodlo_klipu(s["nr"]))
        extra["klatki"] = hkatalog(F.R_ / "klipy" / s["nr"]) if (F.R_ / "klipy" / s["nr"]).exists() else ""
    d = dict(w=WERSJA, j=j, s=json.dumps(s, sort_keys=True, default=str, ensure_ascii=False), t0=repr(t0), t1=repr(t1),
             i0=i0, i1=i1, koniec=repr(F.KONIEC), whf=(F.W, F.H, F.FPS), silnik=sh, deps=deps, extra=extra, transport=FORMAT, gpu=F.G.GPU_WL)
    return hashlib.sha1(json.dumps(d, sort_keys=True).encode()).hexdigest()[:20]


def wazny(h):
    p, m = OD / f"{h}.mp4", OD / f"{h}.json"
    if not (p.exists() and m.exists()):
        return False
    try:
        meta = json.loads(m.read_text(encoding="utf-8"))
        return all(Path(q).is_file() and hplik(q) == v for q, v in meta["otwarte"].items())
    except (OSError, ValueError, KeyError):
        return False


def liczba_klatek(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0",
                        "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
    try:
        return int(r.stdout.strip().split(",")[0])
    except ValueError as e:
        raise RuntimeError(f"ffprobe: brak liczby klatek w {p}: {r.stderr.strip()}") from e


def koder(p, fmt):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", fmt,
                             "-s", f"{F.W}x{F.H}", "-r", str(F.FPS), "-i", "-", "-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", "18", "-qp_p", "20",  # GPU AMD (proces v31)
                             "-pix_fmt", "yuv420p", "-f", "mp4", str(p)], stdin=subprocess.PIPE)


class ZmianaTransportu(Exception):
    pass


def koduj_odcinek(o, fmt, tmp):
    wybierz_format(fmt)
    otwarte = set()
    pomiary = []
    rozmiar = F.W * F.H * 3 // (2 if fmt == "yuv420p" else 1)
    with koder(tmp, fmt) as ff:
        try:
            for i in range(o["i0"], o["i1"]):
                dane, pliki, pomiar = kl(i)
                if dane is None or dane.nbytes != rozmiar:
                    przyczyna = pomiar[1] or F.G.kontekst().blad_transportu
                    raise ZmianaTransportu(przyczyna or "brak klatki YUV z OpenGL")
                ff.stdin.write(memoryview(dane).cast("B"))
                pomiary.append(pomiar)
                otwarte.update(pliki)
            ff.stdin.close()
            if ff.wait():
                raise RuntimeError(f"ffmpeg: błąd w odcinku {o['nr']} ({fmt})")
        except BaseException:
            if ff.poll() is None:
                ff.kill()
            raise
    return pomiary, otwarte


_MOST_BLAD = None


def koduj_dx11(o, tmp):
    from amf_dx11 import MostAMF, remuksuj

    global _MOST_BLAD
    if _MOST_BLAD is not None:
        raise ZmianaTransportu(_MOST_BLAD)
    ctx = F.G.kontekst()
    if ctx is None:
        raise ZmianaTransportu(F.G.nazwa())
    if ctx.most_amf is None:
        try:
            from multiprocessing.util import Finalize
            ctx.most_amf = MostAMF(ctx.c, F.W, F.H, F.FPS)
            Finalize(None, ctx.most_amf.close, exitpriority=10)
        except (OSError, RuntimeError) as e:
            _MOST_BLAD = str(e)
            raise
    wybierz_format("dx11")
    raw = tmp.with_suffix(".h264")
    pomiary, otwarte = [], set()
    with ctx.most_amf.koduj(raw) as enc:
        for i in range(o["i0"], o["i1"]):
            fr, pliki, pomiar = kl(i)
            if fr is not None or pomiar[1] is not None:
                raise ZmianaTransportu(pomiar[1] or ctx.blad_transportu or "brak powierzchni DX11")
            enc.frame()
            pomiary.append(pomiar)
            otwarte.update(pliki)
    remuksuj(raw, tmp, F.FPS)
    print(f"RENDER AMF | scena={o['nr']} | {enc.output} powierzchni DX11"
          f" | pula w użyciu maks. {enc.max_in_flight}/8"
          f" | oczekiwanie NV12 i SubmitInput={enc.wait_sec:.3f} s", flush=True)
    return pomiary, otwarte


def renderuj_odcinek(o):
    import uuid

    token = uuid.uuid4().hex
    formaty = ("dx11", "yuv420p", "rgb24")
    for fmt in formaty[formaty.index(FORMAT):]:
        tmp = OD / f"{o['h']}.{token}.{fmt}.tmp.mp4"
        try:
            if fmt == "dx11":
                pomiary, otwarte = koduj_dx11(o, tmp)
            else:
                pomiary, otwarte = koduj_odcinek(o, fmt, tmp)
            ile = liczba_klatek(tmp)
            if ile != o["i1"] - o["i0"]:
                raise RuntimeError(f"odcinek {o['nr']}: {ile} klatek zamiast {o['i1'] - o['i0']}")
            break
        except (ZmianaTransportu, OSError, RuntimeError, subprocess.SubprocessError) as e:
            if fmt == "rgb24":
                raise
            print(f"RENDER TRANSPORT ZAPASOWY | scena={o['nr']} | {fmt} | {e}", flush=True)
    meta = dict(nr=o["nr"], i0=o["i0"], i1=o["i1"],
                otwarte={q: hplik(q) for q in sorted(otwarte)})
    zapis_meta = OD / f"{o['h']}.{token}.tmp.json"
    zapis_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, OD / f"{o['h']}.mp4")
    os.replace(zapis_meta, OD / f"{o['h']}.json")
    return o, ile, pomiary, fmt


def main():
    from render_slot import miejsce_renderu

    if "--suchy" in _A[1:]:
        renderuj()
    else:
        with miejsce_renderu(F.R_):
            renderuj()


def renderuj():
    from concurrent.futures import ProcessPoolExecutor
    T0 = time.time()
    F.kontrola_tempa()  # proces filmów: render scenami też nie startuje bez kontroli tempa
    arg = _A[1:]
    n = int(round(F.KONIEC * F.FPS))
    kto = [F.ktora(i / F.FPS) for i in range(n)]
    sh = silnik_hash()
    odc = []
    for j, (s, t0, t1, *_r) in enumerate(F.OS):
        kl_j = [i for i in range(n) if kto[i] == j]
        if not kl_j:
            continue
        i0, i1 = kl_j[0], kl_j[-1] + 1
        assert len(kl_j) == i1 - i0, f"odcinek {s['nr']} nieciągły"
        odc.append(dict(j=j, nr=s["nr"], i0=i0, i1=i1, h=odcisk(j, s, t0, t1, i0, i1, sh)))
    assert odc[0]["i0"] == 0 and odc[-1]["i1"] == n and all(a["i1"] == b["i0"] for a, b in zip(odc, odc[1:]))
    OD.mkdir(exist_ok=True)
    brud = [o for o in odc if "--wymus" in arg or not wazny(o["h"])]
    print(f"odcinki: {len(odc)}, do przeliczenia: {len(brud)} ({sum(o['i1'] - o['i0'] for o in brud)}/{n} klatek): "
          + " ".join(o["nr"] for o in brud), flush=True)
    if "--suchy" in arg:
        return
    pomiar = F.PomiarKlatek()
    transport = Counter()
    if brud:
        print(f"RENDER TRANSPORT | {FORMAT} | kompozycja i koder w workerze odcinka", flush=True)
        try:
            workers = int(os.environ.get("FILM_PROC", 3 if F.G.GPU_WL else 6))
            if workers < 1:
                raise ValueError
        except ValueError:
            raise SystemExit("FILM_PROC musi być dodatnią liczbą całkowitą") from None
        liczba = sum(o["i1"] - o["i0"] for o in brud)
        zrob = 0
        with ProcessPoolExecutor(max_workers=min(workers, len(brud))) as pool:
            for o, ile, pomiary, fmt in pool.map(renderuj_odcinek, brud):
                for i, kl_pomiar in enumerate(pomiary, o["i0"]):
                    pomiar.dodaj(i, kl_pomiar)
                transport[fmt] += ile
                zrob += ile
                print(f"  {o['nr']} ({ile} kl., {fmt})  {zrob}/{liczba}  {time.time() - T0:.0f} s", flush=True)
    aud = F.miks()
    wyj = Path(arg[arg.index("--wyjscie") + 1]) if "--wyjscie" in arg else F.R_ / ("prolog.mp4" if F.PROLOG else f"rozdz-{F.ROZ}.mp4")
    caly = OD / "_lista.txt"
    caly.write_text("".join(f"file '{o['h']}.mp4'\n" for o in odc), encoding="utf-8")
    tmp = wyj.with_name(wyj.stem + ".tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(caly),
                    "-i", str(aud), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-ar", str(F.SR), "-af", "apad", "-t", f"{n / F.FPS:.6f}", str(tmp)], check=True)   # dźwięk dopełniony do pełnej długości obrazu
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", str(tmp)], capture_output=True, text=True)
    ile = int(r.stdout.strip().split(",")[0])
    if ile != n:
        raise SystemExit(f"film: {ile} klatek zamiast {n} (zostawiony {tmp})")
    os.replace(tmp, wyj)
    if "--zachowaj-odcinki" not in arg:
        zywe = {f"{o['h']}.{ext}" for o in odc for ext in ("json", "mp4")}
        for p in OD.glob("*"):
            if p.is_file() and p.name not in zywe:
                p.unlink()
    print(f"{wyj}  ({n} klatek, przeliczone odcinki: {len(brud)}/{len(odc)}, {time.time() - T0:.0f} s)")
    print("RENDER TRANSPORT PODSUMOWANIE | " +
          " ".join(f"{fmt}={transport[fmt]}" for fmt in ("dx11", "yuv420p", "rgb24")))
    pomiar.podsumowanie(n)


if __name__ == "__main__":
    main()
