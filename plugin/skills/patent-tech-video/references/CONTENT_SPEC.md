# 특허 기술소개영상 콘텐츠 작성 규칙 (content JSON)

각 특허마다 `data/content/<order 3자리>-<appno>.json` 1개를 작성한다. 생성기(`tools/build.py`)가 이 JSON으로
60초 언팩(신제품 발표회) 스타일 영상을 만든다. 예시(프로젝트의 `tools/examples/`, 스킬 폴더에서는 `references/examples/`): `007-1020190166418.json`(장치형, anatomy),
`137-1020190145266.json`(공정+수치형, stats), `146-1020210079188.json`(바이오 소재형, stats).
**작성 전에 예시 3개를 반드시 읽는다.**

## 입력
- `data/master.json`: order, appno, title, status
- `data/patents/<appno>/biblio.json`: 서지·요약·청구항(등록 청구항 = 권리범위, 가장 신뢰), rnd(과제정보)
- `data/patents/<appno>/fulltext.txt`: 공보 전문(발명의 효과·실시예·표). 공개공보일 수 있으니 청구항은 biblio.json 우선
- `data/patents/<appno>/fig-*.jpg / fig-*.png`: 도면 이미지(png = 흑백 기계도면, 부호 확인에 적합) (anatomy용, 필요할 때만 이미지로 열어 확인)

## 절대 규칙 (사실성)
1. 모든 수치·조건·효과는 명세서/청구항에 적힌 그대로. 계산해서 새 주장을 만들지 않는다(예: 23.6→14.6을 "38% 감소"로 쓰지 않음, "N배"는 명세서에 그 표현이 있을 때만).
2. 명세서에 없는 효과·시장·매출·인증은 쓰지 않는다. 활용분야(apps)는 청구항·발명의 효과·명세서에 언급된 용도 위주, 필요시 그 용도의 자연스러운 적용처까지만.
3. 청구항에 직접 포함된 용도는 apps 항목에 `"claim": true` (최대 3개).
4. 수치 데이터가 없는 특허(장치·시스템 등)는 proof.kind = "anatomy"로 하고, 구성요소 번호가 보이는 도면(사시도 등)을 figure로 지정. 부품 순서를 도면 부호 순서와 맞추고 source에 "(부호는 도면 번호와 동일)"을 적되, 실제로 일치할 때만.
   각 부품에 `x`·`y`(그 도면 이미지의 가로·세로 비율 0~1)를 넣으면 모든 템플릿의 구성 장면에서 **도면 위 그 부품 자리에 부호 표식**이
   목록과 같은 순서로 나타난다. 도면을 이미지로 직접 열어, 부호의 지시선을 따라간 끝 **부품 위**(부호 글자가 아니라)를 찍는다.
   확신이 없는 부품은 x·y를 빼면 표식만 생략된다(틀린 표식보다 낫다). 시그니처 loop의 callouts와 같은 도면이면 같은 좌표를 쓴다.
   블록도·순서도처럼 상자 안에 글자가 있는 도면은 상자 오른쪽 위 모서리 안쪽에 찍어 글자를 가리지 않게 한다.
   찍는 방법은 `tools/FIGURE_ANALYSIS.md`(setup이 스킬의 `references/`에서 복사) — `python -I tools/figmap.py <파일>`이 부호 대조표와 10×10 격자 도면을 만들어 준다.
   흑백 선 도면은 빌드 때 선이 자동 추출되어 그려지므로(`figtrace.py`), 구성 장면에는 부호가 잘 보이는 **선 도면**을 고르는 편이 좋다.
5. 수치 데이터가 있으면 proof.kind = "stats", items 1~3개. 대조군 대비 막대(bars)는 표에 있는 값만. 그래프만 있고 수치가 본문에 없으면 그 막대는 넣지 않는다.
6. 명세서 내부 모순(단위 오기 등)이 있으면 더 타당한 쪽을 쓰고 `"notes"` 필드에 한 줄 기록.

## 문체
- 한국어 개조식. 문장형 종결("~합니다") 금지. 짧게.
- 글자 수 한도(한글 기준. 넘으면 화면에서 잘림 — `validate.py`가 화면 폭(한글 1자 ≈ 1em, 영문 대문자 ≈ 0.65em, 공백 ≈ 0.3em)으로 검사하므로 그 수치가 기준):
  - name: 영문 대문자 코드네임 2단어, 공백 포함 13자 이내, 뒤 단어 앞에 `|`(그라디언트 구분). 예 `"DEW |POT"`, `"POP RICE |BREW"`
  - sub: 한글 20자 이내 (기술 한 줄 설명)
  - headline, process.title, features.title, proof.title: 22자 이내, 강조할 끝부분 앞에 `|`
  - chips[].k 11자, chips[].v+u 10자(한글은 8자) 이내
  - process.steps[].n 9자, d 16자, big+u 8자(한글이면 4자) — big은 그 단계의 핵심 수치(조건) 또는 영문 동사 1단어(SENSE, COOL…)
  - process.note 40자 이내
  - process.carrier(선택) 8자 이내 — 공정을 따라 이동하는 재료·대상 이름(팽화미, 줄기세포). D·E 공정 장면에서 단계를 감싸며 이동하는 테두리 위에 붙는다. 없으면 테두리만 움직인다
  - proof.items[].big+u 8자, l 12자, s 2줄(`<br />`로 구분, 줄당 18자, 결과가 3개면 합쳐서 11어절 안: 차례로 바뀌어 다 읽을 시간이 없음)
  - bars[].l 14자, bars[].t 8자
  - anatomy parts[].n 10자, d 21자 (최대 6개). `d`는 이름표의 값 줄이므로, 명세서에 그 부품의 수치·조건이 있으면 그것을 쓴다(예: n "가열부", d "80~100℃로 가열". A·D·E·G·H·I·K에 보이고, B·C·F·J는 이름만 보임)
  - features.big.l 12자, big.s 13자; tiles[] 6개: v 7자(한글 5자), l 8자, s 11자
  - apps[] 5개: n 8자, s 2줄(`<br />`, 줄당 9자)
  - source 50자 이내: "자료: 등록특허 제10-XXXXXXX호 명세서 (표/도/실시예)"
- 등록특허면 `"patlabel": "등록특허"`, regno = 등록번호(10-XXXXXXX, 뒤 -0000 제거). 공개특허(미등록)면 `"patlabel": "공개특허"`, regno = 공개번호.
- institute: 전문의 "주관기관" 또는 "과제수행기관명"(또는 rnd)에 농촌진흥청 소속 기관(국립농업과학원·국립식량과학원·국립원예특작과학원·국립축산과학원)이 있으면 "농촌진흥청 국립○○원", 없으면 "농촌진흥청". 다른 부처 기관(국립산림과학원·국립종자원 등)은 농촌진흥청을 붙이지 않고 그 기관명 그대로 쓴다.

## 디자인 필드
- palette: amber(식품·발효·곡물), green(작물·재배·친환경·토양), violet(바이오·기능성·화장품), aqua(장치·물·스마트팜·센서), rose(축산·반려동물·건강), blue(미생물·의약·분석·소프트웨어) 중 택1
- hero, apps[].icon, proof.items[].icon, features.tiles[].icon(선택. 이름으로 그림을 고르지 못하면 체크 표시가 나오므로 그때 지정): 아래 이름 중에서만
  beer rice flask leaf sprout cell dna pot drop snow chip fan shield bowl globe capsule bottle factory cup chart thermo gauge clock scale ruler bolt gear spark home hand coins pin fork animal tractor sun seed fish box water sensor mushroom bee
  up down alert pig egg milk meat sausage feather apple carrot flower tree bread drone phone camera map wifi solar bulb spray filter recycle truck doc microscope vaccine virus cookpot flow people tool basket heart medal target check
- template(선택): `"G"`처럼 적으면 이 특허는 자동 선별(`tools/pick.py`) 대신 그 템플릿으로 만든다. 보통은 쓰지 않는다. palette·hero는 자동 선별의 근거로도 쓰이므로 특허의 분야·소재에 맞게 고른다.
- illust(선택, 템플릿 J만): `{"world": "farm|field|greenhouse|forest|sea|home|smartfarm|brewery|factory|kitchen|lab|winter", "subject": "cow|dairy|pig|chicken|duck|goat|horse|dog|cat|bee|silkworm|larva|boar|rice|wheat|plant|tree|fruit|drone|tractor|mushroom|fish|beer|box|bowl|tteok|flask|kimchi|jar|tea|juice|bread|strawberry|tomato|pepper|cabbage|citrus|pear|peach|persimmon|plum|grape|melon|watermelon|ginseng|potato|trap|meter|tunnel|snowtunnel|cream|pills|sack|machine|dna|petri|sprayer|truck|flower|meat|sausage|turbine", "person": "farmer|researcher"}`. 빼면 hero로 고른다(templates.md J).

## 스키마
```json
{
  "order": 7, "appno": "1020190166418", "regno": "10-2387406", "patlabel": "등록특허",
  "title": "발명의 명칭 원문", "name": "DEW |POT", "sub": "...", "institute": "...",
  "palette": "aqua", "hero": "pot", "headline": "앞부분 |강조",
  "chips": [{"k": "", "v": "", "u": ""}, x4],
  "process": {"title": "", "steps": [{"n": "", "d": "", "big": "", "u": ""}, 3~6개], "note": "", "carrier": ""},
  "proof": {"kind": "stats", "eyebrow": "PERFORMANCE",
            "items": [{"big": "", "u": "", "l": "", "s": "", "bars": [{"l": "", "v": 0, "t": "", "hi": true}], "max": 0, "icon": "shield"}]}
     또는 {"kind": "anatomy", "eyebrow": "ANATOMY", "title": "", "figure": "fig-p8-IM6.jpg", "figcap": "", "parts": [{"n": "", "d": "", "ref": "도면 부호(있을 때만, 예: 110)", "x": 0.42, "y": 0.35}]},
  "source": "",
  "features": {"title": "", "big": {"l": "", "s": ""}, "tiles": [{"v": "", "l": "", "s": ""}, x6]},
  "apps": [{"icon": "", "n": "", "s": "줄1<br />줄2", "claim": true}, x5],
  "quote": 선택(아래 "선택 장면"), "versus": 선택(아래 "기존 방식 비교"), "scene": 선택(아래 "움직이는 설명 장면"), "look": 선택(아래 "세부 구성"),
  "notes": "선택: 명세서 모순·판단 근거",
  "narration": {"hook": "", "overview": "", "process": "", "proof": "", "figures": "", "features": "", "apps": "", "outro": ""},
  "say": {"DEW POT": "듀 팟"},
  "branding": {"contact": "", "contact_label": "", "holder": "", "holder_label": "", "disclaimer": ""}
}
```
- branding(선택): 이 특허만 엔딩 문구를 바꿀 때. 쓴 키만 적용되고 나머지는 프로젝트 `branding.json` → 스킬 기본값을 따른다.
  특허권자는 공보의 (73) 특허권자 / (71) 출원인에서 자동으로 들어가므로 보통 쓰지 않는다. 공보에서 잘못 읽혔을 때만 `holder`를 쓴다
  (`{institute}`는 `institute`로 바뀜, 빈 문자열 `""`은 그 줄을 비움). 문의처·면책이 모두 같다면 `branding.json`만 고친다.
- **선택 장면**(`optscenes.py`. 특허에 맞는 것을 골라 쓴다. 둘 다 `validate.py --template X`가 쓸 수 있는지 알려 준다):
  - **청사진 도면** `"look": "blueprint"`를 `proof`(anatomy) 안에 — A·D·E·G·H·I·J·K의 구성 장면이 청사진으로 바뀐다: 도면의 선만 흰색으로 그려지고, 돋보기가 부품을 차례로 옮겨 다니며
    오른쪽 목록의 같은 줄이 켜진다. **선으로 그린 도면만**(사진·음영 그림이면 경고 후 보통 장면), `x`·`y`가 있는 부품 2개 이상. 돋보기가 짚은 곳이 2배로 커지므로 `x`·`y`는 부품 위에 정확히(부호 숫자 위가 아니라). 숫자 위에 찍힌 점은 지시선을 따라 부품으로 옮기고, 블록도에서는 그 상자 전체를 비추며 테두리를 켠다(`figaim.py`).
    부품 좌표 없이 **도면 장면만** 청사진 한 장(도면 1~3개)으로 바꾸려면 `"look": {"figures": "blueprint"}`. 선 도면이 둘 이상이거나 도면이 하나뿐이면 저절로 청사진이 뽑히기도 한다. 사진·전기영동·속이 찬 막대그래프·표는 청사진에서 빠진다. 그래서 `narration.figures`는 **실제로 나오는 도면만** 말한다(빌드 뒤 그 장면을 보고 맞춘다). 시그니처에서는 청사진 장면이 하나 늘어난다.
  - **청구항 형광펜** `"quote": {"claim": 1, "title": "청구항 1, |쉬운 말로", "text": "…청구항 원문…", "marks": [{"t": "원문 속 문구", "n": "쉬운 말", "s": "짧은 풀이(선택)"}, 2~3개]}` —
    A의 청구항 구성형(`signature.type: "claim"`)은 구성 장면 앞에 한 장면이 늘고(+7.6~10.2초, 전체 60초 안), I·J·K는 **도면 장면 자리**에 들어간다. A의 다른 시그니처 유형에서도 장면이 하나 늘어난다(전체 70초 안). 도면이 없는 특허에 특히 맞는다.
    - `text`는 등록 청구항을 **한 글자도 바꾸지 않고** 옮기고, 뺀 곳은 `…`로 쓴다(띄어쓰기와 괄호 속 부호 `(12)`는 빼도 됨). 공보와 다르면 오류로 막는다. 190자 안(약 6~8줄).
    - `marks[].t`(34자)는 `text`에 그대로 있는 말을 읽는 순서대로. `n`(18자)은 존댓말 한 문장("싫어하는 소리를 냅니다"), `s`(26자)는 보충.
    - 쉬운 말은 **권리범위를 넓히거나 좁히지 않게**: 청구항에 없는 수치는 오류, "모든·항상·반드시" 같은 단정은 경고. 청구항에 없는 효과·용도도 쓰지 않는다. 화면 아래에 "권리범위는 청구항 원문을 따릅니다"가 항상 붙는다.
    - 대본은 `narration.quote`(40자, 시그니처에서는 `signature.narration.quote`도 가능). 비우면 쉬운 말을 이어 읽는다.
- **움직이는 설명 장면** `"scene"`(`explain.py`, 선택. 모든 템플릿 A~K의 **도면 장면 자리**에 들어간다. 도면이 없거나 도면보다 조건이 핵심인 농식품·조성물·공정 특허에 쓴다. 0~5초 길어짐):
  - **재료 쌓기** `{"type": "blend", "claim": 1, "title": "재료가 모여 |콩 소시지로", "result": "콩 소시지 반죽", "u": "중량부", "items": [{"n": "콩 분말", "lo": 100, "hi": 100}, {"n": "물", "lo": 140, "hi": 180}, …2~8개]}` —
    그릇이 기울며 재료를 병에 차례로 붓고(가루는 봉긋이 쌓였다 무너지고, 액체는 물결과 방울), 거품기가 저어 한 덩어리가 된다. 층 두께는 범위의 가운데 값. 가루·액체와 색은 이름으로 고르며, 틀리면 `"form": "powder|liquid"`, `"c": "#e3b85a"`로 지정.
    `items`는 모두 **같은 단위**(중량부·중량%). `n`은 11자 안.
  - **시간 나선** `{"type": "spiral", "claim": 1, "title": "한 바퀴가 하루, |세 바퀴 넘게", "stages": [{"n": "수침", "lo": 20, "hi": 28, "u": "시간"}, …2~6개]}` — 한 바퀴가 하루(전체가 짧으면 한 시간·열두 시간, 길면 일주일로 자동)인
    나선이 멈추지 않고 한 번에 그려진다. `u`는 분·시간·일·주. 모두 더해 4주 반까지. `title`을 비우면 "한 바퀴가 하루"처럼 맞는 말이 들어간다(직접 쓰면 바퀴 수가 맞는지 확인).
  - **알갱이 속 변화** `{"type": "grain", "claim": 1, "eyebrow": "쌀알 속 변화", "title": "두 번에 나눠 |전분을 익힙니다", "done": "익은 전분", "stages": [{"n": "증기 처리", "d": "110~120℃ · 1~10분", "lo": 18, "hi": 77}, …1~3개]}` —
    알갱이 100개가 100%. 겉에서 안으로 열이 들며 알갱이가 부풀어 색이 바뀐다. 아래 값(`lo`)은 진한 색, 범위의 나머지는 옅은 색. **낟알·콩처럼 속이 익거나 바뀌는 비율**(호화도 등)에만, 단계가 갈수록 늘어나는 %(0~100). 74.85처럼 소수도 되고 화면에는 값 그대로, 알갱이는 반올림한 개수로 나온다. 0.8 같은 비율이 아니라 80으로 쓴다.
  - 공통: 범위가 아니면 `lo`와 `hi`에 같은 값. 숫자는 `claim`의 청구항에 있는 값 그대로(없는 수는 오류). 명세서 본문의 값이면 `"claim": 0`과 `"source": "실시예 1"`. 대본은 `narration.scene`(40자).
    I·J·K에서 `quote`를 함께 쓰면 자리가 같아 `quote`만 나온다(경고). A의 시그니처에서는 장면이 하나 늘어나고, 대본은 `narration.scene`을 읽는다.
    발효·효소·숙성·배양·접종·침지·냉장 단계는 김과 열빛 없이 그려진다.
- **기존 방식 비교** `"versus"`(`versus.py`, 선택. J·K는 **도면 장면 자리**, A의 시그니처는 공정 앞에 한 장면이 늘어남. 약 9~10초):
  `{"title": "유기용매 대신 |공융용매", "old": ["밀짚 분쇄", "유기용매 전처리", "효소 당화"], "new": ["밀짚 분쇄", "공융용매 전처리", "효소 당화"], "basis": "실험자의 건강에 유해하고 환경오염 문제를 야기시킬 수 있는 단점이 있어"}` —
  색을 가라앉힌 기존 방식이 화면을 채우고(단계마다 큰 입체 물건), 명세서가 적은 문제가 인용되고, 이 특허에서 달라질 단계가 옅어지고 그 자리를 점선이 짚는다. 이어서 빛줄기가 화면을 훑고 지나가면 색이 살아난 이 기술의 단계로 바뀐다(새 단계는 강조색, 아래에 '개선: 기존 단계 → 새 단계'). 기존 방식이 틀렸다는 뜻이 아니라 **기존의 과제를 이 특허가 어떻게 개선했는지**를 보이는 장면이다. 제목·대본에도 기존 방식을 깎아내리는 말을 쓰지 않는다.
  - **명세서가 기존 방식의 문제를 분명히 적은 특허에만** 쓴다. `basis`(46자)는 그 문장을 **한 글자도 바꾸지 않고** 옮기고 뺀 곳은 `…`로 쓴다. 공보와 다르면 오류, 비우면 오류. 문제가 적혀 있지 않으면 `versus`를 쓰지 않는다.
  - `old`·`new`는 각각 2~5단계(9자 안), 명세서가 말하는 단계만. 그대로 남는 단계는 양쪽에 **똑같이** 적는다. `old`에만 있는 단계가 지워지고 `new`에만 있는 단계가 새 단계가 된다. 공보에 없는 말은 경고.
  - 선택: `old_label`("기존 방식")·`new_label`("이 기술") 7자 안. 대본은 `narration.versus`(40자).
  - J·K에서 자리가 같은 것이 여럿이면 `quote` → `versus` → `scene` → 도면 순으로 하나만 나온다(경고). 시그니처 journey에 `removed`가 있으면 그 장면이 같은 말을 하므로 `versus`는 넣지 않는다.
- **세부 구성** `"look"`(`variety.py`, 선택): 비우면 출원번호마다 저절로 달라진다. 특허 내용에 더 맞는 모양이 있을 때만 그 항목을 적는다(적지 않은 항목은 계속 저절로).
  `{"seed": 2}`는 묶음을 통째로 다른 모습으로. 값이 틀리면 `validate.py`가 쓸 수 있는 값을 알려 준다.
  - 공통: `figures` plain|blueprint(도면 장면을 청사진으로), `flow` figures-last|figures-first|points-first(도면·강점 장면의 순서), `underline` line|marker|none(제목의 강조 낱말), `pen` marker|line(청구항 표시), `cut` stay|fall(비교 장면에서 지운 단계가 흐려짐|떨어짐)
  - K: `k-ground` rhombs|dots|stripes|plus, `k-base` slab|round|step|tiles, `k-place` sides|corner, `k-flip` no|yes, `k-facts` layers|discs|blocks|stairs, `k-column` block|drum|slices, `k-tile` slab|disc|cube, `k-isle` square|round, `k-uses` things|cubes
  - J: `j-side` right|left, `j-steps` posts|rope|wave, `j-board` right|left, `j-figures` pins|rope|frames, `j-points` around|beside, `j-uses` pins|steps
  - A: `s-stage` black|tint|grid|stars|beams
  - S(시그니처): `s-room` slats|arches|horizon|halo(무대 배경) · `s-column` prism|segments|glass(성과 기둥) · `s-side` right|left(주인공이 서는 쪽)
    첫 장면(인트로)은 무대 없이 검은 화면에 기술명만 크게 나온다. 그 뒤 무대에는 특허의 작물·제품이 입체로 서고(`illust.subject`로 바꿀 수 있음), 활용 장면은 `apps[].icon`에 맞는 사물이 선다.
  - 예: 통·탱크 장치 → `k-column: "drum"`, 층을 이루는 소재 → `k-facts: "layers"`, 물 흐름·발효 → `j-steps: "wave"`, 제어·데이터 → `s-room: "slats"`.
- bars: `t`를 비우면 `v`+단위로 채워진다. 하이라이트(이 기술) 항목에 `"hi": true`, max는 막대 최대값보다 약간 크게. bars가 없으면 item에 icon 지정.
  bars가 없어도 결과가 **배수나 증감률이고 무엇과 견준 것인지 적혀 있으면**(예: big "약 2배" + s "복비 대비", "20%" + "발현 증가" + "대조군 대비") 기준(1)과 이 기술(명세서에 적힌 배수) 막대 둘이 자동으로 그려진다. 그러니 `s`에 비교 대상을 "○○ 대비"로 적는다. 비교 대상이나 방향이 없으면 그리지 않고 아이콘이 나온다.
- stats item은 각 4초 이상 보이므로 1~3개.
- `proof.items[].delta`(선택, 8자): 명세서가 **직접 적은** 변화량(예 `"50% 감소"`). A·J·K는 수치 옆 배지로, B~I는 막대 사이의 차이 위에 보이고, 막대가 없거나 그 자리가 좁으면 항목 이름 옆 배지로 보인다. 없으면 배지가 없고(두 막대 값이 같게 적혀 있으면 `동일`), 막대 값으로 증감률·배수를 계산해 붙이지 않는다.
- `process.steps[].big`은 **명세서의 측정값**(온도·시간·비율 등 숫자)만. 수치가 없는 단계는 `""`로 둔다(MIX·DRY 같은 영단어 금지 —
  빌드 때 숫자가 없는 값은 자동으로 숨겨진다). 온도 단계는 `u`를 `°C`로, 범위는 `160–200`처럼 쓰면
  A·D 템플릿이 그 특허의 온도 프로파일(단계별 범위 띠와 이어지는 선)을 공정 장면에 그린다(온도 단계 2개 이상일 때).
- 단계 그림은 단계 이름의 키워드로 고른다(`visuals.STEP_ICONS`). 맞는 키워드가 없으면 단계 설명(`d`)의 키워드, 그다음 특허의 대표 아이콘(`hero`)이 나오므로(화살표 자리채움 없음),
  단계 이름은 "가열·건조·발효·센서 측정"처럼 동작이 드러나게 쓴다.
  특장점 큰 카드(`features.big`)는 키워드가 없으면 화살표 대신 특허의 대표 아이콘(`hero`)을 쓴다.

## 스토리보드 (문구보다 먼저 — 어떤 특허든 같은 뼈대로)
콘텐츠 필드를 채우기 전에, 명세서를 읽고 아래 표를 먼저 채운다(머릿속이 아니라 글로. 대량 제작 때는 서브에이전트 보고에 포함).
영상은 **한 가지 이야기**다: "무엇이 문제였고 → 이 기술이 무엇을 다르게 해서 → 어떤 결과가 났고 → 어디에 쓰이나".

| 장면 | 이 장면이 답하는 질문 | 채우는 필드 | 명세서에서 가져올 곳 |
|---|---|---|---|
| 도입(hook) | 이 기술은 한마디로 무엇인가 | name·sub·headline, narration.hook | 발명의 명칭, 요약, 해결하려는 과제 |
| 개요(overview) | 무엇으로 이루어지나 / 핵심 조건은 | chips 4개, narration.overview | 독립항의 구성요소·수치 한정 |
| 핵심(process) | 어떤 순서로 작동·제조되나 | process.steps 3~6, narration.process | 독립항·실시예의 단계, 도면의 흐름 |
| 증거(proof) | 정말 그런가 | proof(stats 또는 anatomy), narration.proof | 실시예·시험예의 표(대조군과 함께), 수치가 없으면 부호 도면 |
| 강점(features) | 그래서 무엇이 좋아지나 | features, narration.features | 발명의 효과 |
| 활용(apps) | 누가 어디에 쓰나 | apps 5개, narration.apps | 청구항의 용도, 산업상 이용가능성 |

규칙:
1. **한 줄 줄거리**부터 쓴다: "기존에는 [문제]. 이 기술은 [핵심 차이]로 [결과]." 여섯 장면이 모두 이 한 줄의 일부여야 한다. 한 줄에 못 담는 내용은 버린다.
2. **장면마다 메시지 하나.** 같은 수치·문구를 두 장면에 쓰지 않는다(개요의 값 = 조건, 증거의 값 = 결과, 강점의 값 = 그 결과의 의미).
3. **증거 장면이 영상의 중심**이다. 명세서에서 대조군과 비교된 값을 먼저 찾고, 그 값이 한 줄 줄거리의 [결과]와 같은 말을 하는지 본다. 비교 값이 없으면 지어내지 않고 anatomy(구성)로 간다.
4. **장면의 순서는 인과**다: 조건(개요) → 과정(핵심) → 결과(증거) → 의미(강점) → 쓰임(활용). 자막은 앞 장면의 끝말을 받아 잇는다.
5. 특허 종류별로 중심이 다르다 — 제조방법: 공정의 어느 단계가 다른가 / 조성물: 무엇을 얼마나 섞어 어떤 효능인가 / 장치: 무엇이 어디를 지나며 작동하나 /
   품종·균주: 어디서 유래해 어떤 형질인가 / 진단·검출: 무엇을 어떻게 알아보나 / 그 밖: 독립항의 특징부가 무엇인가. 그 중심이 hook·process·proof에 모두 드러나야 한다.
6. 다 쓴 뒤 `python -I tools/storycheck.py data/content/<파일>.json`으로 점검한다(아래 "작성 후 자체 점검").

## 자막 대본 (narration, 권장 — 모든 렌더링에 자막으로 들어감, 끄려면 `--no-captions`)
필드 이름은 `narration`이지만 소리로 읽히지 않는다. 장면마다 화면 하단 자막 상자에 쓴 그대로 나오는 **한두 문장의 설명**이다.
화면 글자(개조식)를 그대로 옮기지 말고, 같은 사실을 **읽기 쉬운 문장**으로 쓴다. 장면마다 1~2문장.
엔딩(outro)에는 자막이 없다 — `outro`를 써도 나오지 않는다.
- 글자 한도(공백 제외): hook 30 · overview 30 · process 45 · proof 50 · figures 25 · quote 40 · versus 40 · scene 40(선택 장면) · features 30 · apps 30 · outro 25.
  넘치면 템플릿별로 뒤 문장부터 잘리므로, **문장 하나만 남아도 말이 되게** 핵심을 앞 문장에 둔다.
- 수치는 명세서 그대로, 화면과 같은 표기로(`0.6–1.1 MPa`, `80~100℃`, `%`). 계산한 배수 금지.
- figures: 실제 도면 종류를 확인했을 때만 구체적으로("공정도와 사진"), 아니면 "명세서 도면으로 구조를 살펴봅니다." 정도.
  도면 장면에 나올 도면과 이름은 자동으로 정해진다: `python -I -X utf8 tools/figtext.py <출원번호>`가 공보의 "도면의 간단한 설명"에서 읽은 파일별 번호·이름
  (예: `도 7 광검출기의 확대사시도`)을 보여 준다. 구조도·사진이 시험 그래프보다 먼저 뽑힌다. figures 문장은 이 이름을 보고 쓴다.
- outro: 자막이 없다(엔딩은 화면만). 면책 문구도 화면 표기로만.
- 기관명·코드네임은 화면에 있으므로 반복하지 않아도 된다. 과장·광고성 표현("획기적", "최고") 금지.
- **자연스러운 문장**(다큐멘터리 자막처럼):
  - 이어 주는 말로 흐름을 만든다: "먼저", "~한 다음", "마지막으로", "그 결과", "덕분에".
  - 한 문장에 숫자는 하나~둘. 단계·조건을 쉼표로 나열하지 않는다(나열은 화면이 보여 준다).
  - 소수 둘째 자리는 꼭 필요할 때만("78.03 g" → "78 g", 화면에는 원래 값). 단, 비교 기준이 되는 값은 그대로.
  - "~입니다"만 반복하지 말고 "~합니다", "~했습니다"를 섞는다.
  - 주어를 사람·재료로 세우고 동사로 끝낸다: ✗ "당화, 60~80℃." ○ "맥아와 함께 따뜻한 물에서 당화합니다."
  - 한자어 명사 나열(“~화”, “~성”, “~적”)보다 풀어 쓴 말: ✗ "공정 단순화 및 수율 향상" ○ "공정은 짧아지고, 얻는 양은 늘어납니다."
  - 한 문장은 한눈에 읽히는 길이(공백 제외 25자 안팎). 길면 두 문장으로 나눈다.
  - 장면이 바뀌어도 이야기는 이어지게: 앞 장면의 끝말을 받아 시작한다("그 결과", "이렇게 만든", "덕분에").
  - 예) ✗ "감자를 썰어 전분을 씻고, 식초 물에 80~100℃로 데칩니다. 말린 뒤 한 번 튀기고, -60℃ 아래로 급속 냉각한 다음 다시 튀겨 완성합니다."
    ○ "먼저 감자를 썰어 전분을 빼고, 식초 물에 살짝 데칩니다. 한 번 튀긴 다음 급속 냉각하고, 다시 튀겨 완성합니다."
- **읽을 시간**: 자막은 장면이 시작하고 약 0.6초 뒤 나와 다음 장면 직전까지, 장면 길이 − 약 1.5초 동안 머문다. 그 안에 공백 제외 **초당 약 9자**까지 읽히는 것으로 본다
  (6초 장면이면 약 40자). 넘치면 뒤 문장부터 빠지고, 첫 문장도 안 되면 콘텐츠 필드로 만든 짧은 대체 문장("강점은 ○○입니다.", "○○에 활용됩니다." 등)이 나오며,
  그마저 안 되는 장면만 자막 없이 렌더된다(`produce.log`에 `NO-FIT` 경고). A~I의 분량은 위 섹션별 글자 한도를 따른다(`validate.py`가 검사).
  B·C·F 숏폼은 장면이 3~5초로 짧아 한도 안의 줄도 다 들어가지 않을 수 있다. 쓴 문장을 그대로 살리려면 숏폼 장면용 줄을 약 20자 이내로 쓰고,
  렌더 뒤 `captions.txt`에서 장면별로 나온 문장을 확인한다. 시그니처(S)는 장면 길이로 분량을 정한다(아래 `narration`).
- 없으면 내용 필드로 단순 대본을 자동 생성한다(품질 낮음 → 대량 제작 때도 작성 권장). 자동 대본은 장면마다 콘텐츠에서 둘째 문장(다른 성과 수치, 중간 공정,
  셋째 강점, 나머지 활용 분야 등)을 붙이고, 그 문장은 읽을 시간이 남을 때만 나온다.

## 특징 구조화 (시그니처 설계 — 콘텐츠보다 먼저)
목표는 **특허마다 다른 영상**이다. 템플릿이 같아도 화면에서 움직이는 것은 "그 기술이 실제로 움직이는 것"이어야 한다.
문구를 쓰기 전에 명세서·청구항·도면으로 그 기술의 구조를 먼저 뽑는다.
1. **한 문장 요약**: "이 기술은 [무엇]을 [어떻게] 해서 [무엇이 된다 / 무엇을 찾는다 / 어떻게 돈다]."
2. **다섯 질문** (답이 곧 signature 데이터다):
   | 질문 | 답이 들어가는 곳 |
   |---|---|
   | 무엇이 **바뀌나** (재료의 형태·상태) | journey `stages[].key`·`cond` |
   | 무엇이 **흐르나** (공기·물·가스·빛·고형물·전력) | loop `run.flows[]`(매질 `color` + 도면 위 실제 경로 `pts`) |
   | 무엇을 **알아보나** (서열·표적·신호) | sequence `primers`·`layout`·`result` |
   | 기존과 **무엇이 다른가** (빠진 단계, 더해진 제어, 프로브) | `conventional`/`removed` · `run.logic`+`rules` · `probe` |
   | 결과를 **무엇으로 보이나** (온도 조건·판독 방식·실측 수치) | `stages[].t` · `result.kind`(ct/tubes/gel) |
3. **유형 고르기**:
   | 특허 | type | 움직이는 것 |
   |---|---|---|
   | 식품·가공·추출·발효 공정 | journey | 재료가 단계마다 모양을 바꾸며 온도 그래프를 따라간다 |
   | 장치·설비·재배 시스템·센서 | loop | 도면 위로 매질이 실제 경로를 흐르고, 제어 루프나 단계가 돈다 |
   | 프라이머·마커·진단 키트 | sequence | 실제 염기가 찍히고 표적 부위가 켜진 뒤, 명세서의 판독 방식으로 결과가 나온다 |
   | 미생물·균주 | 배양·발효 공정이 핵심이면 journey, 진단 마커가 있으면 sequence, **분리·선발된 균주 자체**가 핵심이면 lineage | 분리원 → 선발 단계 → 균주, 대조 균주와 활성 비교 |
   | 조성물·배합 | 제조 공정이 핵심이면 journey(mix·heat·dry …), **배합 비율과 효능**이 핵심이면 formula | 성분이 비율대로 채워지고, 효능이 대조군 대비 막대로 |
   | SW·제어 시스템 | 구성도가 있으면 loop(데이터·전력 흐름 `power`/`light`, 청구항 제어 루프) | |
   | 품종·육종(분자마커 없음) | **lineage** | 교배 부모(또는 분리원) → 세대·선발 단계 → 신품종, 형질이 대비 품종과 나란히 |
   | 다른 유형이 맞지 않으면 | **claim** — 모든 특허에 쓸 수 있는 범용 유형 (항원·화합물·용도 발명, 공정·장치·서열·배합·계보가 없는 특허) | 독립항이 구성요소별로 조립되며 도면 위 표식(또는 구성 블록)과 이어지고, 특징부가 빛난 뒤 종속항이 가지로 자란다 |
4. **차별화 규칙**:
   - 단계 그림(`key`)은 재료가 실제로 겪는 변화로 고른다. 같은 그림이 이어지면 조건 차이(온도·시간)를 `cond`·`t`로 보이게 한다.
   - 도면 좌표·경로는 도면을 직접 열어 찍는다(추정 금지). 경로는 매질이 지나는 순서대로.
   - 온도·서열·밴드 크기·Ct는 명세서 값 그대로. 없으면 `label`로 시간·비율 등 다른 핵심 조건을 쓴다.
   - 그림이 안 맞으면 대표 아이콘으로 때우지 말고 뺀다.
   - 여러 건을 만들면 `python -I tools/sigcheck.py data/content/*.json`을 돌린다. **구조 오류 0건**이어야 하고,
     "같은 구성으로 보일 수 있음" 경고가 나온 묶음은 그 특허만의 요소(단계 그림·매질·판독·두 번째 도면·공정 편집) 하나 이상을 바꾼다.
     claim끼리는 도면 표식·특징부 구성·인용 관계·실시예 수치로 갈린다.
5. **자막 대본도 같은 구조로**: 재료 여정은 변화 순서대로, 장치는 매질이 지나는 순서대로, 서열은 문제 → 인식 → 판독 순서로,
   청구항은 구성 → 특징부 → 종속항(→ 실시예 수치) 순서로 말한다.

## 시그니처 장면 (signature — 템플릿 S, 특허마다 다른 영상의 핵심)
기술 자체가 움직이는 장면. `type`에 따라 이야기 순서와 핵심 장면이 바뀐다. **모든 값은 명세서·청구항·도면에서 확인한 것만.**
도면 위 위치(x, y)는 그 도면 이미지의 가로·세로 비율(0~1)로, 도면을 직접 보고 부호가 가리키는 부품 위에 찍는다.

- `journey` (식품·공정): `product` · `title`("쌀이 |쌀맥주가 되기까지" 형식, 생략 시 자동) ·
  `stages[{n, key, cond, t:[최저,최고]℃ 또는 label}]` 4~6개(온도는 음수 가능, 축 범위는 자동). 온도가 2단계 미만이면 온도 그래프 대신 단계 레일과 각 단계의 label(시간·비율 등)로 보여 주므로, 온도가 없는 공정도 journey로 쓴다.
  key(그림): soak(침지·당침) · cut(절단) · steam(증숙) · heat(가열·데침·효소처리) · boil(끓임+홉) · dry(건조) · roast(로스팅) ·
  fry(유탕) · freeze(동결·냉각) · ferment(발효) · mix(혼합·배합) · extract/filter(추출·여과·농축) · puff(팽화) · mash(당화) ·
  cold(저온 숙성 → 완제품 잔) · mill(분쇄·제분·도정) · form(성형·분할·고형화·겔화) · inoculate(접종) · sterilize(살균·멸균) ·
  coat(코팅·분무·도포) · pack(포장·충진·실링) · concentrate(농축·증발) · harvest(수확·채취: 단계·제품명으로 이삭·버섯·뿌리·열매·잎이 바뀜) · extrude(압출) ·
  bake(굽기) · sprout(발아) · grow(재배·생육) · wash(세척·박피) · char(탄화·열분해) · thaw(해동) · light(광 조사·LED) · sonicate(초음파).
  **key는 단계마다 필수**(빠지거나 목록에 없으면 validate/sigcheck 오류) — 목록에 꼭 맞는 그림이 없으면 재료가 겪는 가장 가까운 변화를 고른다.
  선택: 명세서가 기존 공정의 한 단계를 없앤다고 **명시**할 때만 `conventional` · `removed` · `removed_note` · `route_note` · `route_label`
  (공정 비교 장면이 추가되고, 없으면 강점 장면이 들어간다).
- `loop` (장치): `figure` · `figcap` · `parts_title`(선택) · `callouts[{ref, n, d, x, y}]` 3~5개(`d`는 값 줄: 명세서에 수치·조건이 있으면 그것) ·
  `run{figure?, eyebrow, title, flows[{label, color, pts}], glows[{x, y | ref | at_flow, color}], logic+rules 또는 steps[{n, d}], drip?}` ·
  `path{figure, figcap, eyebrow, title, color, points[{ref, n, d, x, y}]}`(선택, 두 번째 도면 위 이동 경로).
  color: air · water · heat · cold · gas · uv · light · solid · power. `logic`(4단계 제어 루프)은 청구항에 센서→제어→구동이 있을 때만, 아니면 `steps`.
  색의 뜻: `power`는 **전기·데이터 신호**(SW·제어 시스템의 데이터 흐름도 이것), `light`는 **실제 빛**(LED·자외선 외 광원, 분광), `uv`는 자외선.
  선택 키: `source`(근거 표기), `flows[].legend: false`(같은 이름 흐름을 범례에 한 번만), `run.drip` `[x, y]` + `drip_label`(응축수처럼 맺혀 떨어지는 방울),
  `glows[]`는 `x, y` 대신 `ref`(그 부호의 callout 자리)나 `at_flow`(0부터 센 흐름 번호, 그 흐름의 두 번째 점)로 자리를 줄 수 있다.
  `path.points[].ref`는 도면 부호 대신 순서도 단계 번호(S210 등)도 된다.
- `formula` (조성물·추출물·기능성 소재): `mix_title`(선택) · `components[{n, v, u?, role?, color?}]` 2~6개(v = 명세서의 비율·함량 숫자, 상대 크기로 용기를 채움;
  `color`는 층·견본 색을 정할 때만, `#RRGGBB` 16진 색) ·
  `base_note`(비율 근거) · `effects[{l, control, treated, unit?, better: "up"|"down", note?}]` 1~4개(대조군·처리군 값은 명세서 그대로, 배수·감소율을 새로 계산하지 않음) ·
  `effects_title` · `effects_note`(자료 출처) · `control_label`/`treated_label`(선택, 기본 대조군/처리군). 장면: teaser · mix · effect · features · apps.
- `lineage` (품종·선발 균주): `variety`(신품종·균주 이름) · `cross{mother, father}`(교배) 또는 `source`(분리원·선발 모집단) ·
  `steps[{gen, l, year?}]` 3~6개(F1·F2~F5·생산력 검정·지역 적응·품종 등록 / 분리·스크리닝·동정 …, 마지막이 신품종) · `tree_title`(선택) ·
  `check`(대비 품종·대조 균주) · `traits[{l, new, check, unit?, better}]` 1~5개(명세서 특성 조사표 값 그대로) · `traits_title` · `traits_note`.
  장면: teaser · tree · traits · features · apps.
- `sequence` (프라이머·진단): `problem{title, cards[{v, l, s}] 2~3개, src}` · `target` · `target_note` · `layout`(표적 부위 순서, 2곳 이상) ·
  `primers[{id, seq, regions}]`(서열번호의 실제 염기를 대문자로, 1~8개; `regions`는 `layout`에 있는 이름만) · `primers_title`/`primers_cap`(선택) · `field`(칩 2~4개) ·
  `result` 중 하나: `{kind: "tubes", tubes[{l, pos}], pos_color, neg_color, note, cap}`(육안 색 판독. 튜브 3~6개, 양성·음성이 모두 있어야 함.
  `pos_color`·`neg_color`는 `#RRGGBB` 16진 색만 — 명세서의 색 이름을 바꿔 적는다, 예: 보라 `#8e5bd6` · 하늘 `#56b8e6` · 노랑 `#f2cc60`.
  "보라색" 같은 색 이름은 검게 그려지므로 오류로 막는다) ·
  `{kind: "gel", ladder[bp], lanes[{l, bands[bp]}], note, cap}`(전기영동. 래더 3개 이상, 레인 3~8개, 밴드는 래더 범위의 ×0.8~1.2 안) ·
  `{kind: "ct", sensitivity/specificity[{l, ct}], *_title, *_note}` + 최상위 `cycles` · `cutoff`(실시간 PCR. 넷 다 필요).
  선택: `probe{seq, dye, sybr_pos{l, ct}, sybr_ntc[], pos[{l, ct}], ntc_n, left_title, right_title}`(프로브 비교 장면).
- `claim` (범용 — 다른 유형이 맞지 않는 모든 특허): 독립항의 구조 자체를 움직인다. **값은 등록 청구범위(biblio.json `claims`)가 먼저**, 없으면 공보 청구범위.
  `claim{no, preamble, elements[{n, d, ref?, x?, y?}], feature{idx, l}}` — `preamble`은 전제부(청구 대상, 짧게: "항원 단백질"),
  `elements` 3~5개는 독립항의 구성요소 순서대로(`ref`는 도면 부호가 있을 때, 없으면 순번이 표식이 됨),
  `feature.idx`는 특징부("~을 특징으로 하는" 부분, 신규한 구성)인 elements 번호(0부터, **일부만** — 나머지가 물러나야 특징부가 보임), `feature.l`은 특징부 한 줄 요약 ·
  `figure`(선택, 구성요소를 짚을 도면 하나) + `figcap` — 도면이 있으면 x·y가 있는 구성요소마다 도면 위 표식과 선으로 이어지고(x·y는 figmap 격자로 측정, 도면에 없는 구성요소는 x·y 없이),
  도면이 없으면 청구 대상의 틀 안에 구성 블록이 조립된다(화면에 "모식" 표기) ·
  `deps[{no, l, of?}]` 2~5개(종속항·인용항, 청구항 번호 순; `of`는 독립항이 아닌 앞의 항을 인용할 때 그 번호 또는 목록 — 그 행에서 가지가 나옴, 묶을 때 `no`는 "3·4"도 됨) ·
  `evidence{l, control, treated, u?, better, control_label?, treated_label?, src?}`(선택, 실시예의 대표 수치 하나 — 값 그대로, 새로 계산하지 않음) ·
  선택 제목: `anatomy_title`(기본 "청구항 N의 |구성") · `tree_title`(기본 "<전제부>의 |권리 범위") · `tree_note`(기본 "등록 청구범위 · 종속항은 요약").
  장면: teaser · anatomy · tree · features · apps.
- **개수·글자 한도**(넘으면 validate/sigcheck 오류 또는 화면 잘림):
  | 항목 | 개수 | 글자(한글 기준) |
  |---|---|---|
  | journey `stages` | 4~6 | `n` 10 · `cond` 24(약 17자를 넘으면 그 단계가 길어지고 다른 단계가 짧아짐, 모자라면 `validate.py` 경고) · `label` 12 |
  | loop `callouts` | 3~5 | `n` 10 · `d` 22 |
  | loop `run.flows` / `pts` | 1~3 / 3~6점 | `label` 8 |
  | loop `run.steps` | 3~5 | `n` 9 · `d` 18 |
  | loop `run.logic` / `rules` | 4 / 1~2 | 노드 8 · 규칙 22 |
  | loop `path.points` | 3~5 | `n` 12 · `d` 22 |
  | sequence `problem.cards` · `primers` · `field` | 2~3 · 1~8 · 2~4 | 카드 `l` 14 · `s` 20 |
  | sequence `layout` · `result.tubes` · `result.ladder` / `lanes` | ≥2 · 3~6(양성·음성 모두) · ≥3 / 3~8(밴드는 래더 범위 ×0.8~1.2 안) | 색 `#RRGGBB` |
  | formula `components` / `effects` | 2~6 / 1~4 | 성분 `n` 14 · `role` 18 · 효능 `l` 10 · `note` 12 |
  | lineage `steps` / `traits` | 3~6 / 1~5 | `gen` 8 · `l` 14 · 형질 `l` 10 · 품종명 10 |
  | claim `elements` / `deps` | 3~5 / 2~5 | `preamble` 14 · 구성 `n` 10 · `d` 20 · `feature.l` 24 · 종속 `l` 16 · `evidence.l` 12 · 라벨 10 · `src` 16 |
  | `title`·`parts_title`·`run.title`·`path.title` | — | `|`로 두 덩이, 합쳐 22 이내(`|` 뒤가 강조색) |
- **장면과 길이**(초. 자막 대본 키 = 장면. 자막은 장면 길이 − 약 1.5초 동안 머물므로 6초 장면이면 약 20자가 알맞다, 아래 `narration` 참고. 엔딩에는 자막 없음):
  - journey: teaser 6 · (route 7.5, 공정 편집이 있을 때) · journey 2.6+2.7×단계 수(최소 14) · proof 12 · (features 7, 공정 편집이 없을 때) · apps 6.5
  - loop: teaser 6 · parts 2.4+1.5×부품 수(최소 8) · run 13 · (path 8.5, 있을 때) · features 7 · apps 6.5 — **proof 장면은 없다**(써도 읽히지 않음)
  - formula: teaser 6 · mix 2.8+1.7×성분 수(9~13) · effect 3+1.8×효능 수(8.5~12) · features 7 · apps 6.5
  - lineage: teaser 6 · tree 3.2+1.6×단계 수(9~13) · traits 3+1.6×형질 수(8.5~12) · features 7 · apps 6.5
  - claim: teaser 6 · anatomy 3+1.8×구성 수(9~13) · tree 3+1.4×종속항 수(+1.6, evidence가 있을 때; 8~12) · features 7 · apps 6.5
  - sequence: teaser 6 · problem 6 · primers 2.6+1.9×프라이머 수(12~16) · (probe 9, 있을 때) · result 9.5 / tubes 8.5 / gel 9.5 · (features 7, 프로브가 없을 때) · apps 6.5
  - 영상 전체(장면 길이 합 − 겹침 0.5초씩): journey 49.5~54.8초 · loop 44.5~54.4초 · sequence 49.5~56.5초 · formula 41.0~46.7초 · lineage 41.0~47.3초 ·
    claim 40.5~47.1초. 그 영상의 정확한 길이는 빌드 때 출력되는 `built (S · <유형> · <total>s)`.
- `narration`(시그니처 안, 권장): 장면별 한 줄 대본. 키는 위 장면 이름(teaser · route/journey · parts/run/path · problem/primers/probe/result/tubes/gel · mix/effect · tree/traits · anatomy/tree(claim) ·
  proof · features · apps 중 그 영상에 있는 것). **(장면 길이 − 2초) × 약 5자 안팎**이 알맞다(공백·문장부호 제외. 예: teaser 6초 → 20자, apps 6.5초 → 22,
  features 7초 → 25, route 7.5초 → 27, proof 12초 → 50, journey 16.1초 → 70, 18.8초 → 84 — 예시 137의 대본이 이 분량이다).
  자막이 머무는 시간은 장면 길이 − 약 1.5초이고 초당 약 9자까지 읽히는 것으로 보므로, 이보다 길게 쓰면 뒤 문장부터 잘린다.
  쓴 뒤 `python -I tools/narration.py --check-captions <파일>`로 장면마다 읽을 시간 안에 들어가는지 확인한다(`필요한 시간/가능한 시간`; "cut"이나 "NO FIT"이 나온 줄은 줄인다).
  숫자·단위는 화면과 같은 표기로(“100~105℃”, “%”). 없으면 시그니처 데이터로 자동 대본.
  그 장면을 일부러 비우려면 값을 빈 문자열 `""`(또는 `null`)로 둔다(자막 없음). 문장부호만 있는 줄(`"."`)은 비운 것으로 보지 않고 자동 대본으로 바뀐다.
- 모식도인 부분(부위 배치, 물방울 경로)은 화면에 "모식"이라고 표기된다. 곡선은 Ct 값에서 문턱선을 지나도록 그린다.

## 줄 나눔 (여러 줄 글은 줄마다 분량을 고르게)
- 자동으로 줄이 바뀌는 글(제목·설명·자막)은 영상에서 줄 길이가 고르게 나뉜다(`text-wrap: balance`). 따로 할 일은 없다.
- `<br />`로 직접 끊는 글(item.s, app.s 등)은 **줄마다 글자 수가 비슷하게** 끊는다. 긴 줄 아래 한두 낱말만 남기지 않는다
  ("쌀 소비를 늘리는 새 원료<br />맥주" ✗ → "쌀 소비를 늘리는<br />새 원료 맥주" ✓). 짧은 줄이 긴 줄의 절반에 못 미치면 storycheck가 '줄 길이 불균형'으로 알린다.
- 뜻이 이어지는 말(꾸미는 말+꾸밈 받는 말, 수치+단위)은 한 줄에 둔다. 고르게 맞추려고 낱말 중간을 끊지 않는다.

## 작성 후 자체 점검
- `python -I tools/validate.py data/content/<파일>.json` — 구조·글자 수(넘으면 빌드하지 않음)
- `python -I tools/storycheck.py data/content/<파일>.json` — 이야기와 대본:
  - **오류**(고쳐야 빌드됨): 명세서에 없는 배수·증감률("38% 감소", "2배"), 명세서에 없는 과장 표현(획기적·최고·최초 등), 청구항 용도 표시 3개 초과
  - **확인**: 영상에 나오는 수치 가운데 명세서 글(`fulltext.txt`·`biblio.json`)에서 찾지 못한 것 — 명세서를 다시 열어 그 값이 있는지 본다(표가 그림이라 글에 없을 수 있다. 있으면 그대로 두고, 없으면 고친다)
  - **주의**: 대본이 없는 장면, 문장으로 끝나지 않는 줄, 40자 넘는 문장, 수치 4개 이상·나열식 문장, 화면에 없는 수치, 화면 글자를 그대로 옮긴 줄,
    장면끼리 같은 문장, 그 장면 화면의 말이 하나도 없는 자막, 같은 내용이 두 번 나오는 칩·단계·강점·활용
  - '확인'과 '주의'는 0건이 될 때까지 고치는 것이 기준이다. 남길 때는 이유를 `notes`에 적는다.
- JSON 문법 유효, 모든 수치를 명세서에서 다시 찾아 확인
