"""Znaczniki słów lektorki i gospodarza (faster-whisper) -> glos/slowa.json.
Czasy liczone od początku PRZYCIĘTEGO nagrania (tak samo przycina film.py), więc ujęcie może wejść na słowo.
python -I stt.py <rozdzial> [rozdzial ...] [--scena 016] [--film <folder>]
"""
import argparse
import json
import shutil
import sys
import wave
from pathlib import Path
from time import time_ns

import numpy as np
from scipy import ndimage

LOKALNY_FILM = Path(__file__).resolve().parents[2]
F = LOKALNY_FILM if (LOKALNY_FILM / "film.json").is_file() else Path.cwd()
SR = 16000


def wczytaj(p):
    with wave.open(str(p)) as f:
        sr, n, kanaly = f.getframerate(), f.getnframes(), f.getnchannels()
        if f.getsampwidth() != 2:
            raise ValueError(f"Oczekiwano 16-bitowego PCM: {p}")
        x = np.frombuffer(f.readframes(n), np.int16).astype(np.float32).reshape(-1, kanaly).mean(1) / 32768
    x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x).astype(np.float32)
    env = np.sqrt(np.maximum(ndimage.uniform_filter1d(x * x, int(SR * 0.02)), 0))
    nad = np.nonzero(env > 10 ** (-40 / 20))[0]
    if not len(nad):
        raise ValueError(f"Brak mowy powyżej progu przycinania: {p}")
    a, b = max(nad[0] - int(0.04 * SR), 0), min(nad[-1] + int(0.04 * SR), len(x))
    return x[a:b]


def main():
    from faster_whisper import WhisperModel
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("rozdzial", nargs="+")
    ap.add_argument("--scena", action="append")
    ap.add_argument("--film", type=Path, default=F)
    args = ap.parse_args()
    m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=8, local_files_only=True)
    for roz in args.rozdzial:
        slowa(args.film, roz, m, args.scena)


def slowa(folder, roz, m, wybor=None):
    sc = json.loads((folder / "04-scenariusz/sceny.json").read_text(encoding="utf-8"))["sceny"]
    G = folder / "06-produkcja" / ("prolog" if roz.lower() == "prolog" else f"rozdz-{roz}") / "glos"
    out_p = G / "slowa.json"
    wyn = json.loads(out_p.read_text(encoding="utf-8")) if out_p.exists() else {}
    for s in sc:
        if s["rozdzial"] != roz or not s.get("tekst") or (wybor and s["nr"] not in wybor):
            continue
        x = wczytaj(G / f"{s['nr']}.wav")
        seg, _ = m.transcribe(x, language="pl", word_timestamps=True, beam_size=1,
                              condition_on_previous_text=False)
        sl = [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for sg in seg for w in sg.words]
        wyn[s["nr"]] = sl
        print(s["nr"], " ".join(f"{w}@{a:.1f}" for w, a, _ in sl), flush=True)
    if out_p.exists():
        shutil.copy2(out_p, out_p.with_name(f"{out_p.name}.przed-stt-{time_ns()}"))
    out_p.write_text(json.dumps(wyn, ensure_ascii=False, indent=0), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
