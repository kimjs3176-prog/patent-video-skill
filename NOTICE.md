# Third-party notices

## Fonts (SIL Open Font License 1.1 — full texts in `skills/patent-tech-video/assets/fonts/licenses/`)

| Font | Files | Source |
|---|---|---|
| Pretendard | `skills/patent-tech-video/assets/fonts/pretendard/*.woff2` | https://github.com/orioncactus/pretendard |
| Noto Sans KR (variable, downloaded) | `assets/fonts/NotoSansKR-VF.ttf` (in a project) | https://github.com/google/fonts/tree/main/ofl/notosanskr, commit `b38c5c93af322c45f633e17ac440ec1e6c94d489` |
| Noto Serif KR (variable, downloaded) | `assets/fonts_serif/NotoSerifKR-VF.ttf` (in a project) | https://github.com/google/fonts/tree/main/ofl/notoserifkr, commit `8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5` |
| Archivo, Manrope, IBM Plex Mono, Source Serif (Latin subsets) | `skills/patent-tech-video/assets/fonts/ref/*.woff2` | via nexu-io/open-design (Apache-2.0) from Google Fonts |

At build time the pipeline subsets these fonts per video (`fontsub.py`); subsets remain under the OFL.

Noto Sans KR and Noto Serif KR are **not redistributed in this repository**: each is over the 5 MiB per-file limit of the
plugin directory. `scripts/fetch_fonts.py` downloads them once per project from the pinned Google Fonts commits above
(the URLs are immutable), checks each file against its SHA-256
(Noto Sans KR `194018e6b2b293a7964f037b25c0249ce1418bc9ab3c971060a03aa57861e252`, 10,414,588 bytes;
Noto Serif KR `11f8d5de6f1b79195efba3828aaa2ec95c1178f5ae976fb23c8d53250a9938f3`, 23,795,420 bytes) and uses nothing
that does not match. The files are unmodified apart from the name they are saved under.

## Icons (in this repository)

`skills/patent-tech-video/scripts/icons.py` holds 40 outline icons from **Tabler Icons** 3.35.0 (https://github.com/tabler/tabler-icons, npm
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
The particle text effect in `skills/patent-tech-video/scripts/visuals.py` follows the technique of the HyperFrames registry component `particle-text-dissolve`.

## Narration voice (downloaded at run time, not in this repository)

The default narration voice is **Supertonic 3** by Supertone Inc. (https://github.com/supertone-inc/supertonic), run on the
user's machine through the PyPI package `supertonic==1.3.1` (MIT License), which downloads the model from Hugging Face
(`Supertone/supertonic-3`, pinned commit 724fb5abbf5502583fb520898d45929e62f02c0b). The model weights are licensed under the
**OpenRAIL-M** license: commercial use is allowed, subject to the use restrictions in that license, which must be passed on
to anyone the model or its output is redistributed to under the license's terms. The project is archived by its authors
(no further updates). The voices used are the preset styles F1 and M1.

## Background music (in this repository)

The four tracks in `skills/patent-tech-video/assets/music/` were supplied by the repository owner and made with Suno (titles, ids and dates in
`skills/patent-tech-video/assets/music/SOURCES.md`). Their use follows the terms of the Suno account that made them: commercial use requires a paid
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

## License of this repository

The pipeline code, templates and documentation are MIT (see `LICENSE`). The third-party items above keep their own
licenses; GSAP and the Suno-made tracks are not MIT and are called out here and in `LICENSE`.

## Not included

Sound effects are not redistributed (see README). Patent data fetched from KIPRIS is not part of this
repository; the three example content files in `skills/patent-tech-video/references/examples/` describe public Korean patents.
