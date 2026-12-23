# Contract: 프론트엔드 컴포넌트, 슬롯 및 상태 연동

**Feature**: `004-density-report` | **Date**: 2026-12-21 | **Spec**: [spec.md](../spec.md)

> 색과 선 모양, 범례, 안 간 길 표시는 [008](../../008-road-footprints/contracts/frontend-components.md)이 바꾸었다. 이 문서와 다르면 008을 따른다.

## 1. 디자인 토큰 추가 (`lint:design` 준수)

`.vue` 파일 내 리터럴 색상 금지 규칙(`scripts/lint-design.mjs`)을 지키기 위해 4단계 발길 밀집도 색상을 토큰으로 정의한다.

- `../frontend/src/styles/tokens.css`:
  - `--density-1: #22b45a;` (1~2명, 초록)
  - `--density-2: #f59e0b;` (3~4명, 주황)
  - `--density-3: #e02d2d;` (5명 이상, 빨강)
  - 안 감(`0명`)은 도형을 그리지 않고 색 없음으로 둔다.
- `../frontend/src/styles/canvasTokens.js`:
  - `DENSITY_1: '#22b45a'`
  - `DENSITY_2: '#f59e0b'`
  - `DENSITY_3: '#e02d2d'`

## 2. Geohash-8 디코더 (`../frontend/src/utils/geohash.js`)

```js
export function decodeGeohashBounds(hash)
// 반환: { sw: { lat, lng }, ne: { lat, lng } }
```

- 순수 JS 구현, 외부 라이브러리 없음.
- 잘못된 길이(`!== 8`)나 base32 외 문자가 들어오면 `null`을 반환해 렌더링 오류를 막는다.

## 3. 컴포넌트 계약

### `DensityLayer.vue` (`../frontend/src/components/search/DensityLayer.vue`)

- **Props**:
  - `map`: Object | null (Kakao Map 원본 객체, `markRaw`)
  - `kakao`: Object | null (Kakao SDK 원본 객체, `markRaw`)
  - `cells`: Array (`[{ cellHash, participantCount, level }]`)
  - `autoFit`: Boolean, `fitKey`: 발길 전체에 지도를 한 번 맞춘다
- **동작**:
  - `KakaoMap`의 `<template #layers>` 슬롯 안에 배치한다.
  - `cells` 각 항목의 `decodeGeohashBounds(cellHash)`로 `kakao.maps.Rectangle`을 그린다 (`zIndex: 1`, `SearchPathLayer`의 본인 파란 경로보다 아래).
  - 색상 매핑: `level === 1` -> `CANVAS_TOKENS.DENSITY_1`, `level === 2` -> `CANVAS_TOKENS.DENSITY_2`, `level === 3` -> `CANVAS_TOKENS.DENSITY_3`.
  - 008부터 길 자료를 쓸 수 없는 곳에서만 그린다. 범례는 화면마다 지도 아래에 `DensityLegend`로 둔다.
  - 완료율, `%`, `"수색 완료"` 표현을 절대 포함하지 않는다(헌법 II).
  - 지도 미로드(`MapPlaceholder`) 환경에서도 범례와 상태 문구로 깨지지 않고 안내한다.

### `AlertReport112Actions.vue` (`../frontend/src/components/alert/AlertReport112Actions.vue`)

- **Props**:
  - `alert`: Object | null (`{ alertId, isTest, sourceLabel, status }`)
- **동작**:
  - 최소 터치 영역 `var(--tap)`(`44px`)의 두 버튼을 나란히 또는 좁은 폭(`360px`)에서 겹치지 않게 배치한다.
  - `"비슷한 사람 제보하기"`:
    - 비로그인 시 `savePendingAction({ type: 'ROUTE', to: '/alerts/' + alertId + '/report' })` 후 `user.openLoginSheet('목격 제보를 남기려면 로그인이 필요합니다.')`. 기존 `stores/user.js` `consumePostLoginNavigation`이 `type: 'ROUTE'`를 읽어 로그인 완료 시 1회 자동 복귀한다(취소 시 `closeLoginSheet`가 대기 액션을 지워 미진입).
    - 로그인 시 `{ name: 'report', params: { id: alertId } }`로 이동.
  - `"112 신고 연결"`:
    - **로그인 요구 없음** (비로그인 즉시 허용).
    - 곧바로 `tel:112`를 열지 않고 `Safety112Sheet.vue`를 연다.

### `Safety112Sheet.vue` (`../frontend/src/components/alert/Safety112Sheet.vue`)

- **Props**:
  - `open`: Boolean
  - `isTest`: Boolean (default `false`)
  - `sourceLabel`: String (default `''`)
- **Emits**: `close`
- **동작**:
  - 안전 안내 문구 고정 노출: `"직접 데려가거나 다가가지 마세요. 안전한 거리에서 현재 위치를 경찰에 알려 주세요"`
  - 열릴 때 1회 현재 위치와 도로명 주소(`addressOf`) 조회. 위치 권한 거부 또는 주소 변환 실패 시 오류로 막지 않고 주소 영역만 `"위치 주소를 확인하지 못했어요"`로 표시한다.
  - `"주소 복사"` 버튼: `navigator.clipboard.writeText(addr)` (폴백 포함) 후 복사 완료 안내.
  - `sourceLabel`이 있으면(예: 안전Dream 경보) `[자료 출처: 경찰청]`과 실종아동찾기센터 `182` 안내를 가리지 않고 하단에 표시한다.
  - **발신 차단 (`TEST` 경보, 헌법 MVP 규칙)**:
    - `isTest === true`이면 발신 버튼 클릭 시 `tel:112`를 열지 않고 `"시연용 TEST 경보라 실제 112 전화를 연결하지 않습니다."` 안내만 표시한다.
    - `isTest === false`이면 사용자가 직접 발신을 눌렀을 때만 `tel:112`를 연다.

### `ReportView.vue` (`../frontend/src/views/ReportView.vue`, 기존 수정)

- 화면 최상단에 `"직접 접촉하거나 뒤쫓지 마세요"` 경고 배너를 가장 먼저 표시한다(헌법 I).
- 진입 시 1회 현재 위치와 시각을 자동 입력(연속 위치 감시 금지, 헌법 III). `KakaoMap`의 `pick` 이벤트로 핀을 미세 조정할 수 있다. 위치 미확보 시 잘못된 좌표를 넣지 않고 `"지도에서 목격 지점을 직접 눌러 선택해 주세요"` 안내를 띄운다.
- 메모 필수(`memo.trim().length > 0`), 사진 선택(`jpg`, `png`, `webp`, `<= 5MB`).
- **사진 실패 선전송 폴백**:
  - 사진이 포함된 multipart 제출이 실패(형식/용량/네트워크/서버 오류)하고 오류 코드가 `ALERT_RELEASED`/`ALERT_NOT_FOUND`가 아니면, 메모와 좌표를 유지한 채 **`"메모와 위치만 먼저 보내기"`** 1탭 버튼을 노출한다.
  - 클릭 시 `application/json` 요청으로 사진 없이 즉시 전송한다.
- 제출 성공 시 `Safety112Sheet`를 열어 112 안전 안내로 자연스럽게 연결한다.
- `ALERT_RELEASED` / `ALERT_NOT_FOUND` 수신 시 저장 실패가 아닌 경보 종료 안내 화면을 표시하고 `search.handleAlertReleased(alertId)` 호출.

### `AdminReportFeed.vue` (`../frontend/src/components/admin/AdminReportFeed.vue`)

- **Props**:
  - `alertId`: Number | null
  - `reports`: Array
  - `loading`: Boolean
- **Emits**: `status-changed`, `select-report`, `open-photo`
- **동작**:
  - 선택된 경보의 목격 제보를 최신순으로 표시하고 선택된 제보는 관제 지도 핀과 연동한다.
  - 상태 선택/버튼으로 `"미처리"`(`UNHANDLED`), `"경찰 전달 완료"`(`FORWARDED`), `"숨김"`(`HIDDEN`) 사이에서 양방향 되돌리기 가능(Q3=A).
  - 사진 열람 시 `Authorization: Bearer <token>` 헤더를 붙여 `/api/admin/reports/{reportId}/photo`를 `fetch` -> Blob URL로 표시하고 모달 닫기/언마운트 시 `URL.revokeObjectURL`로 해제한다 (토큰 쿼리 파라미터 금지).

## 4. `useRealtime.js` (`../frontend/src/composables/useRealtime.js`)

```js
export function useRealtime({ mode, alertId, onEvent, onResync })
// mode: 'public' | 'admin'
// 반환: { connected, fallbackPolling, start, stop }
```

- `mode === 'public'`: `ws(s)://<host>/ws/alerts/${alertId}` 연결.
- `mode === 'admin'`: `ws(s)://<host>/ws/admin` 연결 후 `onopen` 즉시 `{ type: 'AUTH', token: localStorage.getItem('accessToken') }` 전송.
- `ALERT_RELEASED` 수신 시 `onEvent` 전달과 함께 `search.handleAlertReleased(msg.alertId)` 실행.
- 지수 백오프 재연결(`1s ~ 30s` + jitter), 재연결 시 `onResync()` 호출, 연속 실패/미지원 시 `15s` REST 폴링 폴백.
- `onBeforeUnmount` 자동 정리.

## 5. 기존 화면 조립 슬롯 계약

| 화면 | 기존 슬롯/영역 | 조립 내용 |
| --- | --- | --- |
| `AlertDetailView.vue` | `[data-slot="search-report-112"]` + (신규) 미니 지도 `<template #layers>` | `KakaoMap` 미니 지도(`DensityLayer`, `DensityLegend`) 추가, 기존 `SearchJoinAction` 옆에 `AlertReport112Actions` 배치, 기존 `[자료 출처: 경찰청]` (`alert.sourceLabel`) 유지 |
| `StatusView.vue` | `<KakaoMap><template #layers><div data-slot="density-layer"></div></template></KakaoMap>` | `DensityLayer` 교체 + `useRealtime(mode: 'public')` 연결 + 완료율/백분율 문구 제거 |
| `SearchingView.vue` | `<template #layers><SearchPathLayer ... /><div data-slot="density-layer"></div></template>` + `[data-slot="report-112-actions"]` | `DensityLayer`를 `SearchPathLayer` 아래에 배치해 파란 내 경로가 위에 보이게 조립, 기존 하드코딩 `tel:112` 링크를 `AlertReport112Actions`로 교체(TEST 차단 보장), `useRealtime(mode: 'public')` 연결 |
| `AdminDashboardView.vue` | 관제 지도 + KPI + 제보 테이블 | `DensityLayer` + 제보 위치 핀, `GET /api/admin/metrics`(`activeSearchers`, `unhandledReports`), `AdminReportFeed` (`UNHANDLED`/`FORWARDED`/`HIDDEN` 되돌리기), `useRealtime(mode: 'admin')` 연결 |

## 6. 기존 API 모듈 갱신 범위

- `../frontend/src/api/density.js` (신규): `getAlertDensity(alertId)`, `injectSyntheticTracks(alertId, body)`, `deleteSyntheticTracks(alertId)`
- `../frontend/src/api/reports.js` (수정): `createReport(alertId, payload, photoFile?)` (사진 있으면 `FormData`, 없으면 `application/json`)
- `../frontend/src/api/admin.js` (수정): `getAdminMetrics(alertId?)`, `getAdminAlertReports(alertId)`, `updateReportStatus(reportId, status)`, `fetchReportPhotoBlob(reportId)` (Bearer 헤더 fetch)
