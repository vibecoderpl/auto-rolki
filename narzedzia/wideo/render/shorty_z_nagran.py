"""Shorty pionowe z nagrań gotowego filmu (wersja 1, 27.11.2026; kopia silnika z filmu o robotach).
Kawałki gotowego filmu (obraz + głos i tło z rozdziałów), tempo, kadr 9:16, napisy ze słów, muzyka pod głosem.

  python shorty_z_nagran.py <numer> --film <folder z film.json> [--ustawienia shorty.json] [--wynik plik.mp4]

Ustawienia filmu (kawałki, tempo, muzyka, style, poprawki napisów) w <folder>/08-shorty/shorty.json (opis: README.md).
Wynik: 08-shorty/short_<numer>.mp4 + .json (czasy napisów); istniejący plik zostaje jako kopia .przed-<czas>.
Pliki robocze idą do folderu tymczasowego.
"""
from fonty import sciezka as _font  # czcionki bez ścieżek Windows (render/fonty.py)
import argparse, json, os, re, shutil, subprocess, sys, tempfile, wave
from pathlib import Path
from time import time_ns
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parents[1]))     # -I nie dodaje folderów
from film_ustawienia import wczytaj  # noqa: E402

W, H, FPS, SR = 1080, 1920, 25, 48000
FONT = _font("seguibl.ttf")
AMF = ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp"]


def wav_czytaj(p, od, do):
    a = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{od:.3f}", "-to", f"{do:.3f}", "-i", str(p), "-ac", "1", "-ar", str(SR),
                        "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(a, np.float32).copy()


def tempo(x, t, praca, nazwa):
    src, dst = praca / f"{nazwa}-in.wav", praca / f"{nazwa}-out.wav"
    zapisz_wav(src, x)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", f"atempo={t}", "-ar", str(SR), "-ac", "1", str(dst)], check=True)
    return wav_czytaj(dst, 0, 9999)


def zapisz_wav(p, x, ch=1):
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(p), "wb") as f:
        f.setnchannels(ch); f.setsampwidth(2); f.setframerate(SR); f.writeframes(y.tobytes())


def rms(x):
    return float(np.sqrt(np.mean(x ** 2) + 1e-12))


def napisy_scal(slowa, doklej, scal):
    """Słowa z transkrypcji -> słowa na ekran: przecinki i % do poprzedniego, `doklej` = {słowo: co dokleić},
    `scal` = [{"wzor": [regex, ...], "wynik": "{0} 900"}] dla ostatnich słów (np. rozbita liczba)."""
    sk = []
    for a, e, w in slowa:
        if sk and (w.startswith(",") or w == "%" or w in doklej):
            pa, pe, pw = sk[-1]
            sk[-1] = (pa, e, pw + doklej.get(w, w))
            continue
        for r in scal:
            k = len(r["wzor"]) - 1
            if len(sk) < k:
                continue
            czesci = [x[2] for x in sk[len(sk) - k:]] + [w]
            if all(re.fullmatch(x, y) for x, y in zip(r["wzor"], czesci)):
                pa = sk[len(sk) - k][0] if k else a
                del sk[len(sk) - k:]
                sk.append((pa, e, r["wynik"].format(*czesci)))
                break
        else:
            sk.append((a, e, w))
    return sk


def zachowaj(p):
    if p.exists():
        p.rename(p.with_name(f"{p.name}.przed-{time_ns()}"))


def zrob(n, c, u, film, wynik, praca):
    """n: numer, c: short z ustawień, u: całe ustawienia, film: folder filmu, wynik: mp4, praca: folder tymczasowy."""
    P = film / "06-produkcja"
    obraz = film / u.get("obraz_filmu", "06-produkcja/test/film-obraz.mp4")
    muzyka_dir = film / u.get("folder_muzyki", "06-produkcja/muzyka")
    START = u["start_rozdzialow"]
    POPRAWKI = u.get("poprawki", {})
    styl = u["style"][c["styl"]]
    T = c["tempo"]
    slowa = json.loads((film / u.get("slowa", "08-shorty/praca/slowa.json")).read_text(encoding="utf-8"))
    wszystkie = sum(slowa.values(), [])
    # --- dźwięk głosu i tła, napisy ---
    glos, tlo, napisy, t0 = [], [], [], 0.0
    for r, od, do in c["seg"]:
        s = START[r]
        g = wav_czytaj(P / f"rozdz-{r}" / "audio" / "glos-i-klipy.wav", od - s, do - s)
        b = wav_czytaj(P / f"rozdz-{r}" / "audio" / "tlo.wav", od - s, do - s)
        glos.append(g); tlo.append(b)
        for a, e, w in wszystkie:
            if a >= od - 0.05 and a < do - 0.02:
                w = w.strip()
                w = c.get("fix", {}).get(w, POPRAWKI.get(w, w))
                napisy.append((t0 + (a - od) / T, t0 + (e - od) / T, w))
        t0 += (do - od) / T
    napisy = napisy_scal(napisy, u.get("doklej", {}), u.get("scal", []))
    glos = tempo(np.concatenate(glos), T, praca, f"g{n}")
    tlo = tempo(np.concatenate(tlo), T, praca, f"t{n}")
    dl_glos = len(glos) / SR
    koniec_glosu = napisy[-1][1]
    dl = koniec_glosu + 0.75
    N = int(dl * SR)
    glos = np.pad(glos, (0, max(0, N - len(glos))))[:N]
    tlo = np.pad(tlo, (0, max(0, N - len(tlo))))[:N]
    # muzyka: 19 dB pod głosem, po ostatnim słowie pełna (ok. 6 dB pod głosem), krótki koniec
    m = wav_czytaj(muzyka_dir / c["muzyka"], c["muz_od"], c["muz_od"] + dl + 1)
    m = np.pad(m, (0, max(0, N - len(m))))[:N]
    v = rms(glos[glos ** 2 > 1e-5]) if np.any(glos ** 2 > 1e-5) else 0.05
    pod, pelna = v * 10 ** (-19 / 20), v * 10 ** (-6 / 20)
    t = np.arange(N) / SR
    k = np.clip((t - koniec_glosu - 0.05) / 0.35, 0, 1)
    gain = (pod + (pelna - pod) * k) / (rms(m) + 1e-9)
    fade = np.clip((dl - t) / 0.25, 0, 1)
    miks = glos + tlo * 0.6 + m * gain * fade
    zapisz_wav(praca / f"miks{n}.wav", miks)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(praca / f"miks{n}.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-ar", str(SR), "-ac", "2", str(praca / f"miks{n}-norm.wav")], check=True)
    # --- obraz: kawałki filmu, przyspieszone ---
    lista = []
    kawalki = []
    for i, (r, od, do) in enumerate(c["seg"]):
        kawalki += c.get("obraz", {}).get(str(i), [(od, do)])
    for i, (od, do) in enumerate(kawalki):
        out = praca / f"v{n}_{i}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{od:.3f}", "-to", f"{do:.3f}", "-i", str(obraz), "-an",
                        "-vf", f"setpts=(PTS-STARTPTS)/{T},fps={FPS}", *AMF, "-qp_i", "12", "-qp_p", "12",
                        "-pix_fmt", "yuv420p", str(out)], check=True)
        lista.append(out)
    # --- napisy po 3-5 słów ---
    grupy, cur = [], []
    for w in napisy:
        cur.append(w)
        if len(cur) >= 4 or w[2].endswith((".", ",", "?", ":")) and len(cur) >= 3 or w[2].endswith("."):
            grupy.append(cur); cur = []
    if cur:
        grupy.append(cur)
    scal = []
    for g in grupy:  # bez pojedynczych słów na ekranie
        if len(g) == 1 and scal and len(scal[-1]) <= 4:
            scal[-1] = scal[-1] + g
        else:
            scal.append(g)
    grupy = scal
    akcent = tuple(styl["akcent"])
    font = ImageFont.truetype(FONT, 76)

    def napis_kl(grupa, teraz):
        im = Image.new("RGBA", (W, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        slowa_g = [w for _, _, w in grupa]
        tekst = " ".join(slowa_g).upper()
        # akcent: najdłuższe słowo albo liczba
        idx = max(range(len(slowa_g)), key=lambda i: (any(ch.isdigit() for ch in slowa_g[i]), len(slowa_g[i])))
        linie, l = [], []
        for i, w in enumerate(slowa_g):
            l.append((i, w.upper()))
            if d.textlength(" ".join(x for _, x in l), font=font) > W - 140:
                l.pop(); linie.append(l); l = [(i, w.upper())]
        linie.append(l)
        y = 10
        for l in linie:
            szer = d.textlength(" ".join(x for _, x in l), font=font)
            x = (W - szer) / 2
            for i, w in l:
                kol = akcent if i == idx else (255, 255, 255)
                d.text((x, y), w, font=font, fill=kol, stroke_width=7, stroke_fill=(0, 0, 0))
                x += d.textlength(w + " ", font=font)
            y += 92
        return np.asarray(im)

    cache = {}
    nowy = praca / "short.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(praca / f"miks{n}-norm.wav"), "-map", "0:v", "-map", "1:a", *AMF,
           "-qp_i", "18", "-qp_p", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", str(nowy)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nkl = int(round(dl * FPS))
    caps = [cv2.VideoCapture(str(p)) for p in lista]
    ci, last = 0, None
    box = 1080
    y0 = 330
    kolor = np.array(styl.get("kolor_tla", [0, 0, 0])[::-1], np.float32)  # BGR
    udzial = styl.get("udzial_koloru", 0.0)
    linie = tuple(styl["linie"][::-1]) if "linie" in styl else None
    for f in range(nkl):
        tt = f / FPS
        fr = None
        while ci < len(caps):
            ok, fr = caps[ci].read()
            if ok:
                break
            ci += 1
            fr = None
        if fr is None:
            fr = last
        last = fr
        fr = cv2.resize(fr, (1920, 1080))
        # tło: rozmyty, przyciemniony kadr
        bg = cv2.resize(fr, (int(1920 * H / 1080), H))
        x = (bg.shape[1] - W) // 2
        bg = cv2.GaussianBlur(bg[:, x:x + W], (0, 0), 28).astype(np.float32)
        bg = bg * styl["jasnosc_tla"] + kolor * udzial
        can = bg.astype(np.uint8)
        rog = np.concatenate([fr[:40, :40].reshape(-1, 3), fr[:40, -40:].reshape(-1, 3), fr[-40:, -40:].reshape(-1, 3)]).mean(0)
        plansza = rog[2] > 200 and rog[1] > 200 and rog[0] > 185 and abs(float(rog[2]) - float(rog[0])) < 40
        if plansza:
            kol = np.median(fr[:60].reshape(-1, 3), 0).astype(np.uint8)
            can[y0:y0 + box, :] = kol
            mal = cv2.resize(fr, (W, int(W * 1080 / 1920)), interpolation=cv2.INTER_AREA)
            yy0 = y0 + (box - mal.shape[0]) // 2
            can[yy0:yy0 + mal.shape[0], :] = mal
        else:
            can[y0:y0 + box, :] = fr[:, 420:1500]
        if linie:
            cv2.line(can, (0, y0 - 6), (W, y0 - 6), linie, 3)
            cv2.line(can, (0, y0 + box + 5), (W, y0 + box + 5), linie, 3)
        # napis
        g = next((g for g in grupy if g[0][0] - 0.05 <= tt <= g[-1][1] + 0.12), None)
        if g:
            key = id(g)
            if key not in cache:
                cache[key] = napis_kl(g, tt)
            ov = cache[key]
            yy = y0 + box + 70
            a = ov[..., 3:4].astype(np.float32) / 255
            reg = can[yy:yy + ov.shape[0]].astype(np.float32)
            rgb = ov[..., :3][..., ::-1].astype(np.float32)
            can[yy:yy + ov.shape[0]] = (reg * (1 - a) + rgb * a).astype(np.uint8)
        pr.stdin.write(can.tobytes())
    for cap in caps:
        cap.release()
    pr.stdin.close()
    if pr.wait():
        raise SystemExit("ffmpeg: błąd kodowania shorta")
    wynik.parent.mkdir(parents=True, exist_ok=True)
    opis = wynik.with_suffix(".json")
    zachowaj(wynik)
    zachowaj(opis)
    shutil.move(str(nowy), str(wynik))
    opis.write_text(json.dumps({"dlugosc": dl, "napisy": [[g[0][0], g[-1][1], ' '.join(w for _, _, w in g)] for g in grupy]},
                               ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"{wynik}: {dl:.2f} s, głos {dl_glos:.2f} s, napisy {len(grupy)}, styl {c['styl']}")


def main(argv):
    if "--film" not in " ".join(argv) and not os.environ.get("FILM_DIR"):
        raise SystemExit("podaj --film <folder filmu>")
    ustawienia_filmu, reszta = wczytaj(argv)
    a = argparse.ArgumentParser()
    a.add_argument("numer")
    a.add_argument("--ustawienia", type=Path)
    a.add_argument("--wynik", type=Path)
    a = a.parse_args(reszta)
    film = ustawienia_filmu["folder_filmu"]
    u = json.loads((a.ustawienia or film / "08-shorty" / "shorty.json").read_text(encoding="utf-8-sig"))
    if a.numer not in u["shorty"]:
        raise SystemExit(f"brak shorta {a.numer}; są: {', '.join(u['shorty'])}")
    wynik = (a.wynik or film / "08-shorty" / f"short_{a.numer}.mp4").resolve()
    with tempfile.TemporaryDirectory(prefix="short-", ignore_cleanup_errors=True) as tmp:
        zrob(a.numer, u["shorty"][a.numer], u, film, wynik, Path(tmp))


if __name__ == "__main__":
    main(sys.argv[1:])
