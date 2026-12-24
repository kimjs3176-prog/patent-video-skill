"""The plugin carries a copy of the toolkit (toolkit/bundle_plugin.py): it must match the toolkit it was made from."""
import filecmp
import json
import os
import sys
import tempfile
import unittest
import zipfile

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
