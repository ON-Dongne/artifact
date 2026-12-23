# Quickstart: 006 GLB 마네킹 재현

## 준비

1. `../frontend`는 건드리지 않는다(다른 작업 중). 별도 worktree를 쓴다.

   ```powershell
   git -C ../frontend worktree add ../frontend-006 -b feature/006-glb-mannequin origin/master
   ```

2. 모형이 아직 커밋되지 않았다면 GLB 한 파일만 시험용으로 복사한다(커밋하지 않는다).

   ```powershell
   New-Item -ItemType Directory -Force ../frontend-006/mannequin; Copy-Item ../frontend/mannequin/mannequin.glb ../frontend-006/mannequin/
   ```

3. `../frontend-006`에서 `npm ci` 후 `npm run dev`(모의 모드 기본). 5173이 사용 중이면 다른 포트로 뜨며, 이때 카카오 지도는 실패하지만 3D 확인에는 영향이 없다.

## R1. 마네킹과 체형 (US1)

1. 모의 발령 `/admin/mock`(시험용 관리자 로그인)에서 원문에 "검정 긴팔 티셔츠, 남색 청바지, 흰색 운동화, 마른 체형"을 넣어 발령하고 상세를 연다. `src/mocks/alerts.js`는 고치지 않는다. 개발 서버에서 빠르게 볼 때는 콘솔에서 `(await import('/src/mocks/alerts.js')).alerts`에 착의를 바꾼 경보를 메모리로만 추가하고 라우터로 이동한다(새로 고치면 사라진다).
   **기대**: 마네킹 상의 검정, 하의 남색, 신발 흰색. 얼굴 없음, "참고용 착의 모델 (얼굴 비재현)".
2. 체형만 보통, 통통, 미상(예: "건장한")으로 바꾼 경보를 차례로 연다.
   **기대**: 마름 < 보통 < 통통 굵기. 신발 모양 동일. 미상은 보통 굵기 + "체형 미상".
3. 앞·옆·뒤 버튼, 드래그. **기대**: 방향 전환, 드래그 중 눌린 버튼 없음.
4. 콘솔 `window.__figure3d.mode` → `'mannequin'`.

## R2. 대체 표시 (US2)

1. 상의 "빨간 민소매", 신발 "검정 구두" 경보를 연다. **기대**: `mode`는 `'mannequin'`, 상의 자리는 회색 긴팔, 신발 자리는 회색 운동화, 하의는 제 색. 칩은 원문 그대로. (US6 합류 전 판의 "반팔·점퍼·구두 → 도형 인형" 기대는 spec Clarifications에 따라 바뀌었다.)
2. 개발자 도구에서 `.glb` 요청을 차단(또는 파츠 하나만 차단)하고 경보를 새로 고친다. **기대**: 도형 인형, 오류 화면 없음.
3. WebGL을 끈 브라우저(또는 `about:flags`/개발자 도구 렌더링 옵션)에서 상세. **기대**: SVG 그림과 배지.
4. 네트워크를 Slow 3G로 두고 마네킹 경보를 연다. **기대**: 사진·원문·칩이 먼저 보이고 3D 무대에 스피너가 돈다(동작 줄이기에서는 "모형을 불러오는 중이에요" 글자).

## R3. 전환과 정리 (US3)

1. 통통·빨간 상의 마네킹 경보 → 마름·파란 상의 마네킹 경보로 바로 이동. **기대**: 파란 상의·마름, 앞 방향.
2. Slow 3G에서 마네킹 경보에 들어가자마자 뒤로 → 다른 경보 상세. **기대**: 오류 없음, 인형 겹침 없음.
3. 상세를 10번 오간 뒤 홈으로. **기대**: `window.__figure3d` 없음. 다시 상세에 들어가 `__figure3d.info.memory.geometries`가 처음 들어갔을 때와 같다.
4. 새 탭에서 홈, 관제, 마이만 오간다. **기대**: `.glb` 요청 0건.

## R4. 모바일

1. 360×800(또는 375×812) 화면에서 상세. **기대**: 배지·버튼·안내가 마네킹을 가리지 않는다. 정지 상태에서 `__figure3d.info.render.frame`이 늘지 않는다.

## 연령·걷기·의상 파츠 준비

모형이 커밋되지 않았다면 압축 파츠(`mobile/`)와 조립 함수만 시험용으로 복사한다(커밋하지 않는다). 예전에 복사한 `wardrobe/`는 지우고 섞지 않는다.

```powershell
Copy-Item -Recurse -Force ../frontend/mannequin/mobile ../frontend-006/mannequin/
```

```powershell
Copy-Item ../frontend/mannequin/assemble.mjs ../frontend-006/mannequin/
```

`node --test src/utils/appearance3d.test.js`로 연령 구간·배율·착장 매핑 규칙을 먼저 확인한다. 시험 경보는 R1처럼 모의 데이터를 메모리에서만 바꿔 만든다.

## R5. 연령 모형 (US4)

1. 나이 0, 6, 7, 12, 13, 18, 19, 64, 65, 90과 `null`, -1, 200인 경보를 차례로 연다.
   **기대**: `window.__figure3d.ageGroup`이 INFANT, INFANT, CHILD, CHILD, TEEN, TEEN, ADULT, ADULT, SENIOR, SENIOR, ADULT(연령 미상), ADULT(연령 미상), ADULT(연령 미상). 네트워크의 `.glb`는 그 연령 폴더 파일만이다.
2. 나이 9세·키 130cm → 마네킹 배율 130/134. 고령자 158cm·키 없음 → 1, 170cm → 170/158. 기준 키 숫자가 화면에 없다.
3. 연령 5종 × 체형 마름·보통·통통 15가지를 모두 열어 연령 모형과 굵기 차이를 본다(SC-013). 하의 미상 회색이 그대로다.
4. "연령 미상" 배지 확인(연령 예시 문구는 없음). 어느 방향에서도 얼굴 없음.

## R6. 계속 걷기 (US5)

1. 마네킹 상세에 들어오자마자 걷는다. `__figure3d.walking === true`, `mixerTime`이 증가.
2. 세 주기(4초) 이상 보며 모형이 화면 중심에서 벗어나지 않고 끊김이 없다. 앞·옆·뒤와 드래그 중에도 걷는다.
3. 3초 동안 `renders` 증가를 세어 초당 30 안팎이고 그보다 많지 않다(SC-014).
4. 탭을 숨겼다 2초 뒤 돌아온다. 숨긴 동안 `renders` 증가 0, 돌아오면 이어서 걷는다. 3D 영역을 스크롤로 화면 밖에 두었을 때도 증가 0.
5. 걷는 경보 → 다른 연령 경보 → 홈. 새 경보는 해당 연령으로 걷고, 홈에서는 캔버스 0개·`__figure3d` 없음. 10번 오가도 WebGL 경고 없음, 기하·텍스처 수가 늘지 않음.
6. 움직임 줄이기(개발자 도구 Rendering의 prefers-reduced-motion: reduce)를 켜도 똑같이 걷는다.
7. `.glb` 요청을 막으면 도형 인형이고 `walking === false`, 정지 상태 렌더 증가 0.

## R7. 의상 파츠 (US6)

1. 반팔+반바지, 후드티+긴바지, "패딩 점퍼"+긴바지+특징 "모자, 백팩", 점퍼+치마+슬리퍼, 코트+긴바지+특징 "벙거지", "빨간 민소매"+"검정 구두" 착의 경보를 연다.
   **기대**: `__figure3d.outfit`이 각각 {tee, shorts, sneakers}, {hoodie, pants, sneakers}, {puffer, pants, sneakers, cap, backpack}, {jumper, skirt, slides}, {coat, pants, sneakers, bucket}, {sleeveless(빨강), pants, dress_shoes(검정)}. 화면에서 같은 모양이 보인다. (파츠 41종 반영 전 기대값은 jacket과 회색 long·sneakers였다)
2. 반팔·반바지·치마·슬리퍼에서 드러난 팔뚝·종아리·발이 중립 마네킹 색이고 옷 색이 아니다. 모자·가방은 회색.
3. 겉옷 경보에서 상의 파츠가 하나뿐이다(긴팔과 겹치지 않음).
4. 두 경보를 같은 파츠로 연달아 열어 두 번째에 새 `.glb` 요청이 없다. 착장별 `.glb` 내려받기 합계가 500KB 이하다.
5. 가장 큰 착장(패딩+모자+백팩)에서 `info.render.calls`, `triangles`를 기록한다.
6. 걷는 중 옷·소품이 몸에서 떨어지거나 팔·다리를 뚫고 나오는지 앞·옆·뒤에서 본다(관통은 눈으로 판정, 결과 기록).
7. 360px 폭에서 키 210cm 성인·모자 착장과 유아 착장의 머리·모자·발이 잘리지 않는다.

## R8. 파츠 41종 (US6 확장, spec FR-026~FR-029)

1. 상의 "회색 가디건", 하의 "남색 슬랙스", 신발 "검정 구두", 특징 "안경, 지팡이"인 고령자 경보.
   **기대**: `outfit`이 {cardigan, slacks, dress_shoes, eyes: glasses, aid: cane}. 가디건·슬랙스·구두가 각 색이고 단추·밑창은 모형 색, 안경·지팡이는 회색. 손이 지팡이에서 떨어지지 않고 걷는다.
2. 상의 "꽃무늬 원피스"(색 키 빨강), 신발 "흰 샌들". **기대**: {dress, legs, sandals}. 원피스 빨강, 하의 파츠 없음, 다리·발은 중립 색, 샌들 끈 흰색.
3. 상의 "검정 롱패딩", 하의 "청바지", 신발 "갈색 부츠", 특징 "비니, 마스크". **기대**: {longpuffer, jeans, boots, beanie, mask}. 청바지 밑단이 부츠 안으로 들어가고 비니·마스크는 회색.
4. 상의 "패딩 조끼", "가디건과 셔츠", "후드집업", "패딩점퍼". **기대**: puffer, cardigan, ziphood, puffer(점퍼 아님).
5. 하의 "교복", 신발 "흰 고무신". **기대**: 하의 회색 긴바지, 신발 회색 운동화(US2).
6. 특징 "손가방, 보행기". **기대**: `aid: walker`, `bag: null`, 손가방은 칩으로만. 두 손이 보행기를 잡고 걷는다.
7. 가장 무거운 착장(고령자 롱패딩+청바지+부츠+비니+백팩+선글라스+마스크)에서 `.glb` 합계 500KB 이하와 `info.render.calls`·`triangles`를 기록한다.
8. 360px에서 원피스·롱패딩·보행기 착장의 머리부터 발·바퀴까지 잘리지 않는다.

## 마무리

- `npm run lint`, `npm run build`, `node --test src/utils/appearance3d.test.js` 통과(`mobile/` 복사본이 있어야 빌드되고, 재질 표 검사가 파일을 읽는다).
- MR은 Draft로 두고, 모형 브랜치 GLB가 master에 들어온 뒤 병합한다.
