"""Bramka PR: ścieżki chronione, sekrety, zakazane pliki, rozmiar.

python checks/guard.py --base <sha> --head <sha> [--repo .]
Kod 0 = PR może iść do auto-scalania. Kod 1 = coś blokuje (powód na wyjściu).
CI uruchamia ten plik z gałęzi bazowej, więc PR nie może go podmienić.
"""
import argparse
import fnmatch
import re
import subprocess
import sys

# Zmiana tych ścieżek zawsze wymaga człowieka (nigdy auto-scalanie).
PROTECTED = [
    "AGENTS.md", "CLAUDE.md", "OPIEKUN.md", "LICENSE", ".gitattributes",
    ".github/*", ".claude/*", "checks/*", "probka/*", ".gitignore", "requirements.txt",
    "agenci/*", "procesy/wideo/*",  # instrukcje, które agenci użytkowników wczytują
]
# Pliki, których nie wolno dodać: sekrety, profile lokalne, cudze media.
FORBIDDEN = [
    ".env", ".env.*", "*/.env", "*.pem", "*.key", "*.p12", "id_rsa*", "profiles/local.toml", ".zgoda", "moje/*", "praca/*",
    "*.mp3", "*.wav", "*.flac", "*.ogg", "*.m4a", "*.mp4", "*.mov", "*.mkv", "*.webm", "*.ttf", "*.otf",
    "*.jpg", "*.jpeg", "*.png", "*.gif", "*.webp", "*.psd",
]
ALLOWED_MEDIA = ["docs/img/*"]  # własne grafiki dokumentacji (np. diagram), dodawane przez człowieka
SECRETS = [
    (r"sk-[A-Za-z0-9_-]{20,}", "klucz OpenAI/Anthropic"),
    (r"sk-ant-[A-Za-z0-9_-]{20,}", "klucz Anthropic"),
    (r"AKIA[0-9A-Z]{16}", "klucz AWS"),
    (r"gh[pousr]_[A-Za-z0-9]{30,}", "token GitHub"),
    (r"github_pat_[A-Za-z0-9_]{30,}", "token GitHub"),
    (r"AIza[0-9A-Za-z_-]{35}", "klucz Google"),
    (r"xox[abprs]-[A-Za-z0-9-]{10,}", "token Slack"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "klucz prywatny"),
    (r"(?i)(api[_-]?key|secret|token|password|haslo)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"]", "wpisany klucz"),
    (r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s]+", "ścieżka z nazwą użytkownika"),
    (r"/(home|Users)/[a-z][a-z0-9_-]+/", "ścieżka z nazwą użytkownika"),
]
MAX_LINES = 400
MAX_FILES = 15


def git(repo, *args):
    if args[0] == "diff":  # .gitattributes z PR nie może ukryć zmian (-diff, binary, textconv)
        args = ("diff", "--text", "--no-textconv", "--no-ext-diff") + args[1:]
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def match(path, patterns):
    return any(fnmatch.fnmatch(path, p) for p in patterns)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--repo", default=".")
    a = ap.parse_args()
    rng = f"{a.base}...{a.head}"
    problems, human = [], []

    files = []
    lines = 0
    for row in git(a.repo, "diff", "--numstat", "--no-renames", rng).splitlines():
        add, rem, path = row.split("\t", 2)
        files.append(path)
        if add != "-":
            lines += int(add) + int(rem)
    status = dict(reversed(r.split("\t", 1)) for r in git(a.repo, "diff", "--name-status", "--no-renames", rng).splitlines())

    for f in files:
        if match(f, PROTECTED):
            human.append(f)
        if status.get(f) != "D" and match(f, FORBIDDEN) and not match(f, ALLOWED_MEDIA):
            problems.append(f"zakazany plik: {f}")
    if len(files) > MAX_FILES:
        problems.append(f"za dużo plików: {len(files)} (maks. {MAX_FILES}); podziel PR")
    if lines > MAX_LINES:
        problems.append(f"za duży PR: {lines} zmienionych linii (maks. {MAX_LINES}); podziel PR")

    diff = git(a.repo, "diff", "-U0", "--no-renames", rng)
    current = ""
    for ln in diff.splitlines():
        if ln.startswith("+++ "):
            current = ln[6:] if ln.startswith("+++ b/") else ""
        elif ln.startswith("+") and not ln.startswith("+++") and current != "checks/guard.py":
            for pat, what in SECRETS:
                if re.search(pat, ln):
                    problems.append(f"{what} w {current}: {ln[1:80].strip()}…")

    print(f"Pliki: {len(files)}, linie: {lines}")
    for h in human:
        print(f"CHRONIONE (wymaga człowieka): {h}")
    for p in problems:
        print(f"BLOKADA: {p}")
    if human:
        print("Ten PR zmienia pliki chronione: nie scala się automatycznie, scala człowiek.")
    if not problems and not human:
        print("Bramka OK.")
    return 1 if (problems or human) else 0


if __name__ == "__main__":
    sys.exit(main())
