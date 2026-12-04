"""Obrób głos gospodarza z ciete/ i zmierz pauzy w oryginalnych segmentach.

Wymaga FFmpeg, NumPy i SciPy. Tryb --tylko-ciecie korzysta też z ffprobe
i faster-whisper z lokalnym modelem.
"""

import argparse
import difflib
import io
import json
import os
import re
import subprocess
import unicodedata
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal


RATE = 16000
FRAME = 160

DSP_RATE = 48000
OUT_RATE = 24000
AOEDE_LUFS, ODSTEP_LU = -23.03, 1.5   # 23.11: 2,5 -> 1,5 (odsłuch v6: gospodarz chował się w miksie)
MAX_DBTP, LIMITER_DBFS = -1.5, -1.8
LIMITER_RATE, LIMITER_ATTACK, LIMITER_RELEASE = 192000, 4, 65
ACTIVE_FLOOR_DB, LUFS_TOLERANCE = -24, 0.05
EQ = (
    "adeclick=w=25:o=75:a=2:t=8:b=0",
    "highpass=f=80:p=2:w=0.707107:t=q",
    "equalizer=f=350:t=q:w=1:g=-3",
    "highshelf=f=4000:t=q:w=0.707107:g=1.5",
)
PLOZJE = (150, 0.50, 0.77, 3.0, 2, 45)
PLOZJE_SKOK = (1.5, 3.0, 90)
SYBILANTY = ((5000, 8000), 0.24, 0.48, 3.8, 2, 65)
KOMPRESOR = (3.0, 8, 180, 97, 6.0, 5.0)


def ffmpeg(*args, data=None, loglevel="error"):
    return subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", loglevel, *map(str, args)],
        check=True,
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def odczyt_pcm(path, rate, filters=()):
    args = ["-af", ",".join(filters)] if filters else []
    result = ffmpeg("-i", path, *args, "-ac", 1, "-ar", rate, "-f", "f32le", "-")
    return np.frombuffer(result.stdout, dtype="<f4")


def amplituda(db):
    return 10 ** (db / 20)


def rms_ms(x):
    block = DSP_RATE // 1000
    padded = np.pad(x, (0, (-len(x)) % block))
    return np.sqrt(np.mean(padded.reshape(-1, block) ** 2, axis=1))


def wygladz(values, attack, release):
    up, down = np.exp(-1 / np.array([attack, release]))
    state = 0.0
    output = np.empty_like(values)
    for i, value in enumerate(values):
        speed = up if value > state else down
        state = speed * state + (1 - speed) * value
        output[i] = state
    return output


def gain_ms(reductions, length):
    positions = (np.arange(len(reductions)) + 0.5) * (DSP_RATE // 1000)
    return amplituda(-np.interp(np.arange(length), positions, reductions))


def tlum_pasmo(x, band, start, full, max_db, attack, release):
    kind = "bandpass" if isinstance(band, tuple) else "lowpass"
    sos = signal.butter(2, band, btype=kind, fs=DSP_RATE, output="sos")
    part = signal.sosfiltfilt(sos, x)
    rms = rms_ms(x)
    # Względny udział pasma przy aktywnej mowie. Cisza nie uruchamia tłumienia.
    band_rms = rms_ms(part)
    share = band_rms / np.maximum(rms, 1e-12)
    active = rms > np.percentile(rms, 90) * amplituda(ACTIVE_FLOOR_DB)
    requested = max_db * np.clip((share - start) / (full - start), 0, 1) * active
    if kind == "lowpass":
        onset, strong, window = PLOZJE_SKOK
        background = wygladz(band_rms, window, window)
        burst = band_rms / np.maximum(background, 1e-12)
        requested *= np.clip((burst - onset) / (strong - onset), 0, 1)
    reduction = wygladz(requested, attack, release)
    return x - part * (1 - gain_ms(reduction, len(x))), float(reduction.max())


def kompresuj(x):
    ratio, attack, release, percentile, headroom, max_db = KOMPRESOR
    envelope = wygladz(rms_ms(x), attack, release)
    level = 20 * np.log10(np.maximum(envelope, 1e-12))
    active = level > np.percentile(level, 90) + ACTIVE_FLOOR_DB
    threshold = np.percentile(level[active], percentile) - headroom
    reduction = np.clip((level - threshold) * (1 - 1 / ratio), 0, max_db)
    return x * gain_ms(reduction, len(x)), threshold, float(reduction.max())


def zmierz(source, data=None):
    result = ffmpeg("-i", source, "-af", "loudnorm=print_format=json", "-f", "null", "-",
                    data=data, loglevel="info")
    log = result.stderr.decode("utf-8", errors="replace")
    stats = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    return float(stats["input_i"]), float(stats["input_tp"])


def wav_bytes(x, gain, limit):
    filters = [f"volume={gain:.6f}dB"]
    if limit:
        filters += [
            f"aresample={LIMITER_RATE}",
            f"alimiter=limit={amplituda(LIMITER_DBFS):.8f}:attack={LIMITER_ATTACK}:"
            f"release={LIMITER_RELEASE}:level=0:latency=1",
        ]
    pcm = ffmpeg("-f", "f32le", "-ar", DSP_RATE, "-ac", 1, "-i", "pipe:0",
                 "-af", ",".join(filters), "-ar", OUT_RATE, "-c:a", "pcm_s16le",
                 "-f", "s16le", "-", data=x.astype("<f4").tobytes()).stdout
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setparams((1, 2, OUT_RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    return output.getvalue()


def obrob_klip(source, target):
    backup = target.with_suffix(".v1.wav")
    before, before_peak = zmierz(backup if backup.exists() else target)
    raw, _ = zmierz(source)
    x = odczyt_pcm(source, DSP_RATE, EQ)
    x, plosive = tlum_pasmo(x, *PLOZJE)
    x, deess = tlum_pasmo(x, *SYBILANTY)
    x, threshold, compression = kompresuj(x)
    processed, peak = zmierz("pipe:0", wav_bytes(x, 0, False))
    goal = AOEDE_LUFS - ODSTEP_LU
    gain = goal - processed
    limit = peak + gain > MAX_DBTP - 0.1
    for _ in range(5):
        output = wav_bytes(x, gain, limit)
        after, after_peak = zmierz("pipe:0", output)
        if after_peak > MAX_DBTP:
            limit = True
        elif abs(goal - after) <= LUFS_TOLERANCE:
            break
        gain += goal - after
    else:
        raise ValueError(f"{target}: nie uzyskano {goal:.2f} LUFS i szczytu ≤ {MAX_DBTP} dBTP")
    return output, (raw, before, before_peak, after, after_peak, plosive, deess,
                    threshold, compression, int(limit))


def poczatek_ciecia(audio, clip):
    # Najgłośniejsze 250 ms wycinka pozwala znaleźć jego pozycję mimo resamplingu.
    size = min(RATE // 4, len(clip))
    if not size:
        raise ValueError("Pusty wycinek")
    energy = np.r_[0.0, np.cumsum(clip ** 2, dtype=np.float64)]
    offset = int(np.argmax(energy[size:] - energy[:-size]))
    fragment = clip[offset:offset + size]
    dot = signal.correlate(audio, fragment, mode="valid", method="fft")
    energy = np.r_[0.0, np.cumsum(audio ** 2, dtype=np.float64)]
    scale = np.sqrt(np.maximum((energy[size:] - energy[:-size]) * np.dot(fragment, fragment), 1e-16))
    corr = dot / scale
    pos = int(np.argmax(corr))
    if corr[pos] < 0.97:
        raise ValueError(f"Nie dopasowano wycinka do segmentu (korelacja {corr[pos]:.3f})")
    return max(0, pos - offset) / RATE


def pauzy_segmentu(source, cuts):
    if len(cuts) < 2:
        return {}
    audio = odczyt_pcm(source, RATE)
    positions = []
    for path in cuts:
        clip = odczyt_pcm(path, RATE)
        start = poczatek_ciecia(audio, clip)
        positions.append((start, start + len(clip) / RATE))
    quiet = quiet_intervals(audio, min_frames=3)
    values = {}
    for path, (_, end), (start, _) in zip(cuts, positions, positions[1:]):
        # Granice plików mają zapas ciszy: 0,20 s po mowie i 0,15 s przed.
        # Wybierz ciszę między dwoma brzegami, także gdy zapasy się pokrywają.
        lo, hi = sorted((end, start))
        center = (lo + hi) / 2
        candidates = [(a, b) for a, b in quiet if a <= hi + 0.02 and b >= lo - 0.02]
        if candidates:
            a, b = max(candidates, key=lambda p: (
                min(p[1], hi) - max(p[0], lo), -abs(sum(p) / 2 - center)))
            if end < start:
                # Rozdzielone oddechem lub szmerem fragmenty ciszy przy obu
                # brzegach nadal należą do odstępu między sąsiednimi kwestiami.
                left = next((p for p in candidates if p[0] <= end + 0.04), None)
                right = next((p for p in reversed(candidates) if p[1] >= start - 0.04), None)
                if left and right:
                    a, b = left[0], right[1]
            seconds = round(b - a, 2)
        else:
            a = b = center
            seconds = 0.0
        print(f"{path.stem} | pauza {seconds:.2f} s ({a:.2f}–{b:.2f}); brzegi {end:.3f}/{start:.3f}", flush=True)
        values[path.stem] = seconds
    return values


def obrob_film(film, mapping, selected):
    prod = film / "06-produkcja"
    recording = prod / "nagranie"
    scene_data = json.loads((film / "04-scenariusz" / "sceny.json").read_text(encoding="utf-8"))
    chapters = {s["nr"]: s["rozdzial"] for s in scene_data["sceny"]}
    pause_file = recording / "pauzy.json"
    pauses = (json.loads(pause_file.read_text(encoding="utf-8")) if
              len(set(selected)) < len(mapping) and pause_file.exists() else {})
    jobs = []
    for name in selected:
        ids = [item["id"] for item in mapping[name]]
        cuts = [recording / "ciete" / f"{id_}.wav" for id_ in ids]
        for id_, cut in zip(ids, cuts):
            target = prod / f"rozdz-{chapters[id_]}" / "glos" / cut.name
            if not cut.is_file() or not target.is_file():
                raise FileNotFoundError(f"Oczekiwano istniejących plików {cut} oraz {target}")
            jobs.append((cut, target))
            pauses.pop(id_, None)
        pauses.update(pauzy_segmentu(recording / "nagrania" / name, cuts))

    print("ID | surowe LUFS | v1 LUFS | v1 dBTP | po LUFS | po dBTP | plozje dB | de-esser dB | próg kompresji dBFS | maks. kompresja dB | limiter", flush=True)
    with ThreadPoolExecutor(max_workers=3) as executor:
        results = list(executor.map(lambda job: obrob_klip(*job), jobs))
    for (_, target), (output, stats) in zip(jobs, results):
        backup = target.with_suffix(".v1.wav")
        original = target.read_bytes()
        try:
            with backup.open("xb") as copy:
                copy.write(original)
        except FileExistsError:
            pass
        target.write_bytes(output)
        print(target.stem, "|", " | ".join(f"{value:.2f}" for value in stats), flush=True)
    pause_file.write_text(json.dumps(pauses, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8", newline="\n")


def tokens(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    # Whisper zapisuje czasem osobno końcówkę fleksyjną, np. iPhone + 'a.
    return re.findall(r"[^\W_]+", text)


def align(lines, words):
    expected = [tokens(item["tekst"]) for item in lines]
    spoken = [(token, word) for word in words for token in tokens(word.word)]
    matcher = difflib.SequenceMatcher(
        None, [token for line in expected for token in line],
        [token for token, _ in spoken], autojunk=False,
    )
    anchors = {}
    for match in matcher.get_matching_blocks():
        for offset in range(match.size):
            anchors[match.a + offset] = match.b + offset

    ranges = []
    pos = 0
    for item, line in zip(lines, expected):
        matches = [anchors[i] for i in range(pos, pos + len(line)) if i in anchors]
        if len(matches) < max(1, len(line) / 2):
            raise ValueError(f"{item['id']}: za mało dopasowanych słów ({len(matches)}/{len(line)})")
        ranges.append((spoken[matches[0]][1].start, spoken[matches[-1]][1].end))
        pos += len(line)
    # Nie usuwaj różniących się od scenariusza słów na krańcach segmentu.
    ranges[0] = (words[0].start, ranges[0][1])
    ranges[-1] = (ranges[-1][0], words[-1].end)
    return ranges, matcher.ratio()


def quiet_intervals(audio, min_frames=7):
    frames = audio[:len(audio) // FRAME * FRAME].reshape(-1, FRAME)
    rms = np.sqrt(np.mean(frames**2, axis=1))
    baseline = np.percentile(rms, 10)
    speech = np.percentile(rms, 90)
    threshold = max(3 * baseline, 0.016 * speech)
    active = rms > threshold
    # Pomiń odosobnione impulsy (np. klik myszki).
    edges = np.flatnonzero(np.diff(np.r_[False, active, False]))
    for start, end in edges.reshape(-1, 2):
        if end - start < 3:
            active[start:end] = False
    edges = np.flatnonzero(np.diff(np.r_[False, ~active, False]))
    return [(a / 100, b / 100) for a, b in edges.reshape(-1, 2) if b - a >= min_frames]


def find_pause(pauses, left, right):
    center = (left + right) / 2
    candidates = [p for p in pauses if p[1] >= left - 0.4 and p[0] <= right + 0.4]
    if not candidates:
        raise ValueError(f"Nie wykryto pauzy w pobliżu {center:.2f} s")
    return min(candidates, key=lambda p: abs(sum(p) / 2 - center) - min(p[1] - p[0], 0.8) * 0.65)


def trim_ranges(ranges, pauses, duration):
    first = ranges[0][0]
    last = ranges[-1][1]
    leading = [(a, b) for a, b in pauses if first - 0.7 <= b <= first + 0.50]
    trailing = [(a, b) for a, b in pauses if last - 0.35 <= a <= last + 0.7]
    if leading:
        a, b = max(leading, key=lambda p: p[1] - p[0])
        starts = [max(a, b - 0.15)]
    else:
        starts = [max(0, first - 0.15)]
    ends = []
    for (_, left), (right, _) in zip(ranges, ranges[1:]):
        a, b = find_pause(pauses, left, right)
        # Dwa klipy mogą korzystać z tej samej ciszy. Nie powielamy mowy.
        ends.append(min(a + 0.20, b))
        starts.append(max(a, b - 0.15))
    if trailing:
        a, b = trailing[0]
        ends.append(min(a + 0.20, b))
    else:
        ends.append(min(duration, last + 0.20))
    return list(zip(starts, ends))


def write_clip(source, target, start, end):
    # Zachowaj próbki PCM i format wejściowy. Żadnych filtrów poza przycięciem.
    codec = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(source),
    ], text=True).strip()
    if not codec.startswith("pcm_"):
        raise ValueError(f"{source}: oczekiwano nagrania WAV z próbkami PCM")
    ffmpeg("-y", "-i", source, "-af", f"atrim=start={start:.4f}:end={end:.4f}",
           "-c:a", codec, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film", type=Path, help="folder filmu")
    parser.add_argument("--model", default="medium", help="model faster-whisper lub ścieżka do modelu")
    parser.add_argument("--tylko-ciecie", action="store_true", help="wytnij kwestie do ciete/ bez obróbki")
    parser.add_argument("--tylko-segment", action="append", help="nazwa z mapy, można powtórzyć")
    parser.add_argument("--podglad", action="store_true", help="wypisz granice bez zapisu WAV")
    parser.add_argument("--granice", nargs=3, action="append", default=[], metavar=("ID", "OD", "DO"),
                        help="użyj sprawdzonego przedziału w sekundach dla podanej kwestii")
    args = parser.parse_args()
    recording = args.film / "06-produkcja" / "nagranie"
    source_dir = recording / "nagrania"
    mapping = json.loads((source_dir / "segmenty.json").read_text(encoding="utf-8-sig"))
    selected = args.tylko_segment or list(mapping)
    if len(set(selected)) != len(selected) or any(
        name not in mapping or not re.fullmatch(r"[^./\\]+\.wav", name) for name in selected
    ):
        parser.error("Oczekiwano nazwy nienumerowanego WAV z mapy segmenty.json")
    ids = [line["id"] for name in selected for line in mapping[name]]
    if len(set(ids)) != len(ids) or any(not re.fullmatch(r"[A-Za-z0-9_-]+", id_) for id_ in ids):
        parser.error("Identyfikatory kwestii muszą być unikalnymi nazwami plików")
    try:
        overrides = {id_: (float(start), float(end)) for id_, start, end in args.granice}
    except ValueError:
        parser.error("Granice muszą być podane w sekundach")
    if overrides.keys() - set(ids) or len(overrides) != len(args.granice):
        parser.error("Granice muszą wskazywać różne kwestie w wybranych segmentach")
    if not (args.tylko_ciecie or args.podglad or args.granice):
        obrob_film(args.film, mapping, selected)
        return

    # Wykorzystaj istniejący cache HF. Ścieżka do pobranego modelu też jest obsługiwana.
    from faster_whisper import WhisperModel

    model = WhisperModel(args.model, device="cpu", compute_type="int8",
                         cpu_threads=min(8, os.cpu_count() or 1), local_files_only=True)
    planned = []
    for name in selected:
        source = source_dir / name
        lines = mapping[name]
        if not lines or any(not tokens(line["tekst"]) for line in lines):
            raise ValueError(f"{name}: mapa musi zawierać kwestie z tekstem")
        raw = ffmpeg("-i", source, "-ac", 1, "-ar", RATE, "-f", "f32le", "-")
        audio = np.frombuffer(raw.stdout, dtype="<f4")
        if len(audio) < FRAME:
            raise ValueError(f"{source}: nagranie jest puste lub za krótkie")
        segments, _ = model.transcribe(
            audio, language="pl", word_timestamps=True, vad_filter=True,
            condition_on_previous_text=False, beam_size=5,
        )
        words = [word for segment in segments for word in segment.words]
        if not words:
            raise ValueError(f"{source}: transkrypcja nie wykryła mowy")
        ranges, ratio = align(lines, words)
        pauses = quiet_intervals(audio)
        print(f"{name} | dopasowanie słów: {ratio:.1%}", flush=True)
        if args.podglad:
            print("Pauzy:", " ".join(f"{a:.2f}–{b:.2f}" for a, b in pauses if b - a >= 0.18), flush=True)
            print("Słowa:", " ".join(f"{w.word.strip()}@{w.start:.2f}–{w.end:.2f}" for w in words), flush=True)
        duration = len(audio) / RATE
        cuts = ([(0, 0)] * len(lines) if all(line["id"] in overrides for line in lines)
                else trim_ranges(ranges, pauses, duration))
        for line, (start, end), (first, last) in zip(lines, cuts, ranges):
            id_ = line["id"]
            start, end = overrides.get(id_, (start, end))
            if not 0 <= start < end <= duration:
                raise ValueError(f"{id_}: granice {start:.2f}–{end:.2f} s poza nagraniem")
            heard = "".join(w.word for w in words if start <= (w.start + w.end) / 2 <= end)
            print(f"{id_:>4}  {start:7.2f}–{end:7.2f} s  [{first:.2f}–{last:.2f}]  {heard.strip()}",
                  flush=True)
            if id_ not in overrides and (start > first + 0.30 or end < last - 0.30):
                message = f"{id_}: granice {start:.2f}–{end:.2f} s wymagają sprawdzenia"
                print(message, flush=True)
            planned.append((source, id_, start, end))
    if not args.podglad:
        target_dir = recording / "ciete"
        target_dir.mkdir(exist_ok=True)
        for source, id_, start, end in planned:
            write_clip(source, target_dir / f"{id_}.wav", start, end)


if __name__ == "__main__":
    main()
