"""Pobierz publiczne nagrania do 360p (H.264 AMF) albo samą ścieżkę audio.
python podglad-360.py --film FOLDER [--audio | --lista manifest.jsonl]
Zapisuje wyniki i błędy per ID. Ograniczenie Bilibili: 10 s między zleceniami,
po 412 co najmniej 10 min przerwy, po ponownym 412 koniec tej platformy.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film_ustawienia import wczytaj
# wspólna biblioteka materiałów (w17): przed pobraniem sprawdzamy, czy źródło już mamy
for _p in Path(__file__).resolve().parents:
    if (_p / "narzedzia-wideo" / "materialy" / "biblioteka.py").is_file():
        sys.path.append(str(_p / "narzedzia-wideo" / "materialy"))
        break
import biblioteka

BILI = "bilibili"
ORDER = {"mp4": 0, "weibo": 1, "inna": 2, "youtube": 3, BILI: 4}

def source(url):
    u = urlsplit(url)
    host = u.hostname or ""
    if "bilibili.com" in host or host == "b23.tv":
        return BILI
    if u.path.lower().endswith((".mp4", ".m3u8", ".mp3", ".m4a")):
        return "mp4"
    if "weibo." in host:
        return "weibo"
    if "youtube.com" in host or host == "youtu.be":
        return "youtube"
    return "inna"

def command(argv, limit=120):
    result = subprocess.run([str(x) for x in argv], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=limit)
    if result.returncode:
        raise RuntimeError(result.stderr.strip()[-1600:] or f"Kod wyjścia {result.returncode}")
    return result.stdout

def inspect(path):
    result = json.loads(command(["ffprobe", "-v", "error", "-show_streams",
                                 "-show_format", "-of", "json", path], 35))
    video = next((s for s in result["streams"] if s["codec_type"] == "video"), {})
    audio = next((s for s in result["streams"] if s["codec_type"] == "audio"), {})
    duration = float(result["format"].get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Brak czasu trwania w ffprobe")
    return video, audio, duration

def read(path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default

def save(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(temp, path)

def output(out, name):
    target = out / name
    n = 0
    while target.exists():
        n += 1
        target = out / f"{n}-{name}"
    return target

class Downloads:
    def __init__(self, yt, out, audio):
        self.yt, self.out, self.audio = yt, out, audio
        self.stop_youtube = False
        self.stop_bili = False
        self.bili_delivery_failures = 0
        self.bili_state = out.parent / "bilibili-przerwa.json"

    def acquire(self, row):
        url = row.get("media_url") or row["url"]
        platform = source(url)
        ident = row["id"]
        for adres in (row["url"], row.get("media_url")):      # biblioteka przed blokadami i przerwami platform
            lib = adres and biblioteka.wideo(adres)
            if lib:
                try:
                    wynik = self.get(row, url, platform, ident, (lib, biblioteka.wpis(adres)))
                except (RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
                    print(f"{ident}: plik z biblioteki nieudany, pobieram ({' '.join(str(exc).split())[:120]})", flush=True)
                    break
                print(f"{ident}: z biblioteki: {lib.relative_to(biblioteka.B).as_posix()}", flush=True)
                return wynik
        if platform == "youtube" and self.stop_youtube:
            raise RuntimeError("YouTube wstrzymany po blokadzie dostępu.")
        bili = read(self.bili_state, {})
        if platform == BILI:
            delay = bili.get("po", 0) - time.time()
            if self.stop_bili or (bili.get("blokady", 0) >= 2 and delay > 0):
                raise RuntimeError("Bilibili wstrzymane po powtarzających się błędach dostępu.")
            if delay > 0:
                print(f"Bilibili: przerwa {math.ceil(delay)} s", flush=True)
                time.sleep(delay)
        try:
            result = self.get(row, url, platform, ident)
            if platform == BILI:
                self.bili_delivery_failures = 0
            return result
        except (RuntimeError, subprocess.TimeoutExpired) as exc:
            if platform == BILI and re.search(r"\b412\b", str(exc)):
                count = (bili.get("blokady", 0) if bili.get("blokady", 0) < 2 else 0) + 1
                save(self.bili_state, {"po": time.time() + 600, "blokady": count})
                if count == 1:
                    print(f"{ident}: HTTP 412 z Bilibili, ponowna próba po 10 min", flush=True)
                    return self.acquire(row)
                self.stop_bili = True
            if platform == BILI and re.search(r"HTTP Error 567\b", str(exc)):
                self.bili_delivery_failures += 1
                if self.bili_delivery_failures >= 3:
                    self.stop_bili = True
            if platform == "youtube" and re.search(r"\b429\b|sign in|not a bot|captcha", str(exc), re.I):
                self.stop_youtube = True
            raise
        finally:
            if platform == BILI:
                state = read(self.bili_state, {})
                if state.get("po", 0) < time.time() + 10:
                    save(self.bili_state, {"po": time.time() + 10, "blokady": 0})

    def get(self, row, url, platform, ident, z_biblioteki=None):
        raw = self.out / "_zrodla"
        raw.mkdir(exist_ok=True)
        temp = output(raw, ident + (".wav" if self.audio else ".mp4"))
        info = {}
        if z_biblioteki:      # sam plik tylko czytamy; podgląd powstaje w folderze filmu
            local, w = z_biblioteki
            info = {"uploader": w.get("autor"), "title": w.get("tytul"), "formats": [{"height": w.get("wysokosc")}]}
        elif platform == "mp4":
            if self.audio:
                command(["ffmpeg","-nostdin","-n","-loglevel","error","-rw_timeout","20000000",
                         "-i",url,"-vn","-ac","1","-ar","16000","-c:a","pcm_s16le",temp], 180)
                local = temp
            else:
                local = output(raw, ident + "-oryg.mp4")
                command(["ffmpeg","-nostdin","-n","-loglevel","error","-rw_timeout","20000000",
                         "-i",url,"-map","0:v:0","-map","0:a:0?","-c","copy",local], 180)
        else:
            # Oddzielny format audio jest preferowany także przy filmach z serwisów newsowych.
            sizes = ("bv[height>0][height<=360][ext!=jpg]+ba/b[height>0][height<=360][ext!=jpg]/"
                     "bv[width>0][width<=360][ext!=jpg]+ba/b[width>0][width<=360][ext!=jpg]/"
                     "wv[height>0][ext!=jpg]+ba/w[height>0][ext!=jpg]")
            pattern = output(raw, ident + "-%(ext)s.%(ext)s")
            audio_args = ["--downloader", "ffmpeg", "--downloader-args", "ffmpeg_o:-vn"] if self.audio else []
            info = json.loads(command([
                self.yt, "--ignore-config", "--no-playlist", "--no-cache-dir", "--no-overwrites",
                "--no-progress", "--socket-timeout", "15", "--retries", "0", "--fragment-retries", "0",
                "--abort-on-unavailable-fragments",
                "--extractor-retries", "0", "--no-write-subs", "--no-write-auto-subs",
                "-f", "ba[language^=zh]/ba/w[acodec!=none][ext!=jpg]" if self.audio else sizes,
                *audio_args, "--dump-json", "--no-simulate", "-o", pattern, url,
            ], 250).splitlines()[-1])
            path = info.get("requested_downloads", [{}])[-1].get("filepath")
            local = Path(path or info.get("_filename") or info["filename"])
            if not local.is_file():
                raise RuntimeError("yt-dlp nie zwrócił ścieżki pobranego pliku")
        video, audio, _ = inspect(local)
        if self.audio:
            if not audio:
                raise RuntimeError("Źródło nie ma ścieżki audio")
            if local != temp:
                command(["ffmpeg","-nostdin","-n","-loglevel","error","-i",local,"-vn","-ac","1",
                         "-ar","16000","-c:a","pcm_s16le",temp], 180)
        else:
            if not video:
                raise RuntimeError("Brak strumienia wideo")
            # Zostaw proporcje i rozdzielczość niższą niż 360p, jeśli źródło jej nie przekracza.
            scale = "scale='min(iw,trunc(360*dar/2)*2)':'min(ih,360)':force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1"
            command(["ffmpeg","-nostdin","-n","-loglevel","error","-i",local,
                     "-map","0:v:0","-map","0:a:0?","-vf",scale,"-pix_fmt","yuv420p",
                     "-c:v","h264_amf","-quality","balanced","-rc","cqp","-qp_i","23","-qp_p","25",
                     "-c:a","aac","-b:a","96k","-movflags","+faststart",temp], 240)
        validated_video, _, duration = inspect(temp)
        dest = self.out / (ident + (".wav" if self.audio else ".mp4"))
        temp.rename(dest)
        offered = [f.get("height", 0) or 0 for f in info.get("formats", []) if f.get("vcodec") != "none" and f.get("ext") not in {"jpg", "mhtml"}]
        height = max([video.get("height", 0) or 0, row.get("wys") or 0, *offered])
        return dict(id=ident, url=row["url"], media_url=row.get("media_url"),
                    autor=info.get("uploader") or info.get("channel") or row.get("autor"),
                    tytul=info.get("title") or row.get("tytul_oryg") or row.get("wideo_tytul") or row["opis"],
                    dlugosc_s=round(duration, 3), wysokosc_oryginalu=height or None,
                    wysokosc_podgladu=validated_video.get("height"), plik=dest.name,
                    okres=row.get("okres"), osoba=row.get("osoba"),
                    jezyk_audio=info.get("language"), rozdzialy=info.get("chapters"),
                    strona_zrodlowa=row.get("strona_zrodlowa"),
                    data=row.get("data") or info.get("upload_date"))

def main():
    settings, args = wczytaj(sys.argv[1:])
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", action="store_true")
    parser.add_argument("--lista", type=Path)
    parser.add_argument("--zapas", type=Path)
    parser.add_argument("--bez-bilibili", action="store_true")
    parser.add_argument("--tylko-bilibili", action="store_true")
    parser.add_argument("--tylko-braki", action="store_true")
    parser.add_argument("--limit", type=int, default=6)
    parser.add_argument("--dziennik", choices=("bili",), help="Oddzielny zapis dla Bilibili.")
    opts = parser.parse_args(args)
    material = settings["folder_filmu"] / "03-material"
    out = material / ("glos" if opts.audio else "360")
    out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in (opts.lista or material / ("kotwice-zrodla.jsonl" if opts.audio else "lista.jsonl")).read_text(encoding="utf-8").splitlines()]
    reserve = [json.loads(line) for line in opts.zapas.read_text(encoding="utf-8").splitlines()] if opts.zapas else []
    suffix = "-" + opts.dziennik if opts.dziennik else ""
    meta_path = out / f"meta{suffix}.json"
    errors_path = out / f"status{suffix}.json"
    results = read(meta_path, {})
    errors = read(errors_path, {})
    downloader = Downloads(settings["yt_dlp"], out, opts.audio)
    people = {row["osoba"] for row in rows} if opts.audio else set()
    counts = {r["osoba"] for r in results.values()} if opts.audio else set()

    def attempt(row):
        ident = row["id"]
        platform = source(row.get("media_url") or row["url"])
        if ident in results or (opts.bez_bilibili and platform == BILI) or (opts.tylko_bilibili and platform != BILI):
            return
        if opts.audio and sum(r["osoba"] == row["osoba"] for r in results.values()) >= 2:
            return
        if opts.audio and len(results) >= opts.limit:
            return
        if opts.audio and row["osoba"] in counts and opts.limit - len(results) <= len(people - counts):
            return
        try:
            results[ident] = downloader.acquire(row)
            counts.add(row.get("osoba"))
            errors[ident] = {"status": "OK"}
            save(meta_path, results)
            print(f"OK {ident} {results[ident]['dlugosc_s']} s {row['url']}", flush=True)
        except (ValueError, RuntimeError, OSError, KeyError, IndexError, subprocess.TimeoutExpired) as exc:
            message = " ".join(str(exc).split())
            errors[ident] = {"status": "brak", "url": row["url"], "blad": message}
            print(f"BRAK {ident} {message}", flush=True)
        save(errors_path, errors)

    target = {p: sum(r.get("okres") == p for r in rows) for p in {r.get("okres") for r in rows}}
    if opts.audio:
        rows.sort(key=lambda r: r.get("priorytet_glosu", 100))
    else:
        rows.sort(key=lambda r: ORDER[source(r.get("media_url") or r["url"])])
    for row in rows:
        period = row.get("okres")
        if opts.audio or not opts.tylko_braki or sum(r.get("okres") == period for r in results.values()) < target.get(period, 0):
            attempt(row)
    # Backfill missing places in the respective periods.
    reserve.sort(key=lambda r: ORDER[source(r.get("media_url") or r["url"])])
    for row in reserve:
        period = row.get("okres")
        if sum(r.get("okres") == period for r in results.values()) < target.get(period, 0):
            attempt(row)
    print(f"GOTOWE: {len(results)} w {out.name}", flush=True)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
