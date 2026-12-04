"""Stykówki FFmpeg 4 × 4 po jednej klatce na 2 s. Czas podpisu = indeks × 2.
python stykowki-wideo.py --film FOLDER
"""
import argparse
import json
import math
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from PIL import Image

def sheets(video, duration, out):
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=duration", "-of", "csv=p=0", str(video)],
                           check=True, capture_output=True, text=True)
    value = probe.stdout.strip()
    if value and value != "N/A":
        duration = float(value)
    count = math.ceil(duration / 2)
    expected = math.ceil(count / 16)
    if len(list(out.glob(f"{video.stem}-*.jpg"))) == expected:
        return expected
    # fps z zaokrągleniem w górę wybiera pierwszą klatkę pary sekund. Ostatnie
    # niepełne kafelki dopełnia filtr tile, a drawtext wypisuje czas przed tile.
    import sys as _s
    _s.path.insert(0, str(Path(__file__).resolve().parents[1] / "render"))
    from fonty import sciezka
    font = sciezka("consola.ttf").replace("\\", "/").replace(":", "\\:")
    filters = ("setpts=PTS-STARTPTS,fps=1/2:start_time=0:round=up:eof_action=pass,"
               "scale=320:180:force_original_aspect_ratio=decrease:force_divisible_by=2,"
               "pad=320:204:(ow-iw)/2:(180-ih)/2:color=0x111111,setsar=1,"
               f"drawtext=fontfile='{font}':text='%{{eif\\:n*2\\:d}} s':"
               "fontsize=16:fontcolor=white:x=10:y=183,"
               "tile=4x4:padding=3:margin=3:color=0x272727")
    subprocess.run(["ffmpeg","-nostdin","-n","-hide_banner","-loglevel","error",
                    "-threads","2","-filter_threads","2","-i",str(video),"-vf",filters,"-an","-fps_mode","passthrough",
                    "-q:v","3",str(out / f"{video.stem}-%0{max(2, len(str(expected)))}d.jpg")], check=True)
    written = sorted(out.glob(f"{video.stem}-*.jpg"))
    if len(written) != expected:
        raise ValueError(f"{video.stem}: {len(written)} arkuszy zamiast {expected}")
    for jpg in written:
        with Image.open(jpg) as image:
            image.verify()
    return len(written)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--film", type=Path, default=Path.cwd())
    args = parser.parse_args()
    base = args.film / "03-material"
    previews = base / "360"
    out = base / "stykowki"
    out.mkdir(exist_ok=True)
    meta = json.loads((previews / "meta.json").read_text(encoding="utf-8"))
    total = 0
    biggest_first = sorted(meta.items(), key=lambda item: -item[1]["dlugosc_s"])
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {pool.submit(sheets, previews / r["plik"], r["dlugosc_s"], out): ident
                for ident, r in biggest_first}
        for job in as_completed(jobs):
            n = job.result()
            total += n
            print(jobs[job], n, flush=True)
    print(f"{len(meta)} nagran, {total} arkuszy", flush=True)

if __name__ == "__main__":
    main()
