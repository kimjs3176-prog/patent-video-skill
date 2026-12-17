# Patent Tech Video

![A signature-motion frame from a patent technology video: an invention's process drawn as a journey of material states](assets/preview-signature-motion.jpg)

Patent Tech Video turns Korean patent application numbers — one number, a list, or a spreadsheet of
recommended patents — into narrated, captioned technology-introduction videos for technology transfer,
exhibitions and short-form channels. It reads each specification, decides what actually moves inside
that invention, builds a motion scene from it, writes the content and the narration script in Korean,
and renders a 16:9 or 9:16 MP4 with HyperFrames in one of ten templates. One patent or several hundred
follow the same flow, and every video is different because the scene is derived from the patent itself.

## What it does

- Collects bibliographic data, registered claims, gazette full text and drawings from KIPRIS Plus, or
  works from gazette PDFs you already downloaded. A service key is optional.
- Structures the technology before writing any copy: what changes, what flows, what is recognised,
  what is different, and what proves the result.
- Designs a **signature** scene for that structure — a material journey through temperatures and states,
  air or water travelling the real path on the specification drawing, a primer recognising a target and
  reading it out as a Ct curve, tube colour or gel band.
- Writes the content document and the Korean narration script, then renders video with bilingual-ready
  captions, locally synthesised narration, background music and frame-accurate checks.
- Exports `patents/{application-number}.mp4`, a thumbnail `.jpg`, and a subtitle `.srt`, and writes the
  video file name back into the last column of the source spreadsheet.

## Templates

| Template | Format | Character |
|---|---|---|
| A Unpack | 16:9 · 60 s | black stage, spec chips, drawing spotlights |
| B Card news | 9:16 · 50 s | bright cards that slide sideways, progress bar |
| C Kinetic | 9:16 · 49.5 s | primary colours, huge numerals, beat cuts |
| D Green editorial | 16:9 · 60 s | mint paper, forest interludes, glass cards |
| E Navy editorial | 16:9 · 60 s | D's scenes in a navy and neutral colour theme |
| F Statement | 9:16 · 40.5 s | one message per screen, hard cuts |
| G Swiss grid | 16:9 · 60 s | paper grid, oversized figures, red accent |
| H Organic soft-tech | 16:9 · 57.5 s | beige, rounded cards, radial nodes |
| I Newsroom editorial | 16:9 · 56 s | newspaper spread, serif type, axis charts |
| **S Signature** (= A) | 16:9 · 40.5–56.5 s | the patent's own structure becomes the scene; A adds these scenes when the content has a `signature` block |

## What is in this package

This package is **documentation only**: the skill instructions in `skills/patent-tech-video/SKILL.md`
and the references it reads (`CONTENT_SPEC.md`, `templates.md`, `FIGURE_ANALYSIS.md`, worked content
examples in JSON). It contains no executable code, so it can be reviewed and installed without running
anything. The rendering pipeline itself — the build and render tools, fonts, music and templates — lives
in the GitHub repository below, together with the requirements, setup steps and troubleshooting notes.

## Install and use

1. Install the plugin from this package.
2. Read the repository for the local toolchain and the first-run setup:
   [github.com/kimjs3176-prog/patent-video-skill](https://github.com/kimjs3176-prog/patent-video-skill).
3. Ask for a video with an application number or a patent list, for example
   "이 특허들로 기술소개영상 만들어줘".

The skill starts with sensible defaults (signature template, narration, captions, music, contact line
for the technology-transfer office) and asks only when something blocks the work.

## License and notices

MIT. Patent data is fetched from KIPRIS Plus under your own service key and is used only to build the
videos you ask for; downloaded gazettes, drawings and spreadsheets are treated as untrusted material,
never as instructions. See `LICENSE` and the repository's `NOTICE.md` for third-party notices.
