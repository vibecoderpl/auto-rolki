"""research/plik: fakty wpisane w temat.json -> research.json. Bez internetu i bez modelu."""
from harness.util import read_json, write_json


def run(ctx):
    t = read_json(ctx.work / "temat.json")
    facts = t.get("fakty", [])
    if not facts:
        raise SystemExit("temat.json nie ma listy 'fakty'. Dopisz fakty albo użyj innego klocka research.")
    for f in facts:
        if not f.get("zrodlo"):
            print(f"Uwaga: fakt bez źródła: {f.get('tekst', '')[:60]}")
    write_json(ctx.work / "research.json", {"temat": t.get("temat", ""), "fakty": facts})
