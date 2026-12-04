"""Konfiguracja map wykorzystanych w teście."""
from sceny_wspolne import mapa_ujecie
import mapa

EDYNBURG = (55.9485, -3.202)
STUDIO = (55.95635, -3.18405)
MIAMI = (25.775, -80.205)
SZKOCJA = (56.35, -3.9)

SZKOCJA_K = [
    (-0.6, *SZKOCJA, 7.6),
    ("wschodzie", *SZKOCJA, 7.6),
    ("Edynburg", *EDYNBURG, 11.3),
    (7.15, *EDYNBURG, 11.3),
    (9.42, *STUDIO, 14),
]
LOT_K = [(0, 42, -45, 4.0), (2.6, 42, -45, 4.0), (9.0, 39, -49, 4.15)]
AMERYKI_K = [(11.1, 3, -88, 3.45), (19, 6, -91, 3.15)]


def geografia(klatki, piny=(), trasy=(), poziomy=()):
    if poziomy == (7, 9, 11, 13, 14):
        # Kolejne mozaiki wokół celu, bez pobierania całej Szkocji na zbliżeniu.
        moz = [
            (7, 53.9, -11.5, 59.1, 3.5),
            (9, 55.2, -4.95, 56.70, -1.51),
            (11, 55.65, -3.90, 56.25, -2.52),
            (13, 55.86, -3.43, 56.035, -2.98),
            (14, 55.91, -3.30, 56.002, -3.06),
        ]
    else:
        moz = mapa.mozaiki_auto([k[1:] for k in klatki])
        moz = [m for m in moz if not poziomy or m[0] in poziomy]
    return mapa_ujecie(klatki, piny, trasy, granice=moz)


def szkocja():
    return geografia(SZKOCJA_K, [
        ("Edynburg", *EDYNBURG, "Edynburg"),
        (9.42, *STUDIO, "Rockstar North · Calton Square"),
    ], poziomy=(7, 9, 11, 13, 14))


def lot():
    return geografia(LOT_K, [("Miami", *MIAMI, "Miami")],
                     [("leci", 5.15, [STUDIO, (51, -21), (43, -49), (34, -67), MIAMI])],
                     poziomy=(4,))


def ameryki():
    return geografia(AMERYKI_K, poziomy=(3,))


def los_angeles():
    centrum = (34.0522, -118.2437)
    return mapa_ujecie(
        [(11.1, 34.045, -118.305, 11.07), (20.6, *centrum, 11.3)],
        [("miasta", *centrum, "Los Angeles")],
        granice=[(11, 33.55, -119.09, 34.55, -117.52)],
    )
