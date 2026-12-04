"""Small shared helpers: JSON, WAV, ffmpeg, fonts."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000


def read_json(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write_json(p: Path, data) -> None:
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def read_wav(p: Path) -> np.ndarray:
    with wave.open(str(p)) as f:
        sr, n, ch, sw = f.getframerate(), f.getnframes(), f.getnchannels(), f.getsampwidth()
        raw = f.readframes(n)
    if sw != 2:
        raise ValueError(f"{p}: oczekuję 16-bit PCM")
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    if sr != SR:
        x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x).astype(np.float32)
    return x


def write_wav(p: Path, x: np.ndarray) -> None:
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(p), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(y.tobytes())


def need(tool: str) -> str:
    path = shutil.which(tool)
    if not path:
        raise SystemExit(f"Brak programu '{tool}'. Zainstaluj go (np. ffmpeg: https://ffmpeg.org/download.html).")
    return path


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, **kw)


def ffprobe(p: Path) -> dict:
    out = subprocess.run([need("ffprobe"), "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(p)],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


FONT_CANDIDATES = [
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
]


def font(path: str, size: int):
    from PIL import ImageFont
    for cand in ([path] if path else []) + FONT_CANDIDATES:
        if cand and Path(cand).exists():
            return ImageFont.truetype(cand, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        print("Uwaga: stara wersja Pillow, napisy będą małe. pip install -U pillow", file=sys.stderr)
        return ImageFont.load_default()
