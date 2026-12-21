# 프론트 공통·단말 해제 신호 계약 (C5, C4 임시)

**소유**: 002 · B · **쓰는 쪽**: `001` 화면(`HomeView`, `AlertDetailView`, `MockAlertView`), `002` 화면, 추후 `003`·`004`·`005`

이 문서는 기능 분담 4장의 C5(프론트 공통)와 C4(단말 해제 신호 임시 모양), 기능 분담 7장의 충돌 규칙(라우터·레이아웃·컴포넌트 슬롯·브랜드 토큰)을 확정한다.

## 1. `src/api/client.js` 공통 호출 규약

`001`이 이미 사용하는 호출 모양 `request(method, path, options)`를 **그대로 유지**한다([001 research 7절](../../001-alert-appearance/research.md#7-b-소유-항목의-임시-가정)).

```js
request(method, path, { params, body, headers, signal, timeoutMs = 10000, mock, mockError } = {})
```

| 동작 | 규약 |
| --- | --- |
| 쿼리 문자열 | `params`에서 값이 `undefined`, `null`, `''`인 키는 제외하고 `URLSearchParams` 생성 |
| 본문 직렬화 | `body instanceof FormData`이면 `Content-Type` 헤더를 붙이지 않아 브라우저가 multipart boundary를 자동 설정. 일반 객체면 `Content-Type: application/json` + `JSON.stringify(body)` (`001` `admin.js` 업로드 통합 가능) |
| 인증 헤더 | `localStorage.getItem('accessToken')`이 있으면 `Authorization: Bearer {token}` 자동 첨부 |
| 오류 객체 `ApiError` | 모든 실패는 `new ApiError({ status, code, message, fieldErrors })` throw. 백엔드 `ErrorResponse` JSON 파싱 실패 시에도 한국어 기본 메시지 제공 (`status: 0, code: 'NETWORK_ERROR'` / `'TIMEOUT'` / `'ABORTED'`) |
| `401 UNAUTHORIZED` | `setUnauthorizedHandler(fn)` 등록 콜백 호출 → `userStore.clearAuth()` + `searchStore.abortActiveForAuthLoss()`(수집·Wake Lock 중단) + 필요 시 로그인 시트 표시. (`KAKAO_AUTH_FAILED`는 로그인 시트·콜백 실패 안내로 처리). 또한 `HomeView.vue` 등 공개 화면이 비로그인 상태에서 `getMe()`를 무조건 호출해 `401`을 띄우지 않도록 `userStore`는 토큰이 있을 때만 `/api/users/me`를 호출하며, `HomeView.vue` 조건부 가드는 `002-base` MR에서 A와 맞춘다 |
| `mock` / `mockError` | `VITE_USE_MOCK !== 'false'`일 때만 동작 (`mockError`가 있으면 `ApiError`로 reject). `auth.js`·`searches.js`·`users.js`는 기본 목 응답도 함께 두어 `.env.local` 미설정 실행에서도 깨지지 않게 한다 |

## 2. 라우터 구조 · 권한 가드 · 1회 복귀 (`src/router/index.js`)

기능 분담 7장에 따라 A는 `/alerts/**`와 `/admin/**` 라우트 정의만 유지하고, 가드·공통 레이아웃 라우트는 B가 관리한다.

| 경로 | 이름 | 레이아웃 | `meta` | 접근 |
| --- | --- | --- | --- | --- |
| `/` | `home` | `MobileLayout` | `tab: true` | 공개 |
| `/alerts/:id` | `alert-detail` | `MobileLayout` | `tab: false` | 공개 (001 A 소유) |
| `/status` | `status` | `MobileLayout` | `tab: true` | 공개 (002 신설) |
| `/alerts/:id/searching` | `searching` | `MobileLayout` | `tab: false, requiresAuth: true, hideSearchToast: true` | 로그인 필수 |
| `/my` | `my` | `MobileLayout` | `tab: true, requiresAuth: true` | 로그인 필수 |
| `/auth/kakao/callback` | `kakao-callback` | 단독 | `tab: false, hideSearchToast: true` | 공개(인가 코드 처리) |
| `/admin` | `admin` | `AdminLayout` | `requiresAuth: true, requiresAdmin: true, hideSearchToast: true` | `ADMIN`만 (003/005) |
| `/admin/alerts/new` | `admin-test-alert` | `AdminLayout` | `requiresAuth: true, requiresAdmin: true, hideSearchToast: true` | `001 US4`가 `/admin/mock`으로 옮길 때까지 `AdminLayout.vue` 호환용 임시 유지 |
| `/admin/mock` | `admin-mock` | `AdminLayout` | `requiresAuth: true, requiresAdmin: true, hideSearchToast: true` | `ADMIN`만 (001 S-09) |
| `/onboard`, `/alerts/:id/zones` | — | — | — | 폐기 (`/` 또는 `/status`로 리다이렉트) |

### 1회 복귀(`sessionStorage`)·종료 후 상태 전달 규약 (`FR-003`, `FR-007`)

- 저장 키: `sessionStorage` **`ondongne.pendingAction`** (JSON)
  ```json
  { "type": "START_SEARCH", "alertId": 1, "to": "/alerts/1", "createdAt": 1797830000000 }
  ```
  또는 `{ "type": "ROUTE", "to": "/my", "createdAt": ... }`
- **소비·만료 규칙**: `createdAt` 기준 **15분 TTL**을 넘기거나, 카카오 콜백(`/auth/kakao/callback`에서 `?error=` 수신·`code` 누락·`POST /api/auth/kakao` 실패), 시험용 로그인 성공 직후, `LoginSheet` 닫기/취소 시 즉시 `sessionStorage.removeItem('ondongne.pendingAction')` 한다.
  - `ROUTE`: 대상 경로로 `router.replace(pending.to)` 이동.
  - `START_SEARCH`: `GET /api/alerts/{alertId}`로 경보 활성 재확인(`404`면 안내 후 미시작) → 위치 권한 확인(`FR-008`) → `POST /api/alerts/{alertId}/searches` 순서로 진행한다.
- 비로그인 상태에서 `meta.requiresAuth` 라우트에 직접 URL 진입 시 `ROUTE` 의도를 저장하고 `LoginSheet`를 연다. 로그인 완료되었으나 `meta.requiresAdmin`이고 `userStore.isAdmin == false`면 진입을 차단하고 권한 없음 안내 + 홈 이동을 표시한다(FR-005).
- 수동 로그아웃(`MyView.vue`) 시에도 `userStore.logout()`이 `searchStore.abortActiveForAuthLoss()`(위치 감시·Wake Lock·토스트·세션 정리)를 실행한 뒤 `/`로 이동한다(`FR-006`).
- `/alerts/:id/searching` 직접 진입 시 URL `:id`는 `alertId`이므로 `GET /api/searches/active`로 복구한다(`204`면 `DEMO` 폴백 없이 `/alerts/:id`로 이동, 다른 경보 세션이면 `"이미 다른 경보를 수색 중입니다"`와 기존 수색 이동 버튼 표시). 수색 진행·토스트의 경보 요약은 `GET /api/alerts/{alertId}`로 가져온다(`404`면 즉시 해제 처리).
- 수색 종료 직후 `SearchingView`는 `PATCH /finish` 요약(`distanceM`, `durationSeconds`, `alertId`)을 일회성 `searchStore.lastFinishedSummary`에 담아 `/status?alertId={id}`로 이동하고, `StatusView`가 방금 종료한 경보를 기본 선택하며 `/status`를 떠나면 요약을 지운다(`FR-007`, `FR-019`).

## 3. 하단 3탭 · 전역 `"수색 중"` 토스트 (`MobileLayout.vue`, `FR-007`)

- **하단 3탭**: `홈 (/)`, `수색 현황 (/status)`, `마이 (/my)` — 오직 `route.meta.tab === true`인 위 3개 화면에서만 표시한다.
- **전역 `ActiveSearchToast.vue`**:
  - 노출 조건: `searchStore.isSearching === true` AND `!route.meta.hideSearchToast` AND `!authStore.loginSheetOpen` (홈·수색 현황·마이·실종자 상세에서 표시, 수색 진행·로그인 시트·목격 제보·관리자 화면에서는 숨김).
  - 표시 내용: `"기록 중"` 상태 표시, 수색 대상 경보 요약(예: `경보 #{alertId}` 또는 경보 장소/가린 이름), 1초 단위 실시간 경과 시간(`MM:SS`), 누적 이동 거리(`m` / `km`), 누르면 `/alerts/{activeAlertId}/searching`으로 복귀.
  - 위치: `route.meta.tab === true`인 화면에서는 하단 3탭 바로 위(`bottom: calc(68px + env(safe-area-inset-bottom))`), `alert-detail` 같은 비탭 공개 화면에서는 **상단 헤더 바 바로 아래 고정 배너**로 두어 `360px` 폭에서도 하단 `SearchJoinAction` 버튼 영역과 절대 겹치지 않게 한다(`FR-007`, `FR-025`).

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
| `StatusView.vue` (`002` · B) | 밀집도 오버레이 (`004` · B 예정) | `KakaoMap` 위 `data-slot="density-layer"` 자리와 요약 카드 아래 `SearchJoinAction` 재사용 |
| `SearchingView.vue` (`002` · B) | 밀집도 오버레이 · 제보/112 (`004` · B 예정) | 지도 내 `data-slot="density-layer"`와 하단 `data-slot="report-112-actions"` 자리 예약(002 단독에서는 안내 자리만 두고 004에서 실제 이동·안내 연결) |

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
| `--kakao` | `#FEE500` | 카카오 로그인 버튼 |

- **PWA 아이콘 (`frontend/public/`)**: `../artifact/assets/pwa-icon.png`에서 `pwa-192x192.png`, `pwa-512x512.png`, `pwa-maskable-512x512.png`, `apple-touch-icon.png`(`180x180`)를 생성하고, `vite.config.js` `manifest`의 `theme_color: '#1E3A8A'`, `background_color: '#F6F8FB'`, `registerType: 'prompt'`, `workbox.navigateFallbackDenylist: [/^\/api\//]`, `workbox.runtimeCaching: []`를 적용한다.
