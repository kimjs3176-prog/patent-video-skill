"""Frame check: look at every scene of a rendered video for the three faults a frame sheet shows and an eye can miss in a
batch - a scene that stays blank, one whose picture has almost no contrast, and one that freezes after its entrance.
A scene that trips one is reported, so a person looks at that scene instead of the whole batch. Nothing is changed and
nothing blocks the export.

Method and thresholds follow the strip check of ReelForge (github.com/gongnyang/reelforge, scripts/gallery-verify.mjs,
Apache-2.0), rewritten here: frames are sampled with ffmpeg (already required) at FPS per second, shrunk to a small grey
image, and read without extra packages.
- blank: mean luma at or below 3, or at or above 252, in BLANK_RATIO of the scene's frames
- low contrast: fewer than MIN_CONTRAST_RATIO of the visible frames span MIN_LUMA_RANGE levels of luma
- frozen: after the frame where the scene first shows something, no two neighbouring frames differ by MIN_MEAN_ABS on
  average with at least MIN_CHANGED of the pixels changed. The caption band at the bottom is left out (a new caption
  line is not motion of the scene).

Usage: python -I tools/framecheck.py videos/<slug>/ renders/<slug>.mp4 [...]   (pairs: project folder, its render)
"""
import os
import re
import subprocess
import sys

FPS = 2
W = 192  # sample width; the height follows the video's aspect
BLANK_LOW, BLANK_HIGH, BLANK_RATIO = 3, 252, 0.8
MIN_LUMA_RANGE, MIN_CONTRAST_RATIO = 20, 0.4
MIN_MEAN_ABS, MIN_CHANGED = 0.35, 0.003
CAPTION_CUT = 0.13  # bottom share of the frame left out of the motion test (captions.py's band, with margin)
SKIP = 0.4  # seconds at each scene edge left out: transitions between scenes are not the scene


def scenes(index_html):
    """[(scene id, start, duration)] from a built index.html (as narration.scenes, without its imports)."""
    return [(m.group(1), float(m.group(2)), float(m.group(3))) for m in re.finditer(
        r'<div id="([^"]+)" data-composition-id="[^"]+" data-composition-src="compositions/[^"]+" '
        r'data-start="([\d.]+)" data-duration="([\d.]+)"', index_html) if m.group(1) not in ("tx", "cap")]


def _size(mp4):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", mp4], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
    return w, h


def frames(mp4):
    """[(time, grey bytes)] at FPS per second, W wide."""
    w, h = _size(mp4)
    hh = max(2, round(W * h / w / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", f"fps={FPS},scale={W}:{hh}:flags=area,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    n = W * hh
    return [((i + 0.5) / FPS, raw[i * n:(i + 1) * n]) for i in range(len(raw) // n)], hh


def _stats(px):
    return sum(px) / len(px), min(px), max(px)


def _diff(a, b):
    total = changed = 0
    for x, y in zip(a, b):
        d = x - y if x > y else y - x
        total += d
        if d >= 4:
            changed += 1
    return total / len(a), changed / len(a)


def judge(fr, hh):
    """Reasons a scene's frames look wrong ([] when they look fine)."""
    if len(fr) < 2:
        return []
    stats = [_stats(px) for px in fr]
    extreme = [s for s in stats if s[0] <= BLANK_LOW or s[0] >= BLANK_HIGH]
    visible = [s for s in stats if BLANK_LOW < s[0] < BLANK_HIGH]
    if not visible or len(extreme) / len(stats) >= BLANK_RATIO:
        return ["blank"]
    why = []
    if sum(1 for s in visible if s[2] - s[1] >= MIN_LUMA_RANGE) / len(visible) < MIN_CONTRAST_RATIO:
        why.append(f"low contrast (luma range {max(s[2] - s[1] for s in visible)})")
    shown = next((i for i, s in enumerate(stats) if BLANK_LOW < s[0] < BLANK_HIGH and s[2] - s[1] >= MIN_LUMA_RANGE), 0)
    keep = W * int(hh * (1 - CAPTION_CUT))  # rows above the caption band
    pairs = [_diff(fr[i - 1][:keep], fr[i][:keep]) for i in range(max(1, shown + 1), len(fr))]
    if pairs and not any(m >= MIN_MEAN_ABS and c >= MIN_CHANGED for m, c in pairs):
        why.append(f"frozen after {shown / FPS:.1f}s (largest change {max(m for m, _ in pairs):.2f})")
    return why


def check(out, mp4):
    """[(scene id, start, reasons)] for the scenes of a render that look wrong; writes framecheck.txt beside the mp4."""
    sc = scenes(open(os.path.join(out, "index.html"), encoding="utf-8").read())
    fr, hh = frames(mp4)
    found, report = [], []
    for sid, start, dur in sc:
        part = [px for t, px in fr if start + SKIP <= t < start + dur - SKIP]
        why = judge(part, hh)
        report.append(f"{sid} {start:.1f}s+{dur:.1f}s {len(part)} frames" + (" CHECK " + "; ".join(why) if why else ""))
        if why:
            found.append((sid, start, why))
    open(mp4[:-4] + ".framecheck.txt", "w", encoding="utf-8").write("\n".join(report) + "\n")
    return found


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if not args or len(args) % 2:
        sys.exit(__doc__.strip().splitlines()[-1])
    bad = 0
    for out, mp4 in zip(args[::2], args[1::2]):
        for sid, start, why in check(out, mp4):
            bad += 1
            print(f"{os.path.basename(mp4)} {sid} at {start:.1f}s: {'; '.join(why)}")
    print(f"{bad} scene(s) to look at" if bad else "all scenes show something and move")
