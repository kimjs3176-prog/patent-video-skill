"""Copy the toolkit into the plugin's skill folder, so the installed plugin carries everything it needs to make videos
(no separate download of the repository): plugin/skills/patent-tech-video/toolkit/{scripts,assets,skills,requirements.txt}.

Run after every toolkit change (tests/test_bundle.py fails while the copy is behind):
    python -I toolkit/bundle_plugin.py            # refresh the copy
    python -I toolkit/bundle_plugin.py --zip DIR  # also write DIR/patent-tech-video.zip (the plugin folder, for a
                                                  # claude.ai / Cowork plugin upload)
"""
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))  # toolkit/
REPO = os.path.dirname(HERE)
PLUGIN = os.path.join(REPO, "plugin")
DEST = os.path.join(PLUGIN, "skills", "patent-tech-video", "toolkit")
PARTS = ("scripts", "assets", "skills", "requirements.txt")
# Local-only files, gitignored: the Korean fonts fetch_fonts.py downloads (each over the plugin's 5 MiB per-file limit)
# and assets/sfx/ (sound effects that may not be redistributed). A checkout used as the skill has them; the plugin must not.
LOCAL_ONLY = ("assets/fonts/NotoSansKR-VF.ttf", "assets/fonts_serif/NotoSerifKR-VF.ttf")


def wanted(rel):
    rel = rel.replace("\\", "/")
    parts = rel.split("/")
    if "__pycache__" in parts or rel.endswith((".pyc", ".bak", ".part")):
        return False
    return "/".join(parts[:2]) != "assets/sfx" and rel not in LOCAL_ONLY


def sources():
    """{relative path: absolute source path} of everything bundled."""
    out = {}
    for part in PARTS:
        src = os.path.join(HERE, part)
        if os.path.isfile(src):
            out[part] = src
            continue
        for root, dirs, files in os.walk(src):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), HERE)
                if wanted(rel):
                    out[rel] = os.path.join(root, f)
    return out


def bundle():
    if os.path.isdir(DEST):
        shutil.rmtree(DEST)
    for rel, src in sources().items():
        dst = os.path.join(DEST, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    print("bundled", len(sources()), "files into", os.path.relpath(DEST, REPO))


def zip_plugin(outdir):
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "patent-tech-video.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(PLUGIN):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                full = os.path.join(root, f)
                inside = os.path.relpath(full, DEST)
                if os.path.abspath(full) == os.path.abspath(path) or (not inside.startswith("..") and not wanted(inside)):
                    continue
                z.write(full, os.path.relpath(full, PLUGIN))
    print("wrote", path)


if __name__ == "__main__":
    i = sys.argv.index("--zip") if "--zip" in sys.argv else None
    if i is not None and i + 1 >= len(sys.argv):
        sys.exit("usage: bundle_plugin.py [--zip DIR]")
    bundle()
    if i is not None:
        zip_plugin(sys.argv[i + 1])
