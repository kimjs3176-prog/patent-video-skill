"""GSAP for the built videos: a pinned copy checked by its hash, installed in each project, instead of a CDN download.

The skill ships assets/vendor/gsap.min.js (GSAP 3.15.1, the npm package's dist file, unmodified; GreenSock standard
"no charge" license, see NOTICE.md). setup_project copies it to <project>/assets/vendor; every build copies it on to the
video's assets/vendor and index.html loads it from there, so a render needs no network for GSAP and runs the exact file
this skill was tested with. If the copy is missing or does not match SHA256, index.html loads the same version from
jsDelivr with an integrity hash instead (the browser refuses a file that differs), and a note says why.
"""
import hashlib
import os
import shutil

VERSION = "3.15.1"
SHA256 = "3d1bea374ab1b703cc5c4105358eec63c4465efdc573931dc116e34a0a190c1b"
SRI = "sha384-3vCAhD+a3BOliP3QqjQINn6ZWiZxoqu0WFxX5ZQZgqekDZuSb1mJBrrLMmu94H8f"  # the same file, for the CDN fallback
LOCAL = "assets/vendor/gsap.min.js"
TAG = f'<script src="{LOCAL}"></script>'
CDN_TAG = (f'<script src="https://cdn.jsdelivr.net/npm/gsap@{VERSION}/dist/gsap.min.js" integrity="{SRI}" '
           'crossorigin="anonymous"></script>')


def _sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def install(out, root):
    """Put the checked GSAP beside a built index.html; True when the local copy is used, False for the CDN fallback."""
    src = os.path.join(root, "assets", "vendor", "gsap.min.js")
    ok = os.path.exists(src) and _sha256(src) == SHA256
    if ok:
        dst = os.path.join(out, *LOCAL.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if not os.path.exists(dst) or _sha256(dst) != SHA256:
            shutil.copyfile(src, dst)
        return True
    ip = os.path.join(out, "index.html")
    html = open(ip, encoding="utf-8").read()
    open(ip, "w", encoding="utf-8").write(html.replace(TAG, CDN_TAG))
    why = "missing" if not os.path.exists(src) else "changed (hash differs)"
    print(f"note: {os.path.relpath(src, root)} is {why} - this video loads GSAP {VERSION} from jsDelivr (hash-checked); "
          "run setup_project.py again to restore the local copy")
    return False
