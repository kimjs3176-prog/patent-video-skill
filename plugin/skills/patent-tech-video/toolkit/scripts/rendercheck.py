"""Render check: is the rendered file the video that was built, does it sound right, and is every narration line in it?
Run by produce.py on each mp4 right after the render, before it is exported.

1. The file (blocks the export): a video stream of the project's size, the project's length, an audio stream when the
   project has sound, every frame decodable to the end.
2. Loudness (corrected in place): the whole programme is measured (EBU R128). A video with a voice-over is brought to
   TARGET_LUFS with one fixed gain and a peak limiter, the picture copied as is - every delivered video then plays at the
   same level. Each narration clip was already set to the same loudness (narration.tidy); this is the level of the finished
   mix. A video with only transition sounds is measured and left alone.
3. Narration (reported, never blocks; needs faster-whisper): the finished audio is transcribed and each line's own time
   window is compared with the line. A line that is cut off by the next scene, missing from the mix or buried is reported
   for a person to listen to. pronounce.py checks each clip before the render; this checks what the video really contains.

Details go to <mp4>.rendercheck.txt.

Usage: python -I tools/rendercheck.py <project dir> <mp4> [...]   (prints the report; --no-fix measures without changing)
"""
import difflib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pronounce  # noqa: E402

TARGET_LUFS = -14.0  # the level streaming players normalise to; a quieter upload is played quieter than its neighbours
TOLERANCE = 1.0      # LU either way that is left alone
PEAK_DB = -1.0       # true-peak ceiling after the gain
MAX_GAIN = 12.0      # a mix further off than this is reported, not forced
DUR_SLACK = 0.5      # seconds the file may differ from the project's length (a frame or two of encoder padding)
MIN_HEARD = 0.6      # share of a line's letters that must be heard in its window; the recogniser itself mishears names


def _run(cmd, timeout=600):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def probe(mp4):
    """{'video': {...} | None, 'audio': {...} | None, 'duration': seconds} of a file, by ffprobe."""
    r = _run(["ffprobe", "-v", "error", "-show_entries",
              "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels:format=duration", "-of", "json", mp4])
    d = json.loads(r.stdout or "{}")
    got = {"video": None, "audio": None, "duration": float((d.get("format") or {}).get("duration") or 0)}
    for s in d.get("streams", []):
        if s.get("codec_type") in got and got[s["codec_type"]] is None:
            got[s["codec_type"]] = s
    return got


def expected(out):
    """(width, height, seconds, has sound, {scene id: (start, seconds)} of the voice clips) from a project's index.html."""
    with open(os.path.join(out, "index.html"), encoding="utf-8") as f:
        html = f.read()
    m = re.search(r'<div id="root"[^>]*>', html)
    root = m.group(0) if m else ""

    def num(name):
        v = re.search(rf'{name}="([\d.]+)"', root)
        return float(v.group(1)) if v else 0.0
    sound, voice = False, {}
    for tag in re.findall(r"<audio\b[^>]*>", html):
        src = re.search(r'src="([^"]+)"', tag)
        if not src or not os.path.exists(os.path.join(out, src.group(1))):
            continue
        sound = True
        st, du = re.search(r'data-start="([\d.]+)"', tag), re.search(r'data-duration="([\d.]+)"', tag)
        v = re.match(r"assets/voice/(.+)\.mp3$", src.group(1))
        if v and st and du:
            voice[v.group(1)] = (float(st.group(1)), float(du.group(1)))
    return int(num("data-width")), int(num("data-height")), num("data-duration"), sound, voice


def decodes(mp4):
    """Decoder complaints over the whole file ('' when every frame and sample decodes)."""
    r = _run(["ffmpeg", "-v", "error", "-xerror", "-i", mp4, "-f", "null", "-"], 900)
    return "" if r.returncode == 0 and not r.stderr.strip() else (r.stderr.strip() or f"ffmpeg exit {r.returncode}")[-300:]


def loudness(mp4):
    """(integrated LUFS, true peak dBFS) of a file's audio, or None when it cannot be measured (silence, no stream)."""
    r = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    i, p = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr), re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    if not i or not p or float(i[-1]) <= -69:  # -70: the meter's floor, nothing above the gate
        return None
    return float(i[-1]), float(p[-1])


def normalize(mp4, lufs, peak):
    """Bring a file's audio to TARGET_LUFS in place: one gain for the whole programme (no pumping), a limiter only when the
    gain would push peaks over PEAK_DB, the video stream copied. True when the file was rewritten."""
    gain = TARGET_LUFS - lufs
    if abs(gain) > MAX_GAIN:
        return False
    lim = f",alimiter=limit={10 ** (PEAK_DB / 20):.3f}:level=false:attack=3:release=60" if peak + gain > PEAK_DB else ""
    tmp = f"{mp4[:-4]}.{os.getpid()}.norm.mp4"
    try:
        r = _run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", mp4, "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy",
                  "-af", f"volume={gain:.2f}dB{lim}", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp])
        if r.returncode != 0 or not os.path.exists(tmp) or abs(probe(tmp)["duration"] - probe(mp4)["duration"]) > 0.1:
            return False
        os.replace(tmp, mp4)
        return True
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


RATE = 16000  # pronounce._pcm's sample rate


def heard(out, mp4, voice):
    """[(scene id, start, line, what was heard, share heard)] for the narration lines not found where they should play."""
    lines = pronounce.lines_of(out)
    if not lines or not voice:
        return []
    if pronounce._model is None:
        from faster_whisper import WhisperModel
        pronounce._model = WhisperModel(pronounce.MODEL, device="cpu", compute_type="int8")
    pcm = pronounce._pcm(mp4)
    try:  # one pass over the whole film, each word with its time
        segs, _ = pronounce._model.transcribe(pcm, language="ko", beam_size=5, word_timestamps=True)
        words = [(w.start, w.end, w.word.strip()) for s in segs for w in (s.words or [])]
    except Exception:  # faster-whisper's word alignment fails on some films (IndexError in find_alignment):
        words = None   # each line's own stretch of the sound is transcribed instead, without word times
    found = []
    for sid, meant in lines.items():
        if sid not in voice:
            continue
        st, du = voice[sid]
        if words is None:
            part = pcm[max(0, int((st - 0.4) * RATE)):int((st + du + 0.6) * RATE)]
            got = " ".join(s.text.strip() for s in pronounce._model.transcribe(part, language="ko", beam_size=5)[0])
        else:
            got = " ".join(w for a, b, w in words if st - 0.4 <= (a + b) / 2 <= st + du + 0.6)
        a, b = pronounce._letters(meant), pronounce._letters(got)
        if not a:
            continue
        same = sum(m.size for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
        if same / len(a) < MIN_HEARD:
            found.append((sid, st, meant, got, same / len(a)))
    return found


def check(out, mp4, stt=False, fix=True):
    """(faults, notes). faults: the file is not the video that was built - do not deliver it. notes: things to know or to
    listen to. Writes <mp4>.rendercheck.txt."""
    faults, notes = [], []
    w, h, total, sound, voice = expected(out)
    got = probe(mp4)
    v = got["video"]
    if not v:
        faults.append("no video stream")
    elif (v.get("width"), v.get("height")) != (w, h):
        faults.append(f"size {v.get('width')}x{v.get('height')}, the project is {w}x{h}")
    if total and abs(got["duration"] - total) > DUR_SLACK:
        faults.append(f"length {got['duration']:.2f}s, the project is {total:.2f}s")
    if sound and not got["audio"]:
        faults.append("no audio stream although the project has sound")
    bad = decodes(mp4)
    if bad:
        faults.append(f"does not decode cleanly: {bad}")
    if got["audio"] and not faults:
        lv = loudness(mp4)
        if lv is None:
            if voice:  # a narrated video whose voice-over did not reach the soundtrack is not a deliverable
                faults.append("audio is silent throughout although the project has a voice-over")
            else:
                notes.append("audio too quiet to measure (transition sounds only)")
        else:
            lufs, peak = lv
            line = f"loudness {lufs:.1f} LUFS, peak {peak:.1f} dBFS"
            if voice and abs(lufs - TARGET_LUFS) > TOLERANCE:
                if fix and normalize(mp4, lufs, peak):
                    after = loudness(mp4)
                    line += f" -> set to {after[0]:.1f} LUFS, peak {after[1]:.1f} dBFS" if after else " -> rewritten, could not be measured again"
                elif fix:
                    line += f" - {abs(TARGET_LUFS - lufs):.1f} LU from {TARGET_LUFS:.0f}, not corrected (too far off or ffmpeg failed): listen to it"
                else:
                    line += f" ({TARGET_LUFS - lufs:+.1f} LU to reach {TARGET_LUFS:.0f})"
            notes.append(line)
        if stt and voice:
            try:
                for sid, st, meant, said, share in heard(out, mp4, voice):
                    notes.append(f"NARRATION {sid} at {st:.1f}s: {share:.0%} of the line heard in the video - meant '{meant}' heard '{said}' (listen to this scene)")
            except Exception as e:
                # Speech review is advisory and separate from the mandatory stream and decoding checks.
                notes.append(f"NARRATION UNVERIFIED: {type(e).__name__}: {str(e)[:200]}")
    with open(mp4[:-4] + ".rendercheck.txt", "w", encoding="utf-8") as f:
        f.write("\n".join([f"FAULT {x}" for x in faults] + notes) + "\n")
    return faults, notes


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = [a for a in sys.argv[1:] if a != "--no-fix"]
    if not args or len(args) % 2:
        sys.exit(__doc__.strip().splitlines()[-1])
    failed = 0
    for out, mp4 in zip(args[::2], args[1::2]):
        faults, notes = check(out, mp4, stt=pronounce.available(), fix="--no-fix" not in sys.argv)
        failed += bool(faults)
        print(os.path.basename(mp4), "FAULT" if faults else "ok")
        for x in faults + notes:
            print("  " + x)
    sys.exit(1 if failed else 0)
