# Third-party notices

## Fonts (SIL Open Font License 1.1 — full texts in `assets/fonts/licenses/`)

| Font | Files | Source |
|---|---|---|
| Pretendard | `assets/fonts/pretendard/*.woff2` | https://github.com/orioncactus/pretendard |
| Noto Sans KR (variable) | `assets/fonts/NotoSansKR-VF.ttf` | https://github.com/google/fonts/tree/main/ofl/notosanskr |
| Noto Serif KR (variable) | `assets/fonts_serif/NotoSerifKR-VF.ttf` | https://github.com/google/fonts/tree/main/ofl/notoserifkr |
| Archivo, Manrope, IBM Plex Mono, Source Serif (Latin subsets) | `assets/fonts/ref/*.woff2` | via nexu-io/open-design (Apache-2.0) from Google Fonts |

At build time the pipeline subsets these fonts per video (`fontsub.py`); subsets remain under the OFL.

## Icons (in this repository)

`scripts/icons.py` holds 40 outline icons from **Tabler Icons** 3.35.0 (https://github.com/tabler/tabler-icons, npm
`@tabler/icons@3.35.0`, integrity sha512-yYXe+gJ56xlZFiXwV9zVoe3FWCGuZ/D7/G4ZIlDtGxSx5CGQK110wrnT29gUj52kEZoxqF7oURTk97GQxELOFQ==),
path data unchanged, each icon's paths joined into one and given a soft fill under its closed shapes.

MIT License — Copyright (c) 2020-2025 Paweł Kuna. Permission is hereby granted, free of charge, to any person obtaining a
copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction,
including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The
above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE,
ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Design references

Templates G, H and I adapt the visual language of HyperFrames registry examples (swiss-grid, pentagram-stat, takram-organic,
nyt-graph, data-chart-nyt) as distributed in nexu-io/open-design (Apache-2.0). No source files from those templates are included.
The particle text effect in `visuals.py` follows the technique of the HyperFrames registry component `particle-text-dissolve`.

## Narration voice (downloaded at run time, not in this repository)

The default narration voice is **Supertonic 3** by Supertone Inc. (https://github.com/supertone-inc/supertonic), run on the
user's machine through the PyPI package `supertonic==1.3.1` (MIT License), which downloads the model from Hugging Face
(`Supertone/supertonic-3`, pinned commit 724fb5abbf5502583fb520898d45929e62f02c0b). The model weights are licensed under the
**OpenRAIL-M** license: commercial use is allowed, subject to the use restrictions in that license, which must be passed on
to anyone the model or its output is redistributed to under the license's terms. The project is archived by its authors
(no further updates). The voices used are the preset styles F1 and M1.

## Background music (in this repository)

The four tracks in `assets/music/` were supplied by the repository owner and made with Suno (titles, ids and dates in
`assets/music/SOURCES.md`). Their use follows the terms of the Suno account that made them: commercial use requires a paid
Suno plan at the time of creation. Replace the files if that does not hold.

## Pronunciation check (installed by requirements.txt, not redistributed)

| Component | Version | License | Use |
|---|---|---|---|
| faster-whisper (SYSTRAN) | 1.2.1 | MIT | speech recognition for `scripts/pronounce.py` |
| Whisper "small" model (OpenAI, CTranslate2 conversion by SYSTRAN) | faster-whisper-small | MIT | downloaded once to the Hugging Face cache on first use |

## GSAP (in this repository)

| Library | Version | License | Use |
|---|---|---|---|
| GSAP | 3.15.1 | GreenSock standard "no charge" license (https://gsap.com/standard-license) | scene timelines |

`assets/vendor/gsap.min.js` is the unmodified `dist/gsap.min.js` of the npm package gsap@3.15.1 (identical to the jsDelivr
file), SHA-256 `3d1bea374ab1b703cc5c4105358eec63c4465efdc573931dc116e34a0a190c1b`; its copyright header is kept. Each built
video loads this copy; only when it is missing or changed does a video load the same version from jsDelivr, with an
integrity hash (`scripts/gsapjs.py`).

## Render check method

`scripts/framecheck.py` (blank, low-contrast and frozen scenes in a render) follows the method and thresholds of the strip
check in ReelForge (https://github.com/gongnyang/reelforge, `scripts/gallery-verify.mjs`, Copyright 2026 gongnyang,
Apache-2.0). No ReelForge code is included; the check is written anew in Python.

## Not included

Sound effects are not redistributed (see README). Patent data fetched from KIPRIS is not part of this
repository; the three example content files in `references/examples/` describe public Korean patents.
