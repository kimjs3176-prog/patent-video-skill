# Patent Tech Video

특허 출원번호나 추천특허 엑셀을 주면, 명세서 수집부터 자막이 들어간 MP4 기술소개영상까지 만드는 Claude Code 플러그인입니다.

> **English** — A Claude Code plugin for Korean patent technology-introduction videos. The skill guides Claude through
> collecting each patent from KIPRIS Plus, turning the invention's own structure into a motion scene, and writing the
> content and the caption script. Videos carry burned-in captions (no voice) and are rendered by the open-source **patent-video toolkit**, which you install
> yourself from the GitHub repository.

## 설치

```
/plugin install patent-tech-video --marketplace kimjs3176-prog/patent-video-skill
```

## 이 플러그인에 든 것

- `skills/patent-tech-video/SKILL.md` — 작업 순서와 규칙(기본값으로 바로 시작, 특징 구조화, 콘텐츠·자막 대본 작성, 검사와 렌더, 마무리)
- `skills/patent-tech-video/references/` — 콘텐츠 작성 규칙(`CONTENT_SPEC.md`), 템플릿 설명(`templates.md`), 도면 분석 안내(`FIGURE_ANALYSIS.md`), 예제 콘텐츠 3건

플러그인에는 실행되는 코드가 없습니다. 영상을 실제로 만드는 프로그램(파이썬 스크립트, 템플릿, 폰트)은 **patent-video 툴킷**이며 따로 설치합니다.

## 툴킷 설치

설치 방법과 필요한 프로그램(Node.js 22 이상, ffmpeg, Python 3.10 이상)은 GitHub 저장소 README의
[툴킷 설치](https://github.com/kimjs3176-prog/patent-video-skill#툴킷-설치) 절을 따르세요. 툴킷은 같은 저장소의 `toolkit/` 폴더입니다.

설치한 뒤 Claude Code에서 "이 엑셀의 특허들로 기술소개영상 만들어 줘"처럼 요청하면, 스킬이 툴킷 폴더 위치를 한 번 묻고 프로젝트를 만들어 끝까지 진행합니다.
툴킷이 없으면 스킬은 대신 설치하지 않고 위 안내를 알려 줍니다.

## 사용 예

- "추천특허.xlsx에 있는 특허들로 기술소개영상 만들어 줘"
- "출원번호 10-2019-0145266 특허를 S 템플릿으로 영상 만들어 줘"
- "이 공보 PDF로 9:16 카드뉴스(B) 숏폼 영상 만들어 줘"
- "137번 영상의 공정 장면 문구를 고치고 다시 렌더링해 줘"

영상에는 장면마다 대본이 자막으로 들어가고(`.srt`도 함께), 음성 해설은 넣지 않습니다. 결과는 프로젝트의 `patents/{출원번호}.mp4`·`.jpg`·`.srt`입니다.

## 데이터 처리

특허 정보는 KIPRIS(kipris.or.kr)에서만 받고, 콘텐츠·대본·영상은 사용자 컴퓨터의 프로젝트 폴더에만 저장됩니다. 플러그인은 외부 서비스로 데이터를 보내지 않습니다.
툴킷이 처음 실행될 때 렌더 도구(HyperFrames, Chrome)와 한글 폰트를 고정 버전으로 내려받습니다.

## 문의

문제나 제안은 [GitHub Issues](https://github.com/kimjs3176-prog/patent-video-skill/issues)에 남겨 주세요.

## KIPRIS 키

KIPRIS Plus 서비스키는 사용자가 프로젝트의 `.env`에 직접 적습니다([KIPRIS 키 설정](https://github.com/kimjs3176-prog/patent-video-skill#kipris-키-설정)).
플러그인과 Claude는 키를 묻거나 읽거나 출력하지 않습니다. 키가 없으면 KIPRIS 웹에서 받은 공보 PDF로도 끝까지 만들 수 있습니다.

## 라이선스

MIT ([LICENSE](LICENSE)). 툴킷에 포함된 제3자 구성요소(폰트, GSAP, 아이콘)의 고지는 저장소의 `NOTICE.md`에 있습니다.
