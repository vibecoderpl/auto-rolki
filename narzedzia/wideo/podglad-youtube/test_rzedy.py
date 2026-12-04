"""Test trybów rozszerzenia na makietach strony głównej YouTube w Brave (prawdziwy feed bez logowania jest pusty).
Wymaga Playwright i Brave. Uruchomienie: python -X utf8 test_rzedy.py

Makieta: ciąg znaków, jeden znak = jeden element ytd-rich-item-renderer:
  r zwykły kafelek filmu | a reklama/inny kafelek (bez linku /watch) | h ukryty (hidden) z linkiem | e pusty slot (wysokość 0)
"""
import json
import importlib.util
import os
import socket
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import expect, sync_playwright

EXT = Path(__file__).resolve().parent
import sys
from pathlib import Path
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
USTAWIENIA, args = wczytaj(sys.argv[1:])
PUBLIKACJA = USTAWIENIA["folder_filmu"] / "07-publikacja"
BRAVE = os.environ.get("BRAVE_PATH", "C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe")

MOCK = """([kol, spec]) => {
  let g = document.getElementById('mock');
  if (!g) { g = document.createElement('div'); g.id = 'mock';
    g.style.cssText = 'position:absolute;top:60px;left:240px;right:0;background:#fff;z-index:9999;display:grid;gap:24px 16px;padding:24px;min-height:3500px;align-content:start';
    document.body.appendChild(g); }
  g.style.gridTemplateColumns = 'repeat(' + kol + ',1fr)';
  const mk = (t, c) => { const e = document.createElement(t); if (c) e.style.cssText = c; return e; };
  const start = g.children.length;
  [...spec].forEach((typ, j) => { const i = start + j;
    const it = mk('ytd-rich-item-renderer', 'display:block;width:100%'); it.dataset.t = typ; g.appendChild(it);
    if (typ === 'e') return;                                   // pusty slot: bez zawartości
    if (typ === 'h') { it.hidden = true; it.style.display = 'none'; }
    const ct = mk('div');
    if (typ === 'a') {
      ct.appendChild(mk('div', 'aspect-ratio:16/9;border-radius:12px;background:#c33'));
      const h = mk('h3'); h.textContent = 'Reklama ' + i; ct.appendChild(h);
    } else {
      const lk = mk('yt-lockup-view-model'), a = mk('a'); a.href = '/watch?v=x' + i;
      a.appendChild(mk('div', 'aspect-ratio:16/9;border-radius:12px;background:#' + (i % 2 ? 'bbb' : '999')));
      const m = mk('div', 'padding:10px 0'), h = mk('h3'); h.textContent = 'Film ' + i; m.appendChild(h);
      lk.appendChild(a); lk.appendChild(m); ct.appendChild(lk);
    }
    it.appendChild(ct);
  });
}"""

# liczy zwykłe widoczne kafelki (po data-t), pozycje podmienionych wśród nich, ich rzędy i liczbę w pierwszym rzędzie
INFO = """() => { const g = document.getElementById('mock');
  const reg = [...g.children].filter(e => e.dataset.t === 'r' && e.getBoundingClientRect().height > 20);
  const top = e => Math.round(e.getBoundingClientRect().top + scrollY);
  const n = reg.length ? reg.filter(e => top(e) === top(reg[0])).length : 0;
  const pv = reg.map((e, i) => e.hasAttribute('data-pv-host') ? i : -1).filter(i => i >= 0);
  const tops = pv.map(i => top(reg[i]));
  const zepsuty = [...g.children].filter(e => e.dataset.t !== 'r' && e.hasAttribute('data-pv-host')).length;
  const kolumny = new Set(pv.map(i => Math.round(reg[i].getBoundingClientRect().left))).size;
  return { regular: reg.length, n, pv, rzedow: new Set(tops).size, kolumny, tiles: document.querySelectorAll('.pv-tile').length,
           litery: [...document.querySelectorAll('.pv-tile')].map(t => t.dataset.pvk), podmienionoNieZwykle: zepsuty }; }"""

# nazwa, kolumny, spec, tryb, czekaj s, warunek(r) -> bool
SCEN = [
    ("4 kol, ukryte+puste sloty+reklamy, wszystkie 3 w jednym rzędzie od pozycji 2n", 4,
     "rrrhrrraarrerrrrreerrrrrerrrrrrr", "porownaj", 4,
     lambda r: r["tiles"] == 3 and r["rzedow"] == 1 and min(r["pv"]) >= 2 * r["n"] and r["podmienionoNieZwykle"] == 0),
    ("3 kol, same zwykłe", 3, "r" * 18, "porownaj", 4,
     lambda r: r["tiles"] == 3 and r["rzedow"] == 1 and min(r["pv"]) >= 2 * r["n"]),
    ("2 kol: po 3 s w kilku rzędach", 2, "r" * 14, "porownaj", 6,
     lambda r: r["tiles"] == 3 and r["rzedow"] >= 2 and min(r["pv"]) >= 2 * r["n"]),
    ("4 kol, mało zwykłych (6): czekamy, nic nie stawiamy", 4, "rrrrrrhhhh", "porownaj", 4,
     lambda r: r["tiles"] == 0),
    ("szukaj, 4 kol, 40 zwykłych: jeden kafelek na pozycji od 2n do 30", 4, "r" * 40, "szukaj", 4,
     lambda r: r["tiles"] == 1 and 2 * r["n"] <= r["pv"][0] < 30),
]


@contextmanager
def serwer_oceny(wybor):
    class Obsluga(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == "/wybory":
                typ = "application/json"
                tresc = json.dumps(wybor).encode()
            elif self.path in {f"/miniatura_{k}.jpg" for k in wybor["miniatury"]}:
                typ = "image/jpeg"
                tresc = b"test kafelkow sprawdza uklad, nie dekodowanie obrazu"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", typ)
            self.end_headers()
            self.wfile.write(tresc)

    with ThreadingHTTPServer(("127.0.0.1", 0), Obsluga) as serwer:
        watek = Thread(target=serwer.serve_forever, daemon=True)
        watek.start()
        try:
            yield serwer.server_port
        finally:
            serwer.shutdown()
            watek.join()


@contextmanager
def przegladarka():
    with sync_playwright() as p, TemporaryDirectory(prefix="pv-brave-") as profil:
        ctx = p.chromium.launch_persistent_context(profil, executable_path=BRAVE, headless=True,
            args=[f"--disable-extensions-except={EXT}", f"--load-extension={EXT}", "--headless=new"],
            viewport={"width": 1500, "height": 950}, ignore_default_args=["--disable-extensions"])
        try:
            ctx.route("https://www.youtube.com/**", lambda trasa: trasa.fulfill(
                content_type="text/html", body="<!doctype html><html><body></body></html>"))
            sw = next(iter(ctx.service_workers), None) or ctx.wait_for_event("serviceworker", timeout=10_000)
            assert sw.url.startswith("chrome-extension://"), sw.url
            yield ctx, sw
        finally:
            ctx.close()


@contextmanager
def prawdziwy_serwer_oceny(ile=4):
    spec = importlib.util.spec_from_file_location("serwer_oceny_filmu", PUBLIKACJA / "serwer.py")
    serwer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(serwer)
    pakiet = json.loads((PUBLIKACJA / "paczka.json").read_text(encoding="utf-8"))
    wybor = {"tytul": pakiet["tytul"], "wlasny": "Własny tytuł", "uwagi": "Zostaw uwagi",
             "miniatury": list(pakiet["miniatury"])[:ile]}
    with TemporaryDirectory(prefix="pv-zapis-") as tmp:
        serwer.WYBOR = str(Path(tmp) / "wybor.json")
        serwer.zapisz(wybor)
        with serwer.Serwer(("127.0.0.1", 0), serwer.Obsluga) as instancja:
            port = instancja.server_port
            serwer.HOSTY = {f"127.0.0.1:{port}"}
            serwer.ORIGINY = {f"http://127.0.0.1:{port}"}
            watek = Thread(target=instancja.serve_forever, daemon=True)
            watek.start()
            try:
                yield port, wybor, Path(serwer.WYBOR)
            finally:
                instancja.shutdown()
                watek.join()


def ustaw_serwer(sw, port, tryb):
    sw.evaluate("(s) => chrome.storage.local.set(s)", {
        "port": port, "glowna": None, "glownaPort": None, "status": None, "przesuniecie": 0,
    })
    if tryb is None:
        sw.evaluate("chrome.storage.local.remove('tryb')")
    else:
        sw.evaluate("(tryb) => chrome.storage.local.set({tryb})", tryb)


def otworz_youtube(ctx, kol, spec):
    pg = ctx.new_page()
    pg.goto("https://www.youtube.com/", wait_until="domcontentloaded")
    pg.evaluate(MOCK, [kol, spec])
    return pg


def uruchom(ctx, sw, port, kol, spec, tryb, czekaj):
    ustaw_serwer(sw, port, tryb)
    pg = otworz_youtube(ctx, kol, spec)
    try:
        pg.wait_for_timeout(czekaj * 1000)
        return pg.evaluate(INFO), sw.evaluate("chrome.storage.local.get('status')")["status"]
    finally:
        pg.close()


def otworz_okienko(ctx, sw):
    popup = ctx.new_page()
    popup.goto(sw.url.rsplit("/", 1)[0] + "/popup.html")
    return popup


def sprawdz_wszystkie(ctx, sw, ile, doczytywanie):
    with prawdziwy_serwer_oceny(ile) as (port, wybor, plik):
        ids = wybor["miniatury"]
        assert len(ids) == ile
        ustaw_serwer(sw, port, None if doczytywanie else "wszystkie")
        pg = otworz_youtube(ctx, 4, "r" * (25 if doczytywanie else 68) + "ahe")
        popup = otworz_okienko(ctx, sw)
        try:
            popup.get_by_text(f"zaznaczone: {ile}", exact=True).wait_for()
            assert popup.get_by_label("Tryb", exact=True).input_value() == "wszystkie"
            assert not popup.get_by_role("button", name="Następna").is_visible()
            if doczytywanie:
                pg.locator(".pv-tile").nth(4).wait_for()
                pierwsze = pg.evaluate(INFO)
                pg.locator(".pv-tile").evaluate_all("tiles => { window.pierwszeKafelki = tiles; }")
                for ile_filmow, ile_kafelkow in [(38, 12), (58, ile)]:
                    pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
                    assert pg.evaluate("window.scrollY") > 0
                    pg.evaluate(MOCK, [4, "r" * ile_filmow])
                    pg.locator(".pv-tile").nth(ile_kafelkow - 1).wait_for()
                    aktualne = pg.evaluate(INFO)
                    for pole in ("litery", "pv"):
                        assert aktualne[pole][:pierwsze["tiles"]] == pierwsze[pole]
                    assert pg.locator(".pv-tile").evaluate_all(
                        "tiles => window.pierwszeKafelki.every((t, i) => tiles[i] === t)")

            # Wszystkie obrazy mają się wczytać i mieć miejsce w siatce jednocześnie.
            pg.wait_for_function("""ile => {
                const obrazy = [...document.querySelectorAll('.pv-tile img')];
                return obrazy.length === ile && obrazy.every(img => img.naturalWidth > 0 && img.offsetWidth > 0);
            }""", arg=ile)
            uklad = pg.evaluate(INFO)
            assert set(uklad["litery"]) == set(ids) and uklad["tiles"] == ile, uklad
            assert uklad["rzedow"] > 2 and uklad["kolumny"] > 1, uklad
            assert uklad["pv"][0] < 2 * uklad["n"] and uklad["podmienionoNieZwykle"] == 0, uklad
            assert all(3 <= b - a <= 5 for a, b in zip(uklad["pv"], uklad["pv"][1:])), uklad

            k = ids[-1]
            kafelek = pg.locator(f".pv-tile[data-pvk='{k}']")
            obraz = kafelek.locator("img")
            akcja = kafelek.get_by_role("button", name="✕ Odznacz")
            assert akcja.evaluate("b => getComputedStyle(b).opacity") == "0"
            obraz.hover()
            akcja.click()
            kafelek.get_by_text("Odznaczona", exact=True).wait_for()
            popup.get_by_text(f"zaznaczone: {ile - 1}", exact=True).wait_for()
            assert obraz.evaluate("img => getComputedStyle(img).opacity") == "0.36"
            assert json.loads(plik.read_text(encoding="utf-8")) == {**wybor, "miniatury": ids[:-1]}
            assert pg.evaluate(INFO) == uklad
            kafelek.get_by_role("button", name="Cofnij").click()
            akcja.wait_for()
            popup.get_by_text(f"zaznaczone: {ile}", exact=True).wait_for()
            assert json.loads(plik.read_text(encoding="utf-8")) == wybor
            assert pg.evaluate(INFO) == uklad

            # YouTube może wymienić element feedu. Odtworzenie podglądu nie dubluje wariantu.
            kafelek.evaluate("""t => {
                const stary = t.parentElement;
                const nowy = stary.cloneNode(true);
                nowy.removeAttribute('data-pv-host');
                nowy.querySelector('.pv-tile').remove();
                stary.replaceWith(nowy);
                window.staryKafelek = stary;
            }""")
            kafelek.wait_for()
            pg.evaluate("document.getElementById('mock').appendChild(window.staryKafelek)")
            assert pg.evaluate(INFO) == {**uklad, "regular": uklad["regular"] + 1}
        finally:
            popup.close()
            pg.close()


def sprawdz_rotacje(ctx, sw, port, ids, tryb, liczba_kafelkow, liczba_filmow):
    ustaw_serwer(sw, port, tryb)
    pg = otworz_youtube(ctx, 4, "r" * liczba_filmow)
    popup = otworz_okienko(ctx, sw)
    try:
        pole = popup.get_by_label("Główna", exact=True)
        popup.get_by_text(f"zaznaczone: {len(ids)}", exact=True).wait_for()
        assert pole.locator("option").all_text_contents() == ["—", *ids]
        nastepna = popup.get_by_role("button", name="Następna")
        kolejnosc, widoki = [], []
        pg.locator(".pv-tile").nth(liczba_kafelkow - 1).wait_for()
        pozycje = pg.evaluate(INFO)["pv"]
        for krok in range(len(ids) + 1):
            widok = pg.evaluate(INFO)
            assert widok["pv"] == pozycje
            widoki.append(widok["litery"])
            if krok < len(ids):
                kolejnosc.append(widok["litery"][0])
                nastepna.click()
                pg.wait_for_function(
                    """([poprzednia, ile]) => {
                        const tiles = document.querySelectorAll('.pv-tile');
                        return tiles.length === ile && tiles[0].dataset.pvk !== poprzednia;
                    }""", arg=[kolejnosc[-1], liczba_kafelkow])
        assert set(kolejnosc) == set(ids)
        for krok, widok in enumerate(widoki):
            assert widok == [kolejnosc[(krok + i) % len(ids)] for i in range(liczba_kafelkow)]
        pg.locator(".pv-tile img[src^='data:image/jpeg']").first.wait_for()
    finally:
        popup.close()
        pg.close()


def sprawdz_zmiane_portu(ctx, sw, port, drugi_port):
    ustaw_serwer(sw, port, "porownaj")
    pg = otworz_youtube(ctx, 4, "r" * 20)
    popup = otworz_okienko(ctx, sw)
    try:
        pg.get_by_text("Własny tytuł", exact=True).and_(pg.locator(".pv-tyt")).first.wait_for()
        popup.get_by_text("Własny tytuł", exact=True).wait_for()
        popup.get_by_label("Główna", exact=True).select_option("T1")
        expect(popup.get_by_label("Główna", exact=True)).to_be_enabled()
        assert sw.evaluate("chrome.storage.local.get('glowneLokalne')")["glowneLokalne"][str(port)] == "T1"
        pg.get_by_text("Własny tytuł", exact=True).and_(pg.locator(".pv-tyt")).first.wait_for()
        popup.get_by_label("Port").fill(str(drugi_port))
        popup.get_by_role("button", name="Zapisz").click()
        popup.get_by_text("Drugi film", exact=True).wait_for()
        popup.get_by_text("zaznaczone: 0", exact=True).wait_for()
        pg.locator(".pv-tile").first.wait_for(state="detached")
        popup.reload()
        popup.get_by_text("Drugi film", exact=True).wait_for()
        assert popup.get_by_label("Port").input_value() == str(drugi_port)
    finally:
        popup.close()
        pg.close()


def sprawdz_odznaczanie(ctx, sw):
    with prawdziwy_serwer_oceny() as (port, wybor, plik):
        ustaw_serwer(sw, port, "porownaj")
        ocena = ctx.new_page()
        ocena.goto(f"http://127.0.0.1:{port}/ocena.html")
        pg = otworz_youtube(ctx, 4, "r" * 20)
        popup = otworz_okienko(ctx, sw)
        try:
            popup.get_by_text("zaznaczone: 4", exact=True).wait_for()
            kafelek = pg.locator(".pv-tile").first
            obraz = kafelek.locator(".pv-thumb img")
            obraz.wait_for()
            k = kafelek.get_attribute("data-pvk")
            reszta = [id_ for id_ in wybor["miniatury"] if id_ != k]
            pole = ocena.get_by_role("checkbox", name=f"Wybierz miniaturkę {k}", exact=True)
            assert pole.is_checked()
            kafelek = pg.locator(f".pv-tile[data-pvk='{k}']")
            akcja = kafelek.get_by_role("button", name="✕ Odznacz")
            assert akcja.evaluate("(b) => getComputedStyle(b).opacity") == "0"
            assert kafelek.locator(".pv-lit, .pv-gw, .pv-odznaczona").count() == 0
            adres = pg.url
            pg.evaluate("""() => {
                document.body.dataset.klik = '0';
                document.querySelectorAll('[data-pv-host]').forEach(e => {
                    e.addEventListener('click', () => { document.body.dataset.klik = '1'; });
                });
            }""")
            kafelek.locator(".pv-tyt").click()
            assert pg.url == adres and pg.locator("body").get_attribute("data-klik") == "0"
            assert json.loads(plik.read_text(encoding="utf-8")) == wybor
            obraz.hover()
            assert akcja.evaluate("(b) => getComputedStyle(b).opacity") == "1"
            akcja.click()
            kafelek.get_by_text("Odznaczona", exact=True).wait_for()
            assert obraz.evaluate("(img) => getComputedStyle(img).opacity") == "0.36"
            assert json.loads(plik.read_text(encoding="utf-8")) == {**wybor, "miniatury": reszta}
            popup.get_by_text("zaznaczone: 3", exact=True).wait_for()
            ocena.evaluate("window.dispatchEvent(new Event('focus'))")
            ocena.get_by_text(f"Zaznaczono 3 z", exact=False).wait_for()
            assert not pole.is_checked() and ocena.locator("#uw").input_value() == wybor["uwagi"]

            kafelek.get_by_role("button", name="Cofnij").click()
            akcja.wait_for()
            assert not kafelek.get_by_text("Odznaczona", exact=True).is_visible()
            assert json.loads(plik.read_text(encoding="utf-8")) == {**wybor, "miniatury": [*reszta, k]}
            ocena.evaluate("window.dispatchEvent(new Event('focus'))")
            ocena.get_by_text("Zaznaczono 4 z", exact=False).wait_for()
            assert pole.is_checked()

            akcja.click()
            popup.get_by_text("zaznaczone: 3", exact=True).wait_for()
            popup.get_by_role("button", name="Następna").click()
            kafelek.wait_for(state="detached")
            pg.wait_for_function("() => document.querySelectorAll('.pv-tile').length === 3")
            assert set(pg.evaluate(INFO)["litery"]) == set(reszta)
            assert pg.url == adres and pg.locator("body").get_attribute("data-klik") == "0"
        finally:
            popup.close()
            pg.close()
            ocena.close()


def sprawdz_glowna(ctx, sw):
    with prawdziwy_serwer_oceny() as (port, wybor, plik):
        pierwsza, druga, trzecia, _ = wybor["miniatury"]
        ustaw_serwer(sw, port, "wszystkie")
        sw.evaluate("(glowna) => chrome.storage.local.set({glowna})", pierwsza)
        popup = otworz_okienko(ctx, sw)
        ocena = ctx.new_page()
        try:
            pole = popup.get_by_label("Główna", exact=True)
            expect(pole).to_have_value(pierwsza)
            assert json.loads(plik.read_text(encoding="utf-8")) == {**wybor, "glowna": pierwsza}
            assert sw.evaluate("chrome.storage.local.get('glowna')")["glowna"] is None

            ocena.goto(f"http://127.0.0.1:{port}/ocena.html")
            karta = lambda k: ocena.locator(f"article[data-k='{k}']")
            karta(pierwsza).get_by_text("główna", exact=True).wait_for()
            pole.select_option(druga)
            expect(pole).to_be_enabled()
            expect(pole).to_have_value(druga)
            assert json.loads(plik.read_text(encoding="utf-8")) == {**wybor, "glowna": druga}
            ocena.evaluate("window.dispatchEvent(new Event('focus'))")
            karta(druga).get_by_text("główna", exact=True).wait_for()

            with ocena.expect_response(lambda r: r.url.endswith("/wybory") and r.request.method == "POST") as odp:
                karta(trzecia).get_by_role("button", name=f"Ustaw jako główną miniaturkę {trzecia}").click()
            assert odp.value.ok
            karta(trzecia).get_by_text("główna", exact=True).wait_for()
            sw.evaluate("(glowna) => chrome.storage.local.set({glowna})", pierwsza)
            popup.reload()
            expect(pole).to_have_value(trzecia)
            assert json.loads(plik.read_text(encoding="utf-8")) == {**wybor, "glowna": trzecia}

            with ocena.expect_response(lambda r: r.url.endswith("/wybory") and r.request.method == "POST") as odp:
                karta(trzecia).get_by_role("checkbox").uncheck()
            assert odp.value.ok
            popup.reload()
            popup.get_by_text("zaznaczone: 3", exact=True).wait_for()
            assert pole.input_value() == ""
            assert json.loads(plik.read_text(encoding="utf-8")) == {
                **wybor, "miniatury": [k for k in wybor["miniatury"] if k != trzecia], "glowna": None,
            }
        finally:
            popup.close()
            ocena.close()


def sprawdz_odswiezanie(ctx, sw, port, tryb):
    ustaw_serwer(sw, port, tryb)
    pg = otworz_youtube(ctx, 4, "r" * 48)
    try:
        pg.locator(".pv-tile").nth(2).wait_for()
        przed = pg.evaluate(INFO)
        pg.evaluate(MOCK, [4, "r" * 24])
        pg.wait_for_timeout(500)
        assert pg.evaluate(INFO) == {**przed, "regular": 72}
        kolejnosci, pozycje = {tuple(przed["litery"])}, {tuple(przed["pv"])}
        for _ in range(12):
            pg.reload(wait_until="domcontentloaded")
            pg.evaluate(MOCK, [4, "r" * 48])
            pg.locator(".pv-tile").nth(2).wait_for()
            po = pg.evaluate(INFO)
            assert po["tiles"] == 3 and set(po["litery"]) == {"A", "T1", "T2"}
            kolejnosci.add(tuple(po["litery"]))
            pozycje.add(tuple(po["pv"]))
            if len(kolejnosci) > 1 and len(pozycje) > 1:
                break
        assert len(kolejnosci) > 1 and len(pozycje) > 1
    finally:
        pg.close()


if __name__ == "__main__":
    wybor = {"tytul": "Tytuł z listy", "wlasny": "Własny tytuł", "miniatury": ["T123", "A", "T1", "T1", "T2"]}
    with serwer_oceny(wybor) as port, przegladarka() as (ctx, sw):
        for nazwa, kol, spec, tryb, czekaj, warunek in SCEN:
            r, st = uruchom(ctx, sw, port, kol, spec, tryb, czekaj)
            assert warunek(r), (nazwa, r, st)
            if tryb == "porownaj" and r["tiles"]:
                assert set(r["litery"]) == {"A", "T1", "T2"}, r
            print("OK", nazwa, r["pv"], flush=True)
        with serwer_oceny({"tytul": "Drugi film", "miniatury": []}) as drugi_port:
            sprawdz_zmiane_portu(ctx, sw, port, drugi_port)
        print("OK zmiana serwera, tytuł bez miniaturek i zapis portu", flush=True)
        for tryb in ("wszystkie", "porownaj"):
            sprawdz_odswiezanie(ctx, sw, port, tryb)
        print("OK odświeżanie losuje kolejność i pozycje w obu trybach, doładowanie zachowuje układ", flush=True)
        ids = list("ABCDEFGHIJKLMNOPQRSTUVW")
        with serwer_oceny({"tytul": "Duży wybór", "miniatury": ids}) as duzy_port:
            sprawdz_rotacje(ctx, sw, duzy_port, ids, "porownaj", 3, 18)
            sprawdz_rotacje(ctx, sw, duzy_port, ids, "porownaj", 1, 1)
            sprawdz_rotacje(ctx, sw, duzy_port, ids, "szukaj", 1, 10)
        print("OK rotacja 23 miniaturek, krótki feed i oba tryby", flush=True)
        sprawdz_odznaczanie(ctx, sw)
        print("OK odznaczanie, cofanie, rotacja, licznik i powrót do strony oceny", flush=True)
        sprawdz_glowna(ctx, sw)
        print("OK migracja, wybór głównej w rozszerzeniu i na ocenie oraz odczyt po otwarciu okienka", flush=True)
        sprawdz_wszystkie(ctx, sw, 13, doczytywanie=False)
        sprawdz_wszystkie(ctx, sw, 23, doczytywanie=True)
        print("OK Wszystkie: 13 i 23 widoczne obrazy jednocześnie, doczytywanie, brak duplikatów, odznaczanie i cofanie", flush=True)
        with socket.socket() as rezerwacja:
            rezerwacja.bind(("127.0.0.1", 0))
            port_bez_serwera = rezerwacja.getsockname()[1]
            r, st = uruchom(ctx, sw, port_bez_serwera, 4, "r" * 16, "porownaj", 4)
        assert r["tiles"] == 0 and st and st["tekst"] == f"brak serwera na porcie {port_bez_serwera}", (r, st)
        print("OK serwer niedostępny", flush=True)
