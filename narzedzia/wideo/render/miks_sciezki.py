"""Miks testu oraz wymiana muzyki przez remuks bez ponownego renderu obrazu."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

SR = 48000


def ffmpeg(*args, dane=None):
    return subprocess.run(["ffmpeg", "-hide_banner", *map(str, args)], input=dane, capture_output=True, check=True)


def czytaj(plik):
    wynik = ffmpeg("-v", "error", "-i", plik, "-ac", 2, "-ar", SR, "-f", "f32le", "-")
    return np.frombuffer(wynik.stdout, np.float32).reshape(-1, 2)


def zapisz(plik, audio):
    ffmpeg("-v", "error", "-n", "-f", "f32le", "-ar", SR, "-ac", 2,
           "-i", "-", "-c:a", "pcm_f32le", plik, dane=np.asarray(audio, np.float32).tobytes())


def dopasuj(audio, n):
    return np.pad(audio[:n], ((0, max(0, n - len(audio))), (0, 0)))


def glosnosc(audio):
    return 10 * np.log10(np.mean(np.square(audio, dtype=np.float64)) + 1e-12)


def muzyka_pod_glosem(utwor, glos):
    if len(utwor) < SR:
        raise ValueError("Utwór musi mieć co najmniej sekundę")
    n = len(glos)
    if len(utwor) < n and len(utwor) >= 10 * SR:
        pelne = len(utwor) // SR
        sekundy = utwor[:pelne * SR].reshape(pelne, SR, 2)
        moc = np.square(sekundy).mean(axis=(1, 2))
        aktywne = np.flatnonzero(moc > max(np.median(moc) * 0.10, 1e-7))
        if len(aktywne):
            koniec = (int(aktywne[-1]) + 2) * SR
            utwor = utwor[:koniec]
    xfade = min(SR * 2, len(utwor) // 4)
    muzyka = np.zeros_like(glos)
    f = np.linspace(0.0, 1.0, xfade, dtype=np.float32)[:, None]
    krok = len(utwor) - xfade
    for a in range(0, n, krok):
        b = min(n - a, len(utwor))
        frag = utwor[:b].copy()
        if a:
            k = min(xfade, b)
            muzyka[a:a + k] *= 1 - f[:k]
            frag[:k] *= f[:k]
        muzyka[a:a + b] += frag
    blok = SR // 20
    ilosc = (n + blok - 1) // blok
    energia = lambda x: np.square(dopasuj(x, ilosc * blok)).reshape(ilosc, blok, 2).mean(axis=(1, 2))
    podklad = uniform_filter1d(energia(muzyka), size=60)
    glos_energia = energia(glos)
    aktywny = glos_energia > 10 ** (-38 / 10)
    ref = float(np.median(glos_energia[aktywny])) if aktywny.any() else 10 ** (-22 / 10)
    # Wygładź głośność zdania i zachowaj zapas na ciszę, pogłos i oddechy.
    glos_okno = uniform_filter1d(glos_energia, size=40)
    cel = np.clip(glos_okno, ref * 0.25, ref * 1.6) * 10 ** (-19 / 10)
    wzm = np.sqrt(cel / np.maximum(podklad, 1e-6))
    wzm = np.clip(wzm, 0, np.median(wzm) * 4)
    muzyka *= np.interp(np.arange(n), np.arange(ilosc) * blok + blok / 2, wzm)[:, None]
    rampa = min(n // 2, SR)
    if rampa:
        fade = np.linspace(0, 1, rampa)[:, None]
        muzyka[:rampa] *= fade
        muzyka[-rampa:] *= fade[::-1]
    for a in range(0, n, 10 * SR):
        b = min(n, a + 10 * SR)
        print(f"muzyka {a/SR:.0f}–{b/SR:.0f} s: {glosnosc(muzyka[a:b]) - glosnosc(glos[a:b]):+.1f} dB względem głosu")
    return muzyka


# Poziomy muzyki względem miksu bazowego (muzyka_pod_glosem), ustalone przez właściciela 28.11 po filmie o GTA 6
# (trzy razy ściszał): hook -5 dB, reszta filmu -2 dB, powrót w 1 s. Zmiana bez edycji kodu, od najsilniejszej:
# flagi (--hook-db, --reszta-db, --przejscie-s), zmienne MUZYKA_HOOK_DB / MUZYKA_RESZTA_DB / MUZYKA_PRZEJSCIE_S,
# pole "miks" w film.json ({"hook_db": -5, "reszta_db": -2, "przejscie_s": 1}), na końcu domyślne poniżej.
POZIOMY_MUZYKI = {"hook_db": -5.0, "reszta_db": -2.0, "przejscie_s": 1.0}


def poziomy_muzyki(film_json=None, **jawne):
    """Zwraca {"hook_db", "reszta_db", "przejscie_s"}; film_json = słownik z film.json (opcjonalnie), jawne = flagi (None = pomiń)."""
    import os
    wyn = dict(POZIOMY_MUZYKI)
    wyn.update({k: float(v) for k, v in ((film_json or {}).get("miks") or {}).items() if k in wyn})
    for k, env in (("hook_db", "MUZYKA_HOOK_DB"), ("reszta_db", "MUZYKA_RESZTA_DB"), ("przejscie_s", "MUZYKA_PRZEJSCIE_S")):
        if os.environ.get(env):
            wyn[k] = float(os.environ[env])
    wyn.update({k: float(v) for k, v in jawne.items() if v is not None and k in wyn})
    if wyn["przejscie_s"] < 0:
        raise ValueError("przejscie_s nie może być ujemne")
    return wyn


def krzywa_muzyki(n, koniec_hooka, hook_db=None, reszta_db=None, przejscie_s=None):
    """Wzmocnienie muzyki (liniowe, n próbek): hook_db do `koniec_hooka` (próbki), potem liniowy powrót do reszta_db w przejscie_s.
    koniec_hooka None albo 0 = bez hooka, cały film reszta_db."""
    p = poziomy_muzyki(hook_db=hook_db, reszta_db=reszta_db, przejscie_s=przejscie_s)
    reszta, hook = 10 ** (p["reszta_db"] / 20), 10 ** (p["hook_db"] / 20)
    g = np.full(n, reszta, dtype=np.float32)
    k = max(0, min(int(koniec_hooka or 0), n))
    g[:k] = hook
    r = min(int(round(p["przejscie_s"] * SR)), n - k)
    if k and r > 0:
        g[k:k + r] = np.linspace(hook, reszta, r)
    return g


def normalizuj(we, wy):
    filtr = "loudnorm=I=-14:TP=-1.5:LRA=11"
    analiza = ffmpeg("-i", we, "-af", filtr + ":print_format=json", "-f", "null", "-")
    stat = json.loads(re.findall(rb"\{[^{}]+\}", analiza.stderr)[-1])
    for nazwa, klucz in [("measured_I", "input_i"), ("measured_TP", "input_tp"),
                         ("measured_LRA", "input_lra"), ("measured_thresh", "input_thresh"),
                         ("offset", "target_offset")]:
        filtr += f":{nazwa}={stat[klucz]}"
    ffmpeg("-v", "error", "-n", "-i", we, "-af", filtr + ":linear=true",
           "-ar", SR, "-c:a", "pcm_f32le", wy)


def main():
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("obraz")
    ap.add_argument("glos")
    ap.add_argument("muzyka")
    ap.add_argument("wynik", type=Path)
    ap.add_argument("--koniec-hooka", type=float, help="sekunda końca hooka; bez niej cały film dostaje poziom reszty")
    ap.add_argument("--hook-db", type=float)
    ap.add_argument("--reszta-db", type=float)
    ap.add_argument("--przejscie-s", type=float)
    a = ap.parse_args()
    glos = czytaj(a.glos)
    muzyka = muzyka_pod_glosem(czytaj(a.muzyka), glos)
    koniec = round(a.koniec_hooka * SR) if a.koniec_hooka else 0
    muzyka *= krzywa_muzyki(len(muzyka), koniec, a.hook_db, a.reszta_db, a.przejscie_s)[:, None]
    wy = a.wynik
    podklad = wy.with_name(wy.stem + "-muzyka.wav")
    surowy = wy.with_name(wy.stem + "-miks-surowy.wav")
    miks = wy.with_name(wy.stem + "-miks.wav")
    zapisz(podklad, muzyka)
    zapisz(surowy, glos + muzyka)
    normalizuj(surowy, miks)
    ffmpeg("-v", "error", "-n", "-i", a.obraz, "-i", miks, "-map", "0:v",
           "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", wy)


if __name__ == "__main__":
    main()
