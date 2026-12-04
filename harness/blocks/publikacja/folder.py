"""publikacja/folder: eksport gotowej rolki i opisu do folderu. Niczego nie wrzuca do internetu.

Wrzucanie na platformy to osobny klocek, który uruchamiasz świadomie (zawsze po Twojej akceptacji).
"""
import re
import shutil
import unicodedata

from harness.util import read_json


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.replace("ł", "l").replace("Ł", "L")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "rolka"


def run(ctx):
    k = read_json(ctx.work / "kontrola.json")
    if not k["ok"]:
        raise SystemExit("Kontrola nie przeszła, nie eksportuję.")
    sc = read_json(ctx.work / "scenariusz.json")
    out = ctx.work / ctx.cfg.get("out", "wynik")
    out.mkdir(exist_ok=True)
    name = slug(sc["tytul"])
    shutil.copyfile(ctx.work / "rolka.mp4", out / f"{name}.mp4")
    tags = " ".join("#" + t.lstrip("#") for t in sc.get("tagi", []))
    (out / f"{name}.txt").write_text(f"{sc['tytul']}\n\n{sc.get('opis', '')}\n\n{tags}\n", encoding="utf-8", newline="\n")
    print(f"  gotowe: {out / (name + '.mp4')}")
