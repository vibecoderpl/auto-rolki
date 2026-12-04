# PRZYKŁAD z jednego filmu: podpisy osób i słowa do pominięcia są danymi tego filmu; podmień na swoje.
"""Ujęcia, podpisy v22 i role wykorzystywane w obu częściach testu."""
from pathlib import Path
from sceny_wspolne import F, SCENARIUSZ, foto, il, karta, ciecie

PODCAST = "Lex Fridman Podcast, 2025"
DAN = "Dan Houser · współzałożyciel Rockstara, scenarzysta GTA"
SAM = "Sam Houser · współzałożyciel i prezes Rockstara"
LESLIE = "Leslie Benzies · szef Rockstar North, producent GTA"
AARON = "Aaron Garbut · dyrektor artystyczny GTA V"
ROB = "Rob Nelson · producent Rockstar"
OSOBY = [
    dict(nazwa="Dan Houser", tekst=["Dan", "Dana", "Houser"], karta="Dan Houser", rola=["współtworzył"]),
    dict(nazwa="Sam Houser", tekst=["Sam", "Sama"], karta="Sam Houser", rola=["prezes"]),
    dict(nazwa="Leslie Benzies", tekst=["Leslie", "Benzis", "Benzies", "Benzjes", "Benziesa"], karta="Leslie Benzies", rola=["producent", "kieruje"]),
    dict(nazwa="Aaron Garbut", tekst=["Aaronem", "Aronem", "Garbutem", "Garbut"], karta="Aaron Garbut", rola=["stronę wizualną"]),
    dict(nazwa="Rob Nelson", tekst=["Rob", "Rob Nelson", "Nelson"], karta="Rob Nelson", rola=["producent"]),
    dict(nazwa="Trevor Philips", tekst=["Trevor", "Trevorem"], karta="Trevor Philips", rola=["bohater"]),
]
IGNORUJ = ["Rockstar North GTA Grand Theft Auto CVG Ocean Drive Red Dead Redemption Take-Two",
           "Na Ocean Na Gali Brytyjskiej Akademii W Edynburgu"]
PLIK_PAUZ = F / "06-produkcja/nagranie/pauzy.json"


def plansza(*wiersze, od_razu=True, podpis=""):
    return dict(typ="plansza", plansza=list(wiersze), plansza_od_ciecia=od_razu, podpis=podpis)


def klip(nr, przerwa=0, zastepstwo=None, karta_otwarcia=None, **opcje):
    scena = SCENARIUSZ[nr]
    klasyfikacja = "Hook" if nr.startswith("H") else scena["rozdzial"]
    lokalny = F / "06-produkcja" / f"rozdz-{klasyfikacja}" / "klipy" / f"{nr}.mp4"
    skrot = F / "05-timeline/klipy" / f"{nr}.mp4"
    if lokalny.is_file() or skrot.is_file():
        return dict(nr=nr, typ="cytat", napis=scena["cytat"], podpis=PODCAST,
                    **({"karta_otwarcia": dict(karta_otwarcia, Y=708)} if karta_otwarcia else {}),
                    przerwa=przerwa, slot=scena["czas"], **opcje)
    if zastepstwo:
        el = [karta(f"KLIP {nr}", -.55, X=1670, Y=885, rozm=40)]
        if karta_otwarcia:
            el.insert(0, karta_otwarcia)
        return dict(nr=nr, **zastepstwo, el=el, cisza=scena["czas"],
                    przerwa=przerwa, placeholder=True)
    return dict(nr=nr, **plansza((f"KLIP {nr}", 106), podpis=PODCAST if nr == "009" else ""),
                cisza=scena["czas"], przerwa=przerwa, placeholder=True)


def linia(na, X, Y, X1, Y1, **kw):
    return dict(typ="linia", na=na, X=X, Y=Y, X1=X1, Y1=Y1, **kw)


def obrys(na, X, Y, rx, ry, **kw):
    return dict(typ="kolko", na=na, X=X, Y=Y, rx=rx, ry=ry, **kw)


def dossier(tytul, na, podtytul, na2, podpis=""):
    return dict(**plansza((tytul, 98), (podtytul, 51, False), od_razu=False, podpis=podpis),
                czasy_na=[na, na2])
