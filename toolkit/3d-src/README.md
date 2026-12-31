# 3D 제작 소스 (템플릿 L · M · N)

템플릿 L(분해도)·M(단면 투시)·N(디오라마)의 3D 장면은 영상 페이지 안에서 three.js로 그려집니다. 영상을 만드는 PC에는
아무것도 더 설치하지 않습니다. 이 폴더는 `assets/vendor/`에 들어 있는 3D 자료를 **다시 만들 때만** 쓰는 원본입니다.

| 결과물 (`assets/vendor/`) | 원본 | 만드는 도구 | 쓰는 템플릿 |
|---|---|---|---|
| `three.iife.min.js` | npm `three@0.188.0` (MIT) | esbuild로 한 파일로 묶음 | L · M · N |
| `s3d.js` | 직접 작성(이 저장소) | 없음. 그대로 편집 | L · M · N |
| `flow.js` | `cpp/flow.cpp` | g++ (C++17) | M |
| `props.js` | `blender/props.py` | Blender 파이썬 모듈 `bpy` | N |

## 다시 만드는 방법

```bash
# three.js 한 파일 묶음 (버전을 올릴 때만. build_3d.py의 VENDOR 해시도 같이 고칩니다)
npm pack three@0.188.0 && tar xzf three-0.188.0.tgz && cd package
npx esbuild@0.25.5 ./build/three.module.js --bundle --format=iife --global-name=THREE --minify --legal-comments=inline --outfile=three.iife.min.js
```

```bash
# M의 입자 경로 (결과는 실행할 때마다 같습니다)
cd toolkit/3d-src/cpp && g++ -O2 -std=c++17 flow.cpp -o flow && ./flow > ../../assets/vendor/flow.js
```

```bash
# N의 소품 (Blender 설치 없이 파이썬 모듈만으로 실행. 약 20초)
pip install bpy==5.3.1
cd toolkit/3d-src/blender && python3 props.py ../../assets/vendor/props.js
```

## 무엇을 어디서 고치나

- **L의 부품 모양**: `s3d.js`의 `KIT`. 부품 하나는 가로 1.1 × 높이 1.2 × 깊이 1.0 안에 바닥(y=0)을 딛고 섭니다.
  어떤 낱말이 어떤 부품이 되는지는 `scripts/build_3d.py`의 `KINDS`.
- **M의 칸 속 모양**: `s3d.js`의 `ZONE`, 낱말 대응은 `build_3d.py`의 `ZONES`. 입자의 움직임은 `cpp/flow.cpp`
  (한 입자의 일생을 "길을 따라 얼마나 갔나·중심선에서 얼마나 벗어났나"로 구워 두므로 칸 수가 달라도 한 번 구운 자료를 씁니다).
- **N의 소품 모양**: `blender/props.py`. 소품마다 `prop("이름")` 뒤에 상자·원통·구로 쌓습니다. `ACC` 색 면은 렌더 때
  영상의 강조색이 됩니다. 음영(AO)은 Cycles로 정점 색에 구워 넣습니다. 소품을 어디에 놓을지와 공정 단계가 서는 자리는
  `s3d.js`의 `SITES`, 어떤 낱말이 어느 현장이 되는지는 `build_3d.py`의 `SITES`.

## 지켜야 할 것

- 장면은 타임라인 시간만으로 그립니다. `Math.random`, 시계, 한 트윈의 `onUpdate`에 그리기를 걸지 않습니다
  (`tl.eventCallback("onUpdate", draw)`만). 그래야 몇 번을 렌더해도 같은 영상이 나옵니다.
- 모형은 낱말로 고른 **개념 모형**입니다. 3D가 나오는 장면마다 "3D 개념 모형 · 실제 형상은 명세서 도면 참조"를 적습니다.
- Blender(GPL)와 g++은 자료를 만드는 도구일 뿐 배포물에 들어가지 않습니다. 배포되는 것은 three.js(MIT)와 이 저장소가 만든 자료입니다.
