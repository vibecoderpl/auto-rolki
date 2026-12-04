"""Czcionki bez ścieżek na sztywno.

sciezka("georgia.ttf") szuka pliku kolejno w: $WIDEO_FONTY, czcionkach systemu (Windows, Linux, Mac).
Gdy go nie ma, bierze zamiennik z ZAMIENNIKI (DejaVu jest prawie wszędzie). Własne czcionki: ustaw WIDEO_FONTY.
"""
import os
from pathlib import Path

KATALOGI = [os.environ.get("WIDEO_FONTY", ""), os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"),
            "/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts"), os.path.expanduser("~/Library/Fonts"),
            "/Library/Fonts", "/System/Library/Fonts"]
ZAMIENNIKI = {
    "georgia.ttf": "DejaVuSerif.ttf", "georgiab.ttf": "DejaVuSerif-Bold.ttf",
    "segoeui.ttf": "DejaVuSans.ttf", "seguisb.ttf": "DejaVuSans-Bold.ttf", "seguibl.ttf": "DejaVuSans-Bold.ttf",
    "segoepr.ttf": "DejaVuSans-Oblique.ttf", "ariblk.ttf": "DejaVuSans-Bold.ttf", "consola.ttf": "DejaVuSansMono.ttf",
    "arialbd.ttf": "DejaVuSans-Bold.ttf",
}


def _znajdz(nazwa):
    for k in KATALOGI:
        if not k or not os.path.isdir(k):
            continue
        p = Path(k) / nazwa
        if p.exists():
            return str(p)
        for q in Path(k).rglob(nazwa):
            return str(q)
    return None


def sciezka(nazwa: str) -> str:
    p = _znajdz(nazwa) or (_znajdz(ZAMIENNIKI[nazwa]) if nazwa in ZAMIENNIKI else None)
    if not p:
        raise FileNotFoundError(f"Brak czcionki {nazwa} i jej zamiennika. Ustaw WIDEO_FONTY na folder z .ttf.")
    return p
