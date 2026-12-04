"""PRZYKŁAD z jednego filmu: START, POPRAWKI i SHORTY to jego dane. Skopiuj do <film>/08-shorty/praca/ i podmień.
Short pionowy z gotowego filmu: kawałki filmu (obraz + głos z rozdziału), tempo, kadr 9:16, napisy, muzyka.
Użycie: python robshort.py 1|2   -> ../short_<n>.mp4
Obraz: film-obraz.mp4 (bez podpisów nie da się, więc kadr kwadratowy ze środka wycina podpis z lewego dolnego rogu).
Głos: rozdz-N/audio/glos-i-klipy.wav (+ tło), czas = czas filmu - start rozdziału. Muzyka osobno, ok. 19 dB pod głosem, po głosie pełna.
"""
import json, subprocess, sys, wave
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

H_ = Path(__file__).resolve().parent
F = H_.parents[1]
P = F / "06-produkcja"
OBRAZ = P / "test" / "film-obraz.mp4"
START = {"1": 94.36, "3": 550.28, "4": 838.04}
W, H, FPS, SR = 1080, 1920, 25, 48000
import os
sys.path.insert(0, os.environ.get("WIDEO_RENDER", str(Path(__file__).resolve().parent)))  # fonty.py z narzedzia/wideo/render
from fonty import sciezka as _font  # noqa: E402
FONT = _font("seguibl.ttf")
POPRAWKI = {"Noethics": "Noetix", "Noetics": "Noetix", "Ayer,": "AIR,", "udowalniać,": "udowadniać,", "9998": "9 998"}

SHORTY = {
    1: dict(styl="klasyczny", tempo=1.2, muzyka="Teasing the King - Nathan Moore.mp3", muz_od=22.0,
            seg=[("1", 104.00, 107.06), ("1", 109.02, 113.46), ("1", 113.62, 121.52), ("4", 960.06, 964.36), ("4", 944.10, 949.34), ("4", 964.54, 967.84)],
            obraz={2: [(113.62, 116.40), (13.0, 15.6), (20.5, 23.02)], 3: [(929.4, 931.4), (962.06, 964.36)], 4: [(944.10, 946.70), (954.0, 956.64)]},
            fix={"emisyjnej,": "emisyjnej.", "magisterską": "magisterską.", "juanów,": "juanów."}),
    2: dict(styl="turkus", tempo=1.22, muzyka="Bullish - Density & Time.mp3", muz_od=4.0,
            seg=[("4", 896.20, 899.78), ("4", 904.44, 911.36), ("4", 913.60, 915.74), ("4", 917.96, 927.80), ("3", 757.58, 762.05)],
            fix={"70": "17", "złotych": "złotych."}),
}


def wav_czytaj(p, od, do):
    a = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{od:.3f}", "-to", f"{do:.3f}", "-i", str(p), "-ac", "1", "-ar", str(SR),
                        "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(a, np.float32).copy()


def tempo(x, t, nazwa):
    src, dst = H_ / f"{nazwa}-in.wav", H_ / f"{nazwa}-out.wav"
    zapisz_wav(src, x)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", f"atempo={t}", "-ar", str(SR), "-ac", "1", str(dst)], check=True)
    return wav_czytaj(dst, 0, 9999)


def zapisz_wav(p, x, ch=1):
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(p), "wb") as f:
        f.setnchannels(ch); f.setsampwidth(2); f.setframerate(SR); f.writeframes(y.tobytes())


def rms(x):
    return float(np.sqrt(np.mean(x ** 2) + 1e-12))


def main(n):
    c = SHORTY[n]
    T = c["tempo"]
    slowa = json.load(open(H_ / "slowa.json", encoding="utf-8"))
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
                w = c["fix"].get(w, POPRAWKI.get(w, w))
                napisy.append((t0 + (a - od) / T, t0 + (e - od) / T, w))
        t0 += (do - od) / T
    sk = []
    for a, e, w in napisy:
        if sk and (w.startswith(",") or w in ("%", "-Dog.")):
            pa, pe, pw = sk[-1]
            sk[-1] = (pa, e, pw + ("Dog." if w == "-Dog." else w))
            continue
        if len(sk) > 1 and w == "dziewięciuset" and sk[-1][2] == "tysięcy" and sk[-2][2].isdigit():
            sk.pop()
            pa, pe, pw = sk[-1]
            sk[-1] = (pa, e, pw + " 900")
            continue
        sk.append((a, e, w))
    napisy = sk
    glos = tempo(np.concatenate(glos), T, f"g{n}")
    tlo = tempo(np.concatenate(tlo), T, f"t{n}")
    dl_glos = len(glos) / SR
    koniec_glosu = napisy[-1][1]
    dl = koniec_glosu + 0.75
    N = int(dl * SR)
    glos = np.pad(glos, (0, max(0, N - len(glos))))[:N]
    tlo = np.pad(tlo, (0, max(0, N - len(tlo))))[:N]
    # muzyka: 19 dB pod głosem, po ostatnim słowie pełna (ok. 6 dB pod głosem), krótki koniec
    m = wav_czytaj(P / "muzyka" / c["muzyka"], c["muz_od"], c["muz_od"] + dl + 1)
    m = np.pad(m, (0, max(0, N - len(m))))[:N]
    v = rms(glos[glos ** 2 > 1e-5]) if np.any(glos ** 2 > 1e-5) else 0.05
    pod, pelna = v * 10 ** (-19 / 20), v * 10 ** (-6 / 20)
    t = np.arange(N) / SR
    k = np.clip((t - koniec_glosu - 0.05) / 0.35, 0, 1)
    gain = (pod + (pelna - pod) * k) / (rms(m) + 1e-9)
    fade = np.clip((dl - t) / 0.25, 0, 1)
    miks = glos + tlo * 0.6 + m * gain * fade
    zapisz_wav(H_ / f"miks{n}.wav", miks)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(H_ / f"miks{n}.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-ar", str(SR), "-ac", "2", str(H_ / f"miks{n}-norm.wav")], check=True)
    # --- obraz: kawałki filmu, przyspieszone ---
    lista = []
    kawalki = []
    for i, (r, od, do) in enumerate(c["seg"]):
        kawalki += c.get("obraz", {}).get(i, [(od, do)])
    for i, (od, do) in enumerate(kawalki):
        out = H_ / f"v{n}_{i}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{od:.3f}", "-to", f"{do:.3f}", "-i", str(OBRAZ), "-an",
                        "-vf", f"setpts=(PTS-STARTPTS)/{T},fps={FPS}", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", str(out)], check=True)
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
    akcent = (255, 214, 10) if c["styl"] == "klasyczny" else (64, 230, 230)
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
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(H_ / f"miks{n}-norm.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp",
           "-qp_i", "18", "-qp_p", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", str(F / "08-shorty" / f"short_{n}.mp4")]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nkl = int(round(dl * FPS))
    caps = [cv2.VideoCapture(str(p)) for p in lista]
    ci, last = 0, None
    box = 1080
    y0 = 330
    granat = np.array([60, 30, 15], np.float32)  # BGR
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
        if c["styl"] == "turkus":
            bg = bg * 0.35 + granat * 0.65
        else:
            bg = bg * 0.45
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
        if c["styl"] == "turkus":
            cv2.line(can, (0, y0 - 6), (W, y0 - 6), (230, 230, 64), 3)
            cv2.line(can, (0, y0 + box + 5), (W, y0 + box + 5), (230, 230, 64), 3)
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
    pr.stdin.close(); pr.wait()
    srednia = None
    print(f"short_{n}: {dl:.2f} s, głos {dl_glos:.2f} s, napisy {len(grupy)}, styl {c['styl']}")
    json.dump({"dlugosc": dl, "napisy": [[g[0][0], g[-1][1], ' '.join(w for _, _, w in g)] for g in grupy]},
              open(H_ / f"short_{n}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(int(sys.argv[1]))
