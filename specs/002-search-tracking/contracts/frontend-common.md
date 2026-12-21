# 프론트 공통·단말 해제 신호 계약 (C5, C4 임시)

**소유**: 002 · B · **쓰는 쪽**: `001` 화면(`HomeView`, `AlertDetailView`, `MockAlertView`), `002` 화면, 추후 `003`·`004`·`005`

이 문서는 기능 분담 4장의 C5(프론트 공통)와 C4(단말 해제 신호 임시 모양), 기능 분담 7장의 충돌 규칙(라우터·레이아웃·컴포넌트 슬롯·브랜드 토큰)을 확정한다.

## 1. `src/api/client.js` 공통 호출 규약

`001`이 이미 사용하는 호출 모양 `request(method, path, options)`를 **그대로 유지**한다([001 research 7절](../../001-alert-appearance/research.md#7-b-소유-항목의-임시-가정)).

```js
request(method, path, { params, body, headers, signal, timeoutMs = 10000, suppressToast = false, silentAuth = false, mock, mockError } = {})
```

| 동작 | 규약 |
| --- | --- |
| 쿼리 문자열 | `params`에서 값이 `undefined`, `null`, `''`인 키는 제외하고 `URLSearchParams` 생성 |
| 본문 직렬화 | `body instanceof FormData`이면 `Content-Type` 헤더를 붙이지 않아 브라우저가 multipart boundary를 자동 설정. 일반 객체면 `Content-Type: application/json` + `JSON.stringify(body)` (`001` `admin.js` 업로드 통합 가능) |
| 인증 헤더 | `localStorage.getItem('accessToken')`이 있으면 `Authorization: Bearer {token}` 자동 첨부 |
| 오류 객체 `ApiError` & 토스트 억제 | 모든 실패는 `new ApiError({ status, code, message, fieldErrors })` throw. 백엔드 `ErrorResponse` JSON 파싱 실패 시에도 한국어 기본 메시지 제공 (`status: 0, code: 'NETWORK_ERROR'` / `'TIMEOUT'` / `'ABORTED'`). `suppressToast !== true`인 예기치 않은 `5xx`/네트워크 오류는 `GlobalToast`(`toastStore`)에 알리고, 백그라운드 위치 재전송 등은 `suppressToast: true`로 화면 방해를 막는다 |
| `401 UNAUTHORIZED` | `silentAuth === true`가 아니면 `setUnauthorizedHandler(fn)` 등록 콜백 호출 → `userStore.clearAuthFor401()` + `searchStore.abortActiveForAuthLoss()`(수집·Wake Lock 중단) + 필요 시 로그인 시트 표시. (`KAKAO_AUTH_FAILED`는 로그인 시트·콜백 실패 안내로 처리). 또한 `HomeView.vue` 등 공개 화면이 비로그인·만료 토큰으로 `401`에 막히지 않도록 `HomeView.vue`는 `await userStore.restoreAuth()`(`silentAuth: true`로 토큰이 있을 때만 검증. `401`이면 토큰을 조용히 지우고, 통신 오류·시간 초과·`5xx`면 토큰을 남겨 다음 호출에서 다시 확인한다. 수색 중 통신이 끊긴 채 새로 고쳐도 로그인이 풀리지 않게 하기 위해서다)를 호출하며 `002-base` MR에서 A와 맞춘다 |
| `mock` / `mockError` | `VITE_USE_MOCK !== 'false'`일 때만 동작 (`mockError`가 있으면 `ApiError`로 reject). `auth.js`·`searches.js`·`users.js`는 기본 목 응답도 함께 두어 `.env.local` 미설정 실행에서도 깨지지 않게 한다 |

## 2. 라우터 도메인 분리 · 권한 가드 · 1회 복귀 (`src/router/index.js`, `src/router/routes/*.js`)

현행 종류별 폴더는 유지하고 라우트 정의만 도메인별 파일로 분리해 `router/index.js`에서 합병함으로써 A(`/alerts/**`, `/admin/**` → `alert.js`, `admin.js`)와 B(공통·수색·마이 → `public.js`, `search.js`, 가드)의 Git 충돌을 차단한다(기능 분담 7장 정렬).

| 파일 (소유) | 경로 | 이름 | 레이아웃 | `meta` | 접근 |
| --- | --- | --- | --- | --- | --- |
| `routes/alert.js` (A) | `/` | `home` | `MobileLayout` | `tab: true` | 공개 |
| `routes/alert.js` (A) | `/alerts/:id` | `alert-detail` | `MobileLayout` | `tab: false` | 공개 (001 A 소유) |
| `routes/search.js` (B) | `/status` | `status` | `MobileLayout` | `tab: true` | 공개 (002 신설) |
| `routes/search.js` (B) | `/alerts/:id/searching` | `searching` | `MobileLayout` | `tab: false, requiresAuth: true, hideSearchToast: true` | 로그인 필수 |
| `routes/search.js` (B) | `/alerts/:id/report` | `report` | `MobileLayout` | `tab: false, requiresAuth: true, hideSearchToast: true` | 로그인 필수 (004) |
| `routes/search.js` (B) | `/my` | `my` | `MobileLayout` | `tab: true, requiresAuth: true` | 로그인 필수 |
| `routes/public.js` (B) | `/auth/kakao/callback` | `kakao-callback` | 단독 | `tab: false, hideSearchToast: true` | 공개(인가 코드 처리) |
| `routes/public.js` (B) | `/forbidden` | `forbidden` | 단독 | `tab: false, hideSearchToast: true` | 권한 부족 안내 (`ForbiddenView.vue`) |
| `routes/admin.js` (A) | `/admin` | `admin` | `AdminLayout` | `requiresAuth: true, requiresAdmin: true, hideSearchToast: true` | `ADMIN`만 (003/005) |
| `routes/admin.js` (A) | `/admin/alerts/new` | `admin-test-alert` | `AdminLayout` | `requiresAuth: true, requiresAdmin: true, hideSearchToast: true` | `001 US4`가 `/admin/mock`으로 옮길 때까지 `AdminLayout.vue` 호환용 임시 유지 |
| `routes/admin.js` (A) | `/admin/mock` | `admin-mock` | `AdminLayout` | `requiresAuth: true, requiresAdmin: true, hideSearchToast: true` | `ADMIN`만 (001 S-09) |
| `routes/{public,search}.js` | `/onboard`, `/alerts/:id/zones` | `onboard`, `zone-map` (임시 유지) | — | — | `routes/search.js`·`AlertDetailView`·`MyView`가 교체되기 전까지 각각 `{ name: 'home' }`, `{ name: 'status' }`로 리다이렉트(런타임 오류 방지) |
| `router/index.js` (B) | `/:pathMatch(.*)*` | — | — | — | `{ name: 'home' }` 폴백 리다이렉트 유지 |

### Vue Router 5 & Pinia 4 규약 · 1회 복귀(`sessionStorage`) · 종료 후 상태 전달 (`FR-003`, `FR-007`)

- `routes/alert.js`와 `routes/search.js`는 **`MobileLayout`의 자식 라우트 배열**을 내보내고, `router/index.js`가 단 하나의 `{ path: '/', component: MobileLayout, children: [...alertRoutes, ...searchRoutes] }` 아래로 합쳐 레이아웃 재마운트를 막는다.
- `router.beforeEach(async (to) => ...)`는 Vue Router 5 권장 규약대로 3번째 `next` 인자 없이 반환값(`true` / `false` / `{ name: 'forbidden' }`)만 사용하고, Pinia 4 Setup Store는 모듈 최상위가 아닌 가드 콜백 내부에서 호출한다. 모든 Setup Store(`user`, `search`, `toast`)는 경보 해제·로그아웃 일괄 초기화를 위해 명시적 `reset()` 메서드를 구현한다.
- 저장 키: `sessionStorage` **`ondongne.pendingAction`** (JSON)
  ```json
  { "type": "START_SEARCH", "alertId": 1, "to": "/alerts/1", "createdAt": 1797830000000 }
  ```
  또는 `{ "type": "ROUTE", "to": "/my", "createdAt": ... }`
- **소비·만료 규칙**: `createdAt` 기준 **15분 TTL**을 넘기거나, 카카오 콜백(`/auth/kakao/callback`에서 `?error=` 수신·`code` 누락·`POST /api/auth/kakao` 실패), 시험용 로그인 성공 직후, `LoginSheet` 닫기/취소 시 즉시 `sessionStorage.removeItem('ondongne.pendingAction')` 한다.
  - `ROUTE`: 대상 경로로 `router.replace(pending.to)` 이동.
  - `START_SEARCH`: `KakaoCallbackView` 또는 `LoginSheet`(시험용 로그인 성공)에서 `userStore.pendingStartAlertId = pending.alertId`를 설정하고 필요 시 `/alerts/{alertId}` 또는 `/status`로 이동한다. 같은 화면 안에서 시험용 로그인을 마쳐 라우트 변경이 없더라도 `SearchJoinAction.vue`가 `onMounted`와 `watch`로 `pendingStartAlertId`를 1회 감지·즉시 초기화한 뒤 ① `GET /api/alerts/{alertId}` 경보 활성 재확인(`404`면 안내 후 미시작) → ② 위치 권한 확인(`FR-008`) → ③ `POST /api/alerts/{alertId}/searches` 순서로 진행한다.
- 비로그인 상태에서 `meta.requiresAuth` 라우트에 직접 URL 진입 시 `ROUTE` 의도를 저장하고 `LoginSheet`를 연다. 로그인 완료되었으나 `meta.requiresAdmin`이고 `userStore.isAdmin == false`면 `/forbidden`(`ForbiddenView.vue`)으로 이동시켜 `"관리자 권한이 필요합니다"` 안내와 홈 이동을 표시한다(FR-005).
- 수동 로그아웃(`MyView.vue`) 시에도 `userStore.logout()`이 `searchStore.abortActiveForAuthLoss()`(위치 감시·Wake Lock·토스트·세션 정리)를 실행한 뒤 `/`로 이동한다(`FR-006`).
- `/alerts/:id/searching` 직접 진입 시 URL `:id`는 `alertId`이므로 `GET /api/searches/active`로 복구한다(`204`면 `DEMO` 폴백 없이 `/alerts/:id`로 이동, 다른 경보 세션이면 `"이미 다른 경보를 수색 중입니다"`와 기존 수색 이동 버튼 표시). 수색 진행·토스트의 경보 요약은 `GET /api/alerts/{alertId}`로 가져온다(`404`면 즉시 해제 처리).
- 수색 종료 직후 `SearchingView`는 `PATCH /finish` 요약(`distanceM`, `durationSeconds`, `alertId`)을 일회성 `searchStore.lastFinishedSummary`에 담아 `/status?alertId={id}`로 이동하고, `StatusView`가 방금 종료한 경보를 기본 선택하며 `/status`를 떠나면 요약을 지운다(`FR-007`, `FR-019`).

## 3. 하단 3탭 · `<Teleport to="body">` 루트 오버레이 (`App.vue`, `MobileLayout.vue`, `FR-007`)

- **하단 3탭**: `홈 (/)`, `수색 현황 (/status)`, `마이 (/my)` — 오직 `route.meta.tab === true`인 위 3개 화면에서만 표시한다 (`height: calc(var(--bottom-nav-height) + env(safe-area-inset-bottom, 0px))`, `z-index: var(--z-tabbar)`).
- **`App.vue` `<Teleport to="body">` 루트 마운트**:
  - `ActiveSearchToast.vue` (`role="status" aria-live="polite"`, `z-index: var(--z-search-bar)`), 일시 오류·안내 토스트 `GlobalToast.vue` (`stores/toast.js`, `z-index: var(--z-toast)`), 공용 바텀시트 `ModalSheet.vue` 기반 `LoginSheet.vue` (`z-index: var(--z-sheet)`)를 `MobileLayout.vue`가 아닌 **`App.vue` 루트에서 `<Teleport to="body">`로 분리 마운트**한다. 이로써 `/admin/**` 직접 비로그인 진입 시에도 `LoginSheet`가 열리고, 일시 오류 토스트가 상시 `"수색 중"` 바를 지우지 않으며, 카카오 지도·Three.js 캔버스와의 쌓임 맥락(`z-index`) 충돌을 방지한다.
- **전역 `ActiveSearchToast.vue`**:
  - 노출 조건: `searchStore.isSearching === true` AND `!route.meta.hideSearchToast` AND `!userStore.loginSheetOpen` (홈·수색 현황·마이·실종자 상세에서 표시, 수색 진행·로그인 시트·목격 제보·관리자 화면에서는 숨김).
  - 표시 내용: `"기록 중"` 상태 표시, 수색 대상 경보 요약(예: `경보 #{alertId}` 또는 경보 장소/가린 이름), 1초 단위 실시간 경과 시간(`MM:SS`), 누적 이동 거리(`m` / `km`), 누르면 `/alerts/{activeAlertId}/searching`으로 복귀.
  - 위치: `route.meta.tab === true`인 화면에서는 하단 3탭 바로 위(`bottom: calc(var(--bottom-nav-height) + 12px + env(safe-area-inset-bottom, 0px))`), `alert-detail` 같은 비탭 공개 화면에서는 **상단 헤더 바 바로 아래 고정 배너**로 두어 `360px` 폭에서도 하단 `SearchJoinAction` 버튼 영역과 절대 겹치지 않게 한다(`FR-007`, `FR-025`).

## 4. C4 단말 해제 신호 임시 계약 (`FR-021`, 004에서 전송 수단 확정)

```json
{
  "type": "ALERT_RELEASED",
  "alertId": 1,
  "releasedAt": "2026-12-21T15:10:00+09:00"
}
```

- **단말 처리 진입점**: `searchStore.handleAlertReleased(alertId)`
  1. `releasedAlertIds` 집합에 `Number(alertId)` 등록(Session 내 늦은 응답/뒤로 가기 재노출 차단)
  2. `activeSession?.alertId === Number(alertId)`뿐 아니라 **종료 실패 재시도 상태(`pendingFinish?.alertId === Number(alertId)`)까지 포함해** 해당 경보의 수색·재시도 상태를 모두 중단·초기화한다:
     - `useGeolocationWatch().stop()` 및 `useWakeLock().release()` 즉시 호출
     - `sessionStorage`·메모리의 미전송 위치 큐(`ondongne.pendingTracks.{sessionId}`) 및 `ondongne.pendingFinish` 즉시 삭제, 진행 중 API `AbortController.abort()`, `"다시 저장"` 버튼 비활성화
     - `activeSession = null`, `pendingFinish = null`, 전역 `"수색 중"` 토스트 즉시 제거
     - 현재 `searching` 화면(또는 종료 재시도 UI)이면 `"해당 경보가 종료되었습니다"` 안내를 띄우고 확인/이동 시 `/` 또는 `/status`로 이동 (`router.replace`)
- **재접속 시 잔여 버퍼 정리**: 앱 부팅 시 `GET /api/searches/active`가 `204 No Content`를 반환하면 오래된 `ondongne.pendingTracks.*` 키를 즉시 삭제한다(`ondongne.pendingFinish`가 있을 경우 `GET /api/alerts/{alertId}`로 활성 여부를 확인해 `404`면 함께 지운다).
- **임시 수신 훅 (`004` 실시간 연결 전 재현용)**: 앱 루트에서 `window.addEventListener('ondongne:alert-released', (e) => searchStore.handleAlertReleased(e.detail?.alertId))`를 구독한다. `004`가 WebSocket/폴링을 붙이면 수신 핸들러에서 동일한 `searchStore.handleAlertReleased(payload.alertId)`를 호출한다.

## 5. 화면 간 조립 슬롯 (기능 분담 7장 충돌 방지)

| 호스트 화면 (소유) | 제공 / 예정 컴포넌트 | 연결 방식 |
| --- | --- | --- |
| `AlertDetailView.vue` (`001` · A) | `SearchJoinAction.vue` (`002` · B) | A가 둔 하단 액션 영역(`data-slot="search-report-112"`)에 B의 `SearchJoinAction` 컴포넌트를 끼워 넣는다. (004에서 제보·112 버튼을 같은 영역에 추가) |
| `KakaoMap.vue` (`001` · A) | `SearchPathLayer.vue` (`002` · B), 밀집도 레이어 (`004` · B 예정) | `KakaoMap.vue`에 `@ready` 이벤트(`{ map, kakao }`)와 `.wrap` 내부 이름 있는 slot `<slot name="layers" />` 한 곳만 A와 조율해 열고, B의 다중 구간 폴리라인(`SearchPathLayer.vue`)·밀집도 레이어를 별도 컴포넌트로 `#layers`에 끼운다. 기본 slot은 지도를 못 불러올 때 `MapPlaceholder` 안 대체 화면으로만 쓴다(`ZoneMapView` 등). 레이어는 slot props가 아니라 `@ready`로 받은 `map`·`kakao`를 쓴다 |
| `StatusView.vue` (`002` · B) | 밀집도 오버레이 (`004` · B 예정) | `KakaoMap`의 `#layers` 안 `data-slot="density-layer"` 자리와 요약 카드 아래 `SearchJoinAction` 재사용 |
| `SearchingView.vue` (`002` · B) | `SearchPathLayer.vue` (`002` · B) · 밀집도/제보/112 (`004` · B 예정) | `KakaoMap`의 `#layers` 안 `SearchPathLayer`·`data-slot="density-layer"`, 기본 slot에는 지도 실패 시 SVG 경로 대체 화면, 하단 `data-slot="report-112-actions"` 자리 예약 |

## 6. 브랜드 컬러 토큰 (`src/styles/tokens.css`) · PWA 설정 (`FR-026`)

[02_design/brand-mascot.md](../../../02_design/brand-mascot.md)의 확정 팔레트(딥 네이비 `#1E3A8A` + 웜 앰버 `#FFB703` + 쿨 화이트 `#F6F8FB`)를 반영하되 `light-dark(...)` 문법과 **기존 CSS 변수 이름을 유지**해 `001` 컴포넌트와의 호환성과 라이트·다크 대비를 함께 지킨다(`tokens.css`는 기능 분담 7장상 공동 파일이므로 MR에서 A와 최종 확인).

| 변수명 | `light-dark(라이트, 다크)` | 용도 |
| --- | --- | --- |
| `--brand` | `light-dark(#1E3A8A, #60A5FA)` | 브랜드 메인(딥 네이비 / 다크 고대비 블루), 활성 탭·텍스트 강조 |
| `--brand-dark` | `light-dark(#172554, #3B82F6)` | 네이비 호버/눌림 |
| `--on` | `light-dark(#1E3A8A, #1D4ED8)` | 주요 CTA 배경(`AppButton variant="on"`, `#FFFFFF` 글자 대비 AA 이상 유지) |
| `--on-ink` | `light-dark(#1E3A8A, #93C5FD)` | 연한 배지(`--onbg`) 위 텍스트 |
| `--onbg` | `light-dark(#DBEAFE, #172554)` | 브랜드 보조 배지 연한 배경 |
| `--accent` | `#FFB703` | ON 불빛, 수색 중·주의 배지 |
| `--accent-soft` | `light-dark(#FFF3B0, #3A2E0B)` | 웜 앰버 연한 배경 |
| `--alert-red` | `light-dark(#D92D20, #F87171)` | 실종경보 긴급 배너·경보 발령 강조 (`HomeView` `.banner` 등) |
| `--alert-red-bg` | `light-dark(#FEF3F2, #3B1618)` | 실종경보 긴급 배너 배경 |
| `--bg` | `light-dark(#F6F8FB, #0F1420)` | 앱 기본 배경(쿨 화이트 / 딥 다크) |
| `--card` | `light-dark(#FFFFFF, #182032)` | 카드·시트 배경 |
| `--ink` | `light-dark(#111827, #EEF2FA)` | 기본 본문 텍스트 |
| `--mute` | `light-dark(#64748B, #94A3B8)` | 보조 텍스트 |
| `--line` | `light-dark(#E2E8F0, #26324A)` | 구분선 |
| `--danger` | `light-dark(#D92D20, #F04438)` | 112 신고, 오류 경고 |
| `--me` | `light-dark(#2F6FED, #60A5FA)` | 내 실시간 이동 경로·현재 위치 |
| `--unknown` | `light-dark(#9CA3AF, #6B7280)` | 3D·착의 미상 회색 |
| `--kakao` | `#FEE500` | 카카오 로그인 버튼 (다크 모드 미반전, 글자 `#191919` 고정) |
| `--ok` / `--okbg` | `light-dark(#0F766E, #2DD4BF)` / `light-dark(#CCFBF1, #134E4A)` | 상태·정상 배지(`AppTag.vue` 호환 유지) |
| `--go` / `--gobg` | `light-dark(#D97706, #FBBF24)` / `light-dark(#FEF3C7, #3A2F12)` | 기존 보조 상태 토큰 호환 유지 |
| `--radius` / `--radius-lg` / `--tap` / `--font` | `14px` / `16px` / `44px` / `Pretendard, system-ui, sans-serif` | `main.css`·공통 컴포넌트 호환 유지 |
| `--bottom-nav-height` | `56px` | 하단 3탭 바 고정 높이 (`safe-area-inset-bottom` 별도 합산) |
| `--z-appbar` / `--z-tabbar` / `--z-search-bar` / `--z-toast` / `--z-sheet` | `10` / `20` / `30` / `40` / `50` | 앱바 < 하단 3탭 < 수색 중 바 < 오류 토스트 < 모달 바텀시트 |

- `AppTag.vue`의 `.on` 배지는 다크 모드 `--onbg`(`#172554`) 위 가독성을 위해 글자색에 `--on-ink` 적용 여부를 MR에서 A와 맞춘다.

- **PWA 아이콘 (`frontend/public/`) · `index.html` · `vite.config.js`**: `../artifact/assets/pwa-icon.png`에서 `pwa-192x192.png`, `pwa-512x512.png`, `pwa-maskable-512x512.png`, `apple-touch-icon.png`(`180x180`)를 생성하고, `index.html`의 `<meta name="theme-color">`를 `#1E3A8A`로 갱신하며 `apple-touch-icon` 링크를 추가한다. `vite.config.js`에는 `manifest.theme_color: '#1E3A8A'`, `background_color: '#F6F8FB'`, `registerType: 'prompt'`, `workbox.navigateFallbackDenylist: [/^\/api\//]`, `workbox.runtimeCaching: []`, `workbox.cleanupOutdatedCaches: true`, `workbox.maximumFileSizeToCacheInBytes: 4 * 1024 * 1024`(`three 0.187` 번들 빌드 초과 방지)를 적용한다(`Vite 8`에서 객체형 `manualChunks` 금지).
