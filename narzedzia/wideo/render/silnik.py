"""Silnik 2.5D dla scen Bajkonuru: tło z mapą głębi + warstwy RGBA + efekty "żywego" zdjęcia + kamera.

Kamera jak w zywe-zdjecie (głębia k: 0 = nieskończoność, 1 = główny obiekt, >1 = bliżej):
  q = (p - KOTWICA) * s(k, t) + T(k, t)
  s = S0 * (1 + (Z0 + (Z1 - Z0) * k) * e)
  T = (KOTWICA - P0) * S0 + (DX0 + (DX1 - DX0) * k, DY0 + (DY1 - DY0) * k) * e + drgania(t)
e = t / D, liniowo: ruch jak z wózka kamery, bez zatrzymania na cięciach.

Tło renderuję odwrotnie (map_coordinates). Głębię piksela wyjścia szukam w każdej klatce iteracją punktu stałego
(k -> źródło -> k z mapy w źródle), bo przy panoramie (s5, ~900 px) głębia z kadru startowego mieszała pociąg z niebem. Do współrzędnych źródła dochodzą przesunięcia efektów
(dym, niebo, drgające powietrze, trawa), więc jedna próbka obrazu robi wszystko naraz.
Duże różnice ruchu (pociąg vs niebo) robią osobne warstwy, nie mapa głębi: gładka mapa rozciągałaby krawędzie.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

W, H = 1080, 1920


def mc(arr, ys, xs, order=1):
    return ndimage.map_coordinates(arr, [ys, xs], order=order, mode="nearest")


def szum(shape, sigma, seed, kanaly=1):
    """Gładki szum o odchyleniu ~1 (na ćwierć rozdzielczości, potem w górę)."""
    rng = np.random.default_rng(seed)
    h, w = shape[0] // 4 + 1, shape[1] // 4 + 1
    out = []
    for _ in range(kanaly):
        n = ndimage.gaussian_filter(rng.normal(0, 1, (h, w)), sigma / 4, mode="wrap")
        n /= n.std() + 1e-9
        out.append(ndimage.zoom(n, (shape[0] / h, shape[1] / w), order=1)[: shape[0], : shape[1]].astype(np.float32))
    return out


def drgania(t, cfg):
    """Ręka operatora (wolne, ~1-2 px) + dudnienie startu (9-17 Hz, narasta)."""
    a = cfg.get("reka", 1.0)
    x = a * (1.2 * np.sin(2 * np.pi * 0.29 * t + 1.0) + 0.6 * np.sin(2 * np.pi * 0.77 * t + 2.3))
    y = a * (0.9 * np.sin(2 * np.pi * 0.23 * t + 0.4) + 0.5 * np.sin(2 * np.pi * 0.69 * t + 1.7))
    if "dudnienie" in cfg:
        amp0, amp1 = cfg["dudnienie"]
        r = amp0 + (amp1 - amp0) * min(t / cfg["D"], 1)
        x += r * (np.sin(2 * np.pi * 9.1 * t) + 0.6 * np.sin(2 * np.pi * 13.7 * t + 1) + 0.4 * np.sin(2 * np.pi * 17.3 * t + 2))
        y += r * (np.sin(2 * np.pi * 10.3 * t + 0.5) + 0.6 * np.sin(2 * np.pi * 15.1 * t + 2) + 0.4 * np.sin(2 * np.pi * 7.7 * t))
    return np.array([x, y], np.float32)


class Scena:
    """cfg: tlo (H,W,3), K (H,W), warstwy [(rgba (h,w,4) float 0-1 premult., k albo mapa k)], kamera {...}, efekty {...}."""

    def __init__(self, cfg):
        self.c = cfg
        kam = cfg["kamera"]
        self.kam = kam
        self.tlo = [np.ascontiguousarray(cfg["tlo"][..., i]) for i in range(3)]
        qy, qx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.qx, self.qy = qx, qy
        P0, S0 = np.array(kam["P0"], np.float32), kam["S0"]
        self.K = cfg["K"]
        self.warstwy = []
        for rgba, k in cfg.get("warstwy", []):
            ch = [np.ascontiguousarray(rgba[..., i]) for i in range(4)]
            self.warstwy.append((ch, k if np.ndim(k) == 2 else float(k)))
        ef = cfg.get("efekty", {})
        self.ef = ef
        hw = cfg["K"].shape
        if "dym" in ef:
            d = ef["dym"]
            yy, xx = np.mgrid[0 : hw[0], 0 : hw[1]].astype(np.float32)
            rx, ry = xx - d["zrodlo"][0], yy - d["zrodlo"][1]
            r = np.hypot(rx, ry) + 1
            self.dym_v = [(d["v_bok"] * rx / r) * d["M"], (d["v_bok"] * ry / r - d["v_gora"]) * d["M"]]
            self.dym_n = szum(hw, d["skala"], 11, 2)
        if "powietrze" in ef:
            self.pow_n = szum(hw, ef["powietrze"]["skala"], 21, 2)
        if "trawa" in ef:
            self.trawa_f = szum(hw, ef["trawa"]["skala"], 31)[0]

    def kamera(self, k, t):
        kam = self.kam
        e = min(max(t / kam["D"], 0.0), 1.0)
        P0, S0, KOT = np.array(kam["P0"], np.float32), kam["S0"], np.array(kam["KOTWICA"], np.float32)
        s = S0 * (1 + (kam["Z0"] + (kam["Z1"] - kam["Z0"]) * k) * e)
        aq = (KOT - P0) * S0
        sh = drgania(t, kam)
        tx = aq[0] + (kam["DX0"] + (kam["DX1"] - kam["DX0"]) * k) * e + sh[0]
        ty = aq[1] + (kam["DY0"] + (kam["DY1"] - kam["DY0"]) * k) * e + sh[1]
        return s, tx, ty

    def zrodlo(self, k, t):
        s, tx, ty = self.kamera(k, t)
        KOT = self.kam["KOTWICA"]
        return KOT[1] + (self.qy - ty) / s, KOT[0] + (self.qx - tx) / s

    def zrodlo_z_mapy(self, K, t, iteracje=3):
        sy, sx = self.zrodlo(float(np.median(K)), t)
        for _ in range(iteracje):
            sy, sx = self.zrodlo(mc(K, sy, sx), t)
        return sy, sx

    def przesuniecia(self, sy, sx, t):
        """Suma przesunięć efektów w punktach źródła (px kadru roboczego): obraz w p pokazuje treść z p - d."""
        dx = np.zeros_like(sx)
        dy = np.zeros_like(sy)
        ef = self.ef
        if "dym" in ef:
            d = ef["dym"]
            m = mc(d["M"], sy, sx)
            # dryf skalowany do sceny 5 s: w s8 (8.8 s) pełny dryf odrywał od kratownic pływające kawałki
            td = t * min(1.0, 5.0 / self.kam["D"])
            dx += td * mc(self.dym_v[0], sy, sx)
            dy += td * mc(self.dym_v[1], sy, sx)
            # wir: różnica szumu przesuniętego w górę -> ograniczone, kłębiące się przesunięcie
            u = d["v_wiru"] * td
            for i, (acc, kier) in enumerate(((dx, 0), (dy, 1))):
                n_t = mc(self.dym_n[i], sy + u, sx)
                n_0 = mc(self.dym_n[i], sy, sx)
                acc += d["wir"] * (n_t - n_0) * m
        if "niebo" in ef:
            n = ef["niebo"]
            m = mc(n["M"], sy, sx)
            dx += n["v"][0] * t * m
            dy += n["v"][1] * t * m
        if "powietrze" in ef:
            p = ef["powietrze"]
            m = mc(p["M"], sy, sx)
            u = p["v"] * t
            dx += p["a"] * mc(self.pow_n[0], sy + u, sx) * m
            dy += p["a"] * 0.5 * mc(self.pow_n[1], sy + u, sx) * m
        if "trawa" in ef:
            g = ef["trawa"]
            m = mc(g["M"], sy, sx)
            faza = 2 * np.pi * (g["f"] * t - sx / g["fala"]) + 2.5 * mc(self.trawa_f, sy, sx)
            dx += g["a"] * np.sin(faza) * m
        return dy, dx

    def klatka(self, t):
        sy, sx = self.zrodlo_z_mapy(self.K, t)
        dy, dx = self.przesuniecia(sy, sx, t)
        sy2, sx2 = sy - dy, sx - dx
        out = np.dstack([mc(ch, sy2, sx2) for ch in self.tlo])
        ef = self.ef
        if "plomien" in ef:
            p = ef["plomien"]
            f = (0.55 * np.sin(2 * np.pi * 7.3 * t) + 0.35 * np.sin(2 * np.pi * 11.9 * t + 1.3)
                 + 0.3 * np.sin(2 * np.pi * 3.1 * t + 0.7) + 0.25 * np.random.default_rng(int(t * 1000)).normal())
            rdzen = mc(p["F"], sy2, sx2)
            blask = mc(p["G"], sy2, sx2)
            out *= (1 + p["a"] * f * (rdzen + 0.5 * blask))[..., None]
        for ch, k in self.warstwy:
            ly, lx = self.zrodlo_z_mapy(k, t) if np.ndim(k) == 2 else self.zrodlo(k, t)
            if "wiatr_warstwy" in ef:  # np. drut kolczasty lekko faluje
                w = ef["wiatr_warstwy"]
                ly = ly + w["a"] * np.sin(2 * np.pi * (w["f"] * t - lx / w["fala"]))
            a = mc(ch[3], ly, lx)[..., None]
            rgb = np.dstack([mc(c, ly, lx) for c in ch[:3]])
            out = rgb + out * (1 - a)  # warstwy premultiplikowane
        return out


def premult(rgba_u8):
    a = rgba_u8.astype(np.float32) / 255
    a[..., :3] *= a[..., 3:4]
    a[..., :3] *= 255
    return a


def wielokat(shape, punkty, rozmycie=0):
    from PIL import ImageDraw
    m = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in punkty], fill=255)
    m = np.asarray(m, np.float32) / 255
    return ndimage.gaussian_filter(m, rozmycie) if rozmycie else m


def jasnosc(img):
    return img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114


def tekstura(img, sigma=5):
    l = jasnosc(img)
    m = ndimage.gaussian_filter(l, sigma)
    return np.sqrt(np.maximum(ndimage.gaussian_filter(l * l, sigma) - m * m, 0))
