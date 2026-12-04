"""scenariusz/szablon: jedna scena na fakt, w kolejności z research.json. Najprostszy możliwy scenariusz."""
from harness.blocks.scenariusz.schema import validate
from harness.util import read_json, write_json


def run(ctx):
    r = read_json(ctx.work / "research.json")
    t = read_json(ctx.work / "temat.json")
    scenes = [{"id": f"s{i + 1:02d}", "tekst": f["tekst"], "obraz": {"haslo": f.get("haslo", "")}}
              for i, f in enumerate(r["fakty"])]
    data = {"tytul": t.get("tytul") or r.get("temat", "Rolka"), "opis": t.get("opis", ""),
            "tagi": t.get("tagi", []), "sceny": scenes}
    validate(data, ctx.settings)
    write_json(ctx.work / "scenariusz.json", data)
