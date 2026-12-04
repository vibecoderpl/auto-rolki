"""montaz/prosty: jedna scena = jedno ujęcie z płynnym ruchem kamery, napisy 3–6 słów, przenikanie między obrazami.

Wejście: scenariusz.json, obrazy.json, glos.json. Wyjście: rolka.mp4, montaz.json.
"""
import math
import subprocess
import zlib

import numpy as np
from PIL import Image, ImageDraw

from harness.util import SR, font, need, read_json, read_wav, write_json, write_wav


def ease(u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def chunks(words: list, lo: int, hi: int) -> list:
    if len(words) <= hi:
        return [words]
    n = math.ceil(len(words) / hi)
    size = math.ceil(len(words) / n)
    return [words[i:i + size] for i in range(0, len(words), size)]


class Captions:
    def __init__(self, w, h, cfg):
        self.w, self.h = w, h
        self.font = font(cfg.get("font", ""), int(cfg.get("font_size", 76) * w / 1080))
        self.accent = tuple(cfg.get("accent", [255, 214, 10]))
        self.cache = {}

    def image(self, words: list, active: int) -> Image.Image:
        key = (tuple(words), active)
        if key in self.cache:
            return self.cache[key]
        img = Image.new("RGBA", (self.w, self.h // 3), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        space = d.textlength(" ", font=self.font)
        lines, line, width = [], [], 0.0
        for i, w in enumerate(words):
            lw = d.textlength(w, font=self.font)
            if line and width + space + lw > self.w * 0.86:
                lines.append(line)
                line, width = [], 0.0
            line.append((i, w, lw))
            width += (space if len(line) > 1 else 0) + lw
        lines.append(line)
        asc, desc = self.font.getmetrics()
        lh = int((asc + desc) * 1.12)
        stroke = max(2, self.w // 120)
        for li, ln in enumerate(lines):
            total = sum(x[2] for x in ln) + space * (len(ln) - 1)
            x = (self.w - total) / 2
            for i, w, lw in ln:
                col = self.accent if i == active else (255, 255, 255)
                d.text((x, 10 + li * lh), w, font=self.font, fill=col + (255,), stroke_width=stroke, stroke_fill=(10, 10, 10, 255))
                x += lw + space
        self.cache[key] = img
        return img


def run(ctx):
    S, C = ctx.settings, ctx.cfg
    W, H, FPS = int(S["width"]), int(S["height"]), int(S["fps"])
    sc = read_json(ctx.work / "scenariusz.json")
    imgs = {o["id"]: o["plik"] for o in read_json(ctx.work / "obrazy.json")["obrazy"]}
    voice = {g["id"]: g for g in read_json(ctx.work / "glos.json")["sceny"]}
    lo, hi = S["caption_words"]

    shots, caps, audio, t = [], [], [], 0.0
    for s in sc["sceny"]:
        g = voice[s["id"]]
        shots.append({"id": s["id"], "od": round(t, 3), "do": round(t + g["dlugosc_s"], 3)})
        x = read_wav(ctx.work / g["plik"])
        audio.append((t, x))
        words = [dict(w, t0=w["t0"] + t, t1=w["t1"] + t) for w in g["slowa"]]
        groups = chunks(words, lo, hi)
        for gi, grp in enumerate(groups):
            end = groups[gi + 1][0]["t0"] if gi + 1 < len(groups) else t + g["dlugosc_s"]
            caps.append({"od": round(grp[0]["t0"], 3), "do": round(end, 3), "slowa": grp})
        t += g["dlugosc_s"]
    total = t + float(C.get("tail_s", 0.6))
    shots[-1]["do"] = round(total, 3)
    caps[-1]["do"] = round(min(caps[-1]["do"] + 0.4, total), 3)
    all_words = [w for c in caps for w in c["slowa"]]

    track = np.zeros(int(total * SR) + SR, np.float32)
    for t0, x in audio:
        i = int(t0 * SR)
        track[i:i + len(x)] += x[: len(track) - i]
    track = track[: int(total * SR)]
    write_wav(ctx.work / "audio.wav", track)

    pics = {}
    def pic(sid):
        if sid not in pics:
            pics[sid] = Image.open(ctx.work / imgs[sid]).convert("RGB")
        return pics[sid]

    def frame_of(shot, tt):
        im = pic(shot["id"])
        iw, ih = im.size
        seed = zlib.crc32(shot["id"].encode("utf-8"))
        zoom_in = seed % 2 == 0
        u = ease((tt - shot["od"]) / max(shot["do"] - shot["od"], 1e-3))
        k = iw / W
        s = 1.0 + (k - 1.0) * (u if zoom_in else 1 - u)          # 1 = cały obraz, k = 1:1
        cw, ch = iw / s, ih / s
        dx = ((seed >> 3) % 3 - 1) * (iw - cw) / 2 * (u - 0.5)    # lekki przesuw w bok
        x0 = (iw - cw) / 2 + dx
        y0 = (ih - ch) / 2
        return im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))

    cap = Captions(W, H, C)
    xf = float(C.get("crossfade_s", 0.3))
    enc = str(C.get("encoder", "libx264"))
    cmd = [need("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", str(ctx.work / "audio.wav")]
    music = C.get("music", "")
    if music:
        cmd += ["-stream_loop", "-1", "-i", music]
        af = f"[2:a]volume={C.get('music_db', -20)}dB[m];[1:a][m]amix=inputs=2:duration=first:normalize=0,"
    else:
        af = "[1:a]"
    af += f"loudnorm=I={S['loudness_lufs']}:TP=-1.5:LRA=11,aresample={SR}[a]"
    cmd += ["-filter_complex", af, "-map", "0:v", "-map", "[a]", "-c:v", enc]
    if enc == "libx264":
        cmd += ["-crf", str(C.get("crf", 20)), "-preset", "medium"]
    cmd += ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart",
            str(ctx.work / "rolka.mp4")]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(round(total * FPS))
    si = ci = 0
    try:
        for f in range(n):
            tt = f / FPS
            while si + 1 < len(shots) and tt >= shots[si + 1]["od"]:
                si += 1
            fr = frame_of(shots[si], tt)
            if si > 0 and tt - shots[si]["od"] < xf:
                prev = frame_of(shots[si - 1], tt)
                fr = Image.blend(prev, fr, ease((tt - shots[si]["od"]) / xf))
            while ci + 1 < len(caps) and tt >= caps[ci + 1]["od"]:
                ci += 1
            c = caps[ci]
            if c["od"] <= tt < c["do"]:
                active = max([i for i, w in enumerate(c["slowa"]) if w["t0"] <= tt] or [0])
                ci_img = cap.image([w["w"] for w in c["slowa"]], active)
                fr.paste(ci_img, (0, int(H * 0.64)), ci_img)
            proc.stdin.write(fr.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait():
            raise SystemExit("ffmpeg nie złożył rolki (sprawdź encoder w [montaz])")

    write_json(ctx.work / "montaz.json", {
        "dlugosc_s": round(total, 3), "fps": FPS, "ujecia": shots,
        "napisy": [{"od": c["od"], "do": c["do"], "slowa": [w["w"] for w in c["slowa"]]} for c in caps],
        "mowa": {"pierwsze_slowo_s": all_words[0]["t0"], "ostatnie_slowo_s": all_words[-1]["t1"]},
    })
