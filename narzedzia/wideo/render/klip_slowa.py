"""Czasy słów w klipach (angielskie wypowiedzi) -> <folder>/klip_slowa.json {nr: [[słowo, start, koniec], ...]}.
python klip_slowa.py <folder_klipow> nr [nr ...]   (python z faster_whisper)"""
import json, subprocess, sys, tempfile
from pathlib import Path
from faster_whisper import WhisperModel

d = Path(sys.argv[1]); out = d / "klip_slowa.json"
wyn = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
m = WhisperModel("medium", device="cpu", compute_type="int8")
for nr in sys.argv[2:]:
    with tempfile.TemporaryDirectory() as t:
        w = Path(t) / "a.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(d / f"{nr}.mp4"), "-ac", "1", "-ar", "16000", str(w)], check=True)
        seg, _ = m.transcribe(str(w), language="en", word_timestamps=True, beam_size=5)
        sl = [[x.word.strip(), round(x.start, 2), round(x.end, 2)] for s in seg for x in s.words]
    wyn[nr] = sl
    print(nr, " ".join(f"{w}@{a:.1f}" for w, a, _ in sl), flush=True)
out.write_text(json.dumps(wyn, ensure_ascii=False, indent=0), encoding="utf-8", newline="\n")
