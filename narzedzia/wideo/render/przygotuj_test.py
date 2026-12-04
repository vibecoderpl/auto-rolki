"""Przygotowanie używanych kadrów i warstw z zatwierdzonych materiałów."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image, ImageDraw
import przyg as P

from ustawienia import F, MAT

PROD = F / "06-produkcja"


def kadr(nr, mid, granice=None):
    im = P.wczytaj(mid)
    if granice:
        im = im.crop(tuple(round(v * n) for v, n in zip(granice, im.size * 2)))
    P.zapisz(nr, P.w25d.kadr169(im))


def grafika(nr, wariant):
    im = Image.new("RGB", (1920, 1080), "#242523")
    d = ImageDraw.Draw(im)
    kol, akcent = "#57574b", "#d89659"
    if wariant == "os":
        d.line((294, 605, 1626, 605), fill=kol, width=3)
        for x in (380, 960, 1540):
            d.ellipse((x-6, 599, x+6, 611), fill=akcent)
    elif wariant == "ulice":
        im.paste("#e7decd", (0, 0, 1920, 1080))
        d.rounded_rectangle((225, 185, 1695, 895), radius=11, fill="#d4cbb9", outline="#9d9486", width=4)
        for y, przes in ((240, 0), (472, 100), (704, 48)):
            for x in range(280 + przes, 1460, 235):
                d.rounded_rectangle((x, y, x+154, y+121), 7, fill="#b7ac98", outline="#aa9e87", width=2)
    else:
        d.line((240, 285, 1680, 285), fill=kol, width=2)
        d.line((240, 827, 1680, 827), fill=kol, width=2)
    P.zapisz(nr, im)


def warstwy():
    P.init(PROD / "rozdz-Hook")
    kadr("dan", "b-003-03", (.397, .11, .675, .50))
    kadr("sam", "b-003-04", (.46, .025, .655, .40))
    kadr("houserowie", "b-003-03", (.46, .12, .80, .51))
    kadr("premiera", "b-047-01")
    for nr in ("H09a", "H09b", "H09c"):
        P.ilustracja(nr, nr)
    grafika("os", "os")
    grafika("pytanie", "pasy")

    P.init(PROD / "rozdz-1")
    kadr("gala", "b-003-03")
    P.foto_plaskie("grupa", "b-003-04", fy=.45)
    kadr("garbut", "b-003-04", (.334, .025, .526, .315))
    kadr("miami", "m-049")
    kadr("z-lotu", "m-046")
    kadr("raport", "m-072", (0, .175, 1, .573))
    grafika("ulice", "ulice")
    grafika("kartoteka", "pasy")
    P.ilustracja("drzwi", "006_plate")
    for nr in ("006",):
        il = P._zrodlo(P.IL / f"{nr}.png")
        plate = P._zrodlo(P.IL / f"{nr}_plate.png")
        tlo, przod = P.w25d.ilustracja(il, plate)
        P.zapisz(nr, tlo, np.asarray(przod))


def warstwy_poprawek():
    P.init(PROD / "rozdz-Hook")
    kadr("western", "b-013-01")
    kadr("gta-v", "m-209")
    kadr("wyroznienie", "b-003-04", (.36, .045, .96, .54))
    kadr("odejscia", "b-003-04", (.466, .015, .982, .420))
    P.ilustracja("terminy", "034")

    P.init(PROD / "rozdz-1")
    kadr("benzies", "b-003-03", (.000, .165, .408, .509))
    kadr("dan", "b-003-03", (.397, .11, .675, .50))
    kadr("dan-009", "b-003-04", (.46, .014, .93, .383))
    kadr("gta-v", "m-209")
    kadr("studio-2016", "b-006-02")
    pozew = P.wczytaj("m-009").crop((81, 310, 715, 907))
    pozew = pozew.resize((949, 894), Image.LANCZOS)
    tlo = Image.new("RGB", (1920, 1080), "#30302d")
    tlo.paste(pozew, (111, 62))
    P.zapisz("pozew", tlo)


if __name__ == "__main__":
    if "--poprawki" in sys.argv:
        warstwy_poprawek()
    else:
        warstwy()
