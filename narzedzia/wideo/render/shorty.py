"""Shorty Elon Musk. Pion, napisy i miks na bazie zaakceptowanego montażu Steve Jobs.

Użycie: python shorty.py 1 [2 3 4] [--podglad]
"""
from fonty import sciezka as _font  # czcionki bez ścieżek Windows (render/fonty.py)
import json
import math
import re
import subprocess
import sys
from functools import lru_cache
from difflib import SequenceMatcher
from time import time_ns
from pathlib import Path

import cv2
import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage, signal

P_ = Path(__file__).resolve().parent.parent
FILM = P_.parent
OUT = FILM / "08-shorty"
QA = OUT / "kontrola"
W, H, FPS, SR = 1080, 1920, 25, 48000
ZOLTY = (255, 214, 10)
FONT_NAP = _font("seguibl.ttf")
IL = "Ilustracja rekonstrukcyjna"
TURKUS = (43, 231, 223)
GRANAT = (13, 17, 41)
KLASYCZNE = (1, 3)
ROZDZIAL_MUZYKI = {2: "Hook", 4: "2"}
FILM_CALOSC = P_ / "test/film-calosc.mp4"

# Przedziały to indeksy słów z glos/slowa.json, z końcem wyłącznym.
# Numer rozdziału można podać przy zdaniu z innej części filmu.
GLOSY = {
    1: (5, 1.20, [("087", 0, 6), ("085", 3, 9), ("087", 6, 26), ("088", 0, 19)]),
    2: (4, 1.22, [("065", 12, 32), ("070",)]),
    3: (6, 1.15, [("105", 2, 9), ("100",), ("105", 9, 28), ("106", 24, None)]),
    4: (3, 1.24, [("054", 23, None), ("051", 0, 9), ("052", 0, 10), ("053", 0, 6),
                   ("055", 0, 16), ("061", 0, 8, 4)]),
}

# Rekonstrukcje, dokumenty i archiwa z montażu rozdziałów. Kadr jest
# opcjonalnym prostokątem (x0, y0, x1, y1) w ułamkach obrazu.
# Przy filmie lub klipie pierwszym argumentem jest także czas wejścia.
UJECIA = {
    1: [
        ("r5n17", IL, (.09, .05, .76, .93)),
        ("r5n15", IL, (.06, .08, .94, .92)),
        ("^", "Tesla · przekazanie pierwszych Model 3, 2017", 12.36, (.14, .015, .77, .80)),
        ("f087", "CBS This Morning · rozmowa z Gayle King, 2018"),
        ("r5n11", IL, (.08, .08, .85, .93)),
        ("r5n18", IL, (.15, .10, .92, .94)),
        ("!02-research/pliki/m-hala-cbs.webp", "CBS This Morning · hala w Fremont, 2018"),
        ("r5n21", IL, (.06, .08, .95, .97)),
        ("r5n16", IL, (.09, .04, .92, .85)),
        ("r5n20", "Rekonstrukcja na podstawie raportu Tesla Q2 2018", (.08, .03, .94, .92)),
        ("f088", "Tesla · dodatkowa linia GA4, 2018"),
    ],
    2: [
        ("r4n09", IL, (.06, .13, .96, .94)),
        ("r4n02", IL, (.20, .03, .98, .94)),
        ("@069", "Kimbal Musk · Lex Fridman Podcast, 2024", 4.90, (.36, .02, .96, .89)),
        ("r4n09", IL, (.54, .31, .91, .82)),
        ("r4n10", IL, (.03, .04, .72, .91)),
        ("!06-produkcja/wspolne/ilustracje/065.png", "Atol Kwajalein · mapa wykorzystana w filmie"),
        ("r4n14", IL, (.12, .04, .90, .92)),
        ("@Hook/H03", "Elon Musk · The Mars Society / Robert Zubrin", .76, (.09, .015, .75, .98)),
        ("f214", "Elon Musk, 2008 · fot. Brian Solis"),
        ("r4n11", IL, (.13, .13, .93, .92)),
        ("@074", "Elon Musk · Stanford eCorner, 2015", 1.10, (.19, .02, .73, .93)),
        ("r4n14", IL, (.25, .27, .78, .75)),
        ("!02-research/pliki/m-216.jpg", "SpaceX · czwarty start Falcon 1, 2008", (.23, .02, .75, .88)),
        ("r4n15", IL, (.02, .12, .72, .98)),
        ("r4n29", IL, (.12, .02, .92, .91)),
        ("r4n15", IL, (.22, .13, .98, .92)),
        ("!02-research/pliki/m-216.jpg", "SpaceX · czwarty start Falcon 1, 2008", (.03, .01, .97, .98)),
    ],
    3: [
        ("r6n15", IL, (.01, .02, .995, .98)),
        ("@099", "Elon Musk · TED / Chris Anderson, 2022", .42, (.12, .035, .70, .94)),
        ("r6n05", IL, (.17, .13, .90, .91)),
        ("r6n07", IL, (.14, .08, .88, .89)),
        ("r6n08", IL, (.03, .025, .85, .97)),
        ("r6n15", IL, (.23, .03, .74, .92)),
        ("r6n16", IL, (.01, .11, .98, .97)),
        ("!02-research/pliki/m-325.png", "Twitter, Inc. / Court of Chancery of Delaware", (.05, .04, .92, .72)),
        ("r6n17", IL, (.11, .13, .95, .94)),
        ("r6n18", IL, (.12, .03, .85, .93)),
        ("r6n20", "Rekonstrukcja wpisu · Elon Musk / Twitter, 26.10.2022", (.12, .005, .85, .99)),
        ("r6n19", IL, (.15, .08, .94, .97)),
    ],
    4: [
        ("r3n19", IL, (.15, .07, .91, .94)),
        ("!02-research/pliki/m-165.jpg", "Peter Thiel i Elon Musk · fot. Paul Sakuma / AP", (.02, .01, .98, .98)),
        ("r3n18", IL, (.13, .06, .89, .92)),
        ("r3n14", IL, (.12, .04, .94, .97)),
        ("!02-research/pliki/m-125-archiwum.png", "X.com · Internet Archive, 1.03.2000", (.04, .03, .88, .81)),
        ("r3n13", IL, (.06, .06, .85, .95)),
        ("!02-research/pliki/m-120-archiwum.png", "Confinity · Internet Archive", (.02, .02, .89, .85)),
        ("paypal-monitor", "Monitor z logo PayPal · fot. Paul Sakuma / AP", (.21, .09, .77, .94)),
        ("r3n16", IL, (.13, .06, .87, .96)),
        ("r3n15", IL, (.16, .02, .87, .92)),
        ("prospekt", "PayPal · formularz S-1 / SEC EDGAR", (.10, .07, .51, .95)),
        ("transakcja", "eBay i PayPal · komunikat złożony w SEC", (.075, .20, .62, .85)),
        ("r3n21", IL, (.07, .08, .86, .96)),
        ("kapital", "eBay i PayPal · komunikat złożony w SEC", (.075, .20, .62, .86)),
        ("r3n22", IL, (.12, .06, .82, .95)),
        ("!02-research/pliki/m-169-archiwum.png", "SpaceX · Internet Archive, 28.09.2002", (.02, .02, .81, .85)),
        ("!02-research/pliki/m-217.jpg", "Hala SpaceX, 2008 · fot. Steve Jurvetson", (.04, .05, .99, .96)),
    ],
}


def plan_ujec(nr):
    ch, _, _ = GLOSY[nr]
    return [(ch, *shot) for shot in UJECIA[nr]]


def rozdzial(n):
    return P_ / f"rozdz-{n}"


def wav(p):
    audio = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(p), "-ac", "2", "-ar", str(SR),
        "-f", "f32le", "-",
    ])
    return np.frombuffer(audio, np.float32).reshape(-1, 2)


def rms_db(x):
    return 20 * math.log10(float(np.sqrt(np.mean(x.astype(np.float64) ** 2))) + 1e-9)


def obwiednia(x, czas):
    return np.sqrt(np.maximum(ndimage.uniform_filter1d(x * x, round(SR * czas)), 0))


def przytnij(x, prog_db=-40, zapas=0.04):
    """Odtwarza punkt odniesienia istniejącego slowa.json."""
    aktywne = np.flatnonzero(obwiednia(x, .02) > 10 ** (prog_db / 20))
    margines = round(zapas * SR)
    return x[max(0, aktywne[0] - margines):aktywne[-1] + margines]


def tempo_glosu(x, tempo):
    p = subprocess.run([
        "ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
        "-af", f"atempo={tempo}", "-f", "f32le", "-",
    ], input=x.tobytes(), stdout=subprocess.PIPE, check=True)
    y = np.frombuffer(p.stdout, np.float32).copy()
    fade = np.linspace(0, 1, round(.008 * SR), dtype=np.float32)
    y[:len(fade)] *= fade
    y[-len(fade):] *= fade[::-1]
    return y


def przerwa(x, koniec, poczatek):
    """Wybiera cichy punkt między całymi zdaniami w tej samej scenie."""
    a, b = sorted((round(koniec * SR), round(poczatek * SR)))
    if b - a < .025 * SR:
        return (a + b) // 2
    env = obwiednia(x[a:b], .012)
    margines = min(round(.012 * SR), len(env) // 4)
    return a + margines + int(np.argmin(env[margines:len(env) - margines]))


@lru_cache
def scenariusz():
    plik = FILM / "04-scenariusz/sceny.json"
    return {s["nr"]: s["tekst"] for s in json.loads(plik.read_text(encoding="utf-8"))["sceny"]}


def zapis_slow(nr, sl):
    """Zachowaj zapis ze scenariusza i czasy rozpoznane w plikach audio."""
    tekst = scenariusz()[nr]
    zapis = {
        "065": {"Falcon jeden": "Falcon 1", "dwa tysiące ósmego": "2008"},
        "070": {"Dwudziestego ósmego": "28", "Falcon jeden": "Falcon 1"},
        "085": {"dwa tysiące siedemnastego": "2017", "Modelu trzy": "Modelu 3"},
        "088": {"pięć tysięcy": "5 tysięcy"},
        "100": {"czterdziestu czterech": "44"},
        "055": {"półtora miliarda": "1,5 mld"},
    }
    for pelna, krotka in zapis.get(nr, {}).items():
        tekst = tekst.replace(pelna, krotka)
    kanon = tekst.split()

    def klucz(w):
        w = re.sub(r"[^\w]", "", w.lower())
        return {"mask": "musk", "mózg": "musk", "muzka": "muska",
                "konfinity": "confinity", "gail": "gayle"}.get(w, w)

    matcher = SequenceMatcher(None, [klucz(w[0]) for w in sl], [klucz(w) for w in kanon], autojunk=False)
    wynik = []
    for _, a, b, c, d in matcher.get_opcodes():
        if c == d:
            continue
        if b - a == d - c:
            wynik.extend((kanon[k], sl[j][1], sl[j][2], j, j + 1) for j, k in zip(range(a, b), range(c, d)))
            continue
        t0 = sl[a][1] if a < len(sl) else sl[-1][2]
        t1 = sl[b - 1][2] if b > a else t0
        for k in range(c, d):
            wynik.append((kanon[k], t0 + (t1 - t0) * (k - c) / (d - c),
                          t0 + (t1 - t0) * (k + 1 - c) / (d - c), a, b))
    return wynik


@lru_cache
def znaczniki(ch):
    return json.loads((rozdzial(ch) / "glos/slowa.json").read_text(encoding="utf-8"))


def narracja(ch, wez, tempo, szybkie=False):
    x_os, slowa, sceny = [], [], []
    miejsce = 0
    for nr, *zakres in wez:
        lo, hi = zakres[:2] if zakres else (0, None)
        roz = zakres[2] if len(zakres) == 3 else ch
        katalog = rozdzial(roz) / "glos"
        surowe = przytnij(wav(katalog / f"{nr}.wav").mean(axis=1))
        sl = znaczniki(roz)[nr]
        hi = len(sl) if hi is None else hi
        a = przerwa(surowe, sl[lo - 1][2], sl[lo][1]) if lo else 0
        b = przerwa(surowe, sl[hi - 1][2], sl[hi][1]) if hi < len(sl) else len(surowe)
        # Przy cięciu zdania zostaje krótki oddech, a nie pół źródłowej pauzy.
        aktywne = np.flatnonzero(obwiednia(surowe[a:b], .016) > .007)
        stary_a = a
        a = stary_a + max(0, int(aktywne[0]) - round(.014 * SR))
        b = min(b, stary_a + int(aktywne[-1]) + round(.035 * SR))
        glos = tempo_glosu(surowe[a:b], tempo)
        start = miejsce / SR
        tekst = []
        for w, t0, t1, wa, wb in zapis_slow(nr, sl):
            if not lo <= wa < hi or wb > hi:
                continue
            t0, t1 = [start + max(0, min(t - a / SR, (b - a) / SR)) / tempo for t in (t0, t1)]
            if not tekst:
                w = w[0].upper() + w[1:]
            slowa.append([w, t0, t1])
            tekst.append(w)
        sceny.append({"nr": nr, "rozdzial": roz, "czas": round(start, 3), "slowa": tekst})
        x_os.extend((glos, np.zeros(round((.07 if szybkie else .10) * SR), np.float32)))
        miejsce += sum(len(i) for i in x_os[-2:])
    return skroc_pauzy(np.concatenate(x_os[:-1]), slowa, sceny, szybkie)


def skroc_pauzy(glos, slowa, sceny, szybkie=False):
    aktywne = np.flatnonzero(obwiednia(glos, .025) > .013)
    prog, zostaw = (.28, .14) if szybkie else (.52, .36)
    przerwy = np.flatnonzero(np.diff(aktywne) > prog * SR)
    ciecia = []
    for i in przerwy:
        a, b = int(aktywne[i]), int(aktywne[i + 1])
        srodek = (a + b) // 2
        pol = (b - a - round(zostaw * SR)) // 2
        ciecia.append((srodek - pol, srodek + pol))
    if not ciecia:
        return glos, slowa, sceny

    def po_cieciu(t):
        k = round(t * SR)
        return (k - sum(max(0, min(k, b) - a) for a, b in ciecia)) / SR

    for slowo in slowa:
        slowo[1:] = [po_cieciu(t) for t in slowo[1:]]
    for scena in sceny:
        scena["czas"] = round(po_cieciu(scena["czas"]), 3)
    granice = [0, *[k for ab in ciecia for k in ab], len(glos)]
    czesci = [glos[a:b].copy() for a, b in zip(granice[::2], granice[1::2])]
    fade = np.linspace(0, 1, round(.006 * SR), dtype=np.float32)
    for lewa, prawa in zip(czesci, czesci[1:]):
        lewa[-len(fade):] *= fade[::-1]
        prawa[:len(fade)] *= fade
    return np.concatenate(czesci), slowa, sceny


@lru_cache
def czc(r):
    return ImageFont.truetype(FONT_NAP, r)


def kawalki_frazy(slowa):
    """Podział 3–6 słów z preferencją naturalnych granic zdań i fraz."""
    n = len(slowa)
    koszt = [float("inf")] * n + [0.0]
    wybory = [0] * n
    for pos in range(n - 1, -1, -1):
        for end in range(pos + 3, min(pos + 6, n) + 1):
            fragment = [w[0] for w in slowa[pos:end]]
            inter = sum(i.endswith((".", "?", "!", "”.")) for i in fragment[:-1])
            ocena = koszt[end] + .24 * (end - pos - 4) ** 2 + 2.5 * inter
            if not fragment[-1].endswith((".", ",", ":", "?", "!", "”.")):
                ocena += .65
            if fragment[-1].lower() in {"w", "z", "we", "o", "do", "za", "po", "na", "i", "że", "się", "dwa"}:
                ocena += 2
            if end < n and (fragment[-1], slowa[end][0].rstrip(".,")) in {
                ("Falcon", "1"), ("Modelu", "3"), ("Gayle", "King"), ("28", "września")
            }:
                ocena += 9
            if slowa[end - 1][2] - slowa[pos][1] > 2.8:
                ocena += 1
            if ocena < koszt[pos]:
                koszt[pos], wybory[pos] = ocena, end
    pos = 0
    while pos < n:
        end = wybory[pos]
        if end <= pos:
            raise ValueError("Nie znaleziono podziału napisów")
        yield slowa[pos:end]
        pos = end


def napis_frazy(sl, akcent=ZOLTY, wyroznienie=None):
    """Dwuwierszowy krój i wyróżnienie słowa jak w NVIDIA v6."""
    for rozmiar in range(85, 52, -3):
        f = czc(rozmiar)
        podzial = min(range(1, len(sl)), key=lambda i:
                     max(f.getlength(" ".join(sl[:i])), f.getlength(" ".join(sl[i:]))))
        linie = [sl] if f.getlength(" ".join(sl)) <= 860 else [sl[:podzial], sl[podzial:]]
        if max(f.getlength(" ".join(li)) for li in linie) <= 860:
            break
    im = Image.new("RGBA", (W, 230))
    d = ImageDraw.Draw(im)
    if wyroznienie is None:
        wyroznienie = max(range(len(sl)), key=lambda i: len(re.sub(r"[^\w]", "", sl[i])))
    i = 0
    for j, linia in enumerate(linie):
        sp = f.getlength(" ")
        x = (W - sum(f.getlength(w) for w in linia) - sp * (len(linia) - 1)) / 2
        y = 115 + (j - (len(linie) - 1) / 2) * (rozmiar + 7)
        for w in linia:
            d.text((x, y), w, font=f, fill=akcent if i == wyroznienie else "white",
                   anchor="lm", stroke_fill=(10, 10, 10), stroke_width=8)
            x += f.getlength(w) + sp
            i += 1
    return im


def podpis(tekst):
    f = ImageFont.truetype(_font("segoeui.ttf"), 25)
    im = Image.new("RGBA", (W, 46))
    ImageDraw.Draw(im).text((W / 2, 22), tekst, font=f, fill=(241, 239, 232),
                            anchor="mm", stroke_width=2, stroke_fill=(22, 23, 23))
    return im


def rytm(muzyka):
    """Onsety muzyki z dodatniego przyrostu widma, z naciskiem na dół pasma."""
    x = muzyka[::3].mean(axis=1)
    f, t, z = signal.stft(x, SR // 3, nperseg=512, noverlap=352)
    w = np.where(f < 220, 2.4, np.where(f < 3500, 1, .35))
    flux = np.maximum(np.diff(np.log1p(50 * np.abs(z)), axis=1, prepend=0), 0).T @ w
    flux = ndimage.gaussian_filter1d(flux, 1.4)
    peaks, _ = signal.find_peaks(flux, distance=14, prominence=np.quantile(flux, .65))
    return t[peaks], flux[peaks]


def plan_muzyki(muzyka, voice_end, ujecia, szybkie=False):
    """Znajdź końcowy akcent i ustaw cięcia możliwie blisko uderzeń."""
    peak_t, peak_e = rytm(muzyka)
    minimum = max(20. if szybkie else 22., voice_end + .46)
    maximum = min(25. if szybkie else 26., voice_end + .91)
    if maximum < minimum:
        raise ValueError(f"Głos ma {voice_end:.2f} s, poza zakresem montażu")
    koniec = min(math.floor(maximum * FPS), round(max(minimum, voice_end + .68) * FPS))
    dl = koniec / FPS
    cel = dl - .16
    min_kl, max_kl = (30, 40) if szybkie else (45, 63)
    n = len(ujecia)
    referencja = np.quantile(peak_e, .8)
    energia = obwiednia(muzyka.mean(axis=1), .028)
    min_energia = .25 * np.quantile(energia[::960], .75)
    best = None
    for i in np.flatnonzero((peak_t >= cel + 1) & (peak_t < len(muzyka) / SR - 1)):
        offset = peak_t[i] - cel
        a = round(peak_t[i] * SR)
        przed = energia[a - round(.16 * SR):a - round(.04 * SR)].mean()
        po = energia[a + round(.025 * SR):a + round(.13 * SR)].mean()
        przyrost = 20 * math.log10((po + 1e-6) / (przed + 1e-6))
        if przyrost < 3 or po < min_energia:
            continue
        map_t = np.rint((peak_t - offset) * FPS).astype(int)
        bity = {f: min(1.5, e / referencja) for f, e in zip(map_t, peak_e) if 0 < f < koniec}
        stany = {0: (0., [0])}
        for k in range(1, n):
            nominal = k * koniec / n
            lo = max(round(nominal) - 6, k * min_kl, koniec - (n - k) * max_kl)
            hi = min(round(nominal) + 6, k * max_kl, koniec - (n - k) * min_kl)
            nowe = {}
            for f in range(lo, hi + 1):
                for prev in range(f - max_kl, f - min_kl + 1):
                    if prev not in stany:
                        continue
                    score, path = stany[prev]
                    cena = score + bity.get(f, 0) * 1.3 - .014 * (f - nominal) ** 2
                    if f not in nowe or cena > nowe[f][0]:
                        nowe[f] = cena, [*path, f]
            stany = nowe
        if not stany:
            continue
        score, frames = max(stany.values())
        score += 4 * min(2.5, peak_e[i] / referencja) + .8 * min(24, przyrost)
        if best is None or score > best[0]:
            best = score, offset, frames, float(peak_e[i] / referencja), float(przyrost)
    if best is None:
        raise ValueError(f"Nie udało się znaleźć zakończenia na uderzeniu dla {n} ujęć i {dl:.2f} s")
    _, offset, frames, ratio, przyrost = best
    ciecia = [f / FPS for f in frames]
    # Cięcie sygnalizuje uderzenia w granicy jednej klatki. Pozostałe
    # akcenty uruchamiają krótką reakcję tła albo istniejącej linii.
    mocne = [float(t - offset) for t, e in zip(peak_t, peak_e)
             if 0 < t - offset < dl and e >= referencja
             and all(abs(t - offset - c) > 1 / FPS for c in ciecia)]
    if all(abs(t - cel) > 1 / FPS for t in mocne):
        mocne.append(cel)
    return dl, offset, ciecia, cel, ratio, przyrost, sorted(mocne)


def miks(glos, muzyka, offset, dl):
    n = round(dl * SR)
    lek = np.pad(glos, (0, n - len(glos)))
    t = np.arange(n) / SR
    m = muzyka[round(offset * SR):round(offset * SR) + n].copy()
    lv = rms_db(glos[obwiednia(glos, .045) > .011])
    instrumental = 10 ** ((lv - rms_db(m)) / 20)
    # Pod głosem proporcja z NVIDIA v6. Po puencie płynny powrót w 0,27 s.
    u = np.clip((t - len(glos) / SR + .025) / .27, 0, 1)
    gain = 10 ** ((-21.5 + 20.5 * (u * u * (3 - 2 * u))) / 20)
    gain *= np.clip(t / .025, 0, 1) * np.clip((dl - t) / .012, 0, 1)
    m *= (instrumental * gain[:, None]).astype(np.float32)
    mixed = lek[:, None] + m
    base = ["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-"]
    rr = subprocess.run([*base, "-af", "ebur128", "-f", "null", "-"],
                        input=mixed.tobytes(), capture_output=True, check=True)
    lufs = float(re.findall(rb"^\s*I:\s*(-?[\d.]+) LUFS", rr.stderr, re.M)[-1])
    result = subprocess.check_output([
        *base, "-v", "error", "-af", f"volume={-14 - lufs:.2f}dB,alimiter=limit=0.89:level=false:latency=true",
        "-f", "f32le", "-",
    ], input=mixed.tobytes())
    return result, lv, rms_db(m[-round(.18 * SR):])


VS = """#version 330
uniform vec4 rect;
out vec2 uv;
void main() {
    uv = vec2(float(gl_VertexID & 1), float((gl_VertexID >> 1) & 1));
    vec2 px = rect.xy + uv * rect.zw;
    gl_Position = vec4(px / vec2(1080.0, 1920.0) * 2.0 - 1.0, 0, 1);
}
"""

FS = """#version 330
uniform sampler2D img;
uniform vec4 crop;
uniform float shade;
uniform int kind;
in vec2 uv;
out vec4 rgb;
void main() {
    vec4 c = texture(img, crop.xy + uv * crop.zw);
    if (kind == 1) {
        vec2 p = uv - 0.5;
        c.rgb *= shade * (1.0 - 0.53 * dot(p,p));
    } else if (kind == 2) {
        float a = min(min(uv.x, 1.0-uv.x) * 23.0, min(uv.y, 1.0-uv.y) * 21.0);
        c.a *= smoothstep(0.0, 1.0, a);
    }
    rgb = c;
}
"""


class Pion:
    def __init__(self, turkus=False):
        self.turkus = turkus
        self.ctx = moderngl.create_standalone_context()
        print("Kompozycja OpenGL:", self.ctx.info["GL_RENDERER"], flush=True)
        self.fb = self.ctx.simple_framebuffer((W, H), components=3)
        self.fb.use()
        self.shader = self.ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.vao = self.ctx.vertex_array(self.shader, [])
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        if self.turkus:
            self.linia = self.tekstura(Image.new("RGBA", (1, 1), (*TURKUS, 218)))

    def tekstura(self, im):
        tex = self.ctx.texture(im.size, len(im.getbands()), im.tobytes())
        tex.filter = moderngl.LINEAR, moderngl.LINEAR
        tex.repeat_x = tex.repeat_y = False
        return tex

    def rysuj(self, tex, rect, crop=(0., 0., 1., 1.), shade=1., kind=0):
        tex.use()
        self.shader["rect"].value = rect
        self.shader["crop"].value = crop
        self.shader["shade"].value = shade
        self.shader["kind"].value = kind
        self.vao.render(moderngl.TRIANGLE_STRIP, vertices=4)

    def klatka(self, ruch, u, caption, clip_frame=None, akcent_muzyki=0.):
        bg, fg, podpis_tex, front_mode, ruch_x = ruch
        z = 1 + .033 * u
        aspect = bg.width / bg.height
        cw = (W / H) / aspect / z
        ch = 1 / z
        self.rysuj(bg, (0, 0, W, H), ((1 - cw) * (.5 + .025 * u * ruch_x), (1 - ch) / 2, cw, ch),
                   shade=(.68 if front_mode else .79) * (1 + .16 * akcent_muzyki * (not self.turkus)),
                   kind=1)
        if clip_frame is not None:
            fg.write(clip_frame)
        max_w, max_h = (966, 1065) if front_mode else (1024, 1150)
        sk = min(max_w / fg.width, max_h / fg.height) * (.98 + .034 * u)
        w, h = fg.width * sk, fg.height * sk
        # Trzymaj dół obrazu nad napisami, także dla pionowych dokumentów i logotypów.
        y = min(865 - h / 2, 1220 - h) - 12 * u
        x = (W - w) / 2 + ruch_x * (u - .5) * 15
        self.rysuj(fg, (x, y, w, h), kind=0 if front_mode else 2)
        if self.turkus:
            # Dwa otwarte narożniki poruszają się razem z obrazem.
            a, b = max(18, x - 12), min(W - 18, x + w + 12)
            c, d = y - 12, y + h + 12
            for r in ((a, c, 36, 2), (a, c, 2, 24), (b - 36, d, 36, 2), (b, d - 22, 2, 24)):
                self.rysuj(self.linia, r, shade=1., kind=0)
            szerokosc = 66 + 46 * akcent_muzyki
            self.rysuj(self.linia, ((W - szerokosc) / 2, 1465, szerokosc, 3))
        # podpis źródła wyłączony (właściciel 27.11: usuń napisy źródeł w shortach)
        if caption is not None:
            self.rysuj(caption, (0, 1218, W, 230))
        return self.fb.read(components=3, alignment=1)


def klip_klatki(p, start, ile, kadr=1.):
    if isinstance(kadr, tuple):
        x0, y0, x1, y1 = kadr
    else:
        x0, y0, x1, y1 = 0., 0., 1., kadr
    filtr = (f"crop=trunc(iw*{x1 - x0:.5f}/2)*2:trunc(ih*{y1 - y0:.5f}/2)*2:"
             f"iw*{x0}:ih*{y0},fps={FPS},scale=960:-2,setsar=1")
    wejscie = (["-framerate", str(FPS), "-start_number", str(round(start * FPS) + 1)]
               if "%04d" in p.name else ["-ss", str(start)])
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", *wejscie, "-i", str(p), "-an", "-vf",
        filtr, "-frames:v", str(ile), "-c:v", "mjpeg",
        "-f", "image2pipe", "-",
    ])
    from io import BytesIO
    obrazy = []
    for b in re.findall(rb"\xff\xd8.*?\xff\xd9", raw, flags=re.S):
        with Image.open(BytesIO(b)) as f:
            obrazy.append(f.convert("RGB"))
    if len(obrazy) != ile:
        raise ValueError(f"{p.name}: odczytano {len(obrazy)} z {ile} klatek")
    return obrazy


def wycinek(im, box):
    return im.crop([round(v * s) for v, s in zip(box, (*im.size, *im.size))])


def przygotuj_ujecie(gpu, shot, ile, i):
    ch, ident, credit, *argument = shot
    kat = rozdzial(ch)
    frames = None
    if ident.startswith("@") or ident == "^":
        if ident == "^":
            zrodlo = FILM_CALOSC
        elif "/" in ident:
            roz, scena = ident[1:].split("/")
            zrodlo = rozdzial(roz) / "klipy" / scena / "%04d.jpg"
        else:
            zrodlo = kat / "klipy" / ident[1:] / "%04d.jpg"
        obrazy = klip_klatki(zrodlo, argument[0], ile, *argument[1:])
        im = obrazy[0]
        bg = im.resize((208, 116), Image.Resampling.BILINEAR)
        frames = [a.tobytes() for a in obrazy]
        przod = True
    elif ident.startswith("!"):
        bg = Image.open(FILM / ident[1:]).convert("RGB")
        im = wycinek(bg, argument[0]) if argument else bg
        przod = True
    else:
        p = kat / "warstwy" / f"{ident}_tlo.png"
        bg = Image.open(p).convert("RGB")
        if argument:
            im = wycinek(bg, argument[0])
            przod = False
        else:
            im = Image.open(p.with_name(f"{ident}_przod.png")).convert("RGBA")
            im = im.crop(im.getbbox())
            przod = True
    # Rozmycie tła liczone raz dla danego ujęcia, ruch i kompozycja na GPU.
    bg = Image.fromarray(cv2.GaussianBlur(np.asarray(bg.resize((384, 216))), (0, 0), 9))
    if gpu.turkus:
        bg = Image.blend(bg, Image.new("RGB", bg.size, GRANAT), .78)
    return (gpu.tekstura(bg), gpu.tekstura(im), gpu.tekstura(podpis(credit)), przod, (-1) ** i), frames


def render(nr, podglad=False):
    ch, tempo, wez = GLOSY[nr]
    ujecia = list(plan_ujec(nr))
    szybkie = nr not in KLASYCZNE
    kontrola = QA / str(nr)
    kontrola.mkdir(parents=True, exist_ok=True)
    glos, slowa, sceny = narracja(ch, wez, tempo, szybkie)
    wybor = json.loads((P_ / "muzyka/wybor.json").read_text(encoding="utf-8"))
    rozdzial_muzyki = ROZDZIAL_MUZYKI.get(nr, str(ch))
    utwor = next(o["plik"] for o in wybor["rozdzialy"] if o["rozdzial"] == rozdzial_muzyki)
    muzyka = wav(P_ / "muzyka" / utwor)
    dl, offset, cuts, beat, ratio, przyrost, akcenty = plan_muzyki(muzyka, len(glos) / SR, ujecia, szybkie)
    frazy = list(kawalki_frazy(slowa))
    info = {"muzyka": utwor, "ujecia": ujecia, "czas": dl, "tempo": tempo, "glos_koniec": round(len(glos) / SR, 3),
            "zrodla": sceny, "ciecia": cuts, "slowa": slowa, "frazy": frazy,
            "takt": round(beat, 3), "takt_zrodlo": round(offset + beat, 3),
            "sila_taktu": round(ratio, 2), "przyrost_uderzenia_db": round(przyrost, 2),
            "muzyka_od": round(offset, 3), "akcenty_obrazu_s": [round(t, 3) for t in akcenty]}
    print(nr, "czas", dl, "głos do", info["glos_koniec"], "cięcia", cuts,
          "transjent", beat, "z siłą", round(ratio, 2), flush=True)
    if podglad:
        for f in frazy:
            print(f"{f[0][1]:5.2f}", " ".join(w[0] for w in f), flush=True)
        return
    audio, lv, m_end = miks(glos, muzyka, offset, dl)
    info.update(rms_glos=round(lv, 2), rms_muzyka_koniec=round(m_end, 2))
    audio_path = kontrola / f"short_{nr}.f32"
    audio_path.write_bytes(audio)
    mp4 = OUT / f"short_{nr}.mp4"
    tymczasowy = kontrola / f"render-{nr}-{time_ns()}.mp4"
    gpu = Pion(turkus=szybkie)
    print("Kodowanie: h264_amf", flush=True)
    cmd = [
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(audio_path),
        "-c:v", "h264_amf", "-usage", "transcoding", "-quality", "quality", "-rc", "cqp",
        "-qp_i", "18", "-qp_p", "20", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709,format=yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(tymczasowy),
    ]
    akcent = TURKUS if szybkie else ZOLTY
    fazy_napisow = []
    for i, fraza in enumerate(frazy):
        tekst = [w[0] for w in fraza]
        poczatek = 0. if i == 0 else max(0, fraza[0][1] - .025)
        fazy_napisow.append((poczatek, gpu.tekstura(napis_frazy(tekst, akcent))))
    koniec_napisu = dl
    granice = [round(t * FPS) for t in (*cuts, dl)]
    klatki_gpu = 0
    napis_ix = 0
    akcenty_klatki = np.array([round(t * FPS) for t in akcenty])
    odleglosci = np.arange(granice[-1])[:, None] - akcenty_klatki
    impulsy = np.exp(-np.maximum(0, odleglosci) / 2.6) * (odleglosci >= 0)
    sila_akcentu = np.max(impulsy, axis=1)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pr:
        for i, shot in enumerate(ujecia):
            a, b = granice[i:i + 2]
            ruch, frames = przygotuj_ujecie(gpu, shot, b - a, i)
            for j in range(a, b):
                t = j / FPS
                while napis_ix + 1 < len(fazy_napisow) and fazy_napisow[napis_ix + 1][0] <= t:
                    napis_ix += 1
                aktualny = fazy_napisow[napis_ix][1] if t < koniec_napisu else None
                klatka = gpu.klatka(ruch, (j - a) / (b - a - 1), aktualny, frames[j - a] if frames else None, akcent_muzyki=sila_akcentu[j])
                pr.stdin.write(klatka)
                klatki_gpu += 1
            for tekstura in ruch[:3]:
                tekstura.release()
            print(f"{nr} · ujęcie {i + 1}/{len(ujecia)} · {b}/{granice[-1]} klatek", flush=True)
        pr.stdin.close()
        if pr.wait():
            raise subprocess.CalledProcessError(pr.returncode, cmd)
    info.update(klatki_gpu=klatki_gpu, klatki_cpu=0, enkoder="h264_amf")
    (kontrola / f"short_{nr}.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    if mp4.exists():
        mp4.rename(kontrola / f"poprzedni-{nr}-{time_ns()}.mp4")
    tymczasowy.rename(mp4)
    print(f"RENDER PODSUMOWANIE · GPU {klatki_gpu} kl., CPU 0 kl. · h264_amf · {mp4}", flush=True)


if __name__ == "__main__":
    for numer in (int(x) for x in sys.argv[1:] if x.isdigit()):
        render(numer, "--podglad" in sys.argv)

