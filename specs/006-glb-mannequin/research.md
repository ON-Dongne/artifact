# Research: 006 경보 상세 GLB 마네킹

## 1. 작업 위치와 모형 파일

- **결정**: `../frontend`(Codex가 `feature/mannequin-phase1`에서 `mannequin/` 작업 중)는 브랜치 전환·stash 없이 그대로 두고, `git worktree add ../frontend-006 -b feature/006-glb-mannequin origin/master`로 별도 작업 폴더를 만든다. 2026-12-22 확인 결과 `mannequin/`은 미추적(untracked) 상태라 모형이 커밋되지 않았다. 원본 `mannequin/mannequin.glb` 한 파일만 worktree의 같은 상대 경로에 복사하고 `git add`하지 않는다.
- **이유**: 같은 체크아웃에서 브랜치를 바꾸면 Codex의 미추적 작업과 `package-lock.json` 로컬 수정이 섞인다. 모형을 두 브랜치에서 각각 커밋하면 300KB 바이너리가 중복된다.
- **대안**: 모형을 006 브랜치에 같이 커밋(중복 커밋, 소유 충돌로 기각), `public/`에 복사(경로가 모형 브랜치와 달라짐, 기각).
- **배포 조건**: `?url` 가져오기는 빌드 시 파일이 있어야 하므로 모형 커밋이 master에 들어오기 전에는 006 MR을 병합하지 않는다.

## 2. GLB 구조 (2026-12-22 실측, 16:02 갱신본 394,524바이트로 재확인)

| 노드 | 메시 | morph 대상 | 재질 | 범위(y) |
| --- | --- | --- | --- | --- |
| Body | 0 | THIN, HEAVY (`extras.targetNames`) | Body | 0.68 ~ 1.70 |
| Top_LongSleeve | 1 | THIN, HEAVY | Top_LongSleeve | 0.83 ~ 1.44 |
| Bottom_Pants | 2 | THIN, HEAVY | Bottom_Pants | 0.08 ~ 0.87 |
| Shoes | 3 | 없음 | Shoes | 0 ~ 0.10 |

- 텍스처·이미지·확장 없음. 머리는 Body 위쪽의 매끈한 형상이며 눈·코·입·머리카락 메시가 없다(헌법 II 확인).
- 높이 1.70은 기존 도형 인형(머리 꼭대기 1.705)과 같은 축척이라 카메라·그림자·`target(0, 0.85, 0)`을 그대로 쓴다.
- three `GLTFLoader`는 `extras.targetNames`로 각 메시의 `morphTargetDictionary`를 채운다. 인덱스를 하드코딩하지 않고 이름으로 찾는다(모형 브랜치가 순서를 바꿔도 안전). 이름이 없으면 해당 가중치를 건너뛴다.

## 3. 지연 로딩

> US4~US6 합류 뒤에는 성인 정지 모형 대신 연령별 `wardrobe/<연령>/*.glb`를 같은 방식(주소만 번들, 로더 동적 import, 구간별 캐시)으로 받는다(research 12).

- **결정**: `import mannequinUrl from '../../../mannequin/mannequin.glb?url'`(문자열만 번들), `GLTFLoader`는 `await import('three/addons/loaders/GLTFLoader.js')`로 마네킹이 필요할 때만 불러온다. 로드 프로미스는 모듈 변수에 한 번만 보관하고(공유 원본), 실패하면 비워 다음 상세에서 다시 시도한다.
- **이유**: 상세 외 화면에서 300KB 요청을 만들지 않는다(FR-012). PWA workbox 기본 `globPatterns`는 `js,css,html`만 미리 받으므로 `.glb`는 사전 캐시에 들어가지 않는다.
- **대안**: `public/`의 고정 경로 fetch(해시 없음, 캐시 무효화 어려움), 정적 import로 GLTFLoader 포함(상세 청크 증가).

## 4. 공유 원본과 복제

- **결정**: 상세마다 `gltf.scene.clone(true)`로 복제한다. 기하는 원본과 공유하고, 재질은 부위별로 새 `MeshStandardMaterial`을 만들어 원본 재질을 바꾸지 않는다. `Mesh.copy`가 `morphTargetInfluences`를 배열 복사하므로 가중치도 복제본에만 적용된다.
- **정리**: 떠날 때 자기 재질은 `dispose()`, 공유 기하는 `dispose()`만 호출해 렌더러의 GPU 버퍼를 돌려준다(CPU 데이터는 남아 다음 상세에서 다시 올린다). 마지막에 `renderer.dispose()`와 `forceContextLoss()`로 컨텍스트를 놓는다(모바일 WebGL 컨텍스트 수 제한).
- **대안**: 매번 새로 로드(네트워크·파싱 반복), 원본 재질 색 변경(다른 상세와 공유돼 오염, 기각).

## 5. 체형 반영

- **결정**: `level`별 가중치 `THIN → {THIN:1, HEAVY:0}`, `AVERAGE`·미상 → `{0, 0}`, `HEAVY → {0, 1}`을 Body, Top_LongSleeve, Bottom_Pants에 적용한다. Shoes는 고정. 도형 인형의 `width`(0.85/1/1.2)는 마네킹에 곱하지 않는다. 키 배율(`heightCm/170`, 0.6~1.15)은 그룹 `scale`에 그대로 적용한다.
- **이유**: 모형 자체 변형과 폭 배율을 겹치면 통통이 1.2배 더 굵어져 이중 반영된다(FR-004).

## 6. 지원 판정과 대체 순서

- **결정**: `figureSpec`에 `mode`를 둔다. 상의 반팔·겉옷, 하의 반바지·치마, 모자, 운동화가 아닌 신발(구두, 슬리퍼, 샌들, 부츠, 장화, 하이힐, 로퍼, 크록스, 고무신) 중 하나라도 있으면 `shapes`, 아니면 `mannequin`. WebGL 생성 실패 시 SVG, GLB 로드·파싱 실패 시 `shapes`로 내려간다.
- **이유**: 마네킹 메시는 긴팔·긴바지·운동화뿐이라 다른 옷을 마네킹으로 그리면 원문과 다른 단서를 준다(헌법 II). 종류 단어가 없는 경우(예: "검정 상의")는 001에서도 긴팔·긴바지로 그렸으므로 마네킹으로 그린다.

## 7. 렌더링과 전환

- **결정**: 001의 온디맨드 렌더(변경·회전·크기 변경 때만 `requestAnimationFrame` 1회)를 유지하고 `setPixelRatio(Math.min(devicePixelRatio, 1.5))`. 그리기마다 순번을 올리고, 비동기 로드가 끝났을 때 순번이 다르거나 언마운트됐으면 결과를 버린다. `AlertDetailView`는 이미 경보 전환 시 `alert`를 비워 `Figure3D`를 다시 만들지만, 같은 컴포넌트가 재사용돼도 초기화되도록 `:key="alert.alertId"`를 단다. 새 인스턴스는 앞 방향에서 시작한다.
- **로딩 중**: 마네킹 준비 전에는 무대를 비워 두고 안내 문구를 "모형을 불러오는 중이에요"로 바꾼다. 도형을 먼저 그렸다가 마네킹으로 바꾸면 다른 체형처럼 보여 혼동되므로 그리지 않는다.

## 8. 검증 방법

- 자동 테스트 없음(SDD 12/20). 개발 모드(`import.meta.env.DEV`)에서만 `window.__figure3d = { mode, figure, info: renderer.info }`를 노출하고 정리 시 지운다. 브라우저에서 `geometries`·`textures`·`programs` 수, 네트워크 탭의 `.glb` 요청, 메시의 `morphTargetInfluences`를 확인한다.
- 모의 데이터(`VITE_USE_MOCK`)의 경보는 대부분 반소매·점퍼라 도형 경로 확인에 쓰고, 마네킹 경로는 모의 발령(`/admin/mock`)이나 브라우저에서 응답 착의를 바꾼 경보로 확인한다(quickstart).

## 9. 연령·걷기·의상 파츠 작업 위치 (US4~US6)

- **결정**: 처음에 007로 나눴다가 사용자 요청으로 이 기능에 합쳤다. 같은 worktree `../frontend-006`, 브랜치 `feature/006-glb-mannequin`에서 이어 한다. 모형이 커밋되지 않았으면 `../frontend/mannequin/wardrobe/*/*.glb`(연령 5 × 15파일)와 `../frontend/mannequin/assemble.mjs`만 worktree의 같은 상대 경로에 복사하고 커밋하지 않는다. `walk/*.glb`, `models/*.glb`, `mannequin.glb`는 상세에서 쓰지 않아 복사하지 않는다(US1 때 복사한 `mannequin.glb`는 지운다).
- Codex 작업 폴더에서는 브랜치 전환·stash·모형 수정을 하지 않는다. 복사 전후로 그 폴더의 브랜치·`git status`·`package-lock.json` md5를 기록한다.

## 10. 의상 파츠 구조 (2026-12-22 16:51 실측, `wardrobe/adult`, 1차 15종·압축 전. 파츠 41종 반영 뒤에는 18절이 대신한다)

| 파일 | 바이트 | 삼각형 | 메시(재질) | 체형 변형 |
| --- | --- | --- | --- | --- |
| base.glb | 116,176 | 2,340 | Body(Body) + 클립 `WalkCentered` | THIN/HEAVY |
| tee.glb | 151,428 | 3,852 | Top_TShirt(Top_LongSleeve), Forearms(Body) | THIN/HEAVY |
| long.glb | 174,428 | 4,838 | Top_LongSleeve(Top_LongSleeve) | THIN/HEAVY |
| hoodie.glb | 190,996 | 5,142 | Top_Hoodie, Hood, Drawstrings(Top_LongSleeve) | THIN/HEAVY |
| jacket.glb | 186,672 | 5,038 | Top_Jacket, StandCollar, Fastener(Top_LongSleeve) | THIN/HEAVY |
| puffer.glb | 205,228 | 5,550 | Top_Puffer, Quilt, StandCollar(Top_LongSleeve) | THIN/HEAVY |
| coat.glb | 204,808 | 5,430 | Top_Coat, CoatFront, CoatFacing, StandCollar(Top_LongSleeve) | THIN/HEAVY |
| pants.glb | 85,008 | 2,190 | Bottom_Pants(Bottom_Pants) | THIN/HEAVY |
| shorts.glb | 65,860 | 1,398 | Bottom_Shorts(Bottom_Pants), Calves(Body) | THIN/HEAVY |
| skirt.glb | 38,376 | 756 | Bottom_Skirt(Bottom_Pants), Calves_Skirt(Body) | THIN/HEAVY |
| sneakers.glb | 42,560 | 1,456 | Shoes(Shoes) | 없음 |
| slides.glb | 24,420 | 608 | Slides(Shoes), Feet(Body) | 없음 |
| cap.glb | 14,904 | 344 | Cap(Hat) | 없음 |
| bucket.glb | 11,596 | 260 | BucketHat(Hat) | 없음 |
| backpack.glb | 23,636 | 404 | Backpack(Bag) | THIN/HEAVY |

- 모든 메시가 SkinnedMesh이고 뼈대는 base와 같다. 재질 이름이 슬롯(Body·Top_LongSleeve·Bottom_Pants·Shoes·Hat·Bag)을 알려 준다. 드러나는 팔뚝·종아리·발은 `Body` 재질이다.
- 가장 큰 착장(base + puffer + pants + sneakers + cap + backpack)은 약 488KB·12,300 삼각형으로 500KB 안이다. 다른 연령도 파일 크기 차이는 수 KB 이내다.
- 클립 `WalkCentered`: 0~1.333초(32프레임, 24fps, 두 걸음). 골반은 y로만 약 3cm 오르내리고 x·z 이동이 없어 화면 중앙 고정 보정이 필요 없다. 상체 기울기는 모형에 들어 있어 코드에서 돌리지 않는다.
- 기준 키: 유아 102, 어린이 134, 청소년 160, 성인 170, 고령자 158cm. 몸 모형 높이가 기준 키와 같다.

## 11. 연령 구간과 배율

- **결정**: `ageGroupOf(age)`는 `Number.isInteger(age) && 0 <= age <= 120`일 때만 구간을 준다. 0~6 INFANT, 7~12 CHILD, 13~18 TEEN, 19~64 ADULT, 65+ SENIOR. 그 밖(`null`, `undefined`, 음수, 소수, 121 이상, 문자열)은 `null`(연령 미상 → ADULT 모형). `0`은 거짓 값이지만 미상이 아니다(`??`·`== null`로 판정, `||` 금지).
- **배율**: 마네킹은 `heightCm`을 40~210cm로 제한한 뒤 `/ 기준 키`. 키가 없으면 1. 도형 인형은 US1의 `height`(170 기준) 그대로.

## 12. 로드·복제·조립

- **결정**: `import.meta.glob('../../../mannequin/wardrobe/*/*.glb', { query: '?url', import: 'default', eager: true })`로 주소만 문자열로 번들에 넣는다(파일은 빌드 자산이 되지만 요청은 고른 것만 한다). 파일 주소별 로드 프로미스를 `Map`에 캐시해 같은 파일을 탭 안에서 한 번만 받는다(실패 시 그 주소만 비움). `GLTFLoader`와 `SkeletonUtils`는 상세에서 처음 필요할 때 함께 동적 import.
- 상세마다 몸과 파츠의 `gltf.scene`을 `SkeletonUtils.clone`으로 복제하고, 모형 브랜치의 `mannequin/assemble.mjs`의 `assemble(base, parts, shape)`로 파츠 메시를 몸 뼈대에 다시 묶는다. 뼈 이름·역행렬이 다르면 예외 → 도형 인형.
- 조립 뒤 메시의 원래 재질 이름으로 슬롯을 정해 슬롯마다 새 `MeshStandardMaterial`을 만든다. 공유 원본 재질은 건드리지 않는다. Hat·Bag은 색 키가 없어 미상 회색.
- **대안**: `Object3D.clone`(SkinnedMesh가 원본 뼈를 계속 참조, 기각). 파츠를 합친 단일 파일(착장 조합 수만큼 파일이 늘어 기각).

## 13. 계속 걷기와 렌더 루프

- **결정**: 클립이 있으면 `AnimationMixer(root).clipAction(clip).play()`(기본 반복). 걷는 중이고 보일 때만 `requestAnimationFrame` 루프를 돌리되, 누적 시간이 1/30초에 이를 때만 `mixer.update(dt)`와 렌더를 해 초당 30프레임 안팎으로 묶는다. `dt`는 0.1초로 제한해 숨김 뒤 복귀 때 튀지 않게 한다.
- **가시성**: `document.visibilitychange`와 무대 요소의 `IntersectionObserver`. 안 보이면 루프만 멈추고 믹서는 유지, 보이면 시간을 새로 잡고 이어 간다.
- **움직임 줄이기·재생 버튼**: 두지 않는다(spec Clarifications).
- **정리**: `stopAllAction()`, `uncacheRoot(root)`, 루프 취소, 관찰자·리스너 해제, 자기 재질 dispose, 공유 기하는 GPU 버퍼만 해제, 스켈레톤 `dispose()`. 순번 가드와 `forceContextLoss`는 그대로.

## 14. 문구와 화면 잘림

- 배지: "참고용 착의 모델 (얼굴 비재현)", "체형 미상", "연령 미상"(나이 없음). 미상 배지 둘은 한 줄에 둔다.
- 안내: 001 안내 한 줄만 둔다. 연령·걷기 예시 문구는 사용자 결정으로 넣지 않는다. 기준 키 숫자는 어디에도 넣지 않는다.
- 카메라: 모형 꼭대기 높이(기준 키 × 배율, 모자 있으면 +0.1m)의 1.16배를 무대 높이에 맞춰 거리를 정하고, 시선은 모형 높이의 절반(눈높이 0.52배)에 둔다. 무대는 위 52px·아래 30px를 비워 배지·버튼 줄과 안내 문구에 걸리지 않게 한다. 1.04배·위 40px에서는 머리가 잘렸다(사용자 확인 후 조정).

## 15. 자동 테스트 범위

- SDD 12/20 합의는 서버 위험 규칙만 자동 테스트다. 다만 연령 구간·0세·null·배율, 착의 종류 → 파츠 매핑(겉옷 우선, 파츠 없음 회색, 모자·가방)은 경계값과 단어 충돌 실수가 잦은 순수 함수라 새 패키지 없이 Node 내장 `node --test`로 고정한다. 화면 동작은 재현으로 확인한다.

## 16. 착의 종류 매핑과 서버 후속 작업

- **결정**: 응답에는 품목 키가 없으므로(001 contracts/alerts.md `appearance`의 `top`·`bottom`·`shoes`는 `text`·`colorKey`, `features`는 문자열) 원문 문자열을 서버 사전 `appearance/lexicon.json`의 품목 단어와 맞춘다. 표와 우선순위는 spec FR-026·FR-027. 사전에 없는 "벙거지"(bucket)와 기존 화면 단어("하이힐", "로퍼", "고무신", "외투")도 함께 본다. "외투"는 종류가 불분명해 재킷으로 본다.
- 매핑 근거 단어가 바뀌면 사전과 화면 목록을 같이 고친다.
- **서버 후속 작업 후보**(이번 범위 밖, 백엔드 변경 없음):
  1. 모자·가방 색 키: 특징은 자유 문자열이라 색 키가 없다. 지금은 회색.
  2. 품목 키 응답(`top.itemKey` 등): 화면이 원문 단어를 다시 맞추지 않아도 되게 한다.
  3. "티셔츠"처럼 소매 길이가 없는 원문: 지금은 긴팔. 계절·기온으로 추측하지 않는다. 모형 브랜치 `mobile.mjs`의 대표 예시(`tshirt → tee`)와 다르며 화면은 spec Edge Cases대로 긴팔이다.
  4. "벙거지", "버킷햇"을 사전 품목(hat)에 더할지.
  5. ~~원피스·교복·민소매·조끼·가디건·구두·부츠·샌들·크록스 파츠는 모형 브랜치 후속 제작 대상.~~ 2026-12-22 파츠 41종으로 완성(18절).

## 17. 측정 방법

- 요청 수·용량: `performance.getEntriesByType('resource')`에서 `.glb` 항목의 개수와 `transferSize`/`encodedBodySize` 합계.
- draw call·삼각형: `renderer.info.render.calls`·`triangles`(개발 모드 노출).
- 그리기 빈도: 개발 모드 노출 렌더 횟수를 3초 동안 세어 초당 값으로 본다. 개발 PC 브라우저 측정이며 실제 휴대전화 FPS는 따로 기록해야 한다(미검증으로 보고).

## 18. 의상 파츠 41종 (2026-12-22 저녁 실측, `mobile/<연령>/`)

- **결정**: 상세는 압축본 `mannequin/mobile/<연령>/<키>.glb`만 쓴다. `wardrobe/`는 Blender 검수용 원본이라 번들·요청에 넣지 않고, 두 폴더를 섞지 않는다(모형 브랜치 `WARDROBE.md`).
- 연령마다 `base.glb`(몸 + `WalkCentered`, 모프 `THIN`·`HEAVY`·`GRIP_L`·`GRIP_R`)와 파츠 41개. 다섯 연령의 파일 이름·재질 구성은 같다(실측). 연령 폴더 전체는 2.5~2.7MB지만 요청은 고른 것만 한다.
- 모형 브랜치 검사(`node mannequin/verify-wardrobe.mjs`, 대표 착장 25종 × 체형 3종 × 보행 32시점): 다섯 연령 모두 통과. 슬롯별 최대 크기 합 395,832~415,224바이트(고령자 최대), 삼각형 합 11,938개. spec FR-030의 500KB 안이다.
- 모든 파츠 메시는 SkinnedMesh이고 뼈대는 base와 같다. 예외로 `Walker`·`Wheels`·`Cane`은 `assemble()`이 일반 Mesh로 바꿔 몸의 부모에 붙이고, 보정한 걷기 클립의 위치 트랙으로 움직인다.
- **대안**: 모형 브랜치의 `loadMobile()`을 그대로 쓰기. 파일 캐시·복제가 없어 같은 파일을 상세마다 다시 받고 원본을 바꿔 버리므로(assemble이 부모를 바꾼다) 기각. 대신 12절의 캐시·`SkeletonUtils.clone` 경로를 유지하고 `assemble()`만 가져다 쓴다.

## 19. 압축 해제

- **결정**: 파일이 meshopt로 압축돼 있어 `GLTFLoader`에 `setMeshoptDecoder(MeshoptDecoder)`를 건다. 디코더는 three 0.187에 들어 있는 `three/addons/libs/meshopt_decoder.module.js`라 새 패키지와 lock 변경이 없다(`../frontend-006/node_modules`에서 파일 확인). `GLTFLoader`·`SkeletonUtils`와 함께 상세에서 처음 필요할 때 동적 import한다.
- **대안**: Draco(파일이 meshopt라 해당 없음), 압축 전 `wardrobe/` 사용(착장이 500KB를 넘을 수 있어 기각).

## 20. 슬롯별 칠할 재질

- 41종은 재질 이름이 슬롯을 알려 주지 않는다. 청바지 `Denim`, 슬랙스 `Suit`, 구두·부츠·샌들 `Leather`, 크록스 `Top_LongSleeve`, 비니 `Trim`처럼 파츠마다 주 재질이 다르고, 같은 `Leather`가 가디건에서는 단추다.
- **결정**: 파츠 키마다 칠할 주 재질 하나를 표로 정한다(data-model "재질 슬롯"). 조립 뒤 메시가 온 파츠의 슬롯 색을 그 주 재질에만 입히고, `Body`(드러난 팔·다리·발, `assemble()`이 몸 재질로 묶음)와 나머지 장식 재질(`Zipper`, `Metal`, `Rubber`, `LeatherEdge`, `TieSilk`, 주 재질이 아닌 `Trim`·`Cotton`·`Leather`)은 모형 색 그대로 둔다(spec FR-029). 상세마다 재질을 복제해 공유 원본은 바꾸지 않는다.
- 표가 파일과 어긋나지 않게 Node 테스트가 다섯 연령 파일의 GLB JSON 머리(압축과 무관)를 읽어 키마다 주 재질이 있는지 본다. 새 패키지 없이 `fs`·`Buffer`만 쓴다.
- **대안**: 가장 큰 메시의 재질을 자동으로 고르기(셔츠·교복처럼 안감·칼라가 큰 경우 틀릴 수 있어 기각), 모든 비피부 재질 칠하기(단추·밑창·지퍼까지 옷 색이 되어 기각).

## 21. 착장 매핑 구현

- **결정**: `outfitOf(appearance)`가 칸마다 원문을 FR-026 단어 목록과 맞춘다. 긴 표현("롱패딩", "패딩점퍼", "후드집업", "긴팔티셔츠", "반팔티셔츠", "트레이닝바지")을 먼저 지워 가며 찾고, 찾은 종류들 중 FR-027 순서에서 앞선 하나를 고른다. 화면 단어("벙거지", "크로스백", "손가방", "핸드백", "하이힐", "로퍼", "고무신", "외투"→재킷)를 함께 본다.
- 원피스: 상의 칸 결과가 원피스이거나, 하의 칸에 원피스가 있고 상의 칸에 원피스보다 앞선 종류가 없으면 `top='dress'`, `bottom='legs'`(색 없음), 원피스 색은 그 단어가 나온 칸의 색 키. 하의 칸 원피스가 밀리면 하의는 회색 긴바지.
- 특징(문자열): 모자(비니 > 벙거지 > 야구모자), 가방(크로스백 > 손가방 > 백팩), 눈(선글라스 > 안경), 마스크, 보조기구(보행기 > 지팡이) 각 최대 하나. 보행기와 손가방이 함께면 `bag=null`. 모두 회색.
- 부츠의 밑단 넣기(`TUCKED`), 긴 겉옷 아래 치마(`UNDER_COAT`), 손 쥐기(`GRIP_L`·`GRIP_R`), 보조기구 걷기 보정은 `assemble()`이 파츠 구성으로 정한다. 화면은 체형만 `setShape(level)`로 넘기고 이 모프를 따로 건드리지 않는다.
- 모형 브랜치 `mobile.mjs`의 `itemFiles`·`outfitKeys`는 쓰지 않는다(응답 원문 해석과 회색 판정, 화면 단어가 이 기능 몫이라서). 슬롯 키 이름은 그 파일의 `slots`와 맞춘다.
