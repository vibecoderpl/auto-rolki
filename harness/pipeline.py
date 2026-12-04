"""Runs the blocks in order. A block is a module with run(ctx) or an external command ("cmd:...")."""
from __future__ import annotations

import importlib
import json
import os
import shlex
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

STAGES = ["research", "scenariusz", "obrazy", "glos", "montaz", "kontrola", "publikacja"]


@dataclass
class Ctx:
    work: Path          # folder roboczy rolki
    topic: Path         # folder tematu (temat.json, opcjonalnie scenariusz.json)
    cfg: dict           # ustawienia tego etapu: [<etap>] z configu
    settings: dict      # reguły formatu: [format]
    all: dict           # cały config (tylko do odczytu)


class BlockError(RuntimeError):
    pass


def run_block(stage: str, name: str, ctx: Ctx) -> None:
    if name.startswith("cmd:"):
        env = dict(os.environ, HARNESS_WORK=str(ctx.work), HARNESS_TOPIC=str(ctx.topic),
                   HARNESS_CFG=json.dumps({"cfg": ctx.cfg, "format": ctx.settings}))
        r = subprocess.run(shlex.split(name[4:]), env=env, cwd=ctx.work)
        if r.returncode:
            raise BlockError(f"{stage}: polecenie zakończone kodem {r.returncode}")
        return
    mod = importlib.import_module(f"harness.blocks.{stage}.{name}")
    mod.run(ctx)


def prepare(topic: Path, work: Path) -> None:
    work.mkdir(parents=True, exist_ok=True)
    src = topic / "temat.json" if topic.is_dir() else topic
    if not src.exists():
        raise SystemExit(f"Nie ma pliku tematu: {src}")
    shutil.copyfile(src, work / "temat.json")


def run(topic: Path, work: Path, cfg: dict, start: str | None = None, stop: str | None = None) -> None:
    topic = topic.resolve()
    topic_dir = topic if topic.is_dir() else topic.parent
    prepare(topic, work)
    stages = STAGES[STAGES.index(start) if start else 0: STAGES.index(stop) + 1 if stop else None]
    for stage in stages:
        name = cfg["bloki"][stage]
        ctx = Ctx(work=work, topic=topic_dir, cfg=cfg.get(stage, {}), settings=cfg["format"], all=cfg)
        t = time.time()
        print(f"[{stage}] {name} ...", flush=True)
        run_block(stage, name, ctx)
        print(f"[{stage}] gotowe ({time.time() - t:.1f} s)", flush=True)
