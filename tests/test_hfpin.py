"""Offline regression checks for the pinned renderer."""
import json
import pathlib
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import hfpin


class RuntimeTests(unittest.TestCase):
    def test_boundaries(self):
        for value, expected in [("v18.20.0", False), ("v20.19.0", False),
                                ("v22.0.0", False), ("v22.18.99", False),
                                ("v22.19.0", True), ("v22.19.1", True),
                                ("v24.0.0", True), ("v22.19.0-rc.1", False),
                                ("garbage", False), ("", False)]:
            with self.subTest(value=value):
                self.assertEqual(hfpin.node_supported(hfpin.parse_node_version(value)), expected)

    def test_unavailable(self):
        for error in [OSError(), subprocess.TimeoutExpired("node", 60),
                      subprocess.CalledProcessError(1, "node")]:
            with patch.object(hfpin.subprocess, "run", side_effect=error):
                self.assertIsNone(hfpin.node_version())

    def test_pin_consistency(self):
        config = json.loads((ROOT / "assets/template/package.json").read_text())
        self.assertEqual(config["engines"]["node"], ">=" + hfpin.NODE_MIN_TEXT)
        for command in config["scripts"].values():
            self.assertIn(hfpin.HF, command)
