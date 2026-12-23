# Contract: 화면 컴포넌트와 그리기 규칙

**Feature**: `008-road-footprints` | **Date**: 2026-12-23 | **Spec**: [spec.md](../spec.md)

## 1. 색 토큰

`../frontend/src/styles/tokens.css`와 `canvasTokens.js`에 같은 값을 둔다. 화면 파일에는 색을 직접 적지 않는다(`lint:design`).

| 토큰 | 값 | 쓰임 |
| --- | --- | --- |
| `--density-1` / `DENSITY_1` | `#22b45a` | 1~2명. 004의 연노랑을 바꾼다 |
| `--density-2` / `DENSITY_2` | `#f59e0b` | 3~4명 |
| `--density-3` / `DENSITY_3` | `#e02d2d` | 5명 이상 |
| `--road-todo` / `ROAD_TODO` | `#2f6fed` | 진한 점선 |
| `--road-todo-far` / `ROAD_TODO_FAR` | `#8db0f7` | 연한 점선 |

간 길의 짙은 테두리는 `--density-1-edge` `#14532d`, `--density-2-edge` `#92400e`, `--density-3-edge` `#7f1d1d`다. `canvasTokens.js`에도 같은 이름 규칙으로 둔다. 내 길은 기존 `ME`를 쓴다.

## 2. 선 모양

아래에서 위 순서로 그린다.

| 순서 | 대상 | 굵기 | 모양 |
| ---: | --- | ---: | --- |
| 1 | 먼 안 간 길 | 2 | 연한 파랑 `shortdash` |
| 2 | 가까운 안 간 골목 | 3.5 | 흰 밑선 6 위에 진한 파랑 `shortdash` |
| 3 | 길 밖 칸 | 땅에서 약 24m | 같은 단계 색의 연한 띠. 진하기 `0.42`, 테두리 없음 |
| 4 | 간 길 1, 2, 3단계 | 5, 7, 9 | 실선. 짙은 테두리와 흰 테두리 |
| 5 | 내 길 | 6 | 파란 실선과 흰 테두리 |

- 간 길에 든 조각은 점선에서 뺀다. 내 길에 든 조각은 점선과 간 길 위에 덮인다.
- 띠의 굵기는 지도 3단계에서 24픽셀이고 한 단계 멀어질 때마다 반으로 줄인다. `8`픽셀보다 가늘어지지 않는다. 단계가 다른 이웃 칸은 낮은 단계 색으로 잇고 높은 단계를 위에 그린다.
- 간 길의 굵기는 지도 4단계까지 표의 값이고 5단계는 `0.7`배, 6단계부터는 `0.45`배다. 멀리서 볼 때 짧은 길이 뭉쳐 보이지 않게 한다.
- 지도 6단계부터 점선(1, 2)을 숨긴다. 간 길과 띠는 남긴다. 다시 확대하면 점선이 돌아온다.
- 점선에 가려 상호나 핀을 누르지 못하는 일이 없도록 선은 누를 수 없게 둔다.

## 3. 컴포넌트와 파일

### `api/roads.js` (새 파일)

- `getAlertRoads(alertId, options)`: `GET /alerts/{alertId}/roads`. 목 자료는 역삼동 표본의 일부를 쓴다.

### `utils/roadLines.js` (새 파일, 단위 시험 있음)

```js
joinPieces(pieces)                       // 끝이 이어진 조각을 한 줄로 붙인다. 갈림길에서는 끊는다
splitTodo(pieces, doneIds, center, nearM) // { near: [...], far: [...] }. near는 ALLEY만
joinOffRoadCells(cells, lines)            // { 1: [...], 2: [...], 3: [...] }. 길 밖 칸을 띠로 이을 선분
metersFrom(a, b)                          // 두 위치({ lat, lng }) 사이의 거리
```

- 거리는 조각 가운데 점까지의 직선으로 잰다. `center`가 없으면 모두 `far`다.
- `joinOffRoadCells`는 위아래, 양옆으로 붙은 칸의 가운데를 잇는다. 대각선은 사이에 놓인 칸이 없을 때만 잇는다. 이웃이 하나 이하인 끝 칸은 `35m` 안에서 가장 가까운 간 길에 잇고, 없으면 잇지 않는다. 혼자 떨어진 칸은 둥근 점으로 남는다. 공개된 칸의 자리만 쓰므로 걸은 순서와 시각은 드러나지 않는다.

### `composables/useRoadFootprints.js` (새 파일)

- 네 화면이 함께 쓴다. `/density`와 `/roads`를 받고 `DENSITY_UPDATED`를 반영한다.
- 받는 값: `alert`(지금 경보), `onGone(alertId)`(조회했더니 해제된 경보일 때 한 번 부른다)
- 돌려주는 값: `mode`(`ROADS`, `CELLS`), `roadStatus`, `lines`, `offRoadCells`, `cells`, `pieces`, `attribution`, `empty`(조회했는데 발길이 하나도 없음), `open(alertId)`, `reload()`, `apply(message)`(`DENSITY_UPDATED` 반영), `clear()`
- 발길을 아직 받지 못했으면 `pieces`를 비워 둔다. 지나간 길이 잠깐 안 간 길로 보이지 않게 한다.
- `/roads`는 `code`가 `ALERT_NOT_FOUND`인 `404`만 해제로 본다. 그 밖의 `404`는 길 자료를 못 받은 것으로 보고 `CELLS`로 둔다.
- 경보를 바꾸거나 `clear()`한 뒤 도착한 응답은 버린다.
- `ALERT_RELEASED`, `404`, 화면을 떠날 때 `clear()`한다. 브라우저 저장소에는 아무것도 쓰지 않는다(FR-016).
- 재연결로 다시 맞출 때와 경보의 `coordPrecision`이 바뀌었을 때 `/roads`도 다시 받는다. 003이 대략 위치를 정확한 위치로 바꿀 수 있다.

### `components/search/RoadFootprintLayer.vue` (새 파일)

- **Props**: `map`, `kakao`, `lines`, `offRoadCells`, `pieces`, `near`(`{ lat, lng, radiusM }`), `myRoad`
- `KakaoMap`의 `layers` 슬롯에 넣는다. 2장의 규칙대로 그리고 사라질 때 모두 지운다.
- 지도의 `zoom_changed`를 듣고 점선을 숨기거나 보이고, 띠의 굵기를 다시 맞춘다.
- `near`가 바뀔 때는 점선 두 묶음만 다시 그린다. 내 위치가 `10m` 넘게 움직였을 때만 바꾼다.
- 지도 객체는 `markRaw`로 받고 깊게 감시하지 않는다(002 `SearchPathLayer`에서 겪은 무한 다시 그리기).

### `components/search/DensityLayer.vue`, `SearchPathLayer.vue` (남김)

- `mode`가 `CELLS`이면 지금처럼 `DensityLayer`를 쓴다. 칸의 색과 테두리는 간 길과 같은 토큰을 쓴다. `ROADS`일 때는 네모 칸을 그리지 않는다. 범례는 화면마다 지도 아래에 두므로 `showLegend`는 없앤다.
- `myRoad`가 `null`이면 지금처럼 `SearchPathLayer`가 `segments`를 그린다.

### `components/search/DensityLegend.vue` (고침)

- **Props**: `mode`, `roadStatus`, `showMine`, `showOffRoad`
- 견본은 네모 칸이 아니라 실제 선 모양으로 그린다. 안 간 길, 1~2명, 3~4명, 5명+, 수색 중이면 내 길. 길 밖 칸이 있을 때만 연한 띠 견본과 "길 표시가 없는 곳"을 더한다. 공원뿐 아니라 길 자료 범위 밖의 기록도 띠로 보이므로 "공원"이라고 적지 않는다

| 상태 | 문구 |
| --- | --- |
| 점선이 있을 때 | "점선 길은 아직 발길이 확인되지 않았어요", "가까운 길은 진하게 보여요", "ON동네 이웃들의 기록이에요" |
| 점선이 있을 때 안전 안내(FR-020) | "막혔거나 위험해 보이면 들어가지 말고 주변을 먼저 살펴 주세요" |
| `NO_EXACT_LOCATION` | "정확한 목격 지점이 알려지지 않아 지나간 길만 보여요", "ON동네 이웃들의 기록이에요" |
| `mode`가 `CELLS` | "이 지역은 골목 표시를 할 수 없어 지나간 곳을 네모로 보여 드려요", "ON동네 이웃들의 기록이에요" |

- 완료율, 백분율, "수색 완료"를 쓰지 않는다. 360px에서 두 줄까지 접히고 잘리지 않는다(FR-018).

### `components/search/MapAttribution.vue` (새 파일)

- 지도 오른쪽 아래에 `© OpenStreetMap contributors`를 항상 보이게 두고 저작권 안내로 연결한다.
- 카카오 로고와 겹치지 않아야 한다. 길 자료를 그린 화면에만 둔다.

## 4. 화면마다 다른 것 (FR-001)

| 화면 | 진한 점선 기준 | 처음 지도 단계 | 그 밖에 |
| --- | --- | --- | --- |
| 수색 현황 `StatusView` | 목격 지점 200m | 3 | 목격 지점을 가운데 두고 연다. 간 길 전체에 맞추던 지금의 자동 맞춤은 `mode`가 `CELLS`일 때만 쓴다. 360px 화면에는 약 360m만 들어와 200m 안이 다 보이지는 않는다. 정확한 지점을 모르면 처음 받은 발길 가운데 가장 많이 지나간 곳을 가운데 두고, 그 뒤로는 지도를 옮기지 않는다 |
| 상세의 작은 지도 `AlertDetailView` | 목격 지점 200m | 3, 대략 위치는 8 | |
| 수색 중 `SearchingView` | 내 위치 130m | 4 | `myRoad`와 내 위치 |
| 관제 `AdminDashboardView`, `AdminAlertMap` | 목격 지점 200m | 6, 경보를 고르면 4. 폭이 1000px 이상이면 3 | 고른 경보의 길만 그린다. 검증 전 경보는 발길을 조회할 수 없으므로 범례도 두지 않고, 공개로 바뀌면 다시 받는다 |

`AdminAlertMap`과 `AdminDashboardView`는 003 화면이다. 고치기 전에 상대에게 알린다.
