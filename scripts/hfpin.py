"""Pinned HyperFrames runtime and shared Node compatibility check."""
import os
import re
import subprocess

NPX = "npx.cmd" if os.name == "nt" else "npx"
HF = "hyperframes@0.10.36"
NODE_MIN = (22, 19, 0)
NODE_MIN_TEXT = ".".join(map(str, NODE_MIN))
os.environ.setdefault("HYPERFRAMES_NO_TELEMETRY", "1")


def parse_node_version(value):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", value.strip())
    return tuple(map(int, match.groups())) if match else None


def node_version():
    try:
        result = subprocess.run(["node", "--version"], capture_output=True, text=True,
                                stdin=subprocess.DEVNULL, timeout=60, check=True)
        return parse_node_version(result.stdout)
    except (OSError, subprocess.SubprocessError):
        return None


def node_supported(version):
    return version is not None and version >= NODE_MIN


def node_label(version):
    return ".".join(map(str, version)) if version is not None else "unknown"
