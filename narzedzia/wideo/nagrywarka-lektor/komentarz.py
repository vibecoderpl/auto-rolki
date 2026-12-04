"""Nagrywarka lektora, tryb „wolny komentarz do wideo” (np. RoboNews): na ekranie gra scena ze wstępnego montażu,
lektor mówi o niej swobodnie, bez tekstu do czytania. Kilka podejść na scenę; do filmu idzie najnowsze (albo wybrane).
Po nagraniu transkrypcja z czasami (lokalny Whisper). Tylko 127.0.0.1.

Użycie:
  python serwer.py <lista scen .json> [--port N] [--nagrania DIR]      (plik .json = ten tryb, port 8814; albo python komentarz.py …)

Lista scen (ścieżki wideo względem pliku listy; MP4 H.264 albo WebM):
  {"tytul": "RoboNews #1", "slownik": ["Unitree", …],
   "sceny": [{"id": "01", "tytul": "…", "wideo": "wstepny/01.mp4", "notatka": "…"},
             {"id": "02", "tytul": "…", "wideo": "wstepny/caly.mp4", "od": 42.0, "do": 75.5}]}
  albo sama lista scen. "rola": "cytat" albo "bez_nagrania": true = scena z oryginalnym dźwiękiem, bez nagrania.
  Opcjonalnie "nagrania": folder nagrań względem listy. Inne pola (np. "news", "rola", "zrodlo") są pomijane.

Pliki w <folder listy>/nagrania/ (lista w <odcinek>/04-scenariusz/ -> <odcinek>/06-produkcja/nagranie/nagrania/):
  <id>.wav, <id>.N.wav   podejścia (bez numeru = najnowsze)
  <id>.wav.json          opis podejścia: czas, długość, szczyt, znaczniki, zdarzenia wideo, transkrypt z czasami
  tlo.wav                tło pomieszczenia (room tone)
  stan.json              wybrane podejścia {id sceny: plik}; brak = najnowsze
  kosz/                  usunięte podejścia (nic nie znika z dysku, „Cofnij” przywraca)
  komentarz.json         dla montażu: podejście każdej sceny, mowa od–do, tekst, fragmenty i słowa z czasami (pisze serwer)
  transkrypt.md          cały odcinek do czytania"""
import glob, http.server, json, os, queue, re, subprocess, sys, threading, time, uuid
from urllib.parse import unquote, urlsplit

import serwer as S

H = os.path.dirname(os.path.abspath(__file__))
PORT = 8814  # jak tryb skryptu; 8820 to port Choice (28.11)
LOCK = threading.RLock()
ZAREZERWOWANE = {"tlo", "stan", "komentarz", "transkrypt", "kosz"}
ZDARZENIA = {"start", "pauza", "wznow", "koniec", "skok"}
TYPY = {".mp4": "video/mp4", ".m4v": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime", ".mkv": "video/x-matroska",
        ".wav": "audio/wav"}


class Odcinek:
    def __init__(self, lista, nagrania=None):
        self.lista = os.path.abspath(lista)
        self.baza = os.path.dirname(self.lista)
        dane = json.load(open(self.lista, encoding="utf-8"))
        sceny = dane if isinstance(dane, list) else dane.get("sceny") or []
        self.tytul = (dane.get("tytul") if isinstance(dane, dict) else None) or os.path.basename(self.baza)
        self.slownik = [str(x) for x in (dane.get("slownik") or [])] if isinstance(dane, dict) else []
        self.sceny, self.kolej = {}, []
        for s in sceny:  # tolerancyjnie: id albo nr (jak sceny.json filmów), wideo albo plik/klip, notatka albo punkty
            k = S.id_sceny(s.get("id") or s.get("nr") or "")
            if not S.ID_RE.match(k) or k in ZAREZERWOWANE or k in self.sceny:
                raise SystemExit(f"Zły albo powtórzony id sceny: {s.get('id') or s.get('nr')!r} (litery, cyfry, - i _; nie: {', '.join(sorted(ZAREZERWOWANE))})")
            w = s.get("wideo") or s.get("plik") or s.get("klip")
            od, do = s.get("od"), s.get("do")
            nt = s.get("notatka") or s.get("punkty") or ""
            self.sceny[k] = dict(id=k, tytul=s.get("tytul") or s.get("temat") or "", notatka=" · ".join(nt) if isinstance(nt, list) else nt, wideo=w,
                                 plik_wideo=os.path.normpath(os.path.join(self.baza, w)) if w else None,
                                 od=float(od) if od is not None else None, do=float(do) if do is not None else None,
                                 rola=s.get("rola") or "", bez_nagrania=bool(s.get("bez_nagrania")) or s.get("rola") == "cytat")
            self.kolej.append(k)
        if not self.kolej:
            raise SystemExit("Lista scen jest pusta")
        z_listy = dane.get("nagrania") if isinstance(dane, dict) else None  # opcjonalnie: folder nagrań względem listy
        if nagrania:
            self.nagrania = os.path.abspath(nagrania)
        elif isinstance(z_listy, str) and z_listy.strip():
            self.nagrania = os.path.normpath(os.path.join(self.baza, z_listy))
        elif os.path.basename(self.baza) == "04-scenariusz":  # układ folderów filmu: nagrania jak w trybie skryptu
            self.nagrania = os.path.join(os.path.dirname(self.baza), "06-produkcja", "nagranie", "nagrania")
        else:
            self.nagrania = os.path.join(self.baza, "nagrania")
        os.makedirs(self.nagrania, exist_ok=True)
        self.kosz = os.path.join(self.nagrania, "kosz")
        self._dl = {}

    def sciezka(self, nazwa):
        return os.path.join(self.nagrania, nazwa)

    # --- wideo ---
    def dlugosc_wideo(self, sc):
        """Długość sceny w sekundach: do − od albo czas pliku (ffprobe, zapamiętany)."""
        p = sc["plik_wideo"]
        if not p or not os.path.isfile(p):
            return None
        klucz = (p, os.path.getmtime(p))
        if klucz not in self._dl:
            try:
                r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                   capture_output=True, text=True, timeout=20)
                self._dl[klucz] = float(r.stdout.strip())
            except (OSError, ValueError, subprocess.SubprocessError):
                self._dl[klucz] = None
        cale = self._dl[klucz]
        a = sc["od"] or 0.0
        b = sc["do"] if sc["do"] is not None else cale
        return round(b - a, 2) if b is not None else None

    # --- podejścia ---
    def lista_ujec(self, k):
        wzor = re.compile(rf"^{re.escape(k)}(?:\.(\d+))?\.wav$")
        wyn = []
        for p in glob.glob(os.path.join(self.nagrania, glob.escape(k) + "*.wav")):
            n = os.path.basename(p)
            if not wzor.match(n):
                continue
            opis = S.czytaj_json(p + ".json", {})
            wyn.append(dict(plik=n, czas=opis.get("czas") or os.path.getmtime(p), opis=opis))
        return sorted(wyn, key=lambda u: u["czas"])

    def stan(self):
        st = S.czytaj_json(self.sciezka("stan.json"), {})
        st.setdefault("sceny", {})
        return st

    def wybrane(self, k, uj=None, st=None):
        """Podejście, które idzie do filmu: wybrane przez lektora albo najnowsze."""
        uj = uj if uj is not None else self.lista_ujec(k)
        wyb = (st or self.stan())["sceny"].get(k)
        return next((u for u in uj if u["plik"] == wyb), None) or (uj[-1] if uj else None)

    def _przemianuj(self, stara, nowa):
        os.replace(self.sciezka(stara), self.sciezka(nowa))
        if os.path.isfile(self.sciezka(stara) + ".json"):
            os.replace(self.sciezka(stara) + ".json", self.sciezka(nowa) + ".json")
        st = self.stan()
        for k, v in list(st["sceny"].items()):
            if v == stara:
                st["sceny"][k] = nowa
        S.zapisz_json(self.sciezka("stan.json"), st)

    def _wolna(self, k):
        n = 1
        while os.path.exists(self.sciezka(f"{k}.{n}.wav")):
            n += 1
        return f"{k}.{n}.wav"

    def _archiwizuj(self, k):
        if os.path.isfile(self.sciezka(k + ".wav")):
            self._przemianuj(k + ".wav", self._wolna(k))

    def _do_kosza(self, nazwa):
        os.makedirs(self.kosz, exist_ok=True)
        cel = os.path.join(self.kosz, time.strftime("%Y%m%d-%H%M%S-") + nazwa)
        while os.path.exists(cel):
            cel = cel[:-4] + "_.wav"
        return cel

    def zapisz(self, k, dane, meta):
        """Nowe podejście sceny: staje się <id>.wav i idzie do filmu (poprzednie zostają jako .N)."""
        with LOCK:
            self._archiwizuj(k)
            cel = self.sciezka(k + ".wav")
            with open(cel + ".tmp", "wb") as f:
                f.write(dane)
            os.replace(cel + ".tmp", cel)
            S.zapisz_json(cel + ".json", meta)
            st = self.stan()
            st["sceny"].pop(k, None)
            S.zapisz_json(self.sciezka("stan.json"), st)
        return k + ".wav"

    def zapisz_do_kosza(self, k, dane, meta):
        """„Wyrzuć” w trakcie nagrania: od razu do kosza (da się cofnąć)."""
        with LOCK:
            cel = self._do_kosza(k + ".wav")
            with open(cel, "wb") as f:
                f.write(dane)
            S.zapisz_json(cel + ".json", dict(meta, usuniete=dict(z=k + ".wav", scena=k, czas=time.time(), wybor=False, nowe=True)))
        return meta["id"]

    def usun(self, k, ident):
        with LOCK:
            u = next((x for x in self.lista_ujec(k) if x["opis"].get("id") == ident), None)
            if not u:
                return False
            plik = u["plik"]
            cel = self._do_kosza(plik)
            os.replace(self.sciezka(plik), cel)  # plik otwarty gdzie indziej -> OSError, nic się nie zmienia
            if os.path.isfile(self.sciezka(plik) + ".json"):
                os.replace(self.sciezka(plik) + ".json", cel + ".json")
            st = self.stan()
            wyb = st["sceny"].get(k) == plik
            if wyb:
                del st["sceny"][k]
                S.zapisz_json(self.sciezka("stan.json"), st)
            S.zapisz_json(cel + ".json", dict(u["opis"], usuniete=dict(z=plik, scena=k, czas=time.time(), wybor=wyb)))
            if plik == k + ".wav":  # <id>.wav = zawsze najnowsze podejście
                reszta = self.lista_ujec(k)
                if reszta:
                    self._przemianuj(reszta[-1]["plik"], plik)
            self.zapisz_wynik()
            return True

    def przywroc(self, ident):
        with LOCK:
            p = next((x for x in glob.glob(os.path.join(self.kosz, "*.wav.json")) if S.czytaj_json(x, {}).get("id") == ident), None)
            if not p:
                return False
            o = S.czytaj_json(p, {})
            us = o.pop("usuniete", {})
            k = us.get("scena")
            if k not in self.sceny:
                return False
            glowny = self.sciezka(k + ".wav")
            if not os.path.isfile(glowny):
                cel = k + ".wav"
            elif (o.get("czas") or 0) > (S.czytaj_json(glowny + ".json", {}).get("czas") or 0):
                self._archiwizuj(k)
                cel = k + ".wav"
            else:
                cel = self._wolna(k)
            os.replace(p[:-5], self.sciezka(cel))
            o.pop("transkrypt_blad", None)
            S.zapisz_json(self.sciezka(cel) + ".json", o)
            os.remove(p)
            if us.get("wybor"):
                st = self.stan()
                st["sceny"][k] = cel
                S.zapisz_json(self.sciezka("stan.json"), st)
            self.zapisz_wynik()
        self.uzupelnij()
        return True

    def wybierz(self, k, plik):
        with LOCK:
            st = self.stan()
            if plik:
                st["sceny"][k] = plik
            else:
                st["sceny"].pop(k, None)
            S.zapisz_json(self.sciezka("stan.json"), st)
            self.zapisz_wynik()

    def zapisz_tlo(self, dane, meta):
        with LOCK:
            self._archiwizuj("tlo")
            cel = self.sciezka("tlo.wav")
            with open(cel + ".tmp", "wb") as f:
                f.write(dane)
            os.replace(cel + ".tmp", cel)
            S.zapisz_json(cel + ".json", meta)
            self.zapisz_wynik()

    def uzupelnij_opis(self, ident, pola):
        with LOCK:
            for p in glob.glob(os.path.join(self.nagrania, "*.wav.json")) + glob.glob(os.path.join(self.kosz, "*.wav.json")):
                o = S.czytaj_json(p, {})
                if o.get("id") == ident:
                    o.update(pola)
                    S.zapisz_json(p, o)
                    return

    # --- transkrypcja w tle ---
    def podpowiedz(self, k):
        """Słownictwo dla Whispera (nazwy własne); nie wymusza tekstu."""
        sc = self.sceny[k]
        return " ".join(x for x in [", ".join(self.slownik), S.czysty(sc["tytul"]), S.czysty(sc["notatka"])] if x)[:600]

    def uzupelnij(self):
        """Podejścia bez transkryptu (nowe, przywrócone, po restarcie serwera) do kolejki."""
        for k in self.kolej:
            for u in self.lista_ujec(k):
                o = u["opis"]
                if "transkrypt" in o or o.get("transkrypt_blad") or not o.get("id") or o["id"] in W_TOKU:
                    continue
                W_TOKU.add(o["id"])
                KOLEJKA.put((o["id"], self.sciezka(u["plik"]), self.podpowiedz(k)))

    # --- dla strony i montażu ---
    def sceny_api(self):
        st = self.stan()
        wyn = []
        for k in self.kolej:
            sc = self.sceny[k]
            uj = self.lista_ujec(k)
            z = self.wybrane(k, uj, st)
            tr = z["opis"].get("transkrypt") if z else None
            wyn.append(dict(id=k, tytul=sc["tytul"], notatka=sc["notatka"], od=sc["od"], do=sc["do"], rola=sc["rola"], bez_nagrania=sc["bez_nagrania"],
                            wideo=bool(sc["plik_wideo"] and os.path.isfile(sc["plik_wideo"])), dlugosc_wideo=self.dlugosc_wideo(sc),
                            nagrane=bool(z), z=z["plik"] if z else None,
                            tekst=tr["tekst"] if tr else None, mowa=tr["mowa"] if tr else None,
                            ujecia=[dict(id=u["opis"].get("id"), plik=u["plik"], czas=u["czas"], dlugosc=u["opis"].get("dlugosc"),
                                         przester=u["opis"].get("szczyt", 0) >= S.PRZESTER, uzyte=bool(z and u["plik"] == z["plik"]),
                                         liczy="transkrypt" not in u["opis"] and not u["opis"].get("transkrypt_blad"),
                                         blad=u["opis"].get("transkrypt_blad"), wideo=u["opis"].get("wideo", []),
                                         tekst=(u["opis"].get("transkrypt") or {}).get("tekst"))
                                    for u in uj]))
        return wyn

    def zapisz_wynik(self):
        """komentarz.json (montaż) i transkrypt.md (do czytania) z podejść, które idą do filmu."""
        with LOCK:
            st = self.stan()
            sceny, md = [], [f"# {self.tytul} · komentarz (transkrypt)", "",
                             "Podejścia, które idą do filmu. Transkrypcja automatyczna (Whisper), może się mylić.", ""]
            for k in self.kolej:
                sc = self.sceny[k]
                z = self.wybrane(k, None, st)
                o = z["opis"] if z else {}
                tr = o.get("transkrypt")
                dw = self.dlugosc_wideo(sc)
                mowa = tr["mowa"] if tr else None
                sceny.append(dict(id=k, tytul=sc["tytul"], rola=sc["rola"], bez_nagrania=sc["bez_nagrania"], wideo=sc["wideo"], wideo_od=sc["od"], wideo_do=sc["do"], dlugosc_wideo=dw,
                                  plik=z["plik"] if z else None, dlugosc_nagrania=o.get("dlugosc"),
                                  mowa_od=mowa[0] if mowa else None, mowa_do=mowa[1] if mowa else None,
                                  dlugosc_mowy=round(mowa[1] - mowa[0], 2) if mowa else None,
                                  tekst=tr["tekst"] if tr else None, fragmenty=tr["fragmenty"] if tr else [],
                                  znaczniki=o.get("znaczniki", []), wideo_zdarzenia=o.get("wideo", []),
                                  transkrypt=("gotowy" if tr else "błąd" if o.get("transkrypt_blad") else "liczy się") if z else None))
                naglowek = f"## {k} · {sc['tytul']}" if sc["tytul"] else f"## {k}"
                if not z:
                    md += [naglowek + (" · bez nagrania (oryginalny dźwięk)" if sc["bez_nagrania"] else " · nie nagrane"), ""]
                    continue
                dl = f"mowa {mowa[1] - mowa[0]:.1f} s".replace(".", ",") if mowa else "mowa ?"
                md += [f"{naglowek} · {dl}" + (f" · scena {dw:.1f} s".replace(".", ",") if dw else ""), "",
                       tr["tekst"] if tr else ("(transkrypcja się nie udała)" if o.get("transkrypt_blad") else "(transkrypcja się liczy)"), ""]
            tlo = "tlo.wav" if os.path.isfile(self.sciezka("tlo.wav")) else None
            S.zapisz_json(self.sciezka("komentarz.json"), dict(
                jak=("Wolny komentarz lektora do scen wstępnego montażu: jedno nagranie (`plik`) na scenę, do filmu idzie najnowsze "
                     "podejście albo wybrane przez lektora. Długość sceny dopasuj do głosu (`mowa_od`–`mowa_do`, s w pliku), nie "
                     "odwrotnie. `fragmenty` = fragmenty mowy z czasami w pliku (Whisper, przybliżone; zwykle zdania), `slowa` w nich "
                     "= słowa z czasami. `wideo_zdarzenia` = [sekunda nagrania, sekunda sceny od jej początku, zdarzenie]: co lektor "
                     "widział, gdy mówił (start = wideo ruszyło, pauza/wznow = zatrzymał je kliknięciem, koniec = scena się "
                     "skończyła, mówił dalej przy ostatniej klatce). `znaczniki` = sekundy nagrania z pomyłką (powtarza po nich). Na brzegach "
                     "plików jest klik i cisza: tnij do mowy. `tlo` = cisza pokoju do odszumiania. `bez_nagrania` = scena z oryginalnym dźwiękiem (np. cytat): bez głosu lektora, "
                     "dźwięk klipu zostaje. Ścieżki `wideo` względem listy "
                     "scen; pliki źródłowe zostają bez zmian."),
                tytul=self.tytul, lista=self.lista, tlo=tlo, sceny=sceny))
            with open(self.sciezka("transkrypt.md.tmp"), "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(md).rstrip() + "\n")
            os.replace(self.sciezka("transkrypt.md.tmp"), self.sciezka("transkrypt.md"))


def transkrybuj(plik, podp):
    """Transkrypt swobodnej mowy: fragmenty i słowa z czasami (lokalny faster-whisper, ten sam model co w trybie skryptu)."""
    S.wczytaj_model()
    with S.MODEL_LOCK:
        segs, _ = S._model.transcribe(plik, language="pl", word_timestamps=True, vad_filter=True,
                                      condition_on_previous_text=False, initial_prompt=podp or None, beam_size=S.WHISPER_WIAZKA)
        seg = [(s, [dict(w=w.word.strip(), od=round(float(w.start), 2), do=round(float(w.end), 2)) for w in (s.words or [])
                    if w.word.strip()]) for s in segs]
    fr = []
    for s, sl in seg:  # Whisper daje kawałki do ~30 s; montaż potrzebuje zdań: tniemy po słowie z . ? ! …
        bieg = []
        for w in sl:
            bieg.append(w)
            if re.search(r"[.?!…]$", w["w"]) and not re.fullmatch(r"(?:[A-ZŁŚŻŹĆŃÓĘĄ]|np|tj|tzn|ok|dr|ul|godz|mln|mld|tys|proc|r|w)\.", w["w"]):
                fr.append(bieg)
                bieg = []
        if bieg:
            fr.append(bieg)
        if not sl and s.text.strip():
            fr.append([dict(w=s.text.strip(), od=round(float(s.start), 2), do=round(float(s.end), 2))])
    fr = [dict(od=b[0]["od"], do=b[-1]["do"], tekst=" ".join(w["w"] for w in b), slowa=b) for b in fr]
    slowa = [w for f in fr for w in f["slowa"]]
    return dict(tekst=" ".join(f["tekst"] for f in fr), fragmenty=fr,
                mowa=[slowa[0]["od"], slowa[-1]["do"]] if slowa else None, model=S.WHISPER_MODEL)


KOLEJKA = queue.LifoQueue()  # najnowsze pierwsze: lektor czeka na to, co właśnie nagrał
W_TOKU = set()


def pracownik(odc):
    while True:
        ident, plik, podp = KOLEJKA.get()
        try:
            for p in glob.glob(os.path.join(odc.nagrania, "*.wav.json")) + glob.glob(os.path.join(odc.kosz, "*.wav.json")):
                if S.czytaj_json(p, {}).get("id") == ident:  # plik mógł zmienić nazwę (archiwum, kosz)
                    plik = p[:-5]
                    break
            if os.path.dirname(os.path.abspath(plik)) == os.path.abspath(odc.kosz):
                W_TOKU.discard(ident)  # usunięte: po przywróceniu wraca do kolejki
                continue
            odc.uzupelnij_opis(ident, {"transkrypt": transkrybuj(plik, podp)})
        except Exception as e:
            odc.uzupelnij_opis(ident, {"transkrypt_blad": str(e)[:200]})
        W_TOKU.discard(ident)
        odc.zapisz_wynik()


class Obsluga(http.server.BaseHTTPRequestHandler):
    odc = None
    port = None

    def log_message(self, *a):
        pass

    def _wyslij(self, kod, dane, typ):
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(dane)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(dane)

    def _json(self, kod, obj):
        self._wyslij(kod, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _strumien(self, p):
        """Plik z obsługą Range (206): przewijanie wideo i dźwięku w przeglądarce, bez wczytywania całości do pamięci."""
        if not p or not os.path.isfile(p):
            return self._json(404, {"blad": "brak pliku"})
        rozm = os.path.getsize(p)
        a, b, kod = 0, rozm - 1, 200
        m = re.match(r"^bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                a = int(m.group(1))
                b = min(int(m.group(2)), rozm - 1) if m.group(2) else rozm - 1
            else:
                a = max(0, rozm - int(m.group(2)))
            if a >= rozm or a > b:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{rozm}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            kod = 206
        self.send_response(kod)
        self.send_header("Content-Type", TYPY.get(os.path.splitext(p)[1].lower(), "application/octet-stream"))
        self.send_header("Content-Length", str(b - a + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        if kod == 206:
            self.send_header("Content-Range", f"bytes {a}-{b}/{rozm}")
        self.end_headers()
        try:
            with open(p, "rb") as f:
                f.seek(a)
                zostalo = b - a + 1
                while zostalo > 0:
                    kaw = f.read(min(1 << 20, zostalo))
                    if not kaw:
                        break
                    self.wfile.write(kaw)
                    zostalo -= len(kaw)
        except (ConnectionError, OSError):
            pass  # przeglądarka przerwała (przewijanie): normalne

    def _host_ok(self):
        return self.headers.get("Host", "") in {f"127.0.0.1:{self.port}", f"localhost:{self.port}"}

    def _api(self):
        o = self.odc
        return dict(tryb="komentarz", tytul=o.tytul, folder=o.nagrania, sceny=o.sceny_api(), liczy=len(W_TOKU), wersja=S.WERSJA,
                    tlo=os.path.isfile(o.sciezka("tlo.wav")))

    def do_GET(self):
        if not self._host_ok():
            return self._json(403, {"blad": "host"})
        sciezka = unquote(urlsplit(self.path).path)
        o = self.odc
        if sciezka in ("/", "/index.html"):
            return self._wyslij(200, open(os.path.join(H, "komentarz.html"), "rb").read(), "text/html; charset=utf-8")
        if sciezka == "/api/sceny":
            return self._json(200, self._api())
        m = re.match(r"^/wideo/([^/]+)$", sciezka)
        if m and m.group(1) in o.sceny:
            return self._strumien(o.sceny[m.group(1)]["plik_wideo"])
        m = re.match(r"^/plik/([^/]+)$", sciezka)
        if m and S.PLIK_RE.match(m.group(1)) and ".." not in m.group(1):
            return self._strumien(o.sciezka(m.group(1)))
        return self._json(404, {"blad": "nie ma"})

    def _cialo(self, maks):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if 0 < n <= maks else None

    def do_POST(self):
        if not self._host_ok():
            return self._json(403, {"blad": "host"})
        orig = self.headers.get("Origin")
        if orig and orig not in {f"http://127.0.0.1:{self.port}", f"http://localhost:{self.port}"}:
            return self._json(403, {"blad": "origin"})
        sciezka = unquote(urlsplit(self.path).path)
        o = self.odc
        m = re.match(r"^/nagranie/([^/]+)$", sciezka)
        if m or sciezka == "/tlo":
            dane = self._cialo(S.MAX_WAV)  # najpierw całe ciało: odpowiedź przed odczytem zrywa połączenie
            if m and m.group(1) not in o.sceny:
                return self._json(404, {"blad": "nie ma sceny"})
            if dane is None:
                return self._json(413, {"blad": "rozmiar"})
            if not S.poprawny_wav(dane):
                return self._json(400, {"blad": "to nie WAV"})
            try:
                meta = json.loads(self.headers.get("X-Opis") or "{}")
            except ValueError:
                meta = {}
            wid = []
            for z in (meta.get("wideo") or [])[:500]:  # [sekunda nagrania, sekunda wideo, zdarzenie]
                try:
                    if z[2] in ZDARZENIA:
                        wid.append([round(float(z[0]), 2), round(float(z[1]), 2), z[2]])
                except (TypeError, ValueError, IndexError):
                    pass
            opis = dict(id=uuid.uuid4().hex, czas=time.time(), dlugosc=S.dlugosc_wav(dane), szczyt=float(meta.get("szczyt") or 0),
                        znaczniki=[float(x) for x in meta.get("znaczniki", [])][:200], wideo=wid)
            if sciezka == "/tlo":
                opis.pop("wideo")
                o.zapisz_tlo(dane, opis)
                return self._json(200, self._api())
            k = m.group(1)
            if o.sceny[k]["bez_nagrania"]:
                return self._json(409, {"blad": "ta scena jest bez nagrania (oryginalny dźwięk)"})
            if meta.get("kosz"):
                return self._json(200, dict(self._api(), kosz=o.zapisz_do_kosza(k, dane, opis)))
            plik = o.zapisz(k, dane, opis)
            W_TOKU.add(opis["id"])
            KOLEJKA.put((opis["id"], o.sciezka(plik), o.podpowiedz(k)))
            o.zapisz_wynik()
            return self._json(200, dict(self._api(), plik=plik, id=opis["id"]))
        try:
            d = json.loads(self._cialo(64 * 1024) or b"{}")
        except ValueError:
            return self._json(400, {"blad": "json"})
        if sciezka == "/wybierz":
            k, plik = d.get("scena"), d.get("plik")
            if k not in o.sceny or not (plik is None or (isinstance(plik, str) and S.PLIK_RE.match(plik)
                                                          and any(u["plik"] == plik for u in o.lista_ujec(k)))):
                return self._json(400, {"blad": "dane"})
            o.wybierz(k, plik)
            return self._json(200, self._api())
        if sciezka in ("/usun", "/przywroc"):
            k, ident = d.get("scena"), d.get("id")
            if not (isinstance(ident, str) and re.match(r"^[0-9a-f]{32}$", ident)) or (sciezka == "/usun" and k not in o.sceny):
                return self._json(400, {"blad": "dane"})
            try:
                ok = o.usun(k, ident) if sciezka == "/usun" else o.przywroc(ident)
            except OSError:
                return self._json(409, {"blad": "plik jest zajęty, spróbuj za chwilę"})
            if not ok:
                return self._json(404, {"blad": "nie ma takiego nagrania"})
            return self._json(200, dict(self._api(), kosz=ident))
        return self._json(404, {"blad": "nie ma"})


def uruchom(lista, port=None, nagrania=None):
    port = port or PORT
    Obsluga.odc = odc = Odcinek(lista, nagrania)
    Obsluga.port = port

    class Serwer(http.server.ThreadingHTTPServer):
        allow_reuse_address = False  # na Windowsie SO_REUSEADDR pozwala dwóm serwerom zająć ten sam port
        daemon_threads = True
    try:
        if S.port_zajety(port):
            raise OSError
        srv = Serwer(("127.0.0.1", port), Obsluga)
    except OSError:
        print(f"Port {port} zajęty (nagrywarka albo inne narzędzie). Inny port: --port N")
        sys.exit(1)
    odc.zapisz_wynik()
    threading.Thread(target=S.wczytaj_model, daemon=True).start()
    threading.Thread(target=pracownik, args=(odc,), daemon=True).start()
    odc.uzupelnij()
    brak = [k for k in odc.kolej if not (odc.sceny[k]["plik_wideo"] and os.path.isfile(odc.sceny[k]["plik_wideo"]))]
    print(f"Nagrywarka lektora, komentarz do wideo: http://127.0.0.1:{port}/  ({len(odc.kolej)} scen · {odc.tytul})")
    if brak:
        print(f"Brak pliku wideo dla scen: {', '.join(brak)}")
    print(f"Nagrania: {odc.nagrania}")
    srv.serve_forever()


def main(a=None):
    a = list(sys.argv[1:] if a is None else a)
    port = nagrania = None
    if "--port" in a:
        i = a.index("--port")
        port = int(a[i + 1])
        del a[i:i + 2]
    if "--nagrania" in a:
        i = a.index("--nagrania")
        nagrania = a[i + 1]
        del a[i:i + 2]
    if not a:
        print(__doc__)
        sys.exit(1)
    uruchom(a[0], port, nagrania)


if __name__ == "__main__":
    main()
