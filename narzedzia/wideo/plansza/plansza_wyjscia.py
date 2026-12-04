"""Próby wyjścia napisu z planszy startowej (23.11, prośba właściciela: „brakuje animacji, gdy napis znika”).

Wspólne: wpisywanie nazwy kanału jak w plansza.py (klawisze A), na końcu plakietka zamienia się
w przycisk play (pigułka kurczy się do koła), kursor klika play, film się rozjaśnia i rusza.
Warianty wyjścia napisu:
  kasowanie : Backspace litera po literze od tyłu (klik na każdą literę), pusta pigułka -> play.
  klik      : kursor klika kwadracik na końcu napisu, plakietka zamienia się w play, kursor jedzie na play.
  zaznacz   : kursor (nad tekstem kreska tekstowa) przeciąga po napisie i go zaznacza, chwila przerwy,
              klawisz Delete kasuje zaznaczenie, pasek zwija się do samego logo na środku; najechanie
              pokazuje na logo trójkąt play, klik -> logo znika z falą, film rusza (bez przycisku play).
  zaznacz_play : jak zaznacz (zaznaczenie, przerwa, Delete), ale pusta pigułka zamienia się w przycisk play
              jak w „klik”, kursor jedzie na play i klika (wersja 4, właściciel 23.11).
Każdy dźwięk w tej samej klatce co jego obraz (W11).

Użycie: python plansza_wyjscia.py <kasowanie|klik|zaznacz> <tlo.png> <folder> [--film f --ile s]
"""
import argparse
import itertools
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import plansza as P
from plansza import (CX, CY, DZW, FPS, H, NAPIS, PR, SR, SS, W, Plakietka, _rgba_bgr, ease, ease_back,
                     kamera, kl, klatki_filmu, kursor_myszy, naloz, naloz_xy, poczatek, wczytaj, wstaw, zapisz)

BIALY, CYJAN, CIEMNY = (225, 250, 255), (90, 242, 255), (14, 20, 28)


def lerp(a, b, x):
    return tuple(int(round(p + (q - p) * x)) for p, q in zip(a, b))


# ------------------------------------------------------------------ plany
def plan_wariant(wariant, mysz_po=0.6, pisanie_od=0.48, tempo=1.0, dojazd=1.6, mysz_start=(0.88, 1.04), pojawienie=0.28):
    P.WARIANT = "mysz"
    litery = P.plan_start()["litery"]
    if (pisanie_od, tempo) != (0.48, 1.0):                         # szybszy start (właściciel 23.11, po v3 Jobsa)
        odst = [0.12, 0.10, 0.13, 0.11, 0.17, 0.11, 0.10, 0.12, 0.11]
        t = pisanie_od
        for i, L in enumerate(litery):
            L["t"] = kl(t)
            if i < len(odst):
                t += odst[i] * tempo
    last = litery[-1]["t"]
    plan = {"rola": "start", "wariant": wariant, "fps": FPS, "pojawienie": [0.0, pojawienie], "litery": litery, "dzwieki": [],
            "mysz_start": list(mysz_start)}
    kl_rot = ["A2", "A4", "A1", "A3"]
    if wariant == "kasowanie":
        d0 = kl(last + 1.6)                                    # napis stoi 1,6 s w ciszy
        dels = [kl(d0 + 0.08 * i) for i in range(len(NAPIS))]  # Backspace szybciej niż pisanie
        plan["kasowanie"] = dels
        plan["dzwieki"] += [{"t": t, "typ": "klaw", "dzwiek": kl_rot[i % 4], "db": -13} for i, t in enumerate(dels)]
        m0 = kl(dels[-1] + 0.4)
        plan["morf"] = [m0, kl(m0 + 0.44)]
        e0 = kl(plan["morf"][1] + 1.0)                         # sekunda przerwy, potem powoli myszka
        plan["mysz"] = [{"od": e0, "do": kl(e0 + 2.0), "cel": "play", "wejscie": True}]
        wc = kl(e0 + 2.0 + 0.2)
    elif wariant == "klik":
        e0 = kl(last + 0.6)
        plan["mysz"] = [{"od": e0, "do": kl(e0 + 2.0), "cel": "kwadrat", "wejscie": True}]
        k0 = kl(e0 + 2.0 + 0.2)
        plan["klik_plakietka"] = [k0, kl(k0 + 0.12)]
        plan["morf"] = [kl(k0 + 0.12), kl(k0 + 0.56)]
        s0 = kl(plan["morf"][1] + 0.5)
        plan["mysz"].append({"od": s0, "do": kl(s0 + 1.0), "cel": "play"})
        wc = kl(s0 + 1.0 + 0.2)
        plan["dzwieki"] += [{"t": k0, "typ": "mysz_w"}, {"t": kl(k0 + 0.12), "typ": "mysz_p"}]
    elif wariant == "zaznacz_play":
        e0 = kl(last + mysz_po)                                  # myszka rusza mysz_po s po ostatniej literze
        plan["mysz"] = [{"od": e0, "do": kl(e0 + dojazd), "cel": "tekst_start", "wejscie": True}]
        z0 = kl(e0 + dojazd + 0.2)
        z1 = kl(z0 + 0.64)
        plan["mysz"].append({"od": z0, "do": z1, "cel": "tekst_koniec", "liniowo": True})
        plan["zaznaczenie"] = [z0, z1]
        plan["usun"] = kl(z1 + 0.8)                              # chwila z zaznaczonym napisem
        plan["morf"] = [kl(plan["usun"] + 0.32), kl(plan["usun"] + 0.76)]   # pigułka -> przycisk play
        s0 = kl(plan["morf"][1] + 0.4)
        plan["mysz"].append({"od": s0, "do": kl(s0 + 0.8), "cel": "play"})
        wc = kl(s0 + 0.8 + 0.2)
        plan["dzwieki"] += [{"t": z0, "typ": "mysz_w"}, {"t": z1, "typ": "mysz_p"},
                            {"t": plan["usun"], "typ": "klaw", "dzwiek": "A1", "db": -11}]
    elif wariant == "zaznacz":
        e0 = kl(last + 0.6)
        plan["mysz"] = [{"od": e0, "do": kl(e0 + 1.6), "cel": "tekst_start", "wejscie": True}]
        z0 = kl(e0 + 1.6 + 0.2)
        z1 = kl(z0 + 0.64)
        plan["mysz"].append({"od": z0, "do": z1, "cel": "tekst_koniec", "liniowo": True})
        plan["zaznaczenie"] = [z0, z1]
        plan["usun"] = kl(z1 + 0.8)                              # chwila z zaznaczonym napisem (właściciel 23.11)
        plan["zwiniecie"] = [kl(plan["usun"] + 0.32), kl(plan["usun"] + 0.8)]   # pasek zwija się do logo
        s0 = kl(plan["zwiniecie"][1] + 0.2)
        plan["mysz"].append({"od": s0, "do": kl(s0 + 0.8), "cel": "logo"})
        wc = kl(s0 + 0.8 + 0.2)
        plan["dzwieki"] += [{"t": z0, "typ": "mysz_w"}, {"t": z1, "typ": "mysz_p"},
                            {"t": plan["usun"], "typ": "klaw", "dzwiek": "A1", "db": -11}]
    else:
        raise SystemExit("nieznany wariant")
    pu = kl(wc + 0.12)
    rz = 0.36 if "zwiniecie" in plan else 0.24                     # przy logo czas na falę po kliknięciu
    plan.update({"wcisk": wc, "puszczenie": pu, "rozjasnienie": [pu, kl(pu + rz)], "ciecie": kl(pu + rz)})
    plan["dlugosc"] = plan["ciecie"]
    plan["dzwieki"] += [{"t": wc, "typ": "mysz_w"}, {"t": pu, "typ": "mysz_p"}]
    return plan


# ------------------------------------------------------------------ dźwięk
def audio(plan, dl):
    out = np.zeros((int(dl * SR), 2))
    rng = np.random.default_rng(3)

    def klawisz(nazwa, t, db):
        x = wczytaj(DZW["klik"] / f"{nazwa}.mp3")
        i0 = max(0, poczatek(x, 0.6 if nazwa.endswith("sp") else 0.3) - int(0.004 * SR))
        x = x[i0:i0 + int(0.13 * SR)].copy()
        f = int(0.035 * SR)
        x[-f:] *= np.linspace(1, 0, f)[:, None]
        x *= 10 ** ((db + rng.uniform(-1.5, 1.5)) / 20) / np.abs(x).max()
        wstaw(out, x, t, int(0.004 * SR))

    m = wczytaj(DZW["mysz"])
    e = np.abs(m).max(1)
    polowa = int(0.18 * SR)
    skala = 10 ** (-9 / 20) / e.max()
    seg = {}
    for typ, a, b in (("mysz_w", 0, polowa), ("mysz_p", polowa, len(m))):
        i0 = a + int(np.argmax(e[a:b] > 0.05 * e[a:b].max())) - int(0.002 * SR)
        x = m[i0:i0 + int(0.12 * SR)].copy()
        f = int(0.03 * SR)
        x[-f:] *= np.linspace(1, 0, f)[:, None]
        x[:int(0.002 * SR)] *= np.linspace(0, 1, int(0.002 * SR))[:, None]
        seg[typ] = x * skala
    for L in plan["litery"]:
        klawisz(L["dzwiek"], L["t"], -12)
    for z in plan["dzwieki"]:
        if z["typ"] == "klaw":
            klawisz(z["dzwiek"], z["t"], z.get("db", -12))
        else:
            wstaw(out, seg[z["typ"]], z["t"], int(0.002 * SR))
    return out


# ------------------------------------------------------------------ grafika
def rysuj_z(pl, znaki=0, zazn=0, kursor=0.0, kursor_n=None, awatar=1.0, tekst_alfa=1.0):
    """Plakietka jak Plakietka.rysuj, z zaznaczeniem pierwszych `zazn` znaków (cyjan, ciemny tekst)."""
    s = pl.s
    im = Image.new("RGBA", (pl.w, pl.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, pl.w - 1, pl.h - 1], radius=pl.h // 2, fill=CIEMNY + (255,), outline=BIALY + (255,), width=pl.b)
    if awatar > 0:
        a = int(255 * awatar)
        d.ellipse([pl.ax - pl.ring, pl.ay - pl.ring, pl.ax + pl.av + pl.ring, pl.ay + pl.av + pl.ring], fill=CYJAN + (a,))
        im.paste(pl.ava, (pl.ax, pl.ay), pl.ava_m.point(lambda v: int(v * awatar)))
    if zazn > 0:
        x0, x1 = pl.xt - 5 * s, pl.x_po(zazn) - pl.sp + 5 * s
        d.rounded_rectangle([x0, pl.h / 2 - 24 * s, x1, pl.h / 2 + 24 * s], radius=int(6 * s),
                            fill=CYJAN + (int(235 * tekst_alfa),))
    x = pl.xt
    for i, c in enumerate(NAPIS[:znaki]):
        kol = (10, 16, 22) if i < zazn else (240, 252, 255)
        d.text((x, pl.h // 2), c, font=pl.f, fill=kol + (int(255 * tekst_alfa),), anchor="lm")
        x += pl.f.getlength(c) + pl.sp
    if kursor > 0:
        n = len(NAPIS) if kursor_n is None else kursor_n
        kx, ky = int(pl.x_po(n) + 18 * s - pl.sp), (pl.h - pl.sq) // 2
        d.rectangle([kx, ky, kx + pl.sq, ky + pl.sq], fill=CYJAN + (int(255 * kursor),))
    return _rgba_bgr(im.resize((pl.w // SS, pl.h // SS), Image.LANCZOS))


def ksztalt(pl, m, hv=0.0):
    """Pigułka plakietki (m=0) przechodzi w okrągły przycisk play (m=1); hv = podświetlenie cyjan."""
    s = SS
    e = ease(m)
    D = 2 * PR * s
    w, h = pl.w + (D - pl.w) * e, pl.h + (D - pl.h) * e
    b = pl.b + (4.5 * s - pl.b) * e
    pad = 10 * s
    im = Image.new("RGBA", (int(w + 2 * pad), int(h + 2 * pad)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad, pad, pad + w - 1, pad + h - 1], radius=int(min(w, h) / 2),
                        fill=CIEMNY + (int(255 - 50 * e),), outline=lerp(BIALY, CYJAN, hv) + (255,), width=int(round(b)))
    ta = ease((m - 0.55) / 0.45)
    if ta > 0:
        cx, cy = pad + w / 2, pad + h / 2
        t = min(w, h) / 2 * 0.42 * (0.6 + 0.4 * ease_back((m - 0.55) / 0.45))
        d.polygon([(cx - t * 0.62, cy - t), (cx - t * 0.62, cy + t), (cx + t * 1.05, cy)],
                  fill=lerp((240, 252, 255), CYJAN, hv) + (int(255 * ta),))
    return _rgba_bgr(im.resize((im.width // s, im.height // s), Image.LANCZOS))


def zwin(pl, c, kurs=0.0, hv=0.0):
    """Pusty pasek zwija się do samego logo (c=0 pasek, c=1 koło z awatarem); hv = najechanie: trójkąt play."""
    s = pl.s
    e = ease(c)
    w = int(round(pl.w + (pl.h - pl.w) * e))
    im = Image.new("RGBA", (w, pl.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, pl.h - 1], radius=pl.h // 2, fill=CIEMNY + (255,),
                        outline=lerp(BIALY, CYJAN, hv) + (255,), width=pl.b)
    ax = int(round(pl.ax + ((pl.h - pl.av) // 2 - pl.ax) * e))      # awatar dochodzi do środka koła
    d.ellipse([ax - pl.ring, pl.ay - pl.ring, ax + pl.av + pl.ring, pl.ay + pl.av + pl.ring], fill=CYJAN + (255,))
    im.paste(pl.ava, (ax, pl.ay), pl.ava_m)
    ka = kurs * (1 - ease(c / 0.3))
    if ka > 0:
        kx, ky = int(pl.x_po(0) + 18 * s - pl.sp), (pl.h - pl.sq) // 2
        d.rectangle([kx, ky, kx + pl.sq, ky + pl.sq], fill=lerp(CIEMNY, CYJAN, ka) + (255,))   # gaśnie w tło paska
    if hv > 0:
        nak = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dn = ImageDraw.Draw(nak)
        dn.ellipse([ax, pl.ay, ax + pl.av, pl.ay + pl.av], fill=(0, 0, 0, int(120 * hv)))
        cx, cy, t = ax + pl.av / 2, pl.ay + pl.av / 2, pl.av / 2 * 0.42
        dn.polygon([(cx - t * 0.62, cy - t), (cx - t * 0.62, cy + t), (cx + t * 1.05, cy)],
                   fill=(240, 252, 255, int(255 * hv)))
        im = Image.alpha_composite(im, nak)
    return _rgba_bgr(im.resize((w // SS, pl.h // SS), Image.LANCZOS))


def kreska_tekstowa():
    """Kursor tekstowy (I-beam): biała kreska z szeryfami, czarny obrys, cień. Zwraca (rgba, punkt aktywny)."""
    s, pad = 4, 12
    wys, pol = 66, 10                             # wysokość jak linia tekstu napisu
    wym = ((2 * pol + 2 * pad) * s, (wys + 2 * pad) * s)
    cx, y0, y1 = (pol + pad) * s, pad * s, (pad + wys) * s

    def linie(d, kol, gr):
        d.line([(cx, y0), (cx, y1)], fill=kol, width=gr)
        d.line([(cx - pol * s, y0), (cx + pol * s, y0)], fill=kol, width=gr)
        d.line([(cx - pol * s, y1), (cx + pol * s, y1)], fill=kol, width=gr)

    im = Image.new("RGBA", wym, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    linie(d, (10, 10, 10, 255), 8 * s)
    linie(d, (255, 255, 255, 255), 4 * s)
    el = _rgba_bgr(im.resize((wym[0] // s, wym[1] // s), Image.LANCZOS))
    a = el[..., 3]
    cien = np.roll(np.roll(cv2.GaussianBlur(a, (0, 0), 3), 4, 0), 3, 1) * 0.45
    out = np.zeros_like(el)
    out[..., 3] = a + cien * (1 - a)
    out[..., :3] = el[..., :3] * (a / np.maximum(out[..., 3], 1e-6))[..., None]
    return out, (pol + pad, pad + wys // 2)


# ------------------------------------------------------------------ obraz
def klatki(plan, tlo, pl):
    X0, Y0 = CX - (pl.w // SS) / 2, CY - (pl.h // SS) / 2
    def bx(x_ss):                                  # x plakietki (supersampling) -> ekran
        return X0 + x_ss / SS
    tekst_x0, tekst_x1 = bx(pl.xt), bx(pl.x_po(len(NAPIS)) - pl.sp)
    kw = bx(pl.x_po(len(NAPIS)) + 18 * pl.s - pl.sp + pl.sq / 2)
    cele = {"play": (CX + 8, CY + 10), "kwadrat": (kw + 4, CY + 8),
            "tekst_start": (tekst_x0 - 3, CY + 4), "tekst_koniec": (tekst_x1 + 5, CY + 4), "logo": (CX + 6, CY + 8)}
    ms = plan.get("mysz_start", (0.88, 1.04))
    start = (W * ms[0], H * ms[1])

    def pozycja(t):
        poz = None
        for i, sg in enumerate(plan["mysz"]):
            z = np.array(start if sg.get("wejscie") else cele[plan["mysz"][i - 1]["cel"]], float)
            na = np.array(cele[sg["cel"]], float)
            if t < sg["od"]:
                return poz if poz is not None else z
            u = min((t - sg["od"]) / (sg["do"] - sg["od"]), 1.0)
            if sg.get("liniowo"):
                u = 0.5 * u + 0.5 * ease(u)
                poz = z + (na - z) * u
            else:
                u = ease(u)
                if sg.get("wejscie"):
                    p1, p2 = np.array((W * 0.74, H * 0.80)), na + (np.array((150.0, 90.0)))
                else:
                    p1, p2 = z + (na - z) * 0.3 + (0, 40), na + (120.0, 40.0)
                poz = (1 - u) ** 3 * z + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u ** 2 * p2 + u ** 3 * na
        return poz

    logo = "zwiniecie" in plan
    m0, m1 = plan["zwiniecie"] if logo else plan["morf"]
    hf = pl.h // SS
    R = hf / 2 if logo else PR
    wc, pu = plan["wcisk"], plan["puszczenie"]
    r0, r1 = plan["rozjasnienie"]
    nfr = int(round(plan["dlugosc"] * FPS))
    t_hover = next((i / FPS for i in range(nfr) if i / FPS >= m1 and
                    np.hypot(*(pozycja(i / FPS) - (CX, CY))) < R), wc)
    if logo:
        play_n, play_h = zwin(pl, 1.0, 0.0, 0.0), zwin(pl, 1.0, 0.0, 1.0)
    else:
        play_n, play_h = ksztalt(pl, 1.0, 0.0), ksztalt(pl, 1.0, 1.0)
    yy, xx = np.mgrid[0:play_n.shape[0], 0:play_n.shape[1]]
    strz, (sx, sy) = kursor_myszy()
    kres, (ix, iy) = kreska_tekstowa()
    mal = {id(strz): cv2.resize(strz, None, fx=0.9, fy=0.9, interpolation=cv2.INTER_AREA),
           id(kres): cv2.resize(kres, None, fx=0.9, fy=0.9, interpolation=cv2.INTER_AREA)}
    wciski = [(wc, pu)] + ([tuple(plan["klik_plakietka"])] if "klik_plakietka" in plan else []) + \
             ([tuple(plan["zaznaczenie"])] if "zaznaczenie" in plan else [])
    zdarzenia = [L["t"] for L in plan["litery"]] + plan.get("kasowanie", []) + ([plan["usun"]] if "usun" in plan else [])
    for i in range(nfr):
        t = i / FPS
        d1 = 1 / FPS
        zoom = 1.0 + 0.06 * (1 - ease(t / plan["ciecie"]))
        k = kamera(tlo, zoom, 0.5 * (1 - ease((t - r0 + d1) / (r1 - r0))))   # ostatnia klatka bez przyciemnienia
        if plan.get("z_czerni"):                                 # plansza po wyciemnieniu (np. po hooku)
            k *= ease(t / plan["z_czerni"])
        poz = pozycja(t)
        # --- stan napisu
        n = sum(1 for L in plan["litery"] if L["t"] <= t + 1e-6)
        n -= sum(1 for x in plan.get("kasowanie", []) if x <= t + 1e-6)
        zazn = 0
        if "zaznaczenie" in plan and t >= plan["zaznaczenie"][0]:
            granice = [bx(pl.x_po(j) - (pl.sp if j == len(NAPIS) else 0)) for j in range(len(NAPIS) + 1)]
            zazn = int(np.argmin([abs(poz[0] - g) for g in granice]))
        if "usun" in plan and t >= plan["usun"] - 1e-6:
            n, zazn = 0, 0
        ost = max([x for x in zdarzenia if x <= t + 1e-6], default=0.0)
        aktywny = n < len(NAPIS) and t < plan["litery"][-1]["t"] or (t - ost) < 0.25
        kurs = 1.0 if aktywny or ((t - ost) % 0.5) < 0.25 else 0.15
        if zazn > 0:
            kurs = 0.0
        if "klik_plakietka" in plan and np.hypot(*(poz - cele["kwadrat"])) < 40 and t < m0:
            kurs = 1.0                                                   # najechanie na kwadracik
        p0, p1 = plan["pojawienie"]
        wej = ease((t - p0) / (p1 - p0))
        sk_b = 0.9 + 0.1 * wej
        if "klik_plakietka" in plan and plan["klik_plakietka"][0] <= t < plan["klik_plakietka"][1]:
            sk_b *= 0.97
        # --- plakietka / przemiana / przycisk
        if t < m0:
            naloz(k, rysuj_z(pl, znaki=n, zazn=zazn, kursor=kurs, kursor_n=n), CX, CY, sk_b, wej)
        elif t < m1 and logo:
            cc = (t - m0) / (m1 - m0)
            el = zwin(pl, cc, kurs)
            lewa = X0 + (CX - hf / 2 - X0) * ease(cc)
            naloz(k, el, lewa + el.shape[1] / 2, CY, 1.0, 1.0)
        elif t < m1:
            mm = (t - m0) / (m1 - m0)
            naloz(k, ksztalt(pl, mm), CX, CY, 1.0, 1.0)
            zaw = 1 - ease(mm / 0.3)
            if zaw > 0:
                tresc = pl.rysuj(skorupa=0, awatar=1.0, znaki=n, kursor=kurs, kursor_n=n)
                naloz(k, tresc, CX, CY, 1.0, zaw)
        else:
            a = 1.0
            hv = ease((t - t_hover) / 0.12) if t >= t_hover else 0.0
            sk = 0.92 if t >= wc else 1.0
            if t >= pu:
                u = ease((t - pu + d1) / (r1 - pu + d1))
                sk, a = 0.92 + 0.38 * u, 1 - u
            naloz(k, play_n * (1 - hv) + play_h * hv, CX, CY, sk, a)
            if hv > 0 and a > 0:
                r = np.hypot(xx - play_n.shape[1] / 2, yy - play_n.shape[0] / 2) / sk
                g = np.clip(1 - np.abs(r - R) / 14, 0, 1) ** 2 * 0.35 * hv * a
                h2, w2 = g.shape
                k[CY - h2 // 2:CY - h2 // 2 + h2, CX - w2 // 2:CX - w2 // 2 + w2] += g[..., None] * np.array([1.0, 0.95, 0.35])
            if logo and t >= pu:                                          # fala po kliknięciu logo
                u = (t - pu + d1) / (r1 - pu + d1)
                rr = R * (1 + 0.9 * ease(u))
                pr = int(R * 2.2)
                py, px = np.mgrid[-pr:pr, -pr:pr]
                g = np.clip(1 - np.abs(np.hypot(px, py) - rr) / 5, 0, 1) * 0.7 * (1 - u)
                k[CY - pr:CY + pr, CX - pr:CX + pr] += g[..., None] * np.array([1.0, 0.95, 0.35])
        # --- kursor myszy
        e0 = plan["mysz"][0]["od"]
        if t >= e0:
            a = ease((t - e0) / 0.12) * (1 - ease((t - pu - 0.04) / 0.2))
            nad_tekstem = ("zaznaczenie" in plan and t < m0 and tekst_x0 - 20 <= poz[0] <= tekst_x1 + 20
                           and abs(poz[1] - CY) < 60)
            el, (hx, hy) = (kres, (ix, iy)) if nad_tekstem else (strz, (sx, sy))
            wcis = any(a0 <= t < a1 for a0, a1 in wciski)
            sc = 0.9 if wcis else 1.0
            naloz_xy(k, mal[id(el)] if wcis else el, poz[0] - hx * sc, poz[1] - hy * sc, a)
        yield np.clip(k * 255, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wariant", choices=["kasowanie", "klik", "zaznacz", "zaznacz_play"])
    ap.add_argument("tlo")
    ap.add_argument("wyjscie")
    ap.add_argument("--film")
    ap.add_argument("--od", type=float, default=0.0)
    ap.add_argument("--ile", type=float, default=5.0)
    ap.add_argument("--mysz-po", type=float, default=0.6, help="zaznacz_play: ile s po ostatniej literze rusza myszka")
    ap.add_argument("--pisanie-od", type=float, default=0.48, help="zaznacz_play: pierwsza litera (s)")
    ap.add_argument("--tempo", type=float, default=1.0, help="zaznacz_play: mnożnik odstępów między literami (<1 szybciej)")
    ap.add_argument("--dojazd", type=float, default=1.6, help="zaznacz_play: czas dojazdu myszki do napisu (s)")
    ap.add_argument("--mysz-start", default="0.88,1.04", help="zaznacz_play: start grotu jako ułamki kadru x,y")
    ap.add_argument("--pojawienie", type=float, default=0.28, help="zaznacz_play: czas pojawienia się plakietki (s)")
    ap.add_argument("--nazwa")
    ap.add_argument("--z-czerni", type=float, default=0.0, help="tło wyłania się z czerni przez S sekund")
    a = ap.parse_args()
    out = Path(a.wyjscie)
    out.mkdir(parents=True, exist_ok=True)
    nazwa = a.nazwa or (f"start-{a.wariant}" + (f"-mysz{a.mysz_po:.1f}s" if a.wariant == "zaznacz_play" else ""))
    tlo = cv2.imread(a.tlo).astype(np.float32) / 255.0
    pl = Plakietka()
    plan = plan_wariant(a.wariant, a.mysz_po, a.pisanie_od, a.tempo, a.dojazd,
                        tuple(float(x) for x in a.mysz_start.split(",")), a.pojawienie)
    if a.z_czerni:
        plan["z_czerni"] = a.z_czerni
    (out / f"plan-{nazwa}.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    dl = plan["dlugosc"] + (a.ile if a.film else 1.0)
    au = audio(plan, dl)
    kl_ = klatki(plan, tlo, pl)
    if a.film:
        wstaw(au, wczytaj(a.film, a.od, a.ile), plan["ciecie"])
        kl_ = itertools.chain(kl_, klatki_filmu(a.film, a.od, a.ile))
    zapisz(kl_, au, out / f"{nazwa}-podglad.mp4")
    print("gotowe:", nazwa, json.dumps({x: plan[x] for x in plan if x not in ("litery", "dzwieki", "mysz")}))


if __name__ == "__main__":
    main()
