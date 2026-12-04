"""obrazy/karty: proceduralne tła (gradient + kształty + opcjonalne hasło). Darmowe, stałe dla tego samego wejścia."""
import random
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from harness.util import font, read_json, write_json

PALETTES = [
    [(14, 22, 48), (32, 178, 170), (240, 240, 240)],
    [(40, 12, 50), (230, 80, 120), (255, 214, 10)],
    [(10, 36, 30), (90, 200, 120), (230, 250, 230)],
    [(50, 20, 10), (240, 130, 40), (255, 240, 200)],
    [(16, 16, 20), (120, 120, 255), (220, 220, 255)],
]


def card(sid: str, haslo: str, w: int, h: int, font_path: str) -> Image.Image:
    seed = zlib.crc32(sid.encode("utf-8"))
    rnd = random.Random(seed)
    dark, mid, light = PALETTES[seed % len(PALETTES)]
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    grad = np.array(dark, np.float32) * (1 - y) + np.array(mid, np.float32) * y * 0.55 + np.array(dark, np.float32) * y * 0.45
    img = Image.fromarray(np.broadcast_to(grad, (h, w, 3)).astype(np.uint8))
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(rnd.randint(4, 7)):
        r = rnd.randint(w // 8, w // 2)
        cx, cy = rnd.randint(0, w), rnd.randint(0, h)
        col = (light if rnd.random() < 0.3 else mid) + (rnd.randint(40, 110),)
        if rnd.random() < 0.6:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
        else:
            d.rounded_rectangle([cx - r, cy - r // 2, cx + r, cy + r // 2], radius=r // 5, fill=col)
    layer = layer.filter(ImageFilter.GaussianBlur(w / 90))
    img = Image.alpha_composite(img.convert("RGBA"), layer)
    if haslo:
        f = font(font_path, int(w * 0.13))
        d = ImageDraw.Draw(img)
        box = d.textbbox((0, 0), haslo, font=f)
        tw = box[2] - box[0]
        if tw > w * 0.85:
            f = font(font_path, int(w * 0.13 * w * 0.85 / tw))
            box = d.textbbox((0, 0), haslo, font=f)
            tw = box[2] - box[0]
        d.text(((w - tw) / 2, h * 0.33), haslo, font=f, fill=light + (255,), stroke_width=max(2, w // 200),
               stroke_fill=dark + (255,))
    return img.convert("RGB")


def run(ctx):
    sc = read_json(ctx.work / "scenariusz.json")
    k = float(ctx.cfg.get("oversize", 1.15))
    w, h = int(ctx.settings["width"] * k), int(ctx.settings["height"] * k)
    out = ctx.work / "obrazy"
    out.mkdir(exist_ok=True)
    font_path = ctx.all.get("montaz", {}).get("font", "")
    items = []
    for s in sc["sceny"]:
        p = out / f"{s['id']}.png"
        card(s["id"], (s.get("obraz") or {}).get("haslo", ""), w, h, font_path).save(p)
        items.append({"id": s["id"], "plik": f"obrazy/{p.name}"})
    write_json(ctx.work / "obrazy.json", {"obrazy": items})
