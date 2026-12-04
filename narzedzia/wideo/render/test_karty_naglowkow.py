"""Test limitu kart nagłówków (bez silnika): python -I -X utf8 test_karty_naglowkow.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import karty_naglowkow as K
from PIL import Image

def uj(a, b, n, k=True): return (a, b, n, k)

# dobre: 4 s co 30 s
assert K.naruszenia([uj(10, 14, "a"), uj(40, 44, "b"), uj(14, 20, "x", False)]) == []
# za długa
w = K.naruszenia([uj(10, 15, "a")]); assert len(w) == 1 and "5.0 s" in w[0][1], w
# za często
w = K.naruszenia([uj(10, 13, "a"), uj(30, 33, "b")]); assert len(w) == 1 and "20.0 s" in w[0][1], w
# dwa kadry tej samej karty bez przerwy = jedno pokazanie (3 + 3 = 6 s > 4 s)
w = K.naruszenia([uj(10, 13, "a"), uj(13, 16, "a")]); assert len(w) == 1 and "6.0 s" in w[0][1], w
# dwie karty z przerwą na innym ujęciu: osobne pokazania, ale za blisko siebie
w = K.naruszenia([uj(10, 13, "a"), uj(13, 16, "x", False), uj(16, 19, "b")]); assert len(w) == 1 and "6.0 s od poprzedniej" in w[0][1], w
# granica: dokładnie 30 s i 4 s przechodzi
assert K.naruszenia([uj(0, 4, "a"), uj(30, 34, "b")]) == []
# wykrywanie beżowej karty na obrazie warstwy
with tempfile.TemporaryDirectory() as d:
    kart = Image.new("RGBA", (1056, 594), (0, 0, 0, 0)); kart.paste(Image.new("RGBA", (600, 400), (245, 238, 225, 255)), (100, 100))
    kart.save(os.path.join(d, "k_przod.png"))
    Image.new("RGBA", (1056, 594), (30, 40, 50, 255)).save(os.path.join(d, "f_przod.png"))
    class C: pass
    c = {}
    assert K.czy_karta(dict(typ="foto", przod="k_przod.png"), d, C, c)
    assert not K.czy_karta(dict(typ="foto", przod="f_przod.png"), d, C, c)
    assert not K.czy_karta(dict(typ="foto"), d, C, c) and not K.czy_karta(dict(typ="cytat", przod="k_przod.png"), d, C, {})
    C.KARTY_NAGLOWKOW = ["f"]
    assert K.czy_karta(dict(typ="foto", przod="f_przod.png"), d, C, {})  # lista jawna
print("OK")
