"""The HyperFrames version this skill is checked and rendered with, and the npx command that runs it."""
import os
import re
import subprocess

NODE_MIN = (22, 19)  # the pin's package.json: engines node >=22.19.0 (on an older one every video fails at its check)
NPX = "npx.cmd" if os.name == "nt" else "npx"
HF = "hyperframes@0.10.58"
# The HyperFrames CLI reports usage to PostHog unless this is set; the skill's runs (check, render) leave it off.
# A value the user set themselves is kept.
os.environ.setdefault("HYPERFRAMES_NO_TELEMETRY", "1")


def node_version():
    """(major, minor) of the node on PATH, or None when it does not answer."""
    try:
        r = subprocess.run(["node", "--version"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.match(r"v?(\d+)\.(\d+)", r.stdout.strip())
    return (int(m.group(1)), int(m.group(2))) if m else None


def run_tree(cmd, timeout, **kw):
    """subprocess.run for npx: on timeout the whole process tree goes (npx → node → Chrome), not only npx. Killing just the
    child left node rendering on (POSIX: an mp4 written later, unchecked) and, on Windows, kept run() waiting on the pipes."""
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                          encoding="utf-8", errors="replace", **group, **kw) as p:
        try:
            out, err = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
            else:
                import signal
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except OSError:
                    pass
            p.communicate()
            raise
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)
