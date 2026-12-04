"""Checks the shape of scenariusz.json (see docs/klocki.md)."""


def validate(data: dict, settings: dict) -> None:
    errors = []
    if not data.get("tytul"):
        errors.append("brak 'tytul'")
    scenes = data.get("sceny")
    if not isinstance(scenes, list) or not scenes:
        errors.append("brak listy 'sceny'")
        scenes = []
    ids = set()
    for i, s in enumerate(scenes):
        sid = s.get("id")
        if not sid or not str(sid).replace("-", "").replace("_", "").isalnum():
            errors.append(f"scena {i}: 'id' tylko litery, cyfry, - i _")
        if sid in ids:
            errors.append(f"scena {i}: powtórzone id {sid}")
        ids.add(sid)
        if not str(s.get("tekst", "")).strip():
            errors.append(f"scena {sid}: pusty 'tekst'")
    if errors:
        raise SystemExit("scenariusz.json: " + "; ".join(errors))
