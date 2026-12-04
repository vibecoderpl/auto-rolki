"""Dodaj podkład i znormalizuj miks rozdziału wyrenderowanego przez odcinki.py."""
import argparse
import sys
from pathlib import Path
from time import time_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from miks_sciezki import SR, czytaj, ffmpeg, muzyka_pod_glosem, normalizuj, zapisz
from zloz_test import FPS, P, T, klatki, skrot_obrazu, sprawdz_podklad, zachowaj


def zloz(rozdzial, utwor, muzyka_od=0.0):
    nazwa = f"rozdz-{rozdzial}"
    folder = P / nazwa
    obraz = folder / f"{nazwa}.mp4"
    glos_path = folder / "audio/glos-i-klipy.wav"
    glos = czytaj(glos_path)
    n = klatki(obraz)
    if len(glos) != n * SR // FPS:
        raise RuntimeError("Długość suchej ścieżki różni się od długości obrazu")
    print(f"MUZYKA | {n / FPS:.2f} s | {utwor.name} | od {muzyka_od:.2f} s", flush=True)
    podklad_zrodlowy = czytaj(utwor)[round(muzyka_od * SR):]
    muzyka = muzyka_pod_glosem(podklad_zrodlowy, glos, wejscie=.48) * 10 ** (1.2 / 20)
    sprawdz_podklad(glos, muzyka, len(glos))
    podklad, surowy, miks = (folder / "audio" / f"{s}.wav" for s in ("muzyka", "miks-surowy", "miks"))
    for plik in (podklad, surowy, miks):
        zachowaj(plik, "miksem-rozdzialu")
    zapisz(podklad, muzyka)
    zapisz(surowy, glos + muzyka)
    normalizuj(surowy, miks)

    wynik = T / f"{nazwa}.mp4"
    roboczy = T / f"{nazwa}.{time_ns()}.tmp.mp4"
    ffmpeg("-v", "error", "-n", "-i", obraz, "-i", miks, "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", roboczy)
    if klatki(roboczy) != n or skrot_obrazu(roboczy) != skrot_obrazu(obraz):
        raise RuntimeError("Strumień obrazu zmienił się podczas dodawania muzyki")
    ffmpeg("-v", "error", "-xerror", "-i", roboczy, "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-")
    analiza = ffmpeg("-nostats", "-i", roboczy, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-")
    print(analiza.stderr.decode("utf-8", errors="replace").rsplit("Summary:", 1)[-1], flush=True)
    cisza = ffmpeg("-nostats", "-i", glos_path, "-af", "silencedetect=n=-40dB:d=1.5", "-f", "null", "-")
    for linia in cisza.stderr.decode("utf-8", errors="replace").splitlines():
        if "silence_" in linia:
            print(linia)
    zachowaj(wynik, "miksem-rozdzialu")
    roboczy.rename(wynik)
    print(f"{wynik} | {n} klatek | {n / FPS:.2f} s", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rozdzial")
    parser.add_argument("utwor", type=Path)
    parser.add_argument("--muzyka-od", type=float, default=0.0, help="Początek fragmentu utworu w sekundach")
    opcje = parser.parse_args()
    if not 0 <= opcje.muzyka_od < float("inf"):
        parser.error("--muzyka-od musi być skończoną, nieujemną liczbą sekund")
    zloz(opcje.rozdzial, opcje.utwor, opcje.muzyka_od)
