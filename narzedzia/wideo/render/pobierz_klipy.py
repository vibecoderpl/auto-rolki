"""Pobierz wyłącznie zatwierdzone wycinki; kod 2 oznacza blokadę YouTube."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--film", type=Path, default=Path.cwd())
    parser.add_argument("--rozdzial", action="append", help="Domyślnie Hook i 1")
    parser.add_argument("sceny", nargs="*")
    args = parser.parse_args()
    film = args.film.resolve()
    ustawienia = json.loads((film / "film.json").read_text(encoding="utf-8"))
    sceny = json.loads((film / "04-scenariusz/sceny.json").read_text(encoding="utf-8"))["sceny"]
    folder = film / "05-timeline/klipy"
    folder.mkdir(parents=True, exist_ok=True)
    rozdzialy = set(args.rozdzial or ("Hook", "1"))
    wybor = set(args.sceny)
    kolejka = [s for s in sceny if s.get("wideo") and s.get("czas") and
               (s["nr"] in wybor if wybor else s["rozdzial"] in rozdzialy)]
    if wybor and {s["nr"] for s in kolejka} != wybor:
        parser.error("Wybrano scenę bez zatwierdzonego klipu")
    blad = 0
    for scena in kolejka:
        nr = scena["nr"]
        wynik = folder / f"{nr}.mp4"
        if wynik.exists():
            continue
        url = urlsplit(scena["wideo"])
        od = float(parse_qs(url.query).get("t", ["0"])[0].removesuffix("s"))
        do = od + scena["czas"]
        polecenie = [
            str((film / ustawienia["yt_dlp"]).resolve()), "--ignore-config", "--no-playlist",
            "--no-overwrites", "--socket-timeout", "18", "--retries", "0", "--fragment-retries", "0",
            "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]",
            "--download-sections", f"*{od:g}-{do:g}", "--merge-output-format", "mp4",
            "-o", str(wynik), scena["wideo"],
        ]
        print(f"{nr}: {od:g}–{do:g} s", flush=True)
        pobranie = subprocess.run(polecenie, capture_output=True, encoding="utf-8", errors="replace")
        log = pobranie.stdout + pobranie.stderr
        print(log, end="", flush=True)
        if re.search(r"confirm you.re not a bot|\b429\b", log, re.I):
            return 2
        if pobranie.returncode or not wynik.exists():
            blad = 1
    return blad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
