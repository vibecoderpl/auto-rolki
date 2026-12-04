"""Rozdział 1 (test renderu 22.11): „Książka telefoniczna (1955–1972)”, sceny 011–035. Wzorzec: nvidia rozdz-1 v4 (sceny_r1_v3.py).
Tło stoi, warstwy wchodzą na słowo (znaczniki słów glos/slowa.json). Klipy: klipy/<nr>.mp4 (dokładne cięcie), napis = polskie tłumaczenie.
Podpisy v22 liczy silnik z pola `podpis`; zero plakietek.
"""
import mapa as M
import sys
from pathlib import Path
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
USTAWIENIA, args = wczytaj(sys.argv[1:])

POD_GLOSEM = -21.5
OSOBY = [
    dict(nazwa="Paul Jobs", tekst=["Paul", "Paula"], karta="Paul", rola=["przybrany", "adopcyjn"]),
    dict(nazwa="Clara Jobs", tekst=["Clara", "Clary"], karta="Clara", rola=["przybrana", "adopcyjn"]),
    dict(nazwa="Bill Hewlett", tekst=["Hewlett", "Hewletta", "Hewlettem"], karta="Hewlett", rola=["współzałożyciel"]),
    dict(nazwa="Bill Fernandez", tekst=["Fernandez"], karta="Fernandez", rola=["kolega"]),
    dict(nazwa="Steve Wozniak", tekst=["Wozniak", "Wozniaka", "Wozniakowi"], karta="Wozniak", rola=["Wozniak ur."]),
]
IGNORUJ = ["Straży Przybrzeżnej", "Palo Alto", "Jobsów", "Bill", "Steve'owi Wozniakowi", "San Francisco"]
SF = (37.7749, -122.4194)
PA = (37.4419, -122.1430)


def F(nr, przod=False, k_tlo=0.6, ziarno=3, **kam):
    d = dict(typ="foto", tlo=f"{nr}_tlo.png", k_tlo=k_tlo, ziarno=ziarno, kam=dict({"Z1": 0.07, "jx": 60}, **kam))
    if przod:
        d.update(przod=f"{nr}_przod.png", k_przod=1.0, k_tlo=0.3)
    return d


def IL(nr, **kam):
    return F(nr, k_tlo=0.85, ziarno=2, **kam)


def karta(tekst, X, Y, na, rozm=64, **kw):
    return dict(typ="karta", tekst=tekst, rozm=rozm, X=X, Y=Y, na=na, **kw)


KL_SF = [(0, 37.2, -121.2, 6.5), (1.0, SF[0], SF[1], 11.2)]
KL_PA = [(0, 37.60, -122.30, 10.0), (1.0, PA[0], PA[1], 13.2)]
MOZ_SF, MOZ_PA = M.mozaiki_auto([k[1:] for k in KL_SF]), M.mozaiki_auto([k[1:] for k in KL_PA])
M1_100 = (USTAWIENIA["folder_filmu"] / "02-research/pliki/m1-100.jpg").as_posix()

SCENY = [
    # 011 „San Francisco, 24 lutego 1955. Rodzi się chłopiec, którego matka nie może zatrzymać.”
    dict(nr="011", typ="mapa", mapa=dict(moz=MOZ_SF, klatki=[(0.0, 37.2, -121.2, 6.5), (2.4, SF[0], SF[1], 11.2)], sek=True,
                                          piny=[(2.6, SF[0], SF[1], "San Francisco")]),
         el=[karta("24 lutego 1955", 1380, 200, "dwudziesty", 76)],
         ujecia=[
             dict(na="Rodzi", **F("m1-088", jx=50, m=1.12), podpis="fot. nieznany / Steve Jobs Archive, 1957",
                  el=[karta("oddany do adopcji", 1380, 230, "matka", 58, kat=2)]),
         ]),
    # 015 telefon w nocy
    dict(nr="015", **IL("015", jx=-70), el=[dict(typ="kolko", rx=150, ry=170, X=1400, Y=290, na="telefon", dl=0.7), karta("Paul Jobs · przybrany ojciec", 560, 700, "Paula", 44), karta("Clara Jobs · przybrana matka", 560, 820, "Clary", 44)],
         ujecia=[
             dict(na="chłopiec", przesun=0.6, **IL("015", fx=0.12, fy=0.5, m=1.9, jx=50, Z1=0.05)),
             dict(na="Chcą", **IL("015", fx=0.8, fy=0.3, m=1.5, jx=-50),
                  el=[karta("Chcą go?", 600, 760, "Chcą", 64), karta("oczywiście!", 1350, 700, "oczywiście", 72, wejscie="stempel", kat=-4)]),
         ]),
    # 016 warunek: studia
    dict(nr="016", **IL("016", jx=60), el=[karta("jeden warunek", 1350, 240, "jeden", 60)],
         ujecia=[
             dict(na="matka", **IL("016", fx=0.1, fy=0.4, m=1.6, jx=50, Z1=0.05)),
             dict(na="kiedyś", **IL("016", fx=0.92, fy=0.2, m=2.1, jx=-40, Z1=0.05)),
             dict(na="Jobsowie", **IL("016", jx=60), el=[karta("obietnica", 1400, 800, "Jobsowie", 66, wejscie="stempel", kat=3)]),
         ]),
    # 017 Paul Jobs (słaba fotografia okrętu = odbitka)
    dict(nr="017", typ="plansza", plansza=[("Paul Jobs", 130)], czasy=[0.2], winieta=True,
         el=[karta("bez matury", 1380, 330, "skończył", 62, kat=3)],
         ujecia=[
             dict(na="Służył", typ="plansza", plansza=[("Paul Jobs", 130)], czasy=[0.0], winieta=True, podpis="fot. U.S. Navy, 1944",
                  el=[dict(typ="odbitka", plik=M1_100, szer=520, X=360, Y=800, na="okręcie", kat=-3, podpis="USS General Meigs", wejscie="lewo"),
                      karta("Straż Przybrzeżna", 1340, 330, "Straży", 58)]),
             dict(na="potem", typ="plansza", plansza=[("Paul Jobs", 130)], czasy=[0.0], winieta=True,
                  el=[karta("naprawiał i sprzedawał auta", 960, 800, "naprawiał", 58, kat=-2)]),
         ]),
    # 019 garaż (+ mały Jobs na chwilę)
    dict(nr="019", **F("b5-001", jx=-70), podpis="fot. Mathieu Thouvenin / Wikimedia Commons",
         el=[karta("stół warsztatowy", 1380, 230, "stół", 62)],
         ujecia=[dict(na="pewnego", **F("b5-001", fx=0.3, fy=0.5, m=1.5, jx=70), podpis="fot. Mathieu Thouvenin / Wikimedia Commons",
                      postac=dict(poza="dziecko_2", X=1500, Y=1010, skala=0.62, na="synowi", potem=[("kawałek", "dziecko_5", False)], k=1.1))]),
    # 020 klip Smithsonian 1995
    dict(nr="020", typ="cytat", podpis="Steve Jobs, Smithsonian, 1995",
         napis=[(0, "„Miał w garażu stół warsztatowy."), (2.9, "Kiedy miałem pięć, może sześć lat, wydzielił z niego mały kawałek"),
                (7.4, "i powiedział: Steve, to teraz twój stół."), (10.4, "I dał mi kilka swoich mniejszych narzędzi.”")],),
    # 027 licznik częstotliwości
    dict(nr="027", **F("m1-005", przod=True, jx=-50, m=1.12), podpis="Hewlett-Packard, broszura 9100A, 1968",
         el=[karta("licznik częstotliwości", 560, 250, "licznik", 56), karta("brakuje części", 1450, 330, "Brakuje", 60, kat=3, wejscie="stempel")],
         postac=dict(poza="dziecko_2", X=1650, Y=1030, skala=0.62, na="dwanaście", potem=[("Brakuje", "dziecko_4", False)],
                     do_na="części", poza_idzie="dziecko_3", X_out=2250, k=1.1)),
    # 028 książka telefoniczna Palo Alto
    dict(nr="028", **IL("028", jx=-60, fx=0.4),
         ujecia=[
             dict(na="Palo", typ="mapa", mapa=dict(moz=MOZ_PA, klatki=KL_PA, piny=[(0.15, PA[0], PA[1], "Palo Alto")]),
                  el=[karta("Bill Hewlett · współzałożyciel HP", 620, 900, "Hewlett", 44),
                      karta("numery nie były zastrzeżone", 1300, 200, "numery", 52, kat=-2)]),
         ]),
    # 029 Hewlett
    dict(nr="029", **IL("029", jx=60), el=[karta("Hewlett-Packard", 540, 250, "Hewlett#2", 62),
                                            karta("największa firma w okolicy", 1250, 880, "największej", 52, kat=2)]),
    # 030 klip: telefon do Hewletta
    dict(nr="030", typ="cytat", podpis="Steve Jobs, The Lost Interview, 1995",
         napis=[(0, "„Odebrał, a ja powiedziałem:"), (1.9, "dzień dobry, nazywam się Steve Jobs, nie zna mnie pan,"),
                (4.0, "ale mam dwanaście lat, buduję licznik częstotliwości"), (7.4, "i chciałbym trochę części zapasowych.”")],),
    # 031 Hewlett daje części
    dict(nr="031", **F("m1-113", przod=True, jx=60, m=1.12), podpis="fot. Rama / Musée Bolo / Wikimedia Commons",
         el=[karta("20 minut", 1500, 260, "dwudziestu", 64)],
         ujecia=[dict(na="Daje", przesun=0.5, **F("m1-113", przod=True, fx=0.5, fy=0.4, m=1.5, jx=-60), podpis="fot. Rama / Musée Bolo / Wikimedia Commons",
                      el=[karta("wakacyjna praca w HP", 520, 840, "wakacyjną", 56, kat=-2)])]),
    # 032 klip: po prostu pytałem
    dict(nr="032c", typ="cytat", podpis="Steve Jobs, Silicon Valley Historical Association, 1994",
         napis=[(0, "„Nigdy nie trafiłem na nikogo, kto by odmówił"), (2.6, "albo odłożył słuchawkę, kiedy dzwoniłem."), (5.0, "Po prostu pytałem.”")],),
    # 034 Wozniak
    dict(nr="034", **F("m1-093", jx=-60, m=1.1), podpis="Homestead High School, rocznik 1968 / fot. Perituss",
         el=[karta("1971", 1560, 220, "pierwszym", 80), karta("Bill Fernandez · kolega z sąsiedztwa", 600, 800, "Fernandez", 44, kat=-2),
             ],
         ujecia=[dict(na="Starszemu", **F("m1-093", fx=0.7, fy=0.4, m=1.6, jx=60), podpis="Homestead High School, rocznik 1968 / fot. Perituss",
                      el=[karta("5 lat starszy", 540, 260, "prawie", 56), karta("Steve Wozniak · późniejszy współzałożyciel Apple", 1200, 830, "Wozniakowi", 42, kat=2)])]),
    # 035 klip: poznałem Wozniaka
    dict(nr="035", typ="cytat", podpis="Steve Jobs, The Lost Interview, 1995",
         napis=[(0, "„Mniej więcej wtedy poznałem Steve'a Wozniaka."), (3.4, "Miałem jakieś czternaście, piętnaście lat."),
                (7.4, "Od razu się dogadaliśmy."), (9.6, "Był pierwszą osobą, która wiedziała o elektronice więcej niż ja.”")],),
]
