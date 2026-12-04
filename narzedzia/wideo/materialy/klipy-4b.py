"""Krok 4a: pobiera fragmenty klipow (yt-dlp --download-sections, 720p) do 05-timeline/klipy/<nr>.mp4.
Po kolei, przerwa ~10 s. Stan: 05-timeline/klipy/stan-4b.json. Uzycie: python -I klipy-4b.py [--film FOLDER]"""
import json, os, re, subprocess, sys, time
from pathlib import Path
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
# wspólna biblioteka materiałów (w17): przed pobraniem sprawdzamy, czy źródło już mamy
for _p in Path(__file__).resolve().parents:
    if (_p / "narzedzia-wideo" / "materialy" / "biblioteka.py").is_file():
        sys.path.append(str(_p / "narzedzia-wideo" / "materialy"))
        break
import biblioteka
USTAWIENIA, args = wczytaj(sys.argv[1:])
sys.stdout.reconfigure(encoding="utf-8")
F = USTAWIENIA["folder_filmu"]
K = os.path.join(F, "05-timeline", "klipy")
os.makedirs(K, exist_ok=True)
ST = os.path.join(K, "stan-4b.json")
YT = str(USTAWIENIA["yt_dlp"])
sc = json.load(open(os.path.join(F, "04-scenariusz", "sceny.json"), encoding="utf-8"))["sceny"]
stan = json.load(open(ST, encoding="utf-8")) if os.path.exists(ST) else {}
blok = 0
for x in sc:
    if not x.get("wideo"):
        continue
    nr = x["nr"]
    out = os.path.join(K, nr + ".mp4")
    if os.path.exists(out) and os.path.getsize(out) > 50000:
        stan[nr] = {"ok": True}
        continue
    lib = biblioteka.wideo(re.sub(r"[?&]t=\d+s?", "", x["wideo"]), 720)
    if not lib and stan.get(nr, {}).get("ok") is False and stan[nr].get("final"):
        continue
    t = int(re.search(r"[?&]t=(\d+)", x["wideo"]).group(1))
    dur = x["czas"] or 12
    a, b = max(0, t - 2), t + dur + 2
    url = re.sub(r"&t=\d+s?", "", x["wideo"])
    if lib:      # całe nagranie jest w bibliotece: tniemy ten sam odcinek zamiast pobierać
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(a), "-i", str(lib), "-t", str(b - a),
                        "-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp", "-qp_i", "18", "-qp_p", "20",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out])
        if os.path.exists(out) and os.path.getsize(out) > 50000:
            stan[nr] = {"ok": True, "sekcja": f"{a}-{b}", "blad": "", "zrodlo": "biblioteka"}
            print("z biblioteki", nr, lib.name, f"{a}-{b} s", flush=True)
            json.dump(stan, open(ST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            continue
        print("biblioteka: cięcie nieudane, pobieram", nr, flush=True)
        if os.path.exists(out):
            os.replace(out, out + ".nieudane")
    cmd = [YT, "--no-playlist", "-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4",
           "--download-sections", f"*{a}-{b}", "-o", out, url]
    elog = os.path.join(K, "yt-err.txt")
    with open(elog, "w", encoding="utf-8") as ef:
        pr = subprocess.Popen(cmd, stdout=ef, stderr=subprocess.STDOUT)
        try:
            pr.wait(timeout=240)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pr.pid)], capture_output=True)
            ef.write("timeout 240 s")
    class R: pass
    r = R()
    r.stderr = open(elog, encoding="utf-8", errors="replace").read()
    ok = os.path.exists(out) and os.path.getsize(out) > 50000
    err = (r.stderr or "").strip().splitlines()[-1][:160] if not ok and r.stderr else ""
    stan[nr] = {"ok": ok, "sekcja": f"{a}-{b}", "blad": err}
    print("OK " if ok else "BRAK", nr, err, flush=True)
    json.dump(stan, open(ST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not ok and ("Sign in" in err or "bot" in err.lower()):
        blok += 1
        if blok >= 1:
            print("BLOKADA YouTube, przerywam od razu (4b)", flush=True)
            break
        time.sleep(60)
    else:
        blok = 0 if ok else blok
    time.sleep(20)
print("KONIEC", sum(1 for v in stan.values() if v.get("ok")), "z", len(stan))
