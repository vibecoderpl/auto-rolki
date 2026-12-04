"""Wspólny odczyt film.json dla skryptów Python, Bash i PowerShell."""
import argparse
import json
import os
from pathlib import Path
import shlex
import sys




def wczytaj(argv):
    """Zwraca (ustawienia, pozostałe argumenty). --film ma pierwszeństwo przed FILM_DIR."""
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--film", metavar="FOLDER")
    opcje, pozostale = parser.parse_known_args(argv)
    wybrany = opcje.film if opcje.film is not None else os.environ.get("FILM_DIR")
    if not wybrany:
        sys.exit("Podaj folder filmu: --film <folder> albo zmienna FILM_DIR")
    folder = Path(wybrany).expanduser().resolve()
    plik = folder / "film.json"
    try:
        ustawienia = json.loads(plik.read_text(encoding="utf-8-sig"))
        if not isinstance(ustawienia, dict):
            raise ValueError("oczekiwany obiekt JSON")
        for pole in ("bohater", "bohater_dopelniacz", "bohater_miejscownik",
                     "folder_filmu", "yt_dlp", "codex_exe", "codex_model"):
            if not isinstance(ustawienia.get(pole), str) or not ustawienia[pole].strip():
                raise ValueError(f"{pole}: oczekiwany niepusty tekst")
        for pole in ("slowa_kluczowe", "slowa_kluczowe_pelne"):
            slowa = ustawienia.get(pole, [])
            if not isinstance(slowa, list) or any(not isinstance(s, str) or not s.strip() for s in slowa):
                raise ValueError(f"{pole}: oczekiwana lista niepustych słów")
        if not (ustawienia.get("slowa_kluczowe") or ustawienia.get("slowa_kluczowe_pelne")):
            raise ValueError("filtr transkryptów wymaga przynajmniej jednego słowa")
        port = ustawienia.get("port_timeline")
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("port_timeline: oczekiwana liczba od 1 do 65535")
        for pole in ("folder_filmu", "yt_dlp", "codex_exe"):
            ustawienia[pole] = (folder / Path(ustawienia[pole]).expanduser()).resolve()
    except (OSError, ValueError) as blad:
        raise SystemExit(f"{plik}: {blad}") from None
    return ustawienia, pozostale


def wypisz_dla_bash(argv):
    ustawienia, pozostale = wczytaj(argv)
    for nazwa in ("folder_filmu", "bohater_dopelniacz", "bohater_miejscownik", "codex_exe", "codex_model"):
        wartosc = ustawienia[nazwa]
        print(f"{nazwa}={shlex.quote(wartosc.as_posix() if isinstance(wartosc, Path) else wartosc)}")
    print("swiadkowie=" + shlex.quote(ustawienia.get("swiadkowie", "rodzina, współpracownicy")))
    dopelniacz = ustawienia.get("bohater_dopelniacz_krotki", ustawienia["bohater_dopelniacz"])
    print("bohater_dopelniacz_krotki=" + shlex.quote(dopelniacz))
    # Opcjonalne pola (27.11, film o temacie zamiast o osobie; domyślne = dawne zachowanie).
    print("temat_filmu=" + shlex.quote(ustawienia.get("temat_filmu", "o " + ustawienia["bohater_miejscownik"])))
    print("dlugosc_filmu=" + shlex.quote(ustawienia.get("dlugosc_filmu", "40–60 min")))
    print("gemini_research_model=" + shlex.quote(ustawienia.get("gemini_research_model", "")))
    print("liczba_okresow=" + shlex.quote(str(ustawienia.get("liczba_okresow", 8))))
    print("opis_okresu=" + shlex.quote(ustawienia.get("opis_okresu", "życia " + ustawienia["bohater_dopelniacz"])))
    print("glos_momentow=" + shlex.quote(ustawienia.get("glos_momentow", "samego " + dopelniacz)))
    print("film_args=(" + " ".join(shlex.quote(arg) for arg in pozostale) + ")")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    wypisz_dla_bash(sys.argv[1:])
