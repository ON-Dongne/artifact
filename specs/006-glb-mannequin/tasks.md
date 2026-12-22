# Tasks: 경보 상세 3D 착의 모델을 연령별 마네킹과 의상 파츠로 개선

**Input**: Design documents from `specs/006-glb-mannequin/`
**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/figure3d.md](./contracts/figure3d.md), [quickstart.md](./quickstart.md)

**Tests**: US1~US3은 자동 테스트를 만들지 않는다. US4·US6의 연령 구간·배율·착장 매핑만 `node --test`로 고정한다(T018). 명세 "확인 방법"대로 화면 동작은 quickstart 재현으로 확인한다(SDD 12/20 합의).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 다른 파일이고 앞선 미완료 작업에 기대지 않아 병렬 가능
- **[Story]**: US1, US2, US3

## Path Conventions

- 화면 코드는 `../frontend` 저장소다. 이번 기능은 그 저장소의 별도 worktree `../frontend-006`(브랜치 `feature/006-glb-mannequin`)에서만 고친다. `../frontend` 작업 폴더(Codex의 `feature/mannequin-phase1`, 미추적 `mannequin/`, 로컬 수정 `package-lock.json`)는 브랜치 전환·stash·수정하지 않는다.
- 서버(`../backend`)는 바뀌지 않는다. artifact 안에 `frontend/` 폴더를 만들지 않는다.
- 사용자 요청 없이 커밋·푸시·MR 생성을 하지 않는다.

---

## Phase 1: Setup

- [X] T001 `../frontend`에서 `git worktree add ../frontend-006 -b feature/006-glb-mannequin origin/master`로 별도 worktree를 만든다. `../frontend`의 현재 브랜치와 `git status`가 전후로 같은지 확인한다 (research 1)
- [X] T002 모형 커밋 여부를 `git -C ../frontend log --all -- mannequin/mannequin.glb`로 확인하고, 커밋이 없으면 `../frontend/mannequin/mannequin.glb` 한 파일만 `../frontend-006/mannequin/mannequin.glb`로 복사한다. 이 파일은 `git add`하지 않고 다른 `mannequin/` 파일은 복사하지 않는다 (research 1)
- [X] T003 `../frontend-006`에서 커밋된 lock 그대로 `npm ci`를 하고 `npm run dev`로 상세 화면이 뜨는지 확인한다. `../frontend/package-lock.json`은 건드리지 않는다

---

## Phase 2: Foundational

- [X] T004 `../frontend-006/src/utils/appearance3d.js`의 `figureSpec`에 [data-model.md](./data-model.md) `FigureSpec.shoesKind`(운동화 외 신발 단어 판정), `FigureSpec.morph`(체형 단계별 THIN/HEAVY 가중치), `FigureSpec.mode`(지원 판정)를 더한다. 기존 `FigureSpec.width`·`FigureSpec.height`·색 필드는 그대로 둔다 (FR-001, FR-003, FR-006)
- [X] T005 [P] `../frontend-006/src/components/alert/mannequin.js`를 새로 만든다. `mannequin/mannequin.glb?url` 주소, `GLTFLoader` 동적 import, 모듈 단위 1회 로드 프로미스(실패 시 비움), `createMannequin(THREE, spec)`(원본 `clone(true)`, 부위별 새 `MeshStandardMaterial`, Body·Top_LongSleeve·Bottom_Pants에 `morphTargetDictionary` 이름 조회로 [data-model.md](./data-model.md) `FigureSpec.morph` 적용, Shoes 고정, 그룹 `scale`에 `FigureSpec.height`), `disposeMannequin(group)`(자기 재질 dispose, 공유 기하는 GPU 해제만)을 둔다. `FigureSpec.width`는 쓰지 않는다 (research 2~5, FR-002~004, FR-011)

**Checkpoint**: spec과 로더가 준비되면 Figure3D 분기를 붙일 수 있다.

---

## Phase 3: User Story 1 - 마네킹으로 착의 색과 체형을 알아본다 (Priority: P1) 🎯 MVP

**Goal**: 긴팔·긴바지·운동화(또는 종류 미상) 착의가 GLB 마네킹으로 색·체형·키를 반영해 보이고, 앞·옆·뒤와 드래그로 돈다.

**Independent Test**: quickstart R1.

- [X] T006 [US1] `../frontend-006/src/components/alert/Figure3D.vue`의 그리기를 모드별로 나눈다. `spec.mode === 'mannequin'`이면 `mannequin.js`로 마네킹을 만들어 장면에 넣고, 아니면 기존 `buildFigure`를 쓴다. 배지·앞·옆·뒤 버튼·드래그·온디맨드 렌더는 그대로 둔다 (FR-001~005, T004, T005 다음)
- [X] T007 [US1] 같은 파일에서 `setPixelRatio` 상한을 1.5로 낮추고, 개발 모드에서만 `window.__figure3d = { mode, info: renderer.info }`를 두고 정리 때 지운다 (FR-013, research 8)
- [X] T008 [US1] quickstart R1을 재현한다. 마름·보통·통통·미상 굵기 차이, 신발 고정, 부위별 색, 미상 회색, 얼굴 없음, "체형 미상", 회전을 확인한다

---

## Phase 4: User Story 2 - 표현할 수 없는 경우에도 착의 정보가 끊기지 않는다 (Priority: P1)

**Goal**: 지원하지 않는 옷차림은 도형 인형, GLB 실패는 도형 인형, WebGL 실패는 SVG. 원문·사진·칩은 모형을 기다리지 않는다.

**Independent Test**: quickstart R2.

- [X] T009 [US2] `../frontend-006/src/components/alert/Figure3D.vue`에 표시 상태(`loading`/`mannequin`/`shapes`/`svg`)를 두고, 마네킹 로딩 중에는 무대를 비우고 안내를 "모형을 불러오는 중이에요"로 바꾼다. 로드·파싱 실패 시 `buildFigure`로 내려가고, WebGL 생성 실패나 three import 실패는 기존 SVG로 둔다 ([contracts/figure3d.md](./contracts/figure3d.md) 표시 규칙, FR-006~008, T006 다음)
- [X] T010 [US2] quickstart R2를 재현한다. 반소매·반바지, 점퍼, 운동화 외 신발 경보의 도형 인형과 `.glb` 요청 없음, `.glb` 차단 시 도형, WebGL 끔 시 SVG, 느린 네트워크에서 사진·원문·칩 우선 표시를 확인한다

---

## Phase 5: User Story 3 - 경보를 옮겨 다니거나 떠나도 이전 착의가 남지 않는다 (Priority: P2)

**Goal**: 경보 전환 시 초기화, 늦은 로드 무시, 자원 해제, 상세 외 미로딩.

**Independent Test**: quickstart R3.

- [X] T011 [US3] `../frontend-006/src/components/alert/Figure3D.vue`에 그리기 순번을 두어, 비동기 로드가 끝났을 때 순번이 다르거나 언마운트됐으면 결과를 장면에 넣지 않고 바로 해제한다. 언마운트 시 진행 중 로드를 무효로 하고 마네킹·도형 자원, 컨트롤, ResizeObserver, 렌더러를 해제하고 `forceContextLoss()`로 컨텍스트를 돌려준다 (FR-010, FR-011, research 4·7, T009 다음)
- [X] T012 [P] [US3] `../frontend-006/src/views/AlertDetailView.vue`의 `<Figure3D>`에 `:key="alert.alertId"`를 단다 (FR-009, research 7)
- [X] T013 [US3] quickstart R3을 재현한다. 경보 간 바로 이동, 로딩 도중 이탈, 순서 역전(느린 네트워크에서 A→B 이동), 10회 왕복 뒤 `renderer.info.memory`, 상세 외 화면 `.glb` 요청 0건을 확인한다 (SC-004, SC-005)

---

## Phase 6: Polish

- [X] T014 quickstart R4로 360px·375px 모바일 화면에서 배지·버튼·안내 겹침과 정지 상태 재렌더 없음을 확인한다 (SC-006)
- [X] T015 `../frontend-006`에서 `npm run lint`와 `npm run build`를 통과시키고, `git status`에 `mannequin/`이 추적 대상으로 들어가지 않았는지, `../frontend`의 상태가 처음과 같은지 확인한다
- [X] T016 결과를 공유 노트와 이 tasks.md 체크에 남긴다. MR을 올릴 때는 Draft로 두고 "모형 브랜치 GLB가 master에 들어온 뒤 병합, 그 전 배포 금지"를 본문에 적는다(사용자 요청 시에만 커밋·MR)

---

## Phase 6: 연령·걷기·의상 파츠 Setup

- [X] T017 모형 커밋 여부를 확인하고 커밋 전이면 `../frontend/mannequin/wardrobe/*/*.glb`와 `assemble.mjs`만 `../frontend-006/mannequin/`의 같은 상대 경로에 복사하고, US1 때 복사한 `../frontend-006/mannequin/mannequin.glb`는 지운다. `git add`하지 않는다. 연령별 15개 파일의 메시·재질·체형 변형과 base의 `WalkCentered`를 다시 확인하고, `../frontend`의 브랜치·`git status`·`package-lock.json` md5를 전후로 기록한다 (research 9·10)

## Phase 7: Foundational

- [X] T018 [P] `../frontend-006/src/utils/appearance3d.test.js`를 `node:test`·`node:assert`로 만든다. 연령 경계(0, 6, 7, 12, 13, 18, 19, 64, 65, 120), 미상(`null`, `undefined`, -1, 3.5, 121, "9"), 배율(키 없음 1, 130/134, 158/158, 170/158, 300→210/170), 착장 매핑(spec FR-026 표의 줄마다 하나, 겉옷 우선, 파츠 없음 회색, 모자·벙거지·가방, 안경은 파츠 없음)을 검사한다. 먼저 실패를 확인한다 (data-model.md `AgeGroup`, `Outfit`, `FigureSpec.modelScale`)
- [X] T019 `../frontend-006/src/utils/appearance3d.js`에 `AGE_GROUPS`, `ageGroupOf`, `outfitOf`를 더하고 `figureSpec(appearance, age)`에 `ageGroup`, `ageUnknown`, `modelScale`, `level`, `outfit`과 회색 처리를 넣는다. `mode`는 늘 `mannequin`, 도형용 필드는 `outfit`에서 만든다. T018이 통과해야 한다 (FR-006, FR-014~FR-016, FR-026, FR-027, data-model.md)

## Phase 8: User Story 4·6 - 연령 모형과 의상 파츠 (Priority: P1)

**Goal**: 나이에 맞는 연령 몸에 착의 종류대로 파츠를 조립하고 슬롯별 색·체형·배율을 입힌다.

**Independent Test**: quickstart R5·R7

- [X] T020 [US4] `../frontend-006/src/components/alert/mannequin.js`를 착장 로더로 바꾼다. `mannequin.glb` 가져오기를 빼고 `import.meta.glob` 주소 지도, 파일별 로드 캐시, `GLTFLoader`·`SkeletonUtils` 동적 import, `loadOutfit(spec)`, `createOutfit(THREE, loaded, spec)`(SkeletonUtils.clone → `assemble` → 재질 이름별 새 재질 → `modelScale`), `disposeOutfit`(재질·기하 GPU·스켈레톤)를 둔다 (FR-017, FR-019, FR-025, FR-028~FR-030, research 12)
- [X] T021 [US4] `../frontend-006/src/components/alert/Figure3D.vue`에 `age` prop을 받아 `figureSpec(appearance, age)`를 쓰고, 착장 로드·조립으로 바꾸고, "연령 미상" 배지, 모형 높이 기준 카메라 맞춤(무대를 꽉 채우고 안내 문구 위)을 넣는다. 기준 키는 표시하지 않는다 (FR-015~FR-018, FR-021, FR-031, research 14)
- [X] T022 [P] [US4] `../frontend-006/src/views/AlertDetailView.vue`의 `<Figure3D>`에 `:age="person?.age ?? null"`을 넘긴다 (FR-014)
- [X] T023 [US6] quickstart R5·R7(1~5, 7)을 재현해 연령·착장·색·피부·요청 수·용량을 확인한다

## Phase 9: User Story 5 - 계속 제자리걸음 (Priority: P2)

**Goal**: 버튼 없이 계속 걷고, 보일 때만 초당 30프레임으로 그린다.

**Independent Test**: quickstart R6, R7-6

- [X] T024 [US5] `../frontend-006/src/components/alert/Figure3D.vue`에서 클립이 있으면 `AnimationMixer`로 `WalkCentered`를 반복 재생하고, 걷는 중이고 보일 때만 30프레임 루프를 돌린다. 정지 시 변경 시 1회 렌더 유지 (FR-013, FR-020, FR-022, FR-024, research 13)
- [X] T025 [US5] 같은 파일에 `visibilitychange`와 무대 `IntersectionObserver`로 숨김·화면 밖 정지와 재개를 넣는다 (FR-023)
- [X] T026 [US5] 같은 파일의 정리 경로(spec 변경·순번 무효·언마운트)에 믹서 `stopAllAction`·`uncacheRoot`, 루프 취소, 관찰자·리스너 해제를 더하고 개발 모드 노출에 `ageGroup`, `outfit`, `walking`, `visible`, `mixerTime`, `renders`를 더한다 (FR-023, contracts/figure3d.md)
- [X] T027 [US5] quickstart R6과 R7-6을 재현한다

## Phase 10: Polish

- [X] T028 quickstart R4·R7-7(360×800)로 배지·버튼·두 줄 안내 겹침과 모형 잘림을 확인한다
- [X] T029 `npm run lint`, `npm run build`, `node --test src/utils/appearance3d.test.js`를 통과시키고, 빌드 결과에 GLB가 미리 받기 목록(precache)에 들지 않는지 본다
- [X] T030 측정값(요청 수, 내려받기 합계, draw call, 삼각형, 그리기 빈도)과 미검증 항목(실기기 FPS, 관통 판정 한계)을 이 파일 끝 구현 기록과 공유 노트에 나눠 남긴다. MR은 사용자 요청 때만 (SC-011, SC-013, SC-014)

## Phase 11: 파츠 41종 Setup

- [X] T031 모형 브랜치가 `mobile/`을 커밋했는지 `git -C ../frontend log --all -- mannequin/mobile`로 확인하고, 커밋 전이면 `../frontend/mannequin/mobile/*/*.glb`와 `assemble.mjs`만 `../frontend-006/mannequin/`의 같은 상대 경로에 복사한다(커밋하지 않음). 예전 시험용 `../frontend-006/mannequin/wardrobe/`는 지운다. 작업 전후 `../frontend`의 브랜치·`git status`·`package-lock.json` md5를 기록한다 per research 18, quickstart "연령·걷기·의상 파츠 준비"

## Phase 12: 파츠 41종 Foundational

- [X] T032 [P] `../frontend-006/src/components/alert/mannequinParts.js`를 새로 만든다. 파츠 키마다 칠할 주 재질과 슬롯을 [data-model.md](./data-model.md) "재질 슬롯" 표대로 담은 순수 객체 `PART_MATERIAL`과 슬롯 이름 목록만 둔다(three·Vite 의존 없음) per research 20
- [X] T033 [P] `../frontend-006/src/components/alert/mannequinParts.test.js`를 `node:test`·`node:fs`로 만든다. `../../../mannequin/mobile/<연령>/<키>.glb` 다섯 연령 모두에서 GLB JSON 머리(바이트 12의 길이, 20부터 JSON)를 읽어 `PART_MATERIAL`의 키마다 파일이 있고 주 재질 이름이 그 파일 재질 목록에 있는지, 다섯 연령의 재질 구성이 같은지 검사한다. 새 패키지를 쓰지 않는다 per research 20
- [X] T034 [P] `../frontend-006/src/utils/appearance3d.test.js`에 매핑 검사를 더한다. spec FR-026 표의 단어마다 기대 키, FR-027 우선순위 예("패딩 조끼"→puffer, "가디건과 셔츠"→cardigan, "롱패딩"→longpuffer, "후드집업"→ziphood, "패딩점퍼"→puffer, "부츠 운동화"→boots), 티셔츠→long, 원피스(상의 칸·하의 칸·상의 겉옷에 밀린 하의 칸), 하의 교복·고무신 회색, 특징 슬롯 순서와 손가방+보행기 → `bag: null`. 기존 14건은 그대로 둔다 per spec FR-026·FR-027, Edge Cases
- [X] T035 `../frontend-006/src/utils/appearance3d.js`의 `outfitOf`와 단어 목록을 41종으로 바꾼다. [data-model.md](./data-model.md)의 `Outfit.top`, `Outfit.topGray`, `Outfit.bottom`, `Outfit.bottomGray`, `Outfit.shoes`, `Outfit.shoesGray`, `Outfit.dressColorFrom`, `Outfit.hat`, `Outfit.bag`, `Outfit.eyes`, `Outfit.mask`, `Outfit.aid`을 따르고, 긴 표현을 먼저 지우며 찾는다. `figureSpec`의 상의 색은 원피스면 `dressColorFrom` 칸의 색 키로 정한다. 도형 인형 대체용 기존 필드는 그대로 둔다. T034가 통과해야 한다 per research 21

## Phase 13: User Story 6·2 - 파츠 41종 착장 (Priority: P1)

**Goal**: 원문 종류대로 41종 파츠를 입히고, 소품은 회색, 장식 재질은 모형 색, 파츠 없는 단어만 회색 기본 파츠다.

**Independent Test**: quickstart R8 1~6과 R7-1(갱신된 기대값)을 재현해 `__figure3d.outfit`과 화면 색이 맞는다.

- [X] T036 [US6] `../frontend-006/src/components/alert/mannequin.js`를 바꾼다. `import.meta.glob` 경로를 `../../../mannequin/mobile/*/*.glb`로, 로더 준비 때 `three/addons/libs/meshopt_decoder.module.js`를 함께 동적 import해 `setMeshoptDecoder`를 건다. `outfitKeys`에 `eyes`·`mask`·`aid`를 더하고 원피스면 하의 자리에 `legs`를 넣는다. 조립 전에 파츠 복제본마다 메시가 어느 파츠 키에서 왔는지 기록하고, 조립 뒤 그 파츠의 `PART_MATERIAL` 주 재질만 복제 재질로 바꿔 슬롯 색을 입힌다(모자·가방·눈·마스크·보조기구는 미상 회색, `Body`와 장식 재질은 그대로). `assemble()`이 일반 Mesh로 바꾼 `Walker`·`Wheels`·`Cane`도 칠하기와 정리 대상에 넣는다 per research 19~21, data-model "재질 슬롯", spec FR-028·FR-029
- [X] T037 [US6] `../frontend-006/src/components/alert/Figure3D.vue`에서 개발 모드 `window.__figure3d.outfit`에 새 슬롯이 보이게 하고, 걷기는 계속 `assemble()`이 돌려준 클립(보조기구 보정 포함)을 쓰는지 확인한다. 카메라 맞춤이 보행기 착장 폭과 원피스·롱패딩 길이에서도 머리부터 발·바퀴까지 담는지 보고, 잘리면 높이·여유 계산만 고친다 per spec FR-031, contracts/figure3d.md
- [X] T038 [US6] quickstart R8 1~6을 재현한다. 가디건·슬랙스·구두·안경·지팡이, 원피스·샌들, 롱패딩·청바지·부츠·비니·마스크, 우선순위 예, 손가방+보행기에서 착장·색·장식 재질·피부색·손 쥐기·밑단 넣기를 확인한다
- [X] T039 [US2] quickstart R8-5와 R2를 재현한다. 하의 교복·고무신은 그 부위만 회색 기본 파츠이고 칩은 원문 그대로, `mobile/` 요청을 막으면 도형 인형, 원문·사진이 먼저 보인다. 이어서 R7 1~5를 갱신된 기대값으로 다시 확인한다

## Phase 14: 파츠 41종 Polish

- [X] T040 quickstart R8-7·8을 재현한다. 가장 무거운 고령자 착장의 `.glb` 합계 500KB 이하, draw call·삼각형 기록, 360px에서 원피스·롱패딩·보행기 착장이 잘리지 않음 per spec FR-030·FR-031, SC-011·SC-012
- [X] T041 `../frontend-006`에서 `npm run lint`, `npm run build`, `node --test src/utils/appearance3d.test.js src/components/alert/mannequinParts.test.js`를 통과시키고, `git status`에 `mannequin/`이 커밋 대상으로 잡히지 않는지 확인한다
- [X] T042 측정값과 미검증(실기기 FPS, 관통 전수 확인, 실제 서버 모드, B 재현)을 아래 "구현 기록"에 더하고, `../frontend`(모형 브랜치 작업 폴더)의 브랜치·status·md5가 그대로인지 기록한다

### 파츠 41종 의존 순서

- T031 → T032·T033·T034(서로 다른 파일, 동시 가능) → T035(T034 통과) → T036(T032·T035 필요) → T037 → T038·T039 → T040~T042.
- T033은 T031의 복사본이 있어야 통과한다.

## Dependencies & Execution Order

### Phase Dependencies

- Setup(T001~T003) → Foundational(T004, T005) → US1 → US2 → US3 → Polish(T014~T016, 완료)
- 연령·걷기·의상 파츠: T017 → T018 → T019 → US4·US6(T020 → T021, T022 병렬 → T023) → US5(T024 → T025 → T026 → T027) → T028~T030
- US2와 US3은 모두 `Figure3D.vue`를 고치므로 같은 파일에서 차례로 한다.

### User Story Dependencies

- US1: Foundational 다음. MVP.
- US2: US1의 모드 분기(T006) 위에 대체 상태를 얹는다.
- US3: US2의 상태(T009) 위에 순번·정리를 얹는다. T012는 다른 파일이라 언제든 가능.

### Parallel Opportunities

- T004와 T005는 다른 파일이라 병렬 가능(T005는 `FigureSpec` 모양만 기대한다).
- T012는 Foundational 뒤 아무 때나.

## Parallel Example: User Story 1

```text
T004 appearance3d.js 수정  ┐
T005 mannequin.js 작성     ┘→ T006 Figure3D 분기 → T007 DPR·개발 노출 → T008 R1 재현
```

## Implementation Strategy

### MVP First

US1까지 하면 마네킹이 보인다. 다만 US2의 대체가 없으면 반팔도 마네킹으로 그려질 위험이 있으므로 T004의 `mode` 판정은 Foundational에 넣었고, US1 단계에서도 지원하지 않는 착의는 이미 도형 인형으로 간다.

### Incremental Delivery

US1 → US2 → US3를 같은 브랜치 `feature/006-glb-mannequin` 하나에서 진행한다(기능당 브랜치 하나). 병합은 모형 브랜치 합류 뒤.

## Notes

- B 소유 파일(client.js, 라우터 가드, 레이아웃, SearchJoinAction.vue, 002·004 코드)은 건드리지 않는다.
- 모형 파일(`mannequin/*`)은 모형 브랜치 소유다. 경로가 바뀌면 `mannequin.js`의 import 한 줄만 맞춘다.

## 구현 기록 (2026-12-22)

- worktree `../frontend-006`, 브랜치 `feature/006-glb-mannequin`(origin/master `dd36ad9` 기준). 커밋·푸시·MR 없음. `mannequin/mannequin.glb`는 미추적 시험용 복사본(원본과 md5 같음).
- `../frontend`의 브랜치(`feature/mannequin-phase1`), `git status`, `package-lock.json`·GLB md5가 작업 전후 같음을 확인했다.
- 브라우저(개발 서버 5181, 모의 모드) 관찰 결과:
  - R1: 마름·보통·통통 경보의 Body·Top_LongSleeve·Bottom_Pants 가중치 [1,0]·[0,0]·[0,1], Shoes 가중치 없음. 키 190cm → 배율 1.118. 하의 미상 `#9ca3af`, 전신 미상 경보는 회색 마네킹 + "체형 미상". 앞·옆·뒤 버튼, 드래그 후 눌린 버튼 없음. 공유 원본의 재질·가중치는 그대로.
  - R2: 반소매·점퍼·구두·모자 경보는 `shapes`. `.glb` 요청 실패 시 `shapes`, 복구 뒤 다음 상세에서 다시 `mannequin`. WebGL 생성 실패 시 SVG(배지 유지, 회전 버튼 숨김). 로딩 중 안내 "모형을 불러오는 중이에요", 사진·원문은 먼저 보임.
  - R3: GLB 2.5초 지연 중 이탈 → 캔버스 0개, 오류 없음. 지연 중 911(통통·빨강) → 912(마름·파랑) 이동 → 912만 남고 메시 4개. 상세 20회 생성·해제 뒤 캔버스 0개, WebGL 컨텍스트 경고 없음, 상세마다 geometries 5로 일정. 홈·수색 현황·마이에서 `.glb` 요청 0건.
  - R4: 360×800(DPR 2)에서 캔버스 486/324px(상한 1.5), 정지 2초 동안 추가 렌더 0회, 배지·버튼·안내가 마네킹을 가리지 않음.
- `npm run lint`, `npm run build` 통과(빌드 산출물에 `mannequin-*.glb`와 별도 `GLTFLoader-*.js` 청크).
- 남은 것: 상대(B) 재현, 실제 서버 모드(`VITE_USE_MOCK=false`) 확인, 모형 브랜치 GLB 커밋 후 경로 확인과 병합.

## 구현 기록: 연령·걷기·의상 파츠 (2026-12-22, T017~T030)

개발 서버(포트 5181, 모의 모드), 데스크톱 브라우저 창에서 확인했다. 시험 경보는 모의 데이터를 메모리에서만 바꿔 만들었다(src/mocks는 고치지 않음).

**실측값**
- 연령 판정: 0·6 → INFANT, 7·12 → CHILD, 13·18 → TEEN, 19·64 → ADULT, 65·90 → SENIOR. null·-1·200 → ADULT + "연령 미상" 배지.
- 배율: 9세 130cm → 0.9701(130/134). 78세 158cm → 1, 170cm → 1.0759(170/158), 키 없음 → 1. 30세 300cm → 1.2353(210/170).
- 15가지 조합(연령 5 × 체형 3, 반팔+반바지): THIN [1,0], AVERAGE [0,0], HEAVY [0,1]가 Body·Forearms·Top_TShirt·Bottom_Shorts·Calves에 같이 들어간다. Shoes는 변형 없음. 팔뚝·종아리는 #d8d4cc(중립), 옷은 각 색.
- 착장: 후드티 → hoodie(+Hood·Drawstrings 같은 색). "빨간 패딩 점퍼"+특징 "모자, 백팩" → puffer·cap·backpack(모자·가방 #9ca3af). 점퍼+치마+슬리퍼 → jacket·skirt·slides(Calves_Skirt·Feet 중립). 코트+벙거지 → coat·bucket. "빨간 민소매"+"검정 구두" → 상의 회색 긴팔, 신발 회색 운동화, 하의는 제 색.
- 요청: 착장마다 그 연령 폴더의 base + 고른 파츠만. 이미 받은 파일은 다시 요청하지 않음(예: 후드티 착장은 새 요청 hoodie.glb 1건). 고령자 반팔·반바지 착장 내려받기 약 386KB, 가장 큰 착장(성인 패딩+긴바지+운동화+모자+백팩)은 약 488KB(파일 크기 합). 개발 모드에서는 `import.meta.glob`의 주소 모듈(`?import&url`) 75개가 작은 JS로 요청되지만, 빌드에서는 주소가 번들에 들어가 이 요청이 없다.
- 그리기: 패딩+모자+백팩 착장 draw call 9, 삼각형 12,316. 반팔+반바지 7회·9,288.
- 걷기: 들어오자마자 걷고 3초 동안 렌더 90회(초당 30), 믹서 시간 3.00초 진행. 무대를 화면 밖으로 보내면 2초 동안 렌더 0, 돌아오면 초당 30. 탭 숨김(visibilitychange 모의)에서 1.5초 렌더 0, 복귀 후 재개.
- 정리: 착장을 12번 바꿔 열어도 기하·텍스처 9/9로 늘지 않음. 10번 왕복 중 WebGL 경고 0. 홈으로 나가면 캔버스 0, `__figure3d` 없음.
- 대체: teen 파일 요청을 막으면 shapes(걷지 않음), 막기를 풀면 다시 mannequin. 파츠 하나(child/skirt.glb)만 막아도 shapes. 도형 인형 정지 상태 렌더 0. WebGL을 막으면 SVG와 배지, 방향 버튼 없음.
- 순서 역전: 유아 패딩 착장 로드를 2.5초 늦춘 사이 다른 경보(성인 마름 파란 반팔)로 옮기면 그 경보만 남음([1,0], 2f6fdc). 로드 도중 홈으로 나가도 오류 0, 캔버스 0.
- 화면: 375×812에서 210cm 성인·모자 착장과 3세 유아 착장 모두 머리·모자·발이 잘리지 않고 무대를 채움. 연령 예시 문구는 사용자 요청으로 뺐다. 처음 맞춤(1.04배, 위 여유 40px)은 머리가 잘려 1.16배·위 52px로 고쳤다.
- `npm run lint`(oxlint·eslint·lint:design 96 files) 통과, `node --test src/utils/appearance3d.test.js` 14/14, `npm run build` 통과(GLTFLoader·SkeletonUtils 별도 청크, GLB 75개는 자산이지만 서비스 워커 미리 받기 목록에 없음).
- `../frontend`(Codex): 브랜치 `feature/mannequin-phase1`, status, `package-lock.json` md5가 작업 전후 같다. worktree에 복사한 파츠·assemble.mjs는 원본 md5와 같고 lint가 바꾸지 않았다.

**미검증**
- 실제 휴대전화 FPS·발열(개발 PC 브라우저에서만 측정).
- 걷는 중 옷과 몸의 관통은 앞·옆 몇 장면만 눈으로 봤고 32시점 전수 확인은 아니다. 모형 브랜치 검사도 관통은 판정하지 못한다.
- 실제 서버 모드(`VITE_USE_MOCK=false`), 상대(B) 재현.
- 모형 브랜치의 파츠가 커밋·병합되기 전이라 배포 불가. 경로가 바뀌면 `mannequin.js`의 `assemble` 가져오기와 `import.meta.glob` 경로만 고친다.

## 구현 기록: 파츠 41종 (2026-12-22 저녁, T031~T042)

- worktree `../frontend-006`, 브랜치 `feature/006-glb-mannequin`. 커밋·푸시·MR 없음. `mannequin/mobile/`과 `mannequin/assemble.mjs`는 미추적 시험용 복사본이다. 예전 `mannequin/wardrobe/`는 지웠다.
- 모형 세션이 17:26 복사 직후인 17:27:48에 다시 내보냈다(`base.glb` 다섯 연령 약 11KB 감소, `assemble.mjs` 수정). 최신본으로 다시 복사해 아래를 다시 확인했고, 마지막에 원본과 같음을 확인했다. 모형 쪽이 또 바뀌면 다시 복사해야 한다. 모형 세션 확인: 17:29의 `walk.py` 수정은 검수 영상의 반복 시간·프레임 범위만 바꿔 GLB와 무관하고, 연령별 걷기 한 주기(유아 0.909·어린이 1.000·청소년 1.111·성인 1.250·고령자 1.429초)는 문서의 10초당 주기 11·10·9·8·7과 맞는다.
- 새 파일: `src/components/alert/mannequinParts.js`(파츠 키별 슬롯·주 재질 표), `mannequinParts.test.js`(다섯 연령 GLB JSON 머리와 대조). 수정: `src/utils/appearance3d.js`(41종 매핑, 긴 단어 우선, 우선순위, 원피스, 손가방+보행기), `appearance3d.test.js`, `src/components/alert/mannequin.js`(`mobile/` 경로, meshopt 해제기, 새 슬롯, 파츠별 주 재질만 칠하기). `Figure3D.vue`는 바꾸지 않았다(카메라 맞춤이 보행기·롱패딩에서도 잘리지 않음, 개발 정보는 `outfit` 전체를 그대로 보여 줌).
- 검사: `node --test` 18건 통과, `npm run lint`(디자인 98개 파일) 통과, `npm run build` 통과(`.glb` 210개, meshopt 해제기 26.47kB 별도 청크).
- 브라우저(개발 서버 5181, 모의 모드, 360px) 관찰:
  - R8-1: 회색 가디건·남색 슬랙스·검정 구두·안경·지팡이(78세) → 가디건·슬랙스·구두는 옷 색, 단추(`Toggle`)·밑창은 모형 색, 안경·지팡이는 회색, 지팡이 손 쥐기 `GRIP_L` 1, 걷기 중.
  - R8-2: 흰 셔츠 + 하의 칸 분홍 원피스 + 흰 샌들(9세) → `dress`(분홍, `dressColorFrom: bottom`), 하의 `legs`, 드러난 팔·종아리·발은 몸 색, 샌들 끈 흰색.
  - R8-3: 검정 롱패딩·청바지·갈색 부츠·비니·마스크(34세) → `longpuffer`, 청바지 `TUCKED` 1, 비니·마스크 회색, 지퍼는 모형 색.
  - R8-4: 노란 후드집업·트레이닝바지·초록 크록스·벙거지·크로스백 → 각 파츠 키와 색, 상의와 크록스가 같은 재질 이름이어도 색이 섞이지 않음.
  - R8-5: 흰 셔츠·하의 교복·검정 고무신·안경·백팩 → 하의·신발만 회색 기본 파츠, 칩은 원문 그대로.
  - R8-6: 베이지 코트·검정 바지·운동화·"손가방, 보행기"(81세) → `bag: null`, 보행기 회색·바퀴 모형 색, 두 손 쥐기, 칩은 "손가방, 보행기" 그대로. 앞·옆에서 보행기까지 무대 안.
  - R2: `mobile/` 요청을 막으면 `shapes`, 원문이 먼저 보이고, 다시 열면 `mannequin`.
  - R8-7·8: 가장 무거운 조합(고령자 교복·슬랙스·부츠·모자·백팩·선글라스·마스크·보행기) 합계 419,496바이트(다른 연령 398,572~398,912), draw call 24, 삼각형 11,720. 360px에서 머리부터 바퀴까지 무대 안, 가로 스크롤 없음(scrollWidth 360).
- 미검증: 실기기 FPS, 41종 전 조합 관통 육안 확인(모형 쪽 75건 검사에 기댐), 실제 서버 모드, B(창우) 재현.
- `../frontend`는 작업 전후 브랜치 `feature/mannequin-phase1`, status(` M package-lock.json`, `?? mannequin/`), `package-lock.json` md5 `a87c4f7720a9…`가 같다. 읽기·복사만 했다.
