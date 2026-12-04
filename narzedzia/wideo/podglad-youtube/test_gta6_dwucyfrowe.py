"""Strona oceny GTA 6 (miniaturki K1–K16) + prawdziwe rozszerzenie w Chromium i makieta YouTube.
Sprawdza: „Otwórz na YouTube” ustawia port strony, widać WSZYSTKIE zaznaczone (też dwucyfrowe K11),
✕ Odznacz na dwucyfrowej zapisuje się na serwer. Serwer GTA 6 na wolnym porcie, wybór w folderze tymczasowym.
python -X utf8 test_gta6_dwucyfrowe.py
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

EXT = Path(__file__).resolve().parent
GTA = EXT.parents[1] / "gta6-produkcja" / "film" / "07-publikacja"
CHROMIUM = os.environ.get("CHROMIUM_PATH") or str(sorted(Path(os.environ["LOCALAPPDATA"], "ms-playwright").glob("chromium-*/chrome-win*/chrome.exe"))[-1])
YT = "<!doctype html><title>makieta</title><body><div>" + "".join(
    f'<ytd-rich-item-renderer style="display:inline-block;width:300px;height:220px"><a href="/watch?v={i}">film {i}</a></ytd-rich-item-renderer>'
    for i in range(48)) + "</div></body>"
WYBRANE = ["K8", "K11", "K15", "K13"]


def czekaj(warunek, opis, ile=15):
    koniec = time.time() + ile
    while time.time() < koniec:
        wynik = warunek()
        if wynik:
            return wynik
        time.sleep(0.1)
    raise AssertionError(opis)


with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORT = s.getsockname()[1]

with tempfile.TemporaryDirectory(prefix="pv-gta6-test-", ignore_cleanup_errors=True) as tmp:
    wybor = Path(tmp) / "wybor.json"
    wybor.write_text(json.dumps({"miniatury": WYBRANE}), encoding="utf-8")
    srodowisko = {**os.environ, "GTA6_OCENA_PORT": str(PORT), "GTA6_OCENA_WYBOR": str(wybor)}
    serwer = subprocess.Popen([sys.executable, "-I", "-B", str(GTA / "serwer.py")], env=srodowisko,
                              stdout=subprocess.DEVNULL)
    try:
        ocena = f"http://127.0.0.1:{PORT}/ocena.html"
        for _ in range(50):
            try:
                urllib.request.urlopen(ocena, timeout=1).close()
                break
            except OSError:
                time.sleep(0.1)
        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(
                str(Path(tmp) / "profil"), executable_path=CHROMIUM, headless=False, viewport={"width": 1400, "height": 900},
                args=["--headless=new", f"--disable-extensions-except={EXT}", f"--load-extension={EXT}"])
            ctx.route("https://www.youtube.com/**", lambda r: r.fulfill(content_type="text/html", body=YT))
            sw = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event("serviceworker")
            pamiec = lambda: sw.evaluate("() => chrome.storage.local.get(null)")
            sw.evaluate("() => chrome.storage.local.set({port: 8798})")     # stary port poprzedniego filmu

            strona = ctx.new_page()
            strona.goto(ocena)
            przycisk = strona.locator("#youtube:not([disabled])")
            przycisk.wait_for()
            with ctx.expect_page() as nowa:
                przycisk.click()
            yt = nowa.value
            czekaj(lambda: pamiec().get("port") == PORT, f"port nie zapisany: {pamiec()}")

            widoczne = lambda: sorted(set(yt.eval_on_selector_all(".pv-tile[data-pvk]", "t => t.map(e => e.dataset.pvk)")))
            for _ in range(20):
                if widoczne() == sorted(WYBRANE):
                    break
                yt.mouse.wheel(0, 900)
                time.sleep(0.3)
            assert widoczne() == sorted(WYBRANE), f"kafelki {widoczne()}, zaznaczone {sorted(WYBRANE)}"
            yt.wait_for_function("() => [...document.querySelectorAll('.pv-tile img')].every(i => i.src.startsWith('data:image/jpeg'))")

            kafel = yt.locator('.pv-tile[data-pvk="K11"]').first
            kafel.scroll_into_view_if_needed()
            kafel.hover()
            kafel.locator(".pv-akcja").click()
            czekaj(lambda: "K11" not in json.loads(wybor.read_text(encoding="utf-8"))["miniatury"],
                   "✕ Odznacz na K11 nie zapisało się")
            ctx.close()
        print(f"OK: port {PORT} ustawiony z adresu, kafelki {sorted(WYBRANE)}, ✕ na K11 zapisane")
    finally:
        serwer.terminate()
        serwer.wait()
