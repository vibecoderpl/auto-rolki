"""scenariusz/gotowy: bierze scenariusz.json z folderu tematu (napisany ręcznie albo przez Twojego agenta)."""
from harness.blocks.scenariusz.schema import validate
from harness.util import read_json, write_json


def run(ctx):
    src = ctx.topic / "scenariusz.json"
    if not src.exists():
        raise SystemExit(f"Brak {src}. Napisz go według docs/klocki.md albo ustaw scenariusz = \"szablon\".")
    data = read_json(src)
    validate(data, ctx.settings)
    write_json(ctx.work / "scenariusz.json", data)
