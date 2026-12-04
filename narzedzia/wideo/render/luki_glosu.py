"""Luki w głosie hooka (27.11.2026): głos od pierwszej klatki i żadnej przerwy dłuższej niż 1 s.

Głos = lektorka, gospodarz i klipy z wypowiedzią, złożone jak w miksie filmu (bez muzyki, tła i scen `cisza`).
Jedyny wyjątek od luki: ujęcie muzyczne jawnie oznaczone `glos: "obraz"` w 04-scenariusz/sceny.json: wideo z ruchem,
najwyżej 3,5 s, z głosem w scenie przed i po; reszta ciszy w tej luce (poza ujęciem) łącznie najwyżej 1 s.
Scena bez głosu ze zdjęciem albo planszą blokuje zawsze, nawet krótka i oznaczona.
Pomiar energii, nie mowy: muzyka albo hałas WEWNĄTRZ klipu liczy się jak głos.
Używa tego kontrola-tempa.py; test: test_luki_glosu.py.
"""
import numpy as np

MAX_LUKA = 1.0      # s
MAX_OBRAZ = 3.5     # s, oznaczone ujęcie muzyczne
MAX_START = 0.2     # s ciszy na początku (cięcie klipu zostawia chwilę przed pierwszym słowem)
PROG_DB = -40       # jak przycinanie głosu w silniku
CEL_DB = -23.0      # poziom, do którego miks sprowadza każdy głos (limit +-16 dB)
OKNO = 0.01         # s
MIN_DZWIEK = 0.1    # s; krótsze trzaski nie przerywają luki


def tor_glosu(os_czasu, sr, bez_glosu=()):
    """OS silnika -> (tor mono z samym głosem, koniec ostatniego miejsca na dźwięk w s)."""
    czesci, koniec = [], 0
    for u, _, _, t, x in os_czasu:
        if x is None:
            continue
        a = round(t * sr)
        koniec = max(koniec, a + len(x))
        if "cisza" in u or u.get("nr") in bez_glosu:
            continue
        akt = x[np.abs(x) > 0.01]
        db = 10 * np.log10(np.mean(akt.astype(np.float64) ** 2)) if len(akt) else -90.0
        czesci.append((a, x * 10 ** (np.clip(CEL_DB - db, -16, 16) / 20)))
    tor = np.zeros(koniec, np.float32)
    for a, x in czesci:
        tor[a:a + len(x)] += x[:len(tor) - a]
    return tor, koniec / sr


def luki(tor, sr):
    """-> lista (od, do) w s: za późny start głosu (od 0) i każda przerwa dłuższa niż MAX_LUKA, także na końcu."""
    krok = int(sr * OKNO)
    n = len(tor) // krok
    moc = (tor[:n * krok].reshape(n, krok).astype(np.float64) ** 2).mean(1)
    brzmi = moc > 10 ** (PROG_DB / 10)
    dzwiek, i = [], 0
    while i < n:
        if not brzmi[i]:
            i += 1
            continue
        j = i
        while j < n and brzmi[j]:
            j += 1
        if (j - i) * OKNO >= MIN_DZWIEK - 1e-9:
            dzwiek.append((i * OKNO, j * OKNO))
        i = j
    dl = len(tor) / sr
    if not dzwiek:
        return [(0.0, dl)]
    out = []
    if dzwiek[0][0] > MAX_START + 1e-9:
        out.append((0.0, dzwiek[0][0]))
    konce = [b for _, b in dzwiek]
    poczatki = [a for a, _ in dzwiek[1:]] + [dl]
    out += [(a, b) for a, b in zip(konce, poczatki) if b - a > MAX_LUKA + 1e-9]
    return out


def _gra(x, sr):
    """Czy w dźwięku sceny cokolwiek słychać (po podgłośnieniu jak w torze)."""
    tor, _ = tor_glosu([[{}, 0, 0, 0, x]], sr)
    return luki(tor, sr) != [(0.0, len(tor) / sr)]


def sprawdz(os_czasu, sr, obraz=frozenset(), ruch=lambda u, dlugosc: True):
    """-> lista (czas, komunikat). obraz = numery scen z `glos: "obraz"`; ruch(ujęcie, s) = czy wideo się rusza."""
    sceny = {}                      # nr -> [od, do, ujęcia [(u, od, do)], ma głos]
    for u, a, b, t, x in os_czasu:
        s = sceny.setdefault(u["nr"], [a, b, [], False])
        s[1] = b
        s[2].append((u, a, b))
        if x is not None and "cisza" not in u and u["nr"] not in obraz and _gra(x, sr):
            s[3] = True
    kolejnosc = list(sceny)
    bl, dobre = [], []
    for i, nr in enumerate(kolejnosc):
        a, b, ujecia, glos = sceny[nr]
        if glos:
            continue
        zdjecia = sorted({u["typ"] for u, *_ in ujecia} - {"wideo", "cytat"})
        if zdjecia:
            bl.append((a, f"{nr}: obraz bez głosu to {', '.join(zdjecia)} (zdjęcie ani plansza bez głosu w hooku nie przejdzie)"))
        if nr not in obraz:
            continue
        powody = []
        if any(u["typ"] != "wideo" for u, *_ in ujecia):
            powody.append("to nie wideo")
        elif not all(ruch(u, k - p) for u, p, k in ujecia):
            powody.append("obraz stoi (stopklatka)")
        if b - a > MAX_OBRAZ + 1e-9:
            powody.append(f"trwa {b - a:.2f} s (max {MAX_OBRAZ:g} s)")
        if not (i > 0 and sceny[kolejnosc[i - 1]][3]):
            powody.append("przed nim nie ma głosu")
        if not (i + 1 < len(kolejnosc) and sceny[kolejnosc[i + 1]][3]):
            powody.append("po nim nie ma głosu")
        if powody:
            bl.append((a, f"{nr}: ujęcie muzyczne (glos: obraz) odrzucone: {'; '.join(powody)}"))
        else:
            dobre.append((a, b))
    tor, _ = tor_glosu(os_czasu, sr, obraz)
    dl = len(tor) / sr
    for od, do in luki(tor, sr):
        pod = [min(do, b) - max(od, a) for a, b in dobre if min(do, b) > max(od, a)]
        if od > 0 and do < dl - OKNO and len(pod) == 1 and do - od - pod[0] <= MAX_LUKA + 1e-9:
            continue
        nr = ", ".join(n for n, (a, b, *_) in sceny.items() if a < do and b > od)
        co = "głos nie rusza od pierwszej klatki, cisza" if od == 0 else "luka w głosie"
        bl.append((od, f"{co} {od:.2f}–{do:.2f} s ({do - od:.2f} s; sceny {nr}): dołóż lektorkę albo klip z wypowiedzią"))
    return bl
