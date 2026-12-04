"""Wspólne drobiazgi pobierania z YouTube bez logowania i cookies (przegląd GTA 6, 28.11).
Losowe przerwy między pobraniami i rozpoznanie blokady (429, „Sign in to confirm”, IpBlocked)."""
import os
import random
import re
import time

DOMYSLNA_PRZERWA = (6.0, 14.0)  # sekundy, losowo z tego przedziału przed KAŻDYM pobraniem (też pierwszym)
_BLOKADA = re.compile(r"IpBlocked|RequestBlocked|\b429\b|Too Many Requests|Sign in to confirm|confirm you.{0,10}not a bot|not a bot", re.I)


def parsuj_przerwe(tekst):
    """'6-14' -> (6.0, 14.0); '10' -> (10.0, 10.0). Błąd -> ValueError."""
    czesci = [float(x) for x in str(tekst).replace(",", ".").split("-")]
    if len(czesci) == 1:
        czesci = czesci * 2
    if len(czesci) != 2 or czesci[0] < 0 or czesci[1] < czesci[0]:
        raise ValueError(f"przerwa „{tekst}”: oczekiwane MIN-MAX w sekundach, np. 6-14")
    return czesci[0], czesci[1]


def przerwa_z_ustawien(flaga=None):
    """Flaga --przerwa ma pierwszeństwo, potem env TRANSKRYPT_PRZERWA ('6-14' albo '8'), potem domyślna."""
    zrodlo = flaga or os.environ.get("TRANSKRYPT_PRZERWA")
    return parsuj_przerwe(zrodlo) if zrodlo else DOMYSLNA_PRZERWA


def losowa_przerwa(przedzial, rng=random):
    return rng.uniform(*przedzial)


def czekaj(przedzial, spij=time.sleep, rng=random):
    s = losowa_przerwa(przedzial, rng)
    spij(s)
    return s


def czy_blokada(*teksty):
    """True, gdy nazwa wyjątku albo komunikat wygląda na blokadę YouTube."""
    return any(_BLOKADA.search(str(t) or "") for t in teksty)
