"""glos/ton: syntetyczne „sylaby” zamiast mowy. Darmowe, bez internetu, zawsze takie samo.

Służy do próbki i testów: rytm i czasy słów są jak w mowie, więc montaż i kontrola działają naprawdę.
Do prawdziwej rolki ustaw glos = "systemowy" albo własny klocek.
"""
import zlib

import numpy as np

from harness.util import SR, read_json, write_json, write_wav

GAP = 0.06
SCENE_PAUSE = 0.12


def word_len(w: str, speed: float) -> float:
    return float(np.clip(0.11 + 0.05 * len(w), 0.18, 0.55)) / speed


def syllable(w: str, dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = 140 + zlib.crc32(w.lower().encode("utf-8")) % 80
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.6
    x = np.sin(2 * np.pi * f0 * t) + 0.45 * np.sin(4 * np.pi * f0 * t) + 0.2 * np.sin(6 * np.pi * f0 * t)
    return (0.28 * env * x).astype(np.float32)


def run(ctx):
    sc = read_json(ctx.work / "scenariusz.json")
    speed = float(ctx.settings.get("voice_speed", 1.0))
    out = ctx.work / "glos"
    out.mkdir(exist_ok=True)
    scenes = []
    for s in sc["sceny"]:
        words, chunks, t = [], [], 0.0
        for w in s["tekst"].split():
            d = word_len(w, speed)
            words.append({"w": w, "t0": round(t, 3), "t1": round(t + d, 3)})
            chunks += [syllable(w, d), np.zeros(int(GAP / speed * SR), np.float32)]
            t += d + GAP / speed
        chunks.append(np.zeros(int(SCENE_PAUSE * SR), np.float32))
        x = np.concatenate(chunks)
        write_wav(out / f"{s['id']}.wav", x)
        scenes.append({"id": s["id"], "plik": f"glos/{s['id']}.wav", "dlugosc_s": round(len(x) / SR, 3), "slowa": words})
    write_json(ctx.work / "glos.json", {"sceny": scenes})
