"""Build, check and render every content JSON in production order. Resumable.

Usage: python -I -X utf8 -u tools/produce.py [--template auto|A..K|S] [--vertical] [--narrate [--voice F1 | M1 | ko-KR-SunHiNeural | Kore]]
       [--no-captions] [--no-render] [--keep-renders] [--look new|N] [order | N-M | N~M ...]
Orders pick contents by their file-name prefix (7 137 146); N-M or N~M is an inclusive range (1-100, 101~205), so two renderers
can split a batch. An unknown argument stops the run instead of being ignored. Needs Node.js 22.19+ (hyperframes@0.10.58).
Without --template (or with auto) each patent gets the template that fits its content (tools/pick.py; --vertical: among the
9:16 ones). Template A writes renders/<order>-<appno>.mp4; template X writes renders_x/... A adds the signature scenes when the content
has a signature block (S is an alias of A); E is D in a navy colour theme. By default a video has no voice-over: it carries
burned-in captions of its script, timed over each scene (narration.subtitle, no speech synthesis). --narrate (or
"narration": true in brief.json) adds a synthesized voice-over (suffix _nar); its narration.txt (voice + lines) is kept beside
the mp4, and a different --voice re-renders. --no-captions leaves the captions out; the .srt goes beside the mp4 and to
patents/, and turning captions on or off re-renders (the .srt beside the mp4 records which way it was made). A render made by an older
version of the skill (tools, templates) is made again; --keep-renders keeps it.
--look new makes the wanted patents again with other details (variety.py: shapes, sides, order of scenes, blueprint, underlines);
--look N asks for that version, 0 the first. The number is kept, so a run that was cut off is resumed without --look.
Each successful render is also delivered as patents/{출원번호}.mp4 with a thumbnail patents/{출원번호}.jpg (tools/export.py).
One log line per video in renders*/produce.log; RENDERED lines carry [i/N] and the estimated time left.
Videos carry no background music: captions, the transition sound effects and, with --narrate, the voice-over.
"""
import contextlib
import glob
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# python -I ignores PYTHONIOENCODING: keep progress output (Korean, CLI bars) printable on a cp949 console
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")
from hfpin import HF, NODE_MIN, NPX, node_version, run_tree  # noqa: E402

FLAGS = {"--narrate", "--no-narrate", "--captions", "--no-captions", "--music", "--no-music", "--stt", "--no-stt", "--no-story", "--no-render",
         "--no-3d", "--keep-renders", "--vertical"}  # --no-3d, --music, --no-music: no effect (3D cover, background music removed); --keep-renders: see stamp()


def die(msg):
    print("produce:", msg, file=sys.stderr, flush=True)
    sys.exit(2)


def brief():
    """The choices asked at the start (SKILL.md step 0), saved as PROJ/brief.json: the defaults of every run. {} if none."""
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "brief.json")  # PROJ/brief.json (read before ROOT is set)
    try:
        b = json.load(open(p, encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError as e:
        die(f"brief.json is not valid JSON: {e}")
    return b if isinstance(b, dict) else {}


def options(argv):
    """Flags and the orders to make. Anything unknown stops the run: a typo ('--templte', '1–100') must not mean 'everything'.
    brief.json gives the defaults (template, voice, narration, captions, stt); arguments override them."""
    b = brief()
    tpl = b.get("templates") or b.get("template") or "auto"
    o = {"template": tpl[0] if isinstance(tpl, list) else tpl, "voice": b.get("voice"), "look": None, "flags": set(), "want": []}
    if str(b.get("format", "")).replace(" ", "") == "9:16":  # the shape auto picks among (an explicit template has its own)
        o["flags"].add("--vertical")
    for key in ("narration", "captions", "stt"):  # a 'false' in brief.json is the --no-… flag
        if b.get(key) is False:
            o["flags"].add("--no-" + {"narration": "narrate"}.get(key, key))
    if b.get("narration") is True:  # the voice-over is off unless asked for (here or with --narrate)
        o["flags"].add("--narrate")
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--template", "--voice", "--look"):
            if i + 1 >= len(argv) or argv[i + 1].startswith("-"):
                die(f"{a} needs a value")
            o[a[2:]] = argv[i + 1]
            i += 2
            continue
        m = re.fullmatch(r"([0-9]+)(?:[-~]([0-9]+))?", a)  # 137, 1-100, 101~205
        if a in FLAGS:
            o["flags"].add(a)
            if not a.startswith("--no-"):  # --captions on the command line wins over captions: false in brief.json
                o["flags"].discard("--no-" + a[2:])
            elif a == "--no-narrate":  # and --no-narrate over narration: true
                o["flags"].discard("--narrate")
        elif m:
            lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
            if lo > hi:
                die(f"range {a}: the first order is after the last")
            o["want"].append((lo, hi))
        else:
            die(f"unknown argument {a!r} (see the usage at the top of tools/produce.py)")
        i += 1
    o["template"] = o["template"].upper()
    if o["template"] not in ("AUTO", *"ABCDEFGHIJKLMNS"):  # the keys of BUILDERS, S (ALIAS: made as A), and AUTO (pick.py)
        die(f"--template {o['template']}: auto, or one of A-N or S")
    if o["look"] is not None and not re.fullmatch(r"new|[0-9]{1,6}", o["look"]):
        die(f"--look {o['look']}: new, or a number (0 the first look)")
    if "--vertical" in argv and o["template"] not in ("AUTO", "B", "C", "F"):
        die(f"--vertical: template {o['template']} is 16:9 - leave --template out, or use B, C or F")
    return o


def preflight():
    """Stop before any work when no video could get through; otherwise every one fails on its own, an hour or more later."""
    v = node_version()
    need = ".".join(map(str, NODE_MIN))
    if v is None or not shutil.which(NPX):
        die(f"Node.js (node and npx) not found on PATH - HyperFrames needs Node.js {need} or newer: https://nodejs.org")
    if v < NODE_MIN:  # an older one fails every check, after build and narration
        die(f"Node.js {v[0]}.{v[1]} found - {HF} needs Node.js {need} or newer: install the current LTS from https://nodejs.org")
    missing = [x for x in ("ffmpeg", "ffprobe") if not shutil.which(x)]
    if missing:  # narration timing, the thumbnail and every export need them: say so now, not after the first render
        die(f"{' and '.join(missing)} not found on PATH - install FFmpeg (https://ffmpeg.org/download.html) and open a new terminal")
    if importlib.util.find_spec("numpy") is None:  # the drawings' pen strokes (figtrace.py)
        die("python package numpy is missing for this Python (python -I does not see user-site packages): "
            "python -m pip install numpy  (or -r requirements.txt of the toolkit)")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # PROJ: tools/ sits in it
    fonts = [os.path.join(root, "assets", "fonts", "NotoSansKR-VF.ttf"),
             os.path.join(root, "assets", "fonts_serif", "NotoSerifKR-VF.ttf")]
    gone = [os.path.relpath(p, root) for p in fonts if not os.path.exists(p)]  # fetched, not shipped with the skill
    if gone:  # every template renders with them: stop before build and narration instead of rendering in a fallback font
        die(f"font file(s) missing: {', '.join(gone)} - the Korean fonts are downloaded once, not part of the skill: "
            "python -I tools/fetch_fonts.py .  (Noto Sans KR, Noto Serif KR, SIL OFL, from Google Fonts)")


def voice_ready(nar, voice):
    """The voice can speak on this machine: say so once, at start, instead of 'SKIP narration failed' for every video.
    Returns the voice id narration records (check_voice: bare names → full IDs; unknown voices, a Chirp voice without its key)."""
    try:
        voice = nar.check_voice(voice)
    except Exception as e:
        die(f"voice {voice}: {e}")
    google = "Chirp3-HD" in voice or "Chirp-HD" in voice  # the same routing as narration.synth
    if not google and not shutil.which(nar.UVX):
        die(f"narration with {voice} runs {'Supertonic' if voice.startswith('Supertonic-') else 'edge-tts'} through uv's uvx, "
            "which is not installed - install uv (https://docs.astral.sh/uv/ : 'pip install uv' or 'winget install astral-sh.uv'), "
            "or put GOOGLE_TTS_API_KEY in .env and pass --voice Kore, or run with --no-narrate")
    if voice.startswith("Supertonic-") and voice not in READY:
        print(f"voice {voice}: checking Supertonic (the first run downloads its model, about 380 MB) ...", flush=True)
    got, note = nar.ready(voice)  # Supertonic that cannot run here: the edge voice of the same sex for the whole run
    if note and voice not in READY:
        print(f"NOTE {note}", flush=True)
    READY[voice] = got
    return got


READY = {}  # voice asked → voice that speaks, so the check and its note come once per run


def voice_first(voice):
    """voice_ready() before anything is built, so a wrong voice or a missing uvx stops the run at once."""
    import narration as nar
    voice_ready(nar, voice or nar.VOICE)


if __name__ == "__main__":
    OPTS = options(sys.argv[1:])  # before anything is built
    preflight()
    if "--narrate" in OPTS["flags"]:
        voice_first(OPTS["voice"])
from build import build as build_a  # noqa: E402
import build_b  # noqa: E402
import build_c  # noqa: E402
import build_def  # noqa: E402
import build_ghi  # noqa: E402
import build_j  # noqa: E402
import build_k  # noqa: E402
import build_3d  # noqa: E402
import build_sig  # noqa: E402
import sigcheck  # noqa: E402
import variety  # noqa: E402
from validate import check as validate  # noqa: E402
import storycheck  # noqa: E402
import pick  # noqa: E402
from export import delivery_current, export, record_verified, verification, verification_path  # noqa: E402
import narration  # noqa: E402
import captions  # noqa: E402
import fit916  # noqa: E402
import framecheck  # noqa: E402
import rendercheck  # noqa: E402
import pronounce  # noqa: E402
import postprocess  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# --yes: npm otherwise asks before installing the pinned version, and with output captured a person never sees the prompt
HYPERFRAMES = [NPX, "--yes", HF]
ENV = dict(os.environ, HYPERFRAMES_SKIP_SKILLS="1")


TEMPLATE = "A"  # with AUTO, the template of the content in hand (use())
AUTO = False  # no template asked for: pick.py chooses one per patent
VERTICAL = False  # AUTO among the 9:16 templates
NARRATE = True
CAPTIONS = True
STAMP = ""  # this skill version (stamp()), set by main()
KEEP = False  # --keep-renders: renders made by an older version of the skill count as current (see stamp)
STORY = True  # storycheck.py before each build: a claim the specification does not make stops that video; --no-story only logs it
STT = True  # pronunciation check of every narration clip (pronounce.py, faster-whisper); --no-stt or no package skips it
VOICE = narration.VOICE
def build_a_or_signature(path):
    """Template A: a content with a usable signature block gets the signature scenes between A's opening and its proof,
    features, uses and ending (build_sig; 40.5-56.5 s by type); any other content gets A's eight scenes (60 s)."""
    if not has_signature(path):
        return build_a(path)
    try:
        return build_sig.build(path, "videos", "")
    except Exception as e:  # a block sigcheck passed but the scenes cannot draw: still make the patent's video
        print(os.path.basename(path)[:-5], f"signature scenes failed ({type(e).__name__}: {e}); A's eight scenes instead", flush=True)
        return build_a(path)


def has_signature(path):
    try:
        c = json.load(open(path, encoding="utf-8"))
        sg = c.get("signature")
        return isinstance(sg, dict) and bool(sg) and not sigcheck.problems(c)  # {}: sigcheck has nothing to report
    except Exception:  # unreadable or misshapen content: validate reports it
        return False


BUILDERS = {"A": build_a_or_signature, "B": build_b.build, "C": build_c.build,
            "D": lambda p: build_def.build("D", p), "E": lambda p: build_def.build("E", p), "F": lambda p: build_def.build("F", p),
            "G": lambda p: build_ghi.build("G", p), "H": lambda p: build_ghi.build("H", p), "I": lambda p: build_ghi.build("I", p),
            "J": build_j.build, "K": build_k.build,
            "L": lambda p: build_3d.build("L", p), "M": lambda p: build_3d.build("M", p), "N": lambda p: build_3d.build("N", p)}
ALIAS = {"S": "A"}  # S (signature) is A since A adds the signature scenes itself; E stays a template: D in navy


def use(path):
    """With AUTO, make TEMPLATE the one that fits this content; the reason (for the log), or None when a template was given."""
    global TEMPLATE
    if not AUTO:
        return None
    try:
        TEMPLATE, why, _ = pick.pick(json.load(open(path, encoding="utf-8")), VERTICAL)
    except Exception:  # unreadable or misshapen content: validate says what is wrong with it
        TEMPLATE, why = "B" if VERTICAL else "A", "content could not be read"
    return why


def render_dir():
    return os.path.join(ROOT, "renders" if TEMPLATE == "A" else "renders_" + TEMPLATE.lower())


def log(msg):
    os.makedirs(render_dir(), exist_ok=True)
    with open(os.path.join(render_dir(), "produce.log"), "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S ") + msg + "\n")
    print(msg, flush=True)


def check_project(out):
    """(error count, warning codes) from `hyperframes check`; a check that did not run counts as an error."""
    t0 = time.time()
    try:
        r = run_tree(HYPERFRAMES + ["check", "--json"], 600, cwd=out, env=ENV)
    except subprocess.TimeoutExpired:
        return 1, ["check:timeout"]
    # the report printed by this run (0.9 prints it, and a cached result of an unchanged project is printed but not saved
    # again), else the report file this run wrote. An older file must not pass a project whose check crashed
    d = None
    out_txt = (r.stdout or "").strip()
    if "{" in out_txt:
        try:
            d = json.loads(out_txt[out_txt.index("{"):])
        except ValueError:
            d = None
    if not (isinstance(d, dict) and "ok" in d):
        reports = [p for p in glob.glob(os.path.join(out, ".hyperframes", "artifacts", "checks", "*.json")) if os.path.getmtime(p) >= t0 - 1]
        if not reports:
            return 1, [f"check:no-report rc={r.returncode} {(r.stderr or r.stdout or '').strip()[-200:]}"]
        d = json.load(open(max(reports, key=os.path.getmtime), encoding="utf-8"))
    if not isinstance(d, dict):
        return 1, ["check:malformed-report"]
    sections = [v for v in d.values() if isinstance(v, dict) and "ok" in v]
    errs = sum(max(int(v.get("errorCount", 0) or 0), int(v.get("ok") is not True)) for v in sections)
    if r.returncode != 0 or d.get("ok") is not True or not sections:
        errs = max(1, errs)
    warns = [f'{k}:{x.get("code")}' for k, v in d.items() if isinstance(v, dict) for x in v.get("findings", []) if x.get("severity") == "warning"]
    return errs, warns


def rendered_voice(mp4):
    """Voice of an earlier narrated render, from the narration.txt copied beside it (house voice when it predates the copy)."""
    try:  # errors=replace: the voice line is ASCII even when the file was re-saved in another code page (Notepad, cp949)
        line = open(mp4[:-4] + ".narration.txt", encoding="utf-8", errors="replace").readline()
    except OSError:
        return narration.VOICE
    return line[len("voice: "):].strip() if line.startswith("voice: ") else narration.VOICE


def sections(out, nofit):
    """'f2: no fit (3.8s)' → 'f2 [narration.overview]: no fit (3.8s)': the content field that voices that scene (template S:
    signature.narration.<scene>, which overrides every other source). narration.txt has no text for such a scene."""
    try:
        sc = {sid: f for sid, f, _, _ in narration.scenes(open(os.path.join(out, "index.html"), encoding="utf-8").read())}
        sig = any(narration.scene_key(f) in narration.SIG_SCENES for f in sc.values())  # built with signature scenes
        key = narration.scene_key if sig else narration.section_of  # narration.narrate's keyof
        field = {sid: ("signature.narration." if sig else "narration.") + key(f) for sid, f in sc.items() if key(f)}
    except Exception:  # only a hint: the warning itself must get out
        return nofit
    # an entry that already names its section ('f2 [overview]: no fit') has no bare scene id before the ':' and stays as it is
    return [r.replace(":", f" [{field[r.split(':')[0]]}]:", 1) if r.split(":")[0] in field else r for r in nofit]


def order_of(path):
    name = os.path.basename(path)
    head = name.split("-")[0]  # [0-9]: str.isdigit() also passes '²' and '①', which int() then refuses
    return int(head) if re.fullmatch(r"[0-9]+", head) and "-" in name else None


def target(slug):
    return os.path.join(render_dir(), slug + ("" if TEMPLATE == "A" else "_" + TEMPLATE.lower()) + ("_nar" if NARRATE else "") + ".mp4")


def newest_input(path):
    """mtime of the newest file this video is made from: its content, branding.json (contact, holder and disclaimer of every
    ending) and the patent's gazette data (holder, figures). Editing any of them makes the render out of date."""
    appno = os.path.basename(path)[:-5].split("-", 1)[-1]
    # every file of the patent (biblio.json, fulltext.txt for the holder, the figures: a figure added or extracted again
    # can also turn the signature scenes on, sigcheck requiring their drawing)
    srcs = [path, os.path.join(ROOT, "branding.json"), os.path.join(ROOT, "brief.json")]
    srcs += glob.glob(os.path.join(ROOT, "data", "patents", appno, "*"))
    srcs.append(os.path.join(ROOT, "data", "looks", appno))  # --look gave it another one
    return max(os.path.getmtime(p) for p in srcs if os.path.exists(p))


def stamp(root=None):
    """Fingerprint of the skill code that makes a video: the project's tools/*.py, template/ and the bundled GSAP. Written
    beside each render (<mp4>.skill); a render made before the skill was updated (new icons, readings, layouts) no longer
    matches and is made again, unless --keep-renders. A render from before stamps existed counts as made by an older skill."""
    import hashlib
    root = root or ROOT
    h = hashlib.sha1()
    files = sorted(glob.glob(os.path.join(root, "tools", "*.py")) + glob.glob(os.path.join(root, "template", "*"))
                   + glob.glob(os.path.join(root, "assets", "vendor", "*")))
    for f in files:
        if os.path.isfile(f):
            h.update(os.path.relpath(f, root).replace(os.sep, "/").encode())
            h.update(open(f, "rb").read().replace(b"\r\n", b"\n"))  # a Windows checkout of the same code is the same code
    return h.hexdigest()[:16]


def current(path, mp4):
    """Require a recent render with the requested voice and exact verified MP4/SRT files."""
    if not (os.path.exists(mp4) and os.path.getmtime(mp4) > newest_input(path)):
        return False
    receipt = verification(mp4)
    if not receipt or (not KEEP and receipt["stamp"] != STAMP):
        return False  # --keep-renders never treats an unchecked or modified file as verified
    return (receipt["srt"] is not None) == CAPTIONS and (not NARRATE or rendered_voice(mp4) == VOICE)


def wanted(order, want):
    return not want or any(lo <= order <= hi for lo, hi in want)


def due(path, render, want):
    """one() will build this file (for the [i/N] count)."""
    try:
        order = order_of(path)
        use(path)  # target() below is the picked template's file
        return order is not None and wanted(order, want) and not (render and current(path, target(os.path.basename(path)[:-5])))
    except OSError:  # removed or renamed meanwhile
        return False
    except Exception:  # counted: one() meets the same problem and logs it as this file's FAIL, the batch goes on
        return True


def progress(prog):
    """'[i/N ~1h05m left]': this video's place among those due in this run, and the rest at the pace so far."""
    i, n = prog["i"], max(prog["n"], prog["i"])
    s = (time.time() - prog["t0"]) / i * (n - i)
    left = "" if n == i else f" ~{int(s // 3600)}h{int(s % 3600 // 60):02d}m left" if s >= 3600 else f" ~{max(1, round(s / 60))}m left"
    return f"[{i}/{n}{left}]"


def main():
    global TEMPLATE, AUTO, VERTICAL, NARRATE, VOICE, CAPTIONS, STT, KEEP, STAMP, STORY
    o = options(sys.argv[1:])
    KEEP, STAMP = "--keep-renders" in o["flags"], stamp()
    AUTO, VERTICAL = o["template"] == "AUTO", "--vertical" in o["flags"]
    TEMPLATE, VOICE = "A" if AUTO else ALIAS.get(o["template"], o["template"]), o["voice"] or VOICE
    NARRATE = "--narrate" in o["flags"]  # off by default: captions only; --narrate adds the voice-over
    CAPTIONS = "--no-captions" not in o["flags"]
    STORY = "--no-story" not in o["flags"]
    STT = NARRATE and "--no-stt" not in o["flags"]
    if STT and not pronounce.available():
        STT = False
        log("pronunciation check off: faster-whisper is not installed (python -m pip install faster-whisper==1.2.1)")
    render, want = "--no-render" not in o["flags"], o["want"]
    if NARRATE:  # again here (cheap): main() is also called on its own, without the __main__ block's voice_first()
        VOICE = voice_ready(narration, VOICE)
    if o["look"] is not None:
        for p in sorted(glob.glob(os.path.join(ROOT, "data", "content", "*.json"))):
            if order_of(p) is not None and wanted(order_of(p), want):
                slug = os.path.basename(p)[:-5]
                log(f"{slug} look {variety.renew(slug.split('-', 1)[1], None if o['look'] == 'new' else int(o['look']))}")
    done, failed = set(), set()
    matched = 0
    prog = {"i": 0, "n": 0, "t0": time.time()}
    while True:  # re-scan after each pass so contents written meanwhile are picked up
        files = [p for p in sorted(glob.glob(os.path.join(ROOT, "data", "content", "*.json")))
                 if (p, os.path.getmtime(p)) not in done]
        if not files:
            break
        prog["n"] += sum(due(p, render, want) for p in files)
        for path in files:
            done.add((path, os.path.getmtime(path)))
            order = order_of(path)
            if order is not None and not wanted(order, want):
                continue
            matched += int(order is not None)
            try:
                if one(path, render, want, prog):
                    failed.discard(path)
                else:
                    failed.add(path)
            except Exception as e:  # continue the batch, but report failures to its caller
                failed.add(path)
                log(f"{os.path.basename(path)[:-5]} FAIL {type(e).__name__}: {str(e)[:300]}")
    if not matched:
        log("FAILED: no content matched the requested orders" if want else "FAILED: no valid content to build")
        return 1
    if failed:
        log("FAILED: " + ", ".join(os.path.basename(p) for p in sorted(failed)))
        return 1
    return 0


def one(path, render, want, prog):
    src_mtime = os.path.getmtime(path)  # before anything reads the content: an edit from here on is checked after the render
    order = order_of(path)
    if order is None:
        log(f"{os.path.basename(path)} SKIP file name is not <order>-<appno>.json")
        return False
    if not wanted(order, want):
        return True
    why = use(path)
    slug = os.path.basename(path)[:-5]
    appno = slug.split("-", 1)[1]
    mp4 = target(slug)
    if render and current(path, mp4):
        # Re-deliver only exact verified inputs; a missing/mismatched sidecar also triggers repair.
        if not delivery_current(mp4, appno):
            dst, jpg = export(mp4, appno)
            log(f"{slug} exported {os.path.relpath(dst, ROOT)} {os.path.relpath(jpg, ROOT)}")
        return True
    prog["i"] += 1
    if why:
        log(f"{slug} template {TEMPLATE} (auto): {why}")
    notes = []  # validate's non-blocking findings (long unbroken words; for A-K the S-only signature block)
    v = validate(path, TEMPLATE, notes)
    if notes:
        log(f"{slug} note (not blocking {TEMPLATE}): {' / '.join(notes)[:400]}")
    if v:
        log(f"{slug} SKIP content: {' / '.join(v)[:300]}")
        return False
    # the story: figures and strong words against the specification, the caption script against its scenes
    found = storycheck.check(json.load(open(path, encoding="utf-8")), ROOT)
    bad = [f"[{at}] {msg}" for lv, at, msg in found if lv == "오류"]
    look = [f"[{at}] {msg}" for lv, at, msg in found if lv == "확인"]
    craft = sum(1 for lv, _, _ in found if lv == "주의")
    if look or craft:
        log(f"{slug} story: 확인 {len(look)} · 주의 {craft} (python -I tools/storycheck.py data/content/{slug}.json)"
            + (f" - {' / '.join(look)[:300]}" if look else ""))
    if bad:
        log(f"{slug} {'SKIP story' if STORY else 'story error (not blocking: --no-story)'}: {' / '.join(bad)[:400]}")
        if STORY:
            return False
    try:  # the ending's holder line comes from the gazette; say so when it cannot (no biblio / full text fetched yet)
        from build import gazette_holder
        if not gazette_holder(json.load(open(path, encoding="utf-8")))[0]:
            log(f"{slug} holder: no gazette data (data/patents/<appno>) - the ending uses branding.json's holder")
    except Exception:
        pass
    if TEMPLATE == "A" and not has_signature(path) and isinstance(json.load(open(path, encoding="utf-8")).get("signature"), dict):
        log(f"{slug} signature scenes left out (the signature block has problems: python -I tools/validate.py); A's eight scenes built")
    out = BUILDERS[TEMPLATE](path)
    postprocess.run(out)  # pen draw-ons, font subsets
    if TEMPLATE == "F":  # 9:16: each scene's content centred in the frame (B's card and C's fields lay out to the full height)
        try:
            fit916.fit(out, fit916.snapshot_with(HYPERFRAMES, ENV), CAPTIONS, centre_line=True)
        except Exception as e:  # a scene that cannot be measured keeps its layout; so does the video
            log(f"{slug} 9:16 fit skipped: {type(e).__name__}: {str(e)[:200]}")
    if NARRATE:
        try:
            rep = narration.narrate(out, json.load(open(path, encoding="utf-8")), VOICE, captions=CAPTIONS)
        except Exception as e:  # network or TTS failure: skip this video (no silent render), say why
            log(f"{slug} SKIP narration failed: {e}")
            return False
        nofit = [r for r in rep if re.match(r"[^:]*: no fit", r)]  # 's5: no fit (3.1s)'
        log(f"{slug} narration " + " | ".join(r.split(":")[0] for r in rep if r not in nofit))
        if nofit:  # the video still renders, but these scenes are silent: their line is too long even at the fastest rate
            log(f"{slug} NO-FIT {' | '.join(sections(out, nofit))} - left silent, too long even spoken faster: shorten that line in "
                f"{os.path.relpath(path, ROOT)} (or write a short one where it is generated)")
        if STT:  # listen back to every clip: a misread number or word is reported for a person to hear (never blocks)
            try:
                for sid, meant, heard, why in pronounce.check(out):
                    log(f"{slug} PRON {sid}: {why} - meant '{meant}' heard '{heard}' (listen to this scene)")
                if CAPTIONS:  # the words' times are known now: each caption chunk appears when its first word is said
                    captions.retime(out)
            except Exception as e:
                log(f"{slug} pronunciation check failed: {type(e).__name__}: {str(e)[:200]}")
    elif CAPTIONS:  # no voice-over: the script as captions over each scene
        try:
            rep = narration.subtitle(out, json.load(open(path, encoding="utf-8")))
        except Exception as e:  # a video without its captions is not what was asked for: skip it, say why
            log(f"{slug} SKIP captions failed: {type(e).__name__}: {str(e)[:200]}")
            return False
        nofit = [r for r in rep if re.match(r"[^:]*: no fit", r)]
        if nofit:
            log(f"{slug} NO-FIT {' | '.join(sections(out, nofit))} - no caption, the line is too long to read in its scene: "
                f"shorten that line in {os.path.relpath(path, ROOT)}")
    errs, warns = check_project(out)
    if errs:
        log(f"{slug} SKIP check errors={errs} {warns[:5]}")
        return False
    if not render:
        log(f"{slug} built ok warnings={len(warns)} {sorted(set(warns))[:4]}")
        return True
    t = time.time()
    # A fresh path proves this invocation actually produced a file, even with coarse Windows timestamps.
    for old in (verification_path(mp4), mp4[:-4] + ".skill"):
        with contextlib.suppress(FileNotFoundError):
            os.remove(old)
    os.makedirs(render_dir(), exist_ok=True)  # a new project has renders/ only, and nothing may have been logged yet
    with tempfile.TemporaryDirectory(prefix=".candidate-", dir=render_dir()) as staging:
        candidate = os.path.join(staging, os.path.basename(mp4))
        # npx.cmd uses cmd.exe: keep paths relative on Windows (a project path may contain '&').
        target_arg = os.path.relpath(candidate, out) if os.name == "nt" else candidate
        try:
            r = run_tree(HYPERFRAMES + ["render", "-q", "delivery", "-o", target_arg], 1800, cwd=out, env=ENV)
        except subprocess.TimeoutExpired:
            log(f"{slug} RENDER FAIL {progress(prog)} timeout after {time.time() - t:.0f}s")
            return False
        if r.returncode != 0 or not os.path.isfile(candidate):
            log(f"{slug} RENDER FAIL {progress(prog)} rc={r.returncode}: {((r.stderr or '') + (r.stdout or ''))[-300:]}")
            return False
        try:
            faults, notes = rendercheck.check(out, candidate, stt=STT)
        except Exception as e:
            faults, notes = [f"verification unavailable: {type(e).__name__}: {str(e)[:200]}"], []
        for n in notes:
            log(f"{slug} {'SOUND ' if n.startswith('loudness') or n.startswith('audio') else ''}{n}")
        if faults:
            os.replace(candidate, mp4 + ".bad")
            report = candidate[:-4] + ".rendercheck.txt"
            if os.path.isfile(report):
                os.replace(report, mp4 + ".bad.rendercheck.txt")
            log(f"{slug} RENDER CHECK FAIL {'; '.join(faults)} - not exported (kept as {os.path.basename(mp4)}.bad)")
            return False
        try:  # advisory visual checks still report findings for a person
            for sid, start, why in framecheck.check(out, candidate):
                log(f"{slug} FRAME {sid} at {start:.1f}s: {'; '.join(why)} (look at this scene)")
        except Exception as e:
            log(f"{slug} FRAME UNVERIFIED: {type(e).__name__}: {str(e)[:200]}")
        os.replace(candidate, mp4)
        for ext in (".rendercheck.txt", ".framecheck.txt"):
            report = candidate[:-4] + ext
            if os.path.isfile(report):
                os.replace(report, mp4[:-4] + ext)
            else:
                with contextlib.suppress(FileNotFoundError):
                    os.remove(mp4[:-4] + ext)
    if NARRATE:  # remembers the voice of this render (see rendered_voice)
        shutil.copyfile(os.path.join(out, "narration.txt"), mp4[:-4] + ".narration.txt")
    srt, side = os.path.join(out, "narration.srt"), mp4[:-4] + ".srt"  # and whether it has captions (see current)
    if CAPTIONS and os.path.exists(srt):
        shutil.copyfile(srt, side)
    elif os.path.exists(side):
        os.remove(side)  # a render without captions: the old cues must not be delivered with it (export drops patents/*.srt)
    if os.path.getmtime(path) != src_mtime:  # edited while being built or rendered: this video shows the older content
        os.utime(mp4, (src_mtime, src_mtime))  # not newer than the edit, so this run's re-scan (or the next run) renders it again
        log(f"{slug} content changed during build/render - rendering again")
        return True  # main re-scans the edited content; this run has not delivered it
    record_verified(mp4, captions=CAPTIONS, stamp=STAMP)
    with open(mp4[:-4] + ".skill", "w", encoding="utf-8") as f:
        f.write(STAMP + "\n")
    log(f"{slug} RENDERED + VERIFIED {progress(prog)} {time.time() - t:.0f}s warnings={len(warns)}"
        + (f" {sorted(set(warns))[:4]}" if warns else ""))
    dst, jpg = export(mp4, appno)
    log(f"{slug} exported {os.path.relpath(dst, ROOT)} {os.path.relpath(jpg, ROOT)}")
    return True


if __name__ == "__main__":
    sys.exit(main())
