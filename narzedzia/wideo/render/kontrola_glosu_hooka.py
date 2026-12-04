"""Zmierz luki w czystej ścieżce głosu na odcinku hooka."""
import argparse
import re
import subprocess


def sprawdz(plik, dlugosc, etap):
    if dlugosc <= 0:
        raise ValueError("Długość hooka musi być dodatnia")
    czas = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=duration", "-of", "csv=p=0", str(plik),
    ], encoding="utf-8").strip()
    if float(czas) + 0.00001 < dlugosc:
        raise SystemExit(f"KONTROLA GŁOSU ({etap}): ścieżka krótsza niż hook")
    wynik = subprocess.run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(plik), "-map", "0:a:0",
        "-af", f"atrim=end={dlugosc:.6f},silencedetect=noise=-40dB:d=0.01",
        "-f", "null", "-",
    ], capture_output=True, encoding="utf-8", errors="replace", check=True)
    luki = []
    start = None
    for rodzaj, czas in re.findall(r"silence_(start|end): ([\d.eE+-]+)", wynik.stderr):
        if rodzaj == "start":
            start = max(0, float(czas))
        elif start is not None:
            luki.append((start, min(dlugosc, float(czas))))
            start = None
    if start is not None:
        luki.append((start, dlugosc))
    wejscie = luki[0][1] if luki and luki[0][0] == 0 else 0.0
    a, b = max(luki, key=lambda luka: luka[1] - luka[0], default=(0.0, 0.0))
    liczba = sum(do - od > 1.0 for od, do in luki)
    blad = wejscie > 0.3 or liczba > 0
    print(f"KONTROLA GŁOSU ({etap}): {'BŁĄD' if blad else 'OK'} | −40 dB | hook {dlugosc:.2f} s"
          f" | wejście {wejscie:.3f} s | najdłuższa luka {b-a:.3f} s ({a:.3f}–{b:.3f} s)"
          f" | luk > 1 s: {liczba}", flush=True)
    if blad:
        raise SystemExit("KONTROLA GŁOSU NIE PRZESZŁA: render wstrzymany")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plik")
    parser.add_argument("dlugosc", type=float)
    args = parser.parse_args()
    sprawdz(args.plik, args.dlugosc, "pomiar")
