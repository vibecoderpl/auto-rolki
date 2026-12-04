"""python -m harness <polecenie>

  doctor                     sprawdza, czy masz wszystko do renderu
  run <temat> [--profil P]   robi rolkę: <temat> to folder z temat.json (np. probka)
  new <nazwa>                zakłada moje/<nazwa>/ z pustym tematem i scenariuszem
  compare [--base upstream/main]renderuje próbkę na <base> i na Twoich zmianach, porównuje (tryb „ulepsz”)
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from harness import config, pipeline
from harness.config import ROOT


def cmd_doctor(_a) -> int:
    ok = True
    print(f"python {sys.version.split()[0]}", "OK" if sys.version_info >= (3, 10) else "ZA STARY (min. 3.10)")
    ok &= sys.version_info >= (3, 10)
    for mod in ("PIL", "numpy"):
        try:
            __import__(mod)
            print(mod, "OK")
        except ImportError:
            print(mod, "BRAK: pip install -r requirements.txt")
            ok = False
    for tool in ("ffmpeg", "ffprobe"):
        print(tool, "OK" if shutil.which(tool) else "BRAK: https://ffmpeg.org/download.html")
        ok &= bool(shutil.which(tool))
    print("profil:", "profiles/local.toml" if (ROOT / "profiles" / "local.toml").exists() else "domyślny (brak profiles/local.toml)")
    print("WSZYSTKO GOTOWE" if ok else "Uzupełnij braki i uruchom ponownie.")
    return 0 if ok else 1


def cmd_run(a) -> int:
    topic = Path(a.temat)
    if not topic.exists() and (ROOT / a.temat).exists():
        topic = ROOT / a.temat
    cfg = config.load(a.profil)
    name = topic.resolve().name if topic.is_dir() else topic.resolve().parent.name
    work = Path(a.praca) if a.praca else ROOT / "praca" / name
    pipeline.run(topic, work, cfg, a.od, a.do)
    return 0


def cmd_new(a) -> int:
    d = ROOT / "moje" / a.nazwa
    if d.exists():
        raise SystemExit(f"{d} już istnieje")
    shutil.copytree(ROOT / "probka", d)
    print(f"Założone: {d}. Podmień fakty w temat.json i sceny w scenariusz.json, potem: python -m harness run {d}")
    return 0


def render_sample(repo: Path, out: Path, profile: str | None) -> Path:
    args = [sys.executable, "-m", "harness", "run", "probka", "--praca", str(out)]
    if profile:
        args += ["--profil", profile]
    subprocess.run(args, cwd=repo, check=True)
    return out / "rolka.mp4"


def cmd_compare(a) -> int:
    out = ROOT / "praca" / "porownanie"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "base"
        subprocess.run(["git", "worktree", "add", "--detach", str(base), a.base], cwd=ROOT, check=True)
        try:
            before = render_sample(base, out / "przed", a.profil)
            after = render_sample(ROOT, out / "po", a.profil)
            subprocess.run([sys.executable, str(base / "checks" / "compare.py"), str(before), str(after),
                            "--out", str(out)], check=True)
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(base)], cwd=ROOT)
    print((out / "porownanie.md").read_text(encoding="utf-8"))
    print(f"Wklej powyższe do opisu PR. Arkusz klatek: {out / 'arkusz.png'}")
    return 0


def main(argv=None) -> int:
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    p = argparse.ArgumentParser(prog="python -m harness", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor").set_defaults(f=cmd_doctor)
    r = sub.add_parser("run")
    r.add_argument("temat")
    r.add_argument("--profil")
    r.add_argument("--praca", help="folder roboczy (domyślnie praca/<nazwa tematu>)")
    r.add_argument("--od", choices=pipeline.STAGES, help="zacznij od etapu")
    r.add_argument("--do", choices=pipeline.STAGES, help="skończ na etapie")
    r.set_defaults(f=cmd_run)
    n = sub.add_parser("new")
    n.add_argument("nazwa")
    n.set_defaults(f=cmd_new)
    c = sub.add_parser("compare")
    c.add_argument("--base", default="upstream/main" if subprocess.run(["git", "remote", "get-url", "upstream"], cwd=ROOT, capture_output=True).returncode == 0 else "origin/main")
    c.add_argument("--profil")
    c.set_defaults(f=cmd_compare)
    a = p.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
