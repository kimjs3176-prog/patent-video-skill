"""Copy the toolkit into the plugin's skill folder, so the installed plugin carries everything it needs to make videos
(no separate download of the repository): plugin/skills/patent-tech-video/toolkit/{scripts,assets,requirements.txt}.
The personal narration skill (toolkit/skills) stays out: Codex finds every SKILL.md below skills/, so it would show up as a
second skill answering the same requests.

Run after every toolkit change (tests/test_bundle.py fails while the copy is behind):
    python -I toolkit/bundle_plugin.py            # refresh the copy
    python -I toolkit/bundle_plugin.py --zip DIR  # also write DIR/patent-tech-video.zip (the plugin folder, for a
                                                  # claude.ai / Cowork plugin upload) and
                                                  # DIR/patent-tech-video-skill.zip (the skill folder alone, for a
                                                  # ChatGPT skill upload)
"""
import argparse
import os
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))  # toolkit/
REPO = os.path.dirname(HERE)
PLUGIN = os.path.join(REPO, "plugin")
DEST = os.path.join(PLUGIN, "skills", "patent-tech-video", "toolkit")
PARTS = ("scripts", "assets", "requirements.txt")
# Downloaded fonts exceed the plugin file limit. Local sound effects are not for redistribution.
LOCAL_ONLY = {"assets/fonts/NotoSansKR-VF.ttf", "assets/fonts_serif/NotoSerifKR-VF.ttf"}
ARCHIVES = ("patent-tech-video.zip", "patent-tech-video-skill.zip")


def wanted(rel):
    rel = rel.replace("\\", "/")
    parts = rel.split("/")
    if "__pycache__" in parts or rel.endswith((".pyc", ".bak", ".part")) or parts[-1] in ARCHIVES:
        return False
    return not rel.startswith("assets/sfx/") and rel not in LOCAL_ONLY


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


def zip_folder(folder, path, top=""):
    """Zip a folder's files; top: the folder name they sit in inside the zip ("" = at its root)."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    output = os.path.realpath(path)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                full = os.path.join(root, f)
                # Check toolkit-relative paths even for local files added after bundle().
                if wanted(f) and wanted(os.path.relpath(full, DEST)) and os.path.realpath(full) != output:
                    z.write(full, os.path.join(top, os.path.relpath(full, folder)))
    print("wrote", path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", metavar="DIR", help="also write plugin and skill archives")
    args = parser.parse_args()
    bundle()
    if args.zip is not None:
        zip_folder(PLUGIN, os.path.join(args.zip, ARCHIVES[0]))
        zip_folder(os.path.dirname(DEST), os.path.join(args.zip, ARCHIVES[1]), "patent-tech-video")
