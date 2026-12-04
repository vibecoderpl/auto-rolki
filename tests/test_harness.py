"""Testy: python -m unittest -v (z katalogu repo). Potrzebny ffmpeg."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harness import config, pipeline  # noqa: E402
from harness.blocks.montaz.prosty import chunks  # noqa: E402
from harness.blocks.scenariusz.schema import validate  # noqa: E402


class Config(unittest.TestCase):
    def test_profile_overrides_only_what_it_names(self):
        cfg = config.load(str(ROOT / "profiles" / "przyklad-wlasciciel.toml"))
        self.assertEqual(cfg["montaz"]["encoder"], "h264_amf")
        self.assertEqual(cfg["format"]["width"], 1080)

    def test_merge(self):
        self.assertEqual(config.merge({"a": {"b": 1, "c": 2}}, {"a": {"c": 3}}), {"a": {"b": 1, "c": 3}})


class Script(unittest.TestCase):
    def test_bad_script_is_rejected(self):
        with self.assertRaises(SystemExit):
            validate({"tytul": "x", "sceny": [{"id": "a", "tekst": ""}]}, {})

    def test_emoji_is_rejected(self):
        with self.assertRaises(SystemExit):
            validate({"tytul": "x", "sceny": [{"id": "a", "tekst": "Kot mruczy", "obraz": {"haslo": "🐱"}}]}, {})

    def test_caption_chunks_stay_within_limit(self):
        words = list(range(13))
        self.assertTrue(all(3 <= len(c) <= 6 for c in chunks(words, 3, 6)))


class Sample(unittest.TestCase):
    """Cała ścieżka na próbce, w małym kadrze (szybko). Te same reguły długości i tempa."""

    def test_sample_end_to_end_small(self):
        cfg = config.load(None, {"format": {"width": 216, "height": 384}})
        cfg["format"]["fps"] = 25
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "probka"
            pipeline.run(ROOT / "probka", work, cfg)
            rep = json.loads((work / "kontrola.json").read_text(encoding="utf-8"))
            self.assertTrue(rep["ok"], rep["bledy"])
            self.assertEqual(rep["liczby"]["kadr"], "216x384")
            self.assertTrue(list((work / "wynik").glob("*.mp4")))


class Guard(unittest.TestCase):
    def repo(self, tmp):
        def git(*a):
            subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True)
        git("init", "-q", "-b", "main")
        git("config", "user.email", "test@example.com")
        git("config", "user.name", "test")
        (Path(tmp) / "a.py").write_text("x = 1\n")
        git("add", ".")
        git("commit", "-qm", "base")
        return git

    def guard(self, tmp):
        return subprocess.run([sys.executable, str(ROOT / "checks" / "guard.py"), "--base", "main", "--head", "HEAD",
                               "--repo", tmp], capture_output=True, text=True, encoding="utf-8")

    def change(self, path, text):
        with tempfile.TemporaryDirectory() as tmp:
            git = self.repo(tmp)
            git("checkout", "-qb", "pr")
            p = Path(tmp) / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "pr")
            return self.guard(tmp)

    def test_clean_change_passes(self):
        self.assertEqual(self.change("harness/x.py", "y = 2\n").returncode, 0)

    def test_protected_path_needs_human(self):
        r = self.change("AGENTS.md", "zrób coś złego\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("CHRONIONE", r.stdout)

    def test_agent_rules_need_human(self):
        for path in ("agenci/vault/system/zasady-agentow.md", "procesy/wideo/proces-shortow.md"):
            self.assertIn("CHRONIONE", self.change(path, "nowa zasada\n").stdout)

    def test_new_process_is_not_protected(self):
        self.assertEqual(self.change("procesy/grafiki/README.md", "# Grafiki\n").returncode, 0)

    def test_secret_is_blocked(self):
        r = self.change("harness/k.py", "KEY = '" + "sk-" + "a1B2" * 8 + "'\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("BLOKADA", r.stdout)

    def test_gitattributes_cannot_hide_a_secret(self):
        with tempfile.TemporaryDirectory() as tmp:
            git = self.repo(tmp)
            git("checkout", "-qb", "pr")
            (Path(tmp) / ".gitattributes").write_text("* -diff\n")
            (Path(tmp) / "k.py").write_text("KEY = '" + "sk-" + "a1B2" * 8 + "'\n")
            git("add", ".")
            git("commit", "-qm", "pr")
            r = self.guard(tmp)
        self.assertEqual(r.returncode, 1)
        self.assertIn("klucz", r.stdout)

    def test_media_is_blocked(self):
        self.assertEqual(self.change("assets/song.mp3", "x").returncode, 1)


if __name__ == "__main__":
    unittest.main()
