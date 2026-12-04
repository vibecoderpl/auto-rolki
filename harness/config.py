"""Config loading: config/default.toml, then an optional profile that overrides it."""
from __future__ import annotations

import copy
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib  # type: ignore

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = ROOT / "config" / "default.toml"
PROFILES = ROOT / "profiles"


def merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load(profile: str | None = None, extra: dict | None = None) -> dict:
    cfg = tomllib.loads(DEFAULT.read_text(encoding="utf-8"))
    if profile is None and (PROFILES / "local.toml").exists():
        profile = "local"
    if profile:
        p = Path(profile)
        if not p.suffix:
            p = PROFILES / f"{profile}.toml"
        if not p.exists():
            raise SystemExit(f"Nie ma profilu: {p}")
        cfg = merge(cfg, tomllib.loads(p.read_text(encoding="utf-8")))
    if extra:
        cfg = merge(cfg, extra)
    return cfg
