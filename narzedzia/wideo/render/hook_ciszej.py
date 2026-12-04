"""Ścisza muzykę w hooku i w reszcie filmu i podmienia dźwięk w gotowym filmie (obraz bez zmian). Wzór po filmie o GTA 6 (28.11).
Domyślnie hook -5 dB, reszta -2 dB względem poprzedniego miksu, powrót w 1 s (miks_sciezki.POZIOMY_MUZYKI; zmiana flagą,
zmienną MUZYKA_*_DB albo polem "miks" w film.json, bez edycji kodu).
python -I hook_ciszej.py --film <folder filmu> [--hook-db -5] [--reszta-db -2] [--przejscie-s 1] [--plik gta6-film.mp4] [--hook rozdz-Hook/rozdz-Hook.mp4]
Czyta 06-produkcja/film/{glos-i-efekty,muzyka}.wav i plik filmu; stary film zostaje jako <plik>.przed-hook-ciszej."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from time import time_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from miks_sciezki import SR, czytaj, ffmpeg, krzywa_muzyki, normalizuj, poziomy_muzyki, zapisz


def sekundy(plik):
    r = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=duration", "-of", "csv=p=0", str(plik)])
    return float(r.strip())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--film", type=Path, required=True)
    ap.add_argument("--hook-db", type=float)
    ap.add_argument("--reszta-db", type=float)
    ap.add_argument("--przejscie-s", type=float)
    ap.add_argument("--plik", help="nazwa pliku filmu w 06-produkcja/film (domyślnie jedyny *-film.mp4 albo film.mp4)")
    ap.add_argument("--hook", default="rozdz-Hook/rozdz-Hook.mp4", help="plik hooka względem 06-produkcja")
    a = ap.parse_args()
    ust = a.film / "film.json"
    fj = json.loads(ust.read_text(encoding="utf-8-sig")) if ust.is_file() else {}
    P = a.film / "06-produkcja"
    WY = P / "film"
    if a.plik:
        film = WY / a.plik
    else:
        kand = sorted(WY.glob("*-film.mp4")) or [WY / "film.mp4"]
        if len(kand) != 1:
            raise SystemExit(f"Wskaż --plik, kandydaci: {[k.name for k in kand]}")
        film = kand[0]
    poz = poziomy_muzyki(fj, hook_db=a.hook_db, reszta_db=a.reszta_db, przejscie_s=a.przejscie_s)
    M = time_ns()
    glos, muzyka = czytaj(WY / "glos-i-efekty.wav"), czytaj(WY / "muzyka.wav")
    koniec = round(sekundy(P / a.hook) * SR)
    g = krzywa_muzyki(len(muzyka), koniec, poz["hook_db"], poz["reszta_db"], poz["przejscie_s"])
    n = min(len(glos), len(muzyka))
    surowy, miks = WY / f"miks-surowy-hook-{M}.wav", WY / f"miks-hook-{M}.wav"
    zapisz(surowy, glos[:n] + muzyka[:n] * g[:n, None])
    normalizuj(surowy, miks)
    roboczy = WY / f"{film.stem}-hook-{M}.mp4"
    ffmpeg("-v", "error", "-n", "-i", film, "-i", miks, "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", roboczy)
    kopia = film.with_name(film.name + ".przed-hook-ciszej")
    if kopia.exists():
        kopia = film.with_name(film.name + f".przed-hook-ciszej-{M}")
    film.rename(kopia)
    roboczy.rename(film)
    print(f"MUZYKA hook {poz['hook_db']:+.1f} dB, reszta {poz['reszta_db']:+.1f} dB, przejście {poz['przejscie_s']:g} s, do {koniec / SR:.2f} s, plik {film}")


if __name__ == "__main__":
    main()
