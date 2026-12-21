---

description: "002 시민 수색 참여와 이동 경로 기록 작업 목록"
---

# Tasks: 시민 수색 참여와 이동 경로 기록

**Input**: Design documents from `/specs/002-search-tracking/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: spec "확인 방법"이 요청한 서버 자동 테스트 **T-1, T-2, T-3, T-4, T-5**만 만든다. 화면 동작과 HTTPS 실기기 위치 추적은 [quickstart.md](./quickstart.md)의 재현 절차 `R1`~`R7`로 상대(A)가 확인한다.

**Organization**: 사용자 스토리별 Phase로 구성하며, 병합 순서는 `001 US4` 잠금을 해제하는 **`feature/002-base`(Phase 1~3)** → **`feature/002-us1-us2`(Phase 4~5)** → **`feature/002-us3-us4-us6`(Phase 6~9)** 순으로 진행한다.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: 동시에 해도 된다(다른 파일, 끝나지 않은 작업에 의존하지 않음)
- **[Story]**: 해당 사용자 스토리(`US1`~`US6`) — Phase 3~8에만 붙인다
- 설명에 정확한 파일 경로(`../backend/...`, `../frontend/...`)와 `data-model.md` 제약 필드 인용을 적는다

## Path Conventions

- 코드는 `artifact`가 아닌 같은 부모 폴더의 두 저장소(`../backend/`, `../frontend/`)에 둔다([plan.md](./plan.md) Structure Decision). `artifact` 안에 `frontend/`·`backend/` 폴더를 만들지 않는다.
- 서버 Java 루트: `../backend/src/main/java/com/ondongne/`
- 화면 루트: `../frontend/src/`
- 공통 충돌 조율([기능 분담 7장](../../01_plan/feature-split.md#7-충돌-지점과-규칙)): `ErrorCode.java`, `application*.yml`, `.env.example`, `tokens.css`, `HomeView.vue` 조건부 가드, `router` `admin-test-alert` 임시 별칭은 최소 변경만 적용하고 MR 설명에 적어 A와 확인한다.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: `001-base` (`../backend`, `../frontend` `master`) 기반 위에서 `002` 인증·PWA·브랜드 설정을 준비한다(백엔드 프로젝트 새로 생성 안 함, [research.md 1-1절](./research.md#1-1-c1-계승과-기술-스택)).

- [X] T001 `../backend/build.gradle`에 `001-base`의 `4.2.1` BOM 기준으로 `spring-boot-starter-security`, `spring-security-oauth2-jose` 및 보안 테스트 스타터(`spring-boot-starter-security-test` 또는 `spring-security-test`)를 추가하고 `./gradlew dependencies`로 해결을 확인한다 ([research.md 2-2절](./research.md#2-2-spring-security와-stateless-jwt-스택))
- [X] T002 [P] `../backend/src/main/resources/application.yml`, `../backend/src/main/resources/application-local.yml`, `../backend/src/test/resources/application-test.yml`, `../backend/.env.example`에 `ondongne.auth.*` (`jwt-secret`, `access-token-ttl-seconds`, `demo-enabled`, `kakao.*`) 설정을 추가한다. `prod` 기본은 `demo-enabled=false`이며 `.env` 키 이름은 주석 상태로 둔다 ([research.md 1-3, 2-4절](./research.md#1-3-공통-설정오류-코드-조율-common-applicationyml))
- [X] T003 [P] `../backend/src/main/java/com/ondongne/common/error/ErrorCode.java`에 `KAKAO_AUTH_FAILED(401)`, `DEMO_LOGIN_DISABLED(403)`, `SESSION_NOT_FOUND(404)`, `ALREADY_SEARCHING(409)`, `SESSION_ENDED(409)`, `ALERT_RELEASED(409)`를 최소 줄 단위로 추가한다 ([contracts/auth.md](./contracts/auth.md), [contracts/searches.md](./contracts/searches.md))
- [X] T004 [P] `../artifact/assets/pwa-icon.png` 원본을 리사이즈해 `../frontend/public/pwa-192x192.png`, `../frontend/public/pwa-512x512.png`, `../frontend/public/pwa-maskable-512x512.png`, `../frontend/public/apple-touch-icon.png`를 배치하고, `../frontend/index.html`의 `theme-color`를 `#1E3A8A`로 갱신(`apple-touch-icon` 링크 추가, `viewport-fit=cover` 유지)하며, `../frontend/vite.config.js`에 `registerType: 'prompt'`, `workbox.navigateFallbackDenylist: [/^\/api\//]`, `runtimeCaching: []`, `cleanupOutdatedCaches: true`, `maximumFileSizeToCacheInBytes: 4 * 1024 * 1024`, 브랜드 `theme_color`/`background_color` 및 `icons`를 반영한다(Vite 8 객체형 `manualChunks` 금지) ([contracts/frontend-common.md 6절](./contracts/frontend-common.md#6-브랜드-컬러-토큰-srcstylestokenscss--pwa-설정-fr-026), FR-026)
- [X] T005 [P] `../frontend/src/styles/tokens.css`에 [brand-mascot.md](../../02_design/brand-mascot.md) 팔레트를 `light-dark(...)` 문법으로 반영한다(기존 `--bg`, `--card`, `--ink`, `--mute`, `--line`, `--on`, `--onbg`, `--danger`, `--me`, `--kakao`[다크 모드 미반전] 변수명 유지 + `--brand`, `--brand-dark`, `--on-ink`, `--accent`, `--accent-soft`, `--alert-red`, `--alert-red-bg`, `--unknown`, `--bottom-nav-height`, `--z-appbar`~`--z-sheet` 추가) ([contracts/frontend-common.md 6절](./contracts/frontend-common.md#6-브랜드-컬러-토큰-srcstylestokenscss--pwa-설정-fr-026), FR-026)

---

## Phase 2: Foundational (C2 인증·보안 코어 & C5 화면 공통)

**Purpose**: 모든 사용자 스토리(`US1`~`US6`)와 `001 US4`가 의존하는 인증·권한·프론트 공통 계층을 구축한다.

**⚠️ CRITICAL**: Phase 1~3을 `feature/002-base` MR로 먼저 병합해야 `US1`~`US6` 및 A의 `001 US4`가 진행된다.

### 백엔드 C2 인증 코어

- [X] T006 `../backend/src/main/resources/db/migration/auth/V202612211500__create_users_table.sql`을 만든다. [data-model.md](./data-model.md)의 `users.user_id`, `users.provider`, `users.provider_user_id`, `users.nickname`, `users.role`, `users.created_at` 열 정의와 `uk_users_provider_id`, `ck_users_provider`, `ck_users_role` 제약을 따른다
- [X] T007 [P] `../backend/src/main/java/com/ondongne/auth/domain/`에 `AuthProvider.java`([data-model.md](./data-model.md) `users.provider`), `UserRole.java`([data-model.md](./data-model.md) `users.role`) 열거형을 만든다
- [X] T008 `../backend/src/main/java/com/ondongne/auth/domain/User.java` 엔티티와 `../backend/src/main/java/com/ondongne/auth/infra/UserRepository.java`를 만든다. 엔티티 필드는 [data-model.md](./data-model.md)의 `users.user_id`, `users.provider`, `users.provider_user_id`, `users.nickname`, `users.role`, `users.created_at`과 일치시킨다 (T006, T007 다음)
- [X] T009 [P] `../backend/src/main/java/com/ondongne/auth/api/AuthUser.java`(principal record `long userId, UserRole role`), `../backend/src/main/java/com/ondongne/auth/application/JwtTokenService.java`(Nimbus `HS256` 서명·검증, `sub`=십진수 `userId` 문자열, `role` 클레임, 기본 24시간 TTL), `../backend/src/main/java/com/ondongne/auth/infra/JwtAuthenticationFilter.java`를 만든다 ([contracts/auth.md](./contracts/auth.md), [research.md 2-2절](./research.md#2-2-spring-security와-stateless-jwt-스택))
- [X] T010 [P] `../backend/src/main/java/com/ondongne/auth/infra/JsonSecurityHandlers.java`에 Jackson 3 `tools.jackson.databind.json.JsonMapper` 기반 `AuthenticationEntryPoint`(`401 UNAUTHORIZED`)와 `AccessDeniedHandler`(`403 FORBIDDEN`)를 만든다 ([research.md 2-2절](./research.md#2-2-spring-security와-stateless-jwt-스택))
- [X] T011 `../backend/src/main/java/com/ondongne/auth/infra/SecurityConfig.java`를 만든다. `http.cors(Customizer.withDefaults())`를 활성화하고, Stateless 세션, [contracts/auth.md](./contracts/auth.md) 경로 권한 표(`/api/auth/**`·공개 경보·공개 현황 GET `permitAll`, `/api/admin/**` `hasRole("ADMIN")`, 나머지 `/api/**` `authenticated`), T009·T010을 연결한다 (T009, T010 다음)
- [X] T012 [P] `../backend/src/main/java/com/ondongne/auth/infra/KakaoOAuthClient.java` 인터페이스, `RestKakaoOAuthClient.java`(Spring `RestClient` 연결 3초·읽기 5초 타임아웃, 실패 시 토큰·코드·닉네임 로그 금지 + `401 KAKAO_AUTH_FAILED` 변환), 테스트용 `../backend/src/test/java/com/ondongne/auth/support/FakeKakaoOAuthClient.java`를 만든다 ([research.md 2-3절](./research.md#2-3-카카오-oauth2-인가-코드-교환-fr-002-fr-003), FR-025)
- [X] T013 `../backend/src/main/java/com/ondongne/auth/application/AuthService.java`, `../backend/src/main/java/com/ondongne/auth/api/AuthController.java`(`GET /api/auth/config`, `POST /api/auth/kakao`), `../backend/src/main/java/com/ondongne/auth/api/UserController.java`(`GET /api/users/me`), DTO들을 만든다. `kakao_id`·표시 닉네임만 upsert하고 실명·전화·이메일은 저장하지 않는다 (T008, T011, T012 다음)

### 프론트 C5 공통

- [X] T014 `../frontend/src/api/client.js`를 확장한다. 기존 `request(method, path, { params, body, headers, signal, timeoutMs, suppressToast, silentAuth, mock, mockError })` 시그니처를 유지하고 `ApiError`, `body instanceof FormData` 자동 처리, `null`/`undefined`/빈 문자열 쿼리 제거, `10s` 기본 타임아웃, `suppressToast` 기반 `GlobalToast` 알림 훅, `setUnauthorizedHandler` (`401` 수신 시 인증 정리 + 수색 중단 훅)를 구현한다 ([contracts/frontend-common.md 1절](./contracts/frontend-common.md#1-srcapiclientjs-공통-호출-규약), FR-006)
- [X] T015 [P] `../frontend/src/api/auth.js`(`getAuthConfig`, `loginKakao`, `loginDemo` + 안전 목)와 `../frontend/src/api/users.js`(`getMe`, `getMySearches` 정리 + 안전 목)를 작성한다 ([contracts/auth.md](./contracts/auth.md), [contracts/frontend-common.md 1절](./contracts/frontend-common.md#1-srcapiclientjs-공통-호출-규약))
- [X] T016 [P] `../frontend/src/utils/pendingAction.js`(`sessionStorage` 키 `ondongne.pendingAction` 저장·읽고 즉시 삭제·15분 TTL 만료), `../frontend/src/stores/toast.js`(일시 오류·안내 토스트 및 `reset()`), `../frontend/src/stores/user.js`(로그인 사용자·`authConfig`·`loginSheetOpen` 제어, `radiusKm = 2` 기본값 보존, 토큰이 있을 때만 `restoreAuth()`로 `/api/users/me` 호출, `logout()`·`clearAuthFor401()` 시 수색 중단 콜백 + Setup Store `reset()`)를 만든다 ([contracts/frontend-common.md 2절](./contracts/frontend-common.md#2-라우터-도메인-분리--권한-가드--1회-복귀-srcrouterindexjs-srcrouterroutesjs), FR-003, FR-006)
- [X] T017 `../frontend/src/views/HomeView.vue` 마운트 시 토큰 없는 비로그인 방문자가 `getMe()`를 호출해 `401`로 막히지 않도록 조건부 가드(`if (localStorage.getItem('accessToken') && !user.me)`)를 적용한다(MR 설명에 A 확인 사항으로 명시, T014, T016 다음) ([contracts/frontend-common.md 1절](./contracts/frontend-common.md#1-srcapiclientjs-공통-호출-규약), FR-001)
- [X] T018 `../frontend/src/components/common/ModalSheet.vue`(공용 바텀시트 틀 `z-index: var(--z-sheet)` + `safe-area-inset-bottom`), `../frontend/src/components/common/LoginSheet.vue`(세 가지 프라이버시 약속 + `#FEE500` 고정 카카오 로그인 진입, 닫기·취소 시 `pendingAction` 즉시 제거)와 `../frontend/src/views/KakaoCallbackView.vue`(인가 코드 교환, `?error=`·`code` 누락·실패 시 `pendingAction` 제거 및 안내, 성공 시 `ROUTE` / `START_SEARCH` 1회 복귀)를 만든다 (T015, T016 다음) ([contracts/frontend-common.md 2절](./contracts/frontend-common.md#2-라우터-도메인-분리--권한-가드--1회-복귀-srcrouterindexjs-srcrouterroutesjs), FR-002, FR-003)
- [X] T019 `../frontend/src/router/routes/{alert.js,admin.js,public.js,search.js}` 도메인별 라우트 파일과 `../frontend/src/router/index.js`를 구성한다. 하단 3탭(`home /`, `status /status`, `my /my`에만 `meta.tab: true`), `/alerts/:id/searching`, `/alerts/:id/report`, `/auth/kakao/callback`, `/forbidden`, `/admin`·`/admin/mock` 및 `AdminLayout.vue` 호환용 임시 별칭 `/admin/alerts/new`(`name: 'admin-test-alert'`)를 두고 `/onboard`·`/alerts/:id/zones`는 리다이렉트한다. Vue Router 5 반환값 기반 `beforeEach`(`next` 미사용, 가드 내부 스토어 호출)와 `pendingAction` 저장을 연결한다 (T016, T018 다음) ([contracts/frontend-common.md 2절](./contracts/frontend-common.md#2-라우터-도메인-분리--권한-가드--1회-복귀-srcrouterindexjs-srcrouterroutesjs), FR-001, FR-005, FR-007)
- [X] T020 [P] `../frontend/src/components/common/ActiveSearchToast.vue` 틀(`role="status" aria-live="polite"`, 터치 44px 이상·비탭 화면 상단 헤더 아래 안전 배치), `../frontend/src/components/common/GlobalToast.vue`, `../frontend/src/layouts/MobileLayout.vue` 하단 3탭(`홈 · 수색 현황 · 마이`) 및 `../frontend/src/App.vue` 루트 `<Teleport to="body">` 마운트(`LoginSheet`, `GlobalToast`, `ActiveSearchToast` 및 `configureClientHooks` 1회 등록)를 구현한다 ([contracts/frontend-common.md 3절](./contracts/frontend-common.md#3-하단-3탭--teleport-tobody-루트-오버레이-appvue-mobilelayoutvue-fr-007), FR-007, FR-025)

**Checkpoint**: `GET /api/auth/config`, 카카오 로그인, `/api/users/me`, `client.js` `FormData`·오류 정규화, 3탭 레이아웃·라우터 가드가 준비된다.

---

## Phase 3: User Story 5 - 시험용 로그인과 관리자 권한 검사가 동작한다 (Priority: P1) 🎯 `feature/002-base` 완성

**Goal**: 설정 스위치로 제어되는 시민·관리자 시험용 로그인과 `/api/admin/**` 관리자 역할 검사를 완성해 **즉시 병합하고 A의 `001 US4`를 연다**.

**Independent Test**: [quickstart.md](./quickstart.md) R1 (`ONDONGNE_AUTH_DEMO_ENABLED=true/false` 전환)과 서버 자동 테스트 T-5 통과.

### 테스트 (T-5)

- [X] T021 [US5] T-5 자동 테스트를 `../backend/src/test/java/com/ondongne/auth/api/AuthAndAdminSecurityTest.java`(`PostgresTestBase` 상속, MockMvc + `spring-security-test`)에 작성한다. `demo-enabled=true`일 때 시민1/시민2/관리자 발급 및 `/api/admin/**` 관리자 허용·시민 `403 FORBIDDEN`·비로그인 `401 UNAUTHORIZED`를 검증하고, `demo-enabled=false` 설정 프로필에서는 `POST /api/auth/demo`가 `403 DEMO_LOGIN_DISABLED`로 거부됨을 검증한다 (FR-004, FR-005, T-5)

### 구현

- [X] T022 [P] [US5] `../backend/src/main/java/com/ondongne/auth/api/dto/DemoLoginRequest.java`(`role` `USER|ADMIN`, `slot` `1|2`)와 `AuthService.loginDemo`·`AuthController` `POST /api/auth/demo`를 구현한다. `ondongne.auth.demo-enabled=false`면 즉시 `DEMO_LOGIN_DISABLED`를 던지고 `true`일 때만 `users.provider = 'DEMO'` 계정을 upsert한다 (T013, T021 다음) ([contracts/auth.md](./contracts/auth.md), FR-004)
- [X] T023 [US5] `../frontend/src/components/common/LoginSheet.vue` 하단에 `demoLoginEnabled === true`일 때만 노출되는 작은 보조 진입(`"시연·시험용 로그인: 시민 / 관리자"`)과 `1회 복귀(ROUTE / START_SEARCH)` 연동을 추가하고, `../frontend/src/views/ForbiddenView.vue`(`/forbidden`)에서 일반 시민의 `/admin/**` 접근을 `"관리자 권한이 필요합니다"` 안내와 홈 이동 버튼으로 차단한다 (T018, T019, T022 다음) ([contracts/frontend-common.md 2절](./contracts/frontend-common.md#2-라우터-도메인-분리--권한-가드--1회-복귀-srcrouterindexjs-srcrouterroutesjs), FR-004, FR-005)

**Checkpoint (`feature/002-base` 병합 기준)**: `./gradlew test`에서 T-5 통과, `npm run build` 통과, quickstart R1 재현 통과. 여기까지 `feature/002-base` MR로 먼저 병합하고 A에게 알린다(`001 US4` 진행 가능).

---

## Phase 4: User Story 1 - 시민이 로그인과 위치 허용을 거쳐 바로 수색을 시작한다 (Priority: P1) 🎯 시민 수색 MVP

**Goal**: 비로그인 시민이 상세·수색 현황에서 수색 참여 시 로그인 시트와 1회 자동 복귀를 거쳐 위치 권한을 확인한 뒤 구역 선택 없이 바로 수색을 시작한다.

**Independent Test**: quickstart R2 — 로그인 취소·경보 해제·위치 거부 시 미시작, 위치 허용 시 구역 선택 없이 `/alerts/{id}/searching` 진입(SC-001).

### 백엔드

- [X] T024 [US1] `../backend/src/main/resources/db/migration/search/V202612211510__create_search_tables.sql`을 만든다. [data-model.md](./data-model.md)의 `search_sessions.session_id`, `search_sessions.alert_id`, `search_sessions.user_id`, `search_sessions.status`, `search_sessions.started_at`, `search_sessions.ended_at`, `search_sessions.purged_at`, `search_sessions.distance_m`, `search_sessions.valid_point_count` 및 `track_points.point_id`, `track_points.session_id`, `track_points.client_seq`, `track_points.lat`, `track_points.lng`, `track_points.accuracy_m`, `track_points.recorded_at`, `track_points.filter_status`, `track_points.segment_no`, `track_points.created_at` 열 정의와 `ck_*`, `uq_search_sessions_active_user`, `uk_track_points_session_seq`, 인덱스들을 모두 생성한다 (T006 다음)
- [X] T025 [P] [US1] `../backend/src/main/java/com/ondongne/search/domain/`에 `SearchSessionStatus.java`([data-model.md](./data-model.md) `search_sessions.status`), `TrackFilterStatus.java`([data-model.md](./data-model.md) `track_points.filter_status`), `SearchSession.java`, `TrackPoint.java` 엔티티와 `../backend/src/main/java/com/ondongne/search/infra/SearchSessionRepository.java`, `TrackPointRepository.java`를 만든다 (T024 다음)
- [X] T026 [US1] `../backend/src/main/java/com/ondongne/search/application/SearchSessionService.java`의 `startOrResume(userId, alertId)`와 `../backend/src/main/java/com/ondongne/search/api/SearchController.java`의 `POST /api/alerts/{alertId}/searches`를 구현한다. `FOR UPDATE` 전 `AlertQueryService.isActive(alertId)` 확인 → 비활성 시 `404 ALERT_NOT_FOUND`, 타 활성 경보 세션 보유 시 `409 ALREADY_SEARCHING`, 동일 경보 세션 복구 시 `200 OK`, 신규 시 `201 Created` (`uq_search_sessions_active_user` 동시 경합 처리 포함)를 반환한다 (T025 다음) ([contracts/searches.md](./contracts/searches.md), FR-010, FR-011, FR-012)

### 화면

- [X] T027 [P] [US1] `../frontend/src/composables/useGeolocation.js`를 개선하고 거부·비보안(비-HTTPS)·미지원 안내 시트(`ModalSheet.vue` 재사용)를 연결해 실패 원인과 브라우저/기기 설정 허용 방법을 보여 주는 `requestPermissionAndLocate()` 및 `watchPosition` 헬퍼를 구현한다 (T018 다음, FR-008, FR-009, Edge Case)
- [X] T028 [P] [US1] `../frontend/src/api/searches.js`에 `startOrResumeSearch(alertId)`, `getActiveSearch()`, `getSearchSession(sessionId)`, `sendTracks(sessionId, points)`, `finishSearch(sessionId, points)`와 목 데이터를 작성한다 ([contracts/searches.md](./contracts/searches.md))
- [X] T029 [US1] `../frontend/src/components/search/SearchJoinAction.vue`를 만들고 `../frontend/src/views/AlertDetailView.vue`의 `[data-slot="search-report-112"]`에 연결한다(비로그인이면 `pendingAction` `START_SEARCH` 저장 후 `LoginSheet`, 로그인·복귀 시 `GET /api/alerts/{id}` 활성 확인 → `useGeolocation` 권한 확인 → `POST /api/alerts/{id}/searches` → `/alerts/{id}/searching` 즉시 이동). 로그인 취소·해제·권한 거부 시 수색을 시작하지 않는다 (T018, T026, T027, T028 다음) ([contracts/frontend-common.md 5절](./contracts/frontend-common.md#5-화면-간-조립-슬롯-기능-분담-7장-충돌-방지), FR-002, FR-003, FR-008~010, SC-001)

**Checkpoint**: quickstart R2가 통과한다.

---

## Phase 5: User Story 2 - 수색하는 동안만 이동 경로·거리·경과 시간이 정확히 기록된다 (Priority: P1)

**Goal**: 수색 중 실시간 이동 경로·거리·시간을 기록하고, 중복·역순·`50m` 초과·`60초` 단절 구간·`15m/s` 초과 튐을 일관되게 처리하며, 새로 고침 복구·1인 1수색·Wake Lock·공개 수색 현황·전역 토스트가 동작한다.

**Independent Test**: 서버 자동 테스트 T-1(비로그인·타인 차단), T-2(1인 1수색), T-3(경로 정합성·단절 분리) 통과 + quickstart R3 통과.

### 테스트 (T-1, T-2, T-3)

- [X] T030 [P] [US2] T-1 자동 테스트를 `../backend/src/test/java/com/ondongne/search/api/SearchOwnershipAndAuthTest.java`(MockMvc)에 작성한다. 비로그인 및 로그인한 타인의 `GET /api/searches/active`, `GET /api/searches/{sessionId}`, `POST /api/searches/{sessionId}/tracks`, `PATCH /api/searches/{sessionId}/finish`, `GET /api/users/me/searches` 접근이 각각 `401 UNAUTHORIZED`, `403 FORBIDDEN`으로 거부됨을 검증한다 (FR-001, FR-011, T-1) - 12-21 독립 검토: 비로그인 401 전부와 조회, 위치 전송의 타인 403은 완료. `PATCH /finish` 타인 403과 `GET /api/users/me/searches`는 엔드포인트가 생기는 T040, US6에서 채운다 (백엔드 A2 병행 확인)
- [X] T031 [P] [US2] T-2 자동 테스트를 `../backend/src/test/java/com/ondongne/search/api/SingleActiveSearchConstraintTest.java`(MockMvc + DB 동시/연속 요청)에 작성한다. 같은 경보 재요청 시 `200 resumed=true` 복구, 다른 경보 시작 시 `409 ALREADY_SEARCHING`으로 두 번째 `ACTIVE` 세션 미생성 검증을 넣는다 (FR-011, T-2)
- [X] T032 [P] [US2] T-3 자동 테스트를 `../backend/src/test/java/com/ondongne/search/domain/TrackEvaluatorTest.java`(단위)와 `../backend/src/test/java/com/ondongne/search/api/SearchTrackConsistencyTest.java`(MockMvc 통합)에 작성한다. 동일 `clientSeq` 묶음 재전송 중복 0건, 지연 역순 도착 결과 일치, `accuracyM > 50m` 제외 → `>= 60s` 공백 직선 미합산 새 구간 분리(재개 첫 점 튐 미잠김) → `< 60s` 내 `> 15m/s` 및 `Δt == 0` 좌표 점프 제외 사례를 모두 넣는다 (FR-015~018, T-3, SC-002)

### 백엔드

- [X] T033 [US2] `../backend/src/main/java/com/ondongne/search/domain/TrackEvaluator.java`를 구현한다. [data-model.md](./data-model.md)의 `track_points.recorded_at`·`track_points.client_seq` 오름차순 정렬 뒤 밀리초 정밀도(`Δt_ms`)로 ① `track_points.accuracy_m` `> 50.0` → `track_points.filter_status = REJECTED_ACCURACY` → ② `Δt_ms >= 60_000L` 새 `track_points.segment_no` 시작(직선 거리 미합산) → ③ `Δt_ms == 0` 좌표 점프(`d > 0`) 또는 `d / Δt > 15.0 m/s` → `REJECTED_SPEED` → ④ `ACCEPTED` 거리 합산으로 `search_sessions.distance_m`과 `search_sessions.valid_point_count`를 계산한다. T032 단위 테스트가 통과해야 한다 (T025, T032 다음) ([research.md 3-2절](./research.md#3-2-묶음-위치-전송과-도착-순서-무관-결정적-판정기-trackevaluator-fr-015fr-018-t-3), FR-016, FR-017)
- [X] T034 [US2] `../backend/src/main/java/com/ondongne/search/application/SearchSessionService.java`와 `../backend/src/main/java/com/ondongne/search/api/SearchController.java`(및 DTO)에 `GET /api/searches/active`, `GET /api/searches/{sessionId}`(`@Positive`), `POST /api/searches/{sessionId}/tracks`(본문 1~100개, 요청 내 중복 제거 + `ON CONFLICT (session_id, client_seq) DO NOTHING` + `JdbcTemplate`/`EntityManager.clear()` 일관성 + `FOR UPDATE` 전후 `isActive`·소유권·상태 검증 + `TrackEvaluator` 재평가 후 [data-model.md](./data-model.md) `search_sessions.distance_m`·`search_sessions.valid_point_count` 갱신 + `Cache-Control: no-store`)를 구현한다 (T026, T030, T031, T032, T033 다음) ([contracts/searches.md](./contracts/searches.md), FR-011~018)

### 화면

- [X] T035 [P] [US2] `../frontend/src/composables/useWakeLock.js`를 구현한다. 모듈 단일 `sentinel` 핸들·`navigator.wakeLock.request('screen')`·`document.visibilitychange` 재획득·`release()` 즉시 해제를 지원하며 미지원 환경에서도 안전하게 동작한다 (FR-006, FR-018, clarify Q3)
- [X] T036 [P] [US2] `../frontend/src/composables/useSearchTracker.js`와 `../frontend/src/stores/search.js`(명시적 `reset()`·`abortActiveForAuthLoss()` 포함)를 구현한다. 세션 `activeSession` 상태, `sessionStorage`(`ondongne.pendingTracks.{sessionId}`) 미전송 버퍼, `clientSeq` 단조 증가(`lastClientSeq + 1` 승계), 10초/5개 묶음 전송(`suppressToast: true`), 재접속 시 `GET /api/searches/active` 복구(및 `204` 수신 시 오래된 `pendingTracks.*` 소거), 타 경보 중복 안내 상태를 관리한다 (T027, T028, T035 다음) ([contracts/frontend-common.md](./contracts/frontend-common.md), FR-006, FR-011, FR-013, FR-015, FR-018)
- [X] T037 [US2] `../frontend/src/components/common/KakaoMap.vue`에 `@ready`·이름 있는 slot `<slot name="layers" />`을 A와 조율해 추가하고(기본 slot은 지도 실패 시 대체 화면 전용) `../frontend/src/components/search/SearchPathLayer.vue`(구간별 다중 `Polyline` 렌더링)를 만든 뒤 `../frontend/src/views/SearchingView.vue`를 개편한다. 진입 시 `:id`(`alertId`) 기준 `GET /api/searches/active`로 복구(`204` 시 `/alerts/:id` 복귀로 `DEMO` 폴백 제거, 타 경보 수색 시 `"이미 다른 경보를 수색 중입니다"` + 기존 수색 이동 버튼), `GET /api/alerts/{alertId}` 요약 조회, 경과 시간·누적 거리·오차 불량 안내, `SearchPathLayer`, `data-slot="density-layer"` 및 `data-slot="report-112-actions"` 예약 자리를 구현한다 (T034, T036 다음) ([contracts/frontend-common.md 2, 5절](./contracts/frontend-common.md), FR-011, FR-014, FR-018)
- [X] T038 [US2] `../frontend/src/views/StatusView.vue` 스텁을 완성한다(비로그인 공개 `/status`: 진행 중 경보 목록·다중 경보 전환·`KakaoMap` 위 `data-slot="density-layer"`·`SearchJoinAction` 진입·0건 시 빈 안내). 아울러 `../frontend/src/components/common/ActiveSearchToast.vue` 실시간 경과 시간·거리·경보 요약 연동을 완성한다 (T019, T020, T029, T036, T037 다음) ([contracts/frontend-common.md 3, 5절](./contracts/frontend-common.md), FR-007)

**Checkpoint**: T-1, T-2(1인 1수색), T-3 통과 및 quickstart R3 통과.

---

## Phase 6: User Story 3 - 수색을 종료하면 기록을 저장하고 위치 수집을 즉시 멈춘다 (Priority: P1)

**Goal**: 수색 종료 시 즉시 수집·Wake Lock·전역 토스트를 멈추고 최종 위치를 원자적으로 저장한 뒤 공개 `/status` 완료 요약 화면으로 이동하며, 오프라인 실패 시 수집 재개 없이 다시 저장할 수 있게 한다.

**Independent Test**: T-2의 종료 후 추가 전송 거부(`409 SESSION_ENDED`) 및 종료 재시도 멱등성 통과 + quickstart R4 통과.

### 백엔드

- [X] T039 [US3] `../backend/src/test/java/com/ondongne/search/api/SingleActiveSearchConstraintTest.java`(T031)에 `PATCH /api/searches/{sessionId}/finish` 이후 `POST /tracks`, `GET /searches/{id}`의 `409 SESSION_ENDED` 차단, 새 경보 재참여 허용, 이미 저장된 `clientSeq`만 포함한 `PATCH /finish` 재시도 `200 OK` 멱등성 검증을 추가한다 (FR-019, FR-020, T-2)
- [X] T040 [US3] `SearchSessionService.finishSession`과 `SearchController` `PATCH /api/searches/{sessionId}/finish`를 구현한다. pre-check → `FOR UPDATE` → 선택적 `points` 병합 및 `TrackEvaluator` 재평가 → `status='COMPLETED'`, `ended_at=now()` 원자 저장 → 원좌표 없는 완료 요약 응답, 그리고 기존 `clientSeq` 기반 재시도 멱등성을 구현한다 (T034, T039 다음) ([contracts/searches.md](./contracts/searches.md), FR-019, FR-020)

### 화면

- [X] T041 [US3] `../frontend/src/composables/useSearchTracker.js`, `../frontend/src/stores/search.js`, `../frontend/src/views/SearchingView.vue`, `../frontend/src/views/StatusView.vue`에 수색 종료 흐름을 구현한다. 종료 선택 즉시 위치 감시, Wake Lock, 토스트를 끄고, 성공 시 `lastFinishedSummary`를 담아 `/status?alertId={id}`로 이동해 완료 요약 배너(원경로 미그리기)를 띄우며, 통신 실패 시 `pendingFinish`를 보관해 수집 재개 없이 `"다시 저장"`을 제공한다(단 `409 ALERT_RELEASED` 시 재저장 없이 즉시 비운다) (T036, T037, T038, T040 다음) ([contracts/frontend-common.md 2절](./contracts/frontend-common.md#vue-router-5--pinia-4-규약--1회-복귀sessionstorage--종료-후-상태-전달-fr-003-fr-007), FR-019, FR-020, SC-003)

**Checkpoint**: T-2(종료 포함) 통과 및 quickstart R4 통과.

---

## Phase 7: User Story 4 - 경보가 해제되면 수집을 즉시 멈추고 화면과 미전송 기록을 비운다 (Priority: P1)

**Goal**: 경보 해제 신호·응답 수신 시 단말 수집·재시도·Wake Lock·미전송 큐·화면을 즉시 비우고 재접속·뒤로 가기·늦은 응답 복원을 막으며, `005`가 호출할 `SearchPurgeService.purgeByAlertId` 계약을 완성한다.

**Independent Test**: T-4 자동 테스트(해제 후 쓰기/복구 차단, `purgeByAlertId` 시 `track_points` 0건 & `PURGED` 전환 & 타 경보 수색 가능) 통과 + quickstart R5 통과.

### 테스트 (T-4)

- [X] T042 [US4] T-4 자동 테스트를 `../backend/src/test/java/com/ondongne/search/api/SearchReleaseAndPurgeTest.java`(MockMvc + DB 검증)에 작성한다. 해제된 경보에 대한 수색 시작(`404`), 복구(`409`), 위치 전송(`409`), 종료(`409`) 거부와, `SearchPurgeService.purgeByAlertId(alertId)` 실행 후 `track_points` 0건, 세션 `PURGED` 전이, 시민의 다른 활성 경보 새 수색 가능을 검증한다 (FR-012, FR-022, T-4)

### 백엔드

- [X] T043 [US4] `../backend/src/main/java/com/ondongne/search/application/SearchPurgeService.java`(`PurgeResult purgeByAlertId(long alertId)` — `session_id ASC` `FOR UPDATE` 잠금 → `track_points` 전량 삭제 → `ACTIVE`/`COMPLETED` 세션을 `PURGED`로 전환)를 구현하고, `SearchSessionService`의 `FOR UPDATE` 진입 전 `!AlertQueryService.isActive` 자가 정리(`REQUIRES_NEW`)와 연결한다 (T025, T034, T040, T042 다음) ([contracts/searches.md](./contracts/searches.md#searchpurgeservicepurgebyalertidlong-alertid-005-호출-대상), FR-022)

### 화면

- [X] T044 [US4] `../frontend/src/stores/search.js`, `../frontend/src/composables/useSearchTracker.js`, `../frontend/src/App.vue`에 C4 해제 대응을 구현한다. `searchStore.handleAlertReleased(alertId)`가 `releasedAlertIds` 등록 + `activeSession` 및 `pendingFinish`, `ondongne.pendingTracks.*`, 진행 중 API 요청 즉시 중단/소거를 수행하며, `window` `ondongne:alert-released` 이벤트 및 `409 ALERT_RELEASED`/`404 ALERT_NOT_FOUND` 응답과 연결된다 (T036, T041, T043 다음) ([contracts/frontend-common.md 4절](./contracts/frontend-common.md#4-c4-단말-해제-신호-임시-계약-fr-021-004에서-전송-수단-확정), FR-021, SC-003, SC-004)

**Checkpoint**: T-4 통과 및 quickstart R5 통과.

---

## Phase 8: User Story 6 - 마이 화면에서 누적 수색 기록과 동선 파기 상태를 본다 (Priority: P2)

**Goal**: 마이 화면에서 누적 수색 횟수·누적 거리를 보고, 해제·파기된 건은 식별 정보 없이 `"동선 파기됨"`(클릭 불가)으로 표시하며, 수동 로그아웃 시 진행 중 수색 수집을 즉시 중단한다.

**Independent Test**: T-4의 마이 비식별 응답 검증 통과 + quickstart R6 통과.

### 백엔드

- [X] T045 [US6] `../backend/src/main/java/com/ondongne/search/api/MySearchController.java`와 `SearchSessionService.getMySearches(long userId)`를 구현한다. `COMPLETED`(0m 포함)+`PURGED` 합산 `totalCompletedCount`/`totalDistanceM`을 계산하고, `!AlertQueryService.isActive(alertId)` 또는 `PURGED`인 항목은 자가 정리 후 `displayStatus="PURGED"`, `alertId=null`만 반환하도록 T042(T-4)의 마이 비식별 응답 단언까지 통과시킨다 (T025, T042, T043 다음) ([contracts/searches.md](./contracts/searches.md#get-apiusersmesearches--마이-누적-통계수색-기록-목록-fr-023-fr-024), FR-023, FR-024)

### 화면

- [X] T046 [P] [US6] `../frontend/src/mocks/users.js`의 목 데이터를 [contracts/auth.md](./contracts/auth.md), [contracts/searches.md](./contracts/searches.md) 모양(`alertRadiusKm`, `zoneName` 제거, `displayStatus` `ACTIVE|COMPLETED|PURGED`, `distanceM`)으로 갱신한다
- [X] T047 [US6] `../frontend/src/views/MyView.vue`를 개편한다. 상단 누적 참여 횟수 및 누적 이동 거리, 세션별 목록(`GET /api/users/me/searches` + 위치 파라미터 없는 `GET /api/alerts` 매칭으로 활성 경보 요약 표시, 미매칭 및 `PURGED`는 실종자와 장소 숨기고 `"동선 파기됨"`, 클릭 비활성 처리), 수동 로그아웃 시 `userStore.logout()`으로 진행 중 수색 수집 중단 후 `/` 이동을 구현한다 (T015, T016, T045, T046 다음) ([research.md 4-3절](./research.md#4-3-마이-화면-식별-정보-무無저장-설계-fr-023-fr-024), FR-006, FR-023, FR-024)

**Checkpoint**: quickstart R6 통과.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: 360px·터치 영역 점검, 설계 문서 동기화, 전체 빌드·테스트 및 다른 기기 실기기 재현 완료.

- [X] T048 [P] 360px 폭 및 최소 `44px` 터치 영역을 `../frontend/src/components/common/{ModalSheet.vue,LoginSheet.vue,GlobalToast.vue,ActiveSearchToast.vue}`, `../frontend/src/components/search/SearchJoinAction.vue`, `../frontend/src/views/{StatusView.vue,SearchingView.vue,MyView.vue,ForbiddenView.vue}`, `../frontend/src/layouts/MobileLayout.vue`에서 점검 및 보완한다 (FR-025)
- [X] T049 [P] `../artifact/02_design/api.md`와 `../artifact/02_design/erd.md`의 `auth`/`search` 행과 테이블을 [contracts/](./contracts/) 및 [data-model.md](./data-model.md) 확정 내용으로 갱신한다
- [X] T050 `../frontend`에서 `npm run build`와 `npm run lint`, `../backend`에서 `./gradlew test` (`T-1`~`T-5`)를 모두 통과시키고 [quickstart.md](./quickstart.md) 로그 비식별 명령으로 좌표, 닉네임, 토큰, 비밀키 미노출을 확인한다 (FR-025, SC-007)
- [ ] T051 상대(A)가 다른 휴대폰·세션으로 HTTPS 배포 주소 및 로컬 환경에서 [quickstart.md](./quickstart.md) R1~R7 재현 절차를 수행하고 MR에 결과를 기록한다(통과 전에는 완료로 기록하지 않는다, 헌법 IV, SC-006)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)** → **Phase 2 (Foundational)** → **Phase 3 (US5)**: 이 세 단계가 **`feature/002-base`** 이며 A의 `001 US4`를 위해 가장 먼저 병합한다.
- **Phase 4 (US1)**: Phase 2·3 완료 후 시작 (`POST /api/alerts/{id}/searches`가 인증·권한 필요).
- **Phase 5 (US2)**: Phase 4(T026, T027, T028) 다음.
- **Phase 6 (US3)**: Phase 5(T034, T036~038) 다음.
- **Phase 7 (US4)**: Phase 5(T034)·Phase 6(T040) 다음.
- **Phase 8 (US6)**: Phase 7(T043 자가 정리·파기 서비스) 다음.
- **Phase 9 (Polish)**: 원하는 스토리 구현이 모두 끝난 뒤.

### MR 묶음 (SDD.md)

| MR | 저장소 | 포함 작업 | 목적 |
| --- | --- | --- | --- |
| `feature/002-base` | backend + frontend | T001~T023 (T-5 포함) | C2 인증·시험용 로그인·C5 공통·브랜드 토큰. **`001 US4` 잠금 해제** |
| `feature/002-us1-us2` | backend + frontend | T024~T038 (T-1, T-2 일부, T-3 포함) | 수색 시작·경로 정합성·Wake Lock·토스트·공개 수색 현황 |
| `feature/002-us3-us4-us6` | backend + frontend | T039~T051 (T-2 마무리, T-4 포함) | 수색 종료·해제 즉시 중단/파기 계약·마이 `"동선 파기됨"`·360px/HTTPS 검증 |

### Parallel Opportunities

- Phase 1: T002, T003, T004, T005 병렬 가능
- Phase 2: T007·T009·T010·T012 병렬, 백엔드와 동시에 프론트 T014~T016·T020 병렬 가능
- Phase 3 (US5): T021·T022 작성과 T023 화면 연동 일부 병렬 가능
- Phase 4 (US1): T024~026(백엔드)과 T027·T028(프론트) 병렬 가능
- Phase 5 (US2): T030·T031·T032 테스트 병렬, T035·T036(WakeLock·Tracker)과 백엔드 T033·T034 병렬 가능
- Phase 9 (Polish): T048·T049 병렬 가능

---

## Parallel Example: Foundational & US2

```text
# Phase 2 병렬 예시:
Task: "T009 [P] AuthUser, JwtTokenService, JwtAuthenticationFilter in ../backend/src/main/java/com/ondongne/auth/"
Task: "T010 [P] JsonSecurityHandlers (Jackson 3 JsonMapper) in ../backend/src/main/java/com/ondongne/auth/infra/"
Task: "T012 [P] KakaoOAuthClient, RestKakaoOAuthClient, FakeKakaoOAuthClient in ../backend/..."
Task: "T015 [P] api/auth.js, api/users.js in ../frontend/src/api/"

# Phase 5 (US2) 테스트 병렬 예시:
Task: "T030 [P] [US2] T-1 SearchOwnershipAndAuthTest in ../backend/src/test/java/com/ondongne/search/api/"
Task: "T031 [P] [US2] T-2 SingleActiveSearchConstraintTest in ../backend/src/test/java/com/ondongne/search/api/"
Task: "T032 [P] [US2] T-3 TrackEvaluatorTest & SearchTrackConsistencyTest in ../backend/src/test/java/com/ondongne/search/"
```

---

## Implementation Strategy

### MVP First (`feature/002-base` → 시민 수색 핵심)

1. Phase 1~3(`feature/002-base`)을 가장 먼저 완성해 `001 US4` 및 T-5를 통과시키고 `master`에 병합한다.
2. Phase 4~7(US1~US4)까지 완주해 로그인 → 위치 허용 → 수색 기록(T-1~T-3) → 종료 → 경보 해제 즉시 중단·파기(T-4)의 핵심 안전 흐름을 완성한다.
3. Phase 8~9(US6·Polish)로 마이 `"동선 파기됨"`과 A의 HTTPS 실기기 재현(`R1`~`R7`)을 마친다.

---

## Notes

- **[P]** = 다른 파일이고 끝나지 않은 작업에 의존하지 않음
- 커밋 메시지는 `type: 설명`이고 이슈 번호는 MR 설명에 적는다([SDD.md](../../SDD.md))
- 사용자 요청 없이 커밋·병합·푸시하지 않는다([AGENTS.md](../../AGENTS.md))
- 로그·테스트 증거에 원좌표, 실명, 원본 사진, 인증키를 남기지 않는다(헌법 III, FR-025)
