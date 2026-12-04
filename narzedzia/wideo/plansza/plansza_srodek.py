"""Plakietka środkowa: prośba o komentarz (2 zdania gospodarza) w środku filmu (W11: plan czasów z nagrania).

Logo wyskakuje i rozwija się w plakietkę z nazwą kanału, obwódka awatara świeci w rytm głosu, przy „w komentarzu”
napis zamienia się w puste pole komentarza z podpowiedzią i kursorem, po drugim zdaniu pasek zwija się do logo,
logo znika i film rusza dalej. Słychać tylko głos.

Warianty tła (23.11, właściciel: czarne tło i wejście z filmu „coś nie tak”):
  zapowiedz : po wyciemnieniu rozdziału z czerni wyłania się przyciemnione pierwsze ujęcie następnego rozdziału,
              kamera dojeżdża do jego kadru; na końcu obraz się rozjaśnia i rozdział rusza od tej klatki.
  pauza     : film „pauzuje” na ostatniej klatce sceny; obraz się przyciemnia, napis filmu gaśnie (czysta klatka
              z klipu); na końcu wraca dokładnie ta klatka filmu i film leci dalej.
  pauza_plynna : jak pauza, ale film nie staje nagle: plansza zaczyna się, gdy Jobs jeszcze mówi i się rusza,
              ruch płynnie zwalnia do zatrzymania (klatki pośrednie z przepływu optycznego), w tym czasie obraz
              się przyciemnia, napis filmu gaśnie po ostatnim słowie i wyskakuje logo (właściciel 23.11:
              zatrzymanie było nagłe, nic się nie działo). Dźwięk filmu do końca słowa jest w WAV planszy.
  czern     : bez tła (pierwsza wersja).

Użycie:
  python plansza_srodek.py <glos.wav> <folder> --komentarz S --koniec-mowy S --wariant W
         [--tlo czysta.png] [--tlo-film klatka_filmu.png] [--film f --przed OD --po OD --ile S] [--nazwa N]
Wynik: <N>.mp4 (bez dźwięku), <N>.wav (głos na swoim miejscu, ta sama długość), plan-<N>.json,
z --film także <N>-podglad.mp4 (kawałek filmu przed i po).
"""
import argparse
import itertools
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from plansza import (CX, CY, FONT, FPS, H, NAPIS, SR, SS, W, Plakietka, _rgba_bgr, ease, ease_back, kamera, kl,
                     klatki_filmu, naloz, wczytaj, wstaw, zapisz)

PLAC = "o kim następny film? (8 słów)"
BIALY, CYJAN, CIEMNY, SZARY = (225, 250, 255), (90, 242, 255), (14, 20, 28), (140, 168, 184)
G0 = 1.1                                            # głos startuje, gdy plakietka jest już rozwinięta


def lerp(a, b, x):
    x = min(max(x, 0.0), 1.0)
    return tuple(int(round(p + (q - p) * x)) for p, q in zip(a, b))


def plan_srodek(glos_dl, t_kom, t_kon, wariant):
    d = 0.2 if wariant == "pauza_plynna" else 0.0              # chwila na dokończenie słowa i zwolnienie ruchu
    g0 = G0 + d
    m0 = kl(g0 + t_kom)
    c0 = kl(g0 + t_kon + 0.32)
    c1 = kl(c0 + 0.48)
    z1 = kl(c1 + 0.28)
    plan = {"rola": "srodek", "wariant": wariant, "fps": FPS, "glos": g0, "tlo_wejscie": [0.0, 0.5],
            "logo": [0.3 + d, 0.54 + d], "rozwiniecie": [0.62 + d, 1.06 + d], "pole": [m0, kl(m0 + 0.4)],
            "zwiniecie": [c0, c1], "znikanie": [c1, z1], "rozjasnienie": [c1, z1],
            "dlugosc": kl(max(z1 + 1 / FPS, g0 + glos_dl))}
    if wariant == "pauza_plynna":
        plan.update({"tlo_wejscie": [0.2, 1.0], "napis_filmu_gasnie": [0.4, 0.8], "dzwiek_filmu_gasnie": [0.4, 0.8]})
    return plan


class Zwolnienie:
    """Ostatnie klatki klipu odtwarzane coraz wolniej aż do zatrzymania (start z prędkością 1 klatka/klatkę)."""

    def __init__(self, klip, od, do):
        cap = cv2.VideoCapture(str(klip))
        kl_ = []
        while True:
            ok, f = cap.read()
            if not ok:
                break
            kl_.append(f)
        kl_ = kl_[od:do + 1]
        self.kl = [k.astype(np.float32) for k in kl_]
        self.n = len(self.kl) - 1
        self.T = self.n * 3 / FPS                               # ease-out cubic: prędkość startowa 1 kl./kl.
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        sz = [cv2.cvtColor(k, cv2.COLOR_BGR2GRAY) for k in kl_]
        self.prz = [dis.calc(sz[j], sz[j + 1], None) for j in range(self.n)]
        h, w = sz[0].shape
        self.gx, self.gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))

    def poz(self, t):
        u = min(max(t / self.T, 0.0), 1.0)
        return self.n * (1 - (1 - u) ** 3)

    def klatka(self, t):
        p = self.poz(t)
        j = min(int(p), self.n)
        f = p - j
        if j >= self.n or f < 1e-3:
            k = self.kl[j]
        else:
            F = self.prz[j]
            a = cv2.remap(self.kl[j], self.gx - f * F[..., 0], self.gy - f * F[..., 1], cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE)
            b = cv2.remap(self.kl[j + 1], self.gx + (1 - f) * F[..., 0], self.gy + (1 - f) * F[..., 1],
                          cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            k = a * (1 - f) + b * f
        return cv2.resize(k, (W, H), interpolation=cv2.INTER_LANCZOS4) / 255.0


class Pole:
    """Plakietka: rozwija się z logo, rozsuwa w pole komentarza i zwija z powrotem do logo."""

    def __init__(self, pl):
        s = pl.s
        self.pl = pl
        self.f2 = ImageFont.truetype(FONT, int(28 * s))
        potrzeba = 14 * s + self.f2.getlength(PLAC) + 30 * s
        self.extra = max(0.0, potrzeba - (pl.w - pl.xt))

    def szer(self, uw, ew, cw):
        pl = self.pl
        w = pl.h + (pl.w - pl.h) * ease(uw) + self.extra * ease(ew)
        return w + (pl.h - w) * ease(cw)

    def rysuj(self, uw, ew, cw, tekst_a, plac_a, kurs_a):
        pl, s = self.pl, self.pl.s
        w = int(round(self.szer(uw, ew, cw)))
        im = Image.new("RGBA", (w, pl.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, w - 1, pl.h - 1], radius=pl.h // 2, fill=CIEMNY + (255,), outline=BIALY + (255,),
                            width=pl.b)
        srodek = (pl.h - pl.av) // 2
        ax = srodek + (pl.ax - srodek) * ease(uw)
        ax = int(round(ax + (srodek - ax) * ease(cw)))
        zw = 1 - ease(cw / 0.3)                                  # treść gaśnie na początku zwijania
        ta, pa, ka = tekst_a * zw, plac_a * zw, kurs_a * zw
        if ta > 0:
            x = pl.xt
            for c in NAPIS:
                d.text((x, pl.h // 2), c, font=pl.f, fill=lerp(CIEMNY, (240, 252, 255), ta) + (255,), anchor="lm")
                x += pl.f.getlength(c) + pl.sp
            kx, ky = int(pl.x_po(len(NAPIS)) + 18 * s - pl.sp), (pl.h - pl.sq) // 2
            d.rectangle([kx, ky, kx + pl.sq, ky + pl.sq], fill=lerp(CIEMNY, CYJAN, ta) + (255,))
        if pa > 0:
            d.text((pl.xt + 14 * s, pl.h // 2), PLAC, font=self.f2, fill=lerp(CIEMNY, SZARY, pa) + (255,), anchor="lm")
        if ka > 0:
            d.rectangle([pl.xt, pl.h / 2 - 21 * s, pl.xt + 3 * s, pl.h / 2 + 21 * s], fill=lerp(CIEMNY, CYJAN, ka) + (255,))
        # obrys pigułki jeszcze raz na wierzchu: tekst przy rozwijaniu nie wychodzi poza krawędź
        d.rounded_rectangle([0, 0, w - 1, pl.h - 1], radius=pl.h // 2, outline=BIALY + (255,), width=pl.b)
        d.ellipse([ax - pl.ring, pl.ay - pl.ring, ax + pl.av + pl.ring, pl.ay + pl.av + pl.ring], fill=CYJAN + (255,))
        im.paste(pl.ava, (ax, pl.ay), pl.ava_m)
        maska = Image.new("L", (w, pl.h), 0)                     # przytnij wszystko do kształtu pigułki
        ImageDraw.Draw(maska).rounded_rectangle([0, 0, w - 1, pl.h - 1], radius=pl.h // 2, fill=255)
        im.putalpha(Image.fromarray(np.minimum(np.asarray(im.getchannel("A")), np.asarray(maska))))
        return _rgba_bgr(im.resize((w // SS, pl.h // SS), Image.LANCZOS)), ax


def obwiednia(glos, n):
    """Głośność głosu na klatkę (0..1): szybki atak, wybrzmienie ok. 0,12 s."""
    m = glos.mean(1)
    env, poprz = np.zeros(n), 0.0
    for i in range(n):
        c = int(i / FPS * SR)
        okno = m[max(0, c - int(0.02 * SR)):c + int(0.02 * SR)]
        db = 20 * np.log10(np.sqrt(np.mean(okno ** 2)) + 1e-9) if len(okno) else -120
        v = min(max((db + 42) / 28, 0.0), 1.0)
        poprz = max(v, poprz * 0.72)
        env[i] = poprz
    return env


def tlo_klatki(plan, t, tlo, tlo_film, zw=None, maska=None):
    """Tło planszy w chwili t (float32 BGR 0..1)."""
    w = plan["wariant"]
    if w == "pauza_plynna":
        e0, e1 = plan["tlo_wejscie"]
        r0, r1 = plan["rozjasnienie"]
        n0, n1 = plan["napis_filmu_gasnie"]
        zjazd = ease((t - r0) / (r1 - r0))
        ciemno = 0.5 * ease((t - e0) / (e1 - e0)) * (1 - zjazd)
        czysta = zw.klatka(t)
        sa = (1 - ease((t - n0) / (n1 - n0))) if t < r0 else zjazd          # napis i podpis filmu
        m = maska * sa
        baza = czysta * (1 - m) + tlo_film * m
        if t >= r0:                                                          # powrót dokładnie do klatki filmu
            baza = baza * (1 - zjazd) + tlo_film * zjazd
        zoom = 1.0 + 0.035 * np.sin(np.pi * min(max(t / r1, 0.0), 1.0))
        return kamera(baza, zoom, ciemno)
    if tlo is None:
        return np.zeros((H, W, 3), np.float32)
    e0, e1 = plan["tlo_wejscie"]
    r0, r1 = plan["rozjasnienie"]
    zjazd = ease((t - r0) / (r1 - r0))                     # 0 -> 1 na końcu: obraz wraca do filmu
    wej = ease((t - e0) / (e1 - e0))
    ciemno = 0.5 * wej * (1 - zjazd)
    if w == "zapowiedz":
        zoom = 1.0 + 0.06 * (1 - ease(t / r1))
        return kamera(tlo, zoom, ciemno) * (wej if t < e1 else 1.0)
    # pauza: od klatki filmu (z napisem) do czystej i z powrotem, kamera lekko w przód i z powrotem
    mix = wej * (1 - zjazd)
    baza = tlo_film * (1 - mix) + tlo * mix
    zoom = 1.0 + 0.035 * np.sin(np.pi * min(max(t / r1, 0.0), 1.0))
    return kamera(baza, zoom, ciemno)


def klatki(plan, pl, pole, env, tlo=None, tlo_film=None, zw=None, maska=None):
    hf = pl.h / SS
    w_pelna = pole.szer(1, 1, 0) / SS
    l0, l1 = plan["logo"]
    u0, u1 = plan["rozwiniecie"]
    m0, m1 = plan["pole"]
    c0, c1 = plan["zwiniecie"]
    z0, z1 = plan["znikanie"]
    for i in range(int(round(plan["dlugosc"] * FPS))):
        t = i / FPS
        k = tlo_klatki(plan, t, tlo, tlo_film, zw, maska)
        uw = min(max((t - u0) / (u1 - u0), 0), 1)
        ew = min(max((t - m0) / (m1 - m0), 0), 1)
        cw = min(max((t - c0) / (c1 - c0), 0), 1)
        tekst_a = ease((t - (u0 + 0.24)) / 0.24) * (1 - ease((t - m0) / 0.2))
        plac_a = ease((t - m0 - 0.2) / 0.28)
        kurs_a = plac_a * (1.0 if ((t - m0 - 0.2) % 1.0) < 0.5 else 0.15)       # kursor pola mruga
        el, ax = pole.rysuj(uw, ew, cw, tekst_a, plac_a, kurs_a)
        w_teraz = el.shape[1]
        if cw > 0:
            lewa = (CX - w_pelna / 2) + ((CX - hf / 2) - (CX - w_pelna / 2)) * ease(cw)
            sx = lewa + w_teraz / 2
        else:
            sx = CX
        a = ease((t - l0) / 0.12)
        sk = 0.6 + 0.4 * ease_back((t - l0) / (l1 - l0)) if t < l1 else 1.0          # logo wyskakuje
        if t >= z0:
            u = ease((t - z0) / (z1 - z0))
            sk, a = sk * (1 + 0.15 * u), a * (1 - u)
        if a > 0.002:
            naloz(k, el, sx, CY, sk, a)
            e = env[i] * a
            if e > 0.01:                                          # obwódka awatara świeci w rytm głosu
                rx = sx + ((ax + pl.av / 2) / SS - w_teraz / 2) * sk
                r = (pl.av / 2 + pl.ring) / SS * sk
                pr = int(r + 40)
                yy, xx = np.mgrid[-pr:pr, -pr:pr]
                g = np.clip(1 - np.abs(np.hypot(xx, yy) - (r + 4)) / 13, 0, 1) ** 2 * 0.9 * e
                x0, y0 = int(round(rx)) - pr, CY - pr
                k[y0:y0 + 2 * pr, x0:x0 + 2 * pr] += g[..., None] * np.array([1.0, 0.95, 0.35])
        yield np.clip(k * 255, 0, 255).astype(np.uint8)


def zapisz_bez_dzwieku(klatki_, mp4):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp",
                          "-qp_i", "10", "-qp_p", "12", "-pix_fmt", "yuv420p", str(mp4)], stdin=subprocess.PIPE)
    for k in klatki_:
        p.stdin.write(k.tobytes())
    p.stdin.close()
    p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("glos")
    ap.add_argument("wyjscie")
    ap.add_argument("--komentarz", type=float, required=True)
    ap.add_argument("--koniec-mowy", type=float, required=True)
    ap.add_argument("--wariant", choices=["zapowiedz", "pauza", "pauza_plynna", "czern"], default="zapowiedz")
    ap.add_argument("--klip", help="pauza_plynna: czysty klip sceny (bez napisów)")
    ap.add_argument("--klip-od", type=int, help="pauza_plynna: klatka klipu w chwili startu planszy")
    ap.add_argument("--klip-do", type=int, help="pauza_plynna: ostatnia klatka klipu (zatrzymanie)")
    ap.add_argument("--dzwiek-od", type=float, help="pauza_plynna: czas w --film, od którego bierzemy końcówkę słowa")
    ap.add_argument("--tlo")
    ap.add_argument("--tlo-film")
    ap.add_argument("--film")
    ap.add_argument("--przed", type=float)
    ap.add_argument("--po", type=float)
    ap.add_argument("--ile", type=float, default=3.0)
    ap.add_argument("--nazwa")
    a = ap.parse_args()
    out = Path(a.wyjscie)
    out.mkdir(parents=True, exist_ok=True)
    nazwa = a.nazwa or f"srodek-{a.wariant}"
    czytaj = lambda p: cv2.imread(p).astype(np.float32) / 255.0 if p else None
    tlo, tlo_film = czytaj(a.tlo), czytaj(a.tlo_film)
    glos = wczytaj(a.glos)
    plan = plan_srodek(len(glos) / SR, a.komentarz, a.koniec_mowy, a.wariant)
    (out / f"plan-{nazwa}.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    n = int(round(plan["dlugosc"] * FPS))
    audio = np.zeros((int(round(plan["dlugosc"] * SR)), 2))
    wstaw(audio, glos, plan["glos"])
    audio_glos = audio.copy()                                    # obwódka świeci tylko od głosu gospodarza
    zw = maska = None
    if a.wariant == "pauza_plynna":
        zw = Zwolnienie(a.klip, a.klip_od, a.klip_do)
        stop = cv2.resize(zw.kl[-1], (W, H), interpolation=cv2.INTER_LANCZOS4) / 255.0
        roz = (np.abs(tlo_film - stop).mean(2) > 0.05).astype(np.uint8)       # napis i podpis filmu
        roz = cv2.dilate(roz, np.ones((9, 9), np.uint8))
        maska = cv2.GaussianBlur(roz.astype(np.float32), (0, 0), 2)[..., None]
        f0, f1 = plan["dzwiek_filmu_gasnie"]
        ogon = wczytaj(a.film, a.dzwiek_od, f1 + 0.1)                       # końcówka ostatniego słowa
        tt = np.arange(len(ogon)) / SR
        ogon *= np.clip(1 - (tt - f0) / (f1 - f0), 0, 1)[:, None]
        wstaw(audio, ogon, 0.0)
    pl = Plakietka()
    pole = Pole(pl)
    env = obwiednia(audio_glos, n)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s24le", str(out / f"{nazwa}.wav")], input=np.clip(audio, -1, 1).tobytes(), check=True)
    zapisz_bez_dzwieku(klatki(plan, pl, pole, env, tlo, tlo_film, zw, maska), out / f"{nazwa}.mp4")
    print("plansza:", n, "klatek =", plan["dlugosc"], "s", json.dumps(plan))
    if a.film:
        przed, po = a.ile, a.ile
        au = np.zeros((int(round((przed + plan["dlugosc"] + po) * SR)), 2))
        wstaw(au, wczytaj(a.film, a.przed, przed), 0.0)
        wstaw(au, audio, przed)
        wstaw(au, wczytaj(a.film, a.po, po), przed + plan["dlugosc"])
        kl_ = itertools.chain(klatki_filmu(a.film, a.przed, przed), klatki(plan, pl, pole, env, tlo, tlo_film, zw, maska),
                              klatki_filmu(a.film, a.po, po))
        zapisz(kl_, au, out / f"{nazwa}-podglad.mp4")
        print("podgląd:", out / f"{nazwa}-podglad.mp4")


if __name__ == "__main__":
    main()
