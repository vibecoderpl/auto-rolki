"""Test wzoru serwera oceny paczki (bez sieci poza 127.0.0.1): python -I -X utf8 test_serwer.py
Sprawdza m.in., że miniatura dopisana do paczka.json po starcie serwera jest serwowana bez restartu,
a zabezpieczenie ścieżek (tylko klucze z paczki i wzorca) nadal działa."""
import http.client
import json
import shutil
import sys
import tempfile
import threading
from pathlib import Path

AKT = Path(__file__).resolve().parent
sys.path.insert(0, str(AKT))
import serwer

with tempfile.TemporaryDirectory(prefix="wzor-ocena-test-") as tmp:
    tmp = Path(tmp)
    serwer.H = str(tmp)
    (tmp / "podglady").mkdir()
    (tmp / "ocena.html").write_text("<html>ocena</html>", encoding="utf-8")
    (tmp / "tajne.txt").write_text("nie dla przegladarki", encoding="utf-8")

    def paczka(klucze):
        (tmp / "paczka.json").write_text(json.dumps({"tytul": "T1", "miniatury": klucze}), encoding="utf-8")
        for k in klucze:
            (tmp / f"miniatura_{k}.jpg").write_bytes(b"JPG" + k.encode())
            (tmp / "podglady" / f"miniatura_{k}.jpg").write_bytes(b"POD" + k.encode())

    paczka(["A", "B", "K10"])
    serwer.WYBOR = str(tmp / "w.json")
    with serwer.Serwer(("127.0.0.1", 0), serwer.Obsluga) as instancja:
        host, port = instancja.server_address
        serwer.HOSTY = {f"{host}:{port}"}
        serwer.ORIGINY = {f"http://{host}:{port}"}
        threading.Thread(target=instancja.serve_forever, daemon=True).start()

        def req(m, path, body=None, headers=None):
            c = http.client.HTTPConnection(host, port, timeout=3)
            try:
                c.request(m, path, body, headers or {})
                r = c.getresponse()
                return r.status, r.read()
            finally:
                c.close()

        try:
            assert req("GET", "/miniatura_A.jpg") == (200, b"JPGA")
            assert req("GET", "/podglady/miniatura_K10.jpg") == (200, b"PODK10")
            assert req("GET", "/miniatura_C.jpg")[0] == 404  # jeszcze nie ma w paczce
            assert req("POST", "/wybory", json.dumps({"miniatury": ["C"]}))[0] == 400
            # nowa miniatura po starcie serwera: bez restartu
            paczka(["A", "B", "K10", "C", "K23"])
            assert req("GET", "/miniatura_C.jpg") == (200, b"JPGC")
            assert req("GET", "/podglady/miniatura_K23.jpg") == (200, b"PODK23")
            assert req("POST", "/wybory", json.dumps({"miniatury": ["C", "K23"], "glowna": "C"}))[0] == 200
            # zabezpieczenie ścieżek bez zmian
            for zla in ("/tajne.txt", "/paczka.json", "/wybor.json", "/miniatura_Z.jpg", "/podglady/tajne.txt",
                        "/miniatura_A.jpg/../tajne.txt", "/%2e%2e/tajne.txt", "/podglady/../tajne.txt"):
                assert req("GET", zla)[0] in (403, 404), zla
            # klucz poza wzorcem w paczka.json nigdy nie otwiera pliku
            (tmp / "paczka.json").write_text(json.dumps({"tytul": "T1", "miniatury": ["A", "../tajne", "ab"]}), encoding="utf-8")
            assert serwer.miniatury() == {"A"}
            # uszkodzona paczka.json w trakcie zapisu: zostaje ostatni dobry odczyt
            (tmp / "paczka.json").write_text("{nie json", encoding="utf-8")
            assert serwer.miniatury() == {"A"}
            assert req("GET", "/miniatura_A.jpg")[0] == 200
            # domyślny tytuł z paczki (ostatni dobry odczyt)
            assert json.loads(req("GET", "/wybory")[1])["tytul"] == "T1"
            assert req("GET", "/ocena.html") == (200, b"<html>ocena</html>")
        finally:
            instancja.shutdown()
print("OK")
