"""Wyrenderuj plansze testu oraz zmontuj MP4 z wymiennymi ścieżkami dźwięku."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from time import time_ns

import numpy as np
from PIL import Image

SIL = Path(__file__).resolve().parent
sys.path.insert(0, str(SIL))

from miks_sciezki import SR, czytaj, dopasuj, ffmpeg, glosnosc, muzyka_pod_glosem, normalizuj, zapisz
from kontrola_glosu_hooka import sprawdz
from ustawienia import F, NARZEDZIA

P = F / "06-produkcja"
T = P / "test"
PL = P / "plansze"
FPS = 25


def zachowaj(plik, powod="test"):
    if plik.exists():
        kopia = plik.with_name(plik.name + f".przed-{powod}")
        if kopia.exists():
            kopia = plik.with_name(plik.name + f".przed-{powod}-{time_ns()}")
        plik.rename(kopia)


def plansze():
    sys.argv = ["film.py", "1"]
    import film
    from plansza_gpu import PlanszaGPU, srodek, start
    from ujecia_testu import PODCAST

    film.kontrola_tempa()
    PL.mkdir(exist_ok=True)
    karta = PlanszaGPU()

    def zaplanuj(nazwa, tlo, plan, audio, renderuj):
        mp4, wav = (PL / f"plansza-{nazwa}.{ext}" for ext in ("mp4", "wav"))
        meta, podglad = (PL / f"{typ}-{nazwa}.{ext}" for typ, ext in (("plan", "json"), ("tlo", "png")))
        klucz = hashlib.sha256(tlo.tobytes() + np.ascontiguousarray(audio).tobytes() +
                               json.dumps(plan, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
        if mp4.is_file() and wav.is_file() and meta.is_file():
            if json.loads(meta.read_text(encoding="utf-8")).get("sha256") == klucz:
                return
        tmp = mp4.with_name(f"{mp4.stem}.{time_ns()}.tmp.mp4")
        n = renderuj(tmp)
        zapas = dopasuj(audio, n * SR // FPS)
        for p in (mp4, wav, meta, podglad):
            zachowaj(p, "nowym-tlem")
        zapisz(wav, zapas)
        tlo.save(podglad)
        tmp.rename(mp4)
        meta.write_text(json.dumps(dict(plan, sha256=klucz), ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
        print(f"RENDER PODSUMOWANIE | plansza {nazwa} | GPU={n} CPU=0 | {karta.ctx.nazwa}", flush=True)

    tlo = Image.fromarray(film.klatka(0))
    plan = json.loads((NARZEDZIA / "plansza/final/plan-po-hooku.json").read_text(encoding="utf-8"))
    zaplanuj("po-hooku", tlo, plan, start.audio(plan, plan["dlugosc"]) * 0.32,
             lambda tmp: karta.start(plan, tlo, tmp))

    if film.zrodlo_klipu("009").is_file():
        tlo = Image.open(film._lista_klatek_cytatu("009")[-1]).convert("RGB")
        z = film.kredyt_img(PODCAST)
        z = Image.fromarray(np.clip(z, 0, 255).astype(np.uint8), "RGBA")
        tlo.paste(z, (96, 1026 - z.height), z)
    else:
        tlo = Image.fromarray(film.klatka(round(film.KONIEC * FPS) - 1))
    x = film.przytnij(film.wav(P / "rozdz-1/glos/010.wav"))
    x *= 10 ** ((-24.5 - glosnosc(x[np.abs(x) > .01])) / 20)
    slowa = film.SLOWA["010"]
    komentarz = next(a for w, a, _ in slowa if film.norm(w) == "komentarzu")
    plan = srodek.plan_srodek(len(x) / SR, komentarz, len(x) / SR, "pauza")
    plan["pole_tekst"] = srodek.PLAC = "o czym następny film? (8 słów)"
    n = round(plan["dlugosc"] * FPS)
    audio = np.zeros((n * SR // FPS, 2), np.float32)
    poczatek = round(plan["glos"] * SR)
    audio[poczatek:poczatek + len(x)] = x[:, None]
    zaplanuj("komentarz", tlo, plan, audio, lambda tmp: karta.srodek(plan, tlo, srodek.obwiednia(audio, n), tmp))


def klatki(plik):
    r = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                 "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(plik)])
    return int(r.strip())


def wybierz_muzyke():
    katalog = P / "muzyka/pliki-studio"
    return (katalog / "Heaven and Hell - Jeremy Blake.mp3",
            katalog / "Away - Patrick Patrikios.mp3")


def sprawdz_podklad(glos, muzyka, granica):
    """Poziom podkładu tylko w 50-ms blokach, w których faktycznie słychać głos."""
    for nr, (a, b) in enumerate(((0, granica), (granica, len(glos))), 1):
        for st in range(a, b, 10 * SR):
            bloki = (min(st + 10 * SR, b) - st) // (SR // 20)
            kon = st + bloki * (SR // 20)
            if not bloki:
                continue
            g = glos[st:kon].reshape(bloki, SR // 20, 2)
            m = muzyka[st:kon].reshape(g.shape)
            czynne = np.mean(g ** 2, axis=(1, 2)) > 10 ** (-38 / 10)
            if czynne.sum() >= 12:
                roznica = glosnosc(m[czynne]) - glosnosc(g[czynne])
                print(f"KONTROLA MUZYKI {nr} | {st / SR:.1f}–{kon / SR:.1f} s | {roznica:+.1f} dB")


def skrot_obrazu(plik):
    return ffmpeg("-v", "error", "-i", plik, "-map", "0:v:0", "-c:v", "copy",
                  "-f", "hash", "-hash", "sha256", "-").stdout.decode("ascii").strip()


def zloz():
    hook, r1 = (P / f"rozdz-{r}" for r in ("Hook", "1"))
    obraz = [hook / "rozdz-Hook.mp4", PL / "plansza-po-hooku.mp4",
             r1 / "rozdz-1.mp4", PL / "plansza-komentarz.mp4"]
    sciezki = [hook / "audio/glos-i-klipy.wav", PL / "plansza-po-hooku.wav",
               r1 / "audio/glos-i-klipy.wav", PL / "plansza-komentarz.wav"]
    liczby = list(map(klatki, obraz))
    segmenty = [dopasuj(czytaj(a), n * SR // FPS) for a, n in zip(sciezki, liczby)]
    tekst = "".join(f"file '{x.as_posix()}'\nduration {n / FPS:.6f}\n" for x, n in zip(obraz, liczby))
    lista = T / "obraz.ffconcat"
    glos = T / "glos-i-efekty.wav"
    muzyka = T / "muzyka.wav"
    przed = T / "miks-surowy.wav"
    miks = T / "miks.wav"
    wynik = T / "hook-rozdz-1.mp4"
    obraz_bez_audio = T / "obraz-bez-dzwieku.mp4"
    tymczasowy = T / "hook-rozdz-1.tmp.mp4"
    podklady = wybierz_muzyke()
    dzwiek = np.concatenate(segmenty)
    dlugosc_hooka = liczby[0] / FPS
    glos_tmp = T / f"glos-i-efekty.{time_ns()}.tmp.wav"
    zapisz(glos_tmp, dzwiek)
    sprawdz(glos_tmp, dlugosc_hooka, "przed sklejeniem")
    zachowaj(glos, "hook2")
    glos_tmp.rename(glos)
    for p in (lista, muzyka, przed, miks, obraz_bez_audio, tymczasowy):
        zachowaj(p, "hook2")
    lista.write_text(tekst, encoding="utf-8", newline="\n")
    ffmpeg("-v", "error", "-n", "-f", "concat", "-safe", 0, "-i", lista,
           "-map", "0:v:0", "-c:v", "copy", obraz_bez_audio)
    podklad = np.zeros_like(dzwiek)
    granica = sum(liczby[:2]) * SR // FPS
    for a, b, utwor in zip((0, granica), (granica, len(dzwiek)), podklady):
        print(f"MUZYKA {a/SR:.2f}–{b/SR:.2f} s: {utwor.name}", flush=True)
        podklad[a:b] = muzyka_pod_glosem(czytaj(utwor), dzwiek[a:b],
                                        wejscie=0.02 if a == 0 else 1.0) * 10 ** (1.2 / 20)
    sprawdz_podklad(dzwiek, podklad, granica)
    zapisz(muzyka, podklad)
    zapisz(przed, dzwiek + podklad)
    normalizuj(przed, miks)
    ffmpeg("-v", "warning", "-n", "-i", obraz_bez_audio, "-i", miks,
           "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
           "-movflags", "+faststart", tymczasowy)
    if klatki(tymczasowy) != sum(liczby):
        raise RuntimeError(f"Niezgodna liczba klatek {klatki(tymczasowy)} zamiast {sum(liczby)}")
    skrot = skrot_obrazu(obraz_bez_audio)
    if skrot_obrazu(tymczasowy) != skrot:
        raise RuntimeError("Strumień obrazu zmienił się przy dodaniu dźwięku")
    print("Obraz przed i po dodaniu muzyki:", skrot, flush=True)
    sprawdz(glos, dlugosc_hooka, "po renderze")
    zachowaj(wynik, "hook2")
    tymczasowy.rename(wynik)
    print("Segmenty (klatki):", liczby, "| wynik:", wynik)
    analiza = ffmpeg("-nostats", "-i", wynik, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-")
    print(analiza.stderr.decode("utf-8", errors="replace").rsplit("Summary:", 1)[-1])


if __name__ == "__main__":
    if "--tylko-plansze" in sys.argv:
        plansze()
    else:
        zloz()
