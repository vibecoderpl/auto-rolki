"""glos/systemowy: darmowy głos systemu (Windows SAPI, macOS `say`, Linux `espeak-ng`).

Czasy słów są przybliżone: mowa po przycięciu ciszy dzielona proporcjonalnie do długości słów.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from harness.util import SR, need, read_json, read_wav, write_json, write_wav


def engine(name: str) -> str:
    if name != "auto":
        return name
    if sys.platform == "win32":
        return "sapi"
    if sys.platform == "darwin":
        return "say"
    return "espeak"


def speak(text: str, out: Path, eng: str, voice: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.wav"
        if eng == "sapi":
            txt = Path(tmp) / "t.txt"
            txt.write_text(text, encoding="utf-8")
            sel = f"$s.SelectVoice('{voice}');" if voice else ""
            ps = ("Add-Type -AssemblyName System.Speech;$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                  f"{sel}$s.SetOutputToWaveFile('{raw}');$s.Speak([IO.File]::ReadAllText('{txt}'));$s.Dispose()")
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
        elif eng == "say":
            aiff = Path(tmp) / "raw.aiff"
            subprocess.run(["say", "-o", str(aiff)] + (["-v", voice] if voice else []) + [text], check=True)
            subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", str(aiff), str(raw)], check=True)
        elif eng == "espeak":
            exe = shutil.which("espeak-ng") or need("espeak")
            subprocess.run([exe, "-v", voice or "pl", "-w", str(raw), text], check=True)
        else:
            raise SystemExit(f"Nieznany silnik głosu: {eng}")
        subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", str(raw), "-ac", "1", "-ar", str(SR),
                        "-c:a", "pcm_s16le", str(out)], check=True)


def trim(x: np.ndarray, db: float = -40) -> np.ndarray:
    win = int(SR * 0.02)
    env = np.sqrt(np.convolve(x * x, np.ones(win) / win, mode="same"))
    on = np.nonzero(env > 10 ** (db / 20))[0]
    if not len(on):
        return x
    return x[max(on[0] - int(0.03 * SR), 0): on[-1] + int(0.05 * SR)]


def run(ctx):
    sc = read_json(ctx.work / "scenariusz.json")
    speed = float(ctx.settings.get("voice_speed", 1.0))
    eng = engine(ctx.cfg.get("engine", "auto"))
    out = ctx.work / "glos"
    out.mkdir(exist_ok=True)
    scenes = []
    for s in sc["sceny"]:
        p = out / f"{s['id']}.wav"
        speak(s["tekst"], p, eng, ctx.cfg.get("voice", ""))
        if abs(speed - 1) > 1e-3:
            tmp = p.with_suffix(".tmp.wav")
            subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-i", str(p), "-af", f"atempo={speed}",
                            "-c:a", "pcm_s16le", str(tmp)], check=True)
            tmp.replace(p)
        x = trim(read_wav(p))
        x = np.concatenate([x, np.zeros(int(0.12 * SR), np.float32)])
        write_wav(p, x)
        words = s["tekst"].split()
        speech = len(x) / SR - 0.12
        weights = np.array([len(w) + 1 for w in words], float)
        edges = np.concatenate([[0], np.cumsum(weights) / weights.sum() * speech])
        scenes.append({"id": s["id"], "plik": f"glos/{p.name}", "dlugosc_s": round(len(x) / SR, 3),
                       "slowa": [{"w": w, "t0": round(edges[i], 3), "t1": round(edges[i + 1], 3)} for i, w in enumerate(words)]})
    write_json(ctx.work / "glos.json", {"sceny": scenes})
