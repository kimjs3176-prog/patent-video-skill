"""Fetch the two Korean variable fonts the templates render with (Noto Sans KR, Noto Serif KR).

They are not kept in the repository: each is larger than the 5 MiB per-file limit of the plugin directory, and a build
never loads a whole font anyway (fontsub.py subsets the glyphs of each video). So they are downloaded once per project,
by setup_project.py automatically, and checked against their SHA-256 before they are used.

Every file comes from Google Fonts (github.com/google/fonts) at a pinned commit, so the bytes of a URL never change.
License: SIL Open Font License 1.1 (texts in assets/fonts/licenses/Noto*KR-OFL.txt); the Latin subsets and Pretendard
that ship with the skill are OFL too.

Usage:
  python -I -X utf8 fetch_fonts.py <project-dir>   # into <dir>/assets/fonts/ and <dir>/assets/fonts_serif/
  python -I -X utf8 fetch_fonts.py --skill         # into this skill's own assets (for a checkout used as the skill)
  python -I -X utf8 fetch_fonts.py --check <dir>   # report what is missing, download nothing; exit 1 when incomplete
"""
import hashlib
import os
import sys
import urllib.request

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/google/fonts"
# (path inside the target folder, url, sha256, size in bytes)
FONTS = [
    ("assets/fonts/NotoSansKR-VF.ttf",
     f"{RAW}/b38c5c93af322c45f633e17ac440ec1e6c94d489/ofl/notosanskr/NotoSansKR%5Bwght%5D.ttf",
     "194018e6b2b293a7964f037b25c0249ce1418bc9ab3c971060a03aa57861e252", 10414588),
    ("assets/fonts_serif/NotoSerifKR-VF.ttf",
     f"{RAW}/8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5/ofl/notoserifkr/NotoSerifKR%5Bwght%5D.ttf",
     "11f8d5de6f1b79195efba3828aaa2ec95c1178f5ae976fb23c8d53250a9938f3", 23795420),
]


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(path, sha):
    """True when the file at path is exactly the pinned font (a partial download or another build is not)."""
    return os.path.exists(path) and digest(path) == sha


def have(dst):
    """The fonts missing (or different) under dst, as (relative path, url, sha, size)."""
    return [f for f in FONTS if not verify(os.path.join(dst, f[0].replace("/", os.sep)), f[2])]


def get(rel, url, sha, size, dst, say=print):
    """Download one font to dst/rel; the bytes are checked before they replace anything."""
    out = os.path.join(dst, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    say(f"fetch_fonts: {rel} ({size / 1e6:.1f} MB) from Google Fonts ...")
    tmp = out + ".part"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "patent-tech-video"}), timeout=180) as r, \
                open(tmp, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
        got = digest(tmp)
        if got != sha:
            raise ValueError(f"SHA-256 {got} does not match the pinned {sha} (partial or changed download)")
        os.replace(tmp, out)
    except Exception as e:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise SystemExit(f"fetch_fonts: could not download {rel}: {e}\n"
                         f"  Download it yourself from {url}\n  and save it as {out}") from None
    return out


def ensure(dst, say=print):
    """Put the fonts under dst when they are not already there (and identical). Returns the ones still missing/stale."""
    missing = have(dst)
    if not missing:
        return []
    say(f"note: the two Korean fonts are not part of the skill ({len(missing)} to fetch, 34 MB in all: Noto Sans KR, "
        "Noto Serif KR, SIL OFL - Google Fonts at a pinned commit)")
    for rel, url, sha, size in missing:
        try:
            get(rel, url, sha, size, dst, say=say)
        except SystemExit as e:
            print(str(e), file=sys.stderr, flush=True)
    return have(dst)


def main(argv):
    usage = "usage: python -I -X utf8 fetch_fonts.py <project-dir> | --skill | --check <project-dir>"
    if len(argv) == 2 and argv[1] == "--skill":  # a checkout used as the skill: the setup copies fonts from here
        dst = SKILL
    elif len(argv) == 3 and argv[1] == "--check":
        missing = have(os.path.abspath(os.path.expanduser(argv[2])))
        print("fonts: complete" if not missing else "fonts: missing " + ", ".join(f[0] for f in missing))
        return 0 if not missing else 1
    elif len(argv) == 2 and not argv[1].startswith("-"):
        dst = os.path.abspath(os.path.expanduser(argv[1]))
    else:
        raise SystemExit(usage)
    left = ensure(dst)
    if left:
        print("fonts: still missing " + ", ".join(f[0] for f in left), file=sys.stderr, flush=True)
    return 0 if not left else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the notes contain Korean and a Windows pipe is cp949
    sys.exit(main(sys.argv))
