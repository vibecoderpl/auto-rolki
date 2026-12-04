"""Wskazówki tonu do nagrywarki: tani Gemini (agy) pisze jedną krótką wskazówkę na kwestię.
Użycie: python wskazowki.py <folder filmu | plik tekstu z [id]> [--model gemini-4-neon-medium] [--nadpisz]
Wynik: <folder nagrania>/wskazowki.json ({id: "wskazówka"}). Istniejący plik zostaje, chyba że --nadpisz.
Plik przejrzyj przed nagraniem (można poprawiać ręcznie)."""
import json, os, re, subprocess, sys, tempfile
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serwer import Film

a = sys.argv[1:]
model = "gemini-4-neon-medium"
if "--model" in a:
    i = a.index("--model"); model = a[i + 1]; del a[i:i + 2]
nadpisz = "--nadpisz" in a
a = [x for x in a if x != "--nadpisz"]
if not a:
    print(__doc__); sys.exit(1)

f = Film(a[0])
cel = os.path.join(f.nagranie, "wskazowki.json")
if os.path.isfile(cel) and not nadpisz:
    print(f"Jest już {cel} (użyj --nadpisz)"); sys.exit(0)

linie = []
for k in f.kwestie():
    c = k["kontekst"]
    przed = f' | przed nią ({c["glos"]}): {c["tekst"]}' if c and c["tekst"] else ""
    linie.append(f'[{k["id"]}] (temat: {k["blok"]}) {k["tekst"]}{przed}')

prompt = f"""Jesteś reżyserem dźwięku. Gospodarz filmu dokumentalnego na YouTube nagrywa swoje kwestie (po polsku).
Dla KAŻDEJ kwestii napisz jedną krótką wskazówkę reżyserską: 3–8 słów, po polsku, bez cudzysłowów.
Opisz intencję (do kogo i po co mówi), nie sam przymiotnik. Dobre: „jak do znajomego, który tego nie wie”,
„zdradzasz sekret, z lekkim uśmiechem”, „podaj fakt rzeczowo, pauza przed skutkiem”. Złe: „poważnie”, „ciepło”.
Gdy w kwestii jest zwrot (ale, jednak, nagle), wskaż go. Bierz pod uwagę, co było tuż przed kwestią.
Nie powtarzaj w kółko tej samej wskazówki. Bez teatralności.

Kwestie:
{chr(10).join(linie)}

Odpowiedz WYŁĄCZNIE obiektem JSON {{"id": "wskazówka", ...}} ze wszystkimi {len(linie)} id. Nie twórz ani nie zmieniaj plików."""

with tempfile.TemporaryDirectory() as d:
    r = subprocess.run(["agy", "-p", prompt, "--model", model, "--sandbox", "--print-timeout", "15m"],
                       cwd=d, capture_output=True, text=True, encoding="utf-8", timeout=1200)
out = r.stdout
m = re.search(r"\{.*\}", out, re.S)
if not m:
    print("Brak JSON w odpowiedzi agy:\n", out[-2000:], r.stderr[-2000:]); sys.exit(2)
wsk = json.loads(m.group(0))
ids = [k["id"] for k in f.kwestie()]
brak = [i for i in ids if not str(wsk.get(i, "")).strip()]
wsk = {i: str(wsk[i]).strip().strip('„”"') for i in ids if i in wsk}
tmp = cel + ".tmp"
json.dump(wsk, open(tmp, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
os.replace(tmp, cel)
print(f"Zapisano {len(wsk)} wskazówek: {cel}" + (f"; brak dla: {brak}" if brak else ""))
