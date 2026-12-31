# Third-party notices

## Fonts (SIL Open Font License 1.1 — full texts in `toolkit/assets/fonts/licenses/`)

| Font | Files | Source |
|---|---|---|
| Pretendard | `toolkit/assets/fonts/pretendard/*.woff2` | https://github.com/orioncactus/pretendard |
| Noto Sans KR (variable, downloaded) | `assets/fonts/NotoSansKR-VF.ttf` (in a project) | https://github.com/google/fonts/tree/main/ofl/notosanskr, commit `b38c5c93af322c45f633e17ac440ec1e6c94d489` |
| Noto Serif KR (variable, downloaded) | `assets/fonts_serif/NotoSerifKR-VF.ttf` (in a project) | https://github.com/google/fonts/tree/main/ofl/notoserifkr, commit `8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5` |
| Archivo, Manrope, IBM Plex Mono, Source Serif (Latin subsets) | `toolkit/assets/fonts/ref/*.woff2` | via nexu-io/open-design (Apache-2.0) from Google Fonts |

At build time the pipeline subsets these fonts per video (`fontsub.py`); subsets remain under the OFL.

Noto Sans KR and Noto Serif KR are **not redistributed in this repository**: each is over 5 MiB. `scripts/fetch_fonts.py` downloads them once per project from the pinned Google Fonts commits above
(the URLs are immutable), checks each file against its SHA-256
(Noto Sans KR `194018e6b2b293a7964f037b25c0249ce1418bc9ab3c971060a03aa57861e252`, 10,414,588 bytes;
Noto Serif KR `11f8d5de6f1b79195efba3828aaa2ec95c1178f5ae976fb23c8d53250a9938f3`, 23,795,420 bytes) and uses nothing
that does not match. The files are unmodified apart from the name they are saved under.

## Icons (in this repository)

`toolkit/scripts/icons.py` holds 71 outline icons from **Tabler Icons** 3.35.0 (https://github.com/tabler/tabler-icons, npm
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
The particle text effect in `toolkit/scripts/visuals.py` follows the technique of the HyperFrames registry component `particle-text-dissolve`.

## Narration voice (optional, off by default; downloaded at run time, not in this repository)

Videos carry captions only unless the user turns on the toolkit's optional voice-over (`produce.py --narrate`).
Its default voice is **Supertonic 3** by Supertone Inc. (https://github.com/supertone-inc/supertonic), run on the
user's machine through the PyPI package `supertonic==1.3.1` (MIT License), which downloads the model from Hugging Face
(`Supertone/supertonic-3`, pinned commit 724fb5abbf5502583fb520898d45929e62f02c0b). The model weights are licensed under the
**OpenRAIL-M** license: commercial use is allowed, subject to the use restrictions in that license, which must be passed on
to anyone the model or its output is redistributed to under the license's terms. The project is archived by its authors
(no further updates). The voices used are the preset styles F1 and M1.

## Pronunciation check (optional, with `--narrate` only; installed by requirements.txt, not redistributed)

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

## three.js and the 3D data (templates L, M, N)

| Item | Version | License | Use |
|---|---|---|---|
| three.js | 0.188.0 | MIT (Copyright 2010-2026 Three.js Authors) | draws the 3D scenes of templates L, M and N inside the page |

`assets/vendor/three.iife.min.js` is `build/three.module.js` of the npm package three@0.188.0 bundled into one file with
esbuild 0.25.5 (`--bundle --format=iife --global-name=THREE --minify --legal-comments=inline`), SHA-256
`6893bc0cf9e1ad3ecfc6daf9194c5edd7d65fd28d492dae85f03d55b973277be`; its licence comment is kept.

`assets/vendor/s3d.js`, `flow.js` and `props.js` are this repository's own work (MIT). `flow.js` is the output of
`toolkit/3d-src/cpp/flow.cpp` (compiled with g++), `props.js` of `toolkit/3d-src/blender/props.py` (run with Blender's
Python module `bpy` 5.3.1). Blender (GPL) and g++ are tools used to make these data files; no part of either is
distributed, and the meshes are generated from the script, not taken from any asset library.

## Render check method

`scripts/framecheck.py` (blank, low-contrast and frozen scenes in a render) follows the method and thresholds of the strip
check in ReelForge (https://github.com/gongnyang/reelforge, `scripts/gallery-verify.mjs`, Copyright 2026 gongnyang,
Apache-2.0). No ReelForge code is included; the check is written anew in Python.

## License of this repository

The pipeline code, templates and documentation are MIT (see `LICENSE`). The third-party items above keep their own
licenses; GSAP is not MIT and is called out here and in `LICENSE`.

## Not included

Sound effects are not redistributed (see README); the videos carry no background music. Patent data fetched from KIPRIS is not part of this
repository; the three example content files in `plugin/skills/patent-tech-video/references/examples/` describe public Korean patents.
