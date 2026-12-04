"""Sklej obraz z gotowych odcinków GPU i przygotuj pełny miks filmu."""
import json
import subprocess
import sys
from pathlib import Path
from time import time_ns

import numpy as np
from PIL import Image

SIL = Path(__file__).resolve().parent
sys.path.insert(0, str(SIL))
from kontrola_glosu_hooka import sprawdz
from miks_sciezki import SR, czytaj, ffmpeg, muzyka_pod_glosem, normalizuj, zapisz
from plansza_gpu import PlanszaGPU
from zloz_test import FPS, P, PL, T, klatki, sprawdz_podklad, zachowaj

WY = P / "film"
MARK = time_ns()
NA_KLATKE = SR // FPS
PRZEJSCIE = int(.64 * SR)
UTWORY = (
    ("Heaven and Hell - Jeremy Blake.mp3", 0),
    ("Away - Patrick Patrikios.mp3", 0),
    ("Thin Places - Jesse Gallagher.mp3", 32),
    ("Elegy - Asher Fulero.mp3", 8),
    ("Forest of Fear - Aakash Gandhi.mp3", 5),
    ("A Rising Wave - Jeremy Blake.mp3", 4),
    ("Liquid Time - Aakash Gandhi.mp3", 5),
)


def plansza_koncowa(obraz):
    ostatnia = WY / f"tlo-koniec-{MARK}.png"
    ffmpeg("-v", "error", "-n", "-ss", f"{(klatki(obraz) - 1) / FPS:.2f}", "-i", obraz,
           "-map", "0:v:0", "-frames:v", "1", "-update", "1", ostatnia)
    plan = json.loads((PL / "plan-koniec.json").read_text(encoding="utf-8"))
    wynik = WY / "plansza-koniec.mp4"
    roboczy = WY / f"plansza-koniec-{MARK}.mp4"
    gpu = PlanszaGPU()
    with Image.open(ostatnia) as im:
        n = gpu.koniec(plan, im, roboczy)
    if klatki(roboczy) != n or n * NA_KLATKE != len(czytaj(PL / "plansza-koniec.wav")):
        raise RuntimeError("Niezgodna długość planszy końcowej")
    print(f"RENDER PODSUMOWANIE | plansza końcowa | GPU={n} CPU=0 | {gpu.ctx.nazwa}", flush=True)
    zachowaj(wynik, "calosc")
    roboczy.rename(wynik)
    return wynik


def podklady(glos, granice, piano):
    # Wygeneruj uchwyty muzyczne po obu stronach cięć, by podkład mógł
    # przejść na kolejny utwór bez przesuwania głosu lub obrazu.
    muzyka = np.zeros_like(glos)
    szer = PRZEJSCIE
    rampa = np.linspace(0., np.pi / 2, 2 * szer, dtype=np.float32)[:, None]
    gain = 10 ** (1.2 / 20)
    for i, (plik, cue) in enumerate(UTWORY):
        a, b = granice[i:i + 2]
        przed = (szer if i else 0)
        po = (szer if i < len(UTWORY) - 1 else 0)
        offset = round(cue * SR) - przed
        utwor = czytaj(P / "muzyka/pliki-studio" / plik)
        if offset >= 0:
            utwor = utwor[offset:]
        else:
            # Away zaczyna się w 0:00. Uchwyt pochodzi z początku tego samego utworu.
            utwor = np.concatenate([utwor[: -offset][::-1], utwor])
        # Sekunda zapasu przenosi wbudowaną rampę wyjścia za obszar miksu.
        g = glos[a - przed:b + po]
        przedluz = np.pad(g, ((0, SR if po else 0), (0, 0)))
        m = muzyka_pod_glosem(utwor, przedluz, wejscie=.02 if i == 0 else 0)[:len(g)]
        m *= gain
        if przed:
            m[:2 * szer] *= np.sin(rampa)
        if po:
            m[-2 * szer:] *= np.cos(rampa)
        muzyka[a - przed:b + po] += m
    muzyka[granice[-1]:] = piano * 10 ** (-7 / 20)
    return muzyka


def zloz():
    WY.mkdir(exist_ok=True)
    rozdzialy = [P / f"rozdz-{r}" / f"rozdz-{r}-calosc.mp4" for r in range(2, 7)]
    koniec = plansza_koncowa(rozdzialy[-1])
    zatwierdzone = T / "obraz-bez-dzwieku.mp4"
    obraz = [zatwierdzone, *rozdzialy, koniec]
    liczby = [klatki(p) for p in obraz]
    if liczby[0] != 6328:
        raise RuntimeError("Oczekiwano zatwierdzonego obrazu hooka i rozdziału 1")
    czesci_wav = [T / "glos-i-efekty.wav", *[
        P / f"rozdz-{r}/audio/glos-i-klipy.wav" for r in range(2, 7)
    ]]
    glos = np.zeros((sum(liczby) * NA_KLATKE, 2), dtype=np.float32)
    poczatek = 0
    for p, n in zip(czesci_wav, liczby[:-1], strict=True):
        g = czytaj(p)
        if len(g) != n * NA_KLATKE:
            raise RuntimeError(f"Długość {p} różni się od obrazu")
        glos[poczatek:poczatek + len(g)] = g
        poczatek += len(g)
    del g
    n_hook = klatki(P / "rozdz-Hook/rozdz-Hook.mp4")
    start_r1 = n_hook + klatki(PL / "plansza-po-hooku.mp4")
    granice = np.cumsum([0, start_r1, liczby[0] - start_r1, *liczby[1:-1]]) * NA_KLATKE
    muzyka = podklady(glos, granice, czytaj(PL / "plansza-koniec.wav"))

    def zapisz_sciezke(nazwa, audio):
        cel = WY / nazwa
        zachowaj(cel, "calosc")
        zapisz(cel, audio)
        return cel

    for a, b in zip(granice, granice[1:]):
        sprawdz_podklad(glos[a:b], muzyka[a:b], b - a)
    glos_path = zapisz_sciezke("glos-i-efekty.wav", glos)
    sprawdz(glos_path, n_hook / FPS, "pełny film")
    zapisz_sciezke("muzyka.wav", muzyka)
    glos += muzyka
    surowy = zapisz_sciezke(f"miks-surowy-{MARK}.wav", glos)
    del glos, muzyka
    miks = WY / f"miks-{MARK}.wav"
    normalizuj(surowy, miks)
    lista = WY / f"obraz-{MARK}.ffconcat"
    tekst = "".join(f"file '{p.as_posix()}'\nduration {n / FPS:.6f}\n"
                    for p, n in zip(obraz, liczby, strict=True))
    lista.write_text("ffconcat version 1.0\n" + tekst, encoding="utf-8", newline="\n")
    roboczy = WY / f"film-{MARK}.mp4"
    ffmpeg("-v", "error", "-n", "-f", "concat", "-safe", "0", "-i", lista, "-i", miks,
           "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
           "-b:a", "256k", "-movflags", "+faststart", roboczy)
    if klatki(roboczy) != sum(liczby):
        raise RuntimeError("Liczba klatek obrazu po sklejeniu jest nieprawidłowa")
    odczyt = ffmpeg("-v", "error", "-xerror", "-i", roboczy, "-map", "0:v:0", "-map", "0:a:0",
                    "-stats", "-f", "null", "-")
    print(odczyt.stderr.decode(errors="replace").strip().splitlines()[-1])
    pomiar = ffmpeg("-nostats", "-i", roboczy, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-")
    print(pomiar.stderr.decode(errors="replace").rsplit("Summary:", 1)[-1])
    scenariusz = json.loads((P.parent / "04-scenariusz/sceny.json").read_text(encoding="utf-8"))
    tytuly = [r[1] for r in scenariusz["plan"]]
    wpisy = []
    for t, tytul in zip(granice[:-1] // SR, tytuly, strict=True):
        wpisy.append(f"{t // 60}:{t % 60:02d} {tytul}")
    rozdzialy_txt = WY / "rozdzialy.txt"
    zachowaj(rozdzialy_txt, "calosc")
    rozdzialy_txt.write_text("\n".join(wpisy) + "\n", encoding="utf-8", newline="\n")
    wynik = WY / "film.mp4"
    zachowaj(wynik, "calosc")
    roboczy.rename(wynik)
    print(f"SKLEJENIE | {sum(liczby)} klatek 1080p25 | {sum(liczby)/FPS:.2f} s | pełny odczyt OK")
    print("Klatki segmentów:", liczby)


if __name__ == "__main__":
    try:
        zloz()
    except subprocess.CalledProcessError as blad:
        print(blad.stderr.decode("utf-8", errors="replace"), file=sys.stderr)
        raise
