"""Narration: a spoken script per section, synthesised with edge-tts and laid onto a built project's scene timeline.

Script source: content["narration"] = {"hook", "overview", "process", "proof", "figures", "features", "apps", "outro"}
(1–2 spoken sentences each; see CONTENT_SPEC "narration"). Sections it leaves out get a plain line assembled from the content fields.

Each scene of the built project is matched to a section by its composition file name. Sections a template has no scene for
are merged into the previous scene (figures is dropped instead). The ending (outro) is never voiced.
The house voice is Supertonic 3 F1 (Supertonic-F1, female; Supertonic-M1 male), an open-weight TTS model run on this machine
(CPU, no key, the line never leaves the computer once the model is downloaded). If Supertonic cannot run here (no uv, the model
download fails), ready() switches to the edge-tts voice of the same sex (선희 / 인준) once, before any line is voiced.
--voice overrides it (check_voice(): a bare name maps to its voice, F1 → Supertonic-F1, Kore → ko-KR-Chirp3-HD-Kore (Google, needs
GOOGLE_TTS_API_KEY), SunHi → ko-KR-SunHiNeural,
Hyunsu → ko-KR-HyunsuMultilingualNeural; any "…-Chirp3-HD-<name>" or "…-Chirp-HD-<x>" voice goes to Google, every other name to
edge-tts; an unknown voice stops the run once). Before synthesis each line goes through speak(),
which turns what the screen writes into what a narrator says ("50~90분" → "50에서 90분", "℃" → "도", "가열·가압" → "가열, 가압",
"41.5 cm²" → "41.5 제곱센티미터", "CO₂" → "이산화탄소", "10⁸" → "10의 8제곱"). A line that does not fit its scene is re-voiced faster
(natural pace first, then +6 %, +12 %, up to +18 %) and then shortened by whole sentences, so narration never runs into the next scene.

Captions of the voiced lines are burned in and written as narration.srt (captions.py); --no-captions leaves them out.
Without a voice-over (produce.py's default) subtitle() burns in the same script as captions, timed over each scene, and no
speech is synthesized at all.

Usage: python -I tools/narration.py <project dir> <content.json> [--no-captions] [--voice F1 | M1 | ko-KR-SunHiNeural | Kore]
       python -I tools/narration.py --check data/content/<file>.json [...]   (template S: dry run, flags lines sped past +6 % or cut)
       python -I tools/narration.py --subtitle <project dir> <content.json>   (captions only, no voice)
       python -I tools/narration.py --check-captions data/content/<file>.json [...]   (template S: lines too long to read, no voice)
"""
import base64
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import explain  # noqa: E402
import versus  # noqa: E402
import optscenes  # noqa: E402
from build import AUDIO_MARK, ROOT, contact, contact_label  # noqa: E402
from visuals import pick_figures  # noqa: E402
# the titles template S puts on screen when a content leaves them out (l_run, l_path, q_ct/q_tubes/q_gel, q_problem): voiced
# the same, where '' + '.' used to voice a bare '.'
from build_sig import TITLES as SIG_TITLES, problem_title  # noqa: E402

EDGE_VOICE = "ko-KR-SunHiNeural"  # free edge-tts voice: 선희 (SunHi); the fallback of Supertonic-F1
ST_VOICE = "Supertonic-F1"  # house voice: Supertonic 3, female (Supertonic-M1 male)
ST_STYLES = ("F1", "F2", "F3", "F4", "F5", "M1", "M2", "M3", "M4", "M5")  # the model's preset voice styles
ST_FALLBACK = {"F": EDGE_VOICE, "M": "ko-KR-InJoonNeural"}  # edge-tts voice of the same sex when Supertonic cannot run
GOOGLE_VOICE = "ko-KR-Chirp3-HD-Aoede"  # natural narrator voice (female, calm) when a Google key is available
GOOGLE_TTS = "https://texttospeech.googleapis.com/v1/text:synthesize"
SILENT = {"outro"}  # the ending is never voiced
ORDER = ["hook", "overview", "process", "proof", "figures", "scene", "quote", "versus", "features", "apps", "outro"]
KEYS = {
    "hook": ("teaser", "cover", "hook", "hero", "open", "front"),
    "overview": ("reveal", "summary", "headline", "split", "brief", "name", "title"),
    "process": ("process", "timeline", "flow", "steps", "wave", "how"),
    "proof": ("proof", "results", "chart"),
    "figures": ("figures",),
    "scene": ("explain",),  # explain: the key condition as a moving picture
    "quote": ("quote",),  # optscenes: the claim's own sentence, highlighted
    "versus": ("versus",),  # versus: the usual way beside this one
    "features": ("features", "tiles", "effects", "points", "grid", "cards", "facts"),
    "apps": ("apps", "uses", "outlook", "network", "index"),
    "outro": ("outro", "end", "colophon"),
}
CACHE = os.path.join(ROOT, "data", "voice_cache")
UVX = "uvx.exe" if os.name == "nt" else "uvx"
EDGE_TTS = "edge-tts==7.4.2"  # pinned: the package is fetched from PyPI at run time
# Supertonic (code MIT, model OpenRAIL-M; NOTICE.md): the package pins the model's Hugging Face commit, downloaded once (~380 MB)
SUPERTONIC = "supertonic==1.3.1"
ST_SPEED = 1.05  # the model's own default pace, about edge-tts 선희 at +0 % (same lines: 3.1/6.5/4.8 s vs 3.5/6.2/5.0 s)
SYS_CERTS = "pip-system-certs==5.3"  # edge-tts trusts only certifi's roots; this makes it use the OS store (needs Python 3.10+)
CHIRP3_HD = ("Achernar", "Achird", "Algenib", "Algieba", "Alnilam", "Aoede", "Autonoe", "Callirrhoe", "Charon", "Despina", "Enceladus", "Erinome",
             "Fenrir", "Gacrux", "Iapetus", "Kore", "Laomedeia", "Leda", "Orus", "Puck", "Pulcherrima", "Rasalgethi", "Sadachbia", "Sadaltager",
             "Schedar", "Sulafat", "Umbriel", "Vindemiatrix", "Zephyr", "Zubenelgenubi")  # Google Chirp 3 HD: the same names in every language
EDGE_KO = {"SunHi": "ko-KR-SunHiNeural", "InJoon": "ko-KR-InJoonNeural", "Hyunsu": "ko-KR-HyunsuMultilingualNeural"}  # edge-tts --list-voices, ko-KR


def env_key(name):
    """An API key from the environment or the project's .env (NAME=value)."""
    if os.environ.get(name):
        return os.environ[name].strip()
    env = os.path.join(ROOT, ".env")
    if os.path.exists(env):
        with open(env, encoding="utf-8-sig") as f:  # -sig: Windows Notepad writes a BOM
            for line in f:
                if line.strip().startswith(name + "="):
                    return line.split("=", 1)[1].strip().strip('"\'') or None
    return None


def default_voice():
    return ST_VOICE


def check_voice(voice):
    """Full voice id for --voice, or ValueError for an unknown voice or a Google voice with no GOOGLE_TTS_API_KEY.
    produce.py calls this once at start, so a wrong voice stops the run with one clear message instead of a SKIP per video."""
    v = voice_id(voice)
    if ("Chirp3-HD" in v or "Chirp-HD" in v) and not env_key("GOOGLE_TTS_API_KEY"):
        raise ValueError(f"{v} is a Google voice and needs GOOGLE_TTS_API_KEY (environment or .env); or use --voice F1 (Supertonic)")
    return v


def voice_id(voice):
    """Full voice id, or ValueError. A bare name maps to its Korean voice (Kore → ko-KR-Chirp3-HD-Kore, SunHi → ko-KR-SunHiNeural):
    sent as is, 'Kore' went to edge-tts and every video of the batch failed on 'Invalid voice'."""
    v = (voice or "").strip()
    m = re.fullmatch(r"(?i)(?:supertonic(?:-3)?[-_ ]?)?([FM][1-5])", v)  # F1, M1, Supertonic-F1, supertonic-3-m1
    if m:
        return f"Supertonic-{m.group(1).upper()}"
    known = {**{f"ko-KR-Chirp3-HD-{n}": (n, f"Chirp3-HD-{n}") for n in CHIRP3_HD},  # the …Neural spellings only for edge voices (not KoreNeural)
             **{full: (n, full.split("-", 2)[2], n + "Neural", f"ko-KR-{n}Neural") for n, full in EDGE_KO.items()}}
    for full, alias in known.items():  # any case, with or without the language: kore, Chirp3-HD-Kore, SunHiNeural, ko-KR-HyunsuNeural
        if v.lower() in {x.lower() for x in (full, *alias)}:
            return full
    m = re.fullmatch(r"([a-z]{2,3}-[A-Z]{2,})-(?:Chirp3-HD-(\w+)|(Chirp-HD-\w+)|\w+Neural)", v)
    # by shape: another language (its voice lists are not kept here) and Google's Chirp-HD voices (listing them needs the key);
    # the engine's own error names a wrong one. A ko-KR id outside the lists above is a typo (ko-KR-SunHeeNeural)
    if m and (m.group(3) or m.group(1) != "ko-KR" and (not m.group(2) or m.group(2) in CHIRP3_HD)):
        return v
    raise ValueError(f"unknown voice {voice!r}: use F1 or M1 (Supertonic, the house voices; F2-F5, M2-M5 also work), ko-KR-Chirp3-HD-<name> (Google, needs GOOGLE_TTS_API_KEY; <name> is one of {', '.join(CHIRP3_HD)}) "
                     f"or an edge-tts voice ({', '.join(EDGE_KO.values())}); a bare name such as Kore or SunHi also works")


VOICE = default_voice()


# ---------------------------------------------------------------- spoken text
_SUP, _SUB = "⁰¹²³⁴⁵⁶⁷⁸⁹", "₀₁₂₃₄₅₆₇₈₉"
ENDS = ".?!。…"  # a line or sentence that ends in one of these is ended: a trailing ellipsis gets no full stop, and splits like "..."


def _plain(ch):
    """², ₂, ⁸, ①, ８, ⑩, Ⅱ … → the ASCII digits they stand for; any other character unchanged."""
    if ch.isascii() or not ch.isnumeric():
        return ch
    nf = unicodedata.normalize("NFKC", ch)
    if nf.isascii() and nf.isdigit():
        return nf
    if "\u2160" <= ch <= "\u217f":  # Ⅱ, ⅲ → 2, 3: NFKC makes them the letters II, iii, which the voice spells out
        return str(int(unicodedata.numeric(ch)))
    d = unicodedata.digit(ch, None)  # Arabic-Indic and other script digits, which NFKC leaves alone
    return ch if d is None else str(d)


# particles written after a symbol are re-picked for the word it is read as: 3 mL을 → 3 밀리리터를, H₂O를 → 물을
_PAIRS = {"을": "을를", "를": "을를", "이": "이가", "가": "이가", "은": "은는", "는": "은는", "과": "과와", "와": "과와", "으로": "으로로", "로": "으로로"}
_PART = r"(으로|을|를|이|가|은|는|과|와|로)(?![가-힣])"
# m², cm³, ㎡ …: 제곱/세제곱 + the length; ahead of the other units, or "cm" would take "cm²" and leave the voice a bare "²"
_LENGTH = {"km": "킬로미터", "cm": "센티미터", "mm": "밀리미터", "dm": "데시미터", "nm": "나노미터", "μm": "마이크로미터", "µm": "마이크로미터",
           "㎚": "나노미터", "㎛": "마이크로미터", "m": "미터"}  # "m" last: "nm²" must not be read n + 제곱미터
_POWER = {"2": "제곱", "3": "세제곱"}
DOSE = {"mg": "밀리그램", "g": "그램", "μg": "마이크로그램", "µg": "마이크로그램"}  # 30 mg/kg/day
_ELEMENT = {"Ca": "칼슘", "Mg": "마그네슘", "Fe": "철", "Zn": "아연", "Na": "나트륨", "Cu": "구리", "Mn": "망가니즈", "Se": "셀레늄"}  # two-letter symbols only: K and P are read as letters
PER = {"s": "초", "min": "분", "h": "시간", "hr": "시간", "10a": "10아르", "a": "아르", "ha": "헥타르", "mL": "밀리리터", "ml": "밀리리터", "dL": "데시리터", "cm": "센티미터", "L": "리터", "kg": "킬로그램", "g": "그램", "head": "마리", "well": "웰", "mol": "몰", "t": "톤", "ea": "개"}  # 'per' denominators
AREA = [(u + p, _POWER[_plain(p)] + k) for u, k in _LENGTH.items() for p in "²³"] + [
    (ch, _POWER[nf[-1]] + _LENGTH[nf[:-1]]) for ch in "㎟㎠㎡㎢㎣㎤㎥㎦" for nf in [unicodedata.normalize("NFKC", ch)]]
AREAS = "|".join(sorted({k for _, k in AREA}, key=len, reverse=True))  # 제곱미터 … after a slash: kg/m² is per square metre
COUNTS = "마리|포기|그루|개체|개|본|알|립|송이|두|수|명|병|매|장|봉|팩|대|톤|세포"  # what a slash counts: 마리/㎡, 톤/년
# formulas a narrator reads by name; with plain digits too (CO2) only for three or more symbols, since N2 or O2 can label a plot
_CHEM = {"Tris-HCl": "트리스 염산", "Tris": "트리스", "H₂O₂": "과산화수소", "CO₂": "이산화탄소", "H₂O": "물", "CH₄": "메탄", "NH₃": "암모니아", "N₂O": "아산화질소", "NO₂": "이산화질소",
         "SO₂": "이산화황", "O₂": "산소", "N₂": "질소", "H₂": "수소", "O₃": "오존", "H₂S": "황화수소",
         "C₂H₄": "에틸렌", "C₂H₅OH": "에탄올", "CH₃COOH": "아세트산", "KMnO₄": "과망가니즈산칼륨", "NaClO": "차아염소산나트륨", "ClO₂": "이산화염소",
         "Ca₃(PO₄)₂": "인산칼슘",
         "GA₃": "지베렐린산", "GA₄₊₇": "지베렐린 4, 7", "MeJA": "메틸 자스모네이트", "2,4-D": "이사디",  # plant growth regulators (GA₃ was read 가)
         "CaCO₃": "탄산칼슘", "CaCl₂": "염화칼슘", "NaCl": "염화나트륨", "KCl": "염화칼륨", "Na₂CO₃": "탄산나트륨", "KH₂PO₄": "인산이수소칼륨", "K₂HPO₄": "인산수소이칼륨",
         "MgSO₄": "황산마그네슘", "Ca(OH)₂": "수산화칼슘", "Ca(NO₃)₂": "질산칼슘", "Mg(NO₃)₂": "질산마그네슘",
         "(NH₄)₂SO₄": "황산암모늄", "NH₄NO₃": "질산암모늄", "KNO₃": "질산칼륨", "H₃PO₄": "인산", "CuSO₄": "황산구리", "ZnSO₄": "황산아연", "HCl": "염산", "NaOH": "수산화나트륨", "KOH": "수산화칼륨", "H₂SO₄": "황산", "HNO₃": "질산",
         "NO₃⁻-N": "질산태 질소", "NH₄⁺-N": "암모늄태 질소", "NO₃-N": "질산태 질소", "NH₄-N": "암모늄태 질소",
         "NO₃⁻": "질산 이온", "NH₄⁺": "암모늄 이온", "PO₄³⁻": "인산 이온",
         "Ca²⁺": "칼슘 이온", "Mg²⁺": "마그네슘 이온", "Fe²⁺": "철 이온", "Fe³⁺": "철 이온", "K⁺": "칼륨 이온", "Na⁺": "나트륨 이온",
         "NO₂⁻-N": "아질산태 질소", "NO₂⁻": "아질산 이온", "SO₄²⁻": "황산 이온", "HPO₄²⁻": "인산수소 이온", "H₂PO₄⁻": "인산이수소 이온",
         "HCO₃⁻": "탄산수소 이온", "CO₃²⁻": "탄산 이온", "Cl⁻": "염화 이온", "OH⁻": "수산화 이온", "H⁺": "수소 이온",
         "K₂O": "산화칼륨", "P₂O₅": "오산화인", "SiO₂": "이산화규소", "Fe₂O₃": "산화철", "CaO": "산화칼슘", "MgO": "산화마그네슘",
         "Cu²⁺": "구리 이온", "Zn²⁺": "아연 이온", "Mn²⁺": "망가니즈 이온", "Al³⁺": "알루미늄 이온"}  # the -N forms first: 질소 in that form, not the ion
FORMULAS = [(re.sub(f"[{_SUB}]", lambda m: f"[{m.group()}{_plain(m.group())}]", re.escape(f)) if len(f) > 2 else re.escape(f), k) for f, k in _CHEM.items()]  # escaped: Ca(OH)₂
UNITS = AREA + [("MPa·s", "메가파스칼초"), ("kPa·s", "킬로파스칼초"), ("mA/cm²", "밀리암페어 퍼 제곱센티미터"), ("mA/m²", "밀리암페어 퍼 제곱미터"), ("A/m²", "암페어 퍼 제곱미터"), ("N/cm²", "뉴턴 퍼 제곱센티미터"), ("N/mm²", "뉴턴 퍼 제곱밀리미터"), ("N/m²", "뉴턴 퍼 제곱미터"), ("Mpa", "메가파스칼"), ("kpa", "킬로파스칼"), ("kN", "킬로뉴턴"), ("mmHg", "밀리미터 수은주"), ("IU", "국제단위"), ("psi", "피에스아이"), ("kgf", "킬로그램힘"), ("atm", "기압"), ("bar", "바"), ("mesh", "메시"), ("MPa", "메가파스칼"), ("kPa", "킬로파스칼"), ("rpm", "알피엠"), ("mL", "밀리리터"), ("ml", "밀리리터"), ("μL", "마이크로리터"),
         ("µL", "마이크로리터"), ("ng", "나노그램"), ("pg", "피코그램"), ("mg", "밀리그램"), ("kg", "킬로그램"), ("μg", "마이크로그램"), ("µg", "마이크로그램"), ("μm", "마이크로미터"),
         ("µm", "마이크로미터"), ("㎛", "마이크로미터"), ("nm", "나노미터"), ("mm", "밀리미터"), ("cm", "센티미터"), ("kbp", "킬로염기쌍"), ("kb", "킬로베이스"), ("bp", "염기쌍"),
         ("kDa", "킬로달톤"), ("Da", "달톤"), ("dS/m", "데시지멘스 퍼 미터"), ("kcal", "킬로칼로리"), ("μS", "마이크로지멘스"), ("µS", "마이크로지멘스"), ("mS", "밀리지멘스"), ("mPa·s", "밀리파스칼초"), ("Pa·s", "파스칼초"), ("W/m·K", "와트 퍼 미터 켈빈"), ("MJ", "메가줄"), ("kJ", "킬로줄"), ("N·m", "뉴턴미터"), ("GPa", "기가파스칼"), ("mPa", "밀리파스칼"),
         ("Pa", "파스칼"), ("mmol", "밀리몰"), ("μmol", "마이크로몰"), ("µmol", "마이크로몰"), ("mol", "몰"), ("cc", "시시"), ("ha", "헥타르"), ("kHz", "킬로헤르츠"), ("Hz", "헤르츠"), ("mA", "밀리암페어"), ("kWh", "킬로와트시"), ("Wh", "와트시"), ("kW", "킬로와트"), ("W", "와트"), ("V", "볼트"), ("min", "분"),
         ("hr", "시간"), ("h", "시간"), ("kGy", "킬로그레이"), ("Gy", "그레이"), ("lux", "럭스"), ("lx", "럭스"), ("kV", "킬로볼트"), ("GHz", "기가헤르츠"), ("MHz", "메가헤르츠"), ("dB(A)", "데시벨 에이"), ("dB", "데시벨"), ("ppm", "피피엠"), ("ppb", "피피비"), ("t", "톤"), ("g", "그램"), ("L", "리터"), ("mM", "밀리몰"), ("nM", "나노몰"), ("μM", "마이크로몰"), ("µM", "마이크로몰"), ("M", "몰"),
         ("km", "킬로미터"), ("MW", "메가와트"), ("mAh", "밀리암페어시"), ("Ah", "암페어시"), ("MB", "메가바이트"), ("GB", "기가바이트"), ("TB", "테라바이트"), ("inch", "인치"), ("NTU", "엔티유"),
         ("s", "초"), ("m", "미터")]  # s and m last: every longer unit starting with them (min, mL, mg …) is read before


_SINO = "영일이삼사오육칠팔구"


def sino(n):
    """An integer in Sino-Korean words: 50 → 오십, 120 → 백이십, 3000 → 삼천."""
    if n == 0:
        return "영"
    out = ""
    for big, word in ((10 ** 8, "억"), (10 ** 4, "만")):
        if n >= big:
            out += ("" if word == "만" and n // big == 1 else sino(n // big)) + word  # 만 이천, not 일만
            n %= big
    for unit, word in ((1000, "천"), (100, "백"), (10, "십")):
        d, n = divmod(n, unit)
        if d:
            out += ("" if d == 1 else _SINO[d]) + word
    return out + (_SINO[n] if n else "")


_SAY = []  # [(written, said)] of the content being voiced: its "say" map, set by readings() for one narrate()/check()


def readings(c):
    """Use content c's "say" map ({"DEW POT": "듀 팟"}) in speak() from now on: brand and product names the voice would
    spell out letter by letter are said as written there, while screen and captions keep the written name."""
    global _SAY
    say = (c or {}).get("say") or {}
    _SAY = sorted(((w, r) for w, r in say.items() if isinstance(w, str) and isinstance(r, str) and w.strip() and r.strip()),
                  key=lambda x: len(x[0]), reverse=True)  # longest first: "BORA CELL" before "BORA"


def _unit_letters(m):
    """㎝, ㎏, ㎖, ㎥, ㎧ … (one character each, as patent gazettes set them) → cm, kg, mL, m³, m/s."""
    u = unicodedata.normalize("NFKC", m[0]).replace("∕", "/").replace("l", "L")
    return re.sub(r"[23]$", lambda d: {"2": "²", "3": "³"}[d[0]], u)


def speak(text):
    """What the screen writes → what a narrator says. Authored lines already written for the ear pass through unchanged."""
    # only tag-shaped text goes (<br />, <b>): '수분 <5%, 순도 >99%' keeps its figures
    t = html.unescape(re.sub(r"</?[A-Za-z][^<>]*>", " ", text.replace("|", ""))).replace("−", "-")
    t = re.sub("[\u3380-\u33df\u2113]", _unit_letters, t)
    t = re.sub(r"(?:시속\s*)?(\d[\d.,]*(?:\s*[~∼～–-]\s*\d[\d.,]*)?)\s*km\s*/\s*hr?(?![A-Za-z])", r"시속 \1 킬로미터", t)
    # ①, ８, ⑩ → 1, 8, 10, so the rules below see a number. Sub- and superscripts stay as written (Fe₂O₃, NH₄⁺, SO₄²⁻, 95%¹):
    # the voice reads them as before and the caption keeps them, where plain digits ran into one number (SO42⁻)
    t = "".join(ch if ch in _SUP + _SUB else _plain(ch) for ch in t)
    t = re.sub(r"[！-～]", lambda m: chr(ord(m.group()) - 0xFEE0), t)  # full-width letters and marks: ＬＥＤ → LED
    for w, r in _SAY:  # the content's own readings first: DEW POT → 듀 팟 (its particle re-picked: BORA CELL이 → 보라 셀이)
        t = re.sub(rf"(?<![A-Za-z0-9가-힣]){re.escape(w)}(?![A-Za-z0-9])(?:{_PART})?", lambda m, r=r: _say(r, m.group(1)), t)
    t = re.sub(r"(?<![A-Za-z])CRISPR(?:\s*[/-]\s*Cas\s*9)?(?![A-Za-z])", lambda m: "크리스퍼 카스나인" if "Cas" in m.group() else "크리스퍼", t)  # spelled out letter by letter
    # an equivalent written between the unit and its per-part (12 mg GAE/g: gallic acid equivalents per gram) moves after the
    # whole unit, so the per rules below read it: 그램당 12 밀리그램 GAE. Left as it was, the voice said 슬래시 g
    t = re.sub(r"(?<![A-Za-z])((?:m|μ|µ|n)?(?:g|mol|M))\s+([A-Z]{1,3}E|TEAC|[Tt]rolox)\s*/\s*(100\s*g|kg|g|100\s*mL|mL|L)(?![A-Za-z])", r"\1/\3 \2", t)
    t = re.sub(r"[φΦ⌀∅]\s*(?=\d)", "지름 ", t)  # φ20 mm
    # livestock and compost figures: a fall in one unit (COD 350→40 mg/L), NH₃-N, a ratio after an equals sign (질소:인산:칼리=3:1:2)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*(?:→|->)\s*(?=\d[\d,]*(?:\.\d+)?\s*(?:%|[A-Za-zμµ℃㎎㎏㎖]))", r"\1에서 ", t)
    t = re.sub(r"(?<![A-Za-z])NH(?:₃|3)\s*-\s*N(?![A-Za-z])", "암모니아태 질소", t)
    t = re.sub(r"(?<![A-Za-z])NO(?:₃⁻?|3)\s*-\s*N(?![A-Za-z])", "질산태 질소", t)
    t = re.sub(r"([가-힣]+(?:\s*:\s*[가-힣]+)+)\s*=\s*(\d+(?:\.\d+)?(?:\s*:\s*\d+(?:\.\d+)?)+)",
               lambda m: _say(re.sub(r"\s*:\s*", ", ", m[1]), "은") + " " + re.sub(r"\s*:\s*", " 대 ", m[2]), t)
    # field and machine figures: a soil's exchange capacity (12 cmol(+)/kg), a power in ps, a supply (220V/60Hz), a nitrogen rate (N 9 kg/10a)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*cmol\s*(?:\(\s*\+\s*\)|c|⁺|\+)?\s*(?:/\s*kg|[·∙⋅]?\s*kg⁻¹)(?![A-Za-z])", r"킬로그램당 \1 센티몰", t)
    t = re.sub(r"(\d)\s*(?:ps|PS|hp|HP)(?![A-Za-z/])", r"\1 마력", t)
    t = re.sub(r"(\d\s*V)\s*/\s*(?=\d+(?:\.\d+)?\s*Hz(?![A-Za-z]))", r"\1, ", t)
    t = re.sub(r"(?<![A-Za-z0-9-])N(?=\s+\d[\d,]*(?:\.\d+)?\s*kg\s*/\s*(?:10\s*a|ha)(?![A-Za-z]))", "질소", t)
    # cosmetics, ferments and seed: SPF 50+, PA++++, a fermenter's air (0.5 vvm), 5 L×2기, a cross's generation (BC₃F₂), a log range
    t = re.sub(r"(?<![A-Za-z])(SPF\s*\d+)\s*\+", r"\1 플러스", t)
    t = re.sub(r"(?<![A-Za-z])PA\s*(\+{1,4})(?!\+)", lambda m: "PA " + ("", "투 ", "쓰리 ", "포 ")[len(m[1]) - 1] + "플러스", t)
    t = re.sub(r"(\d)\s*vvm(?![A-Za-z])", r"\1 브이브이엠", t)
    t = re.sub(r"(\d\s*(?:L|㎥|m³|톤|리터|kg))\s*[×xX]\s*(?=\d+\s*(?:기|대|개|조)(?![가-힣]))", r"\1 ", t)
    t = re.sub(r"(?<![A-Za-z])(?:BC[₀-₉]+)?F[₀-₉]+(?![A-Za-z₀-₉])", lambda m: m.group().translate(str.maketrans(_SUB, "0123456789")), t)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*[~∼〜–]\s*(\d[\d,]*(?:\.\d+)?)\s*log\s*(CFU|cfu|PFU|pfu)\s*/\s*(g|mL|ml)(?![A-Za-z])",
               lambda m: f"{PER[m[4]]}당 {m[1]}에서 {m[2]} 로그 {m[3]}", t)
    # food figures: an enzyme's activity (500 U/g), a texture in newtons (경도 3.2 N; N alone is nitrogen), wort in degrees Plato
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?(?:\s*[~∼〜–]\s*\d[\d,]*(?:\.\d+)?)?)\s*(m?)(?:U|units?)\s*/\s*(mL|ml|L|mg|g|kg)(?![A-Za-z])",
               lambda m: f"{PER.get(m[3], '밀리그램')}당 {m[1]} {'밀리' if m[2] else ''}유닛", t)
    t = re.sub(r"((?:경도|강도|절단력|전단력|씹힘성|파단력|하중|응집력)[^\d\n.]{0,8}\d[\d,]*(?:\.\d+)?)\s*N(?![A-Za-z/·∙⋅])", r"\1 뉴턴", t)
    t = re.sub(r"(\d)\s*°\s*P(?![A-Za-z])", r"\1 플라토", t)
    # greenhouse figures: a heat transmittance (4.5 W/m²·K, °C), a heat load (1,200 kcal/㎡·h), a frame type (1-2W형, not watts),
    # opening hours (06:30~18:00; one clock time alone stays as written, it may be a ratio)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*(k?)W\s*/\s*\(?(?:m²|m2|제곱미터)\s*[·∙⋅]?\s*(K|℃|°C)(?![A-Za-z])\)?",
               lambda m: f"제곱미터 {'켈빈' if m[3] == 'K' else '도'}당 {m[1]} {'킬로' if m[2] else ''}와트", t)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*(k?)cal\s*/\s*\(?(?:m²|m2|제곱미터)\s*[·∙⋅/]?\s*hr?(?![A-Za-z·∙⋅])\)?",
               lambda m: f"제곱미터 시간당 {m[1]} {'킬로' if m[2] else ''}칼로리", t)
    t = re.sub(r"(?<![\d.~-])(\d)-(\d)\s*([WS])형", lambda m: f"{m[1]} 다시 {m[2]} {'더블유' if m[3] == 'W' else '에스'}형", t)
    t = re.sub(r"(?<![\d:])([01]?\d|2[0-4]):([0-5]\d)\s*[~∼〜–-]\s*([01]?\d|2[0-4]):([0-5]\d)(?![\d:])",
               lambda m: "에서 ".join(f"{int(h)}시" + (f" {int(n)}분" if int(n) else "") for h, n in ((m[1], m[2]), (m[3], m[4])))
               if m[1] != m[3] and ("00" in (m[2], m[4]) or m[1][0] == "0") else m[0], t)  # 1:20~1:30 희석 is a ratio
    t = re.sub(r"(?<![\d:.])(\d):(\d+(?:\.\d+)?)\s*[~∼〜–]\s*\1:(\d+(?:\.\d+)?)(?![\d:])", r"\1 대 \2에서 \1 대 \3", t)
    t = re.sub(r"((?:폭|너비|길이|높이|깊이|두께|지름|직경)\s*\d[\d,.]*\s*[A-Za-zμ㎜㎝]+)\s*[×xX]\s*(?=(?:폭|너비|길이|높이|깊이|두께)\s*\d)", r"\1, ", t)  # 폭 7 m × 길이 50 m
    t = re.sub(r"((?:경사도?|구배|기울기|축척)\s*)1\s*/\s*(\d[\d,]*)(?![\d/.])", r"\1\2분의 1", t)
    t = re.sub(r"(\d\s*k?V)\s*/\s*(\d+(?:\.\d+)?)\s*(m?)A(?![A-Za-z])", lambda m: f"{m[1]}, {m[2]} {'밀리' if m[3] else ''}암페어", t)  # 12V/5A
    # an ampere is told from a grade or a group (5 A급, A 처리구) by the voltage or the word 전류 before it
    t = re.sub(r"(\dk?\s?(?:V|볼트)[\s,·]*|전류[^\d\n.]{0,6})(\d+(?:\.\d+)?)\s*A(?![A-Za-z0-9가-힣/·])", r"\1\2 암페어", t)  # 12 V 5 A, 전류 0.5 A
    t = re.sub(r"(?<![A-Za-z])(?:dna|rna|mrna|pcr|rt-pcr|led)(?![A-Za-z])", lambda m: m[0].upper().replace("MRNA", "mRNA"), t)  # small letters are not spelled out
    t = re.sub(r"(?<![A-Za-z])Wi-?Fi(?![A-Za-z])", "와이파이", t, flags=re.I)
    t = re.sub(r"(?<=\d)\s*a(?=당)", "아르", t)  # 10 a당 → 10아르당 (the farm-area unit, read as a letter)
    t = re.sub(r"(?<![\d.])([35])\s?['’′]\s?-?\s?(?=말단|UTR|쪽|방향)", r"\1 프라임 ", t)  # the ends of a DNA strand: 5'-말단 → 5 프라임 말단
    # moisture bases: 12% (w.b.) → 12퍼센트, 습량 기준; 8% d.b. → 8퍼센트 건량 기준
    t = re.sub(r"(?<![A-Za-z])([wd])\.\s?b\.?(?![A-Za-z])", lambda m: {"w": "습량 기준", "d": "건량 기준"}[m.group(1)], t)
    # colour and water activity: L*a*b* → L, a, b; a* 값 → a 값 (the star was read aloud); aw 0.85 → 수분활성도 0.85; 1,200 cP → 센티푸아즈
    t = re.sub(r"(?<![A-Za-z0-9])L\*\s*a\*\s*b\*", "L, a, b", t)
    t = re.sub(r"(?<![A-Za-z0-9*])([Lab])\*(?![A-Za-z0-9*])", r"\1", t)
    t = re.sub(r"(?<![A-Za-z])[Aa][Ww](?![A-Za-z])(?=\s*(?:[\d<>≤≥]|값|가|이|는|은|를|을))", "수분활성도", t)
    t = re.sub(r"(?<=\d)\s*cP(?![A-Za-z])", " 센티푸아즈", t)
    t = re.sub(r"(?<![\d/])(50)\s*/\s*(60)\s*Hz(?![A-Za-z])", r"\1, \2 Hz", t)  # the two mains frequencies, not a rate
    t = re.sub(r"(?<![A-Za-z])C\s*[/:]\s*N\s*(?:(비|율)|ratio(?![A-Za-z]))", lambda m: "탄질" + {"율": "률"}.get(m.group(1), m.group(1) or "비"), t)  # C/N 비 → 탄질비
    # a fertilizer rate: N-P₂O₅-K₂O = 10-5-8 kg/10a → 10아르당 질소, 인산, 칼리 각각 10, 5, 8 킬로그램 (the dashes were read as
    # ranges and the oxides by their chemical names)
    t = re.sub(r"(?<![A-Za-z])\(?\s*N\s*-\s*(?:P₂O₅|P2O5|P)\s*-\s*(?:K₂O|K2O|K)(?![A-Za-z0-9₀-₉])\s*\)?\s*(?:=|:)?\s*(?:\(([^()]*)\))?\s*"
               r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)(?:\s*(kg|g)\s*/\s*(10a|ha|a)(?![A-Za-z]))?",
               lambda m: (" " if m.group().startswith("(") else "") + (f"{PER[m.group(6)]}당 " if m.group(5) else "") + f"질소, 인산, 칼리 각각 {m.group(2)}, {m.group(3)}, {m.group(4)}"
               + (f" {PER[m.group(5)]}" if m.group(5) else ""), t)
    for f, k in FORMULAS:  # CO₂ → 이산화탄소, H₂O₂ → 과산화수소 (not inside a longer formula or word, nor an ion: NO₂⁻ is not NO₂)
        # 이산화탄소(CO₂)를: the name once, not twice. Only the bare name: 부산물(H₂O) keeps its aside (부산물, 물)
        t = re.sub(rf"(?<![가-힣]){k}\s*\(\s*{f}\s*\)|(?<![A-Za-z0-9{_SUB}]){f}\s*\(\s*{k}\s*\)", k, t)
        t = re.sub(rf"(?<![A-Za-z0-9{_SUB}]){f}(?![A-Za-z0-9{_SUB}{_SUP}⁺⁻])(?:{_PART})?", lambda m, k=k: _say(k, m.group(1)), t)
    t = re.sub(r"(?<=\d)\s*d(?=\s*(?:후|간|째|동안|이내|이상|이하)(?![A-Za-z]))", "일", t)  # 7 d 후 → 7일 후
    t = re.sub(r"(?<![A-Za-z])[tT](?:₁/₂|1/2|₀\.₅|0\.5)(?![\w/])", "반감기", t)  # t₁/₂ 3.2 h → 반감기 3.2 시간
    t = re.sub(r"반감기\s*\(\s*반감기\s*\)", "반감기", t)  # 반감기(t₁/₂): the symbol is only a gloss
    t = re.sub(r"(?<![A-Za-z])(OD|IC|EC|LD|ED|LC|TCID|CCID|A)([₀-₉]+)", lambda m: f"{m.group(1)} {_plain(m.group(2))}", t)  # OD₆₀₀, IC₅₀
    t = re.sub(r"(?<=\d)\s*(k?)W\s*[·∙⋅]\s*h(?![A-Za-z])", r" \1Wh", t)  # 30 W·h → 30 Wh (와트시), not 와트, h
    t = re.sub(r"(?<![\d/.])([1-9])\s*/\s*([2-9])(?=\s*(?:MS|B5|N6|WPM|LS)(?![A-Za-z]))", r"\2분의 \1", t)  # 1/2 MS 배지
    t = re.sub(r"(?<![A-Za-z])(?:ca|approx)\.\s*(?=\d)|~\s*약\s*", "약 ", t)  # ca. 5배, ~약 30 → 약
    # sequence listing and numbered items: SEQ ID NO: 1 → 서열번호 1, No. 3 균주 → 3번 균주
    t = re.sub(r"\bSEQ\s*ID\s*NOS?\s*[.:]?\s*(?=\d)", "서열번호 ", t, flags=re.I)
    t = re.sub(r"(?<![A-Za-z])No\.\s*(\d+)", r"\1번", t)
    t = re.sub(r"(?<![\w&#])#\s*(\d+)(?=\s*(?:균주|계통|품종|시료|처리구|개체|라인|구획|시험구))", r"\1번", t)  # #3 계통 → 3번 계통
    _sub = r"(?:실시예|제조예|비교예|시험예)"
    t = re.sub(rf"((?<![가-힣])(?:표|도|{_sub})\s?)(\d+)-(\d+)(?![\d.])", r"\1\2 다시 \3", t)  # 표 2-1 → 표 2 다시 1
    t = re.sub(rf"(?<![\w.\-])(\d+)-(\d+)(?=\s*{_sub})", r"\1 다시 \2", t)  # 3-1 실시예
    t = re.sub(r"(?<![A-Za-z])FIGS?\.\s*(?=\d)|(?<![A-Za-z])Figs?\.\s*(?=\d)", "도 ", t)  # Fig. 3 → 도 3
    # a particle written after an acronym follows how it is read, letter by letter: PCR으로 → PCR로, ELISA을 → ELISA를
    t = re.sub(rf"(?<![A-Za-z])([A-Z][A-Z0-9]*[A-Z]){_PART}", lambda m: _say(m.group(1), m.group(2)), t)
    t = re.sub(r"\s*[·∙⋅]\s*(kg|g|L|mL|h|min|s|d)⁻¹(?![A-Za-z])", r"/\1", t)
    # a rate on its own: 0.5 h⁻¹ → 시간당 0.5 (the superscript was left after 시간); Vit. C → 비타민 C
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*(h|hr|min|s|d)⁻¹(?![A-Za-z])", lambda m: f"{ {'h': '시간', 'hr': '시간', 'min': '분', 's': '초', 'd': '일'}[m.group(2)]}당 {m.group(1)}", t)
    t = re.sub(r"(?<![A-Za-z])[Vv]it\.?\s*(?=[A-EK](?![A-Za-z]))", "비타민 ", t)
    # light intensity (PPFD): 200 μmol/m²/s → 제곱미터 초당 200 마이크로몰
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?(?:\s*[~∼〜–—]\s*\d[\d,]*(?:\.\d+)?)?)\s*[μµ]mol\s*(?:/\s*m²|[·∙⋅]?\s*m⁻²)\s*(?:/\s*s|[·∙⋅]?\s*s⁻¹)(?![A-Za-z])",
               r"제곱미터 초당 \1 마이크로몰", t)  # ·s⁻¹ is already /s here
    t = re.sub(r"Δ\s*(?=[\dA-Za-z가-힣])", "델타 ", t)  # ΔE 2.5, Δ 3 → 델타
    # Greek letters were left to the voice: β-카로틴 → 베타 카로틴, α-토코페롤, Ψ (μ stays a unit prefix)
    t = re.sub(r"([αβγδεκλσθωψΨΩ])(?:\s*-\s*(?=[A-Za-z가-힣\d]))?", lambda m: {"α": "알파", "β": "베타", "γ": "감마", "δ": "델타", "ε": "엡실론", "κ": "카파", "λ": "람다", "σ": "시그마", "θ": "세타", "ω": "오메가", "ψ": "프사이", "Ψ": "프사이", "Ω": "옴"}[m.group(1)] + (" " if "-" in m.group() else ""), t)
    t = re.sub(r"(\d(?:\.\d+)?)\s*N\s+(?=(?:(?:Na|K|H|Ca|Mg|Li|NH)[A-Za-z0-9₀-₉]*(?![A-Za-z])|염산|황산|질산|수산화))", r"\1 노말 ", t)  # 0.1N NaOH: normality (the formula may already be read by name)
    # a price per tonne, generations per year, about: 3만 원/톤, 1세대/년, ≒ 3배; a benefit-cost ratio
    t = re.sub(r"(\d[\d,.]*\s*(?:만|억|천)?\s*원)\s*/\s*(톤|평|두|마리|상자|포대|개|병|봉|회)(?![가-힣])", r"\2당 \1", t)
    t = re.sub(r"(\d+(?:\s*[~∼〜-]\s*\d+)?\s*(?:세대|작기|모작|기작))\s*/\s*년(?![가-힣])", r"연간 \1", t)
    t = re.sub(r"(?:약\s*)?[≒≈]\s*(?=\d)", "약 ", t)
    t = re.sub(r"(?<![A-Za-z])B\s*/\s*C\s*(율|비율|비)(?![가-힣])", "비용 편익 비율", t)
    # a ration per head and day, air changes, a bare second: 2.5 kg/두/일, 0.5회/분, 0.5 m/sec (each kept its slash)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*(kg|g|mg|L|mL)\s*/\s*(?:두|마리|수)\s*/\s*(?:일|day|d)(?![A-Za-z가-힣])",
               lambda m: f"하루 마리당 {m.group(1)} {dict(UNITS)[m.group(2)]}", t)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?\s*(?:[~∼〜-]\s*\d[\d,]*(?:\.\d+)?\s*)?회)\s*/\s*(분|시간|초|min|hr|h)(?![A-Za-z가-힣])", lambda m: f"{PER.get(m.group(2), m.group(2))}당 {m.group(1)}", t)
    t = re.sub(r"(?<=[A-Za-z])\s*/\s*sec(?![A-Za-z])", "/s", t)
    t = re.sub(r"(\d(?:\.\d+)?\s*k?g)\s+N\s*/\s*(10a|ha)(?![A-Za-z])", r"질소 \1/\2", t)  # 5.2 kg N/10a: nitrogen, not newtons
    t = re.sub(r"질소\s+질소", "질소", t)
    t = re.sub(r"(?<![\d/.,])1\s*/\s*([25],000)\s*a(?=\s*(?:포트|와그너|Wagner))", r"\1분의 1 아르", t)  # a Wagner pot: 1/5,000a
    t = re.sub(r"(?<=\d)\s*a(?=\s*(?:규모|면적|이상|이하|정도|밭|논|포장|기준))", "아르", t)  # 30a 규모
    t = re.sub(r"(?<![\d.-])(\d{1,2})\s*-\s*(\d{1,2})(?=\s*월(?!령))", r"\1에서 \2", t)  # 3-4월 파종
    t = re.sub(r"(\d+\s*(?:분|초|시간|일))\s*/\s*회", r"회당 \1", t)  # 30분/회 → 회당 30분  # 1.5 mg·kg⁻¹ is 1.5 mg/kg (a rate below)
    t = re.sub(r"(\d+)\s*L\s*:\s*(\d+)\s*D(?![A-Za-z])", r"명기 \1시간, 암기 \2시간", t)  # photoperiod 16L:8D, not litres
    t = re.sub(r"(\d)\s*(?:℃|°C|° C)", r"\1도", t)
    t = re.sub(r"°\s*(?:Brix|Bx)|(?<![A-Za-z])[Bb]rix(?![A-Za-z])", "브릭스", t)
    t = re.sub(r"(?<=\d)\s*Bx(?![A-Za-z])", " 브릭스", t)  # 15 Bx
    t = re.sub(r"(\d)\s*°(?![A-Za-z])", r"\1도", t)  # 12° (an angle, or a degree Brix written after the number)
    # an element or humidity written before its figure: Ca 120 mg → 칼슘 120 밀리그램, RH 85% → 상대습도 85%; after its
    # Korean name the symbol is only a gloss: 칼슘(Ca) 120 mg → 칼슘 120 밀리그램 (the voice said 칼슘, 씨에이)
    t = re.sub(r"(" + "|".join(_ELEMENT.values()) + r"|상대습도)\s*\((?:" + "|".join(_ELEMENT) + r"|RH)\)", r"\1", t)
    t = re.sub(r"(?<![A-Za-z가-힣₀-₉⁰-⁹(])(" + "|".join(_ELEMENT) + r")(?=\s+(?:\d|함량|농도|이온|성분|흡수))", lambda m: _ELEMENT[m.group(1)], t)
    t = re.sub(r"(?<![A-Za-z])RH(?=\s*\d)", "상대습도", t)
    t = re.sub(r"(\d[\d.,]*(?:\s*%?\s*[~∼〜–]\s*\d[\d.,]*)?)\s*%\s*RH\b", r"상대습도 \1%", t)  # 60 %RH → 상대습도 60퍼센트, 60~70% RH → 상대습도 60~70%
    t = re.sub(r"(℃|°C|(?<=\d)도)\s*/\s*(?=상대습도)", r"\1, ", t)  # 25 °C/60 %RH → 25도, 상대습도 60퍼센트
    t = re.sub(r"\(?\s*\b([wv])/\1(?:/\1)+\b\s*\)?", lambda m: " 중량비" if m.group(1) == "w" else " 부피비", t)  # 1:3:6 (w/w/w)
    t = re.sub(r"(?<![A-Za-z/])(w/v|v/v|w/w)(?![A-Za-z/]|\s*\.?\s*%)",  # (w/v) after a concentration
               lambda m: {"w/v": "중량 대 부피", "v/v": "부피 대 부피", "w/w": "중량 대 중량"}[m.group(1)], t)  # 당도: 12 °Brix, °Brix 12
    t = re.sub(r"(\d|°C|℃|%|(?<=\d)도)\s*±\s*(\d)", r"\1 플러스마이너스 \2", t)  # 6.5±0.2, 36.5 °C ± 0.5 °C
    t = re.sub(r"/\s*kg\s*(?:BW|bw|b\.w\.)\s*/", "/kg/", t)  # 1 g/kg BW/day: the same dose per body weight per day
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*(mg|g|μg|µg)\s*/\s*kg\s*(?:BW|bw|b\.w\.)(?![A-Za-z])",
               lambda m: f"체중 킬로그램당 {m.group(1)} {DOSE[m.group(2)]}", t)  # 10 mg/kg BW
    t = re.sub(r"dS\s*m\s*⁻¹", "dS/m", t)  # 9 dS m⁻¹
    # a dose per body weight per day: 30 mg/kg/day → 하루 체중 킬로그램당 30 밀리그램
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*(mg|g|μg|µg)\s*/\s*kg\s*/\s*(?:day|d|일)(?![A-Za-z가-힣])",
               lambda m: f"하루 체중 킬로그램당 {m.group(1)} {DOSE[m.group(2)]}", t)
    # 1:10 비율 → 1 대 10 비율, 1:2:3 → 1 대 2 대 3, 1:0.5의 중량비, 1:1 (w/w); a bare 10:30 stays a time
    t = re.sub(r"\d[\d,]*(?:\.\d+)?(?:\s*:\s*\d[\d,]*(?:\.\d+)?)+(?=\s*(?:비율|비|의 비율|의 중량비|의 부피비|의 몰비|중량비|부피비|몰비|로 혼합|으로 혼합|(?:으)?로 (?:섞|나누|나눈|배분|조합)|\s*(?:(?:으로|로)\s*)?(?:혼합|희석|배합)|\s*희석|\s*\(?(?:중량|부피) 대))",
               lambda m: re.sub(r"\s*:\s*", " 대 ", m.group()), t)
    # the ratio named before it: 당산비 25:1, 혼합비는 1:2 → 25 대 1
    t = re.sub(r"((?:당산|중량|부피|질량|용적|몰|혼합|배합|조성|구성|종횡|투입)비|비율)((?:은|는|이|가|을|를)?\s*\(?)(\d[\d,]*(?:\.\d+)?(?:\s*:\s*\d[\d,]*(?:\.\d+)?)+)(?![\d:])",
               lambda m: m[1] + m[2] + re.sub(r"\s*:\s*", " 대 ", m[3]), t)
    # a light/dark cycle: 16/8 h 광주기 → 16 대 8 시간 (the two add up to a day; 1/2 h stays a fraction)
    t = re.sub(r"(?<![\d/.])(\d{1,2})\s*/\s*(\d{1,2})\s*(?:h|hr|시간)(?![A-Za-z가-힣/])",
               lambda m: f"{m.group(1)} 대 {m.group(2)} 시간" if int(m.group(1)) + int(m.group(2)) == 24 else m.group(), t)
    t = re.sub(r"(\d+(?:\s*(?:회)?\s*[~∼〜-]\s*\d+)?)\s*회\s*/\s*(일|주|월|년)", lambda m: f'{dict(일="하루", 주="주", 월="월", 년="연")[m.group(2)]} '
               + re.sub(r"\s*(?:회)?\s*[~∼〜-]\s*", "에서 ", m.group(1)) + "회", t)  # 1회/일 → 하루 1회, 1~2회/일 → 하루 1에서 2회
    t = re.sub(r"(?<![\d/.])(\d)\s*/\s*(\d{1,2})(?=\s*(?:로|으로|수준|이하|이상|가량|정도|만큼|인치|배(?![가-힣])|지점|크기|길이|높이|깊이|두께|부분))", r"\2분의 \1", t)  # 1/3로 → 3분의 1로, 2/3 지점 → 3분의 2 지점
    t = re.sub(r"(?<![\d.])(\d+)\s*\^\s*(-?)(\d+)", lambda m: f"{m.group(1)}의 {'마이너스 ' if m.group(2) else ''}{m.group(3)}제곱", t)  # 10^6 → 10의 6제곱
    t = re.sub(r"(?<![A-Za-z])[Pp]\s*<\s*(0\.\d+)", r"P값 \1 미만", t)  # P<0.05 → P값 0.05 미만
    t = re.sub(r"(?<=약 )(\d)\s*/\s*(\d{1,2})(?![\d/.])", r"\2분의 \1", t)  # 약 1/3 → 약 3분의 1
    t = re.sub(r"[Ø⌀]\s*(?=\d)", "지름 ", t)  # Ø 30 mm → 지름 30 밀리미터
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?\s*(?:mm|cm|μm|µm|m))\s*[φΦ⌀Ø](?![A-Za-z])", r"지름 \1", t)  # 3 mm φ → 지름 3 밀리미터
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?\s*[A-Za-zμµ]+)\s*[×x]\s*(\d+)\s*회", r"\1씩 \2회", t)  # 10 mL × 3회 → 10 밀리리터씩 3회
    t = re.sub(r"(\d[\d,]*)\s*×(?!\s*[\dA-Za-z(])", r"\1배", t)  # 1,000× (a magnification) → 천 배
    t = re.sub(r"(?<![\w.)²³])(?<![\w.)²³]\s)×\s*(\d[\d,]*)(?![\d.,⁰¹²³⁴⁵⁶⁷⁸⁹⁻]*\s*[×x(\d^⁰¹²³⁴⁵⁶⁷⁸⁹])", r"\1배", t)  # ×100 배율 (a magnification before the figure) → 100배 배율
    # a price per unit: 1,200원/kg → 킬로그램당 1,200원 (the voice said 원 슬래시 kg)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?\s*(?:만|억)?\s*원)\s*/\s*(" + "|".join(sorted(PER, key=len, reverse=True)) + r")(?![A-Za-z²³])",
               lambda m: f"{PER[m.group(2)]}당 {m.group(1)}", t)
    # an arrow before the same word says it twice: 3배↑ 증가 → 3배 증가 (not 3배 증가 증가)
    t = re.sub(r"(?<=[\d%배])\s*[↑↓](?=\s*(?:증가|감소|상승|하락|향상|저하|개선|감축|줄|늘|높|낮))", "", t)
    t = re.sub(r"(?<=[\d%배])\s*↑", " 증가", t)  # 2.5배↑ → 2.5배 증가 (an arrow after a figure)
    t = re.sub(r"(?<=[\d%배])\s*↓", " 감소", t)
    # 50배 was voiced with the native numeral (쉰 배); a multiple of ten or more is said in Sino-Korean: 오십 배 (두 배 stays)
    t = re.sub(r"(?<![\d.,])(\d{2,}|\d{1,3}(?:,\d{3})+)\s*배(?!양|지|율|수|추|아|합|출|열|치|관|송|터|선|분|포|경)",
               lambda m: sino(int(m.group(1).replace(",", ""))) + " 배", t)  # not 10배양 / 배지 / 배율 …
    t = re.sub(r"(\d)\s*‰", r"\1퍼밀", t)  # 35‰ (salinity)
    t = re.sub(r"(?<![A-Za-z])([Ll]og)\s*₁₀", r"\1", t)  # log₁₀: the common logarithm, said as 로그
    # 3 log CFU/g → 그램당 3 로그 CFU (a log reduction of a count)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*log\s*(CFU|cfu|PFU|pfu)\s*/\s*(g|mL|ml)(?![A-Za-z])", lambda m: f"{PER[m.group(3)]}당 {m.group(1)} 로그 {m.group(2)}", t)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*log(?![A-Za-z])", r"\1 로그", t)
    t = re.sub(r"(?<![A-Za-z])[Ll]og\s*(?=\d)", "로그 ", t)  # Log 3 감소
    t = re.sub(r"(\d(?:\.\d+)?\s*배)\s*[~∼〜]\s*(?=\d)", r"\1에서 ", t)  # 1.5배~2배
    t = re.sub(r"(명|명기)\s*/\s*(?=\d)", r"\1, ", t)  # 12 h 명/12 h 암: a light/dark cycle
    t = re.sub(r"(\d)\s*%\s*p(?![A-Za-z])", r"\1퍼센트포인트", t)  # 5%p: percentage points
    t = re.sub(r"(\d)\s*(?:wt|w/w)\s*\.?\s*%", r"\1중량퍼센트", t)  # 0.1 wt%
    t = re.sub(r"(\d)\s*w/v\s*\.?\s*%", r"\1 중량 대 부피 퍼센트", t)  # 0.1 w/v%
    t = re.sub(r"(\d)\s*(?:vol|v/v)\s*\.?\s*%", r"\1부피퍼센트", t)
    # Unit labels without a number, e.g. a column heading "농도 (w/w %)".
    t = re.sub(r"(?<![A-Za-z/])(w/w|w/v|v/v)\s*\.?\s*%",
               lambda m: {"w/w": "중량퍼센트", "w/v": "중량 대 부피 퍼센트", "v/v": "부피퍼센트"}[m[1]], t)
    t = re.sub(r"(\d)\s*%", r"\1퍼센트", t)
    t = re.sub(r"(중량|부피|용량|질량|몰)\s*%", r"\1퍼센트", t)  # 55~80 중량%, as claims write it: the bare sign went to the voice
    t = re.sub(r"(\d)\s*[×x]\s*g(?![A-Za-z])", r"\1 지", t)  # 1,500×g: a centrifugal force, not a product
    t = re.sub(r"(\d)\s*(rpm|지)\s*/\s*(\d[\d,]*\s*(?:초|분|시간))",  # 12,000 rpm/10분 → 12,000 알피엠으로 10분
               lambda m: f"{m.group(1)} {m.group(2)}{'로' if m.group(2) == '지' else '으로'} {m.group(3)}", t)
    t = re.sub(r"(\d)\s*×\s*(\d)", r"\1 곱하기 \2", t)
    t = re.sub(r"(\d)\s*[xX]\s*(?=10⁻?[{_SUP}])".replace("{_SUP}", _SUP), r"\1 곱하기 ", t)  # 1x10⁸ written with a letter x
    t = re.sub(rf"(\d)(⁻?)([{_SUP}]+)(?:{_PART})?", lambda m: _say(  # 10⁸ → 10의 8제곱, 10⁻³ → 10의 마이너스 3제곱
        f'{m.group(1)}의 {"마이너스 " if m.group(2) else ""}{"".join(map(_plain, m.group(3)))}제곱', m.group(4)), t)
    t = re.sub(r"제곱(?=[A-Za-zμµ0-9])", "제곱 ", t)  # 10⁸CFU → 10의 8제곱 CFU
    for u, k in UNITS:  # a unit right after a number (or its exponent: 10⁻³ M → …3제곱 몰), not inside a word
        t = re.sub(rf"(\d|제곱)\s*{re.escape(u)}(?![A-Za-z])", rf"\1 {k}", t)
    for u, k in AREA:  # an area or volume with no number before it: kg/m², 주/㎡
        t = re.sub(rf"(?<![A-Za-zμµ]){re.escape(u)}(?![A-Za-z])", k, t)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?) (뉴턴|밀리암페어|암페어) 퍼 (제곱(?:센티|밀리)?미터)", r"\3당 \1 \2", t)  # 3 N/cm² → 제곱센티미터당 3 뉴턴 (as kgf/cm²)
    # particles written for the symbol now follow a spoken word: 3 mL을 → 3 밀리리터를
    spoken = "|".join(sorted({k for _, k in UNITS} | {"도", "퍼센트", "중량퍼센트", "부피퍼센트", "퍼센트포인트"}, key=len, reverse=True))
    t = re.sub(rf"((?:\d|제곱)\s*(?:{spoken})){_PART}", lambda m: josa(m.group(1), _PAIRS[m.group(2)]), t)
    # any other square or cube after a letter: R² → R 제곱, m/s² → m/s 제곱 (an ion charge such as Ca²⁺ stays as written)
    t = re.sub(rf"([A-Za-z])([²³])(?![{_SUP}⁺⁻])(?:{_PART})?", lambda m: _say(f"{m.group(1)} {_POWER[_plain(m.group(2))]}", m.group(3)), t)
    t = re.sub(r"제곱(?=[A-Za-z0-9])", "제곱 ", t)
    t = re.sub(r"(\d)\s*/\s*(분|시간|일|초)", r"\1 \2당", t)
    t = re.sub(rf"(\d(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)(?=\s*(?:{spoken}))", r"\1에서 \2", t)  # 60-80도 → 60에서 80도
    t = re.sub(r"(\d(?:\.\d+)?)\s*[~∼〜–—]\s*(-?\d)", r"\1에서 \2", t)  # ranges: 50~90분 → 50에서 90분 (before a rate)
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?\s*시간)\s*/\s*(?:day|d|일)(?![A-Za-z가-힣])", r"하루 \1", t)  # 2 h/day, 12시간/일 → 하루 2 시간
    # a per-amount with a number below the line: 300 밀리그램/100 그램 → 100 그램당 300 밀리그램
    t = re.sub(r"(\d[\d,]*(?:\.\d+)?\s*도)\s*/\s*(\d[\d,]*\s*(?:분|초|시간|일))", r"\1에서 \2", t)  # 65℃/30분: a heat treatment
    t = re.sub(rf"(\d[\d,]*(?:\.\d+)?\s*(?:{spoken}))\s*/\s*(\d[\d,]*\s*(?:그램|킬로그램|밀리그램|리터|밀리리터|마이크로리터))(?![가-힣])",
               r"\2당 \1", t)  # per an amount of mass or volume only
    # a power of ten with its unit per volume: 5.0 곱하기 10의 마이너스 3제곱 몰/L → 리터당 …
    t = re.sub(r"이온\s+이온", "이온", t)  # Fe²⁺ 이온 → 철 이온, not 철 이온 이온
    t = re.sub(rf"((?:\d[\d,]*(?:\.\d+)?\s*곱하기\s*)?\d[\d,]*(?:\.\d+)?의 (?:마이너스 )?\d+제곱\s*(?:{spoken}))\s*/\s*(L|mL|ml|g|kg)(?![A-Za-z])",
               lambda m: f"{PER[m.group(2)]}당 {m.group(1)}", t)
    # a count per gram or millilitre: 10⁸ CFU/g → 그램당 10의 8제곱 CFU (a range too: 10⁴~10⁶ CFU/g → 그램당 10의 4제곱에서 10의 6제곱 CFU)
    t = re.sub(r"((?:(?:\d[\d,]*(?:\.\d+)?\s*곱하기\s*)?(?:\d[\d,]*(?:\.\d+)?의 (?:마이너스 )?\d+제곱|\d[\d,]*(?:\.\d+)?)\s*(?:에서|[~∼〜])\s*)?(?:\d[\d,]*(?:\.\d+)?\s*곱하기\s*)?(?:\d[\d,]*(?:\.\d+)?의 (?:마이너스 )?\d+제곱|\d[\d,]*(?:\.\d+)?)\s*"
               r"(?:CFU|cfu|PFU|pfu|cells?|개))\s*/\s*(g|mL|ml|L|well|plate)(?![A-Za-z])",
               lambda m: f"{PER.get(m.group(2), dict(well='웰', plate='플레이트').get(m.group(2)))}당 {m.group(1)}", t)
    t = re.sub(r"((?:(?:\d[\d,]*(?:\.\d+)?\s*곱하기\s*)?(?:\d[\d,]*(?:\.\d+)?의 (?:마이너스 )?\d+제곱|\d[\d,]*(?:\.\d+)?)\s*(?:에서|[~∼〜])\s*)?(?:\d[\d,]*(?:\.\d+)?\s*곱하기\s*)?(?:\d[\d,]*(?:\.\d+)?의 (?:마이너스 )?\d+제곱|\d[\d,]*(?:\.\d+)?)\s*"
               r"(?:CFU|cfu|cells?|개))\s*/\s*(제곱센티미터|제곱미터|제곱밀리미터)", r"\2당 \1", t)  # 2 × 10⁵ cells/cm²
    t = re.sub(r"(?<=[\d제곱 ])cells?(?![A-Za-z])", "세포", t)  # 2.5×10⁸ cells/mL → 밀리리터당 … 8제곱 세포
    # a conductivity: 1×10⁻⁴ S/cm → 센티미터당 1 곱하기 10의 마이너스 4제곱 지멘스
    t = re.sub(r"((?:\d[\d,]*(?:\.\d+)?\s*곱하기\s*)?(?:\d[\d,]*(?:\.\d+)?의 (?:마이너스 )?\d+제곱|\d[\d,]*(?:\.\d+)?))\s*S\s*/\s*(cm|m)(?![A-Za-z])",
               lambda m: f"{PER.get(m.group(2), '미터')}당 {m.group(1)} 지멘스", t)
    # a rate after a spoken unit: 3,250 킬로그램/10a → 10아르당 3,250 킬로그램, 2 밀리그램/L → 리터당 2 밀리그램
    t = re.sub(rf"(\d[\d,]*(?:\.\d+)?(?:에서 \d[\d,]*(?:\.\d+)?)?\s*(?:{spoken}))\s*/\s*(10a|ha|ea|a|mL|dL|L|kg|g|t|min|hr|h|s|cm|주|개체|개|마리|포기|그루|송이|상자|박스|봉지|포트|웰|well|회|평|분|초|시간|일|day|head|mol|{AREAS})(?:{_PART})?(?![A-Za-z])(?!(?<=[가-힣])(?!입니다|이며|이고|이다|이어|이었|였|인 |일 때|이하|이상|미만)[가-힣])",
               lambda m: _say(("하루 " if m.group(2) in ("일", "day") else f"{PER.get(m.group(2), m.group(2))}당 ") + m.group(1), m.group(3)), t)
    # over a numbered area, the way a planting density is written: 100주/3.3㎡ → 3.3 제곱미터당 100주, 25 킬로그램/3.3㎡
    t = re.sub(rf"(\d[\d,]*(?:\.\d+)?(?:에서 \d[\d,]*(?:\.\d+)?)?\s*(?:만\s*)?(?:{spoken}|{COUNTS}|주|원))\s*/\s*(\d[\d,]*(?:\.\d+)?\s*(?:{AREAS}))(?![가-힣])",
               r"\2당 \1", t)
    t = re.sub(r"(?<![\w-])([2-5])[- ]?way(?![A-Za-z])", r"\1웨이", t)  # 3-way 밸브
    # a count per area, time or container: 5마리/㎡ → 제곱미터당 5마리, 100주/10a → 10아르당 100주, 2,500톤/년 → 연간 2,500톤 (the slash
    # was a pause: 5마리, 제곱미터). 주 is a plant only over an area: 2주/월 is weeks
    t = re.sub(rf"(\d[\d,]*(?:\.\d+)?(?:에서 \d[\d,]*(?:\.\d+)?)?\s*(?:만\s*)?(?:(?:{COUNTS})\s*/\s*({AREAS}|10a|ha|a|kg|L|min|h|분|초|시간|일|월|년|주|그루|포기|상자|박스|포트|봉지|트레이|\d+ (?:그램|밀리리터|킬로그램))|"
               rf"주\s*/\s*({AREAS}|10a|ha|a)))(?:{_PART})?(?![A-Za-z])(?!(?<=[가-힣])(?!입니다|이며|이고|이다|이어|이었|였|인 |일 때|이하|이상|미만)[가-힣])",
               lambda m: ({"일": "하루 ", "월": "한 달에 ", "년": "연간 "}.get(m.group(2)) or f"{PER.get(m.group(2) or m.group(3), m.group(2) or m.group(3))}당 ")
               + _say(m.group(1).split("/")[0].rstrip(), m.group(4)), t)
    # 2.5 g/L을 → 리터당 2.5 그램을, 2 L/분 → 분당 2 리터, 3 kg/일 → 하루 3 킬로그램
    t = re.sub(r"([가-힣]+당 \d[\d,]*(?:\.\d+)?(?:에서 \d[\d,]*(?:\.\d+)?)?\s*[가-힣]+)\s*/\s*(day|d|일|year|yr|년|h|hr|min|kg|g|L|mL)(?![A-Za-z])(?!(?<=[가-힣])(?!입니다|이며|이고|이다|이어|이었|였|인 |일 때|이하|이상|미만)[가-힣])",
               lambda m: {"day": "하루 ", "d": "하루 ", "일": "하루 ", "h": "시간당 ", "hr": "시간당 ", "min": "분당 ", "kg": "킬로그램당 ",
                          "g": "그램당 ", "L": "리터당 ", "mL": "밀리리터당 "}.get(m.group(2), "연간 ")
               + m.group(1), t)  # 0.3 g/L/day, 10 kg/ha/년, 10 g/L/h
    t = re.sub(r"(\d(?:\.\d+)?)\s+-\s*(\d)", r"\1에서 \2", t)
    t = re.sub(r"(pH\s*\d+(?:\.\d+)?)\s*-\s*(?=\d)", r"\1에서 ", t)  # pH 6.5-7.0 (bare hyphens elsewhere stay: numbers, dates)
    # a pack, not a product: 500 mL × 20병 → 500 밀리리터 20병
    t = re.sub(rf"(\d\s*(?:{spoken}))\s*[×xX]\s*(?=\d+\s*(?:병|봉|포|팩|캔|통|박스|상자|개입|개들이|매)(?![가-힣]))", r"\1 ", t)
    t = re.sub(rf"(\d\s*(?:{spoken}))\s*[×xX]\s*(?=\d)", r"\1 곱하기 ", t)
    t = re.sub(rf"(\d\s*(?:{spoken}))\s*[~∼〜]\s*(?=\d)", r"\1에서 ", t)  # 300 nm~400 nm: a range with the unit on both ends  # 10 mm × 20 mm: the sizes of a part
    # an inequality before a figure is read after it: <5% → 5퍼센트 미만, ≤ 40℃ → 40도 이하, <5 mg/L → 리터당 5 밀리그램 미만
    t = re.sub(r"(?<=[A-Za-z가-힣])([≤≥＜＞])(?=\s*\d)", r" \1", t)  # pH≥7 → pH 7 이상 (glued to the name)
    t = re.sub(rf"(?<![\w<>])([<>≤≥＜＞])\s*((?:\S+당 )?\d[\d,]*(?:\.\d+)?(?:의 (?:마이너스 )?\d+제곱)?(?:\s*(?:{spoken}|[A-Za-z]+))?)",
               lambda m: f'{m.group(2)} {dict(zip("<>≤≥＜＞", ["미만", "초과", "이하", "이상", "미만", "초과"]))[m.group(1)]}', t)
    t = re.sub(r"(?:(?<=\s)|^)-(\S+당 )(?=\d)", r"\1마이너스 ", t)  # -1.5℃/h → 시간당 마이너스 1.5도 (the sign stayed before 시간당)
    t = re.sub(r"(?<![가-힣\d])((?:10)?[가-힣]+당) \1 (?=\d)", r"\1 ", t)  # 시간당 200 kg/h, 10a당 500 kg/10a: per hour is said once
    t = re.sub(r"(?<![\d.])-(\d+(?:\.\d+)?)도", r"영하 \1도", t)  # -40도 → 영하 40도
    t = re.sub(r"(?<![\d.])-(\d+(?:\.\d+)?)에서 (?=영하)", r"영하 \1에서 ", t)
    t = re.sub(r"(?:(?<=\s)|^)-(?=\d)", "마이너스 ", t)  # 수분퍼텐셜 -1.5 메가파스칼 (the sign was dropped)
    t = re.sub(r"\s*±\s*", " 플러스마이너스 ", t)  # SD ± 0.3 (25±2 is read the same way above)
    t = re.sub(r"(\S+)\s*=\s*(?=\d|[가-힣]+당 \d)", lambda m: josa(m.group(1), "은는") + " ", t)  # 1 바 = 100 킬로파스칼 → 1 바는 100 …
    t = re.sub(r"\s*[·•ㆍ]\s*", ", ", t)  # 가열·가압 → 가열, 가압 (the voice breathes at the comma)
    t = re.sub(r"(\S+)\s+\+\s+", lambda m: josa(m.group(1), "과와") + " ", t)  # 팽화미 + 맥아 → 팽화미와 맥아
    t = re.sub(rf"(\d(?:[\d,]*\d)?(?:\.\d+)?\s*(?:{spoken})?)\s*[→⇒]\s*(?=\d)", r"\1에서 ", t)  # 23.6→14.6으로 → 23.6에서 14.6으로
    t = re.sub(r"\s*[→⇒]\s*", ", 그다음 ", t)
    t = re.sub(r"[\"“”‘’'「」『』《》〈〉\[\]{}]", "", t)
    # an aside with a particle written after it would leave ', 딸기,은': say the word with its own particle (설향(딸기)은 → 설향은)
    # company forms are read out: (주)에이비씨 → 주식회사 에이비씨, 한국(주) → 한국 주식회사
    for short, full in (("주", "주식회사"), ("재", "재단법인"), ("사", "사단법인"), ("유", "유한회사")):
        t = re.sub(rf"(?<=\S)\s*(?:\(\s*{short}\s*\){'|㈜' if short == '주' else ''})", " " + full, t)
        t = re.sub(rf"(?:\(\s*{short}\s*\){'|㈜' if short == '주' else ''})\s*", full + " ", t)
    # a range of bracketed labels is a range, not two asides: (A)~(C) → A에서 C (read as "A,~, C" before)
    t = re.sub(r"\(([^()\s]{1,4})\)\s*[~∼〜]\s*\(([^()\s]{1,4})\)", r"\1에서 \2", t)
    # a ratio written with a slash between words: 나트륨 이온/칼륨 이온 비율 → 나트륨 이온 대 칼륨 이온 비율
    t = re.sub(r"(?<=[가-힣])\s*/\s*(?=[가-힣][^/]{0,12}?\s*(?:비율|비(?![가-힣])))", " 대 ", t)
    t = re.sub(r"및\s*/\s*또는", "및 또는", t)
    t = re.sub(r"(?<=[가-힣])\s*/\s*(?=[가-힣])", ", ", t)  # 흡착/탈착: two words, a breath between them
    # the English of a word just said in Korean is not said again: 훼이 파우더(Whey powder)를 → 훼이 파우더를 (an abbreviation stays)
    t = re.sub(r"(?<=[가-힣A-Z])\s*\(\s*(?=[^()]*[a-z]{3})[A-Za-z][A-Za-z .,'–-]*\)", "", t)
    t = re.sub(r"(?<![\d./])(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)(?=\s*(?:흡광도\s*)?(?:비율|비(?![가-힣])))", r"\1 대 \2", t)  # A260/280 비율 → 260 대 280 비율
    # an aside first on the line with a particle after it: (KIST)가 → KIST가
    t = re.sub(rf"(?:^|(?<=\s))\(([^()]*)\){_PART}", lambda m: _say(m.group(1), m.group(2)), t)
    t = re.sub(rf"(\S+?)\s*\(([^()]*)\){_PART}", lambda m: _say(m.group(1), m.group(3)), t)
    # a particle that does not change with the word (에, 의, 에서 …) keeps it and the aside follows: 세포(45%)에 → 세포에, 45%,
    t = re.sub(r"(\S+?)\s*\(([^()]*)\)(에서|에게|에|의|도|만|까지|부터|보다|간|동안)(?![가-힣])", r"\1\3, \2,", t)
    t = re.sub(r"\s*\(([^)]*)\)", r", \1,", t)  # asides in brackets become a short pause on each side
    # a connective that opens a sentence gets its own short pause, the way a narrator breathes after it: 그 결과 수확량이 →
    # 그 결과, 수확량이. Without the comma the voice runs it into the clause in one flat breath
    t = re.sub(r"(^|[.?!]\s+)(그 결과|또한|특히|이를 통해|이를 바탕으로|따라서|즉|이처럼|게다가|무엇보다|덕분에|나아가)\s+(?=[^\s,])", r"\1\2, ", t)
    t = re.sub(r"(?<![\w.])(kg|g|t|mL|L|ha|a|m|cm)\s?당(?![가-힣])", lambda m: dict(UNITS, t="톤", a="아르", m="미터").get(m[1], m[1]) + "당", t)  # kg당 15 mg, no figure before
    # 5.5~6.5에서 배양 read "5.5에서 6.5에서 배양": the second 에서 is the place, so the range is closed first
    t = re.sub(rf"(\d(?:\.\d+)?에서 (?:영하 )?\d+(?:\.\d+)?(?:\s?(?:{spoken}))?)에서(?=\s)", r"\1 사이에서", t)
    # a range between words left over (the numeric ones are read above): 제1항~제5항 → 제1항에서 제5항, A~C 처리구 → A에서 C 처리구.
    # Left as '~' a voice says nothing or "물결"
    t = re.sub(r"(?<=[\w)])\s*[~∼〜]\s*(?=[\w(])", "에서 ", t)
    t = re.sub(r",\s*([,.?!])", r"\1", t)
    t = re.sub(r"\s+([,.?!])", r"\1", t)
    # a full stop put after an end mark goes: '흡입한다..' → '흡입한다.', '어렵다?.' → '어렵다?'; an ellipsis ('...') is a pause and stays
    t = re.sub(r"(?<!\.)\.\.(?=\s|$)", ".", t)
    t = re.sub(r"([?!…])\.(?=\s|$)", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t).strip().lstrip(",").strip().rstrip(",").rstrip()  # an aside at the very end leaves no ',' before the stop
    return t if not t or t[-1] in ENDS else t + "."


def _say(word, particle):
    return josa(word, _PAIRS[particle]) if particle else word


def has_words(text):
    """False for a line with nothing to voice ('.', '…', ''): sent to TTS it fails the video or burns a '.' caption."""
    return bool(re.search(r"[^\W_]", text or ""))


_DIGIT_CODA = {"0": True, "1": True, "2": False, "3": True, "4": False, "5": False, "6": True, "7": True, "8": True, "9": False}
_RIEUL = {"1", "7", "8"}


def josa(word, pair):
    """Korean particle after `word` as it is read aloud: pair is "은는", "이가", "을를", "과와" or "으로로"."""
    w = re.sub(r"[\s.,)\]]+$", "", word)
    ch = _plain(w[-1:])[-1:]  # ², ₂, ①, ８ count as the digit they stand for (looked up as they are, they raised KeyError)
    if re.search(r"(?:(?:[kcmdnμµ]?m|[㎚㎛])[²³]|[㎟-㎦])$", w):  # m², cm³, ㎡ are read …미터
        has, rieul = False, False
    elif re.search(rf"(?:\d⁻?[{_SUP}]+|[A-Za-z][²³])$", w):  # 10⁸ is read 10의 8제곱, R² R 제곱
        has, rieul = True, False
    elif "가" <= ch <= "힣":
        coda = (ord(ch) - 0xAC00) % 28
        has, rieul = coda != 0, coda == 8
    elif ch.isdigit():
        has, rieul = _DIGIT_CODA.get(ch, False), ch in _RIEUL
    elif ch.isalpha() and (ch.isupper() or re.search(r"(?:^|[^A-Za-z])[a-z]$", w)):  # an acronym, or one letter (r = 0.9), is read
        has, rieul = ch.upper() in "LMNR", ch.upper() in "LR"  # letter by letter: 엘, 엠, 엔, 알 end in a consonant (PCR로, DNA를)
    elif ch.isalpha():  # a word read in English: sensor가, polymer를, film을
        has, rieul = ch in "lmn" or w.endswith("ng"), ch == "l"
    else:
        has, rieul = False, False
    if pair == "으로로":
        return word + ("로" if not has or rieul else "으로")
    return word + (pair[0] if has else pair[1:])


# template S: the signature scenes are voiced one by one (scene key → line), the frame scenes keep the section lines
SIG_SCENES = ("route", "journey", "parts", "run", "path", "problem", "primers", "probe", "result", "tubes", "gel", "mix", "effect", "tree", "traits",
              "anatomy")
SIG_FRAME = {"teaser": "hook", "proof": "proof", "features": "features", "apps": "apps", "outro": "outro"}


def scene_key(fname):
    return re.sub(r"^[a-z]+\d*-", "", os.path.basename(fname)[:-5])


_COUNTED = re.compile(r".*(량|수|시간|기간|일수|비용|면적|무게|중량)$")  # things that grow or shrink; others rise or fall


def _way(what, before, after, words):
    """The word of `words` (more, less, higher, lower) for a move from before to after; '' when either is not a number."""
    try:
        up = float(str(after).replace(",", "")) > float(str(before).replace(",", ""))
    except ValueError:
        return ""
    return words[(0 if _COUNTED.fullmatch(_clean(what)) else 2) + (not up)]


def changed(what, before, after, unit="", group=""):
    """경도는 대조군 30%에서 18%로 낮아졌습니다. The unit on both figures, and no change claimed where there is none."""
    if str(before) == str(after):
        return f'{josa(what, "은는")} {group}{before}{unit}, 그대로입니다.'
    return f'{josa(what, "은는")} {group}{before}{unit}에서 {josa(str(after) + unit, "으로로")} {_way(what, before, after, ("늘었습니다", "줄었습니다", "높아졌습니다", "낮아졌습니다")) or "달라졌습니다"}.'


def _at_beats(told, beats, st, start, end, need=None):
    """[(from, to, text)] for told = [(beat number, text)]: each with its beat, up to 0.9 s off where a neighbour needs the time
    to be read (need: the seconds a text takes when it is spoken). None when that is not enough."""
    need = [need(t) if need else max(1.0, _letters(t) / READ_CPS) + 0.06 for _, t in told]
    beat = [max(start, st + beats[i] + 0.1) for i, _ in told]
    at = beat[:]
    for k in range(1, len(at)):  # a long part runs a moment into the next step
        at[k] = max(at[k], at[k - 1] + need[k - 1])
    for k in reversed(range(len(at))):  # a short last step gives its caption a moment of the step before
        at[k] = min(at[k], (at[k + 1] if k + 1 < len(at) else end) - need[k])
    if at[0] < start or any(abs(x - y) > 0.9 for x, y in zip(at, beat)):
        return None
    # a caption leaves with its item (0.2 s before the next one's), later only when it needs the time
    stop = [min(x - 0.05, max(x - 0.2, a + n)) for a, x, n in zip(at, at[1:], need)] + [end]
    return [(round(a, 2), round(b, 2), t if t[-1:] in ENDS or t.endswith(",") else t + ".")
            for a, b, (_, t) in zip(at, stop, told)]


def _same_value(s):
    """Decimals without their closing zeros: 5.30 → 5.3, 4.0 → 4."""
    return re.sub(r"(?<![\d.,])(\d+)\.(\d*?)0+(?![\d.])", lambda m: m[1] + ("." + m[2] if m[2] else ""), s)


def told_items(source, items):
    """{item number: [the sentences of the proof line about it]}, or None when the line does not tell the items in order. A
    sentence that names no item belongs to the one before it (the first, at the start of the line)."""
    def bare(s):  # 5.30 on the screen is 5.3 in the line
        return _same_value(re.sub(r"\s", "", _clean(str(s))))

    def about(sentence):  # the items a sentence (or a clause of it) names, by value, by label, by the label's first word
        t = bare(sentence)
        by_value = [i for i, it in enumerate(items) if (v := bare(it.get("big", ""))) and
                    re.search(r"(?<![\d.])" + re.escape(v) + r"(?!\d|\.\d)", t)]
        by_label = [i for i, it in enumerate(items) if (v := bare(it.get("l", ""))) and v in t]
        return by_value or by_label or [i for i, it in enumerate(items)
                                        if len(v := (_clean(str(it.get("l") or "")).split() or [""])[0]) > 1 and v in t]
    told, at = {}, 0
    # 'A는 14.6으로 낮고, B는 개선되며, C는 그대로입니다.' tells three results in one sentence: its clauses are told one by one
    for s in (x for w in written_sentences(source) for x in (re.split(r"(?<=,)\s+", w) if len(about(w)) > 1 else [w])):
        hit = about(s)
        if len(hit) > 1 and at in hit:
            hit = [at]  # two results with the same value: the one on screen
        elif len(hit) > 1 and hit[0] == at + 1 and hit == list(range(hit[0], hit[-1] + 1)):
            hit = hit[:1]  # '식감과 맛도 가장 좋았습니다' tells the next results together: from the first of them on
        if len(hit) > 1 or hit and hit[0] < at:
            return None
        at = hit[0] if hit else at
        told.setdefault(at, []).append(s)
    return told


def first_item_hold(line, items):
    """Seconds the first result should stay for the sentences about it, when the last of them says its figure, else 0: '수직
    벽에서는 30%만 모였습니다. 경사각 40°에서는 95%가 모입니다.' said 95% over the next result's 88%. 0 too when what the line says
    of the later results needs more than the 2.6 s each of them keeps."""
    told = told_items(line, items) if has_words(line) and len(items) > 1 else None
    if not told or 0 not in told:
        return 0
    if any(_letters(speak(" ".join(ss))) / 5.5 > 2.6 for i, ss in told.items() if i):
        return 0
    big = re.escape(_same_value(re.sub(r"\s", "", _clean(str(items[0].get("big") or "")))))  # its figure comes in the last sentence, not a line about all of them
    said = re.search(r"\d", big) and re.search(r"(?<![\d.])" + big + r"(?!\d|\.\d)", _same_value(re.sub(r"\s", "", _clean(told[0][-1]))))
    return _letters(speak(" ".join(told[0]))) / 5.5 + 0.6 if said else 0


def on_beats(out, fname, st, start, end, source, c, need=None):
    """[(from, to, text)] that keeps each sentence about a result on screen with that result: the proof scene shows its
    items one after another (beat_mark in its HTML), while a line spread by its length says the next figure too early or
    too late. None when the scene has one item, the sentences do not tell the items in order, or one would be too fast to
    read; the caller then spreads the whole line."""
    m = re.search(r"<!-- proof-beats: ([\d. ]+) -->", open(os.path.join(out, fname), encoding="utf-8").read())
    beats = [float(x) for x in m.group(1).split()] if m else []
    items = (c.get("proof") or {}).get("items") or []
    if len(beats) < 2 or len(items) < len(beats):
        return None

    told = told_items(source, items[:len(beats)])
    if not told or len(told) < 2:
        return None
    return _at_beats([(i, " ".join(ss).strip()) for i, ss in told.items()], beats, st, start, end, need)


def told_in_time(out, fname, st, start, end, source, c):
    """The proof line to say instead of source when a short vertical scene moves on before source names the first result's
    figure ('농도를 높일수록 줄었습니다. 최대 84.3%까지 억제했습니다.' said 84.3% over the next result's 43.1%): the sentence with
    the figure, then the second result's own line, each with its result. None when source is in time or that does not fit."""
    if section_of(fname) != "proof":
        return None
    m = re.search(r"<!-- proof-beats: ([\d. ]+) -->", open(os.path.join(out, fname), encoding="utf-8").read())
    beats = [float(x) for x in m.group(1).split()] if m else []
    items = ((c.get("proof") or {}).get("items") or [])[:len(beats)]
    ss = written_sentences(source)
    if len(items) < 2 or len(ss) < 2 or not first_item_hold(source, items) or list(told_items(source, items)) != [0] or not has_words(_clean(items[1].get("l"))):
        return None
    if _letters(speak(source)) / 5.5 <= st + beats[1] + 0.3 - start:
        return None
    big = _clean(str(items[0]["big"]))
    big = big if big in ss[-1] else _same_value(big)
    said = _letters(speak(" ".join(ss[:-1]) + " " + ss[-1][:ss[-1].find(big) + len(big)])) / 5.5
    line = f"{ss[-1]} {_value_line(items[1])}"
    late = said > st + beats[1] + 0.3 - start
    return line if late and on_beats(out, fname, st, start, end, line, c, lambda t: _letters(speak(t)) / 5.5 + 0.2) else None


def on_steps(out, fname, st, start, end, source, c, need=None):
    """on_beats for a process scene (step_mark in its HTML): each part of the line comes with the first step it
    names (whole sentences when it is voiced). None when the scene has no process-beats mark or the parts do not name the
    steps in order."""
    m = re.search(r"<!-- process-beats: ([\d. ]+) -->", open(os.path.join(out, fname), encoding="utf-8").read())
    beats = [float(x) for x in m.group(1).split()] if m else []
    told_by = c["signature"].get("stages") if scene_key(fname) == "journey" else (c.get("process") or {}).get("steps")
    steps = (told_by or [])[:len(beats)]
    parts = written_sentences(source) if need else clauses(source)
    if len(beats) < 2 or len(parts) < 2:
        return None

    def first(text):
        t = re.sub(r"\s", "", text)
        for i, s in enumerate(steps):
            name = _clean(str(s.get("n") or ""))
            if name and (re.sub(r"\s", "", name) in t or any(w in t if len(w) > 1 else re.search(rf"(?<![가-힣]){re.escape(w)}[을를은는이가과와도]", text)
                                                                       for w in re.split(r"[\s·,/]+", name) if w)):
                return i
        return None
    at = [first(p) for p in parts]
    if at[0] is None or any(b is not None and b <= a for a, b in zip([x for x in at if x is not None], [x for x in at if x is not None][1:])):
        return None
    told = []
    for i, p in zip(at, parts):
        if i is None:
            told[-1][1] += " " + p
        else:
            told.append([i, p])
    if len(told) < 2:
        return None
    return _at_beats(told, beats, st, start, end, need)


def clauses(line, short=8):
    """The parts a line is told in: its sentences, cut at their commas; a clause under `short` letters goes with the next one."""
    parts = []
    for x in (p for w in written_sentences(line) for p in re.split(r"(?<=,)\s+", w)):
        if parts and _letters(parts[-1]) < short and parts[-1].endswith(","):
            parts[-1] += " " + x
        else:
            parts.append(x)
    return parts


def tile_story(c, tiles, length):
    """How a scene that shows one feature tile at a time (C) tells them: (order, starts, told). The tiles the line names come
    first, in the order it names them, each as long as its part of the line takes to read; the others share the time left.
    starts: when each shown tile begins, from 0. told: [(first shown tile, one past the last, text)]. None when the line names
    fewer than two tiles or the others would flash by."""
    from captions import named
    line = features_line(c)
    names = [[str(t.get(k) or "") for k in ("l", "v")] for t in tiles]
    order, told, lead = [], [], ""
    for p in clauses(line, 0):
        hit = [i for _, i in named(p, names) if i not in order]
        if hit:
            told.append([len(order), len(order) + len(hit), (lead + " " + p).strip()])
            order += hit
            lead = ""
        elif told:
            told[-1][2] += " " + p
        else:
            lead = (lead + " " + p).strip()
    rest = [i for i in range(len(tiles)) if i not in order]
    if len(order) < 2:
        return None
    for least in (1.3, 1.15, 1.0):  # a short part stays up as long as the scene can spare
        spans = [max(least, 0.8 * (b - a), _letters(t) / READ_CPS + 0.2) / (b - a) for a, b, t in told for _ in range(b - a)]
        spans[0] += 0.15  # the first tile's text comes in while the scene itself is still arriving
        left = length - sum(spans)
        if left >= 1.1 * len(rest):  # a tile of three words is unread under 1.05 s
            break
    if left < 0.8 * len(rest):
        return None
    share = left / (len(rest) or len(order))
    spans = spans + [share] * len(rest) if rest else [s + share for s in spans]
    return order + rest, [round(sum(spans[:k]), 2) for k in range(len(spans))], [tuple(t) for t in told]


def features_line(c):
    """The line of the feature scene without a voice: the author's, else the automatic one with its second sentence."""
    own = (c.get("narration") or {}).get("features")
    return own if has_words(own) else (auto_script(c)["features"] + " " + (auto_extra(c).get("features") or "")).strip()


def on_tiles(out, fname, st, start, end, source, c):
    """on_beats for a feature scene that shows one tile at a time: tile_story's parts, each while its tiles are on screen."""
    m = re.search(r"<!-- tile-beats: ([\d. ]+) of ([\d.]+) -->", open(os.path.join(out, fname), encoding="utf-8").read())
    if not m or _clean(source) != _clean(features_line(c)):
        return None
    T, total = [float(x) for x in m.group(1).split()], float(m.group(2))
    story = tile_story(c, ((c.get("features") or {}).get("tiles") or [])[:len(T)], total - T[0])
    if not story:
        return None
    ends = T[1:] + [end - st]
    return [(round(st + T[a] + 0.1, 2), round(min(end, st + ends[b - 1] - 0.05), 2), t if t[-1:] in ENDS or t.endswith(",") else t + ".")
            for a, b, t in story[2]]


def section_of(fname):
    key = scene_key(fname)
    return next((s for s, ks in KEYS.items() if key in ks), None)


def scenes(index_html):
    return [(m.group(1), m.group(2), float(m.group(3)), float(m.group(4))) for m in re.finditer(
        r'<div id="([^"]+)" data-composition-id="[^"]+" data-composition-src="(compositions/[^"]+)" data-start="([\d.]+)" data-duration="([\d.]+)"', index_html)
        if m.group(1) != "tx"]


def _clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (s or "").replace("|", ""))).strip()


def _end(s):
    """s as one sentence: '' stays '' (nothing to voice), and a full stop is added only when s has no end mark (no '?.' or '..')."""
    s = _clean(s)
    return s if not s or s[-1] in ENDS else s + "."


def _seq(i, n):
    """Connective for item i of n, so a listed process is told as a flow."""
    if i == 0:
        return "먼저"
    if i == n - 1:
        return "마지막으로"
    return ("이어서", "다음으로", "그다음")[(i - 1) % 3]


def _as_written(written, said):
    """The line as the screen writes it (50배, 2.0 mg/L) when it is voiced exactly like the spelled-out one; captions then
    show the figures as on screen. Any difference in the voice keeps the spelled-out line."""
    return written if speak(written) == speak(said) else said


# how a value that is a word, not a figure, ends its sentence: 부작용 · 없음 → 부작용은 없습니다 ("없음입니다" is a form, not speech)
_WORD_END = {**{w: w + "합니다" for w in ("동일", "우수", "양호", "적합", "균일", "유사", "안전", "탁월", "가능", "불필요", "간편", "간단", "편리", "신속", "강력", "저렴", "무해", "충분")},
             **{w: w + "됐습니다" for w in ("유지", "확인", "입증", "검증", "완료", "개선", "향상", "강화", "보존", "단축", "절감", "인정", "해소", "억제", "차단", "제거", "방지", "생략")},
             **{w: w + "했습니다" for w in ("통과", "감소", "증가", "합격", "성공")},
             **{w + "음": w + "습니다" for w in ("없", "있", "적", "높", "낮", "많", "작", "짧", "좋", "넓", "얇")},
             "안정": "안정적입니다", "뛰어남": "뛰어납니다", "빠름": "빠릅니다", "큼": "큽니다", "강함": "강합니다", "강": "강합니다", "약": "약합니다",
             "불검출": "검출되지 않았습니다", "미검출": "검출되지 않았습니다", "무발생": "발생하지 않았습니다", "미발생": "발생하지 않았습니다"}


_CHANGED = re.compile(r"(.*[가-힣A-Za-z0-9)]{2})\s+(절감|단축|감소|증가|개선|향상|상승|하락|저감|유지|회복)")


def _value_line(it):
    """'<label>은 <value>입니다.' / '…을 기록했습니다.' for one proof item, written as on screen when that reads the same."""
    val = speak(f'{it.get("big", "")}{it.get("u", "")}').rstrip(".")
    raw = _clean(f'{it.get("big", "")}{it.get("u", "")}')
    head = _clean(it["l"])
    head = head if re.search(r"(?:에서|에게|에|로)도$", head) else josa(head, "은는")  # 경사각 80°에서도 88%입니다, not 에서도는
    if m := re.fullmatch(r"(.*\S)\s+없음", _clean(it["l"])):
        if raw in _WORD_END and raw != "없음":  # 부작용 없음 · 안전 → 부작용이 없고 안전합니다
            return f'{josa(m.group(1), "이가")} 없고 {_WORD_END[raw]}.'
        if raw == "정상":
            return f'{josa(m.group(1), "이가")} 없고 정상입니다.'
    if raw in _WORD_END:
        return f"{head} {_WORD_END[raw]}."
    if re.fullmatch(r"0\s*(?:건|명|마리|회|개|주|두)", raw):  # 독성 반응 · 0건 → 없었습니다, not 영 건입니다
        return f"{head} 없었습니다."
    if (m := _CHANGED.fullmatch(_clean(it["l"]))) and re.fullmatch(r"약?\s*[0-9][0-9.,]*(?:\s*[~∼〜–-]\s*[0-9][0-9.,]*)?\s*(?:%|배|분|시간|일|개월|회|[A-Za-z/℃°]+)", raw):
        what, how = josa(m.group(1), "은는"), m.group(2)  # 농약 사용량 절감 · 38% → 농약 사용량은 38% 절감됐습니다
        if how == "유지" and raw.endswith("배"):  # 경도 유지 · 1.6배 compares two figures kept, it is not kept at 1.6 times
            return f"{what[:-1]} 유지 효과는 {raw}입니다."
        if how in ("유지", "회복"):
            return f'{what} {raw}{josa(val, "으로로")[len(val):]} {how}됐습니다.'
        return f'{what} {raw} {how}{"했" if how in ("감소", "증가", "상승", "하락") else "됐"}습니다.'
    if m := re.fullmatch(r"(\d+/\d+)", raw):
        return f"{head} {raw} 수준입니다."
    if re.search(r"[0-9]$", val):
        said = f'{head} {josa(val, "을를")} 기록했습니다.'
        written = f'{head} {raw}{josa(val, "을를")[len(val):]} 기록했습니다.'
    elif re.search(r"[가-힣]성$", val) and not re.search(r"[0-9]", val):  # 세포 안전성은 무독성입니다 → 무독성으로 나타났습니다
        return f'{head} {josa(raw, "으로로")} 나타났습니다.'
    elif m := re.fullmatch(r"([+\-−]?)\s*([0-9][0-9.,]*\s*(?:%|배))\s*([↑↓▲▼]?)", raw) if re.search(r"[+\-−↑↓▲▼]", raw) else None:  # +18%, 18%↑ → 18% 늘었습니다
        return f'{head} {m.group(2)} {"늘었습니다" if (m.group(3) or m.group(1)) in ("+", "↑", "▲") else "줄었습니다"}.'
    elif m := re.search(r"[0-9]\D*(절감|단축|개선|향상|강화|감소|증가|상승|하락)$", raw):
        return f'{head} {raw}{"했" if m.group(1) in ("감소", "증가", "상승", "하락") else "됐"}습니다.'
    else:
        said = f'{head} {val}입니다.'
        written = f'{head} {raw}입니다.'
    return _as_written(written, said)


_CHANGE = re.compile(r"감소|개선|향상|증가|유지|회복|단축|절감|확대|강화|상승|저감|방지|억제|안정|안전|최소|최대|단순|생략")


def _merits(c):
    """The feature tiles' labels, those that say what is good first: '쓴맛 감소가 강점' tells something, '맥즙 당도가 강점'
    (the label of a bare figure) does not."""
    ft = c.get("features") or {}
    got = []
    for f in ft.get("tiles") or ft.get("items") or []:
        if isinstance(f, dict) and (lab := _clean(f.get("l") or f.get("t") or f.get("n"))):
            v = _clean(str(f.get("v") or ""))
            if re.match(r"(?:무(?!게|늬|한)|無|비(?=첨가|가열|살균)|불필요|없|제로|0(?![.,0-9]))", v) and not _CHANGE.search(lab):
                # 무첨가 · 식품첨가물: the label alone would praise the very thing that is left out
                got.append((0, lab if v in lab else f'{lab} {"없음" if v in ("無", "무") else v}'))
                continue
            bare = re.search(r"[0-9]", _clean(str(f.get("v") or ""))) and not _CHANGE.search(lab)
            got.append((1 if bare else 0, lab))
    return [lab for _, lab in sorted(got, key=lambda x: x[0])]


def _flow(names, middle=True):
    """The process told in the order its steps appear on screen; middle=False: only where it starts and ends."""
    if len(names) < 2:
        return f"핵심 공정은 {names[0]}입니다."
    mid = names[1:-1] if middle else []
    if not mid:
        return f"공정은 {names[0]}에서 시작해, {names[-1]}까지 차례로 이어집니다."
    through = josa(josa(mid[0], "과와") + " " + mid[1] if len(mid) == 2 else ", ".join(mid), "을를") if len(mid) <= 3 else ", ".join(mid[:3]) + " 등을"
    return f"공정은 {names[0]}에서 시작해, {through} 거쳐, {names[-1]}까지 이어집니다."


def auto_script(c):
    """Fallback when the content has no authored narration: told as sentences, not read off the slide."""
    steps = c["process"]["steps"]
    pr = c["proof"]
    if pr.get("kind") == "anatomy":
        what = _clean(pr.get("title", "핵심 구성"))
        what = re.sub(r"(?:의)?\s*(?:핵심 )?구성$", "", what) or what  # '공급장치 구성은 … 이루어집니다' → '공급장치는 …'
        proof = f'{josa(what, "은는")} {", ".join(p["n"] for p in pr["parts"][:3])} 등으로 이루어집니다.'
    else:
        it = pr["items"][0]
        # a plain number is 'recorded'; '²'.isdigit() is True too, so the test is for ASCII digits only
        proof = "그 결과 " + _value_line(it)
    feats = _merits(c)[:2]
    return {
        "hook": f'{_clean(c["headline"])}.',
        "overview": f'{c["institute"]}{"에서" if c.get("institute") else ""} 개발한 {_clean(c["sub"])}입니다.',
        "process": _flow([_clean(s["n"]) for s in steps]),
        "proof": proof,
        **({"quote": quote_line(c)} if optscenes.quote_on(c) else {}),
        **({"versus": versus.spoken(c)} if versus.on(c) else {}),
        **({"scene": explain.spoken(c)} if explain.on(c) else {}),
        "figures": "명세서 도면으로 구조를 살펴봅니다." if pr.get("kind") == "anatomy" else "명세서에 실린 도면입니다.",
        "features": (f'{feats[0]}, 그리고 {josa(feats[1], "이가")} 이 기술의 강점입니다.' if len(feats) > 1
                     else f'{josa(_clean(c["features"].get("title", "핵심 특장점")), "을를")} 정리했습니다.'),
        "apps": f'{", ".join(a["n"] for a in c["apps"][:3])} 같은 분야에 활용할 수 있습니다.',
        "outro": f'{josa(contact_label(c), "은는")} {contact(c)}입니다.',
    }


def quote_line(c):
    """The plain words the scene writes beside the claim: sentences one after another, names in one sentence."""
    no, said = c["quote"]["claim"], [_clean(m["n"]).rstrip(".") for m in c["quote"]["marks"]]
    if all(s.endswith("다") for s in said):
        return f"청구항 {no}, 쉬운 말로 풀면 이렇습니다. " + " ".join(s + "." for s in said)
    return f'청구항 {no}의 핵심은 {", ".join(said)}입니다.'


def auto_extra(c):
    """A second sentence per section for the auto script, from the content: a scene of 10-13 s held one short line and was
    half silent. fit() voices it only when it fits at a natural pace (+0/+6 %); otherwise the scene keeps the first line."""
    def cl(xs):
        return [_clean(x) for x in xs if x and _clean(x)]
    out = {}
    if c.get("title") and _clean(c["title"]) != _clean(c.get("headline")):
        out["hook"] = f'{_clean(c["title"])}입니다.'
    chips = [ch for ch in c.get("chips") or [] if isinstance(ch, dict) and ch.get("k") and ch.get("v")
             and ":" not in f'{ch["k"]}{ch["v"]}']  # a ratio chip (팽화미 : 맥아 10–45 : 55–90%) reads badly as a sentence
    if chips:
        out["overview"] = " ".join(f'{josa(_clean(ch["k"]), "은는")} {_clean(str(ch["v"]))}{ch.get("u") or ""}입니다.' for ch in chips[:2])
    pr = c["proof"]
    if pr.get("kind") == "anatomy":
        rest = cl(p.get("n") for p in (pr.get("parts") or [])[3:5])
        if rest:
            out["proof"] = f'그 밖에 {", ".join(rest)}도 들어갑니다.'
    else:
        lines = []
        for it in (pr.get("items") or [])[1:3]:
            val = speak(f'{it.get("big", "")}{it.get("u", "")}').rstrip(".")
            if has_words(_clean(it.get("l"))) and has_words(val):
                lines.append(_value_line(it))
        if lines:
            out["proof"] = "또한 " + " ".join(lines)
    feats = _merits(c)
    if len(feats) > 2:
        out["features"] = f'{josa(feats[2], "과와")} {feats[3]}도 장점입니다.' if len(feats) > 3 else f'{feats[2]}도 장점입니다.'
    apps = cl(a.get("n") for a in c.get("apps") or [])
    if len(apps) > 3:
        out["apps"] = f'{", ".join(apps[3:5])}에도 쓸 수 있습니다.'
    return {k: v for k, v in out.items() if has_words(v)}


def short_script(c):
    """Shorter stand-ins per section, longest first, for scenes the full line cannot fill (short-form B/C/F scenes run
    3-5 s): a scene that would otherwise stay silent says one of these instead. Each is a complete sentence."""
    def first(xs):
        return [_clean(x) for x in xs if x]
    steps = first(st.get("n") for st in c["process"]["steps"])
    pr = c["proof"]
    feats = first(_merits(c))
    apps = first(a.get("n") for a in c.get("apps") or [])
    inst = (c.get("institute") or "").split()
    out = {
        "hook": first([c.get("headline")]) and [f'{_clean(c["headline"])}.'] + ([f'{_clean(c["name"])}.'] if c.get("name") else []),
        "overview": ([f'{inst[-1]}의 {_clean(c["sub"])}입니다.'] if inst and c.get("sub") else [])
                    + ([f'{josa(inst[-1], "이가")} 개발한 기술입니다.'] if inst else []),
        "process": ([_flow(steps, middle=False)] if len(steps) > 2 else []) + ([f'{steps[0]}부터 {steps[-1]}까지 {len(steps)}단계입니다.'] if len(steps) > 1 else [])
                   + ([f'{len(steps)}단계 공정입니다.'] if steps else []),
        "figures": ["명세서 도면입니다."],
        "features": ([f'강점은 {feats[0]}, {feats[1]}입니다.'] if len(feats) > 1 else [])
                    + ([f'강점은 {feats[0]}입니다.'] if feats else []),
        "apps": ([f'{apps[0]}, {apps[1]}에 활용됩니다.'] if len(apps) > 1 else []) + ([f'{apps[0]}에 활용됩니다.'] if apps else []),
    }
    if pr.get("kind") == "anatomy":
        parts = first(p.get("n") for p in pr.get("parts") or [])
        out["proof"] = ([f'핵심은 {parts[0]}, {parts[1]}입니다.'] if len(parts) > 1 else []) + ([f'핵심은 {parts[0]}입니다.'] if parts else [])
    elif pr.get("items"):
        def pair(it):  # (as written, as said) for '<label> <value>'
            v = str(it.get("big", "")) + str(it.get("u", ""))
            return f'{_clean(it["l"])} {_clean(v)}', f'{_clean(it["l"])} {speak(v).rstrip(".")}'
        items = [x for x in pr["items"][:2] if x.get("l") and str(x.get("big", "")).strip()]
        ps = [pair(x) for x in items]
        two = [_as_written(f"{ps[0][0]}, {ps[1][0]}.", f"{ps[0][1]}, {ps[1][1]}.")] if len(ps) > 1 else []
        out["proof"] = two + [_as_written(f"{ps[0][0]}.", f"{ps[0][1]}.")] if ps else []
    return {k: [x for x in v if has_words(x)] for k, v in out.items()}


def against(t, check):
    """수량은 대비 품종 510kg보다 많은 560kg입니다. The value alone when the two are equal or not numbers."""
    u, way = t.get("unit", ""), _way(t["l"], t["check"], t["new"], ("많은", "적은", "높은", "낮은")) if t["check"] != t["new"] else ""
    than = f'{check} {t["check"]}{u}보다 {way} '.lstrip() if way else ""
    return f'{josa(t["l"], "은는")} {than}{t["new"]}{u}입니다.'


def auto_sig_script(c):
    """Per-scene lines for template S when the signature block has no authored narration."""
    sg = c["signature"]
    out = {}
    if sg.get("removed"):
        note = _clean(sg.get("removed_note", ""))
        out["route"] = f'기존 공정에서 {note + "하던 " if note else ""}{sg["removed"]} 단계가 빠집니다.'
    if sg.get("stages"):
        st = sg["stages"]
        lines = []
        for i, s_ in enumerate(st):
            lead = _seq(i, len(st))
            if s_.get("t"):
                lo, hi = s_["t"]
                temp = f"{lo}도에서" if lo == hi else f"{lo}에서 {hi}도 사이에서"
                end = ("진행합니다", "이뤄집니다")[len(lines) % 2]  # alternate the verb so the list does not drone
                lines.append(f'{lead} {josa(s_["n"], "은는")} {temp} {end}.')
            else:
                lines.append(f'{lead} {s_["n"]} 단계를 거칩니다.')
        if sg.get("product"):
            lines.append(f'그러면 {josa(sg["product"], "이가")} 완성됩니다.')
        out["journey"] = " ".join(lines)
    if sg.get("callouts"):
        out["parts"] = f'주요 구성은 {", ".join(p["n"] for p in sg["callouts"][:4])}입니다.'
    run = sg.get("run") or {}
    if run:
        rs_ = run.get("steps", [])[:3]
        out["run"] = " ".join(x for x in [_end(run.get("title", SIG_TITLES["run"]))] + [
            _end(f'{_seq(i, len(rs_))} {_clean(q["n"])}' + (f', {_clean(q["d"])}' if q.get("d") else "")) for i, q in enumerate(rs_)] if x)
    if sg.get("path"):
        out["path"] = _end(sg["path"].get("title", SIG_TITLES["path"]))
    if sg.get("problem"):
        out["problem"] = _end(problem_title(c))
    if sg.get("primers"):
        out["primers"] = f'{len(sg["primers"])}개의 프라이머가 {sg.get("target", "표적")}의 {len(sg.get("layout", []))}개 부위를 정확히 찾아 붙습니다.'
    if sg.get("probe"):
        out["probe"] = "여기에 프로브를 더하면, 비특이 신호는 사라지고 표적 신호만 남습니다."
    if sg.get("components"):
        out["mix"] = f'{josa(", ".join(p["n"] for p in sg["components"][:3]) + (" 등" if len(sg["components"]) > 3 else ""), "을를")} 정해진 비율로 배합합니다.'
    if sg.get("effects"):
        out["effect"] = " ".join(changed(e["l"], e["control"], e["treated"], e.get("unit", ""), "대조군 ")
                                 for e in sg["effects"][:2])
    if sg.get("steps") and sg.get("type") == "lineage":
        out["tree"] = f'{josa(sg.get("variety", "신품종"), "은는")} {sg["steps"][0]["l"]}에서 출발해, {sg["steps"][-1]["l"]}까지 거쳐 선발했습니다.'
    if optscenes.quote_on(c):
        said = (c.get("narration") or {}).get("quote")
        out["quote"] = said if has_words(said) else quote_line(c)
    if versus.on(c) and not versus.told(c):
        said = (c.get("narration") or {}).get("versus")
        out["versus"] = said if has_words(said) else versus.spoken(c)
    if explain.on(c):
        said = (c.get("narration") or {}).get("scene")
        out["explain"] = said if has_words(said) else auto_script(c)["scene"]
    if optscenes.sheet_figures(c):  # the drawings on a blue sheet, which only some of the signature videos have
        said = (c.get("narration") or {}).get("figures")
        out["figures"] = said if has_words(said) else "명세서에 실린 도면입니다."
    if sg.get("type") == "claim":
        cl = sg["claim"]
        feat = ", ".join(cl["elements"][i]["n"] for i in cl["feature"]["idx"])
        out["anatomy"] = (f'청구항 {cl["no"]}의 {josa(cl["preamble"], "은는")} {josa(", ".join(e["n"] for e in cl["elements"][:4]), "으로로")} 이루어집니다. '
                          f'그중 핵심은 {feat}입니다.')
        out["tree"] = f'여기서 {", ".join(d["l"] for d in sg["deps"][:3])} 등으로 권리가 이어집니다.'
        ev = sg.get("evidence")
        if ev:
            out["tree"] += " 실제로 " + changed(ev["l"], ev["control"], ev["treated"], ev.get("u", ""))
    if sg.get("traits"):
        out["traits"] = " ".join(against(t, sg.get("check", "대비 품종") if i == 0 else "") for i, t in enumerate(sg["traits"][:2]))
    rs = sg.get("result") or {}
    if rs:
        out[{"ct": "result", "tubes": "tubes", "gel": "gel"}[rs["kind"]]] = " ".join(
            x for x in (_end(rs.get("title", SIG_TITLES[rs["kind"]])), _end(rs.get("note", ""))) if x)
    return out


def sig_script(c):
    """Scene key → line for template S: signature.narration first, then the content's section lines, then generated.
    A line of punctuation only ('.', '…') counts as not written. An empty signature.narration line ("run": "" or null) keeps that
    scene silent, as it always did; one still empty after the fallbacks leaves its scene unvoiced too."""
    base = auto_script(c)
    sec = {k: v for k, v in (c.get("narration") or {}).items() if has_words(v)}
    out = {k: sec.get(v) or base[v] for k, v in SIG_FRAME.items()}
    out.update(auto_sig_script(c))
    out.update({k: v for k, v in (c["signature"].get("narration") or {}).items() if not v or has_words(v)})
    return {k: v for k, v in out.items() if k not in SILENT and v and has_words(speak(v))}


def duration(path):
    # a busy machine can fail to start ffprobe at all (no output, no message); wait and try again before giving up
    for wait in (0, 2, 5, 15):
        time.sleep(wait)
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
        try:
            return float(r.stdout.strip())
        except ValueError:  # a 0 s clip would "fit" every scene and overlap the next line
            pass
    raise RuntimeError(f"ffprobe could not read {os.path.basename(path)} (exit {r.returncode}): {r.stderr.strip()[-200:]}")


def _google(text, voice, rate, dst):
    key = env_key("GOOGLE_TTS_API_KEY")
    if not key:
        raise RuntimeError(f"{voice} needs GOOGLE_TTS_API_KEY (environment or .env); or pass --voice F1 (Supertonic)")
    body = {"input": {"text": text}, "voice": {"languageCode": "-".join(voice.split("-")[:2]), "name": voice},
            "audioConfig": {"audioEncoding": "MP3", "speakingRate": round(1 + int(rate.strip("%+")) / 100, 2), "sampleRateHertz": 24000}}
    req = urllib.request.Request(GOOGLE_TTS, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json; charset=utf-8", "X-Goog-Api-Key": key})
    for wait in (0, 2, 5, 15):  # quota bursts (429) and brief outages: back off, then give up loudly
        time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                audio = json.load(r)["audioContent"]
            break
        except urllib.error.HTTPError as e:
            err = f"Google TTS {e.code}: {e.read()[:300].decode('utf-8', 'replace')}"
            if e.code not in (429, 500, 502, 503, 504):
                raise RuntimeError(err) from None
        except OSError as e:
            err = f"Google TTS: {e}"
    else:
        raise RuntimeError(err)
    with open(dst, "wb") as f:
        f.write(base64.b64decode(audio))


def _uv_env():
    """uv and the Python tools it runs use the OS certificate store (see _edge); a setting the user made is left as it is."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    if "UV_NATIVE_TLS" not in env and "UV_SYSTEM_CERTS" not in env:
        env.update(UV_NATIVE_TLS="1", UV_SYSTEM_CERTS="1")
    return env


def _supertonic(text, voice, rate, dst):
    """Supertonic 3 on this machine through uvx (pinned package; pip-system-certs for the one-time model download behind a
    TLS-inspecting proxy). The pace is the model's speed: +6 % is 1.05 x 1.06. Writes a WAV and encodes it to dst (MP3)."""
    speed = round(ST_SPEED * (1 + int(rate.strip("%+")) / 100), 3)
    wav = dst[:-4] + ".wav"
    cmd = [UVX, "--python", ">=3.10", "--from", SUPERTONIC, "--with", SYS_CERTS, "supertonic", "tts", text, "-o", wav,
           "--model", "supertonic-3", "--voice", voice.split("-", 1)[1], "--lang", "ko", "--speed", str(speed)]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=900, env=_uv_env())  # the first call downloads the model
        if r.returncode != 0 or not os.path.exists(wav):
            err = [x.strip() for x in (r.stderr or b"").decode("utf-8", "replace").splitlines() if x.strip()]
            last = [x for x in err if not x.startswith(("warning:", "hint:"))][-1:] or err[-1:] or ["no error output"]
            raise RuntimeError(f"Supertonic failed (exit {r.returncode}, voice {voice}): {last[0]}"[:300])
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", wav, "-ar", "24000", "-ac", "1",
                        "-c:a", "libmp3lame", "-q:a", "2", "-f", "mp3", dst], check=True, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Supertonic timed out (voice {voice})") from None
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"ffmpeg could not encode the Supertonic clip: {(e.stderr or b'').decode('utf-8', 'replace')[-200:]}") from None
    finally:
        if os.path.exists(wav):
            os.remove(wav)


def ready(voice):
    """The voice that will speak: a Supertonic voice is tried once with a short line (this also downloads the model on the first
    run); if it cannot run here, the edge-tts voice of the same sex is used for the whole run instead of a mix line by line.
    Returns (voice, note): note says why it fell back, or is None."""
    if not voice.startswith("Supertonic-"):
        return voice, None
    os.makedirs(CACHE, exist_ok=True)
    probe = os.path.join(CACHE, f"ready-{os.getpid()}.mp3")
    try:
        _supertonic("확인합니다.", voice, "+0%", probe)  # past the cache: a cached line says nothing about this machine
        return voice, None
    except (RuntimeError, OSError) as e:
        alt = ST_FALLBACK[voice.split("-", 1)[1][0]]
        return alt, f"{voice} unavailable ({str(e)[:200]}) - using {alt}"
    finally:
        if os.path.exists(probe):
            os.remove(probe)


def _edge(text, voice, rate, dst):
    # uv (PyPI fetch) and edge-tts (aiohttp, certifi only) each trust just their own bundled roots, so behind a TLS-inspecting proxy
    # (agency and company networks) every call failed. Both now use the OS store, which also holds a root CA pushed by the
    # organisation: pip-system-certs for edge-tts, native TLS for uv. uv's native TLS goes in by environment, not as --native-tls:
    # uv 0.11 already warns that flag will be removed, and an unknown flag would fail every call, while an unknown variable is ignored
    # (UV_NATIVE_TLS for older uv, UV_SYSTEM_CERTS for newer). A setting the user made is left as it is.
    env = _uv_env()  # PYTHONIOENCODING: on Windows the error text would otherwise come back in cp949
    cmd = [UVX, "--python", ">=3.10", "--from", EDGE_TTS, "--with", SYS_CERTS,  # pip-system-certs needs 3.10+: never resolve on an older Python
           "edge-tts", "--voice", voice, f"--rate={rate}", f"--text={text}", "--write-media", dst]
    # the free service now and then sends no audio for a valid line, in bursts (Hyunsu often, 2026-11: a later try works).
    # It answers a voice that does not exist the same way, so only the Korean voices known to exist get the retries
    # (0 + 2 + 5 + 15 s); another language's voice, which check_voice passes by its shape alone, fails at once.
    known = voice in EDGE_KO.values()
    for tries, wait in enumerate((0, 2, 5, 15) if known else (0,), 1):  # the same back-off as _google and duration
        time.sleep(wait)
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=300, env=env)
            return
        except subprocess.CalledProcessError as e:  # its str() is the whole command and 'exit status 1': the cause is the last stderr line
            err = [s.strip() for s in (e.stderr or b"").decode("utf-8", "replace").splitlines() if s.strip()]
            last = [s for s in err if not s.startswith(("warning:", "hint:"))][-1:] or err[-1:] or ["no error output"]  # uv's notes come around it
            # anything else (a certificate error, a bad option) is final
            if "NoAudioReceived" not in last[0] or not known or tries == 4:
                hint = "" if known or "NoAudioReceived" not in last[0] else " - is the voice right? (edge-tts --list-voices)"
                raise RuntimeError(f"edge-tts failed (exit {e.returncode}, voice {voice}): {last[0]}"[:300] + hint) from None
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"edge-tts timed out after 300 s (voice {voice})") from None


VOICE_LUFS = -16.5  # every line at the same loudness: the voices come back 1-2 LU apart from line to line
EDGE_SIL = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence={}"  # silence below -45 dB, keeping the given seconds


def tidy(raw):
    """The clip as voiced: the voice's own silence trimmed off both ends and its loudness set to VOICE_LUFS. The TTS services
    pad every line with about 0.2 s before and 0.9 s after the speech, which took a second of each scene: lines were sped up to
    +12-18 % to fit while the scene stayed silent. The scene's own lead and tail (narrate) now give the pause between lines.
    Cached next to the raw clip; if ffmpeg cannot do it, the raw clip is used as before."""
    out = raw[:-4] + ".t2.mp3"  # t2: peaky clips are now limited up to VOICE_LUFS (t1 stopped at the peak cap)
    if os.path.exists(out):
        return out
    trim = f"{EDGE_SIL.format(0.04)},areverse,{EDGE_SIL.format(0.15)},areverse"
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", raw, "-af", trim + ",ebur128=peak=true", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])
        peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)[-1])
        gain = max(-12.0, min(VOICE_LUFS - lufs, 12.0))  # never more than 12 dB up
        # Supertonic's clips come out near -26 LUFS and peak about 18 dB over their loudness: held to +6 dB and under -1.5 dBFS
        # by gain alone they stayed near -20 LUFS (the video at -18 instead of -14). A limiter takes the peaks over -2 dBFS down.
        lim = ",alimiter=limit=0.79:level=false:attack=2:release=40" if gain > -1.5 - peak else ""
        tmp = f"{out}.{os.getpid()}.part.mp3"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", raw, "-af", f"{trim},volume={gain:.2f}dB{lim}",
                        "-ar", "24000", "-ac", "1", "-c:a", "libmp3lame", "-q:a", "2", tmp],  # VBR: a fixed rate low-passed it 0.5 LU quieter
                       check=True, capture_output=True, timeout=120)
        if played(tmp) < 0.3:  # a clip trimmed to nothing (a threshold above the voice): keep the raw one
            os.remove(tmp)
            return raw
        os.replace(tmp, out)
        return out
    except (subprocess.SubprocessError, OSError, IndexError, ValueError, RuntimeError):
        return raw


# Supertonic reads digits and Latin letters poorly (2026-12 whisper check: 12,500 → "c2500", 0.35 → "0.3보", LED → "AD",
# UV 처리 → "유비 철유"), while the same line in Hangul comes out right. So for Supertonic only, the line is spelled out first:
# numbers in Sino-Korean (native before the counters below), and short Latin abbreviations by their letter names.
_SINO = "영일이삼사오육칠팔구"
_NATIVE1 = ["", "한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉"]
_NATIVE10 = ["", "열", "스물", "서른", "마흔", "쉰", "예순", "일흔", "여든", "아흔"]
_COUNTER = r"(?:개|가지|시간|명|마리|번|군데|곳|살|달|차례|줄|그루|포기|송이|켤레|벌|장|권|대|척|채|잔|병|봉지|상자|사람)"
# the counter as a whole word (with a particle at most): 6개월, 3개국, 15 대비 are sino numbers (육 개월, 삼 개국, 십오 대비)
_COUNTER_WORD = _COUNTER + r"(?:에게|에서|으로|부터|까지|마다|이나|씩|째|쯤|[이가을를은는도만에의와과로])?(?![가-힣])"
_LETTER = {"A": "에이", "B": "비", "C": "씨", "D": "디", "E": "이", "F": "에프", "G": "지", "H": "에이치", "I": "아이",
           "J": "제이", "K": "케이", "L": "엘", "M": "엠", "N": "엔", "O": "오", "P": "피", "Q": "큐", "R": "알", "S": "에스",
           "T": "티", "U": "유", "V": "브이", "W": "더블유", "X": "엑스", "Y": "와이", "Z": "제트"}


def _sino(n):
    """Sino-Korean reading of a whole number: 12500 → 만 이천오백, 10 → 십, 0 → 영."""
    if n == 0:
        return "영"
    out = []
    for unit, big in ((10 ** 12, "조"), (10 ** 8, "억"), (10 ** 4, "만"), (1, "")):
        part, n = divmod(n, unit)
        if not part:
            continue
        w = ""
        for d, name in ((1000, "천"), (100, "백"), (10, "십"), (1, "")):
            k, part = divmod(part, d)
            if k:
                w += ("" if k == 1 and name else _SINO[k]) + name
        out.append("" if w == "일" and big == "만" else w)
        out[-1] += big
    return " ".join(out)


def _native(n):
    """Native Korean count, 1-99, in its form before a counter: 1 → 한, 20 → 스무, 72 → 일흔두."""
    t, o = divmod(n, 10)
    if t == 2 and o == 0:
        return "스무"
    return _NATIVE10[t] + _NATIVE1[o]


def st_text(text):
    """The line as Supertonic is given it: digits and short Latin abbreviations spelled in Hangul (captions keep the figures)."""
    def num(m):
        whole, frac, after = m.group(1).replace(",", ""), m.group(2), m.group(3)
        n = int(whole)
        if not frac and after.startswith("월") and n in (6, 10):
            return "유" if n == 6 else "시"  # 유월, 시월
        if not frac and after.startswith("번째") and 0 < n < 100:
            return "첫 " if n == 1 else _native(n) + " "
        # 번 before a name is a number, not a count: 3번 균주 → 삼 번 균주 (세 번 is "three times")
        if not frac and re.match(r"\s*번\s*(?:균주|계통|품종|시료|처리구|서열|도면|청구항|실시예|개체|라인|구획|포장|시험구|단계|공정|항목|구간)", m.string[m.end():]):
            return _sino(n) + " "
        if not frac and 0 < n < 100 and re.match(_COUNTER_WORD, after):
            return _native(n) + " "
        return _sino(n) + (" 점 " + "".join(_SINO[int(d)] for d in frac) if frac else "")
    t = re.sub(r"(?<![\d.])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(?=\s*(\S*))", num, text)
    t = re.sub(r"(?<![A-Za-z])(?=[A-Za-z]*[A-Z])[A-Za-z]{1,5}(?![A-Za-z])", lambda m: "".join(_LETTER[c.upper()] for c in m.group(0)), t)
    return re.sub(r"\s{2,}", " ", t).strip()


def synth(text, voice, rate):
    os.makedirs(CACHE, exist_ok=True)
    if voice.startswith("Supertonic-"):
        text = st_text(text)
    h = hashlib.sha1(f"{voice}|{rate}|{text}".encode("utf-8")).hexdigest()[:16]
    mp3 = os.path.join(CACHE, h + ".mp3")
    if not os.path.exists(mp3):
        tmp = f"{mp3}.{os.getpid()}.part.mp3"  # per process: two renderers may synthesize the same line at once
        try:
            if voice.startswith("Supertonic-"):
                _supertonic(text, voice, rate, tmp)
            elif "Chirp3-HD" in voice or "Chirp-HD" in voice:
                _google(text, voice, rate, tmp)
            else:
                _edge(text, voice, rate, tmp)
            os.replace(tmp, mp3)
        finally:  # a failed call leaves a 0-byte or partial clip behind
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:  # Windows: still held open; never hide the real error behind this one
                    pass
    mp3 = tidy(mp3)
    return mp3, (played(mp3) if mp3.endswith(".t2.mp3") else duration(mp3))


def played(path):
    """Seconds of sound a re-encoded clip plays: its container length also counts the encoder's padding (+0.07 s), so the
    slot ran past the media and hyperframes check warned clip_media_fit on every line."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "24000", "-"],
                       capture_output=True, timeout=120)
    return len(r.stdout) / 48000 if r.returncode == 0 and r.stdout else duration(path)


_NOEND = re.compile(r"(?:(?<![A-Za-z])(?:Fig|FIG|No|ca|vs|al|approx|e\.g|i\.e|cf)|(?<![\d.,])\d{1,2})\.(?=\s)")


def sentences(text):
    """Sentences of a spoken line. The stop of an abbreviation (Fig. 3, ca. 5) or a list number (1. 혼합) ends none."""
    hold = _NOEND.sub(lambda m: m.group()[:-1] + "\u2024", text.strip())  # one dot leader holds that stop through the split
    return [s.replace("\u2024", ".") for s in re.split(rf"(?<=[{ENDS}])\s+", hold) if has_words(s)]


def written_sentences(text):
    """The sentences of a line as written (figures and units as on screen), split like sentences() splits the spoken line."""
    t = html.unescape(re.sub(r"</?[A-Za-z][^<>]*>", " ", (text or "").replace("|", "")))
    t = re.sub(r"\s+", " ", t).strip()
    hold = _NOEND.sub(lambda m: m.group()[:-1] + "\u2024", t)
    return [s.replace("\u2024", ".") for s in re.split(rf"(?<=[{ENDS}])\s+", hold) if has_words(speak(s))]


def caption_text(source, voiced):
    """What the captions show for a voiced clip: the same sentences as written in the script, when they line up one to one
    with the spoken ones (the voice still says 오십 배, the caption shows 50배); otherwise exactly what was voiced."""
    ws, ss = written_sentences(source), sentences(speak(source))
    n = len(sentences(voiced))
    if len(ws) == len(ss) and " ".join(ss[:n]) == voiced:
        shown = " ".join(ws[:n]).strip()
        return shown if shown[-1:] in ENDS else shown + "."
    return voiced


def spoken(text):
    """The whole line as fit() voices it when nothing has to be cut (a stray '…' piece is dropped there too)."""
    return " ".join(sentences(speak(text)))


RATES = ("+0%", "+6%", "+12%", "+18%")


def fit(text, avail, voice, core=None, fastest="+18%"):
    """Voice text so it lasts at most avail seconds: faster first, then drop trailing sentences.
    core: how many leading sentences are the line itself; any after them are optional extras (auto_extra), voiced only
    when they fit at a natural pace (+0/+6 %) and dropped first, so an extra never speeds the line up.
    fastest: the highest rate tried (narrate tries a shorter stand-in at a natural pace before going past +12 %)."""
    parts = sentences(speak(text))
    core = len(parts) if core is None else max(1, min(core, len(parts)))
    for n in range(len(parts), core, -1):
        t = " ".join(parts[:n])
        for rate in ("+0%", "+6%"):
            mp3, dur = synth(t, voice, rate)
            if dur <= avail:
                return t, mp3, dur, rate
    parts = parts[:core]
    while parts:
        t = " ".join(parts)
        for rate in RATES[:RATES.index(fastest) + 1]:  # natural pace first; speed up only as much as the scene needs
            mp3, dur = synth(t, voice, rate)
            if dur <= avail:
                return t, mp3, dur, rate
        parts = parts[:-1]
    return None


def assign(slots, script, merged=None):
    """Lines per voiced section. A section the template has no scene for joins the scene before it (merged, when given,
    records which: {'hook': ['overview']} for template H)."""
    have = {section_of(f) for _, f, _, _ in slots}
    texts = {}
    for sec in ORDER:
        line = (script.get(sec) or "").strip()
        if not has_words(speak(line)):
            continue
        if line[-1] not in ENDS:  # lines are joined below: unended, hook and overview ran into one sentence fit() could only drop whole
            line = line.rstrip(" ,;:") + "."
        if sec in have:
            texts[sec] = (texts.get(sec, "") + " " + line).strip()
            continue
        if sec in ("figures", "scene", "quote", "versus"):
            continue
        prev = next((p for p in reversed(ORDER[:ORDER.index(sec)]) if p in have), None)
        nxt = next((p for p in ORDER[ORDER.index(sec) + 1:] if p in have), None)
        tgt = prev or nxt
        if tgt:
            texts[tgt] = (texts.get(tgt, "") + " " + line).strip()
            if merged is not None:
                merged.setdefault(tgt, []).append(sec)
    return texts


SLOW = (("-10%", 2.5), ("-6%", 1.5))  # (rate, spare seconds a line at +0 % must leave for it)


def settle(got, avail, voice):
    """A line that fits at a natural pace with a lot of the scene left over is read a little slower, so it fills the scene
    instead of ending early in a long silence, and keeps 0.3 s spare. Only from +0 %: a line already sped up has no room."""
    t, mp3, dur, rate = got
    if rate != "+0%":
        return got
    for slow, need in SLOW:
        if avail - dur >= need:
            m2, d2 = synth(t, voice, slow)
            if d2 <= avail - 0.3:
                return t, m2, d2, slow
    return got


def fill(got, source, avail, voice, alts):
    """A line cut to fit (template H says hook and overview in one scene; the overview sentence is dropped first) gets the
    dropped section's short stand-in back when it fits at a natural pace: '…기술입니다.' instead of a silent second half."""
    t = got[0]
    for alt in alts:
        cand = t + " " + spoken(alt)
        for r in ("+0%", "+6%"):
            mp3, d = synth(cand, voice, r)
            if d <= avail:
                ws, n = written_sentences(source), len(sentences(t))
                kept = " ".join(ws[:n]) if len(ws) == len(sentences(speak(source))) else t
                return (cand, mp3, d, r), kept + " " + alt
    return got, source


def plan(c, slots):
    """The line of each scene: (texts by section or scene key, keyof, short stand-ins, optional extras, merged sections).
    Shared by the voice-over (narrate) and the captions-only track (subtitle), so both show the same script."""
    shorts, extra, merged = {}, {}, {}  # template S scenes are written to fit (signature.narration, checked by --check)
    if c.get("signature") and any(scene_key(f) in SIG_SCENES for _, f, _, _ in slots):
        return sig_script(c), scene_key, shorts, extra, merged
    authored = {k: v for k, v in (c.get("narration") or {}).items() if has_words(v)}  # '' or '.' falls back like a missing line
    script = {k: v for k, v in {**auto_script(c), **authored}.items() if k not in SILENT}  # unwritten sections fall back
    shorts = short_script(c)
    if not pick_figures(c) and ("figures" not in authored or "도면" in authored["figures"]):  # the scene shows every step instead: no line about drawings
        n = min(6, len(c["process"]["steps"]))
        script["figures"], shorts["figures"] = f"{n}단계 공정을 한눈에 정리했습니다.", ["공정을 한눈에 봅니다."]
    texts = assign(slots, script, merged)
    extra = {k: v for k, v in auto_extra(c).items() if k not in authored}  # only after auto lines, not the author's
    return texts, section_of, shorts, extra, merged


READ_CPS = 9.0  # captions without a voice: at most this many letters (spaces aside) per second on screen


def _letters(s):
    return len(re.sub(r"\s", "", s))


def _readable(source, core, avail):
    """The written sentences of source that can be read in avail seconds: all, else the core ones, else fewer from the
    start (at least one sentence is never cut into pieces). None when not even the first sentence can be read in time."""
    ws = written_sentences(source)
    core = len(ws) if core is None else max(1, min(core, len(ws)))
    for n in list(range(len(ws), core, -1)) + list(range(core, 0, -1)):
        shown = " ".join(ws[:n]).strip()
        if shown and _letters(shown) <= READ_CPS * avail:
            return shown if shown[-1:] in ENDS else shown + "."
    return None


def subtitle(out, c, lead=0.6, tail=0.7):
    """Captions without a voice-over: the same script narrate() would say, as written, on the caption band of each scene,
    timed over the scene (no speech synthesis, nothing leaves the machine). A line too long to read in its scene loses its
    trailing sentences, then gives way to its short stand-in. Writes captions.html, narration.srt and captions.txt;
    returns the report lines."""
    import captions as cap
    ip = os.path.join(out, "index.html")
    html_ = open(ip, encoding="utf-8").read()
    html_ = re.sub(r'\s*<audio id="nar-[^>]*></audio>', "", html_)  # built again after a narrated run: no voice clips
    open(ip, "w", encoding="utf-8").write(html_)
    slots = scenes(html_)
    texts, keyof, shorts, extra, _ = plan(c, slots)
    lines, report = [], []
    for i, (sid, f, st, du) in enumerate(slots):
        sec = keyof(f)
        if sec not in texts:
            continue
        nxt = slots[i + 1][2] if i + 1 < len(slots) else st + du
        start = st + (0.75 if st == 0 else lead)
        avail = max(1.0, nxt + 0.25 - start - tail)
        core = len(written_sentences(texts[sec]))
        source = texts[sec] + (" " + extra[sec] if extra.get(sec) else "")
        in_time = told_in_time(out, f, st, start, start + avail, source, c)
        if in_time:
            source, core = in_time, None
        shown = _readable(source, core, avail)
        for alt in ([] if shown else shorts.get(sec, [])):
            shown = _readable(alt, None, avail)
            if shown:
                break
        if not shown:
            report.append(f"{sid}: no fit ({avail:.1f}s)")
            continue
        follow = {"proof": on_beats, "process": on_steps, "features": on_tiles}.get(section_of(f)) or (on_steps if scene_key(f) == "journey" else None)
        paced = follow(out, f, st, start, start + avail, source, c) if follow else None
        if paced:  # each result's caption while that result is on screen
            lines += [(a, b - a, t, sid) for a, b, t in paced]
            report += [f"{sid} [{sec}] {a:.1f}s +{b - a:.1f}s: {t}" for a, b, t in paced]
            continue
        lines.append((start, avail, shown, sid))
        report.append(f"{sid} [{sec}] {start:.1f}s +{avail:.1f}s: {shown}")
    open(os.path.join(out, "captions.txt"), "w", encoding="utf-8").write("\n".join(["captions only (no voice)"] + report) + "\n")
    report.append(f"captions: {cap.mount(out, lines)} cues")
    return report


def by_result(out, fname, st, start, end, source, c, voice):
    """[(start, spoken text, mp3, seconds, rate, written text)]: a proof or process scene voiced sentence by sentence, each with
    the result or step it tells (one clip for the whole line named the second figure a second before the screen did). None when
    the scene shows one, a sentence tells two, or they do not fit at a natural pace; the line is then voiced whole."""
    follow = on_beats if section_of(fname) == "proof" else on_steps
    if follow(out, fname, st, start, end, source, c, lambda t: 0.1) is None:  # nothing to follow: no clip is made for it
        return None
    for rate in ("+0%", "+6%"):
        parts = follow(out, fname, st, start, end, source, c, lambda t: synth(speak(t), voice, rate)[1] + 0.2)
        if parts and all(t[-1:] in ENDS for _, _, t in parts):
            return [(a, speak(t), *synth(speak(t), voice, rate), rate, t) for a, _, t in parts]
    return None


# lead/tail: the pause before a line and before the next scene. The clips carry no silence of their own (tidy), so the voice
# starts about when it did with the untrimmed clips (0.45 s + 0.2 s of padding) and ends at least 0.45 s before the cross-fade
def narrate(out, c, voice=VOICE, lead=0.6, tail=0.7, captions=True):
    # a bare name (Kore) is voiced and recorded in narration.txt under its full id. The Google key is checked per clip, not here,
    # so lines already in the voice cache still work without it (produce.py checks it once with check_voice)
    voice = voice_id(voice)
    readings(c)
    ip = os.path.join(out, "index.html")
    html = open(ip, encoding="utf-8").read()
    html = re.sub(r'\s*<audio id="nar-[^>]*></audio>', "", html)
    slots = scenes(html)
    texts, keyof, shorts, extra, merged = plan(c, slots)
    vdir = os.path.join(out, "assets", "voice")
    os.makedirs(vdir, exist_ok=True)
    clips, report, voiced = [], [], []
    for i, (sid, f, st, du) in enumerate(slots):
        sec = keyof(f)
        if sec not in texts:
            continue
        nxt = slots[i + 1][2] if i + 1 < len(slots) else st + du
        start = st + (0.75 if st == 0 else lead)
        avail = max(1.0, nxt + 0.25 - start - tail)  # may run into the cross-fade, never past it
        core = len(sentences(speak(texts[sec])))
        source = texts[sec] + (" " + extra[sec] if extra.get(sec) else "")
        in_time = told_in_time(out, f, st, start, start + avail, source, c)
        parts = by_result(out, f, st, start, start + avail, in_time, c, voice) if in_time else None
        got = None if parts else fit(source, avail, voice, core, fastest="+12%")
        if got and got[0] == spoken(source) and (section_of(f) in ("proof", "process") or scene_key(f) == "journey"):
            parts = by_result(out, f, st, start, start + avail, source, c, voice)
        for k, (a, t, mp3, dur, rate, wrote) in enumerate(parts or []):
            clip = f"{sid}.{k + 1}" if k else sid
            shutil.copyfile(mp3, os.path.join(vdir, clip + ".mp3"))
            clips.append(f'      <audio id="nar-{clip.replace(".", "-")}" class="clip" src="assets/voice/{clip}.mp3" data-start="{a:.2f}" data-duration="{dur:.2f}" '
                         f'data-track-index="{20 + len(clips) % 2}" data-volume="1"></audio>')
            voiced.append((a, dur, caption_text(wrote, t), clip))
            report.append(f"{clip} [{sec}] {a:.1f}s +{dur:.1f}s rate {rate}: {t}")
        if parts:
            continue
        # a shorter line at a natural pace beats the full one sped up. The hook's stand-ins are its headline, then the bare
        # name: only the headline is said calmly in its place (a hook of the name alone is too thin to open on)
        calm = [] if got else shorts.get(sec, [])[:1 if sec == "hook" else None]
        for alt in calm:  # a shorter line at a natural pace beats the full one at +18 %
            got = fit(alt, avail, voice, fastest="+6%")
            if got:
                source = alt
                break
        if not got:
            got = fit(source, avail, voice, core)  # no short line fits calmly: the full line as fast as it must go
        for alt in ([] if got else shorts.get(sec, [])):  # too long even spoken faster: a shorter line beats a silent scene
            got = fit(alt, avail, voice)
            if got:
                source = alt
                break
        if not got:
            report.append(f"{sid}: no fit ({avail:.1f}s)")
            continue
        if not got[0].startswith(spoken(texts[sec])):  # cut: a merged section's stand-in in place of its dropped sentence
            # then the section's own second sentence(s) (auto_extra): a stand-in half the scene long left the rest silent
            more = written_sentences(extra[sec]) if extra.get(sec) and source != texts[sec] + " " + extra[sec] else []
            got, source = fill(got, source, avail, voice, [a for m in merged.get(sec, []) for a in shorts.get(m, [])]
                               + [" ".join(more[:k]) for k in range(len(more), 0, -1)])
        got = settle(got, avail, voice)
        t, mp3, dur, rate = got
        # what is still left over is split: a little more breath before the line (at most 0.3 s), the rest after it
        shift = min(0.3, max(0.0, avail - dur) * 0.25)
        start, avail = start + shift, avail - shift
        name = f"{sid}.mp3"
        with open(mp3, "rb") as a, open(os.path.join(vdir, name), "wb") as b:
            b.write(a.read())
        clips.append(f'      <audio id="nar-{sid}" class="clip" src="assets/voice/{name}" data-start="{start:.2f}" data-duration="{dur:.2f}" '
                     f'data-track-index="{20 + len(clips) % 2}" data-volume="1"></audio>')
        voiced.append((start, dur, caption_text(source, t), sid))  # captions in written form; narration.txt keeps what was said
        report.append(f"{sid} [{sec}] {start:.1f}s +{dur:.1f}s/{avail:.1f}s rate {rate}{'' if t.startswith(spoken(texts[sec])) else ' (shortened)'}: {t}")
    block = "\n".join(clips)
    if AUDIO_MARK in html:
        html = html.replace(AUDIO_MARK, block + "\n" + AUDIO_MARK, 1)
    elif clips:  # an older build without the mark: close the voice clips into the main composition instead
        html, k = re.subn(r'(\n\s*</div>\s*\n\s*<script>)', lambda m: "\n" + block + m.group(1), html, count=1)
        if not k:
            raise RuntimeError("index.html: no place to mount the narration clips")
    open(ip, "w", encoding="utf-8").write(html)
    open(os.path.join(out, "narration.txt"), "w", encoding="utf-8").write("\n".join([f"voice: {voice}"] + report) + "\n")
    if captions:  # burned-in captions of exactly what was voiced, and narration.srt
        import captions as cap
        json.dump(voiced, open(os.path.join(out, "captions.json"), "w", encoding="utf-8"), ensure_ascii=False)  # for retime()
        report.append(f"captions: {cap.mount(out, voiced)} cues")
    return report


def check(paths, voice=VOICE, lead=0.6, tail=0.7):
    """Dry run for template S contents (no build needed): voice each scene line and report the ones that would be sped up
    past +6 % or cut. Fills the voice cache, so the later render reuses the clips. Returns the number of cut lines."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_sig
    voice = voice_id(voice)
    cut = 0
    for p in paths:
        c = json.load(open(p, encoding="utf-8"))
        readings(c)
        if not c.get("signature"):
            print(os.path.basename(p), "- no signature (S only)")
            continue
        slots, _ = build_sig.slots_for(c)
        texts = sig_script(c)
        for i, (sid, f, st, du) in enumerate(slots):
            key = scene_key(f + ".html")  # slots name the composition without its extension
            if key not in texts:
                continue
            nxt = slots[i + 1][2] if i + 1 < len(slots) else st + du
            start = st + (0.75 if st == 0 else lead)
            avail = max(1.0, nxt + 0.25 - start - tail)
            got = fit(texts[key], avail, voice)
            if not got:
                print(f"{os.path.basename(p)[:3]} {key:9s} NO FIT in {avail:.1f}s")
                cut += 1
                continue
            t, _, dur, rate = got
            shortened = t != spoken(texts[key])
            cut += shortened
            flag = "  <-- cut: shorten the line" if shortened else ("  <-- sped up " + rate if rate not in ("+0%", "+6%") else "")
            print(f"{os.path.basename(p)[:3]} {key:9s} {dur:4.1f}/{avail:4.1f}s {rate}{flag}")
    return cut


def check_captions(paths, lead=0.6, tail=0.7):
    """Dry run of the captions-only track for template S contents (no voice, no build): report each scene line that is too
    long to read in its scene (trailing sentences dropped, or no caption at all). Returns the number of such lines."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_sig
    cut = 0
    for p in paths:
        c = json.load(open(p, encoding="utf-8"))
        if not c.get("signature"):
            print(os.path.basename(p), "- no signature (S only)")
            continue
        slots, _ = build_sig.slots_for(c)
        texts = sig_script(c)
        for i, (sid, f, st, du) in enumerate(slots):
            key = scene_key(f + ".html")
            if key not in texts:
                continue
            nxt = slots[i + 1][2] if i + 1 < len(slots) else st + du
            start = st + (0.75 if st == 0 else lead)
            avail = max(1.0, nxt + 0.25 - start - tail)
            whole = " ".join(written_sentences(texts[key]))
            shown = _readable(texts[key], None, avail)
            need = _letters(whole) / READ_CPS
            if not shown:
                print(f"{os.path.basename(p)[:3]} {key:9s} NO FIT: {need:4.1f}s of reading in {avail:.1f}s")
                cut += 1
            elif _letters(shown) < _letters(whole):
                print(f"{os.path.basename(p)[:3]} {key:9s} {need:4.1f}/{avail:4.1f}s  <-- cut: shorten the line")
                cut += 1
            else:
                print(f"{os.path.basename(p)[:3]} {key:9s} {need:4.1f}/{avail:4.1f}s")
    return cut


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = sys.argv[1:]
    if a and a[0] == "--check-captions":  # python -I tools/narration.py --check-captions data/content/<file>.json [...]
        sys.exit(1 if check_captions([x for x in a[1:] if x.endswith(".json")]) else 0)
    if a and a[0] == "--subtitle":  # python -I tools/narration.py --subtitle <project dir> <content.json>: captions only
        for line in subtitle(a[1], json.load(open(a[2], encoding="utf-8"))):
            print(line)
        sys.exit(0)
    try:
        v = check_voice(a[a.index("--voice") + 1] if "--voice" in a else VOICE)
    except ValueError as e:
        sys.exit(f"narration: {e}")
    v, note = ready(v)  # Supertonic that cannot run here: the edge voice of the same sex
    if note:
        print(f"NOTE {note}")
    if a and a[0] == "--check":  # python -I tools/narration.py --check data/content/<file>.json [...]
        sys.exit(1 if check([x for x in a[1:] if x.endswith(".json")], v) else 0)
    for line in narrate(a[0], json.load(open(a[1], encoding="utf-8")), v, captions="--no-captions" not in a):
        print(line)
