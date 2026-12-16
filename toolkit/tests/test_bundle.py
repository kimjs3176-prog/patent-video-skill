"""The plugin carries a copy of the toolkit (toolkit/bundle_plugin.py): it must match the toolkit it was made from."""
import filecmp
import os
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
