"""Zdjęcia, dokumenty i cięcia dla dalszych rozdziałów filmu."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

import przyg as P
from fonty import sciezka as _font
from sceny_wspolne import F, SCENARIUSZ, karta, cytat, foto, il, mapa_ujecie
from ustawienia import czytaj
from zloz_test import zachowaj

START, FADE_IN, FADE_OUT, OGON = .20, .48, 1.0, .40

# Te osoby mają karty w ukończonych częściach filmu.
PRZEDSTAWIENI = ["Dan Dana Houser Hauser", "Sam Sama Houser", "Leslie Benzies",
                "Aaron Aron Garbut", "Rob Robem Nelson", "Jason Jasona Schreier Schreiera",
                "Jenn Jen Kolbe"]
IGNORUJ = [*PRZEDSTAWIENI, "Rockstar Games Rockstar North Rockstar Dundee Red Dead Redemption",
           "Take Two Grand Theft Auto Vice City PlayStation Xbox Series Fire Stick"]


def norm(slowo):
    return "".join(znak for znak in slowo.casefold() if znak.isalnum())


def osoba(nazwa, formy, rola=()):
    return dict(nazwa=nazwa, tekst=formy.split(), karta=nazwa, rola=rola)


class Montaz:
    def __init__(self, rozdzial):
        self.folder = F / f"06-produkcja/rozdz-{rozdzial}"
        self.slowa = czytaj(self.folder / "glos/slowa.json")
        self.warstwy = {}

    def czas(self, nr, slowo):
        if not isinstance(slowo, str):
            return slowo
        cel, _, numer = slowo.partition("#")
        miejsca = [a for w, a, _ in self.slowa[nr] if norm(w).startswith(norm(cel))]
        if not miejsca or len(miejsca) < int(numer or 1):
            raise ValueError(f"{nr}: brak słowa {slowo!r}")
        return max(.05, miejsca[int(numer or 1) - 1] - .08)

    def zdjecie(self, nazwa, mid, *, kadr=None, portret=False, **kamera):
        self.warstwy[nazwa] = ("foto", mid, kadr, portret)
        return foto(nazwa, mid, przod=portret, **kamera)

    def dokument(self, nazwa, mid, tlo, *, kadr=None, y=None, **kamera):
        self.warstwy[nazwa] = ("dokument", mid, tlo, kadr, y)
        return foto(nazwa, mid, przod=True, **kamera)

    def wycinek(self, nazwa, tlo, zrodlo, naglowek, wiersze=(), **kamera):
        self.warstwy[nazwa] = ("wycinek", tlo, zrodlo, naglowek, wiersze)
        return foto(nazwa, przod=True, **kamera) | {"podpis": zrodlo}

    def ilustracja(self, nr, plate=False, **kamera):
        self.warstwy[nr] = ("ilustracja", nr, plate)
        return il(nr, przod=plate, **kamera)

    def jest_klip(self, nr):
        return (self.folder / f"klipy/{nr}.mp4").is_file() or (F / f"05-timeline/klipy/{nr}.mp4").is_file()

    def niemy(self, nr, obraz, od=0, podpis=None):
        if self.jest_klip(nr):
            return dict(typ="klip_bez_dzwieku", klip_od=od, podpis=podpis or SCENARIUSZ[nr]["podpis"])
        return obraz

    def wypowiedz(self, nr, tlo):
        s = SCENARIUSZ[nr]
        if self.jest_klip(nr):
            return cytat(nr, slot=s["czas"], przerwa=.38, wygas_klip=.12)
        # Plansza tymczasowa nad podpisanym zdjęciem, ze zgodną długością slotu.
        cytowane = s["cytat"]
        podzial = min((i for i, znak in enumerate(cytowane) if znak == " "),
                      key=lambda i: abs(i - len(cytowane) / 2))
        return dict(nr=nr, **(tlo | {"podpis": f"{tlo['podpis']} · cytat: {s['podpis']}"}),
                    cisza=s["czas"], przerwa=.38,
                    el=[pasek(cytowane[:podzial], .25, X=1060, Y=757, rozm=42,
                              druga=(cytowane[podzial+1:], 41)),
                        pasek(f"KLIP {nr} · miejsce na wypowiedź", 0, X=1060, Y=890, rozm=34)])

    def slowo_po_slowie(self, nr, poczatek, wiersze, rozm=93):
        od = self.czas(nr, poczatek)
        n = len(" ".join(wiersze).split())
        slowa = [(w, a) for w, a, _ in self.slowa[nr] if a >= od][:n]
        if [norm(w) for w, _ in slowa] != [norm(w) for w in " ".join(wiersze).split()]:
            raise ValueError(f"{nr}: sprawdź dopasowanie słów planszy")
        return dict(typ="plansza", slowa_planszy=(wiersze, [a - od for _, a in slowa]), rozm_slow=rozm)

    def scen(self, nr, *ujecia, przerwa=.30, **opcje):
        (_, obraz, *el), *reszta = ujecia
        ciecia = [dict(t=self.czas(nr, na), el=list(paski), **({"podpis": ""} | img))
                  for na, img, *paski in reszta]
        czasy = [0, *(u["t"] for u in ciecia)]
        if any(a >= b for a, b in zip(czasy, czasy[1:])):
            raise ValueError(f"{nr}: nieuporządkowane cięcia {czasy}")
        return dict(nr=nr, **obraz, el=list(el), przerwa=przerwa, ujecia=ciecia, **opcje)

    def przygotuj(self, tylko=None):
        P.init(self.folder)
        for nazwa, (typ, mid, *dane) in self.warstwy.items():
            if tylko is not None and nazwa not in tylko:
                continue
            for plik in (P.W_ / f"{nazwa}_tlo.png", P.W_ / f"{nazwa}_przod.png",
                         P.W_ / f"{nazwa}_tlo.zrodla.json", P.KON / f"{nazwa}.jpg"):
                zachowaj(plik, "r3-6")
            if typ == "foto":
                kadr, portret = dane
                if portret and kadr is None:
                    P.portret(nazwa, mid, wys=.83, fx=.17)
                elif portret:
                    im = wytnij(P.wczytaj(mid), kadr)
                    odbitka_dokumentu(nazwa, im, P.wczytaj(mid), None, portret=True)
                else:
                    P.zapisz(nazwa, P.w25d.kadr169(wytnij(P.wczytaj(mid), kadr), .5, .5, P.MIN_W))
            elif typ == "dokument":
                tlo, kadr, y = dane
                odbitka_dokumentu(nazwa, wytnij(P.wczytaj(mid), kadr), P.wczytaj(tlo), y)
            elif typ == "wycinek":
                zrodlo, naglowek, wiersze = dane
                im, y = tekst_wycinka(zrodlo, naglowek, wiersze)
                odbitka_dokumentu(nazwa, im, P.wczytaj(mid), y)
            elif dane[0]:
                obraz = P._zrodlo(P.IL / f"{mid}.png")
                plate = P._zrodlo(P.IL / f"{mid}_plate.png")
                tlo, przod = P.w25d.ilustracja(obraz, plate)
                P.zapisz(nazwa, tlo, przod)
            else:
                P.ilustracja(nazwa, mid)


def wytnij(im, kadr):
    if kadr is None:
        return im
    return im.crop(tuple(round(u * n) for u, n in zip(kadr, im.size * 2)))


def tekst_wycinka(zrodlo, naglowek, wiersze):
    im = Image.new("RGB", (1470, 700), "#f1eadd")
    d = ImageDraw.Draw(im)
    meta = ImageFont.truetype(_font("seguisb.ttf"), 34)
    tytul = ImageFont.truetype(_font("georgiab.ttf"), 61)
    pismo = ImageFont.truetype(_font("georgia.ttf"), 43)
    d.text((78, 61), zrodlo, font=meta, fill="#825347")
    d.line((78, 132, 1392, 132), fill="#b8ab99", width=2)
    d.multiline_text((78, 189), naglowek, font=tytul, fill="#26201d", spacing=12)
    y = 384
    for wiersz in wiersze:
        d.text((78, y), wiersz, font=pismo, fill="#2e2825")
        y += 66
    podkreslenia = ([(78 / 1470, (y - 8) / 700,
                      min((78 + pismo.getlength(wiersze[-1])) / 1470, .95))] if wiersze else None)
    return im, podkreslenia


def odbitka_dokumentu(nazwa, im, tlo, y, portret=False):
    w, h = 2112, 1188
    bg = ImageOps.fit(tlo, (w, h), Image.Resampling.LANCZOS)
    bg = Image.blend(bg.filter(ImageFilter.GaussianBlur(9)), Image.new("RGB", (w, h), "#18140f"), .40)
    fg = Image.new("RGBA", (w, h))
    im.thumbnail((820 if portret else 1540, 945), Image.Resampling.LANCZOS)
    if im.width < 900 and not portret:
        im = ImageOps.contain(im, (1540, 945), Image.Resampling.LANCZOS)
    x, g = (175 if portret else (w - im.width) // 2), (h - im.height) // 2
    d = ImageDraw.Draw(fg)
    d.rectangle((x - 10, g - 10, x + im.width + 9, g + im.height + 9), fill="#e6dcd0")
    fg.paste(im, (x, g))
    if y is not None:
        for a, b, c in y:
            d.line((x + a*im.width, g + b*im.height, x + c*im.width, g + b*im.height),
                   fill="#ad4236", width=5)
    P.zapisz(nazwa, bg, np.asarray(fg))


def pasek(tekst, na, X=1370, Y=840, rozm=52, **opcje):
    return karta(tekst, na, X=X, Y=Y, rozm=rozm, **opcje)


def miejsce(poczatek, cel, nazwa, zoom, zakres, pin=None, koniec=None):
    """Mapa z jednym miejscem. Czasy są podane względem głosu sceny."""
    lat, lon = cel
    return mapa_ujecie([(poczatek, lat, lon, zoom), (koniec or poczatek + 6, lat, lon, zoom + .15)],
                       [(poczatek if pin is None else pin, lat, lon, nazwa)],
                       granice=[zakres])
