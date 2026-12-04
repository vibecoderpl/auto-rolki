"""Elementy wspólne konfiguracji scen testu."""
import mapa
from ustawienia import F, MAT, SCENARIUSZ


def foto(nazwa, mid=None, przod=False, **kamera):
    k = dict(m=1.04, Z1=0.035, jx=35)
    k.update(kamera)
    scena = dict(typ="foto", tlo=f"{nazwa}_tlo.png", kam=k, k_tlo=0.55, winieta=False)
    if mid:
        autor = MAT[mid].get("autor")
        if not autor:
            raise ValueError(f"Brak podpisu materiału {mid}")
        scena["podpis"] = autor
    if przod:
        scena.update(przod=f"{nazwa}_przod.png", k_tlo=0.30, k_przod=1.0)
    return scena


def il(nazwa, **kamera):
    return foto(nazwa, **kamera)


def karta(tekst, na, X=960, Y=820, rozm=48, do=None, **opcje):
    return dict(typ="karta", tekst=tekst, na=na, do=do, X=X, Y=Y, rozm=rozm, **opcje)


def odbitka(mid, na, X, Y, szer, kat=0, do=None):
    return dict(typ="odbitka", plik=str(F / MAT[mid]["plik"]), na=na, do=do,
                X=X, Y=Y, szer=szer, kat=kat, wejscie="lewo")


def ciecie(na, obraz, *elementy):
    return {"na": na, "podpis": "", **obraz, "el": list(elementy)}


def cytat(nr, napis=None, **opcje):
    s = SCENARIUSZ[nr]
    return dict(nr=nr, typ="cytat", podpis=s["podpis"],
                napis=s["cytat"] if napis is None else napis, **opcje)


def mapa_ujecie(klatki, piny, trasy=(), granice=None, **kw):
    moz = granice if granice is not None else mapa.mozaiki_auto([k[1:] for k in klatki])
    return dict(typ="mapa", mapa=dict(moz=moz, klatki=klatki, piny=piny, trasy=trasy, sek=True),
                **kw)
