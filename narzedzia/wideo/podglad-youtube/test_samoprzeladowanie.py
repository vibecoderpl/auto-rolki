"""Samoprzeładowanie: kopia rozszerzenia w folderze tymczasowym, zmiana wersji w manifest.json na dysku,
wybudzenie service workera → rozszerzenie wczytuje nową wersję samo i odświeża kartę YouTube.
python -X utf8 test_samoprzeladowanie.py
"""
import json
import os
import shutil
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ZRODLO = Path(__file__).resolve().parent
CHROMIUM = os.environ.get("CHROMIUM_PATH") or str(sorted(Path(os.environ["LOCALAPPDATA"], "ms-playwright").glob("chromium-*/chrome-win*/chrome.exe"))[-1])
YT = "<!doctype html><title>makieta</title><body>makieta</body>"


def czekaj(warunek, opis, ile=20):
    koniec = time.time() + ile
    while time.time() < koniec:
        try:
            wynik = warunek()
        except Exception:
            wynik = None
        if wynik:
            return wynik
        time.sleep(0.2)
    raise AssertionError(opis)


with tempfile.TemporaryDirectory(prefix="pv-reload-test-", ignore_cleanup_errors=True) as tmp:
    ext = Path(tmp) / "ext"
    shutil.copytree(ZRODLO, ext, ignore=lambda d, n: [x for x in n if not x.endswith((".js", ".json", ".html"))])
    manifest = ext / "manifest.json"
    stara = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(Path(tmp) / "profil"), executable_path=CHROMIUM, headless=False, ignore_default_args=["--disable-extensions"],
            args=["--headless=new", "--enable-unsafe-extension-debugging"])
        ctx.route("https://www.youtube.com/**", lambda r: r.fulfill(content_type="text/html", body=YT))
        # jak „Załaduj rozpakowane” w Brave (--load-extension nie pozwala na chrome.runtime.reload)
        przegladarka = ctx.browser.new_browser_cdp_session()
        id_ = przegladarka.send("Extensions.loadUnpacked", {"path": str(ext)})["id"]

        def wersja():                       # nowa karta za każdym razem: przeładowanie zamyka karty rozszerzenia
            karta = ctx.new_page()
            try:
                karta.goto(f"chrome-extension://{id_}/popup.html")
                return karta.evaluate("chrome.runtime.getManifest().version")
            finally:
                karta.close()
        assert czekaj(wersja, "rozszerzenie się nie wczytało") == stara
        yt = ctx.new_page()
        yt.goto("https://www.youtube.com/")
        yt.evaluate("window.znacznik = 1")

        d = json.loads(manifest.read_text(encoding="utf-8"))
        d["version"] = "99.0"
        manifest.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        for t in przegladarka.send("Target.getTargets")["targetInfos"]:   # jak w Brave po 30 s bezczynności
            if t["type"] == "service_worker" and id_ in t["url"]:
                przegladarka.send("Target.closeTarget", {"targetId": t["targetId"]})
        try:
            wersja()                                                        # okienko wybudza service workera
        except Exception:
            pass

        czekaj(lambda: wersja() == "99.0", "rozszerzenie nie wczytało nowej wersji samo")
        czekaj(lambda: yt.evaluate("window.znacznik") is None, "karta YouTube nie została odświeżona")
        time.sleep(2)
        assert wersja() == "99.0"
        ctx.close()
    print(f"OK: {stara} → 99.0 bez klikania ↻, karta YouTube odświeżona")
