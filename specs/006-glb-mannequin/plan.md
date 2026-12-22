# Implementation Plan: 경보 상세 3D 착의 모델을 연령별 마네킹과 의상 파츠로 개선

**Branch**: `docs/006-glb-mannequin` | **Date**: 2026-12-22 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `$speckit-plan` command; its definition describes the execution workflow.

## Summary

001의 `Figure3D.vue`와 `utils/appearance3d.js`를 고쳐, 긴팔·긴바지·운동화(또는 종류 미상) 착의는 GLB 마네킹으로 그리고 그 밖은 기존 도형 인형, WebGL이 없으면 기존 SVG로 대체한다. 마네킹 파일은 Vite `?url`로 주소만 번들에 넣고, `GLTFLoader`는 상세에서 마네킹이 필요할 때만 동적으로 불러온다. 몸·상의·하의는 `morphTargetDictionary`에서 `THIN`·`HEAVY`를 이름으로 찾아 마름 1/0, 보통·미상 0/0, 통통 0/1을 넣고, 신발은 고정한다. 키 배율과 부위별 `colorKey` 색은 그대로 쓰고, 도형 인형용 `width` 배율은 마네킹에 적용하지 않는다.

**US4~US6(연령·걷기·의상 파츠, 2026-12-22 합침)**: 상세가 `missingPerson.age`를 넘기고, 연령 구간(유아 0~6, 어린이 7~12, 청소년 13~18, 성인 19~64, 고령자 65+, 나이 미상은 성인 + "연령 미상")의 `mannequin/mobile/<연령>/` 폴더(meshopt 압축본)에서 몸(`base.glb`, 걷기 클립 포함)과 착의 종류에 맞춘 파츠(상의·하의·신발 각 하나, 모자·가방·안경·마스크·보조기구는 있을 때)만 받아 `SkeletonUtils.clone`으로 복제하고 모형 브랜치의 `assemble.mjs`로 몸 뼈대에 묶는다. 파츠는 41종이라 회색 기본 파츠는 하의 교복·고무신처럼 파츠 없는 단어에만 남는다. 모든 파츠에 같은 체형 변형, 파츠마다 칠할 주 재질 하나(장식 재질은 모형 색), 드러난 팔·다리·발은 몸 재질. 배율은 `heightCm / 구간 기준 키` 한 번. `AnimationMixer`로 `WalkCentered`를 버튼 없이 계속 반복하며, 보일 때만 초당 30프레임으로 그리고 탭 숨김·화면 밖이면 멈춘다. 몸이나 파츠 하나라도 실패하면 도형 인형, WebGL이 없으면 SVG. 이 확장으로 US1의 성인 정지 모형 `mannequin.glb`와 `walk/*.glb`는 상세에서 쓰지 않는다(아래 "연령·걷기·의상 파츠 확장").

로드는 모듈 단위로 한 번만 하고(공유 원본), 각 상세는 복제본에 자기 재질을 입힌다. 요청 순번으로 늦은 로드를 버리고, 떠날 때 재질·기하 GPU 자원과 렌더러를 해제한다. 001의 변경 시에만 렌더링을 유지하고 DPR 상한을 1.5로 낮춘다. 서버와 계약 변경은 없다.

## Technical Context

**Language/Version**: 화면 JavaScript(ES2022), Vue 3.5 (001과 같다)

**Primary Dependencies**: 기존 three 0.187(`three/addons/loaders/GLTFLoader.js`, `OrbitControls`), Vite 8(`?url` 자산 가져오기). 새 패키지를 추가하지 않는다(기존 `package-lock.json` 로컬 변경을 건드리지 않기 위해서도 필요하다).

**Storage**: 없음. 모형 파일 `mannequin/mannequin.glb`(약 400KB, 텍스처 없음, 메시 4개)는 frontend 저장소 정적 자산이다.

**Testing**: 연령 구간·0세·나이 없음·연령별 배율만 새 패키지 없이 Node 내장 `node --test`로 자동 검사(research 15). 나머지 화면 동작은 SDD 12/20 합의대로 MR 재현. 브라우저 창에서 개발 서버로 quickstart 시나리오를 재현하고, 자원 해제는 개발 모드에서만 노출하는 `renderer.info`로 확인한다. 커밋 전 `npm run lint`(pre-commit 훅과 같음)와 `npm run build`.

**Target Platform**: 모바일(360px) 및 PC 브라우저, WebGL 1/2

**Project Type**: 웹 서비스의 화면 저장소 단독 변경

**Performance Goals**: 정지 상태 렌더 0회(회전·변경·크기 변경 때만 1프레임). DPR 상한 1.5. 상세 외 화면에서 GLB 요청 0건.

**Constraints**: 얼굴·머리카락 없음(헌법 II). 원문·사진·칩은 모형 준비를 기다리지 않는다. 모형 브랜치 합류 전에는 이 변경을 master에 병합·배포하지 않는다(GLB가 저장소에 없으면 빌드가 깨진다). 백엔드 변경 없음.

**Scale/Scope**: 파일 3개 수정(`Figure3D.vue`, `appearance3d.js`, `AlertDetailView.vue`), 2개 추가(`components/alert/mannequin.js`, `utils/appearance3d.test.js`).

**작업 환경 제약** (research 1):
- Codex가 `../frontend` 작업 폴더에서 `feature/mannequin-phase1`로 `mannequin/`을 작업 중이다. 그 폴더에서 브랜치 전환·stash를 하지 않는다. `../frontend-006`에 별도 worktree를 만들어 `origin/master`에서 `feature/006-glb-mannequin`을 딴다.
- 모델이 아직 커밋되지 않았으므로 원본 `../frontend/mannequin/mannequin.glb` 한 파일만 worktree의 같은 상대 경로(`mannequin/mannequin.glb`)에 시험용으로 복사하고 커밋하지 않는다. 원본 `mannequin/`과 기존 `package-lock.json` 변경은 건드리지 않는다.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 원칙 | 확인 내용 | 설계 전 | 설계 후 |
| --- | --- | --- | --- |
| I. 조회와 참여 권한 구분 | 상세는 비로그인 조회 그대로다. 권한 변화 없음 | 통과 | 통과 |
| II. 원문과 기록의 한계 표시 | 파츠 41종에도 눈·코·입 메시가 없다(안경·선글라스는 테 `Frames`·렌즈, 마스크는 천과 귀걸이 끈뿐, research 18). 색 키가 없는 모자·가방·안경·마스크·보조기구는 회색으로 칠해 추출된 정보처럼 보이지 않게 한다. GLB에 머리·얼굴 형상이 없음을 확인했다(메시 4개: Body, Top_LongSleeve, Bottom_Pants, Shoes, 텍스처 없음). 배지 "참고용 착의 모델 (얼굴 비재현)"과 "체형 미상" 유지. 미상 회색 `#9CA3AF`. 표현할 수 없는 옷차림은 마네킹으로 그리지 않고 도형 인형으로 돌려 원문과 어긋난 단서를 주지 않는다. 원문·사진은 모형과 무관하게 먼저 보인다 | 통과 | 통과 |
| III. 해제와 파기 | 해제 경보는 001·005대로 상세가 열리지 않아 3D도 그리지 않는다. 화면 이동 시 이전 경보의 색·체형을 남기지 않고 늦은 로드를 버린다(FR-009~011) | 통과 | 통과 |
| IV. 한 사람이 한 기능 | A가 화면과 검증 절차를 맡고 B가 다른 기기에서 재현한다. 모형 파일은 모형 브랜치 소유라 고치지 않는다. B 소유 파일(client.js, 라우터 가드, 레이아웃 등)은 건드리지 않는다 | 통과 | 통과 |
| V. 실제 공공 API 수집 | 해당 없음 | 통과 | 통과 |

위반 없음. Complexity Tracking은 비워 둔다.

## Project Structure

### Documentation (this feature)

```text
specs/006-glb-mannequin/
├── plan.md              # 이 파일
├── research.md          # Phase 0
├── data-model.md        # Phase 1: 3D 표현 선택(figureSpec) 모양
├── quickstart.md        # Phase 1: 재현 절차
├── contracts/
│   └── figure3d.md      # Figure3D 화면 계약(입력, 모드, 대체 순서, 정리)
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
../frontend-006/                         # ../frontend의 별도 worktree, feature/006-glb-mannequin
├── mannequin/mannequin.glb              # 시험용 복사본. 커밋하지 않는다(모형 브랜치 소유)
└── src/
    ├── utils/appearance3d.js            # figureSpec에 mode 판정·morph 가중치 추가, 운동화 외 신발 판정
    ├── components/alert/
    │   ├── mannequin.js                 # 새 파일: GLB 지연 로드·공유 캐시·복제·morph·색 적용
    │   └── Figure3D.vue                 # 마네킹/도형/SVG 분기, 순번 가드, DPR 1.5, 정리
    └── views/AlertDetailView.vue        # <Figure3D :key="alert.alertId"> 한 줄
```

**Structure Decision**: 화면 코드는 `../frontend` 저장소에 있고, 이번에는 그 저장소의 별도 worktree `../frontend-006`에서 작업한다. 서버(`../backend`)는 바뀌지 않는다. artifact 안에 `frontend/` 폴더를 만들지 않는다.

## 구현 순서

1. **Setup**: worktree 생성, GLB 시험용 복사(커밋 제외), 의존성 설치는 기존 `node_modules`를 쓰지 않고 worktree에서 `npm ci`(lock 그대로) 후 개발 서버 확인.
2. **Foundational**: `appearance3d.js`에 `mode`와 `morph` 추가, `mannequin.js` 로더 작성.
3. **US1**: `Figure3D.vue` 마네킹 경로, 색·morph·키 배율, DPR 1.5.
4. **US2**: 도형/SVG 대체, 로딩 중 표시, 원문·사진 우선 확인.
5. **US3**: 순번 가드, 경보 전환 초기화(`:key`), 자원 해제, 상세 외 미로딩 확인.
6. **Polish**: 360px, lint·build, quickstart 재현, MR 본문에 "모형 브랜치 합류 후 병합" 명시.

## 병합·배포 조건

- 이 기능의 frontend MR은 모형 브랜치(`feature/mannequin-phase1`)의 GLB 커밋이 master에 들어간 뒤, 또는 그 브랜치 위로 rebase한 뒤에만 병합한다. 그 전에는 Draft로 둔다.
- GLB가 모형 브랜치에서 다른 경로로 커밋되면 `mannequin.js`의 `?url` 경로 한 줄만 맞춘다.
- 사용자 요청 없이 커밋·푸시·MR 생성을 하지 않는다.

## 연령·걷기·의상 파츠 확장 (US4~US6)

**Primary Dependencies**: three 0.187의 `GLTFLoader`, `SkeletonUtils`(`three/addons/utils/SkeletonUtils.js`), `AnimationMixer`, 압축 해제기 `three/addons/libs/meshopt_decoder.module.js`(three에 포함, research 19). Vite `import.meta.glob`의 `?url`. 모형 브랜치의 `mannequin/assemble.mjs`(조립 함수, 그대로 가져다 쓴다). 새 패키지 없음.

**Storage**: 없음. `mannequin/mobile/{infant,child,teen,adult,senior}/`의 `base.glb`와 파츠 41종(연령당 42개, 파일 7~144KB, meshopt 압축)은 모형 브랜치 소유 정적 자산이다(research 18). 검수용 원본 `wardrobe/`는 쓰지 않는다.

**Testing**: 연령 구간·키 배율·착의 종류 매핑(41종, 우선순위, 원피스, 손가방+보행기)은 `appearance3d.js`의 순수 함수라 Node 내장 테스트(`node --test`)로 고정한다. 파츠 키별 주 재질 표는 같은 테스트가 다섯 연령 GLB의 JSON 머리를 `fs`로 읽어 대조한다(research 20, 새 패키지·lock 변경 없음). 화면 동작(조립, 색, 걷기, 회전, 전환, 숨김, 자원, 요청 수·용량, 그리기 빈도)은 quickstart 재현으로 확인한다. 커밋 전 `npm run lint`, `npm run build`.

**Target Platform**: 모바일(360px)·PC 브라우저, WebGL

**Project Type**: 화면 저장소 단독 변경

**Performance Goals**: 착장 내려받기 500KB 이하(모형 검사 최대 415,224바이트), 삼각형 12,000개 이하(검사 최대 11,938). 걷는 중 보일 때 초당 30프레임 목표·그 이상 그리지 않음, 숨김·화면 밖·정지 상태 렌더 0회. DPR 상한 1.5. 같은 파일 중복 요청 0건. 실시간 그림자 없음.

**Constraints**: 얼굴 없음, 연령·걷기 예시 문구(헌법 II). 미상 정보를 추출된 것처럼 보이지 않게 회색 처리. 기존 도형 인형용 `width`·`height` 배율은 GLB에 곱하지 않는다. 모형 브랜치 합류 전 배포 금지. 백엔드·API 변경 없음.

**Scale/Scope**: `appearance3d.js`, `mannequin.js`, `Figure3D.vue`, `AlertDetailView.vue` 수정, `appearance3d.test.js` 추가.

**작업 위치**:
- US1~US3과 같은 worktree `../frontend-006`(브랜치 `feature/006-glb-mannequin`)에서 이어 한다.
- 모형이 커밋되지 않았으면 `mobile/*/*.glb`와 `assemble.mjs`만 worktree의 같은 상대 경로에 복사하고 커밋하지 않는다(research 9). 예전에 복사한 `wardrobe/`는 지운다.

구현 순서: Setup(파츠 복사) → Foundational(`appearance3d.js` 연령 구간·배율·착장 매핑과 Node 테스트) → US4·US6(`mannequin.js` 착장 로드·조립·재질, Figure3D 나이·배율·문구·카메라, 상세 `:age`) → US5(믹서 반복, 30프레임 루프, 숨김·화면 밖 정지, 정리) → Polish(15가지 조합, 360px, 측정, lint·build·test).

### 파츠 41종 반영 (2026-12-22 저녁)

- spec FR-026~FR-030·US2·US6 개정에 맞춘다. 바뀌는 코드는 같은 파일이다: `appearance3d.js`(단어 목록·우선순위·원피스·특징 슬롯), `mannequin.js`(경로 `mobile/`, 압축 해제기, 슬롯 키 9개, 파츠별 주 재질 칠하기), `appearance3d.test.js`(매핑과 재질 표 대조). `Figure3D.vue`는 카메라 높이에 보조기구·원피스 착장 확인만 더한다.
- 모프(`TUCKED`·`UNDER_COAT`·`GRIP_*`)와 보조기구 걷기 보정은 모형 브랜치 `assemble()`이 맡고 화면은 체형만 넘긴다(research 21).
- 순서: 시험용 `mobile/` 복사 → 매핑·재질 표와 테스트 → 로더·칠하기 → quickstart R8 재현 → lint·build·test.

## Complexity Tracking

없음.
