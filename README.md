<p align="center">
  <img src="docs/assets/banner.jpg" alt="patent-tech-video — 특허 한 건이 60초 기술소개영상으로" width="100%">
</p>

<p align="center">
  <strong>출원번호만 주면, 명세서 수집부터 자막이 들어간 MP4까지 만드는 Claude Code · Codex(GPT) 스킬</strong>
</p>

<p align="center">
  <img alt="Claude Code skill" src="https://img.shields.io/badge/Claude_Code-skill-d97757">
  <img alt="Codex plugin" src="https://img.shields.io/badge/Codex-plugin-10a37f">
  <img alt="HyperFrames 0.10.58" src="https://img.shields.io/badge/HyperFrames-0.10.58-111111">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776ab">
  <img alt="Node.js 22.19+" src="https://img.shields.io/badge/Node.js-22.19%2B-5fa04e">
  <img alt="Templates" src="https://img.shields.io/badge/templates-11-ff9f43">
  <img alt="Formats" src="https://img.shields.io/badge/16%3A9_%C2%B7_9%3A16-mp4-7c5cff">
  <img alt="Captions" src="https://img.shields.io/badge/captions-%ED%95%9C%EA%B5%AD%EC%96%B4-2ea44f">
</p>

<p align="center">
  <a href="#빠른-시작">빠른 시작</a> ·
  <a href="#작동-방식">작동 방식</a> ·
  <a href="#템플릿">템플릿</a> ·
  <a href="#시그니처-템플릿-s">시그니처 S</a> ·
  <a href="#툴킷-설치">설치</a> ·
  <a href="plugin/skills/patent-tech-video/SKILL.md">SKILL.md</a>
</p>

---

**patent-tech-video**는 특허 목록(출원번호·엑셀)을 받아 KIPRIS Plus API로 명세서·청구항·도면을 모으고,
**특허마다 그 기술이 실제로 움직이는 구조를 뽑아** 모션그래픽으로 설계한 뒤, HyperFrames로 자막이 들어간 MP4를 만드는 스킬입니다.
한 건이든 수백 건이든 같은 흐름이고, 키가 없어도 끝까지 동작합니다.

> **English** — A plugin for Claude Code and OpenAI Codex (`plugin/`) plus an open-source toolkit (`toolkit/`) for Korean patent technology-introduction videos. Give it application numbers or an
> Excel list: it fetches bibliographic data, registered claims, gazette text and drawings from KIPRIS Plus (or a PDF you
> already downloaded), reads each specification to choose the motion that fits that invention, writes the content and the
> caption script, and renders a captioned 16:9 or 9:16 MP4 with HyperFrames in one of eleven templates. By default a video has
> no voice: the script is burned in as captions timed over each scene (plus an .srt), and a frame check flags only the scenes
> a person should watch. Needs Node.js 22.19+, ffmpeg and Python 3.10+. Patent data goes to kipris.or.kr only; the script
> never leaves the machine. An optional voice-over (`--narrate`) is available in the toolkit only.
> Code MIT; third-party notices in [NOTICE.md](NOTICE.md).

```
patents/1020190145266.mp4   ← 영상(16:9 또는 9:16)
patents/1020190145266.jpg   ← 썸네일
patents/1020190145266.srt   ← 자막
```

## 왜 이 스킬인가

| 기술소개영상을 만들 때의 문제 | 보통의 방법 | 이 스킬 |
|---|---|---|
| 특허마다 영상이 비슷해 보인다 | 같은 템플릿에 문구만 교체 | 특허의 구조(재료 여정·매질 흐름·서열 판독·청구항)를 먼저 뽑아 **장면 자체를 바꾼다** |
| 수치가 명세서와 어긋난다 | 사람이 옮겨 적음 | 명세서 수치를 그대로 쓰고 `validate.py`가 형식·글자 수·구조를, `storycheck.py`가 명세서 글과 대조해 없는 수치·배수·과장 표현을 검사 |
| 도면이 정지 화면으로만 지나간다 | 도면 이미지 한 장 | 선 도면을 펜으로 그리듯 그린 뒤 **도면 부호 위치에 표식** |
| 자막 제작이 따로 든다 | 수동 자막 | 대본을 장면마다 읽을 시간에 맞춰 자막 상자로 굽고 `.srt`도 자동 생성 |
| 수백 건을 만들기 어렵다 | 한 편씩 편집 | 순번 구간 단위 일괄 제작, 재실행 시 바뀐 것만 다시 렌더(스킬이 업데이트되면 기존 영상도 새 버전으로) |
| 품질을 한 편씩 확인하기 어렵다 | 전부 재생해 봄 | 화면 검사(`FRAME`)·자막 검사(`NO-FIT`)가 확인할 장면만 알려 줌 |

## 주요 기능

- **특허마다 다른 모션** — "무엇이 바뀌나·흐르나·알아보나"를 먼저 뽑아(특징 구조화) 시그니처 템플릿 S의 장면으로 만듭니다.
- **템플릿 14종** — A~N(S는 A의 시그니처 장면. L·M·N은 three.js 3D). 같은 콘텐츠 JSON 하나로 16:9·9:16을 모두 뽑습니다.
- **도면마다 공보의 실제 이름** — "도 7 · 광검출기의 확대사시도"처럼 공보의 도면 설명에서 번호와 이름을 읽어 붙이고(`figtext.py`), 구조도·사진을 시험 그래프보다 먼저 크게 보여 줍니다. 번호가 확실하지 않으면 쪽수만 적습니다.
- **도면을 그래픽으로** — 흑백 선 도면은 선을 자동으로 뽑아 그려 내고(`figtrace.py`), "부호의 설명" 대조표와 측정 격자(`figmap.py`)로 부품 위치에 표식을 찍습니다.
- **장면에 맞춘 자막 분량** — 자막은 장면이 시작하고 약 0.6초 뒤 나와 다음 장면 직전까지 머뭅니다. 그 시간에 읽을 수 있는 만큼(공백 제외 초당 약 9자)만 앞 문장부터 남기고, 첫 문장도 안 되면 콘텐츠로 만든 짧은 문장으로 바꿉니다. 그마저 안 되는 장면만 `NO-FIT`으로 알려 줍니다. `narration.py --check-captions`로 빌드 없이 미리 확인합니다.
- **템플릿 자동 선별** — 장치·서열은 A, 동물·음식은 J, 화장품·건강은 H, 데이터·드론은 E, 토양·재배는 D, 수치 공정은 G, 신품종·분석은 I처럼 특허 내용을 보고 고릅니다. 직접 정할 수도 있습니다.
- **묻지 않고 기본값으로** — 템플릿·자막·문의처는 기본값으로 바로 시작하고(한 줄로 알림), 대상이나 KIPRIS 키처럼 진행이 막힐 때만 묻습니다. 정한 값은 `brief.json`에 남아 이후 실행의 기본값이 됩니다.
- **렌더 결과 검사** — 렌더된 파일의 해상도·길이·오디오·디코딩을 확인하고, 나레이션 영상의 음량을 -14 LUFS로 맞추며, 완성 영상의 소리를 받아써 잘리거나 빠진 나레이션 줄을 알려 줍니다(결과는 `<영상>.rendercheck.txt`).
- **화면 검사** — 렌더된 영상을 장면별로 살펴 빈 화면, 대비가 너무 낮은 화면, 등장 뒤 멈춰 버린 화면을 `FRAME`으로 알려 줍니다(렌더는 막지 않음, 결과는 `<영상>.framecheck.txt`).
- **자막 기본 포함** — 화면 아래에서 조금 띄운 둥근 배경 상자에 대본을 쓴 그대로 자막으로 굽고(장면은 그만큼 위로 올라가 겹치지 않음) `.srt`도 함께 냅니다. 숫자·단위는 화면과 같은 표기("약 50배", "80~100℃")이고, 줄은 "낮출 수 있는"처럼 의존명사를 떼지 않고 나눕니다. 영상에 음성 해설은 넣지 않습니다(툴킷의 선택 기능 [음성 나레이션](#선택-음성-나레이션)은 따로 켤 때만).
- **세로 영상 화면 맞춤** — 9:16(B·C·F)은 장면마다 내용을 실제로 재어 화면 가운데로 옮기고 여유가 있으면 최대 1.3배 키워, 아래 절반이 비지 않게 합니다(배경과 장식은 그대로).
- **엔딩 문구** — 기술이전 문의처·면책 문구는 `branding.json`, 특허권자는 공보의 (73) 특허권자(공개공보는 (71) 출원인)를 씁니다.
- **키 없이도 끝까지** — KIPRIS 키가 없으면 공보 PDF를 받아 `kipris.py --pdf`로 씁니다.


- 제작·필수 검사·내보내기 실패가 하나라도 있으면 배치는 나머지를 처리하되 종료 코드 **1**을 반환합니다. 발음·시각 경고는 별도 검토 항목입니다.
- 내보낼 MP4·JPG·SRT를 먼저 준비하고, 교체 중 오류가 나면 기존 묶음을 복원합니다. 자막 없는 영상으로 바꿀 때만 새 묶음에 SRT가 없습니다. 예전 렌더에 새 검증 기록이 없으면 재렌더가 필요합니다.
- 강제 종료 또는 복원 자체가 실패해 `patents/.<출원번호>.delivery-lock/`가 남으면 해당 출원번호의 재내보내기를 중단합니다. 실행 중인 프로세스가 없는지 먼저 확인하고, `transaction.json`의 원래 이름과 `previous-*` 사본을 확인해 복구한 뒤 잠금을 정리하세요.

## 빠른 시작

**1. 설치** — 쓰는 곳에 맞는 한 가지만 하면 됩니다. 작업 지침과 영상 제작 툴킷(파이썬 스크립트·템플릿·폰트)이 함께 설치됩니다.

| 쓰는 곳 | 방법 |
|---|---|
| **터미널에서 한 줄로** (Claude Code 2.1.292 이상) | 아래 첫 번째 명령 |
| **Claude Code 대화창에서 한 줄로** (2.1.275 이상) | 아래 두 번째 명령 |
| **Claude 데스크톱 Cowork** | Customize → Plugins → **Add marketplace**에 `kimjs3176-prog/patent-video-skill` 입력 → Discover에서 **Patent Tech Video** 설치 |
| **OpenAI Codex · ChatGPT** | [GPT에서 쓰기](#gptcodexchatgpt에서-쓰기) |
| **웹의 Claude Code** (클라우드 세션) | [claude.ai/customize/plugins](https://claude.ai/customize/plugins)에서 같은 주소로 마켓플레이스를 추가하고 설치한 뒤 **새 세션** 시작. 내 컴퓨터에 설치한 플러그인은 클라우드 세션에 나타나지 않습니다 |

```bash
claude plugin install patent-tech-video --marketplace kimjs3176-prog/patent-video-skill
```

```
/plugin install patent-tech-video --marketplace kimjs3176-prog/patent-video-skill
```

이전 버전에서는 `/plugin marketplace add kimjs3176-prog/patent-video-skill` 뒤에 `/plugin install patent-tech-video@patent-video-skill`을 실행합니다.

Team·Enterprise 요금제는 조직 관리자의 설정에 따라 플러그인 추가가 제한될 수 있습니다. 파일로 올려야 하면 `python toolkit/bundle_plugin.py --zip DIR`로 만든 `patent-tech-video.zip`을 Plugins 화면의 업로드로 넣습니다.

> **"커스텀 커넥터 추가"와는 다릅니다.** 커스텀 커넥터(Add custom connector)는 원격 MCP 서버의 주소(URL)를 넣는 기능입니다.
> 이 저장소는 MCP 서버가 아니라 플러그인이므로, 커넥터 화면에 저장소 주소를 넣지 말고 위의 **플러그인** 화면에서 추가하세요.

**2. 실행 환경 준비** — 파이썬 패키지와 Node.js 22.19+·ffmpeg를 준비합니다(처음 한 번, [툴킷 설치](#툴킷-설치)의 표).

**3. Claude Code(또는 Codex)에 맡기기** — "이 엑셀의 특허들로 기술소개영상 만들어 줘"처럼 요청하면, 스킬이 플러그인 안의 툴킷으로 프로젝트를 만든 뒤 기본값(특허 내용에 따른 템플릿 자동 선별, 자막 포함)으로 바로 시작해 한 줄로 알리고, 아래 [작동 방식](#작동-방식)대로 끝까지 진행합니다.

<details>
<summary><b>직접 명령으로 돌리기</b></summary>

```bash
python -I ~/patent-video-skill/toolkit/scripts/setup_project.py ~/patent-video-demo   # 프로젝트 만들기(툴킷 업데이트 뒤 다시 돌리면 tools/ 갱신)
cd ~/patent-video-demo
python -I tools/master_list.py "추천특허.xlsx"                     # 또는 출원번호·등록번호들
python -I -X utf8 -u tools/kipris.py --all                         # .env의 KIPRIS_API_KEY 사용
#  … data/content/<순번>-<출원번호>.json 작성 (에이전트가 CONTENT_SPEC에 따라) …
python -I -X utf8 tools/validate.py data/content/*.json
python -I -X utf8 tools/storycheck.py data/content/*.json   # 이야기·대본 점검(명세서 대조)
python -I -X utf8 tools/sigcheck.py data/content/*.json
python -I -X utf8 -u tools/produce.py                              # 템플릿은 특허마다 자동 선별 → patents/{출원번호}.mp4 · .jpg · .srt
python -I -X utf8 -u tools/produce.py 1-100                        # 순번 구간만(양 끝 포함). 다른 창에서 101-200 → 렌더러 2개
```

`produce.py`는 모르는 인자(오타 등)를 무시하지 않고 오류로 멈춥니다. 영상 한 편에 약 3.2분(렌더 167~187초 + 빌드·검사 약 27초, 4코어·16GB PC 실측)이 걸리고,
RAM 8GB 이하 PC는 렌더 worker가 1개로 고정되어 더 느립니다. `renders*/produce.log`의 RENDERED 줄에 진행(`[i/N]`)과 남은 시간이 찍힙니다.

</details>

### GPT(Codex·ChatGPT)에서 쓰기

같은 플러그인이 OpenAI Codex에도 그대로 설치됩니다(codex-cli 0.180.0에서 설치·스킬 인식 확인).

```bash
codex plugin marketplace add kimjs3176-prog/patent-video-skill
```

```bash
codex plugin add patent-tech-video@patent-video-skill
```

설치한 뒤 Codex를 새로 열고 "이 엑셀의 특허들로 기술소개영상 만들어 줘"처럼 요청합니다. 실행 환경(아래 2번)은 똑같이 필요합니다.
Codex는 기본으로 네트워크와 작업 폴더 밖 쓰기를 막으므로, 수집·렌더 명령에서 승인을 묻거나 설정이 필요합니다.
설정 방법과 도구 차이는 [references/GPT.md](plugin/skills/patent-tech-video/references/GPT.md)에 있습니다.

**ChatGPT 웹**에는 `python toolkit/bundle_plugin.py --zip DIR`로 만든 `patent-tech-video-skill.zip`을 스킬 업로드로 넣습니다(스킬 기능이 열려 있는 요금제·워크스페이스만).
ChatGPT 웹에서의 실행은 시험하지 못했습니다. 렌더링에는 Node.js·ffmpeg·네트워크가 필요하므로, 웹에서는 콘텐츠 JSON 작성까지만 하고 영상은 PC(Claude Code·Codex·직접 명령)에서 만드는 흐름으로 안내합니다.

## 작동 방식

```mermaid
flowchart LR
  A[엑셀 · 출원번호] --> B[KIPRIS 수집<br/>서지·청구항·공보·도면]
  B --> C[특징 구조화<br/>signature]
  C --> D[콘텐츠 JSON<br/>수치·대본]
  D --> E{validate<br/>sigcheck}
  E --> F[템플릿 빌드<br/>A~N · S]
  F --> G[자막<br/>장면별 대본]
  G --> H[HyperFrames<br/>check · render<br/>화면 검사]
  H --> I[patents/출원번호<br/>.mp4 · .jpg · .srt]
```

| 단계 | 하는 일 | 도구 |
|---|---|---|
| 1. 준비 | 프로젝트 폴더, 폰트·템플릿 복사, 엑셀·출원번호로 제작 순서 정리 | `setup_project.py`, `master_list.py` |
| 2. 명세 수집 | 서지·청구항·공보 전문·도면 | `kipris.py`, `extract_figs.py` |
| 3. 특징 구조화 | 한 문장 요약 + 다섯 질문 → `signature` (도면을 직접 열어 좌표를 찍음) | Claude·GPT / 서브에이전트, `sigcheck.py` |
| 4. 콘텐츠 작성 | 스토리보드(한 줄 줄거리 → 장면별 메시지) 먼저, 명세서 수치 그대로, 읽기 쉬운 문장의 자막 대본 | `validate.py`, `storycheck.py`, `narration.py --check-captions` |
| 5. 빌드·검사·렌더 | 템플릿 빌드 → (9:16) 화면 맞춤 → 자막 → HyperFrames 검사 → 렌더 → 렌더 결과 검사 → 화면 검사 → `patents/`로 내보내기 | `produce.py`, `fit916.py`, `captions.py`, `rendercheck.py`, `framecheck.py`, `export.py` |
| 6. 마무리 | 원본 엑셀 사본의 마지막 열에 영상 파일명 기재 | `annotate_lists.py` |

자세한 사용법은 [`SKILL.md`](plugin/skills/patent-tech-video/SKILL.md), 템플릿 구성과 모션 원칙은 [`references/templates.md`](plugin/skills/patent-tech-video/references/templates.md),
콘텐츠·시그니처·자막 대본 작성 규칙은 [`references/CONTENT_SPEC.md`](plugin/skills/patent-tech-video/references/CONTENT_SPEC.md)를 보세요.

## 템플릿

같은 특허(등록특허 10-2336838 팽화미 쌀맥주 제조 기술) 하나로 만든 장면입니다.

<table>
  <tr>
    <td width="50%"><b>A 언팩</b> · 16:9 · 60초<br><sub>검은 무대의 그라디언트 코드네임, 스펙 칩, 도면 스포트라이트. 발표회·전시용</sub><br><img src="docs/previews/template-a.jpg" alt="템플릿 A"></td>
    <td width="50%"><b>D 그린 에디토리얼</b> · 16:9 · 60초<br><sub>민트 종이와 숲색 인터루드, 유리 카드. 기관 홍보형</sub><br><img src="docs/previews/template-d.jpg" alt="템플릿 D"></td>
  </tr>
  <tr>
    <td><b>E 네이비 에디토리얼</b> · 16:9 · 60초<br><sub>D와 같은 장면 구성의 남색·중성 회색 테마. 키노트형</sub><br><img src="docs/previews/template-e.jpg" alt="템플릿 E"></td>
    <td><b>G 스위스 그리드</b> · 16:9 · 60초<br><sub>종이색 그리드, 큰 숫자, 빨강 한 색 강조, 파티클로 조립되는 코드네임</sub><br><img src="docs/previews/template-g.jpg" alt="템플릿 G"></td>
  </tr>
  <tr>
    <td><b>H 오가닉 소프트테크</b> · 16:9 · 57.5초<br><sub>베이지 바탕의 둥근 카드와 방사형 노드, 물결 경로 위 공정</sub><br><img src="docs/previews/template-h.jpg" alt="템플릿 H"></td>
    <td><b>I 뉴스룸 에디토리얼</b> · 16:9 · 56초<br><sub>세리프 제목, 이중 괘선, 공정 표, 도면 포토 에세이</sub><br><img src="docs/previews/template-i.jpg" alt="템플릿 I"></td>
  </tr>
  <tr>
    <td><b>J 일러스트</b> · 16:9 · 60초<br><sub>특허 분야에 맞춘 배경과 직접 그린 캐릭터·대상물이 움직이는 그림형. 쉬운 설명·일반인 대상</sub><br><img src="docs/previews/template-j.jpg" alt="템플릿 J"></td>
    <td><b>K 아이소메트릭</b> · 16:9 · 60초<br><sub>비스듬히 내려다본 블록 세계. 공정은 생산 라인, 수치는 솟아오르는 기둥. 시설·설비·유통, 공정 설명</sub><br><img src="docs/previews/template-k.jpg" alt="템플릿 K"></td>
  </tr>
  <tr>
    <td><b>L 3D 분해도</b> · 16:9 · 60초<br><sub>three.js 실제 3D. 기계가 부품으로 분해되고 이름표가 붙는다. 장치·설비 특허</sub><br><img src="docs/previews/template-l.jpg" alt="템플릿 L"></td>
    <td><b>M 3D 단면 투시</b> · 16:9 · 60초<br><sub>잘라 낸 용기 속으로 입자가 흐르며 단계마다 색이 바뀐다. 여과·건조·발효 같은 공정</sub><br><img src="docs/previews/template-m.jpg" alt="템플릿 M"></td>
  </tr>
  <tr>
    <td><b>N 3D 디오라마</b> · 16:9 · 60초<br><sub>온실·밭·축사·공장 미니어처 위에서 공정이 정거장처럼 이어진다. 재배·현장 설비</sub><br><img src="docs/previews/template-n.jpg" alt="템플릿 N"></td>
    <td><sub>L·M·N은 <code>--template</code>으로 지정할 때만 만듭니다(자동 선별 제외). 모형은 낱말로 고른 <b>개념 모형</b>이며 화면에 그렇게 적힙니다. 제작 소스(Blender·C++·three.js 묶음)는 <code>toolkit/3d-src/</code>.</sub></td>
  </tr>
</table>

**세로형 숏폼 (9:16)**

<table>
  <tr>
    <td width="33%"><b>B 카드뉴스</b> · 50초<br><sub>흰 카드가 옆으로 넘어가는 정보형</sub><br><img src="docs/previews/template-b.jpg" alt="템플릿 B"></td>
    <td width="33%"><b>C 키네틱</b> · 49.5초<br><sub>원색 면과 거대 숫자·단어로 끊어 가는 릴스형</sub><br><img src="docs/previews/template-c.jpg" alt="템플릿 C"></td>
    <td width="33%"><b>F 스테이트먼트</b> · 42.5초<br><sub>한 화면 한 메시지의 짧은 광고형</sub><br><img src="docs/previews/template-f.jpg" alt="템플릿 F"></td>
  </tr>
</table>

## 시그니처 템플릿 S (= A)

`--template A`와 `--template S`는 같은 템플릿입니다. 콘텐츠에 `signature` 블록이 있으면 아래 장면이 들어가고, 없으면 A의 8장면으로 만듭니다.

**특허의 구조가 장면이 됩니다.** 16:9 · 40.5~56.5초. 장면 수와 길이는 그 특허의 데이터(단계·부품·프라이머 수)에 맞춰 정해지고,
데이터가 있을 때만 장면이 더해집니다(공정 비교, 두 번째 도면 경로, 프로브 비교).

| 특허 | 유형 | 화면의 주인공 |
|---|---|---|
| 식품·가공·추출·발효 공정 | **journey** · 49.5~54.8초 | 재료 그림이 단계마다 바뀌고 온도 그래프가 이어짐 |
| 장치·설비·재배 시스템·센서, SW·제어 시스템 | **loop** · 44.5~54.4초 | 도면 위로 공기·물·가스·빛·전력이 실제 경로를 따라 흐름 |
| 프라이머·마커·진단 키트 | **sequence** · 49.5~56.5초 | 프라이머가 염기를 찍고 표적에 붙어 Ct 곡선·튜브 색·밴드로 판독 |
| 조성물·추출물·기능성 소재 | **formula** · 41.0~46.7초 | 성분이 비율대로 용기를 채우고 효능이 대조군 대비 막대로 |
| 품종·균주 | **lineage** · 41.0~47.3초 | 교배(분리원)에서 신품종까지 계보, 대비 품종과 형질 비교 |
| 그 밖의 모든 특허 | **claim** · 40.5~47.1초 | 독립항이 구성요소별로 조립되고 도면 위 제자리에 연결 |

<table>
  <tr>
    <td width="33%"><b>journey</b> — 재료가 바뀌는 길<br><img src="docs/previews/template-s-journey.jpg" alt="공정형"></td>
    <td width="33%"><b>loop</b> — 도면 위로 흐르는 매질<br><img src="docs/previews/template-s-loop.jpg" alt="장치형"></td>
    <td width="33%"><b>sequence</b> — 인식하고 판독한다<br><img src="docs/previews/template-s-sequence.jpg" alt="서열형"></td>
  </tr>
</table>

<details>
<summary><b>유형별 자세한 설명</b></summary>

- **공정형 (journey)** — 4~6단계마다 재료 그림이 바뀌고(침지·절단·증숙·데침·건조·로스팅·유탕·동결·발효·혼합·추출·분쇄·성형·접종·살균·코팅·포장·농축·수확·압출·굽기·발아·재배·세척·탄화·해동·광 조사·초음파 등 33종),
  명세서 온도 조건으로 그래프가 단계별로 이어지며 점이 다음 온도로 옮겨 갑니다. 마지막에 완성품이 나타납니다.
- **장치형 (loop)** — 명세서 도면에 부품을 짚고, 같은 도면 위로 매질이 실제 경로를 따라 흐릅니다.
  옆에는 청구항의 제어 루프(센서 → 제어 → 구동)나 작동 단계가 돌고, 두 번째 도면이 있으면 그 위로 경로를 따라갑니다.
- **배합형 (formula)·계통형 (lineage)** — 조성물·추출물은 성분이 명세서 비율대로 용기를 채운 뒤 효능이 대조군 대비 막대로, 품종·균주는 계보가 그려진 뒤
  형질이 대비 품종과 나란히 비교됩니다. 공정·장치·서열이 없는 특허도 시그니처로 만들 수 있습니다.
- **청구항형 (claim)** — 다른 유형이 맞지 않으면 씁니다(항원·화합물·용도 발명 등 모든 특허에 쓸 수 있는 범용 유형). 독립항이 구성요소별로 하나씩 조립되고,
  구성요소마다 선이 그어져 도면 위 그 자리에 닿습니다. 이어 특징부가 빛나며 무엇이 새로운지 보이고, 청구항 지도에서 종속항이 가지를 뻗습니다.
- **서열형 (sequence)** — 배경기술 수치로 문제를 세우고, 프라이머가 실제 염기를 한 글자씩 찍은 뒤 표적 부위로 날아가 켜집니다.
  판독은 명세서의 방식대로 Ct 증폭 곡선, 반응 튜브 색 변화, 다중 전기영동 밴드(실제 bp) 중 하나입니다.
- **미생물·균주**는 배양·발효가 핵심이면 journey, 진단 마커가 있으면 sequence, 선발된 균주 자체면 lineage를 씁니다.

</details>

## 도면 분석

장치·시스템 특허의 구성 장면(모든 템플릿 공통). 흑백 선 도면이면 선을 자동으로 뽑아 펜으로 그리듯 그리고(`figtrace.py`),
원본 도면이 떠오른 뒤 부품마다 도면 부호 표식이 목록과 같은 순서로 그 자리에 나타납니다. 부품 위치는 `figmap.py`가 만든
"부호의 설명" 대조표와 10×10 측정 격자를 보고 찍습니다([`references/FIGURE_ANALYSIS.md`](plugin/skills/patent-tech-video/references/FIGURE_ANALYSIS.md)).
사진·컬러 렌더 도면은 선 그리기 없이 원본과 표식만 나옵니다.

<p align="center"><img src="docs/previews/figure-analysis.jpg" alt="도면 분석"></p>

## 툴킷 설치

플러그인으로 설치했다면 툴킷은 이미 들어 있으니 파이썬 패키지만 설치합니다(`pip install -r <플러그인>/skills/patent-tech-video/toolkit/requirements.txt`).
플러그인 없이 쓰려면 저장소를 받습니다. 툴킷 원본은 `toolkit/`이고, 고친 뒤 `python toolkit/bundle_plugin.py`로 플러그인 사본을 맞춥니다(테스트가 어긋남을 잡습니다).

```bash
git clone https://github.com/kimjs3176-prog/patent-video-skill.git ~/patent-video-skill
python -m pip install -r ~/patent-video-skill/toolkit/requirements.txt
```

스킬이 툴킷 위치를 물으면 `~/patent-video-skill/toolkit`처럼 받은 곳을 알려 주면 됩니다. 업데이트는 그 폴더에서 `git pull` 뒤 같은 프로젝트로 다시 요청하면 됩니다.
플러그인 없이 쓰려면 `claude --plugin-dir ~/patent-video-skill/plugin`로 열거나 `plugin/skills/patent-tech-video`를 `~/.claude/skills/`에 링크합니다.


| 필요한 것 | 용도 |
|---|---|
| **Node.js 22.19+**, npx | HyperFrames 검사·렌더(`hyperframes@0.10.58`이 Node 22.19 이상을 요구) |
| **ffmpeg** (`ffprobe` 포함) | 영상 길이 측정, 썸네일, 내보내기 |
| **Python 3.10+** · `openpyxl` `pypdf` `fonttools` `brotli` `numpy` | 수집·빌드·검사 스크립트 (`requirements.txt`) |

- `setup_project.py`가 끝나면 빠진 도구를 알려 주고, `produce.py`도 시작할 때 Node 22.19+·numpy를 검사해 빌드 전에 멈춥니다.
- **한글 폰트는 저장소에 없습니다.** 두 가변 폰트(Noto Sans KR·Noto Serif KR, 합 34MB)는 크기가 커서 저장소에 넣지 않고, `setup_project.py`가 프로젝트로 처음 한 번만 내려받습니다(`toolkit/scripts/fetch_fonts.py`, Google Fonts 고정 커밋, SHA-256 확인, SIL OFL).
  내려받지 못한 곳(오프라인)에서는 `python -I tools/fetch_fonts.py .`로 다시 받고, 폰트가 없으면 `produce.py`가 렌더 전에 멈춥니다.
- 첫 검사 때 hyperframes(약 120MB)와 렌더용 Chrome(약 330MB)을 받습니다. 미리 받으려면 `npx --yes hyperframes@0.10.58 browser ensure`.
- Windows에서 출력을 파이프나 파일로 받을 때는 `python -I -X utf8 ...`으로 실행합니다(`PYTHONIOENCODING`은 `-I`가 무시합니다).

### KIPRIS 키 설정

KIPRIS Plus 서비스키(kipris.or.kr에서 발급)는 프로젝트 폴더의 `.env` 파일에 `KIPRIS_API_KEY=발급받은키` 한 줄로 직접 적습니다(환경 변수도 됨).
스킬과 Claude는 키를 묻거나 읽거나 출력하지 않습니다. `setup_project.py`가 프로젝트 `.gitignore`에 `.env`를 넣어 두므로 커밋되지 않습니다.
키가 없으면 KIPRIS 웹에서 공보 PDF를 받아 `data/raw/<출원번호>.pdf`로 두면 `kipris.py --pdf`가 전문·도면을 뽑습니다.

<details>
<summary><b>설정 — 키와 엔딩 문구</b></summary>

| 항목 | 위치 | 비고 |
|---|---|---|
| `KIPRIS_API_KEY` | 프로젝트 `.env` | [KIPRIS 키 설정](#kipris-키-설정). 없으면 공보 PDF를 받아 `kipris.py --pdf`로 추출 |
| 기술이전 문의처·면책 문구 | 프로젝트 `branding.json` | 특허마다 다르면 콘텐츠 JSON의 `branding` |
| 같은 특허를 다른 세부 구성으로 다시 | `--look new` | 기본은 같은 특허면 같은 모습. 세부 구성은 특허마다 저절로 달라짐 |
| 툴킷 업데이트 뒤에도 기존 영상 유지 | `--keep-renders` | 기본은 툴킷(도구·템플릿)이 바뀌면 이미 만든 영상도 다시 렌더 |
| 자막 끄기 | `--no-captions` (기본값은 `brief.json`의 `captions`) | 자막 없이 화면만 |

</details>

<details>
<summary><b>이 저장소에 없는 것</b></summary>

| 항목 | 이유 | 대신 |
|---|---|---|
| KIPRIS Plus 서비스키 | 비밀 정보 | 사용자가 프로젝트 `.env`에 직접 적음([KIPRIS 키 설정](#kipris-키-설정)) |
| 한글 폰트 2종 (Noto Sans KR·Noto Serif KR) | 크기(합 34MB) | `setup_project.py`가 내려받음(Google Fonts 고정 커밋, SHA-256 확인) |
| 효과음 | Pixabay 콘텐츠를 단독 재배포하지 않음 | HyperFrames `media-use` 스킬이 설치돼 있으면 `setup_project.py`가 자동 복사(없으면 생략) |

</details>

### 선택: 음성 나레이션

툴킷에는 대본을 한국어 음성으로 읽는 **선택 기능**이 있습니다. 기본으로 꺼져 있고(플러그인의 스킬도 쓰지 않음), 사용자가
`produce.py --narrate`(또는 `brief.json`의 `"narration": true`)로 직접 켤 때만 동작합니다. 켜면 영상 파일명에 `_nar`이 붙고 자막은 음성에 맞춰 나옵니다.

| 항목 | 내용 |
|---|---|
| 기본 음성 | 오픈 모델 Supertonic 3(`supertonic==1.3.1`, 모델 커밋 고정, OpenRAIL-M)을 이 컴퓨터에서 실행. `F1`(여성)·`M1`(남성), 첫 실행 때 모델 약 380MB. **uv**(`uvx`) 필요 |
| 다른 음성 | `--voice ko-KR-SunHiNeural` 등 edge-tts(Microsoft Edge 온라인 읽기 서비스를 비공식 사용, 대본이 외부로 전송됨. 공공 배포 전 이용 조건 확인), `--voice Kore` 등 Google Chirp 3 HD(프로젝트 `.env`의 `GOOGLE_TTS_API_KEY`, 유료) |
| 발음 검사 | `faster-whisper`(`requirements.txt`, 첫 사용 때 모델 약 480MB)로 다시 받아 적어 대본과 다르게 들리는 장면을 `PRON`으로 알림. `--no-stt`로 끔 |
| 영문 이름 읽기 | 콘텐츠의 `"say": {"DEW POT": "듀 팟"}`대로 읽고 화면·자막은 영문 그대로 |

Supertonic이 실행되지 않으면 시작할 때 알리고 같은 성별의 edge-tts 음성으로 읽습니다. `--narrate`를 주지 않으면 위 도구는 하나도 쓰지 않습니다.

**개인용 나레이션 스킬** — 나레이션을 기본으로 넣는 스킬 안내문이 `toolkit/skills/patent-tech-video-narration/`에 따로 있습니다
(공식 디렉터리에 제출하는 `plugin/`에는 들어 있지 않음). 같은 툴킷을 쓰고, 프로젝트를 만들 때 `brief.json`에 `"narration": true`를 넣어 음성을 켭니다.
Claude Code의 개인 스킬 폴더에 연결해서 씁니다.

```bash
# macOS·Linux
ln -s ~/patent-video-skill/toolkit/skills/patent-tech-video-narration ~/.claude/skills/patent-tech-video-narration
# Windows (명령 프롬프트)
mklink /J "%USERPROFILE%\.claude\skills\patent-tech-video-narration" "%USERPROFILE%\patent-video-skill\toolkit\skills\patent-tech-video-narration"
```

공개 플러그인과 함께 설치돼 있으면 요청이 어느 스킬로 갈지 섞일 수 있으니, 나레이션 영상이 필요할 때는 "나레이션 넣어서"라고 말하거나
`/patent-tech-video-narration`으로 부르세요. 연결된 폴더라서 `git pull`로 저장소를 업데이트하면 스킬도 함께 바뀝니다.

## 보안

- KIPRIS 호출은 HTTPS만 사용하고, 공보 PDF는 KIPRIS 도메인에서만 받습니다.
- 실행할 때 내려받는 것은 모두 버전이 고정되어 있습니다: 한글 폰트 2종(Google Fonts 고정 커밋, SHA-256 대조, `toolkit/scripts/fetch_fonts.py`), `hyperframes@0.10.58`, (선택 기능 음성 나레이션을 켤 때만) `supertonic==1.3.1`(모델 커밋도 고정)·`edge-tts==7.4.2`·`pip-system-certs==5.3`.
  폰트는 `raw.githubusercontent.com/google/fonts`의 고정 커밋 주소에서만 받고, 바이트가 고정 SHA-256과 다르면 쓰지 않습니다. 그 밖에 영상 렌더를 위해 HyperFrames(약 120MB)와 Chrome(약 330MB)을 npx로 받습니다.
- 콘텐츠 JSON은 모델이 제3자 문서(명세서)에서 쓴 것이므로 `validate.py`가 `<br />` 외 HTML 태그, 경로가 섞인 도면 파일명,
  형식이 맞지 않는 시그니처 데이터(좌표·서열·도면 파일)를 거부합니다.
- GSAP 3.15.1은 해시(SHA-256)를 확인한 사본(`assets/vendor/gsap.min.js`)을 영상마다 넣어 씁니다. 렌더 때 CDN에서 받지 않으므로 파일이 바뀔 위험이 없고 인터넷 없이도 렌더됩니다. 사본이 없거나 다르면 jsDelivr에서 같은 버전을 무결성 해시와 함께 받습니다.
- 기본(자막만)으로는 대본이 이 컴퓨터 밖으로 나가지 않습니다. 선택 기능 음성 나레이션의 외부 전송 여부는 [위 표](#선택-음성-나레이션)를 보세요.
- HyperFrames CLI는 기본으로 사용 통계를 PostHog에 보냅니다. 스킬이 실행하는 검사·렌더는 `HYPERFRAMES_NO_TELEMETRY=1`로 끕니다.
  `npx hyperframes`나 `npm run render`를 직접 실행할 때도 끄려면 이 환경 변수(또는 `DO_NOT_TRACK=1`)를 먼저 설정하세요.

## 테스트

자막 분량 규칙과 (선택 기능) 나레이션 읽기 규칙(숫자·단위·범위·조사·영문 이름)은 정답표로, 자막 줄나눔·자막 시점·9:16 화면 맞춤 계산·화면 검사·GSAP 해시·스킬 버전 기록은
단위 테스트로 검사합니다. 네트워크와 TTS 없이 1초 안에 끝납니다.

```bash
python -I -X utf8 -m unittest discover -s toolkit/tests
```

규칙을 의도적으로 바꿨다면 `tests/test_narration.py`의 기대값도 같은 커밋에서 고칩니다.

## 기록과 고지

- 일일 점검 결과와 외부 도구 검토 내역: [`docs/daily-check.md`](docs/daily-check.md)
- 서드파티 고지: [`NOTICE.md`](NOTICE.md). 이 저장소의 코드는 MIT 라이선스([`LICENSE`](LICENSE))입니다.
- 아이콘은 [Tabler Icons](https://github.com/tabler/tabler-icons) 3.35.0(MIT)의 선 아이콘 70종에 옅은 채움을 더해 씁니다.
- README 구성은 [Ublaze/github-readme-generator](https://github.com/Ublaze/github-readme-generator)(MIT)의 구조를 따랐습니다.
