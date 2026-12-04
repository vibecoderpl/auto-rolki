"""Test: python -I -X utf8 test_yt_pobieranie.py (bez sieci)."""
import os, random, subprocess, sys, json, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yt_pobieranie as y

assert y.parsuj_przerwe("6-14") == (6.0, 14.0) and y.parsuj_przerwe("8") == (8.0, 8.0) and y.parsuj_przerwe("2,5-4") == (2.5, 4.0)
for zle in ("14-6", "x", "1-2-3"):
    try: y.parsuj_przerwe(zle); raise SystemExit("brak błędu: " + zle)
    except ValueError: pass
os.environ.pop("TRANSKRYPT_PRZERWA", None)
assert y.przerwa_z_ustawien() == y.DOMYSLNA_PRZERWA == (6.0, 14.0)
os.environ["TRANSKRYPT_PRZERWA"] = "3-4"; assert y.przerwa_z_ustawien() == (3.0, 4.0)
assert y.przerwa_z_ustawien("9-10") == (9.0, 10.0)  # flaga wygrywa
del os.environ["TRANSKRYPT_PRZERWA"]
spali = []
rng = random.Random(1)
for _ in range(50): y.czekaj((6, 14), spali.append, rng)
assert len(spali) == 50 and all(6 <= s <= 14 for s in spali) and len(set(spali)) > 40
for t in ("IpBlocked", "RequestBlocked", "HTTP Error 429: Too Many Requests", "Sign in to confirm you’re not a bot"):
    assert y.czy_blokada(t), t
for t in ("TranscriptsDisabled", "NoTranscriptFound", "", None):
    assert not y.czy_blokada(t), t

# skrypt: blokada przy pierwszym filmie -> lista do-whispera.txt, bez Whispera (--bez-whispera), przerwa 0
# (podstawiony youtube_transcript_api, bez sieci)
d = Path(tempfile.mkdtemp())
(d / "yt").mkdir(); (d / "yt" / "transkrypty").mkdir()
film = d / "film"; film.mkdir()
(film / "film.json").write_text(json.dumps({"folder_filmu": ".", "yt_dlp": "x.exe", "codex_exe": "c", "codex_model": "m",
    "bohater": "A", "bohater_dopelniacz": "A", "bohater_miejscownik": "A", "slowa_kluczowe": ["gta"], "port_timeline": 9999}), encoding="utf-8")
with open(d / "yt" / "wyniki.jsonl", "w", encoding="utf-8") as f:
    for i in range(3):
        f.write(json.dumps({"id": f"id{i}", "tytul": "GTA test", "kanal": "k", "okres": 1, "url": "u", "dlugosc_s": 600}) + "\n")
(d / "yt" / "transkrypty" / "id0.md").write_text("# x\n", encoding="utf-8")  # już jest
fake = d / "fake" / "youtube_transcript_api"; fake.mkdir(parents=True)
(fake / "__init__.py").write_text("class IpBlocked(Exception): pass\nclass YouTubeTranscriptApi:\n    def list(self, v): raise IpBlocked('x')\n", encoding="utf-8")
env = dict(os.environ, PYTHONPATH=str(d / "fake"), TRANSKRYPT_PRZERWA="0-0")
r = subprocess.run([sys.executable, "-X", "utf8", str(Path(__file__).parent / "transkrypty.py"), "--film", str(film), "--bez-whispera",
                    str(d / "yt" / "wyniki.jsonl"), str(d / "yt" / "transkrypty")], capture_output=True, text=True, env=env, encoding="utf-8")
assert "STOP: blokada" in r.stdout, r.stdout + r.stderr
assert (d / "yt" / "do-whispera.txt").read_text(encoding="utf-8").split() == ["id1", "id2"], r.stdout
assert "id2 " not in r.stdout.replace("do-whispera", "").split("STOP")[0], "nie powinien ponawiać po blokadzie"
print("OK")
