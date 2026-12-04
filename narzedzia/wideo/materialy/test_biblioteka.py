"""Czy skrypty pobierające biorą źródło z biblioteki zamiast z sieci. python -I -X utf8 test_biblioteka.py
Wszystko w folderze tymczasowym: sztuczna biblioteka (BIBLIOTEKA_DIR), sztuczny film, fałszywy yt-dlp (tylko zapisuje
wywołanie), sieć zablokowana przez martwe proxy. Nowy adres ma iść zwykłą drogą (wywołanie yt-dlp / próba połączenia).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TU = Path(__file__).resolve().parent
ZESTAW = TU.parent
YT_Z, YT_N = "https://www.youtube.com/watch?v=mom7N51AsyA", "https://www.youtube.com/watch?v=NOWYadres00"
IMG_Z = "http://zdjecia.invalid/foto.jpg?id=1&w=2"
IMG_N = "http://zdjecia.invalid/foto.jpg?id=1&w=3"           # różni się dopiero po „&”
WIKI_Z = "https://upload.wikimedia.org/wikipedia/commons/a/ab/Robot.jpg"
WIKI_N = "https://upload.wikimedia.org/wikipedia/commons/a/ab/Inny.jpg"


def ffmpeg(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def film_testowy(cel, sek, wys):
    ffmpeg("-f", "lavfi", "-i", f"testsrc=size={wys * 16 // 9}x{wys}:rate=25", "-f", "lavfi", "-i", "sine=frequency=300",
           "-t", sek, "-c:v", "h264_amf", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", cel)


def dlugosc(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout)


def pisz(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(o if isinstance(o, str) else json.dumps(o, ensure_ascii=False), encoding="utf-8")


with tempfile.TemporaryDirectory(prefix="biblioteka-test-", ignore_cleanup_errors=True) as tmp:
    T = Path(tmp)
    B, F, LOG = T / "biblioteka", T / "film", T / "yt-wywolania.txt"
    (B / "f").mkdir(parents=True)
    film_testowy(B / "f/caly.mp4", 40, 1080)
    film_testowy(B / "f/wycinek.mp4", 10, 1080)           # wycinek nie może zastąpić całości
    from PIL import Image
    Image.new("RGB", (800, 600), (20, 120, 90)).save(B / "f/foto.jpg")
    wpisy = [dict(id="a", url=YT_Z, wysokosc=1080, dlugosc_s=40, tytul="T", autor="A",
                  pliki=["f/wycinek.mp4", "f/caly.mp4", "f/nie-ma.mp4", "f/x.jpg (+ kolejne)"]),
             dict(id="b", url=IMG_Z, pliki=["f/foto.jpg"]),
             dict(id="c", url=WIKI_Z, pliki=["f/foto.jpg"]),
             dict(id="d", url="https://www.youtube.com/watch?v=BRAKplikow0", dlugosc_s=40, wysokosc=1080, pliki=["f/nie-ma.mp4"])]
    pisz(B / "indeks.jsonl", "".join(json.dumps(w) + "\n" for w in wpisy))

    # fałszywy yt-dlp jako .exe (argumenty z < > psułyby plik .cmd); kompilator C# jest częścią Windows
    atrapa = T / "yt.exe"
    pisz(T / "yt.cs", 'class P { static int Main() { System.IO.File.AppendAllText(System.Environment.GetEnvironmentVariable("YT_LOG"),'
                      ' "wywolanie "); System.Console.Error.WriteLine("ERROR: atrapa"); return 1; } }')
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([str(csc), "/nologo", f"/out:{atrapa}", str(T / "yt.cs")], check=True, capture_output=True)
    pisz(F / "film.json", dict(bohater="x", bohater_dopelniacz="x", bohater_miejscownik="x", folder_filmu=".",
                               yt_dlp=str(atrapa), codex_exe=str(atrapa), codex_model="x", slowa_kluczowe=["x"], port_timeline=1))
    env = {**os.environ, "BIBLIOTEKA_DIR": str(B), "HTTP_PROXY": "http://127.0.0.1:1", "HTTPS_PROXY": "http://127.0.0.1:1",
           "NO_PROXY": "", "KLIPY_PAUZA": "0", "YT_LOG": str(LOG)}

    def uruchom(skrypt, *args, cwd=F):
        if LOG.exists():
            LOG.unlink()
        r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(skrypt), *args], cwd=cwd, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        assert r.returncode == 0, f"{skrypt}: {r.stdout}\n{r.stderr}"
        return r.stdout, len(LOG.read_text().split()) if LOG.exists() else 0

    # ---- klipy: sceny z &t= ----
    def sceny(adres):
        pisz(F / "04-scenariusz/sceny.json", {"sceny": [{"nr": "1.01", "wideo": adres + "&t=10", "czas": 5, "mat": "", "alt": ""}]})

    sceny(YT_Z)
    out, yt = uruchom(TU / "klipy-4b.py", "--film", str(F))
    klip = F / "05-timeline/klipy/1.01.mp4"
    assert yt == 0 and "z biblioteki" in out and "caly.mp4" in out and abs(dlugosc(klip) - 9) < 0.3, out
    print("OK klipy-4b: z biblioteki, odcinek 8-17 s, bez yt-dlp")
    klip.unlink()
    (F / "05-timeline/klipy/stan-4b.json").unlink()
    out, yt = uruchom(TU / "klipy-calosc.py", "--film", str(F))
    assert yt == 0 and "z biblioteki" in out and klip.exists(), out
    assert abs(dlugosc(F / "05-timeline/klipy/calosc/mom7N51AsyA.mp4") - 40) < 0.3
    print("OK klipy-calosc: z biblioteki, bez yt-dlp")
    out, yt = uruchom(TU / "klipy-hd.py", "--film", str(F))
    assert yt == 0 and "z biblioteki" in out and (F / "05-timeline/klipy/calosc-hd/mom7N51AsyA.mp4").exists(), out
    print("OK klipy-hd: z biblioteki, bez yt-dlp")

    shutil.rmtree(F / "05-timeline")
    for adres in (YT_N, "https://www.youtube.com/watch?v=BRAKplikow0"):
        sceny(adres)
        for skrypt in ("klipy-4b.py", "klipy-calosc.py"):
            out, yt = uruchom(TU / skrypt, "--film", str(F))
            assert yt >= 1 and "z biblioteki" not in out, (skrypt, adres, out)
            shutil.rmtree(F / "05-timeline")
    print("OK klipy-4b i klipy-calosc: nowy adres i wpis bez pliku na dysku idą do yt-dlp")

    # ---- klipy-hd z nowym adresem (potrzebuje obecnego klipu) ----
    sceny(YT_N)
    (F / "05-timeline/klipy").mkdir(parents=True)
    film_testowy(F / "05-timeline/klipy/1.01.mp4", 5, 360)
    out, yt = uruchom(TU / "klipy-hd.py", "--film", str(F))
    assert yt >= 1 and "z biblioteki" not in out, out
    print("OK klipy-hd: nowy adres idzie do yt-dlp")

    # ---- podgląd 360p ----
    pisz(F / "03-material/lista.jsonl", "".join(json.dumps(dict(id=i, url=u, opis="o", okres=1)) + "\n"
                                                  for i, u in (("stare", YT_Z), ("nowe", YT_N))))
    out, yt = uruchom(TU / "podglad-360.py", "--film", str(F))
    meta = json.loads((F / "03-material/360/meta.json").read_text(encoding="utf-8"))
    assert yt == 1 and "stare: z biblioteki" in out and "OK stare" in out and "BRAK nowe" in out, out
    assert list(meta) == ["stare"] and meta["stare"]["wysokosc_podgladu"] == 360 and meta["stare"]["autor"] == "A", meta
    print("OK podglad-360: stare z biblioteki (360p), nowe przez yt-dlp")

    # ---- zdjęcia ----
    def katalog_zdjec(*adresy):
        ids = [f"m-{n}" for n in range(1, len(adresy) + 1)]
        pisz(F / "02-research/materialy.json", {"pozycje": [dict(id=i, url=u) for i, u in zip(ids, adresy)]})
        pisz(F / "04-scenariusz/sceny.json", {"sceny": [{"mat": i, "alt": ""} for i in ids]})

    def meta4a():
        return json.loads((F / "02-research/pliki/meta-4a.json").read_text(encoding="utf-8"))

    katalog_zdjec(IMG_Z, IMG_N)
    out, _ = uruchom(TU / "pobierz-4a.py", "--film", str(F))
    m = meta4a()
    assert m["m-1"]["ok"] and m["m-1"]["nota"] == "z biblioteki" and not m["m-2"]["ok"], (out, m)
    assert (F / "02-research/pliki/m-1.jpg").read_bytes() == (B / "f/foto.jpg").read_bytes()
    print("OK pobierz-4a: zdjęcie z biblioteki; adres różny po „&” pobierany normalnie")
    shutil.rmtree(F / "02-research")

    katalog_zdjec(WIKI_Z, WIKI_N)
    out, _ = uruchom(TU / "wikimedia-4b.py", "--film", str(F))
    m = meta4a()
    assert m["m-1"]["ok"] and "z biblioteki" in out and "4b:" in m["m-2"]["blad"], (out, m)
    print("OK wikimedia-4b: z biblioteki bez API; nowe pyta API")

    # gemini-kandydaci jest kopiowany do <film>/narzedzia; test: kopia obok kopii biblioteka.py
    (T / "narzedzia-wideo/materialy").mkdir(parents=True)
    shutil.copy(TU / "biblioteka.py", T / "narzedzia-wideo/materialy/biblioteka.py")
    (F / "narzedzia").mkdir()
    shutil.copy(TU / "gemini-kandydaci.py", F / "narzedzia/gemini-kandydaci.py")
    pisz(F / "02-research/materialy.json", {"pozycje": []})
    pisz(F / "02-research/braki-4b/okres-1/wynik.md",
         "".join(json.dumps(dict(url=u, opis="o", scena=str(n))) + "\n" for n, u in enumerate((IMG_Z, IMG_N))))
    out, _ = uruchom(F / "narzedzia/gemini-kandydaci.py")
    m = json.loads((F / "02-research/pliki/meta-4b.json").read_text(encoding="utf-8"))
    assert m["g4b-001"]["ok"] and "z biblioteki" in out and not m["g4b-002"]["ok"], (out, m)
    print("OK gemini-kandydaci: z biblioteki; nowe pobierane normalnie")
    print("WSZYSTKO OK")
