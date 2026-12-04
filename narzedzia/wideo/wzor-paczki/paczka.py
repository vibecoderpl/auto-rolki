"""PRZYKŁAD z jednego filmu (tytuły i opis do podmiany). Skopiuj do <film>/07-publikacja obok swojego miniatury_*.py.
Buduje JSON, opis do skopiowania i dane strony oceny filmu."""

import json
import re

from miniatury_v10 import KONCEPTY, PODGLADY, STYL, WYNIK


PRODUKCJA = WYNIK.parent / "06-produkcja"
RAPORT_FILMU = PRODUKCJA / "raport-film.md"
OS_FILMU = PRODUKCJA / "test" / "film-os.json"
NAZWY = [
    "Wstęp",
    "Pies z laboratorium",
    "Wyścig",
    "Wielkie show",
    "Rok pierwszy i co dalej",
]
TYTULY = [
    "Chińskie roboty. Co potrafi humanoid za około 17 tys. zł?",
    "Chińskie roboty. Dlaczego prezes pozwolił kopnąć się własnemu robotowi?",
    "Chińskie roboty. Jak z laboratorium trafiły na ring?",
    "Chińskie roboty. Po co wysyłać humanoida na półmaraton?",
    "Chińskie roboty. Co mówi cennik o wyścigu z USA?",
    "Chińskie roboty. Jak z tańca w telewizji zrobiło się kung-fu?",
    "Chińskie roboty. Co potrafi mały humanoid za około 5,5 tys. zł?",
    "Unitree. Co dostajesz, gdy robot-pies kosztuje około 5,5 tys. zł?",
    "Unitree. Jak humanoid zrobił salto bez hydrauliki?",
    "Unitree. Jak pies sterowany padem zaprowadził firmę na giełdę?",
    "Unitree. Co się dzieje, gdy roboty boksują o złoty pas?",
    "Unitree. Skąd się wziął humanoid w cenie używanego auta?",
    "Unitree. Co zobaczyła widownia, gdy humanoidy wyszły na scenę?",
]
WSTEP = (
    "Chińskie roboty robią salta i walczą w ringu. Jaka jest cena humanoida Unitree R1 AIR "
    "i co potrafi maszyna wyceniona w Chinach na około 17 tys. zł?"
)
HISTORIA = (
    "Zaczynamy od psa sterowanego padem, zbudowanego w szanghajskim laboratorium. "
    "Potem sprawdzamy, jak Unitree doszło do humanoidów i dlaczego prezes EngineAI pozwolił "
    "kopnąć się własnemu robotowi. W chińskich cenach wyjściowych około 5,5 tys. zł wystarcza "
    "na małego humanoida Noetix Bumi albo na robota-psa Unitree Go2. Po drodze odwiedzamy "
    "telewizyjną galę, ring i igrzyska robotów."
)
HASHTAGI = "#roboty #Chiny #Unitree #humanoid #robotyka"
TAGI = [
    "chińskie roboty", "roboty w Chinach", "Unitree", "Unitree Robotics", "Unitree R1 AIR",
    "Unitree H1", "Unitree G1", "Unitree Go2", "robot pies", "humanoid", "robot humanoidalny",
    "cena humanoida", "Noetix Bumi", "EngineAI T800", "boks robotów", "igrzyska robotów", "robotyka",
]


def czasy():
    if not RAPORT_FILMU.is_file():
        return [0, None, None, None, None], None
    # Oś zapisuje początki w montażu testowym, którego dotyczy raport.
    os_filmu = json.loads(OS_FILMU.read_text(encoding="utf-8-sig"))
    starty = {nazwa: int(start) for nazwa, start, _ in os_filmu["czesci"]}
    return [0, *(starty[k] for k in ("rozdz. 1", "rozdz. 2a", "rozdz. 3", "rozdz. 4"))], os_filmu["dlugosc"]


def muzyka():
    plik = PRODUKCJA / "muzyka" / "wybor.json"
    wpisy = json.loads(plik.read_text(encoding="utf-8-sig"))["rozdzialy"]
    utwory = []
    for wpis in wpisy:
        autor = wpis["autor"]
        nazwa = wpis["plik"].removesuffix(".mp3")
        tytul = nazwa.removesuffix(f" - {autor}")
        utwory.append(wpis.get("atrybucja") or f"„{tytul}” — {autor}")
    return "Muzyka (YouTube Audio Library)\n" + "\n".join(dict.fromkeys(utwory))


def dane():
    starty, dlugosc = czasy()
    znaczniki = ["[CZAS]" if s is None else f"{s // 60}:{s % 60:02d}" for s in starty]
    rozdzialy = "\n".join(f"{znacznik} {nazwa}" for znacznik, nazwa in zip(znaczniki, NAZWY, strict=True))
    return {
        "tytul": TYTULY[0],
        "tytuly_inne": TYTULY[1:],
        "opis": f"{WSTEP}\n\n\n{HISTORIA}\n\n{rozdzialy}\n\n{HASHTAGI}",
        "tagi": TAGI,
        "kategoria": "Nauka i technika",
        "jezyk": "pl",
        "dla_dzieci": False,
        "zmienione_tresci": False,
        "widocznosc_start": "prywatny",
        "czasy_rozdzialow_s": starty,
        "dlugosc_s": dlugosc,
        "miniatury_test": [],
        "miniatury": {
            k: {
                "haslo": list(m.wiersze),
                "styl": STYL,
                "tytul": TYTULY[m.tytul],
                "podpis": " · ".join(filter(None, (f"Unitree {m.robot}", m.osoba, m.tlo))),
                "para": None,
                "pora": "ciemna",
                "tlo": m.tlo,
            }
            for k, m in KONCEPTY.items()
        },
    }


def markdown(p):
    inne = "\n".join(f"- {t}" for t in p["tytuly_inne"])
    karty = "\n".join(
        f'- {k} · {" / ".join(m["haslo"])} · {m["podpis"]}' for k, m in p["miniatury"].items()
    )
    return (
        f'# Paczka publikacji filmu „Roboty w Chinach”\n\n## Tytuł główny\n\n{p["tytul"]}\n\n'
        f'## Pozostałe tytuły\n\n{inne}\n\n## Opis YouTube\n\n```text\n{p["opis"]}\n```\n\n'
        f'## Tagi\n\n{", ".join(p["tagi"])}\n\n## Ustawienia\n\n'
        'Polski · Nauka i technika · Nie dla dzieci · Wykorzystanie AI „Nie” · Start prywatny\n\n'
        f'## Miniaturki\n\n{karty}\n'
    )


def zbuduj():
    p = dane()
    brak = [
        folder / f"miniatura_{k}.jpg"
        for k in p["miniatury"]
        for folder in (WYNIK, PODGLADY)
        if not (folder / f"miniatura_{k}.jpg").is_file()
    ]
    if brak:
        raise FileNotFoundError("Brak JPEG: " + ", ".join(str(plik.relative_to(WYNIK)) for plik in brak))
    tekst = json.dumps(p, ensure_ascii=False, indent=2)
    strona = WYNIK / "ocena.html"
    html = strona.read_text(encoding="utf-8")
    wzor = r'(<script type="application/json" id="paczka">).*?(</script>)'
    html, liczba = re.subn(
        wzor, lambda m: m[1] + "\n" + tekst.replace("<", r"\u003c") + "\n" + m[2], html, flags=re.S
    )
    if liczba != 1:
        raise ValueError("Strona oceny musi mieć jedno pole danych paczki")
    (WYNIK / "paczka.json").write_text(tekst + "\n", encoding="utf-8")
    (WYNIK / "paczka.md").write_text(markdown(p), encoding="utf-8")
    strona.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    zbuduj()
