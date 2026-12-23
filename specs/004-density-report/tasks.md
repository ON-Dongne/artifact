---

description: "Task list for 004 발길 밀집도와 실시간 갱신, 목격 제보와 112 안내"
---

# Tasks: 발길 밀집도와 실시간 갱신, 목격 제보와 112 안내

**Input**: Design documents from `/specs/004-density-report/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: [spec.md](./spec.md) 확인 방법에 명시된 서버 자동 테스트(`T-1`~`T-8`)와 `C8` 3단계(`10 / 50 / 200`명) 성능 측정 작업을 포함한다.

**Organization**: 모든 구현 코드는 형제 저장소 `../backend`와 `../frontend`에 작성한다(`artifact`에는 문서만 둔다). User Story 순서(`US1`~`US7`)에 따라 독립 구현 및 검증이 가능하도록 단계를 나눈다.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 서로 다른 파일이며 미완료 작업 의존이 없어 병렬 실행 가능
- **[Story]**: 해당 User Story 라벨 (`[US1]`~`[US7]`, Setup/Foundational/Polish에는 미부여)
- 모든 제약 필드는 `data-model.md`와 정확한 `Entity.field` 이름으로 구현 작업에 명시 인용한다.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: WebSocket 의존성, 공통 오류 코드, 디자인 토큰, 공간 해시 유틸리티를 준비한다.

- [X] T001 Add `spring-boot-starter-websocket` dependency in `../backend/build.gradle`
- [X] T002 [P] Add `SYNTHETIC_NOT_ALLOWED_FOR_REAL_ALERT`, `REPORT_NOT_FOUND`, and `UNSUPPORTED_PHOTO_FORMAT` entries in `../backend/src/main/java/com/ondongne/common/error/ErrorCode.java`
- [X] T003 [P] Add `--density-1`, `--density-2`, `--density-3` CSS tokens in `../frontend/src/styles/tokens.css` and `DENSITY_1`, `DENSITY_2`, `DENSITY_3` entries in `../frontend/src/styles/canvasTokens.js`
- [X] T004 [P] Implement pure Java 17 Geohash precision 8 encoder/decoder and 10m linear interpolation helper in `../backend/src/main/java/com/ondongne/search/domain/Geohash.java`
- [X] T005 [P] Implement pure JS Geohash precision 8 bounds decoder (`decodeGeohashBounds`) in `../frontend/src/utils/geohash.js`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 모든 User Story가 공통으로 사용하는 DB 스키마, 엔티티, 저장소, 보안 설정, 실시간 발행 인터페이스 골격을 구축한다.

**CRITICAL**: 이 단계 완료 전에는 User Story 작업을 시작하지 않는다.

- [X] T006 Create Flyway migration for `density_cell_visits`, `density_cells`, `synthetic_sessions`, and `synthetic_track_points` tables with all check constraints and indexes per `data-model.md` (`DensityCellVisit.alertId`, `DensityCellVisit.cellHash`, `DensityCellVisit.sessionKey`, `DensityCellVisit.participantKey`, `DensityCellVisit.sourceType`, `DensityCellVisit.updatedAt`, `DensityCell.alertId`, `DensityCell.cellHash`, `DensityCell.participantCount`, `DensityCell.level`, `DensityCell.updatedAt`, `SyntheticSession.id`, `SyntheticSession.alertId`, `SyntheticSession.participantNo`, `SyntheticSession.batchId`, `SyntheticSession.createdBy`, `SyntheticSession.createdAt`, `SyntheticTrackPoint.id`, `SyntheticTrackPoint.syntheticSessionId`, `SyntheticTrackPoint.seq`, `SyntheticTrackPoint.lat`, `SyntheticTrackPoint.lng`, `SyntheticTrackPoint.segmentNo`, `SyntheticTrackPoint.recordedAt`) in `../backend/src/main/resources/db/migration/search/V202612221100__create_density_and_synthetic_tables.sql`
- [X] T007 [P] Create Flyway migration for `reports` table with all check constraints and indexes per `data-model.md` (`Report.id`, `Report.alertId`, `Report.reporterId`, `Report.lat`, `Report.lng`, `Report.seenAt`, `Report.memo`, `Report.photoPath`, `Report.photoContentType`, `Report.status`, `Report.handledBy`, `Report.handledAt`, `Report.createdAt`) in `../backend/src/main/resources/db/migration/report/V202612221110__create_reports_table.sql`
- [X] T008 [P] Allow `/ws/**` HTTP upgrade requests in `../backend/src/main/java/com/ondongne/auth/infra/SecurityConfig.java` while preserving existing `/api/alerts/*/density` `permitAll()` and `/api/admin/**` `ROLE_ADMIN` rules
- [X] T009 [P] Define `AlertRealtimePublisher` interface (`publishDensityUpdated`, `publishReportUpdated`, `publishKpiUpdated`, `publishAlertReleased`) per `contracts/realtime.md` in `../backend/src/main/java/com/ondongne/realtime/application/AlertRealtimePublisher.java`

**Checkpoint**: DB 스키마, 오류 코드, Geohash 유틸, WebSocket 경로 보안, 발행 인터페이스가 준비되었다.

---

## Phase 3: User Story 1 - 시민이 4단계 발길 밀집도를 보고 아직 안 간 길을 고른다 (Priority: P1) MVP

**Goal**: 002 유효 이동 기록(종료 및 합성 기록 즉시 반영, 진행 중 기록은 Phase 9의 `5분` 이탈 지연 및 최근 고유 `3개` 셀 제외 보호 장치 적용)을 Geohash-8 셀의 서로 다른 참여자 수로 집계해 공개 수색 현황, 실종자 상세 미니 지도, 수색 진행 화면에 4단계 색과 범례로 표시하고, 개인 원경로 및 완료율/백분율 표현을 전면 배제한다.

**Independent Test**: 비로그인으로 `/status`와 `/alerts/:id` 미니 지도를 열어 4단계 색, `"많이 지나간 길일수록 진하게 보여요"` 범례, 식별 정보/완료율 `0건`을 확인하고, `/alerts/:id/searching`에서 내 파란 경로 아래에 밀집도가 중첩되는지 확인한다.

### Tests for User Story 1

- [X] T010 [P] [US1] Write integration tests covering `T-1`(중복 구간 1인 집계), `T-2`(오차 초과/속도 튐/60초 단절 직선 미반영), and `T-3`(공개 응답 비식별 필드 검증 및 대표 좌표 폴백 무제한 집계) in `../backend/src/test/java/com/ondongne/search/DensityRefreshIntegrationTest.java`

### Implementation for User Story 1

- [X] T011 [P] [US1] Create `DensitySourceType` enum and `DensityCellVisit` entity mapping `data-model.md` (`DensityCellVisit.alertId`, `DensityCellVisit.cellHash`, `DensityCellVisit.sessionKey`, `DensityCellVisit.participantKey`, `DensityCellVisit.sourceType`, `DensityCellVisit.updatedAt`) in `../backend/src/main/java/com/ondongne/search/domain/DensitySourceType.java` and `../backend/src/main/java/com/ondongne/search/domain/DensityCellVisit.java`
- [X] T012 [P] [US1] Create `DensityCell` entity mapping `data-model.md` (`DensityCell.alertId`, `DensityCell.cellHash`, `DensityCell.participantCount`, `DensityCell.level`, `DensityCell.updatedAt`) in `../backend/src/main/java/com/ondongne/search/domain/DensityCell.java`
- [X] T013 [P] [US1] Create JDBC/JPA repositories `DensityCellVisitRepository` and `DensityCellRepository` with session replace, source deletion, and `COUNT(DISTINCT participant_key)` cell aggregation queries in `../backend/src/main/java/com/ondongne/search/infra/DensityCellVisitRepository.java` and `../backend/src/main/java/com/ondongne/search/infra/DensityCellRepository.java`
- [X] T014 [US1] Implement `DensityRefreshService` with `pg_advisory_xact_lock(alertId)` serialization, `AlertQueryService.isActive(alertId)` pre-write check, same-`segment_no` 10m interpolation, `session_key` reconciliation, `density_cells` upsert/zero-delete, and `afterCommit` `publishDensityUpdated` call per `contracts/density.md` in `../backend/src/main/java/com/ondongne/search/application/DensityRefreshService.java`
- [X] T015 [US1] Implement `DensityQueryService` (checking `isActive`/`isReleased` per Constitution V and returning non-identifying DTO only) and `DensityController` (`GET /api/alerts/{alertId}/density`) in `../backend/src/main/java/com/ondongne/search/application/DensityQueryService.java`, `../backend/src/main/java/com/ondongne/search/api/DensityController.java`, and `../backend/src/main/java/com/ondongne/search/api/dto/DensityResponse.java`
- [X] T016 [US1] Wire `DensityRefreshService.reconcileRealSession` into `doAppendTracks` and `doFinishSession` (plus `publishKpiUpdated` on start/finish after commit) in `../backend/src/main/java/com/ondongne/search/application/SearchSessionService.java`
- [X] T017 [P] [US1] Create density API module (`getAlertDensity`) in `../frontend/src/api/density.js`
- [X] T018 [P] [US1] Build `DensityLayer.vue` rendering Geohash-8 `kakao.maps.Rectangle` overlays using `CANVAS_TOKENS.DENSITY_1/2/3`, `decodeGeohashBounds`, fixed legend `"많이 지나간 길일수록 진하게 보여요"`, and zero completion-rate/percentage labels in `../frontend/src/components/search/DensityLayer.vue`
- [X] T019 [US1] Assemble `DensityLayer.vue` into `StatusView.vue` (`<template #layers>`) removing any placeholder text in `../frontend/src/views/StatusView.vue`
- [X] T020 [US1] Add compact `KakaoMap` mini-map hosting `DensityLayer.vue` (preserving `[자료 출처: 경찰청]` / `alert.sourceLabel`) in `../frontend/src/views/AlertDetailView.vue`
- [X] T021 [US1] Assemble `DensityLayer.vue` below `SearchPathLayer` inside `<template #layers>` in `../frontend/src/views/SearchingView.vue`

**Checkpoint**: US1 서버 테스트(`T-1`, `T-2`, `T-3`) 통과 및 공개/수색 화면 4단계 밀집도 표시 완료.

---

## Phase 4: User Story 2 & 6 - 실시간 갱신, 재접속 동기화, 경보 해제 신호 확정 및 완전 파기 (Priority: P1)

**Goal**: 원시 JSON WebSocket으로 밀집도, 새 제보(관리자 한정), 경보 해제(`ALERT_RELEASED`)를 새로 고침 없이 전달하고, 단절 시 지수 백오프 재접속 + REST 재동기화 + 15초 폴링 폴백을 제공한다. `005` 해제 기능이 호출할 `SearchDensityPurgeService`와 `ReportPurgeService`를 완성하고 늦은 요청/재접속 복원을 차단한다.

**Independent Test**: `T-7` 자동 테스트 통과와 수색 진행/현황/관제 화면 실시간 반영, 연결 단절 중 경보 해제 후 재접속 시 재노출 `0건`, WebSocket 차단 환경 새로 고침 동작 확인.

### Tests for User Story 2 & 6

- [X] T022 [P] [US2] Write integration tests covering `T-7`(파기 후 밀집도/합성/제보 DB 및 물리 사진 `0건`, 재호출 멱등, 해제 후 늦은 제보/트랙/합성 투입 차단) and WebSocket `/ws/alerts/{alertId}` + `/ws/admin` first-frame `AUTH` (`4401`/`4403`/`AUTH_OK`) and `ALERT_RELEASED` payload verification in `../backend/src/test/java/com/ondongne/realtime/PurgeAndRealtimeIntegrationTest.java`

### Implementation for User Story 2 & 6

- [X] T023 [P] [US2] Implement `WebSocketSessionRegistry` managing per-`alertId` public sessions and authenticated admin sessions in `../backend/src/main/java/com/ondongne/realtime/infra/WebSocketSessionRegistry.java`
- [X] T024 [P] [US2] Implement `PublicAlertWebSocketHandler` (no auth, `isActive` check on connect, `ALERT_RELEASED` close when inactive, `PING`/`PONG`) in `../backend/src/main/java/com/ondongne/realtime/infra/PublicAlertWebSocketHandler.java`
- [X] T025 [P] [US2] Implement `AdminWebSocketHandler` (5s first-frame `{ type: "AUTH", token }` checked via `JwtTokenService` for `UserRole.ADMIN`, close `4401`/`4403`, send `AUTH_OK`, `PING`/`PONG`) in `../backend/src/main/java/com/ondongne/realtime/infra/AdminWebSocketHandler.java`
- [X] T026 [US2] Implement `DefaultAlertRealtimePublisher` (`afterCommit` safe publishing of `DENSITY_UPDATED`, `REPORT_UPDATED`, `KPI_UPDATED`, `ALERT_RELEASED`) and register handlers in `WebSocketConfig` (origin restriction from `ondongne.cors-origins`) in `../backend/src/main/java/com/ondongne/realtime/infra/DefaultAlertRealtimePublisher.java` and `../backend/src/main/java/com/ondongne/realtime/infra/WebSocketConfig.java`
- [X] T027 [P] [US6] Implement `SearchDensityPurgeService.purgeByAlertId` (`Propagation.REQUIRES_NEW`, `pg_advisory_xact_lock(alertId)`, idempotent deletion of `density_cell_visits`, `density_cells`, `synthetic_track_points`, `synthetic_sessions`) in `../backend/src/main/java/com/ondongne/search/application/SearchDensityPurgeService.java`
- [X] T028 [P] [US6] Implement `ReportPurgeService.purgeByAlertId` (`Propagation.REQUIRES_NEW`, `pg_advisory_xact_lock(alertId)`, DB delete + physical photo files and alert upload dir removal with path-traversal guard, idempotent) in `../backend/src/main/java/com/ondongne/report/application/ReportPurgeService.java`
- [X] T029 [P] [US2] Implement `useRealtime.js` composable supporting `mode: 'public' | 'admin'`, first-frame `AUTH`, exponential backoff (`1s~30s` + jitter), REST `onResync()`, `15s` polling fallback, `ALERT_RELEASED` propagation to `search.handleAlertReleased`, and unmount cleanup in `../frontend/src/composables/useRealtime.js`
- [X] T030 [US2] Connect `useRealtime(mode: 'public')` to `StatusView.vue` and `SearchingView.vue` for live `DENSITY_UPDATED` and immediate `ALERT_RELEASED` clearing in `../frontend/src/views/StatusView.vue` and `../frontend/src/views/SearchingView.vue`

**Checkpoint**: US2/US6 실시간 발행, `ALERT_RELEASED` 신호 확정, `C4` 파기 서비스 및 `T-7` 테스트 완료.

---

## Phase 5: User Story 3 & 4 - 목격 제보와 사진 실패 선전송, 비로그인 112 안전 안내 및 TEST 차단 (Priority: P1)

**Goal**: 시민이 안전 경고를 먼저 보고 1회 위치/시각 자동 입력, 핀 미세 조정, 메모 필수/사진 선택, 사진 실패 시 `"메모와 위치만 먼저 보내기"` 1탭 폴백으로 제보한 뒤 112 안전 안내로 연결된다. 비로그인 112 버튼은 주소 복사와 사용자 발신 선택을 먼저 보여 주고 `TEST` 경보에서는 실제 전화 발신을 차단한다.

**Independent Test**: `T-4` 자동 테스트 통과, 비로그인 `"비슷한 사람 제보하기"` 1회 복귀, 사진 실패 선전송 폴백, `TEST` 경보 `tel:112` 차단 및 `[자료 출처: 경찰청]` 표기 유지 확인.

### Tests for User Story 3 & 4

- [X] T031 [P] [US3] Write integration tests covering `T-4`(비로그인 `401` 및 해제 경보 `409 ALERT_RELEASED` 제보 차단, JSON/multipart 정상 등록, `memo` 공백 차단, 허용 외 사진 형식 `400`, `5MB` 초과 `413`) in `../backend/src/test/java/com/ondongne/report/ReportIntegrationTest.java`

### Implementation for User Story 3 & 4

- [X] T032 [P] [US3] Create `ReportStatus` enum (`UNHANDLED`, `FORWARDED`, `HIDDEN`) and `Report` entity mapping `data-model.md` (`Report.id`, `Report.alertId`, `Report.reporterId`, `Report.lat`, `Report.lng`, `Report.seenAt`, `Report.memo`, `Report.photoPath`, `Report.photoContentType`, `Report.status`, `Report.handledBy`, `Report.handledAt`, `Report.createdAt`) with reversible status transition method (`UNHANDLED <-> FORWARDED <-> HIDDEN`) in `../backend/src/main/java/com/ondongne/report/domain/ReportStatus.java` and `../backend/src/main/java/com/ondongne/report/domain/Report.java`
- [X] T033 [P] [US3] Create `ReportRepository` and `ReportPhotoStorage` (`${ondongne.upload-dir}/reports/{alertId}/{uuid}.{ext}`, jpg/png/webp check, path-traversal guard, file/dir deletion helper) in `../backend/src/main/java/com/ondongne/report/infra/ReportRepository.java` and `../backend/src/main/java/com/ondongne/report/infra/ReportPhotoStorage.java`
- [X] T034 [US3] Implement `ReportService.createReport` (advisory lock + `isActive`/`isReleased` check per Constitution V, optional photo storage with cleanup on DB failure, non-identifying citizen response, `afterCommit` `REPORT_UPDATED`/`KPI_UPDATED` publishing) in `../backend/src/main/java/com/ondongne/report/application/ReportService.java`
- [X] T035 [US3] Implement `ReportController` handling both `application/json` and `multipart/form-data` on `POST /api/alerts/{alertId}/reports` in `../backend/src/main/java/com/ondongne/report/api/ReportController.java` and DTOs under `../backend/src/main/java/com/ondongne/report/api/dto/`
- [X] T036 [P] [US4] Build `Safety112Sheet.vue` (safety text, one-shot `addressOf`, address copy + fallback when denied/failed, `182` and `[자료 출처: 경찰청]` preservation, `isTest` hard-blocking `tel:112` with demo notice) in `../frontend/src/components/alert/Safety112Sheet.vue`
- [X] T037 [P] [US4] Build `AlertReport112Actions.vue` (`"비슷한 사람 제보하기"` reusing existing `pendingAction` `{ type: 'ROUTE', to: '/alerts/:id/report' }` handled by `../frontend/src/stores/user.js` `consumePostLoginNavigation` for 1-time login return and login-free `"112 신고 연결"` opening `Safety112Sheet`) in `../frontend/src/components/alert/AlertReport112Actions.vue`
- [X] T038 [US4] Mount `AlertReport112Actions.vue` inside `[data-slot="search-report-112"]` in `../frontend/src/views/AlertDetailView.vue` and replace hardcoded `tel:112` inside `[data-slot="report-112-actions"]` in `../frontend/src/views/SearchingView.vue`
- [X] T039 [P] [US3] Update `../frontend/src/api/reports.js` to support both JSON and `FormData` multipart submission on `POST /api/alerts/{alertId}/reports`
- [X] T040 [US3] Upgrade `../frontend/src/views/ReportView.vue` with top-priority `"직접 접촉하거나 뒤쫓지 마세요"` warning banner, one-shot location/time fill + `KakaoMap` `pick` pin adjustment (manual prompt if denied), required `memo`, optional photo validation, 1-tap `"메모와 위치만 먼저 보내기"` JSON fallback on photo upload failure, `ALERT_RELEASED` handling, and post-submit transition to `Safety112Sheet`

**Checkpoint**: US3/US4 서버 테스트(`T-4`), 제보 선전송 폴백, `TEST` 112 발신 차단 완료.

---

## Phase 6: User Story 5 - 관리자가 관제 화면에서 경보별 제보를 최신순으로 보고 처리한다 (Priority: P1)

**Goal**: 관리자 전용 제보 목록(최신순), 지도 제보 핀, 인증된 사진 열람, `"미처리" <-> "경찰 전달 완료" <-> "숨김"` 양방향 되돌리기(Q3=A), `003` 관제 화면 연동 지표(`activeSearchers`, `unhandledReports`)를 제공한다.

**Independent Test**: `T-5` 자동 테스트 통과 및 PC `/admin` 화면에서 최신순 피드, 제보 핀, 상태 되돌리기 시 `unhandledReports` 증감, 실시간 갱신 확인.

### Tests for User Story 5

- [X] T041 [P] [US5] Extend `ReportIntegrationTest.java` with `T-5`(비로그인 `401`/일반 시민 `403` 차단: 목록, 사진, 상태 변경, 지표; 관리자 최신순 조회; `UNHANDLED -> HIDDEN -> UNHANDLED` 및 `FORWARDED` 되돌리기와 `unhandledReports` 정확성) in `../backend/src/test/java/com/ondongne/report/ReportIntegrationTest.java`

### Implementation for User Story 5

- [X] T042 [P] [US5] Implement `AdminMetricsQueryService` (counting `ACTIVE` distinct `user_id` from `search_sessions` and `UNHANDLED` rows from `reports`) and `AdminMetricsController` (`GET /api/admin/metrics`) in `../backend/src/main/java/com/ondongne/report/application/AdminMetricsQueryService.java` and `../backend/src/main/java/com/ondongne/report/api/AdminMetricsController.java`
- [X] T043 [US5] Implement admin endpoints `GET /api/admin/alerts/{alertId}/reports`, `GET /api/admin/reports/{reportId}/photo` (`Cache-Control: no-store`), and `PATCH /api/admin/reports/{reportId}/status` (reversible `UNHANDLED <-> FORWARDED <-> HIDDEN` updating `Report.handledBy`, `Report.handledAt`, and `Report.status` per `data-model.md` with `afterCommit` `REPORT_UPDATED`/`KPI_UPDATED`) in `../backend/src/main/java/com/ondongne/report/application/ReportService.java` and `../backend/src/main/java/com/ondongne/report/api/AdminReportController.java`
- [X] T044 [P] [US5] Update `../frontend/src/api/admin.js` with `getAdminMetrics`, `getAdminAlertReports`, `updateReportStatus` (`PATCH /api/admin/reports/{reportId}/status`), and `fetchReportPhotoBlob` (Bearer header fetch without query token)
- [X] T045 [P] [US5] Build `AdminReportFeed.vue` (latest-first list, pin selection emit, reversible `UNHANDLED`/`FORWARDED`/`HIDDEN` controls, modal photo preview with `URL.revokeObjectURL` cleanup) in `../frontend/src/components/admin/AdminReportFeed.vue`
- [X] T046 [US5] Integrate `DensityLayer.vue`, report location pins, `getAdminMetrics` (`activeSearchers`, `unhandledReports`), `AdminReportFeed.vue`, and `useRealtime(mode: 'admin')` into `../frontend/src/views/admin/AdminDashboardView.vue`

**Checkpoint**: US5 `T-5` 통과 및 PC 관제 화면 실시간 제보/밀집도/지표 연동 완료.

---

## Phase 7: User Story 7 - 관리자가 TEST 경보에 합성 참여자 경로를 넣고 빼며 갱신 시간을 측정한다 (Priority: P2)

**Goal**: `TEST` 경보에 한해 합성 참여자 경로 투입/삭제를 제공하여 `5명 이상`(level=3) 밀집도를 재현하고, 실제 참여자(`REAL`) 데이터와 완전히 분리하며, `10 / 50 / 200`명 3단계 갱신 소요 시간(`elapsedMs`)을 측정한다.

**Independent Test**: `T-6` 자동 테스트 통과(실제 경보 거부, 비관리자 거부, `TEST` 투입/구분/삭제 및 `REAL` 보존) 및 `10 / 50 / 200`명 비식별 소요 시간 수치 기록.

### Tests & Benchmark for User Story 7

- [X] T047 [P] [US7] Write integration tests covering `T-6`(실제 경보 `409`, 비관리자 `401`/`403`, `TEST` 투입/삭제 시 `REAL` 보존) and `C8` 3-tier benchmark (`10`, `50`, `200` synthetic participants recording non-identifying `participantCount`, `pointsInserted`, `cellsUpdated`, `elapsedMs`) in `../backend/src/test/java/com/ondongne/search/SyntheticTrackIntegrationTest.java`

### Implementation for User Story 7

- [X] T048 [P] [US7] Create `SyntheticSession` and `SyntheticTrackPoint` entities mapping `data-model.md` (`SyntheticSession.id`, `SyntheticSession.alertId`, `SyntheticSession.participantNo`, `SyntheticSession.batchId`, `SyntheticSession.createdBy`, `SyntheticSession.createdAt`, `SyntheticTrackPoint.id`, `SyntheticTrackPoint.syntheticSessionId`, `SyntheticTrackPoint.seq`, `SyntheticTrackPoint.lat`, `SyntheticTrackPoint.lng`, `SyntheticTrackPoint.segmentNo`, `SyntheticTrackPoint.recordedAt`) and repositories in `../backend/src/main/java/com/ondongne/search/domain/SyntheticSession.java`, `../backend/src/main/java/com/ondongne/search/domain/SyntheticTrackPoint.java`, `../backend/src/main/java/com/ondongne/search/infra/SyntheticSessionRepository.java`, and `../backend/src/main/java/com/ondongne/search/infra/SyntheticTrackPointRepository.java`
- [X] T049 [US7] Implement `SyntheticTrackService` (verifying `AlertQueryService.findActiveSource(alertId)` == `AlertSource.TEST`, generating deterministic tracks, calling `DensityRefreshService.reconcileSyntheticSession`, deleting only `SYNTHETIC` rows and recalculating affected cells while preserving `REAL`, returning non-identifying `elapsedMs`) in `../backend/src/main/java/com/ondongne/search/application/SyntheticTrackService.java`
- [X] T050 [US7] Implement `SyntheticTrackController` (`POST` and `DELETE /api/admin/alerts/{alertId}/synthetic-tracks`) with DTO validation (`participantCount` 1~500) in `../backend/src/main/java/com/ondongne/search/api/SyntheticTrackController.java` and DTOs under `../backend/src/main/java/com/ondongne/search/api/dto/`
- [X] T051 [P] [US7] Add `injectSyntheticTracks` and `deleteSyntheticTracks` helpers in `../frontend/src/api/density.js`

**Checkpoint**: US7 `T-6` 및 `C8` `10 / 50 / 200`명 벤치마크 수치 확보 완료.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: 전체 회귀 검증, 린트/빌드, 비식별 로그 점검, A 재현용 문서 정합성 확인을 마무리한다.

- [X] T052 [P] Run `..\backend\gradlew.bat test` verifying `T-1`~`T-7` and record `C8` (`10 / 50 / 200`명) `elapsedMs` results without coordinates/PII in MR notes and `specs/004-density-report/quickstart.md`
- [X] T053 [P] Run `npm run lint` (`oxlint`, `eslint`, `lint:design`) and `npm run build` in `../frontend`, verifying zero design-token violations, `360px` mobile tap targets `>= 44px`, and PC `/admin` layout
- [X] T054 Verify zero raw coordinates, real names, photo bytes, or JWT/API keys in server logs, WebSocket frames, and test outputs (Constitution III) and hand off nginx `/ws/` proxy snippet from `specs/004-density-report/contracts/realtime.md` to A in the MR

---

## Phase 9: Active Session Privacy Guard (US1 Hardening, `backend!14`)

**Purpose**: 진행 중(`ACTIVE`) 수색의 단독 참여자 실시간 위치 및 경로 역추적을 방지하기 위해 `5분` 이탈 지연, 최근 방문 고유 `3개` 셀 제외, 무변경 발행 생략, `30초` 성숙 스윕을 반영한다. (Item 2B에서 `backend!14`로 병행 구현 중이며 완료 기준으로 `[X]` 표기)

- [X] T055 [US1] Implement `Geohash.collectEligibleActiveCells(segments, now, activeDelay, tailExcludeCells)` enforcing `departedAt + activeDelay <= now`, revisit withdrawal (`departedAt = null`), and trailing `tailExcludeCells` (`3`) unique cell exclusion while keeping `COMPLETED`/`SYNTHETIC` immediate in `../backend/src/main/java/com/ondongne/search/domain/Geohash.java`
- [X] T056 [US1] Update `DensityRefreshService` (`reconcileRealSession(..., SearchSessionStatus, ...)`, zero-change suppression when `oldCells.equals(newCells)`, `sweepMaturedActiveSessions()`) and add `DensitySchedulingConfig` + `ondongne.density.{active-delay, active-tail-exclude-cells, maturation-sweep-ms}` properties in `../backend/src/main/java/com/ondongne/search/application/DensityRefreshService.java`, `../backend/src/main/java/com/ondongne/search/application/DensitySchedulingConfig.java`, `../backend/src/main/java/com/ondongne/search/application/SearchSessionService.java`, and `../backend/src/main/resources/application.yml`
- [X] T057 [P] [US1] Add `T-8` automated tests verifying active-session `5분` departure delay, `3개` tail exclusion, revisit withdrawal, zero-change `DENSITY_UPDATED` suppression, `30초` maturation sweep promotion, and immediate full inclusion on `COMPLETED`/`SYNTHETIC` in `../backend/src/test/java/com/ondongne/search/DensityRefreshIntegrationTest.java`
- [X] T058 [US1] Apply `003` citizen visibility/joinability boundaries (`T039`, `T059`, `FR-005a`, `FR-018a`), reorder Flyway migrations after `003` (`V202612221100`, `V202612221110`), and verify with `CitizenAlertBoundaryIntegrationTest` in `../backend/src/main/java/com/ondongne/search/application/SearchSessionService.java`, `../backend/src/main/java/com/ondongne/report/application/ReportService.java`, `../backend/src/main/java/com/ondongne/search/application/DensityQueryService.java`, `../backend/src/main/java/com/ondongne/realtime/infra/PublicAlertWebSocketHandler.java`, `../backend/src/main/java/com/ondongne/realtime/infra/DefaultAlertRealtimePublisher.java`, and `../backend/src/test/java/com/ondongne/search/api/CitizenAlertBoundaryIntegrationTest.java`

---

## Phase 10: UI Polish (Partner Reproduction Feedback)

**Purpose**: 상대 재현 피드백에서 확인된 관리자 화면 최소 터치 영역과 시민 지도 밀집도 셀 시인성 및 초기 줌/영역 맞춤을 보완한다.

- [X] T059 [P] [US5] Enforce minimum 44px touch target height (var(--tap)) across admin report feed and dashboard controls in ../frontend/src/components/admin/AdminReportFeed.vue and ../frontend/src/views/admin/AdminDashboardView.vue (FR-030)
- [X] T060 [P] [US1] Improve Geohash-8 density cell visibility with 1px CANVAS_TOKENS outlines, default zoom level 3 on citizen views, and one-shot per-alert bounds auto-fit (clamped to level >= 3) plus 44px mini-map link height in ../frontend/src/components/search/DensityLayer.vue, ../frontend/src/views/StatusView.vue, and ../frontend/src/views/AlertDetailView.vue (FR-003, FR-004, FR-030)
- [X] T061 [P] [US1] Move 4-stage density legend below the mini-map when `coordPrecision === 'REGION'` in `../frontend/src/views/AlertDetailView.vue` so the `ApproxAreaLayer` dashed circle is unobstructed (keep overlay legend for `EXACT`) (FR-003, FR-030)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: 의존 없음, 즉시 시작 가능
- **Phase 2 (Foundational)**: Phase 1 완료 필요, 모든 User Story를 선행 차단
- **Phase 3 (US1, P1 MVP)**: Phase 2 완료 후 시작 가능
- **Phase 4 (US2 & US6, P1)**: Phase 2 완료 후 시작 가능 (`T030` 화면 연결은 US1 `DensityLayer` 이후)
- **Phase 5 (US3 & US4, P1)**: Phase 2 완료 후 시작 가능 (`T038`은 `AlertDetailView.vue`/`SearchingView.vue`와 파일 단위 병합 조율)
- **Phase 6 (US5, P1)**: Phase 5 `Report` 엔티티/저장소/서비스(`T032`~`T034`) 완료 필요
- **Phase 7 (US7, P2)**: Phase 3 `DensityRefreshService`(`T014`) 완료 필요
- **Phase 8 (Polish)**: 대상 User Story 완료 후 실행
- **Phase 9 (Active Session Privacy Guard)**: Phase 3 (`T004`, `T014`, `T016`) 이후 적용 (`backend!14` 병행 구현)
- **Phase 10 (UI Polish)**: Phase 3 (`T017`~`T021`) 및 Phase 6 (`T041`~`T046`) 이후 적용

### Parallel Opportunities

- Phase 1: `T002`, `T003`, `T004`, `T005` 병렬 가능
- Phase 2: `T007`, `T008`, `T009` 병렬 가능 (`T006`과 동시 작성)
- Phase 3 (US1): `T010`, `T011`, `T012`, `T013`, `T017`, `T018` 병렬 가능
- Phase 4 (US2/US6): `T022`, `T023`, `T024`, `T025`, `T027`, `T028`, `T029` 병렬 가능
- Phase 5 (US3/US4): `T031`, `T032`, `T033`, `T036`, `T037`, `T039` 병렬 가능
- Phase 6 (US5): `T041`, `T042`, `T044`, `T045` 병렬 가능
- Phase 7 (US7): `T047`, `T048`, `T051` 병렬 가능

## Implementation Strategy

### Slice Order (Matches `plan.md`)

1. `feature/004-base`: `T001`~`T009`, `T027`, `T028`
2. `feature/004-us1`: `T010`~`T021` (MVP: 비로그인 4단계 발길 밀집도 표시)
3. `feature/004-us2`: `T022`~`T026`, `T029`~`T030` (실시간 갱신 + 해제 신호 확정 + `T-7`)
4. `feature/004-us3-us4`: `T031`~`T040` (목격 제보 + 사진 실패 선전송 + 112 안전 안내 + `TEST` 차단)
5. `feature/004-us5`: `T041`~`T046` (관리자 제보 피드 + 양방향 되돌리기 + `003` 지표)
6. `feature/004-us7`: `T047`~`T051` (`TEST` 전용 합성 참여자 + `C8` 3단계 측정)
7. 마무리 검증: `T052`~`T054`
8. 진행 중 수색 실시간 위치 추적 방지 보강(`backend!14`): `T055`~`T057`
9. `003` 시민 공개/참여 경계(`isCitizenVisible`, `isJoinable`) 및 Flyway 버전 상향(`backend!14`, `frontend!14`, `frontend!17`): `T058`
10. 상대 재현 피드백 기반 UI 보완: T059, T060, T061 (총 61개 작업)

## Phase 11: Convergence

- [X] T062 `quickstart.md` 5장에 경보 바꾸기(내 주변, 전국, 발길 유무) 확인 절차를 더하고, 제보 처리 버튼 이름과 시연용 이웃 발길의 자리를 지금 화면에 맞춘다 per FR-004a, FR-027, Constitution IV (partial)
