"""The plugin carries a copy of the toolkit (toolkit/bundle_plugin.py): it must match the toolkit it was made from."""
import filecmp
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import bundle_plugin  # noqa: E402


class BundleTest(unittest.TestCase):
    def test_plugin_copy_is_current(self):
        src = bundle_plugin.sources()
        have = {}
        for root, dirs, files in os.walk(bundle_plugin.DEST):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), bundle_plugin.DEST)
                if bundle_plugin.wanted(rel):
                    have[rel] = os.path.join(root, f)
        hint = "run: python -I toolkit/bundle_plugin.py"
        self.assertEqual(sorted(src), sorted(have), hint)
        stale = [rel for rel in src if not filecmp.cmp(src[rel], have[rel], shallow=False)]
        self.assertEqual(stale, [], hint)

    def test_one_skill_in_the_plugin(self):
        """Codex finds every SKILL.md below skills/ at any depth: a second one would answer the same requests."""
        found = [os.path.join(root, f) for root, _, files in os.walk(os.path.join(bundle_plugin.PLUGIN, "skills"))
                 for f in files if f == "SKILL.md"]
        self.assertEqual(len(found), 1, found)

    def test_skill_text_needs_no_claude_only_variable(self):
        """${CLAUDE_SKILL_DIR} is filled in by Claude Code alone; Codex leaves it as written, so commands would fail."""
        skill = os.path.dirname(bundle_plugin.DEST)
        docs = [os.path.join(skill, "SKILL.md")]
        docs += [os.path.join(skill, "references", f) for f in os.listdir(os.path.join(skill, "references")) if f.endswith(".md")]
        for doc in docs:
            with open(doc, encoding="utf-8") as fh:
                self.assertNotIn("${CLAUDE_", fh.read(), doc)

    def test_plugin_and_marketplace_versions_match(self):
        """An installed plugin is updated by its version number: both files must be raised together."""
        with open(os.path.join(bundle_plugin.PLUGIN, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
            plugin = json.load(fh)
        with open(os.path.join(bundle_plugin.REPO, ".claude-plugin", "marketplace.json"), encoding="utf-8") as fh:
            listed = next(p for p in json.load(fh)["plugins"] if p["name"] == plugin["name"])
        self.assertEqual(plugin["version"], listed["version"])

    def test_missing_zip_argument_never_refreshes_the_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp, "toolkit", "bundle_plugin.py")
            script.parent.mkdir()
            script.write_bytes(Path(bundle_plugin.__file__).read_bytes())
            result = subprocess.run([sys.executable, "-I", str(script), "--zip"], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"--zip", result.stderr)
            self.assertFalse(Path(tmp, "plugin").exists())

    def test_bundle_excludes_local_files_and_its_own_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp, "plugin")
            toolkit = folder / "skills" / "patent-tech-video" / "toolkit"
            private = ["assets/fonts/NotoSansKR-VF.ttf", "assets/fonts_serif/NotoSerifKR-VF.ttf",
                       "assets/fonts/font.ttf.part", "assets/sfx/whoosh.mp3", "scripts/__pycache__/a.pyc"]
            keep = ["scripts/produce.py", "assets/fonts/pretendard/Pretendard-Bold.woff2", "requirements.txt"]
            for rel in private + keep:
                f = toolkit / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(b"test")
            self.assertFalse(bundle_plugin.wanted(r"assets\sfx\a.wav"))
            with patch.object(bundle_plugin, "HERE", str(toolkit)), patch.object(bundle_plugin, "DEST", str(toolkit)):
                self.assertEqual({Path(x).as_posix() for x in bundle_plugin.sources()}, set(keep))
                for name in bundle_plugin.ARCHIVES:
                    (toolkit / name).write_bytes(b"older archive")
                output = toolkit / "test.zip"
                bundle_plugin.zip_folder(folder, output)
                with zipfile.ZipFile(output) as z:
                    self.assertEqual(set(z.namelist()), {"skills/patent-tech-video/toolkit/" + rel for rel in keep})

    def test_skill_zip_has_one_top_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "s.zip")
            bundle_plugin.zip_folder(os.path.dirname(bundle_plugin.DEST), path, "patent-tech-video")
            with zipfile.ZipFile(path) as z:
                names = [n.replace("\\", "/") for n in z.namelist()]
        self.assertIn("patent-tech-video/SKILL.md", names)
        self.assertEqual({n.split("/")[0] for n in names}, {"patent-tech-video"})


if __name__ == "__main__":
    unittest.main()
