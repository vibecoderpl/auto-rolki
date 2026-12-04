"""Dołącz standardową planszę kanału do gotowego miksu rozdziału 6."""
import json
import sys
from pathlib import Path
from time import time_ns

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from miks_sciezki import SR, czytaj, ffmpeg, zapisz
from plansza_gpu import P as PLANSZA, PlanszaGPU
from zloz_test import FPS, P, T, klatki, zachowaj


def zloz():
    t = time_ns()
    rozdzial = P / "rozdz-6"
    obraz = rozdzial / "rozdz-6.mp4"
    n = klatki(obraz)
    miks = czytaj(rozdzial / "audio/miks.wav")
    if len(miks) != round(n * SR / FPS):
        raise RuntimeError("Miks rozdziału ma inną długość niż obraz")
    folder = P / "plansze"
    tlo = folder / f"tlo-koniec.{t}.tmp.png"
    plan_path = folder / f"plan-koniec.{t}.tmp.json"
    plansza = folder / f"plansza-koniec.{t}.tmp.mp4"
    piano = folder / f"plansza-koniec.{t}.tmp.wav"
    ffmpeg("-v", "error", "-n", "-ss", f"{(n-1) / FPS:.2f}", "-i", obraz,
           "-map", "0:v:0", "-frames:v", "1", "-update", "1", tlo)

    plan = PLANSZA.plan_koniec()
    # Klatka czerni na końcu daje nominalne 5,20 s z briefu.
    plan["dlugosc"] = 5.20
    if PLANSZA.SR != SR or PLANSZA.FPS != FPS:
        raise RuntimeError("Plansza i rozdział wymagają tej samej częstotliwości klatek i próbek")
    gpu = PlanszaGPU()
    with Image.open(tlo) as im:
        n_plansza = gpu.koniec(plan, im, plansza)
    if n_plansza != 130 or klatki(plansza) != n_plansza:
        raise RuntimeError("Plansza końcowa powinna mieć 130 klatek (5,2 s)")
    nuty = PLANSZA.audio_koniec(plan, plan["dlugosc"])
    zapisz(piano, nuty)
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    lista = rozdzial / f"final.{t}.ffconcat"
    wpisy = [(obraz, n), (plansza, n_plansza)]
    tekst = "".join(f"file '{plik.as_posix()}'\nduration {ile / FPS:.6f}\n" for plik, ile in wpisy)
    lista.write_text("ffconcat version 1.0\n" + tekst, encoding="utf-8", newline="\n")
    sciezka = rozdzial / "audio" / f"miks-z-plansza.{t}.wav"
    zapisz(sciezka, np.concatenate([miks, nuty * 10**(-7 / 20)]))

    wynik = T / "rozdz-6.mp4"
    roboczy = T / f"rozdz-6.{t}.final.tmp.mp4"
    ffmpeg("-v", "error", "-n", "-f", "concat", "-safe", "0", "-i", lista, "-i", sciezka,
           "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
           "-movflags", "+faststart", roboczy)
    if klatki(roboczy) != n + n_plansza:
        raise RuntimeError("Liczba klatek po dołączeniu planszy jest nieprawidłowa")
    ffmpeg("-v", "error", "-xerror", "-i", roboczy, "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-")
    ebur = ffmpeg("-nostats", "-i", roboczy, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-")
    print(ebur.stderr.decode("utf-8", errors="replace").rsplit("Summary:", 1)[-1])
    for plik, nazwa in ((tlo, "tlo-koniec.png"), (plan_path, "plan-koniec.json"),
                        (plansza, "plansza-koniec.mp4"), (piano, "plansza-koniec.wav")):
        docelowy = folder / nazwa
        zachowaj(docelowy, "renderem-konca")
        plik.rename(docelowy)
    zachowaj(wynik, "plansza-koncowa")
    roboczy.rename(wynik)
    print(f"{wynik} | {n + n_plansza} klatek | {(n + n_plansza) / FPS:.2f} s",
          flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    zloz()
