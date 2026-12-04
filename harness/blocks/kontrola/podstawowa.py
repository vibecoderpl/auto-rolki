"""kontrola/podstawowa: sprawdza gotową rolkę według reguł z [format]. Błąd zatrzymuje publikację.

Wyjście: kontrola.json {ok, bledy, ostrzezenia, liczby}.
"""
import re
import subprocess

from harness.util import ffprobe, need, read_json, write_json

EPS = 0.05


def loudness(p) -> float:
    r = subprocess.run([need("ffmpeg"), "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else float("nan")


def black(p, min_s: float) -> list:
    r = subprocess.run([need("ffmpeg"), "-hide_banner", "-nostats", "-i", str(p), "-vf",
                        f"blackdetect=d={min_s}:pix_th=0.08", "-an", "-f", "null", "-"], capture_output=True, text=True)
    return [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)]


def check(work, S, C) -> dict:
    err, warn = [], []
    mp4 = work / "rolka.mp4"
    m = read_json(work / "montaz.json")
    info = ffprobe(mp4)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    dur = float(info["format"]["duration"])
    num, den = v["r_frame_rate"].split("/")
    fps = float(num) / float(den)

    if (v["width"], v["height"]) != (S["width"], S["height"]):
        err.append(f"kadr {v['width']}x{v['height']}, ma być {S['width']}x{S['height']}")
    if abs(fps - S["fps"]) > 0.01:
        err.append(f"{fps:.2f} kl./s, ma być {S['fps']}")
    if not has_audio:
        err.append("brak dźwięku")
    lo, hi = S["length_s"]
    if not lo - EPS <= dur <= hi + EPS:
        err.append(f"długość {dur:.1f} s, ma być {lo}–{hi} s")
    slo, shi = S["shot_s"]
    for i, s in enumerate(m["ujecia"]):
        d = s["do"] - s["od"]
        top = shi + (S["end_after_speech_s"] if i == len(m["ujecia"]) - 1 else 0)  # ostatnie ujęcie trzyma puentę
        if d < slo - EPS or d > top + EPS:
            err.append(f"ujęcie {s['id']}: {d:.2f} s, ma być {slo}–{top:g} s")
    clo, chi = S["caption_words"]
    for c in m["napisy"]:
        n = len(c["slowa"])
        if n > chi:
            err.append(f"napis ma {n} słów (maks. {chi}): {' '.join(c['slowa'])}")
        elif n < clo:
            warn.append(f"napis ma {n} słów (min. {clo}): {' '.join(c['slowa'])}")
    first, last = m["mowa"]["pierwsze_slowo_s"], m["mowa"]["ostatnie_slowo_s"]
    if first > S["start_silence_s"] + EPS:
        err.append(f"cisza na starcie {first:.2f} s (maks. {S['start_silence_s']})")
    if dur - last > S["end_after_speech_s"] + EPS:
        err.append(f"koniec {dur - last:.2f} s po ostatnim słowie (maks. {S['end_after_speech_s']})")
    lufs = loudness(mp4)
    if not abs(lufs - S["loudness_lufs"]) <= C.get("loudness_tolerance", 2.0):
        err.append(f"głośność {lufs:.1f} LUFS, ma być {S['loudness_lufs']} ± {C.get('loudness_tolerance', 2.0)}")
    bl = black(mp4, C.get("black_min_s", 0.5))
    if bl:
        err.append(f"czarne klatki: {bl}")
    return {"ok": not err, "bledy": err, "ostrzezenia": warn,
            "liczby": {"dlugosc_s": round(dur, 2), "fps": fps, "kadr": f"{v['width']}x{v['height']}",
                       "ujecia": len(m["ujecia"]), "lufs": round(lufs, 1),
                       "sredni_odstep_zmian_s": round(dur / max(len(m["ujecia"]), 1), 2)}}


def run(ctx):
    rep = check(ctx.work, ctx.settings, ctx.cfg)
    write_json(ctx.work / "kontrola.json", rep)
    for w in rep["ostrzezenia"]:
        print("  uwaga:", w)
    for e in rep["bledy"]:
        print("  BŁĄD:", e)
    if not rep["ok"]:
        raise SystemExit(f"Kontrola nie przeszła ({len(rep['bledy'])} błędów). Szczegóły: {ctx.work / 'kontrola.json'}")
