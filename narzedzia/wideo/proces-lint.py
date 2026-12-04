#!/usr/bin/env python3
"""Kontrola procesów w vaulcie: procesy wideo (baza + wyjątki) oraz proces parku (--park).

Procesy wideo (domyślnie i --hook):
  1. proces formatu ma `requires: wN` = `version: wN` części wspólnej i nagłówek „Wymaga części wspólnej wN”;
  2. każde „patrz Wn” / „Zastępuje Wn” wskazuje istniejącą zasadę Wn;
  3. proces formatu ma sekcję „## Wyjątki od części wspólnej”;
  4. żadne zdanie nie jest skopiowane między częścią wspólną a procesem formatu (podobieństwo >= 0.85).

Proces Twardowsky Park (--park <folder>, pliki proces-westloop*.md):
  1. plik główny proces-westloop.md nie ma numerowanych kroków;
  2. każdy link [[...]] wskazuje istniejący plik w folderze lub w vaulcie;
  3. w mapie łańcucha każde „Oddaje: X → Y” ma pasujące „Dostaje: X od <część>” u Y;
  4. wszystkie pliki mają tę samą wersję `version` we frontmatter;
  5. żadne zdanie dłuższe niż 8 słów nie powtarza się w dwóch plikach;
  6. odwołania typu „testy krok N” lub „Zasoby wspólne ZN” wskazują istniejący punkt.

Użycie:  python proces-lint.py                -> raport procesów wideo, kod 1 przy błędach
         python proces-lint.py --park <dir>   -> raport procesu parku, kod 1 przy błędach
         python proces-lint.py --hook         -> tryb hooka Claude Code (PostToolUse):
                                                 stan osobny na sesję (session_id),
                                                 błędy na stderr + kod 2 (Claude je widzi).
"""
import difflib, glob, hashlib, json, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR = os.environ.get("PROCESY_DIR", os.path.join(REPO, "procesy", "wideo"))
BAZA = os.path.join(DIR, "proces-wideo-wspolny.md")
STATE_DIR_DOMYSLNY = os.path.join(os.path.expanduser("~"), ".claude", "proces-lint-state")
PROG = 0.85
MIN_SLOW = 8

_PL_MAPA = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzacelnoszz")
_AKTORZY_ZEWNETRZNI = {
    "kierownik parku",
    "kierownika parku",
    "właściciel",
    "właściciela",
    "wlasciciel",
    "wlasciciela",
    "gracz",
    "gracza",
}
_NUM_SPEC = r"\d+(?:\s*[–-]\s*\d+)?(?:\s*(?:,\s*|i\s+)\d+(?:\s*[–-]\s*\d+)?)*"
_Z_SPEC = r"Z\d+(?:\s*[–-]\s*Z?\d+)?(?:\s*(?:,\s*|i\s+)Z\d+(?:\s*[–-]\s*Z?\d+)?)*"


def czytaj(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def frontmatter(s):
    m = re.match(r"---\n(.*?)\n---\n", s, re.S)
    d = {}
    if m:
        for l in m.group(1).split("\n"):
            if ":" in l and not l.startswith(" "):
                k, v = l.split(":", 1)
                d[k.strip()] = v.strip()
    return d


def zdania(s):
    s = re.sub(r"^---\n.*?\n---\n", "", s, flags=re.S)
    s = re.sub(r"`[^`]*`|\[\[[^\]]*\]\]|[*_>#|]", " ", s)
    out = []
    for kaw in re.split(r"(?<=[.!?…])\s+|\n", s):
        z = re.sub(r"\s+", " ", kaw).strip(" -–.:;,").lower()
        if len(z.split()) >= MIN_SLOW:
            out.append(z)
    return out


def sekcja_wyjatkow(s):
    """Linie sekcji „## Wyjątki od części wspólnej” aż do pierwszej linii, która nie jest punktem listy ani „Brak.”."""
    k = s.find("## Wyjątki od części wspólnej")
    if k < 0:
        return []
    out = []
    for l in s[k:].split("\n")[1:]:
        t = l.strip()
        if not t:
            continue
        if l.startswith("-") or l.startswith("  ") or t.startswith("Brak"):
            out.append(t)
        else:
            break
    return out


def pliki_formatow():
    out = []
    for p in sorted(glob.glob(os.path.join(DIR, "proces-*.md"))):
        if os.path.abspath(p) == os.path.abspath(BAZA):
            continue
        if "requires:" in czytaj(p)[:800]:
            out.append(p)
    return out


def kontrola():
    bledy = []
    if not os.path.exists(BAZA):
        return [f"brak części wspólnej: {BAZA}"]
    baza = czytaj(BAZA)
    wersja = frontmatter(baza).get("version", "")
    if not re.fullmatch(r"w\d+", wersja):
        bledy.append(f"część wspólna: brak `version: wN` we frontmatter (jest: {wersja!r})")
    if f"# Proces wideo – część wspólna ({wersja})" not in baza:
        bledy.append(f"część wspólna: tytuł nie zgadza się z wersją {wersja} (powinno być „część wspólna ({wersja})”)")
    zasady = set(re.findall(r"^## (W\d+)\.", baza, re.M))
    zd_baza = zdania(baza)
    wszystkie = [(BAZA, baza)] + [(p, czytaj(p)) for p in pliki_formatow()]
    for p, s in wszystkie:
        nazwa = os.path.basename(p)
        for ref in re.findall(r"(?:patrz|Zastępuje|zastępuje)\s+((?:W\d+(?:,\s*)?)+)", s):
            for w in re.findall(r"W\d+", ref):
                if w not in zasady:
                    bledy.append(f"{nazwa}: odwołanie do {w}, a takiej zasady nie ma w części wspólnej")
        if p == BAZA:
            continue
        fm = frontmatter(s)
        if fm.get("requires") != wersja:
            bledy.append(f"{nazwa}: `requires: {fm.get('requires')}`, a część wspólna to {wersja}; sprawdź, czy format nie potrzebuje wyjątku, i podnieś wersję")
        if f"Wymaga części wspólnej {wersja}" not in s:
            bledy.append(f"{nazwa}: brak nagłówka „Wymaga części wspólnej {wersja}”")
        if "## Wyjątki od części wspólnej" not in s:
            bledy.append(f"{nazwa}: brak sekcji „## Wyjątki od części wspólnej”")
        for l in sekcja_wyjatkow(s):
            if l.startswith("-") and not re.search(r"Zastępuje W\d+", l):
                bledy.append(f"{nazwa}: wyjątek bez numeru zasady (ma być „Zastępuje Wn: …”): {l[:80]}")
        for z in zdania(s):
            for zb in zd_baza:
                if abs(len(z) - len(zb)) > 0.3 * max(len(z), len(zb)):
                    continue
                if difflib.SequenceMatcher(None, z, zb).ratio() >= PROG:
                    bledy.append(f"{nazwa}: zdanie skopiowane z części wspólnej (zamiast „patrz Wn”): „{z[:90]}”")
                    break
    # zdania skopiowane między procesami formatów: wspólne → do bazy, inaczej odsyłacz
    szablon = ("części wspólnej", "wyjątki z numerem", "jak zmieniać")  # celowo ten sam nagłówek w każdym formacie
    formaty = [(os.path.basename(p), [z for z in zdania(s) if not any(t in z for t in szablon)])
               for p, s in wszystkie if p != BAZA]
    for i in range(len(formaty)):
        for j in range(i + 1, len(formaty)):
            (na, za), (nb, zb_) = formaty[i], formaty[j]
            for z in za:
                for x in zb_:
                    if abs(len(z) - len(x)) > 0.3 * max(len(z), len(x)):
                        continue
                    if difflib.SequenceMatcher(None, z, x).ratio() >= PROG:
                        bledy.append(f"{na} i {nb}: to samo zdanie w dwóch formatach (wspólne → do bazy, inaczej odsyłacz): „{z[:90]}”")
                        break
    return bledy


# --- Kontrola procesu Twardowsky Park (--park <folder>) ---


def bez_polskich(s):
    return s.translate(_PL_MAPA).lower()


def _bez_frontmatter(s):
    m = re.match(r"---\n.*?\n---\n", s, re.S)
    if m:
        return s[m.end():], s[:m.end()].count("\n")
    return s, 0


def _linie_bez_kodu(s):
    """Zwraca pary (numer_linii_1based, linia) bez frontmatter i bloków kodu ```."""
    tresc, offset = _bez_frontmatter(s)
    w_kodzie = False
    out = []
    for idx, linia in enumerate(tresc.split("\n"), start=offset + 1):
        if linia.strip().startswith("```"):
            w_kodzie = not w_kodzie
            continue
        if not w_kodzie:
            out.append((idx, linia))
    return out


def _indeks_plikow(katalog):
    nazwy = set()
    sciezki = set()
    if not katalog or not os.path.isdir(katalog):
        return nazwy, sciezki
    for root, dirs, files in os.walk(katalog):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            low = f.lower()
            stem, _ = os.path.splitext(low)
            nazwy.add(low)
            nazwy.add(stem)
            rel = os.path.relpath(os.path.join(root, f), katalog).replace("\\", "/").lower()
            sciezki.add(rel)
            rel_stem, _ = os.path.splitext(rel)
            sciezki.add(rel_stem)
    return nazwy, sciezki


def _link_istnieje(raw_link, indeks_lokalny, indeks_vault):
    cel = raw_link.split("|", 1)[0].split("#", 1)[0].strip()
    if not cel:
        return True
    norm = cel.replace("\\", "/").lstrip("/").lower()
    kandydaci = (norm, norm + ".md") if not norm.endswith(".md") else (norm,)
    for nazwy, sciezki in (indeks_lokalny, indeks_vault):
        if "/" in norm:
            for k in kandydaci:
                if k in sciezki or any(s.endswith("/" + k) for s in sciezki):
                    return True
        else:
            for k in kandydaci:
                if k in nazwy:
                    return True
    return False


def _usun_nawiasy(s):
    prev = None
    while prev != s:
        prev = s
        s = re.sub(r"\([^()]*\)", "", s)
    return s


def _wyciagnij_cytaty(s):
    out = []
    for m in re.finditer(r'„([^”]+)”|"([^"]+)"', s):
        val = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
        if val:
            out.append(val)
    return out


def _sprawdz_mape(tekst, nazwa_glownego):
    bledy = []
    m_mapa = re.search(r"^## Mapa łańcucha[^\n]*\n(.*?)(?=^## |\Z)", tekst, re.M | re.S)
    if not m_mapa:
        return [f"{nazwa_glownego}: brak sekcji „## Mapa łańcucha”"]
    sekcja = m_mapa.group(1)
    czesci = {}
    kolejnosc = []
    naglowki = list(re.finditer(r"^###\s+\d+[a-z]?\.\s+(.+?)\s*$", sekcja, re.M))
    for idx, hm in enumerate(naglowki):
        nazwa_wysw = hm.group(1).strip()
        klucz = nazwa_wysw.lower()
        start = hm.end()
        end = naglowki[idx + 1].start() if idx + 1 < len(naglowki) else len(sekcja)
        blok = sekcja[start:end]
        czesci[klucz] = {"name": nazwa_wysw, "blok": blok, "oddaje": [], "dostaje": set()}
        kolejnosc.append(klucz)

    for klucz in kolejnosc:
        info = czesci[klucz]
        linie = info["blok"].split("\n")
        i = 0
        while i < len(linie):
            l = linie[i]
            m_odd = re.match(r"^\s*-\s*(?:\*\*)?Oddaje:(?:\*\*)?\s*(.*)$", l)
            m_dos = re.match(r"^\s*-\s*(?:\*\*)?Dostaje:(?:\*\*)?\s*(.*)$", l)
            if m_odd:
                linie_bloku = [m_odd.group(1)]
                i += 1
                while i < len(linie) and (linie[i].startswith("  ") or linie[i].startswith("\t")):
                    linie_bloku.append(linie[i])
                    i += 1
                for lin in linie_bloku:
                    lin_bez = _usun_nawiasy(lin)
                    for klauzula in lin_bez.split(";"):
                        klauzula = klauzula.strip().rstrip(".")
                        if not klauzula:
                            continue
                        if "→" not in klauzula and "->" not in klauzula:
                            continue
                        lewa, prawa = re.split(r"→|->", klauzula, maxsplit=1)
                        przedmioty = _wyciagnij_cytaty(lewa)
                        prawa_cz = prawa.strip().rstrip(".")
                        if prawa_cz.lower() in czesci or prawa_cz.lower() in _AKTORZY_ZEWNETRZNI:
                            odbiorcy = [prawa_cz]
                        else:
                            odbiorcy = [
                                o.strip().rstrip(".")
                                for o in re.split(r",|\bi\b", prawa_cz)
                                if o.strip().rstrip(".")
                            ]
                        if not przedmioty:
                            bledy.append(
                                f"{nazwa_glownego}: mapa łańcucha ({info['name']}): w „Oddaje” brak nazwy w cudzysłowie przed „→”: „{klauzula[:80]}”"
                            )
                            continue
                        for przedmiot in przedmioty:
                            for odbiorca in odbiorcy:
                                info["oddaje"].append((przedmiot, odbiorca))
            elif m_dos:
                linie_bloku = [m_dos.group(1)]
                i += 1
                while i < len(linie) and (linie[i].startswith("  ") or linie[i].startswith("\t")):
                    linie_bloku.append(linie[i])
                    i += 1
                for lin in linie_bloku:
                    lin = re.sub(r"^\s*-\s*(?:\*\*)?(?:format|dane):(?:\*\*)?\s*", "", lin, flags=re.I)
                    lin_bez = _usun_nawiasy(lin)
                    for klauzula in lin_bez.split(";"):
                        klauzula = klauzula.strip().rstrip(".")
                        if not klauzula:
                            continue
                        for m_seg in re.finditer(
                            r'((?:(?:„[^”]+”|"[^"]+")(?:\s*(?:,|i)\s*)?)+)\s+od\s+([^;,.]+)',
                            klauzula,
                        ):
                            nadawca = m_seg.group(2).strip().rstrip(".").lower()
                            for przedmiot in _wyciagnij_cytaty(m_seg.group(1)):
                                info["dostaje"].add((przedmiot, nadawca))
            else:
                i += 1

    oddaje_zbior = {}
    for klucz in kolejnosc:
        info = czesci[klucz]
        oddaje_zbior[klucz] = {(p, o.lower()) for p, o in info["oddaje"]}

    for klucz in kolejnosc:
        info = czesci[klucz]
        for przedmiot, odbiorca in info["oddaje"]:
            odb_klucz = odbiorca.lower()
            if odb_klucz in _AKTORZY_ZEWNETRZNI:
                continue
            if odb_klucz not in czesci:
                bledy.append(
                    f"{nazwa_glownego}: mapa łańcucha ({info['name']}): „Oddaje: „{przedmiot}” → {odbiorca}”, ale w mapie nie ma części „{odbiorca}”"
                )
                continue
            if (przedmiot, klucz) not in czesci[odb_klucz]["dostaje"]:
                bledy.append(
                    f"{nazwa_glownego}: mapa łańcucha ({info['name']} → {czesci[odb_klucz]['name']}): „Oddaje: „{przedmiot}”” bez pasującego „Dostaje: „{przedmiot}” od {klucz}”"
                )

    for klucz in kolejnosc:
        info = czesci[klucz]
        for przedmiot, nadawca in sorted(info["dostaje"]):
            if nadawca in czesci and (przedmiot, klucz) not in oddaje_zbior[nadawca]:
                bledy.append(
                    f"{nazwa_glownego}: mapa łańcucha ({info['name']}): „Dostaje: „{przedmiot}” od {nadawca}”, ale w „Oddaje” części {czesci[nadawca]['name']} brak „{przedmiot}” → {klucz}"
                )

    return bledy


def _zbierz_zasoby(tekst):
    m = re.search(r"^## Zasoby wspólne[^\n]*\n(.*?)(?=^## |\Z)", tekst, re.M | re.S)
    if not m:
        return set()
    return set(re.findall(r"^\s*(?:-\s+)?(?:\*\*)?(Z\d+)\.", m.group(1), re.M))


def _zbierz_kroki(pliki_tresc, nazwa_glownego):
    kroki = {}
    nazwy_wysw = {}
    for nazwa, tresc in pliki_tresc:
        if nazwa == nazwa_glownego:
            continue
        m_suf = re.match(r"^proces-westloop-(.+)\.md$", nazwa, re.I)
        if not m_suf:
            continue
        suf = m_suf.group(1).replace("-", " ")
        klucz_pliku = bez_polskich(suf)
        kroki.setdefault(klucz_pliku, set())
        nazwy_wysw.setdefault(klucz_pliku, suf)
        aktywny = klucz_pliku
        sekcja_dod = None
        for _, linia in _linie_bez_kodu(tresc):
            m_h2 = re.match(r"^##\s+(.+?)\s*$", linia)
            if m_h2:
                nagl = m_h2.group(1)
                m_kod = re.match(r"^([A-Za-z]\d+)\.", nagl)
                if m_kod:
                    aktywny = bez_polskich(m_kod.group(1))
                    kroki.setdefault(aktywny, set())
                    nazwy_wysw.setdefault(aktywny, m_kod.group(1))
                    sekcja_dod = None
                else:
                    aktywny = klucz_pliku
                    czysty = re.sub(r"\s*\([^)]*\)\s*", "", nagl).strip()
                    k_sek = bez_polskich(czysty)
                    if re.fullmatch(r"[a-z]+(?:\s+[a-z]+)*", k_sek) and k_sek != klucz_pliku:
                        sekcja_dod = (k_sek, czysty)
                    else:
                        sekcja_dod = None
                continue
            m_krok = re.match(r"^(\d+)\.\s+\S", linia)
            if m_krok:
                nr = int(m_krok.group(1))
                kroki[aktywny].add(nr)
                if sekcja_dod is not None:
                    k_sek, wysw_sek = sekcja_dod
                    kroki.setdefault(k_sek, set()).add(nr)
                    nazwy_wysw.setdefault(k_sek, wysw_sek)
    return kroki, nazwy_wysw


def _rozwin_zakresy_liczb(spec):
    wynik = []
    bledne_zakresy = []
    for cz in re.split(r"\s*(?:,|i)\s*", spec.strip()):
        if not cz:
            continue
        m_zak = re.fullmatch(r"(\d+)\s*[–-]\s*(\d+)", cz)
        if m_zak:
            a, b = int(m_zak.group(1)), int(m_zak.group(2))
            if a > b:
                bledne_zakresy.append(cz)
            else:
                wynik.extend(range(a, b + 1))
        elif cz.isdigit():
            wynik.append(int(cz))
    return wynik, bledne_zakresy


def _rozwin_zakresy_z(spec):
    wynik = []
    bledne_zakresy = []
    for cz in re.split(r"\s*(?:,|i)\s*", spec.strip()):
        if not cz:
            continue
        m_zak = re.fullmatch(r"Z(\d+)\s*[–-]\s*Z?(\d+)", cz, re.I)
        if m_zak:
            a, b = int(m_zak.group(1)), int(m_zak.group(2))
            if a > b:
                bledne_zakresy.append(cz)
            else:
                wynik.extend(f"Z{n}" for n in range(a, b + 1))
        else:
            m_poj = re.fullmatch(r"Z(\d+)", cz, re.I)
            if m_poj:
                wynik.append(f"Z{int(m_poj.group(1))}")
    return wynik, bledne_zakresy


def kontrola_park(katalog):
    bledy = []
    if not katalog or not os.path.isdir(katalog):
        return [f"brak folderu procesu parku: {katalog}"]
    sciezki = sorted(glob.glob(os.path.join(katalog, "proces-westloop*.md")))
    if not sciezki:
        return [f"brak plików proces-westloop*.md w folderze: {katalog}"]

    pliki = [(os.path.basename(p), czytaj(p)) for p in sciezki]
    nazwa_glownego = "proces-westloop.md"
    mapa_plikow = dict(pliki)

    # 1. Plik główny nie ma numerowanych kroków
    if nazwa_glownego not in mapa_plikow:
        bledy.append(f"brak pliku głównego: {nazwa_glownego}")
    else:
        glowny = mapa_plikow[nazwa_glownego]
        for nr_linii, linia in _linie_bez_kodu(glowny):
            if re.match(r"^\s*\d+[a-z]?\.\s+\S", linia):
                bledy.append(
                    f"{nazwa_glownego}: numerowany krok w pliku głównym (linia {nr_linii}: „{linia.strip()[:80]}”) — kroki mogą być tylko w plikach części"
                )
        # 3. Mapa łańcucha: Oddaje <-> Dostaje
        bledy.extend(_sprawdz_mape(glowny, nazwa_glownego))

    # 2. Każdy [[link]] wskazuje istniejący plik w folderze lub w vaulcie
    indeks_lokalny = _indeks_plikow(katalog)
    indeks_vault = _indeks_plikow(VAULT)
    for nazwa, tresc in pliki:
        sprawdzone = set()
        for raw in re.findall(r"\[\[([^\]]+)\]\]", tresc):
            if raw in sprawdzone:
                continue
            sprawdzone.add(raw)
            if not _link_istnieje(raw, indeks_lokalny, indeks_vault):
                bledy.append(f"{nazwa}: niedziałający link [[{raw}]] (brak pliku w folderze i w vaulcie)")

    # 4. Wszystkie pliki mają tę samą wersję we frontmatter
    wersje = {}
    for nazwa, tresc in pliki:
        w = frontmatter(tresc).get("version", "").strip()
        if not w:
            bledy.append(f"{nazwa}: brak `version` we frontmatter")
        else:
            wersje[nazwa] = w
    if wersje:
        wzorzec_nazwa = nazwa_glownego if nazwa_glownego in wersje else next(iter(wersje))
        wzorzec_w = wersje[wzorzec_nazwa]
        for nazwa, w in wersje.items():
            if w != wzorzec_w:
                bledy.append(
                    f"{nazwa}: wersja we frontmatter to {w!r}, a w {wzorzec_nazwa} jest {wzorzec_w!r}"
                )

    # 5. Żadne zdanie dłuższe niż 8 słów nie powtarza się w dwóch plikach
    zdania_plikow = [
        (nazwa, [z for z in zdania(tresc) if len(z.split()) > MIN_SLOW])
        for nazwa, tresc in pliki
    ]
    for i in range(len(zdania_plikow)):
        na, za = zdania_plikow[i]
        for j in range(i + 1, len(zdania_plikow)):
            nb, zb = zdania_plikow[j]
            zgloszone = set()
            for z in za:
                if z in zgloszone:
                    continue
                for x in zb:
                    if abs(len(z) - len(x)) > 0.3 * max(len(z), len(x)):
                        continue
                    if difflib.SequenceMatcher(None, z, x).ratio() >= PROG:
                        bledy.append(
                            f"{na} i {nb}: powtórzone zdanie (> {MIN_SLOW} słów) w dwóch plikach: „{z[:90]}”"
                        )
                        zgloszone.add(z)
                        break

    # 6. Odwołania typu „testy krok N” / „Zasoby wspólne ZN” wskazują istniejący punkt
    zasoby = _zbierz_zasoby(mapa_plikow.get(nazwa_glownego, ""))
    kroki_mapa, nazwy_wysw = _zbierz_kroki(pliki, nazwa_glownego)
    klucze_krokow = sorted(kroki_mapa.keys(), key=len, reverse=True)
    re_kroki = (
        re.compile(
            r"(?<!\w)(" + "|".join(re.escape(k) for k in klucze_krokow) + r")\s+krok(?:i|u)?\s+(" + _NUM_SPEC + r")"
        )
        if klucze_krokow
        else None
    )
    re_zasoby = re.compile(r"zasoby\s+wspolne\s+(" + _Z_SPEC + r")", re.I)

    for nazwa, tresc in pliki:
        tekst_bez_kodu = "\n".join(linia for _, linia in _linie_bez_kodu(tresc))
        norm = bez_polskich(tekst_bez_kodu)

        for m in re_zasoby.finditer(norm):
            oryg = tekst_bez_kodu[m.start():m.end()]
            z_lista, zle = _rozwin_zakresy_z(m.group(1))
            for zly in zle:
                bledy.append(f"{nazwa}: nieprawidłowy zakres w odwołaniu „{oryg}” ({zly})")
            for z in z_lista:
                if z not in zasoby:
                    bledy.append(
                        f"{nazwa}: odwołanie „{oryg}” wskazuje nieistniejący punkt {z} w „Zasoby wspólne”"
                    )

        if re_kroki:
            for m in re_kroki.finditer(norm):
                oryg = tekst_bez_kodu[m.start():m.end()]
                cel = m.group(1)
                numery, zle = _rozwin_zakresy_liczb(m.group(2))
                for zly in zle:
                    bledy.append(f"{nazwa}: nieprawidłowy zakres w odwołaniu „{oryg}” ({zly})")
                for nr in numery:
                    if nr not in kroki_mapa[cel]:
                        bledy.append(
                            f"{nazwa}: odwołanie „{oryg}” wskazuje nieistniejący krok {nr} w „{nazwy_wysw[cel]}”"
                        )

    return bledy


# --- Tryb hooka Claude Code (stan osobny na sesję) ---


def katalog_stanu():
    return os.environ.get("PROCES_LINT_STATE_DIR") or STATE_DIR_DOMYSLNY


def plik_stanu_sesji(session_id):
    czysty = session_id.strip()
    bezpieczny = re.sub(r"[^A-Za-z0-9._-]", "_", czysty)
    if not bezpieczny or bezpieczny in (".", "..") or bezpieczny != czysty or len(bezpieczny) > 80:
        skrot = hashlib.sha256(czysty.encode("utf-8")).hexdigest()[:12]
        bezpieczny = f"{bezpieczny[:40]}_{skrot}"
    return os.path.join(katalog_stanu(), f"{bezpieczny}.json")


def czy_plik_procesu_wideo(sciezka, cwd=None):
    if not isinstance(sciezka, str) or not sciezka.strip():
        return False
    p = sciezka.strip()
    if cwd and isinstance(cwd, str) and not os.path.isabs(p):
        p = os.path.join(cwd, p)
    p_norm = os.path.normcase(os.path.abspath(p))
    dir_norm = os.path.normcase(os.path.abspath(DIR))
    if os.path.dirname(p_norm) != dir_norm:
        return False
    nazwa = os.path.basename(p_norm)
    return nazwa.startswith("proces-") and nazwa.endswith(".md")


def czy_komenda_dotyczy_wideo(komenda, cwd=None):
    if not isinstance(komenda, str) or not komenda.strip():
        return False
    cmd_norm = komenda.replace("\\", "/").lower()
    dir_abs = os.path.abspath(DIR)
    dir_norm = dir_abs.replace("\\", "/").lower()
    if dir_norm in cmd_norm:
        return True
    nazwa_folderu = os.path.basename(dir_norm)
    if nazwa_folderu and re.search(
        r"(?<![a-z0-9_-])" + re.escape(nazwa_folderu) + r"(?![a-z0-9_-])", cmd_norm
    ):
        return True
    if os.path.isdir(DIR):
        try:
            for f in os.listdir(DIR):
                low = f.lower()
                if low.startswith("proces-") and low.endswith(".md") and low in cmd_norm:
                    return True
        except OSError:
            pass
    if cwd and isinstance(cwd, str):
        if os.path.normcase(os.path.abspath(cwd)) == os.path.normcase(dir_abs):
            if re.search(r"proces-[^\s'\"/\\]+\.md", cmd_norm):
                return True
    return False


def migawka_wideo():
    stan = {}
    if not os.path.isdir(DIR):
        return stan
    for p in sorted(glob.glob(os.path.join(DIR, "proces-*.md"))):
        try:
            st = os.stat(p)
            with open(p, "rb") as f:
                h = hashlib.sha256(f.read()).hexdigest()
            stan[os.path.basename(p)] = [st.st_mtime_ns, st.st_size, h]
        except OSError:
            pass
    return stan


def wczytaj_migawke(sciezka):
    try:
        with open(sciezka, encoding="utf-8") as f:
            dane = json.load(f)
        if isinstance(dane, dict):
            return dane
    except Exception:
        pass
    return None


def zapisz_migawke(sciezka, migawka):
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    with open(sciezka, "w", encoding="utf-8") as f:
        json.dump(migawka, f)


def uruchom_hook():
    try:
        surowe = sys.stdin.read()
    except Exception:
        return 0
    if not surowe or not surowe.strip():
        return 0
    try:
        payload = json.loads(surowe)
    except Exception:
        return 0
    if not isinstance(payload, dict):
        return 0
    session_id = payload.get("session_id")
    if not isinstance(session_id, str) or not session_id.strip():
        return 0

    tool_name = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    cwd = payload.get("cwd")

    plik_stanu = plik_stanu_sesji(session_id)

    if tool_name in ("Edit", "Write"):
        if not czy_plik_procesu_wideo(tool_input.get("file_path"), cwd):
            return 0
        teraz = migawka_wideo()
    elif tool_name == "Bash":
        if not czy_komenda_dotyczy_wideo(tool_input.get("command"), cwd):
            return 0
        teraz = migawka_wideo()
        poprzednio = wczytaj_migawke(plik_stanu)
        if poprzednio is not None and teraz == poprzednio:
            return 0
    else:
        return 0

    bledy = kontrola()
    try:
        zapisz_migawke(plik_stanu, teraz)
    except OSError:
        pass
    if not bledy:
        return 0
    msg = (
        "proces-lint: BŁĘDY w procesach wideo (popraw według „Jak zmieniać” w proces-wideo-wspolny.md):\n- "
        + "\n- ".join(bledy)
    )
    print(msg, file=sys.stderr)
    return 2


def main():
    for strumien in (sys.stdout, sys.stderr):
        try:
            strumien.reconfigure(encoding="utf-8")
        except Exception:
            pass
    args = sys.argv[1:]
    if "--park" in args:
        idx = args.index("--park")
        if idx + 1 >= len(args) or not args[idx + 1].strip():
            print("proces-lint (park): podaj ścieżkę folderu po --park")
            return 1
        bledy = kontrola_park(args[idx + 1])
        if not bledy:
            print("proces-lint (park): OK")
            return 0
        print("proces-lint (park): BŁĘDY w procesie parku:\n- " + "\n- ".join(bledy))
        return 1
    if "--hook" in args:
        return uruchom_hook()
    bledy = kontrola()
    if not bledy:
        print("proces-lint: OK")
        return 0
    msg = "proces-lint: BŁĘDY w procesach wideo (popraw według „Jak zmieniać” w proces-wideo-wspolny.md):\n- " + "\n- ".join(bledy)
    print(msg)
    return 1


if __name__ == "__main__":
    sys.exit(main())
