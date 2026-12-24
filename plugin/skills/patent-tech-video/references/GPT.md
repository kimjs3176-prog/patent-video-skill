# Codex·ChatGPT에서 쓸 때

작업 순서와 규칙은 SKILL.md 그대로다. 이 문서는 도구 이름과 실행 환경이 다른 점만 적는다.

## 도구
| SKILL.md의 표현 | Codex |
|---|---|
| 도면·프레임을 이미지로 연다 | `view_image`(로컬 파일 경로). 이미지를 볼 수 없으면 좌표를 짐작해 찍지 말고 그 부품을 비워 둔다 |
| 파일 읽기 도구 | 셸로 읽는다. 한글은 UTF-8로 |
| 서브에이전트 | 쓸 수 있고 사용자가 허락했으면 나눠 맡긴다. 아니면 12건씩 차례로 직접 한다 |
| `/hyperframes` 스킬 | 없으면 `tools/build_*.py`의 기존 장면을 본보기로 삼는다 |

## Codex 샌드박스
기본 샌드박스(`workspace-write`)는 네트워크를 막고 작업 폴더 밖에 쓰지 못하게 한다. 그래서 그대로 두면 폰트 다운로드,
`kipris.py`, `produce.py`의 검사·렌더가 실패한다(`npm error ... /root/.npm/_logs`, `Operation not permitted`, 또는 말없이 멈춤).

- `PROJ`는 작업 폴더 안에 만든다.
- 네트워크가 필요한 명령: `setup_project.py`(폰트), `kipris.py`, `produce.py`, `npx --yes hyperframes@…`.
  이 명령들은 **샌드박스 밖 실행 승인을 요청**해서 돌린다. 막힌 채로 되풀이하지 않는다.
- 여러 건이라 승인이 번거로우면 사용자에게 `~/.codex/config.toml`에 아래를 직접 넣도록 안내한다(대신 고치지 않는다).
  경로는 사용자의 홈 폴더로 바꾼다. 네트워크가 모든 명령에 열린다는 점도 함께 알린다.

```toml
sandbox_mode = "workspace-write"

[sandbox_workspace_write]
network_access = true
writable_roots = ["/home/USER/.npm", "/home/USER/.cache"]   # npx 캐시, 렌더용 Chrome
```

- 렌더링은 한 편에 몇 분씩 걸린다. 명령 제한 시간을 넉넉히 주거나 백그라운드로 돌리고 `renders*/produce.log`로 확인한다.
- `.env`(KIPRIS 키)는 열지 않는다. 샌드박스 밖에서 실행할 때도 같다.

## 렌더링할 수 없는 환경 (ChatGPT 웹 등)
먼저 확인한다: `node --version`(22.19 이상), `ffmpeg -version`, 그리고 위 네트워크 접속. 하나라도 안 되면 영상까지 만들 수 있다고 말하지 않는다.
설치를 되풀이해 시도하지 말고, 할 수 있는 데까지 하고 나머지를 넘긴다.

1. 사용자가 올린 공보 PDF를 읽고(KIPRIS 접속이 안 되므로 PDF를 요청한다) SKILL.md 3단계대로 콘텐츠 JSON을 쓴다.
   규칙은 `references/CONTENT_SPEC.md`, 예시는 `references/examples/`.
2. 파이썬이 되면 `python -I -X utf8 SKILL_DIR/toolkit/scripts/validate.py <파일>.json`이 OK인지 본다. `storycheck.py`는 `PROJ/data/patents`의 공보가 있어야 명세서와 대조한다.
3. JSON을 파일로 건네고, Node.js·ffmpeg가 있는 PC에서 할 일을 알려 준다: `setup_project.py`로 프로젝트를 만들고, JSON을 `data/content/`에 넣고,
   `kipris.py`로 공보·도면을 받은 뒤 `storycheck.py`와 `produce.py`를 실행한다. **렌더링과 화면 확인은 아직 하지 않았다**고 분명히 적는다.
