"""Hook (test renderu, 22.11): 0-25 s montaż głosu Jobsa (H01-H06, obraz co ~1,7-2 s), gospodarz o człowieku (H07-H13, ujęcia
na słowo, dynamiczniej niż reszta filmu), obietnica (H14-H16). Głos gospodarza = tymczasowy Charon (osobne pliki glos/H07..H16.wav).
Podpisy źródeł v22 liczy silnik z pola `podpis` (lewy dolny róg, bez plakietek); ilustracje bez podpisu.
"""
OSOBY = [dict(nazwa="Tim Cook", tekst=["Tima", "Cooka", "Tim", "Cook"], karta="Cook", rola=["następca"])]
IGNORUJ = ["Hare Kryszna"]
START = 0.15       # montaż zaczyna się od razu głosem Jobsa
FADE_IN = 0.0
POD_GLOSEM = -21.5


def F(nr, przod=False, k_tlo=0.6, ziarno=3, **kam):
    d = dict(typ="foto", tlo=f"{nr}_tlo.png", k_tlo=k_tlo, ziarno=ziarno, kam=dict({"Z1": 0.07, "jx": 60}, **kam))
    if przod:
        d.update(przod=f"{nr}_przod.png", k_przod=1.0, k_tlo=0.3)
    return d


def IL(nr, **kam):          # ilustracja: ruch całości
    return F(nr, k_tlo=0.85, ziarno=2, **kam)


def karta(tekst, X, Y, na, rozm=64, **kw):
    return dict(typ="karta", tekst=tekst, rozm=rozm, X=X, Y=Y, na=na, **kw)


import pathlib
if (pathlib.Path(__file__).resolve().parents[1] / "wspolne" / "ilustracje" / "H14.png").exists():
    H14 = dict(nr="H14", **IL("H14", jx=-70), przerwa=0.2,
               ujecia=[dict(na="ogoloną", **IL("H14", fx=0.85, fy=0.2, m=2.0, jx=-40, Z1=0.05)),
                       dict(na="szatach", **IL("H14", fx=0.85, fy=0.75, m=1.8, jx=40, Z1=0.05))])
else:   # tymczasowo (Codex jeszcze nie oddał ilustracji): plansza słowo po słowie, bez długowłosej wersji v1
    H14 = dict(nr="H14", typ="plansza", plansza=[("ogolona głowa", 96), ("boso", 96), ("szaty Hare Kryszna", 96)],
               czasy_na=["wraca", "ogoloną", "szatach"], winieta=True, przerwa=0.2)
C_SVHA = "Steve Jobs, Silicon Valley Historical Association, 1994"
SCENY = [
    # --- 0-25 s: urywki głosu Jobsa, każdy w całości na pełnym ekranie (v32), dynamika z cięć między klipami ---
    dict(nr="H01c", typ="cytat", napis="„Większość ludzi nie ma takich doświadczeń, bo nigdy nie pyta.”", podpis=C_SVHA, przerwa=0.12),
    dict(nr="H02c", typ="cytat", napis="„Powiedziano mi, że nie ma na to szans, więc zabrano mi gabinet.”",
         podpis="Steve Jobs, wywiad, 1985", przerwa=0.12),
    dict(nr="H03", typ="cytat", napis=[(0, "„Myślę, że wszyscy przegrali."), (2.3, "Ja przegrałem.”")], podpis="Steve Jobs, MIT, 1992", przerwa=0.12),
    dict(nr="H04", typ="cytat", napis="„Zwolnienie z Apple było najlepszym, co mogło mi się przydarzyć.”", podpis="Steve Jobs, Stanford, 2005", przerwa=0.12),
    dict(nr="H05", typ="cytat", napis="„Wyrzuciliśmy siedemdziesiąt procent rzeczy z planu produktów.”", podpis="Steve Jobs, Apple, 1997", przerwa=0.12),
    dict(nr="H06c", typ="cytat", napis="„Mam teraz wątrobę dwudziestokilkulatka.”", podpis="Steve Jobs, Apple, 2009", przerwa=0.3),
    # --- gospodarz o człowieku ---
    dict(nr="H07", **F("m1-088", jx=50, m=1.12), podpis="fot. nieznany / Steve Jobs Archive", przerwa=0.2,
         ujecia=[dict(na="Milioner", **F("g4b-019", jx=-80, m=1.15), podpis="fot. Binarysequence / Wikimedia Commons")]),
    dict(nr="H08", **IL("107", jx=70), przerwa=0.2,
         ujecia=[dict(na="firmy", **F("g4b-036", jx=-60), podpis="fot. Biały Dom / Wikimedia Commons", el=[
             karta("30 lat", 1450, 240, "trzydzieści", 70)])]),
    dict(nr="H09", **F("m5-099", jx=60, ziarno=0), podpis="fot. Rama / Wikimedia Commons", przerwa=0.2,
         ujecia=[dict(na="komputery", **F("m5-099", fx=0.3, fy=0.3, m=1.9, jx=-60, Z1=0.05), podpis="fot. Rama / Wikimedia Commons"),
                 dict(na="Pixar", **IL("150", jx=-70))],
         el=[karta("12 lat", 1500, 220, "dwanaście", 70)]),
    dict(nr="H10", **IL("208", jx=-60), przerwa=0.2,
         ujecia=[dict(na="daje", **F("m7-088", jx=70), podpis="fot. Blake Patterson / Wikimedia Commons")]),
    dict(nr="H11", **F("g4b-084", przod=True, jx=60, m=1.12), podpis="fot. Erik Pitti / Wikimedia Commons", przerwa=0.25),
    dict(nr="H12", **F("m5-100", jx=-60), podpis="fot. Coolcaesar / Wikimedia Commons", przerwa=0.2,
         ujecia=[dict(na="ani", **F("m5-100", fx=0.85, fy=0.3, m=1.9, jx=60, Z1=0.05), podpis="fot. Coolcaesar / Wikimedia Commons"),
                 dict(na="człowieka", **F("g4b-030", przod=True, jx=70, m=1.12), podpis="fot. Bernard Gotfryd / Library of Congress")]),
    dict(nr="H13", **IL("029", jx=60), przerwa=0.3, el=[karta("jeden nawyk", 520, 230, "nawyk", 66)],
         ujecia=[dict(na="On", **IL("209", jx=-70))]),
    # --- obietnica ---
    H14,
    dict(nr="H15", **IL("125", jx=60), przerwa=0.2,
         ujecia=[dict(na="wykłada", **F("m5-101", jx=-60), podpis="fot. Doug Menuez", el=[
             karta("20 mln $", 1480, 250, "dwadzieścia", 70)])]),
    dict(nr="H16", **F("g4b-087", jx=60), podpis="fot. Matthew Yohe / Wikimedia Commons", przerwa=0.3,
         ujecia=[dict(na="Tima", **F("b5-034", przod=True, jx=-60, m=1.12), podpis="fot. Mike Deerkoski / Wikimedia Commons",
                      el=[karta("Tim Cook · następca Jobsa w Apple", 640, 840, "Tima", 46)]),
                 dict(na="zaproponował", **F("g4b-086", jx=60), podpis="fot. Thomas R. Machnitzki / Wikimedia Commons")]),
]
