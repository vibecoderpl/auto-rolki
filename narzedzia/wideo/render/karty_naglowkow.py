"""Limit kart z nagłówkami artykułów (beżowa karta na rozmytym tle), 28.11, po filmie o GTA 6.
Limit z briefu całości GTA 6 (`06-produkcja/brief-calosc.md`): najwyżej 1 karta na ok. 30 s, każda <= 4 s.
Karta = ujęcie `foto` z warstwą `przod`, która jest: (1) wycinkiem w Montaz (`M.warstwy[...][0] == "wycinek"`),
(2) na liście `CFG.KARTY_NAGLOWKOW` (nazwy warstw), albo (3) beżową kartą na obrazie warstwy (papier #f5eee1, > 10% kadru).
Kolejne ujęcia kart bez przerwy (np. dwa kadry tej samej karty) to jedno pokazanie.
Ustawienia (opcjonalne, w konfiguracji rozdziału): KARTY_LIMIT_S = 4.0, KARTY_ODSTEP_S = 30.0, KARTY_NAGLOWKOW = [...];
KARTY_LIMIT_S = None wyłącza kontrolę dla rozdziału (np. film bez tego limitu w procesie)."""
from pathlib import Path

PAPIER = (245, 238, 225)
PROG_PAPIERU = 0.10
LIMIT_S = 4.0
ODSTEP_S = 30.0
PRZERWA_S = 0.35  # przerwa między ujęciami, powyżej której to już osobne pokazania


def papier_na_obrazie(sciezka):
    """Ułamek kadru (nieprzezroczysty piksel) w kolorze papieru karty; 0.0 gdy brak pliku."""
    try:
        from PIL import Image
        import numpy as np
        im = Image.open(sciezka).convert("RGBA")
    except (OSError, ImportError):
        return 0.0
    im.thumbnail((528, 297))
    a = np.asarray(im).astype(int)
    papier = ((abs(a[..., 0] - PAPIER[0]) < 10) & (abs(a[..., 1] - PAPIER[1]) < 10)
              & (abs(a[..., 2] - PAPIER[2]) < 12) & (a[..., 3] > 200))
    return float(papier.mean())


def czy_karta(u, warstwy_dir, cfg, cache):
    """Czy ujęcie `u` (słownik silnika) to karta nagłówka artykułu."""
    przod = u.get("przod")
    if u.get("typ") != "foto" or not przod:
        return False
    nazwa = str(przod).replace("_przod.png", "")
    if przod in cache:
        return cache[przod]
    m = getattr(cfg, "M", None)
    rodzaj = (getattr(m, "warstwy", {}).get(nazwa) or ("",))[0]
    wynik = (rodzaj == "wycinek" or nazwa in set(getattr(cfg, "KARTY_NAGLOWKOW", []))
             or (bool(warstwy_dir) and papier_na_obrazie(Path(warstwy_dir) / przod) > PROG_PAPIERU))
    cache[przod] = wynik
    return wynik


def pokazania(ujecia, przerwa=PRZERWA_S):
    """ujecia: [(początek, koniec, nazwa, czy_karta)] -> [(początek, koniec, [nazwy])] — ciągłe serie kart."""
    wyn = []
    for a, b, nazwa, karta in sorted(ujecia):
        if not karta:
            continue
        if wyn and a - wyn[-1][1] <= przerwa:
            wyn[-1] = (wyn[-1][0], max(wyn[-1][1], b), wyn[-1][2] + [nazwa])
        else:
            wyn.append((a, b, [nazwa]))
    return wyn


def naruszenia(ujecia, limit_s=LIMIT_S, odstep_s=ODSTEP_S, przerwa=PRZERWA_S):
    """[(czas, komunikat)]: karta dłuższa niż limit_s albo zaczynająca się mniej niż odstep_s po początku poprzedniej."""
    bl = []
    poprz = None
    for a, b, nazwy in pokazania(ujecia, przerwa):
        ladnie = ", ".join(dict.fromkeys(nazwy))
        if b - a > limit_s + 0.05:
            bl.append((a, f"karta nagłówka „{ladnie}” widoczna {b - a:.1f} s (max {limit_s:g} s)"))
        if poprz is not None and a - poprz < odstep_s - 0.05:
            bl.append((a, f"karta nagłówka „{ladnie}” po {a - poprz:.1f} s od poprzedniej (najwyżej 1 karta na {odstep_s:g} s)"))
        poprz = a
    return bl
