"""Nagrywarka lektora: segment po segmencie, obraz sceny, kontekst (poprzednia scena z odsłuchem), wskazówka tonu,
pickupy (dogrywka od zdania), wybór ujęcia, edycja tekstu, tło pomieszczenia. Tylko 127.0.0.1.

Użycie:
  python serwer.py <folder filmu>                 # film z 04-scenariusz/sceny.json i 06-produkcja/nagranie/tekst-gospodarza.md
  python serwer.py <plik tekstu z [id]> [--port N] [--nagrania DIR]   # sam tekst: zdania zakończone `[id]`
  python serwer.py <lista scen .json> [--port N]   # tryb „wolny komentarz do wideo” (bez tekstu), opis w komentarz.py

Segment = kolejne kwestie bez innej sceny pomiędzy (mówione jednym ciągiem). Pliki w <nagranie>/nagrania/:
  <segment>.wav            ostatnie pełne ujęcie; starsze <segment>.1.wav, .2.wav…
  <segment>.od-<id>.wav    pickup: dogrywka od zdania <id> do końca segmentu; starsze .od-<id>.1.wav…
  <plik>.json              opis ujęcia: tekst na ekranie, pickup od, czasy zdań (transkrypcja), szczyt, znaczniki
  tlo.wav                  tło pomieszczenia (room tone)
  stan.json                wybrane wersje zdań i wzorzec
  tekst-zmiany.json        zdania zmienione w nagrywarce ({id: tekst}); oryginalny skrypt się nie zmienia
  kosz/                    usunięte ujęcia (z opisem, skąd są); nagrywarka i montaż ich nie widzą, „Cofnij” przywraca
                           (✕ przy wersji zdania: `usuniete_zdania` w opisie ujęcia; ujęcie bez zdań idzie do kosza)
  montaz.json              dla agenta montażu: co z czego składać (pisze serwer)
  segmenty.json            plik segmentu -> zdania (zgodność ze starszymi skryptami)
Nic nie znika z dysku: usunięte ujęcie idzie do kosz/. Do filmu idzie najnowsza wersja każdego zdania (albo wybrana przez lektora). Wskazówki tonu: <nagranie>/wskazowki.json (wskazowki.py).
Liczby cyframi na ekranie: <nagranie>/tekst-cyfry.json (opcjonalnie)."""
import glob, http.server, io, json, os, queue, re, sys, threading, time, uuid, wave

WERSJA = "1.2"  # historia wersji: vault/business/social-media/narzedzia-wideo/2026-11-23-nagrywarka-lektora.md (po ingest: strona narzędzia)
from urllib.parse import unquote, urlsplit

sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__))
MAX_WAV = 300 * 1024 * 1024
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def id_sceny(nr):
    """Numer sceny jako id nagrywarki: "1.04" -> "1-04" (adresy i pliki nagrań bez kropek).
    Pliki produkcji (głos, klipy, ilustracje) zostają pod numerem ze sceny.json („nr_pliku”)."""
    return str(nr).replace(".", "-")


LOCK = threading.RLock()
AUDIO_EXT = (".wav", ".mp3", ".m4a")
PRZESTER = 0.99


def wczytaj_tekst(p):
    """Kwestie z pliku: linie kończące się `[id]`; nagłówek `## …` = blok (temat)."""
    kw, blok = [], ""
    for linia in open(p, encoding="utf-8"):
        s = linia.strip()
        if s.startswith("#"):
            b = s.lstrip("#").strip()
            blok = re.sub(r"^Blok\s+\d+\s*[·:-]\s*", "", b)
            continue
        m = re.match(r"^(.*?)\s*`?\[([A-Za-z0-9_.-]+)\]`?\s*$", s)
        if m and m.group(1):
            kw.append(dict(id=id_sceny(m.group(2)), tekst=m.group(1).strip(), blok=blok))  # `[1.04]` = `[1-04]`
    return kw


def czysty(t):
    """Tekst bez znaczników nagrywarki: `/` pauza, `**akcent**`, `{wymowa}`."""
    t = re.sub(r"\{[^}]*\}", "", t or "")
    t = t.replace("**", "")
    t = re.sub(r"\s*/+\s*", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def czytaj_json(p, domyslnie):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return domyslnie


def zapisz_json(p, obj):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


class Film:
    def __init__(self, wejscie, nagrania=None):
        wejscie = os.path.abspath(wejscie)
        self.film = None
        if os.path.isdir(wejscie):
            self.film = wejscie
            self.tekst = os.path.join(wejscie, "06-produkcja", "nagranie", "tekst-gospodarza.md")
        else:
            self.tekst = wejscie
            d = os.path.dirname(wejscie)
            for _ in range(4):  # plik w folderze filmu? (szukamy 04-scenariusz/sceny.json wyżej)
                if os.path.isfile(os.path.join(d, "04-scenariusz", "sceny.json")):
                    self.film = d
                    break
                d = os.path.dirname(d)
        self.nagranie = os.path.dirname(self.tekst)
        self.nagrania = os.path.abspath(nagrania) if nagrania else os.path.join(self.nagranie, "nagrania")
        os.makedirs(self.nagrania, exist_ok=True)
        self.kosz = os.path.join(self.nagrania, "kosz")
        self.tytul = os.path.basename(os.path.dirname(self.film)) if self.film else os.path.basename(self.nagranie)
        self.sceny, self.kolej, self.mat = {}, [], {}
        if self.film:
            dane = json.load(open(os.path.join(self.film, "04-scenariusz", "sceny.json"), encoding="utf-8"))
            for s in dane["sceny"]:
                k = id_sceny(s["nr"])
                self.sceny[k] = dict(s, nr=k, nr_pliku=str(s["nr"]))  # nr = id nagrywarki, nr_pliku = nazwa plików produkcji
                self.kolej.append(k)
            mp = os.path.join(self.film, "02-research", "materialy.json")
            if os.path.isfile(mp):
                _m = json.load(open(mp, encoding="utf-8"))
                _m = _m if isinstance(_m, list) else (_m.get("pozycje") or _m.get("materialy") or [])  # lista albo {pozycje|materialy}
                self.mat = {i["id"]: i for i in _m if isinstance(i, dict) and "id" in i}
        self.prod = os.path.join(self.film, "06-produkcja") if self.film else None
        self.hook = self._hook_obrazy()

    def sciezka(self, nazwa):
        return os.path.join(self.nagrania, nazwa)

    def _hook_obrazy(self):
        """Pierwsze ujęcie scen z plików sceny_r*.py: nr -> ("mat", id) albo ("il", nr)."""
        wyn = {}
        if not self.prod:
            return wyn
        for p in glob.glob(os.path.join(self.prod, "rozdz-*", "sceny_r*.py")):
            t = open(p, encoding="utf-8").read()
            for m in re.finditer(r'dict\(nr="([^"]+)",\s*\*\*(F|IL)\("([^"]+)"', t):
                wyn.setdefault(id_sceny(m.group(1)), ("il" if m.group(2) == "IL" else "mat", m.group(3)))
        return wyn

    def nazwy_plikow(self, nr):
        """Nazwy plików produkcji dla sceny: numer ze sceny.json ("1.04"), potem id ("1-04")."""
        return [n for n in dict.fromkeys((self.sceny.get(nr, {}).get("nr_pliku"), nr)) if n]

    # --- obraz sceny ---
    def plik_obrazu(self, nr):
        if not self.prod:
            return None
        il = os.path.join(self.prod, "wspolne", "ilustracje")
        for n in self.nazwy_plikow(nr):
            p = os.path.join(il, f"{n}.png")
            if os.path.isfile(p):
                return p
        s = self.sceny.get(nr, {})
        m = s.get("mat")
        if m and m in self.mat and self.mat[m].get("plik"):
            p = os.path.join(self.film, self.mat[m]["plik"])
            if os.path.isfile(p):
                return p
        h = self.hook.get(nr)
        if h:
            p = os.path.join(il, f"{h[1]}.png") if h[0] == "il" else (
                os.path.join(self.film, self.mat[h[1]]["plik"]) if self.mat.get(h[1], {}).get("plik") else None)
            if p and os.path.isfile(p):
                return p
        return None

    # --- kontekst ---
    def poprzednia(self, nr):
        if nr not in self.kolej:
            return None
        i = self.kolej.index(nr)
        return self.sceny[self.kolej[i - 1]] if i > 0 else None

    def wczesniej(self, nr, ile=6):
        """Kilka scen przed zdaniem (od najstarszej), do rozwijanego kontekstu."""
        if nr not in self.kolej:
            return []
        i = self.kolej.index(nr)
        wyn = []
        for n in self.kolej[max(0, i - ile):i]:
            sc = self.sceny[n]
            wyn.append(dict(nr=n, glos=sc.get("glos", ""), tekst=sc.get("tekst") or sc.get("cytat") or "",
                            audio=bool(self.plik_audio(n))))
        return wyn

    def plik_audio(self, nr):
        if not self.prod:
            return None
        s = self.sceny.get(nr, {})
        rozdz = s.get("rozdzial")
        foldery = [f"rozdz-{rozdz}"] if rozdz else []
        foldery += [os.path.basename(d) for d in glob.glob(os.path.join(self.prod, "rozdz-*")) if os.path.basename(d) not in foldery]
        for f in foldery:
            for pod in ("glos", "klipy"):
                for n in self.nazwy_plikow(nr):
                    for ext in AUDIO_EXT:
                        p = os.path.join(self.prod, f, pod, n + ext)
                        if os.path.isfile(p):
                            return p
        return None

    # --- teksty ---
    def mapa_zdan(self, nazwa):
        """{id zdania: …} z pliku obok tekstu; klucze "1.04" działają jak "1-04"."""
        return {id_sceny(k): v for k, v in czytaj_json(os.path.join(self.nagranie, nazwa), {}).items()}

    def zmiany(self):
        return czytaj_json(self.sciezka("tekst-zmiany.json"), {})

    def ustaw_zmiane(self, kid, tekst):
        with LOCK:
            z = self.zmiany()
            oryg = self.tekst_bazowy(kid)
            if tekst is None or tekst.strip() == oryg:
                z.pop(kid, None)
            else:
                z[kid] = tekst.strip()
            zapisz_json(self.sciezka("tekst-zmiany.json"), z)

    def tekst_bazowy(self, kid):
        """Tekst na ekranie bez zmian użytkownika: wersja z cyframi albo skrypt."""
        cyf = self.mapa_zdan("tekst-cyfry.json")
        for k in wczytaj_tekst(self.tekst):
            if k["id"] == kid:
                return cyf.get(kid) or k["tekst"]
        return ""

    def kwestie(self):
        wsk = self.mapa_zdan("wskazowki.json")
        cyf = self.mapa_zdan("tekst-cyfry.json")
        zm = self.zmiany()
        wyn = []
        for k in wczytaj_tekst(self.tekst):
            nr = k["id"]
            s = self.sceny.get(nr, {})
            p = self.poprzednia(nr)
            ctx = None
            if p:
                t = p.get("tekst") or p.get("cytat") or ""
                ctx = dict(nr=p["nr"], glos=p.get("glos", ""), tekst=t, audio=bool(self.plik_audio(p["nr"])))
            baza = cyf.get(nr) or k["tekst"]
            wyn.append(dict(k, czytaj=zm.get(nr, baza), zmienione=nr in zm, wskazowka=wsk.get(nr, ""),
                            obraz=bool(self.plik_obrazu(nr)),
                            opis=s.get("opis") or s.get("postac") or s.get("alt") or self.mat.get(s.get("mat"), {}).get("opis") or "",
                            kontekst=ctx))
        return wyn

    # --- ujęcia ---
    def lista_ujec(self, seg):
        """Wszystkie ujęcia segmentu (pełne i pickupy), od najstarszego."""
        wzor = re.compile(rf"^{re.escape(seg)}(?:\.od-([A-Za-z0-9_]+))?(?:\.(\d+))?\.wav$")
        wyn = []
        for p in glob.glob(os.path.join(self.nagrania, glob.escape(seg) + ".*wav")):
            n = os.path.basename(p)
            m = wzor.match(n)
            if not m:
                continue
            opis = czytaj_json(p + ".json", {})
            wyn.append(dict(plik=n, od=m.group(1), czas=opis.get("czas") or os.path.getmtime(p), opis=opis))
        return sorted(wyn, key=lambda u: u["czas"])

    def stan(self):
        st = czytaj_json(self.sciezka("stan.json"), {})
        st.setdefault("zdania", {})   # {segment: {id zdania: plik}} wybór wersji zdania; brak = najnowsza
        st.setdefault("wzorzec", None)
        return st

    def zapisz_stan(self, st):
        st.pop("wybor", None)  # stary format (całość/pickupy)
        zapisz_json(self.sciezka("stan.json"), st)

    @staticmethod
    def oczekiwane(u, ids):
        """Zdania, które powinny być w ujęciu: z opisu albo od zdania startu do końca segmentu."""
        t = [z["id"] for z in u["opis"].get("tekst", [])]
        if t:
            return t
        return ids[ids.index(u["od"]):] if u["od"] in ids else list(ids)

    def wersje(self, seg, ids, ujecia=None):
        """id zdania -> [ujęcie…] od najstarszego: ujęcia, w których to zdanie jest nagrane.
        Czasy zdań z transkrypcji; ujęcie jeszcze bez transkrypcji liczy się wg oczekiwanych zdań."""
        ujecia = ujecia if ujecia is not None else self.lista_ujec(seg)
        wyn = {k: [] for k in ids}
        for u in ujecia:
            zd = u["opis"].get("zdania")
            bez = u["opis"].get("usuniete_zdania") or {}  # wersje zdań usunięte przez lektora (✕ przy wersji)
            for k in (zd.keys() if zd is not None else self.oczekiwane(u, ids)):
                if k in wyn and k not in bez:
                    wyn[k].append(u)
        return wyn

    def pokrycie(self, seg, ids, ujecia=None, st=None):
        """id zdania -> ujęcie, z którego montaż weźmie zdanie: wybrane przez lektora albo najnowsza wersja."""
        st = st or self.stan()
        wyb = st["zdania"].get(seg, {})
        wyn = {}
        for k, lista in self.wersje(seg, ids, ujecia).items():
            u = next((x for x in lista if x["plik"] == wyb.get(k)), None)
            wyn[k] = u or (lista[-1] if lista else None)
        return wyn

    def granice_nagran(self, ids):
        """Granice segmentów, które mają już ujęcia: (zdania, od których się zaczynają; zdania, na których się kończą).
        Nagrany segment zostaje taki, jak był nagrany, także gdy zmienił się podział (np. dopisane zdanie albo
        numery scen z kropką przed v1.1: wtedy każda kwestia była osobnym segmentem)."""
        znane, pocz, kon = set(ids), set(), set()
        for n in os.listdir(self.nagrania):
            if not n.endswith(".wav"):
                continue
            sid = n.split(".")[0]  # <segment>[.od-<id>][.N].wav; id bez kropek
            if sid in znane:
                pocz.add(sid)
                kon.add(sid)
                continue
            for a in ids:
                if sid.startswith(a + "-") and sid[len(a) + 1:] in znane:
                    pocz.add(a)
                    kon.add(sid[len(a) + 1:])
                    break
        return pocz, kon

    def segmenty(self):
        """Ciągi kwestii mówionych jednym ciągiem: kolejne kwestie, między którymi w filmie nie ma innej sceny.
        Bez sceny.json: segment = blok (nagłówek ## w tekście)."""
        seg = []
        kw = self.kwestie()
        pocz, kon = self.granice_nagran([k["id"] for k in kw])
        for k in kw:
            p = k["kontekst"]
            ciag = seg and (p["nr"] == seg[-1]["kwestie"][-1]["id"] if p else (not self.film and seg[-1]["blok"] == k["blok"]))
            if ciag and (k["id"] in pocz or seg[-1]["kwestie"][-1]["id"] in kon):
                ciag = False  # segment już nagrany w innym podziale: zostaje tak, jak był nagrany
            if ciag:
                seg[-1]["kwestie"].append(k)
            else:
                seg.append(dict(blok=k["blok"], kontekst=p, kwestie=[k]))
        st = self.stan()
        for s in seg:
            ids = [k["id"] for k in s["kwestie"]]
            s["id"] = ids[0] if len(ids) == 1 else f"{ids[0]}-{ids[-1]}"
            uj = self.lista_ujec(s["id"])
            wer = self.wersje(s["id"], ids, uj)
            pok = self.pokrycie(s["id"], ids, uj, st)
            for k in s["kwestie"]:
                u = pok[k["id"]]
                k["z"] = u["plik"] if u else None  # plik, z którego montaż weźmie to zdanie
                k["wersje"] = [dict(plik=x["plik"], id=x["opis"].get("id"), czas=x["czas"], liczy=x["opis"].get("zdania") is None,
                                    przester=x["opis"].get("szczyt", 0) >= PRZESTER) for x in wer[k["id"]]]
                nagrany = None
                if u:
                    t = {z["id"]: z for z in u["opis"].get("tekst", [])}.get(k["id"])
                    nagrany = t["ekran"] if t else None
                # tekst zmieniony po nagraniu: tylko gdy wiemy, co było na ekranie w tym ujęciu
                k["po_nagraniu"] = bool(u and nagrany is not None and czysty(nagrany) != czysty(k["czytaj"]))
                k["slowa"] = (u["opis"].get("slowa") or {}).get(k["id"], []) if u and not k["po_nagraniu"] else []
            s["nagrane"] = any(k["z"] for k in s["kwestie"])
            s["brak"] = [k["id"] for k in s["kwestie"] if not k["z"]]
            s["wczesniej"] = self.wczesniej(ids[0])
            uzyte = {k["z"] for k in s["kwestie"] if k["z"]}
            s["ujecia"] = [dict(id=u["opis"].get("id"), plik=u["plik"], od=u["od"], czas=u["czas"], dlugosc=u["opis"].get("dlugosc"),
                                przester=u["opis"].get("szczyt", 0) >= PRZESTER, uzyte=u["plik"] in uzyte,
                                zdania=sorted(k for k in u["opis"]["zdania"] if k not in (u["opis"].get("usuniete_zdania") or {}))
                                if u["opis"].get("zdania") is not None else None)
                           for u in uj]
            s["przester"] = any(u["przester"] and u["uzyte"] for u in s["ujecia"])
        return seg

    def zapisz_mapy(self, seg):
        """segmenty.json (zgodność) i montaz.json (pełny opis dla agenta montażu)."""
        # tekst skryptu (słowami); zmieniony w nagrywarce -> zmieniony tekst bez znaczników
        mapa = {s["id"] + ".wav": [dict(id=k["id"], tekst=czysty(k["czytaj"]) if k["zmienione"] else k["tekst"]) for k in s["kwestie"]]
                for s in seg}
        zapisz_json(self.sciezka("segmenty.json"), mapa)
        st = self.stan()
        wyn = []
        for s in seg:
            uj = {u["plik"]: u for u in self.lista_ujec(s["id"])}
            zdania = []
            for k in s["kwestie"]:
                u = uj.get(k["z"]) if k["z"] else None
                zd = (u["opis"].get("zdania") or {}).get(k["id"], [None, None]) if u else [None, None]
                t = {z["id"]: z for z in u["opis"].get("tekst", [])}.get(k["id"]) if u else None
                zdania.append(dict(id=k["id"], plik=k["z"], start=zd[0], koniec=zd[1],
                                   tekst=(t.get("tekst") if t else None) or czysty(k["czytaj"]), oryginal=k["tekst"]))
            pliki = sorted({z["plik"] for z in zdania if z["plik"]})
            wyn.append(dict(segment=s["id"], zdania=zdania,
                            znaczniki={p: uj[p]["opis"].get("znaczniki", []) for p in pliki if uj[p]["opis"].get("znaczniki")}))
        tlo = "tlo.wav" if os.path.isfile(self.sciezka("tlo.wav")) else None
        zapisz_json(self.sciezka("montaz.json"), dict(
            jak=("Każde zdanie bierz z jego pliku (`plik`, czasy `start`/`koniec` z transkrypcji, przybliżone). Lektor wybrał "
                 "wersję każdego zdania; domyślnie najnowszą. Na brzegach plików jest klik i 1,5–3 s ciszy: tnij do mowy, "
                 "zostaw ok. 0,15 s przed i 0,2 s po zdaniu. `znaczniki` = sekundy w pliku, w których lektor zaznaczył "
                 "pomyłkę; po znaczniku powtarza zdanie od początku, bierz ostatnią wersję. `tekst` = co powiedział "
                 "(po zmianach w nagrywarce), `oryginal` = skrypt. `tlo` = cisza pokoju do odszumiania i wypełniania "
                 "cięć. Pliki źródłowe zostają bez zmian."),
            tlo=tlo, wzorzec=st.get("wzorzec"), segmenty=wyn))

    # --- zapis ---
    def _przemianuj(self, stara, nowa):
        """Ujęcie (plik + opis) pod nową nazwą; poprawia odwołania w stan.json."""
        os.replace(self.sciezka(stara), self.sciezka(nowa))
        if os.path.isfile(self.sciezka(stara) + ".json"):
            os.replace(self.sciezka(stara) + ".json", self.sciezka(nowa) + ".json")
        st = self.stan()
        for w in st["zdania"].values():
            for k, v in list(w.items()):
                if v == stara:
                    w[k] = nowa
        if st.get("wzorzec") == stara:
            st["wzorzec"] = nowa
        self.zapisz_stan(st)

    def _wolna(self, rdzen):
        n = 1
        while os.path.exists(self.sciezka(f"{rdzen}.{n}.wav")):
            n += 1
        return f"{rdzen}.{n}.wav"

    def _archiwizuj(self, rdzen):
        """<rdzen>.wav -> <rdzen>.N.wav (z opisem)."""
        if os.path.isfile(self.sciezka(rdzen + ".wav")):
            self._przemianuj(rdzen + ".wav", self._wolna(rdzen))

    # --- kosz: usunięte ujęcia; nic nie znika z dysku ---
    def _do_kosza(self, nazwa):
        os.makedirs(self.kosz, exist_ok=True)
        cel = os.path.join(self.kosz, time.strftime("%Y%m%d-%H%M%S-") + nazwa)
        while os.path.exists(cel):
            cel = cel[:-4] + "_.wav"
        return cel

    def usun(self, seg, ident):
        """Ujęcie do kosza. Wybory zdań i wzorzec, które na nie wskazywały, zapisuje w opisie (do cofnięcia)."""
        with LOCK:
            u = next((x for x in self.lista_ujec(seg) if x["opis"].get("id") == ident), None)
            if not u:
                return False
            plik = u["plik"]
            cel = self._do_kosza(plik)
            os.replace(self.sciezka(plik), cel)  # Windows: plik otwarty gdzie indziej -> OSError, nic się nie zmienia
            if os.path.isfile(self.sciezka(plik) + ".json"):
                os.replace(self.sciezka(plik) + ".json", cel + ".json")
            st = self.stan()
            w = st["zdania"].get(seg, {})
            wybory = [k for k, v in w.items() if v == plik]
            for k in wybory:
                del w[k]
            wz = st.get("wzorzec") == plik
            if wz:
                st["wzorzec"] = None
            self.zapisz_stan(st)
            zapisz_json(cel + ".json", dict(u["opis"], usuniete=dict(z=plik, segment=seg, czas=time.time(),
                                                                     wybory=wybory, wzorzec=wz)))
            # <rdzen>.wav = zawsze najnowsze ujęcie tego rodzaju (dawny format segmenty.json na tym polega)
            rdzen = re.match(r"^(.+?)(?:\.\d+)?\.wav$", plik).group(1)
            if plik == rdzen + ".wav":
                reszta = [x for x in self.lista_ujec(seg) if re.match(r"^(.+?)(?:\.\d+)?\.wav$", x["plik"]).group(1) == rdzen]
                if reszta:
                    self._przemianuj(reszta[-1]["plik"], plik)
            return True

    def usun_wersje(self, seg, ident, kid):
        """✕ przy wersji zdania: to zdanie z tego ujęcia nie idzie do filmu (plik zostaje, bo są w nim inne zdania).
        Ujęcie bez żadnego zdania idzie do kosza. Zwraca "wersja" / "plik"; None = nie ma albo jeszcze liczone."""
        with LOCK:
            u = next((x for x in self.lista_ujec(seg) if x["opis"].get("id") == ident), None)
            zd = u["opis"].get("zdania") if u else None
            if zd is None or kid not in zd:
                return None
            st = self.stan()
            w = st["zdania"].get(seg, {})
            wyb = w.get(kid) == u["plik"]
            if wyb:
                del w[kid]
                self.zapisz_stan(st)
            bez = dict(u["opis"].get("usuniete_zdania") or {}, **{kid: {"wybor": wyb}})
            zapisz_json(self.sciezka(u["plik"]) + ".json", dict(u["opis"], usuniete_zdania=bez))
            if all(k in bez for k in zd):
                self.usun(seg, ident)
                return "plik"
            return "wersja"

    def przywroc_wersje(self, seg, ident, kid):
        """Cofnij ✕ przy wersji (także gdy ujęcie poszło już do kosza)."""
        with LOCK:
            if any(czytaj_json(p, {}).get("id") == ident for p in glob.glob(os.path.join(self.kosz, "*.wav.json"))):
                self.przywroc(ident)
            u = next((x for x in self.lista_ujec(seg) if x["opis"].get("id") == ident), None)
            if not u:
                return False
            bez = dict(u["opis"].get("usuniete_zdania") or {})
            info = bez.pop(kid, None) or {}
            o = dict(u["opis"], usuniete_zdania=bez)
            if not bez:
                o.pop("usuniete_zdania")
            zapisz_json(self.sciezka(u["plik"]) + ".json", o)
            if info.get("wybor"):
                st = self.stan()
                st["zdania"].setdefault(seg, {})[kid] = u["plik"]
                self.zapisz_stan(st)
            return True

    def zapisz_do_kosza(self, seg, od, dane, meta):
        """„Wyrzuć” w trakcie nagrania: ujęcie od razu do kosza (da się cofnąć). Zwraca id."""
        plik = seg + (f".od-{od}" if od else "") + ".wav"
        with LOCK:
            cel = self._do_kosza(plik)
            with open(cel, "wb") as f:
                f.write(dane)
            zapisz_json(cel + ".json", dict(meta, usuniete=dict(z=plik, segment=seg, czas=time.time(), wybory=[],
                                                                wzorzec=False, nowe=True)))
        return meta["id"]

    def przywroc(self, ident):
        """Ujęcie z kosza z powrotem (pod pierwotną nazwą, gdy wolna i to najnowsze; inaczej jako starsze .N)."""
        with LOCK:
            p = next((x for x in glob.glob(os.path.join(self.kosz, "*.wav.json")) if czytaj_json(x, {}).get("id") == ident), None)
            if not p:
                return False
            o = czytaj_json(p, {})
            us = o.pop("usuniete", {})
            plik, seg = us.get("z"), us.get("segment")
            if not (isinstance(plik, str) and PLIK_RE.match(plik) and isinstance(seg, str) and ID_RE.match(seg)):
                return False
            rdzen = re.match(r"^(.+?)(?:\.\d+)?\.wav$", plik).group(1)
            glowny = self.sciezka(rdzen + ".wav")
            if not os.path.isfile(glowny):
                cel = rdzen + ".wav"
            elif (o.get("czas") or 0) > (czytaj_json(glowny + ".json", {}).get("czas") or 0):
                self._archiwizuj(rdzen)
                cel = rdzen + ".wav"
            else:
                cel = self._wolna(rdzen)
            os.replace(p[:-5], self.sciezka(cel))
            if o.get("zdania") is None:
                o.pop("zdania_blad", None)  # transkrypcja przerwana przez usunięcie: policzy się jeszcze raz
            zapisz_json(self.sciezka(cel) + ".json", o)
            os.remove(p)
            st = self.stan()
            w = st["zdania"].setdefault(seg, {})
            if us.get("nowe"):  # wyrzucone w trakcie: jak świeże nagranie, jego zdania wracają do najnowszej wersji
                for z in o.get("tekst", []):
                    w.pop(z["id"], None)
            for k in us.get("wybory", []):
                w[k] = cel
            if us.get("wzorzec"):
                st["wzorzec"] = cel
            self.zapisz_stan(st)
        self.uzupelnij_starsze(self.segmenty())  # bez czasów zdań -> transkrypcja w tle
        return True

    def zapisz(self, seg, od, dane, meta):
        """Nowe ujęcie segmentu (od = None pełne, inaczej pickup od zdania). Zwraca nazwę pliku."""
        rdzen = seg + (f".od-{od}" if od else "")
        with LOCK:
            self._archiwizuj(rdzen)
            cel = self.sciezka(rdzen + ".wav")
            tmp = cel + ".tmp"
            with open(tmp, "wb") as f:
                f.write(dane)
            os.replace(tmp, cel)
            zapisz_json(cel + ".json", meta)
            st = self.stan()
            w = st["zdania"].get(seg, {})
            for z in meta.get("tekst", []):  # nowe nagranie zdania = jego wybrana wersja
                w.pop(z["id"], None)
            self.zapisz_stan(st)
        return rdzen + ".wav"

    def zapisz_tlo(self, dane, meta):
        with LOCK:
            self._archiwizuj("tlo")
            cel = self.sciezka("tlo.wav")
            with open(cel + ".tmp", "wb") as f:
                f.write(dane)
            os.replace(cel + ".tmp", cel)
            zapisz_json(cel + ".json", meta)

    def wybierz(self, seg, kid, plik):
        """Wersja zdania do filmu (plik); None = najnowsza."""
        with LOCK:
            st = self.stan()
            w = st["zdania"].setdefault(seg, {})
            if plik:
                w[kid] = plik
            else:
                w.pop(kid, None)
            self.zapisz_stan(st)

    def wycinek_zdania(self, plik, kid):
        """Samo zdanie z ujęcia (do odsłuchu wersji)."""
        zd = (czytaj_json(self.sciezka(plik) + ".json", {}).get("zdania") or {}).get(kid)
        if not zd:
            return None
        return wytnij(self.sciezka(plik), zd[0] - 0.15, zd[1] + 0.3)

    def ustaw_wzorzec(self, plik):
        with LOCK:
            st = self.stan()
            st["wzorzec"] = plik
            self.zapisz_stan(st)

    def uzupelnij_opis(self, ident, pola):
        """Dopisz pola do opisu ujęcia o danym id (plik mógł w międzyczasie zmienić nazwę)."""
        with LOCK:
            for p in glob.glob(os.path.join(self.nagrania, "*.wav.json")) + glob.glob(os.path.join(self.kosz, "*.wav.json")):
                o = czytaj_json(p, {})
                if o.get("id") == ident:
                    o.update(pola)
                    zapisz_json(p, o)
                    return

    def uzupelnij_starsze(self, seg):
        """Ujęcia bez czasów zdań (np. ze starszej wersji nagrywarki): opis + transkrypcja w tle, żeby działał rozbieg."""
        for s in seg:
            ids = [k["id"] for k in s["kwestie"]]
            for u in self.lista_ujec(s["id"]):  # wszystkie ujęcia: każde daje wersje zdań
                if (u["opis"].get("zdania") is not None and "slowa" in u["opis"]) or u["opis"].get("zdania_blad"):
                    continue
                o = u["opis"]
                if not o.get("id"):
                    sc = self.sciezka(u["plik"])
                    dl = None
                    try:
                        with wave.open(sc, "rb") as w:
                            dl = round(w.getnframes() / w.getframerate(), 2)
                    except Exception:
                        pass
                    o = dict(o, id=uuid.uuid4().hex, czas=os.path.getmtime(sc), od=u["od"], dlugosc=dl)
                    zapisz_json(self.sciezka(u["plik"]) + ".json", o)
                if o["id"] in W_TOKU:
                    continue
                W_TOKU.add(o["id"])
                ks = s["kwestie"][ids.index(u["od"]):] if u["od"] in ids else s["kwestie"]
                zd = o.get("tekst") or [dict(id=k["id"], tekst=czysty(k["czytaj"])) for k in ks]
                KOLEJKA.put((o["id"], self.sciezka(u["plik"]), zd))

    # --- rozbieg do pickupu ---
    def rozbieg(self, seg, kid):
        """Końcówka poprzedniego zdania (≤4 s) z ujęcia, z którego montaż je weźmie. None = brak czasów zdań."""
        s = next((x for x in self.segmenty() if x["id"] == seg), None)
        if not s:
            return None
        ids = [k["id"] for k in s["kwestie"]]
        if kid not in ids or ids.index(kid) == 0:
            return None
        n = ids.index(kid)
        u = self.pokrycie(seg, ids)[ids[n - 1]]
        if not u:
            return None
        zd = u["opis"].get("zdania") or {}
        if ids[n - 1] not in zd or not zd[ids[n - 1]][0]:
            return None
        a = zd[ids[n - 1]][0]
        b = zd[kid][0] if kid in zd and zd[kid][0] else zd[ids[n - 1]][1] + 0.3
        a = max(a - 0.1, b - 4.0)
        b = b - 0.05
        return wytnij(self.sciezka(u["plik"]), a, b)

    def rozbieg_sceny(self, seg, sek=4.0):
        """Końcówka sceny przed segmentem (lektorka, klip), do rozbiegu przed nagraniem od początku."""
        s = next((x for x in self.segmenty() if x["id"] == seg), None)
        p = self.poprzednia(s["kwestie"][0]["id"]) if s else None
        plik = self.plik_audio(p["nr"]) if p else None
        if not plik:
            return None
        if plik.lower().endswith(".wav"):
            try:
                with wave.open(plik, "rb") as w:
                    dl = w.getnframes() / w.getframerate()
                return wytnij(plik, max(0, dl - sek), dl)
            except wave.Error:
                pass
        import subprocess
        r = subprocess.run(["ffmpeg", "-v", "error", "-sseof", f"-{sek}", "-i", plik, "-f", "wav", "-"], capture_output=True)
        return r.stdout if r.returncode == 0 and r.stdout else None

    # --- odsłuch segmentu tak, jak wejdzie do filmu ---
    def zlozony(self, seg):
        """(WAV, mapa [{id, od, do}] w sekundach) albo (None, powód). Zdania z ujęć wg `pokrycie`, cięte na granicach zdań."""
        s = next((x for x in self.segmenty() if x["id"] == seg), None)
        if not s or not s["nagrane"]:
            return None, "segment nie jest nagrany"
        ids = [k["id"] for k in s["kwestie"]]
        pok = self.pokrycie(seg, ids)
        biegi = []  # [ujęcie, [id…]] kolejne zdania z tego samego pliku (nienagrane zdania pomijamy)
        for kid in ids:
            u = pok[kid]
            if not u:
                continue
            if biegi and biegi[-1][0]["plik"] == u["plik"]:
                biegi[-1][1].append(kid)
            else:
                biegi.append([u, [kid]])
        par, kawalki, mapa, t = None, [], [], 0.0
        for n, (u, grupa) in enumerate(biegi):
            zd = u["opis"].get("zdania")
            if not zd:
                return None, "czasy zdań jeszcze się liczą, spróbuj za chwilę"
            znane = [k for k in grupa if k in zd]
            if not znane:
                return None, f"nie znaleziono zdań {grupa[0]}… w {u['plik']}"
            a, b = zd[znane[0]][0], zd[znane[-1]][1]
            i0, i1 = ids.index(grupa[0]), ids.index(grupa[-1])
            start = a - (0.3 if n == 0 else 0.15)
            if i0 > 0 and ids[i0 - 1] in zd:  # nie łap końcówki poprzedniego zdania z tego ujęcia
                start = max(start, zd[ids[i0 - 1]][1] + 0.05)
            koniec = b + (0.4 if n == len(biegi) - 1 else 0.25)
            if i1 + 1 < len(ids) and ids[i1 + 1] in zd:  # ani początku następnego
                koniec = max(b + 0.05, min(koniec, zd[ids[i1 + 1]][0] - 0.05))
            with wave.open(self.sciezka(u["plik"]), "rb") as w:
                p = (w.getnchannels(), w.getsampwidth(), w.getframerate())
                if par and p != par:
                    return None, "ujęcia mają różny format"
                par = p
                sr = w.getframerate()
                f0, f1 = max(0, int(start * sr)), min(w.getnframes(), int(koniec * sr))
                w.setpos(f0)
                kawalki.append(w.readframes(f1 - f0))
            start = f0 / sr
            for k in znane:
                mapa.append(dict(id=k, od=round(t + zd[k][0] - start, 2), do=round(t + zd[k][1] - start, 2), plik=u["plik"]))
            t += (f1 - f0) / sr
        out = io.BytesIO()
        with wave.open(out, "wb") as o:
            o.setnchannels(par[0])
            o.setsampwidth(par[1])
            o.setframerate(par[2])
            o.writeframes(b"".join(kawalki))
        return out.getvalue(), mapa


def wytnij(p, a, b):
    """Fragment WAV [a, b] s jako bajty WAV (bez zmiany próbek)."""
    with wave.open(p, "rb") as w:
        sr = w.getframerate()
        a, b = max(0, int(a * sr)), min(w.getnframes(), int(b * sr))
        if b <= a:
            return None
        w.setpos(a)
        ramki = w.readframes(b - a)
        par = w.getparams()
    out = io.BytesIO()
    with wave.open(out, "wb") as o:
        o.setnchannels(par.nchannels)
        o.setsampwidth(par.sampwidth)
        o.setframerate(par.framerate)
        o.writeframes(ramki)
    return out.getvalue()


# --- czasy zdań w ujęciu (transkrypcja w tle, lokalny faster-whisper) ---
KOLEJKA = queue.LifoQueue()  # najnowsze nagranie pierwsze: lektor czeka na wynik tego, co właśnie nagrał
W_TOKU = set()  # id ujęć czekających na transkrypcję


def tokeny(t):
    return re.findall(r"[^\W_]+", (t or "").casefold())


# large-v3-turbo (pomiar 23.11 na nagraniach Jobsa): 1,3–2,5× szybszy od medium (5–6 s krótkie ujęcie, ~20 s 1,5 min),
# bez zapętleń i dokładniejszy (złapał pominięte „po prostu”, bez fałszywych alarmów medium). 6 wątków: zapas dla nagrywania.
WHISPER_MODEL = "large-v3-turbo"
WHISPER_WATKI = 6
WHISPER_WIAZKA = 5


MODEL_LOCK = threading.Lock()  # jeden model, wywołania po kolei


def wczytaj_model():
    """Model wczytuje się raz (ok. 10 s); serwer robi to od razu przy starcie, żeby pierwsze nagranie nie czekało."""
    global _model
    from faster_whisper import WhisperModel
    with MODEL_LOCK:
        if "_model" not in globals():
            _model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8", cpu_threads=WHISPER_WATKI, local_files_only=True)


def slowa_mowy(zrodlo, podp, przesun=0.0):
    """Słowa mowy [(token, start, koniec)] z pliku albo bajtów WAV (lokalny faster-whisper, bez internetu i limitów)."""
    wczytaj_model()
    with MODEL_LOCK:
        if isinstance(zrodlo, (bytes, bytearray)):
            zrodlo = io.BytesIO(zrodlo)
        seg, _ = _model.transcribe(zrodlo, language="pl", word_timestamps=True, vad_filter=True,
                                   condition_on_previous_text=False, initial_prompt=podp or None, beam_size=WHISPER_WIAZKA)
        return [(tok, float(w.start) + przesun, float(w.end) + przesun) for s in seg for w in s.words for tok in tokeny(w.word)]


def podpowiedz(zdania):
    """Tekst skryptu jako podpowiedź słownictwa (nazwiska); nie wymusza tekstu."""
    return " ".join(z["tekst"] or "" for z in zdania)[:600]


def czasy_zdan(plik, zdania):
    """Cała transkrypcja ujęcia naraz (ujęcia bez kawałków: starsze, przywrócone, po restarcie serwera)."""
    return dopasuj(slowa_mowy(plik, podpowiedz(zdania)), zdania)


def dopasuj(slowa, zdania):
    """({id: [start, koniec]}, {id: [pominięte frazy]}) dla zdań ujęcia. Tolerancyjne: zdanie bez dopasowania pomija.
    Pominięte = co najmniej 2 kolejne słowa skryptu, których nie słychać (albo ≥40% zdania); pojedyncze słowa
    pomijamy, bo Whisper często je przekręca (zwłaszcza nazwiska)."""
    import difflib
    mow = [x[0] for x in slowa]
    ocz = [(z["id"], tokeny(z["tekst"]), re.findall(r"[^\W_]+", z["tekst"] or "")) for z in zdania]
    plaskie = [t for _, ts, _ in ocz for t in ts]
    m = difflib.SequenceMatcher(None, plaskie, mow, autojunk=False)
    kotwice = {}
    for blok in m.get_matching_blocks():
        for o in range(blok.size):
            kotwice[blok.a + o] = blok.b + o
    wyn, rozn, poz = {}, {}, 0
    for kid, ts, oryg in ocz:
        tr = [kotwice[i] for i in range(poz, poz + len(ts)) if i in kotwice]
        if tr and len(tr) >= max(1, len(ts) / 3):
            wyn[kid] = [round(slowa[tr[0]][1], 3), round(slowa[tr[-1]][2], 3)]
            def luka(j):  # mowa między sąsiednimi pewnymi słowami (kotwicami) wokół słowa j skryptu
                lewo = max([kotwice[x] for x in kotwice if x < poz + j], default=-1)
                prawo = min([kotwice[x] for x in kotwice if x > poz + j], default=len(mow))
                return mow[lewo + 1:prawo]

            def podobne(a, j, prog):
                return any(difflib.SequenceMatcher(None, a, x).ratio() >= prog for x in luka(j))
            # podobne słowo w tym samym miejscu (np. „apul” zamiast „apple”) = słychać
            brak = [j for j, tok in enumerate(ts) if poz + j not in kotwice and not podobne(tok, j, 0.7)]
            for j in list(brak):  # dwa słowa sklejone przez Whisper („szatach hare” -> „shatahare”)
                for a, b in ((j - 1, j), (j, j + 1)):
                    if 0 <= a and b < len(ts) and podobne(ts[a] + ts[b], j, 0.75):
                        brak = [x for x in brak if x not in (a, b)]
            frazy, bieg = [], []
            for j in brak + [None]:
                if bieg and (j is None or j != bieg[-1] + 1):
                    if len(bieg) >= 2:
                        frazy.append(" ".join(oryg[x] for x in bieg if x < len(oryg)))
                    bieg = []
                if j is not None:
                    bieg.append(j)
            if not frazy and len(ts) >= 4 and len(brak) >= 0.4 * len(ts):
                frazy = [" ".join(oryg[x] for x in brak if x < len(oryg))]
            if frazy:
                rozn[kid] = frazy
        poz += len(ts)
    return wyn, rozn


def pracownik(film):
    while True:
        ident, plik, zdania = KOLEJKA.get()
        try:
            # plik mógł zostać zarchiwizowany: szukaj po id
            for p in glob.glob(os.path.join(film.nagrania, "*.wav.json")) + glob.glob(os.path.join(film.kosz, "*.wav.json")):
                if czytaj_json(p, {}).get("id") == ident:
                    plik = p[:-5]
                    break
            if os.path.dirname(os.path.abspath(plik)) == os.path.abspath(film.kosz):
                W_TOKU.discard(ident)  # usunięte: nie liczymy (po przywróceniu wraca do kolejki)
                continue
            zd, rozn = czasy_zdan(plik, zdania)
            film.uzupelnij_opis(ident, {"zdania": zd, "slowa": rozn, "model": WHISPER_MODEL})
        except Exception as e:  # brak modelu itp.: rozbieg po prostu nie zadziała
            film.uzupelnij_opis(ident, {"zdania_blad": str(e)[:200]})
        W_TOKU.discard(ident)


_miniatury = {}


def jpeg(p):
    klucz = (p, os.path.getmtime(p))
    if klucz in _miniatury:
        return _miniatury[klucz]
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        im = Image.open(p)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (20, 20, 20))
            bg.paste(im, mask=im.split()[3])
            im = bg
        im = im.convert("RGB")
        im.thumbnail((1280, 1280))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=85)
        wyn = (b.getvalue(), "image/jpeg")
    except Exception:
        wyn = (open(p, "rb").read(), "image/png" if p.lower().endswith(".png") else "image/jpeg")
    _miniatury[klucz] = wyn
    return wyn


def poprawny_wav(b):
    return len(b) > 44 and b[:4] == b"RIFF" and b[8:12] == b"WAVE"


def dlugosc_wav(b):
    try:
        with wave.open(io.BytesIO(b), "rb") as w:
            return round(w.getnframes() / w.getframerate(), 2)
    except Exception:
        return None


PLIK_RE = re.compile(r"^[A-Za-z0-9_.-]{1,80}\.wav$")


def port_zajety(port):
    """Czy ktoś już słucha na porcie, także na 0.0.0.0 / [::]. Windows pozwala wtedy zająć 127.0.0.1:port i przejąć
    ruch innego narzędzia (28.11 tryb komentarza wstał na 8820 i zablokował Choice), więc sprawdzamy połączeniem."""
    import socket
    for host in ("127.0.0.1", "::1"):
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return True
        except OSError:
            pass
    return False


class Obsluga(http.server.BaseHTTPRequestHandler):
    film = None
    port = None

    def log_message(self, *a):
        pass

    def _wyslij(self, kod, dane, typ, extra=None):
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(dane)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(dane)

    def _json(self, kod, obj):
        self._wyslij(kod, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _plik(self, p):
        if not p or not os.path.isfile(p):
            return self._json(404, {"blad": "brak pliku"})
        dane = open(p, "rb").read()
        ext = os.path.splitext(p)[1].lower()
        typ = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4"}.get(ext, "application/octet-stream")
        self._wyslij(200, dane, typ)

    def _host_ok(self):
        return self.headers.get("Host", "") in {f"127.0.0.1:{self.port}", f"localhost:{self.port}"}

    def _api(self):
        f = self.film
        seg = f.segmenty()
        f.zapisz_mapy(seg)
        return dict(tytul=f.tytul, folder=f.nagrania, segmenty=seg, wzorzec=f.stan().get("wzorzec"), liczy=len(W_TOKU), wersja=WERSJA,
                    tlo=os.path.isfile(f.sciezka("tlo.wav")))

    def do_GET(self):
        if not self._host_ok():
            return self._json(403, {"blad": "host"})
        sciezka = unquote(urlsplit(self.path).path)
        f = self.film
        if sciezka in ("/", "/index.html"):
            return self._wyslij(200, open(os.path.join(H, "index.html"), "rb").read(), "text/html; charset=utf-8")
        if sciezka == "/api/segmenty":
            return self._json(200, self._api())
        m = re.match(r"^/plik/([^/]+)$", sciezka)
        if m:
            if not PLIK_RE.match(m.group(1)) or ".." in m.group(1):
                return self._json(404, {"blad": "nie ma"})
            return self._plik(f.sciezka(m.group(1)))
        m = re.match(r"^/zdanie/([^/]+)/([^/]+)$", sciezka)  # jedna wersja zdania
        if m and PLIK_RE.match(m.group(1)) and ID_RE.match(m.group(2)):
            d = f.wycinek_zdania(*m.groups())
            return self._wyslij(200, d, "audio/wav") if d else self._json(404, {"blad": "brak czasów zdania"})
        m = re.match(r"^/zlozony/([^/]+)$", sciezka)
        if m and ID_RE.match(m.group(1)):
            dane, mapa = f.zlozony(m.group(1))
            if not dane:
                return self._json(409, {"blad": mapa})
            return self._wyslij(200, dane, "audio/wav", {"X-Mapa": json.dumps(mapa)})
        m = re.match(r"^/mapa/([^/]+)$", sciezka)  # sama mapa (bez dźwięku) do podświetlania
        if m and ID_RE.match(m.group(1)):
            dane, mapa = f.zlozony(m.group(1))
            return self._json(200 if dane else 409, {"mapa": mapa} if dane else {"blad": mapa})
        m = re.match(r"^/rozbieg/([^/]+)$", sciezka)
        if m and ID_RE.match(m.group(1)):
            d = f.rozbieg_sceny(m.group(1))
            return self._wyslij(200, d, "audio/wav") if d else self._json(404, {"blad": "brak dźwięku poprzedniej sceny"})
        m = re.match(r"^/rozbieg/([^/]+)/([^/]+)$", sciezka)
        if m and ID_RE.match(m.group(1)) and ID_RE.match(m.group(2)):
            d = f.rozbieg(*m.groups())
            return self._wyslij(200, d, "audio/wav") if d else self._json(404, {"blad": "brak czasów zdań"})
        m = re.match(r"^/scena/([^/]+)$", sciezka)  # dźwięk dowolnej wcześniejszej sceny (kontekst)
        if m and ID_RE.match(m.group(1)):
            return self._plik(f.plik_audio(m.group(1)))
        m = re.match(r"^/(obraz|kontekst)/([^/]+)$", sciezka)
        if not m or not ID_RE.match(m.group(2)):
            return self._json(404, {"blad": "nie ma"})
        co, kid = m.groups()
        if co == "obraz":
            p = f.plik_obrazu(kid)
            if not p:
                return self._json(404, {"blad": "brak obrazu"})
            dane, typ = jpeg(p)
            return self._wyslij(200, dane, typ)
        p = f.poprzednia(kid)
        return self._plik(f.plik_audio(p["nr"]) if p else None)

    def _cialo(self, maks):
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 < n <= maks:
            return None
        return self.rfile.read(n)

    def do_POST(self):
        if not self._host_ok():
            return self._json(403, {"blad": "host"})
        orig = self.headers.get("Origin")
        if orig and orig not in {f"http://127.0.0.1:{self.port}", f"http://localhost:{self.port}"}:
            return self._json(403, {"blad": "origin"})
        sciezka = unquote(urlsplit(self.path).path)
        f = self.film
        m = re.match(r"^/nagranie/([^/]+)$", sciezka)
        if m or sciezka == "/tlo":
            dane = self._cialo(MAX_WAV)
            if dane is None:
                return self._json(413, {"blad": "rozmiar"})
            if not poprawny_wav(dane):
                return self._json(400, {"blad": "to nie WAV"})
            try:
                meta = json.loads(self.headers.get("X-Opis") or "{}")
            except ValueError:
                meta = {}
            opis = dict(id=uuid.uuid4().hex, czas=time.time(), dlugosc=dlugosc_wav(dane),
                        szczyt=float(meta.get("szczyt") or 0), znaczniki=[float(x) for x in meta.get("znaczniki", [])][:200])
            if sciezka == "/tlo":
                f.zapisz_tlo(dane, opis)
                return self._json(200, self._api())
            seg = m.group(1)
            s = next((x for x in f.segmenty() if x["id"] == seg), None)
            od = meta.get("od")
            if not s or (od and od not in [k["id"] for k in s["kwestie"]]):
                return self._json(404, {"blad": "nie ma segmentu"})
            ks = s["kwestie"]
            if od:
                ks = ks[[k["id"] for k in ks].index(od):]
                if od == s["kwestie"][0]["id"]:
                    od = None  # pickup od pierwszego zdania = pełne ujęcie
            opis.update(od=od, tekst=[dict(id=k["id"], ekran=k["czytaj"], tekst=czysty(k["czytaj"]), oryginal=k["tekst"]) for k in ks])
            if meta.get("kosz"):
                return self._json(200, dict(self._api(), kosz=f.zapisz_do_kosza(seg, od, dane, opis)))
            plik = f.zapisz(seg, od, dane, opis)
            W_TOKU.add(opis["id"])
            KOLEJKA.put((opis["id"], f.sciezka(plik), opis["tekst"]))
            return self._json(200, dict(self._api(), plik=plik, id=opis["id"]))
        dane = self._cialo(64 * 1024)
        try:
            d = json.loads(dane or b"{}")
        except ValueError:
            return self._json(400, {"blad": "json"})
        if sciezka == "/tekst":
            kid = d.get("id")
            if not isinstance(kid, str) or not ID_RE.match(kid):
                return self._json(400, {"blad": "id"})
            t = d.get("tekst")
            if t is not None and (not isinstance(t, str) or len(t) > 2000):
                return self._json(400, {"blad": "tekst"})
            f.ustaw_zmiane(kid, t)
            return self._json(200, self._api())
        if sciezka == "/wybierz":
            seg, kid, plik = d.get("segment"), d.get("id"), d.get("plik")
            if not (isinstance(seg, str) and ID_RE.match(seg) and isinstance(kid, str) and ID_RE.match(kid)
                    and (plik is None or (isinstance(plik, str) and PLIK_RE.match(plik) and os.path.isfile(f.sciezka(plik))))):
                return self._json(400, {"blad": "dane"})
            f.wybierz(seg, kid, plik)
            return self._json(200, self._api())
        if sciezka in ("/usun", "/przywroc"):
            seg, ident = d.get("segment"), d.get("id")
            if not (isinstance(ident, str) and re.match(r"^[0-9a-f]{32}$", ident)) or \
                    (sciezka == "/usun" and not (isinstance(seg, str) and ID_RE.match(seg))):
                return self._json(400, {"blad": "dane"})
            try:
                ok = f.usun(seg, ident) if sciezka == "/usun" else f.przywroc(ident)
            except OSError:
                return self._json(409, {"blad": "plik jest zajęty, spróbuj za chwilę"})
            if not ok:
                return self._json(404, {"blad": "nie ma takiego nagrania"})
            return self._json(200, dict(self._api(), kosz=ident))
        if sciezka in ("/usun-wersje", "/przywroc-wersje"):
            seg, ident, kid = d.get("segment"), d.get("id"), d.get("zdanie")
            if not (isinstance(ident, str) and re.match(r"^[0-9a-f]{32}$", ident) and isinstance(seg, str) and ID_RE.match(seg)
                    and isinstance(kid, str) and ID_RE.match(kid)):
                return self._json(400, {"blad": "dane"})
            try:
                co = f.usun_wersje(seg, ident, kid) if sciezka == "/usun-wersje" else f.przywroc_wersje(seg, ident, kid)
            except OSError:
                return self._json(409, {"blad": "plik jest zajęty, spróbuj za chwilę"})
            if not co:
                return self._json(404, {"blad": "nie ma takiej wersji"})
            return self._json(200, dict(self._api(), co=co))
        if sciezka == "/wzorzec":
            plik = d.get("plik")
            if plik is not None and not (isinstance(plik, str) and PLIK_RE.match(plik) and os.path.isfile(f.sciezka(plik))):
                return self._json(400, {"blad": "plik"})
            f.ustaw_wzorzec(plik)
            return self._json(200, self._api())
        return self._json(404, {"blad": "nie ma"})


def main():
    a = sys.argv[1:]
    if any(x.lower().endswith(".json") for x in a):  # lista scen z wideo: tryb „wolny komentarz” (komentarz.py)
        import komentarz
        return komentarz.main(a)
    port = 8814
    if "--port" in a:
        i = a.index("--port")
        port = int(a[i + 1])
        del a[i:i + 2]
    nagrania = None
    if "--nagrania" in a:  # inny folder na nagrania (testy)
        i = a.index("--nagrania")
        nagrania = a[i + 1]
        del a[i:i + 2]
    if not a:
        print(__doc__)
        sys.exit(1)
    Obsluga.film = Film(a[0], nagrania)
    Obsluga.port = port
    seg = Obsluga.film.segmenty()
    Obsluga.film.zapisz_mapy(seg)

    class Serwer(http.server.ThreadingHTTPServer):
        allow_reuse_address = False  # na Windowsie SO_REUSEADDR pozwala dwóm serwerom zająć ten sam port
    try:
        if port_zajety(port):
            raise OSError
        srv = Serwer(("127.0.0.1", port), Obsluga)
    except OSError:
        print(f"Port {port} zajęty (nagrywarka albo inne narzędzie). Inny port: --port N")
        sys.exit(1)
    threading.Thread(target=wczytaj_model, daemon=True).start()
    threading.Thread(target=pracownik, args=(Obsluga.film,), daemon=True).start()
    Obsluga.film.uzupelnij_starsze(seg)
    print(f"Nagrywarka lektora: http://127.0.0.1:{port}/  ({sum(len(s['kwestie']) for s in seg)} kwestii w {len(seg)} segmentach)")
    print(f"Nagrania: {Obsluga.film.nagrania}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
