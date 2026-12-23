---

description: "005 경보 공식 해제와 원자료 파기 작업 목록"
---

# Tasks: 경보 공식 해제와 원자료 파기

**Input**: Design documents from `/specs/005-release-purge/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: spec "자동 테스트로 남길 것"이 요청한 서버 자동 테스트 T-1~T-8만 만든다([research 11](./research.md#11-자동-테스트-범위)). 화면 동작은 MR 재현으로 확인한다(SDD 12/20 합의).

**Organization**: 사용자 스토리별로 묶는다. 각 스토리는 따로 구현하고 따로 확인할 수 있다.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 동시에 해도 된다(다른 파일, 끝나지 않은 작업에 의존하지 않음)
- **[Story]**: 해당 사용자 스토리(US1~US5)
- 설명에 정확한 파일 경로를 적는다

## Path Conventions

- 코드는 artifact가 아닌 같은 부모 폴더의 두 저장소에 있다(plan.md Structure Decision). artifact 안에 `frontend/`, `backend/` 폴더를 만들지 않는다.
- 서버: `../backend/`. Java 패키지 경로는 `../backend/src/main/java/com/ondongne/`(아래 `{main}`), 테스트는 `../backend/src/test/java/com/ondongne/`(아래 `{test}`). 005 코드는 `alert/release/`에 둔다.
- 화면: `../frontend/src/`
- 브랜치와 MR: Phase 1·2는 `feature/005-base`, 스토리마다 `feature/005-us1`… 서버와 화면이 같이 바뀌면 두 MR이 서로를 적는다.
- 002, 004 코드(`search/`, `report/`, `realtime/`)와 `../frontend/src/api/client.js`, 레이아웃, 라우터 가드는 B 소유라 고치지 않는다([contracts/domain-calls.md](./contracts/domain-calls.md)). 001, 003 코드는 A 소유라 domain-calls.md 3장, 4장의 범위만 고친다.
- 로그, MR, 테스트 기록에 실명, 가린 이름, 원좌표, 원문, 사진 파일명, 키를 남기지 않는다(FR-019).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 선행 조건 확인과 설정

- [X] T001 003 base와 004 backend!14가 `../backend` master에 병합됐는지 확인하고, 004의 `SearchDensityPurgeService.purgeByAlertId`, `ReportPurgeService.purgeByAlertId`, `AlertRealtimePublisher.publishAlertReleased` 이름과 결과 모양이 [contracts/domain-calls.md](./contracts/domain-calls.md) 1장과 같은지 대조한다. 다르면 domain-calls.md를 먼저 고친다. `../frontend` master에 003 관제 화면(`AdminDashboardView.vue`의 `ReleaseButtonSlot`)이 병합됐는지도 확인한다. 서버 쪽이 병합 전이면 이 단계에서 멈추고, 화면 쪽만 병합 전이면 서버 작업만 진행하고 T019~T021, T033, T041, T042는 병합 뒤로 미룬다(plan 선행 조건)
- [X] T002 [P] `../backend/src/main/resources/application.yml`에 `ondongne.release.retry-interval`(30s), `verify-delay`(30s), `max-backoff`(5m), `scheduler-enabled`(true)를 더하고, `../backend/src/test/resources/application-test.yml`에는 `ondongne.release.scheduler-enabled: false`를 둔다([contracts/admin-release.md](./contracts/admin-release.md) 5장)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 모든 스토리가 쓰는 테이블, 도메인 값, 저장소, 001 보조 기능

**⚠️ CRITICAL**: 이 단계가 끝나기 전에는 스토리 작업을 시작하지 않는다

- [X] T003 `../backend/src/main/resources/db/migration/alert/V202612231000__release_purge.sql`을 만든다. `alerts.raw_message`의 `NOT NULL` 해제와 CHECK 교체([data-model.md](./data-model.md) `alerts.raw_message`), `alert_releases` 생성(`alert_releases.release_id`, `alert_releases.alert_id`, `alert_releases.release_group_id`, `alert_releases.released_by`, `alert_releases.reason`, `alert_releases.source`, `alert_releases.is_test`, `alert_releases.released_at`, `alert_releases.purge_status`, `alert_releases.next_attempt_at`, `alert_releases.verify_after`, `alert_releases.completed_at`와 인덱스, CHECK), `release_purge_steps` 생성(`release_purge_steps.release_id`, `release_purge_steps.domain`, `release_purge_steps.status`, `release_purge_steps.deleted_count`, `release_purge_steps.detail`, `release_purge_steps.attempts`, `release_purge_steps.last_attempt_at`, `release_purge_steps.last_error`, PK). 001, 003 마이그레이션 파일은 고치지 않는다
- [X] T004 [P] `{main}/alert/domain/`에 열거형 4개를 만든다: `ReleaseReason`(data-model.md `alert_releases.reason`), `PurgeStatus`(data-model.md `alert_releases.purge_status`), `PurgeDomain`(data-model.md `release_purge_steps.domain`), `StepStatus`(data-model.md `release_purge_steps.status`). `PurgeStatus`에 화면 문구 매핑(data-model.md 4장)을 주석으로 둔다
- [X] T005 `{main}/alert/domain/AlertRelease.java`, `{main}/alert/domain/ReleasePurgeStep.java` 엔티티를 만든다(T004 이후). 상태 전이(data-model.md 3장)를 메서드로 두고 허용되지 않는 전이는 예외로 막는다. `ReleasePurgeStep.last_error`(data-model.md `release_purge_steps.last_error`)에는 예외의 짧은 클래스 이름만 넣는다
- [X] T006 `{main}/alert/infra/AlertReleaseRepository.java`(경보 번호로 찾기, 묶음 번호로 찾기, `next_attempt_at <= now`인 미완료 해제를 `FOR UPDATE SKIP LOCKED`로 잡기, `released_at DESC, release_id DESC` 쪽 조회), `{main}/alert/infra/ReleasePurgeStepRepository.java`를 만든다(T005 이후)
- [X] T007 [P] `{main}/alert/infra/AlertRepository.java`에 경보 한 건을 `FOR UPDATE`로 읽는 조회와, 같은 `incident_id`의 `ACTIVE` 경보를 `FOR UPDATE`로 읽는 조회를 더한다([contracts/domain-calls.md](./contracts/domain-calls.md) 3장)
- [X] T008 [P] `{main}/alert/infra/LocalPhotoStorage.java`에 `delete(String relativePath)`를 더한다. 없는 파일은 `false`로 성공, 업로드 폴더 밖 경로는 거부, 삭제 실패는 예외(domain-calls.md 3장)
- [X] T009 [P] `{main}/alert/domain/Alert.java`에 원자료를 비우는 메서드를 더한다. `RELEASED`일 때만 허용하고 `raw_message`, `last_seen_addr`, `last_seen_lat`, `last_seen_lng`, `region_name`을 비우며 `coord_precision`을 `NONE`으로 바꾼다(data-model.md `alerts.raw_message`, `alerts.coord_precision`, research 4)
- [X] T010 [P] `{main}/common/error/ErrorCode.java`에 `RELEASE_ALREADY_COMPLETED`(409)를 더한다([contracts/admin-release.md](./contracts/admin-release.md) 4장)
- [X] T011 [P] `{main}/alert/release/step/PurgeStepExecutor.java`와 `StepResult` 레코드를 만든다(domain-calls.md 1장 "단계 실행기 모양")

**Checkpoint**: 테이블, 도메인 값, 저장소가 준비됐다. 스토리 작업을 시작할 수 있다

---

## Phase 3: User Story 1 - 관리자가 경보를 공식 해제하면 시민 화면에서 즉시 사라진다 (Priority: P1) 🎯 MVP

**Goal**: 관리자가 확인 단계를 거쳐 해제하면 경보(묶인 경보 포함)가 바로 `RELEASED`가 되고 시민 조회가 막히며, 참여자 단말에 해제 통지가 간다

**Independent Test**: 시드 TEST 경보를 관제 화면에서 해제하고, 다른 기기의 비로그인 목록, 상세, 사진이 "찾을 수 없음"이 되는지, 수색 중 단말이 멈추는지 본다(quickstart 재현 1, 재현 4)

### Tests for User Story 1 ⚠️

> **NOTE: 먼저 작성하고 실패하는 것을 확인한 뒤 구현한다**

- [X] T012 [P] [US1] `{test}/alert/release/AdminReleaseApiTest.java`: T-7 해제 API에 비로그인 401, 시민 403, 잘못된 `reason` 400, 없는 경보 404([contracts/admin-release.md](./contracts/admin-release.md) 1장)
- [X] T013 [P] [US1] `{test}/alert/release/ReleaseBlocksReadsTest.java`: T-1 해제 응답 직후 공개 목록에서 빠지고 상세, 사진, 공개 밀집도가 404, 관리자 제보 피드가 비어 있다(domain-calls.md 2장)
- [X] T014 [P] [US1] `{test}/alert/release/IncidentReleaseTest.java`: T-5 같은 사건으로 묶인 두 경보 중 하나를 해제하면 둘 다 `RELEASED`, 해제 기록 두 건이 같은 `release_group_id`(data-model.md `alert_releases.release_group_id`)를 갖고, 묶이지 않은 경보는 하나만 해제된다

### Implementation for User Story 1

- [X] T015 [US1] `{main}/alert/release/AlertReleaseService.java`: 대상 경보와 같은 `incident_id`의 `ACTIVE` 경보를 잠그고 모두 `release(now)`, 경보마다 해제 기록과 단계 4개(`PENDING`)를 한 트랜잭션에서 만든다. 이미 `RELEASED`면 아무것도 만들지 않고 기존 묶음을 돌려준다(research 1, FR-006). 기록 값은 data-model.md `alert_releases.alert_id`, `alert_releases.release_group_id`, `alert_releases.released_by`, `alert_releases.reason`, `alert_releases.source`, `alert_releases.is_test`, `alert_releases.released_at`, `alert_releases.verify_after`, `alert_releases.purge_status`(`IN_PROGRESS`)를 따른다
- [X] T016 [US1] `{main}/alert/release/ReleasePurgeRunner.java`의 첫 시도 흐름을 만든다. 해제 커밋 뒤 등록된 단계 실행기를 차례로 부르고, 끝나면 성공 여부와 상관없이 경보마다 `AlertRealtimePublisher.publishAlertReleased`를 한 번 부른다. 통지 예외는 잡아 `alertId`와 예외 이름만 로그에 남긴다(research 3, FR-014)
- [X] T017 [US1] `{main}/alert/api/AdminReleaseController.java`와 `{main}/alert/api/dto/`의 `ReleaseRequest`, `ReleaseGroupResponse`, `ReleaseItemResponse`, `PurgeStepResponse`로 `POST /api/admin/alerts/{alertId}/release`를 만든다. 서비스 해제 → Runner 첫 시도 → 응답 순서([contracts/admin-release.md](./contracts/admin-release.md) 1장)
- [X] T018 [P] [US1] `../frontend/src/api/admin.js`의 기존 `releaseAlert(alertId)`(001 화면 때 만든 목, `PATCH`, 호출처 없음)를 `releaseAlert(alertId, reason)`로 바꿔 `POST /api/admin/alerts/{alertId}/release`를 부르게 하고, 목 `mockRelease`도 응답 모양([contracts/admin-release.md](./contracts/admin-release.md) 1장)에 맞춘다
- [X] T019 [P] [US1] `../frontend/src/components/admin/ReleaseConfirmDialog.vue`: 대상 요약(가린 이름, 지역, 발령 시각), 003 `GET /api/admin/alerts`의 `incidentId`로 센 "묶인 경보 N건도 함께 해제", 되돌릴 수 없음 안내, 근거 세 값 선택, 취소. 360px에서 가로 스크롤 없이, 누르는 영역 44px 이상(FR-001, FR-023)
- [X] T020 [US1] `../frontend/src/components/admin/ReleaseButton.vue`: 003 `ReleaseButtonSlot` 자리를 채워 확인 단계를 열고, 확정 뒤 결과(파기 상태 문구, data-model.md 4장)를 보여 준다. 실패 응답은 토스트로 알린다(T019 이후)
- [X] T021 [US1] `../frontend/src/views/admin/AdminDashboardView.vue`에서 `ReleaseButtonSlot`을 `ReleaseButton`으로 바꾸고, 해제 성공 뒤 관제 경보 목록을 다시 불러온다. 003 관제 화면 병합 뒤 그 파일 위에서 고친다(domain-calls.md 4장)

**Checkpoint**: 해제하면 시민 화면에서 사라지고 단말이 멈춘다. 파기는 아직 단계 실행기가 없어 진행되지 않는다

---

## Phase 4: User Story 2 - 원자료가 모든 도메인에서 끝까지 파기되고, 확인 뒤에만 완료로 보인다 (Priority: P1)

**Goal**: 네 도메인 파기, 확인 파기, 재시도, 재시작 뒤 이어서 진행, 관리자 다시 시도

**Independent Test**: 사진 삭제가 실패하게 만든 뒤 해제해 "파기 재시도 필요"를 보고, 원인을 없애고 다시 시도해 "해제 완료"가 되는지 본다(quickstart 재현 2)

### Tests for User Story 2 ⚠️

- [X] T022 [P] [US2] `{test}/alert/release/AlertPurgeServiceTest.java`: 해제된 경보의 사진 파일, `missing_persons`, `appearances`가 지워지고 `alerts` 원자료 열이 비며 `coord_precision`이 `NONE`이다. 사진이 이미 없으면 성공, 삭제 실패면 예외이고 DB는 그대로다
- [X] T023 [P] [US2] `{test}/alert/release/ReleasePurgeFlowTest.java`: T-4 실패하는 단계 실행기를 끼우면 `RETRY_NEEDED`이고 완료로 표시되지 않는다. 실패 원인을 없애고 다시 돌리면 `VERIFYING`, `verify_after`가 지난 뒤 확인 파기에서 0건이면 `COMPLETED`. 새 Runner 인스턴스(재시작 흉내)가 미완료 해제를 이어서 끝낸다. 통지 발행이 예외를 던져도 단계 결과 저장과 완료 판정이 그대로 진행된다(FR-014)
- [X] T024 [P] [US2] `{test}/alert/release/ReleaseIdempotencyTest.java`: T-3 같은 경보를 두 번 해제하면 두 번째 응답이 `alreadyReleased: true`이고 해제 기록은 한 건, 단계 건수는 늘지 않는다. 두 요청을 동시에 보내도 기록은 한 건이다

### Implementation for User Story 2

- [X] T025 [US2] `{main}/alert/release/AlertPurgeService.java`: 사진 파일 삭제 → 같은 트랜잭션에서 `missing_persons` 삭제(`appearances`는 CASCADE) → T009 메서드로 `alerts` 원자료 비우기(research 4). 지운 건수를 `StepResult`로 돌려준다
- [X] T026 [P] [US2] `{main}/alert/release/step/AlertPurgeStepExecutor.java`: `AlertPurgeService`를 부른다. `detail`은 `photos=,persons=,appearances=` 꼴(data-model.md `release_purge_steps.detail`)
- [X] T027 [P] [US2] `{main}/alert/release/step/SearchPurgeStepExecutor.java`: 002 `SearchPurgeService.purgeByAlertId`를 부르고 결과를 합친다(domain-calls.md 1장)
- [X] T028 [P] [US2] `{main}/alert/release/step/DensityPurgeStepExecutor.java`: 004 `SearchDensityPurgeService.purgeByAlertId`를 부르고 결과를 합친다(domain-calls.md 1장)
- [X] T029 [P] [US2] `{main}/alert/release/step/ReportPurgeStepExecutor.java`: 004 `ReportPurgeService.purgeByAlertId`를 부르고 결과를 합친다(domain-calls.md 1장)
- [X] T030 [US2] `{main}/alert/release/ReleasePurgeRunner.java`를 완성한다. 해제 행을 `FOR UPDATE SKIP LOCKED`로 잡고, `PENDING`/`FAILED` 단계를 ALERT, SEARCH, DENSITY, REPORT 순으로 부르며 단계마다 따로 커밋한다(data-model.md `release_purge_steps.status`, `release_purge_steps.deleted_count`, `release_purge_steps.attempts`, `release_purge_steps.last_attempt_at`, `release_purge_steps.last_error`). 해제 상태 전이, 재시도 간격(30초, 1분, 2분, 5분 상한), 확인 파기와 완료 판정은 research 2, data-model.md 3장과 `alert_releases.purge_status`, `alert_releases.next_attempt_at`, `alert_releases.verify_after`, `alert_releases.completed_at`을 따른다(T026~T029 이후)
- [X] T031 [US2] `{main}/alert/release/ReleasePurgeScheduler.java`: `ondongne.release.scheduler-enabled`일 때 `retry-interval`마다 미완료 해제를 골라 Runner를 부른다
- [X] T032 [US2] `{main}/alert/api/AdminReleaseController.java`에 `POST /api/admin/releases/{releaseId}/retry`를 더한다. 완료면 `409 RELEASE_ALREADY_COMPLETED`, 없으면 404([contracts/admin-release.md](./contracts/admin-release.md) 2장)
- [X] T033 [P] [US2] `../frontend/src/api/admin.js`에 `retryRelease(releaseId)`를 더하고, `../frontend/src/components/admin/ReleaseButton.vue` 결과 표시에 "파기 재시도 필요"와 남은 도메인, 다시 시도 버튼을 더한다

**Checkpoint**: 해제하면 네 도메인이 파기되고, 실패해도 재시도로 끝까지 가며, 확인 뒤에만 "해제 완료"가 된다

---

## Phase 5: User Story 3 - 늦게 도착한 요청과 재접속이 정보를 되살리지 않는다 (Priority: P1)

**Goal**: 해제 경합에서 어떤 늦은 쓰기도 해제된 데이터를 되살리지 않는다

**Independent Test**: 비행기 모드로 위치를 쌓아 두고 해제한 뒤 재전송해 거부되고, "해제 완료"에 이르는지 본다(quickstart 재현 3)

### Tests for User Story 3 ⚠️

- [X] T034 [P] [US3] `{test}/alert/release/ReleaseRaceTest.java`: T-2 해제 뒤 수색 시작이 `404 ALERT_NOT_FOUND`(002 contracts/searches.md), 위치 전송, 수색 종료, 제보 등록이 `409 ALERT_RELEASED`다. T-6 (1) 해제 뒤 도착한 착의 추출 결과는 저장되지 않고, 목격 장소와 좌표도 다시 채워지지 않는다(003 T061). (2) 같은 출처 레코드 번호로 다시 수집해도 경보가 `ACTIVE`로 되살아나지 않는다(003 upsert). (3) 첫 파기 뒤 커밋된 위치 기록은 확인 파기가 지우고, 그 주기에는 `COMPLETED`가 되지 않는다. (4) 해제 뒤 공개 실시간 연결은 즉시 `ALERT_RELEASED`를 받는다. (5) 동기화 실패, 안전Dream 2회 연속 누락, 표시 기한 만료, "발견 시 112 신고" 문구가 든 긴급재난문자를 수집해도 경보는 `ACTIVE`이고 해제 기록이 0건이다(FR-004, FR-005, SC-004)

### Implementation for User Story 3

- [X] T035 [US3] `{main}/alert/application/AppearanceExtractionService.java`: 결과 저장 트랜잭션에서 `alerts` 행을 `FOR UPDATE`로 다시 읽어 `RELEASED`면 저장하지 않고 `skipped_released`로 로그를 남긴다(research 5). 착의와 함께 실종자 항목·목격 장소 채우기(`fillPerson`)도 하지 않고, 003 T061의 `LastSeenPlaceFilledEvent`(목격 장소로 좌표 다시 찾기)도 보내지 않는다

**Checkpoint**: 늦은 요청과 재접속 경합이 모두 막힌다

---

## Phase 6: User Story 4 - 관리자가 파기 감사 이력을 개인정보 없이 확인한다 (Priority: P2)

**Goal**: 해제 이력 API와 관제 화면 패널, 금지 정보 0건

**Independent Test**: 해제 이력 패널과 API 응답, 서버 로그에 이름, 원문, 주소, 좌표, 사진 파일명이 없는지 본다(quickstart 재현 6)

### Tests for User Story 4 ⚠️

- [X] T036 [P] [US4] `{test}/alert/release/ReleaseHistoryApiTest.java`: `GET /api/admin/releases`가 최근 순, `page`/`size`(최대 100), `purgeStatus` 필터를 지키고 비로그인 401, 시민 403([contracts/admin-release.md](./contracts/admin-release.md) 3장)
- [X] T037 [P] [US4] `{test}/alert/release/ReleaseAuditPrivacyTest.java`: T-8 해제 한 건을 끝까지 진행한 뒤 `alert_releases`, `release_purge_steps` 행, 이력 API 응답, 캡처한 로그 출력에 시드의 가린 이름, 원문 일부, 장소 문자열, 좌표 문자열, 사진 파일명이 0건이다

### Implementation for User Story 4

- [X] T038 [US4] `{main}/alert/api/AdminReleaseController.java`에 `GET /api/admin/releases`와 `{main}/alert/api/dto/ReleaseHistoryResponse`를 더한다. `releasedBy`는 관리자 번호만 준다
- [X] T039 [US4] `{main}/alert/release/` 패키지의 로그 줄을 점검해 경보 번호, 해제 번호, 도메인, 건수, 상태, 예외 이름만 남기도록 고친다(research 8)
- [X] T040 [P] [US4] `../frontend/src/api/admin.js`에 `listReleases({ page, size, purgeStatus })`를 더한다
- [X] T041 [US4] `../frontend/src/components/admin/ReleaseHistoryPanel.vue`: 최근 해제 목록, TEST 표시, 근거, 파기 상태 문구(data-model.md 4장), 실패 도메인, 다시 시도 버튼(T033 함수), 더 보기. 360px, 44px(FR-020, FR-023)
- [X] T042 [US4] `../frontend/src/views/admin/AdminDashboardView.vue`에 `ReleaseHistoryPanel`을 끼우고, 해제나 다시 시도 뒤 패널을 다시 불러온다

**Checkpoint**: 관리자가 이력을 보고 다시 시도할 수 있고, 금지 정보가 없다

---

## Phase 7: User Story 5 - 시연용 TEST 경보를 해제하고 리허설을 반복한다 (Priority: P2)

**Goal**: TEST 경보 해제와 시드 다시 만들기를 이어서 반복할 수 있다(코드 변경 없음, research 10)

**Independent Test**: quickstart 재현 5를 3회 연속 반복한다(SC-009)

- [X] T043 [US5] quickstart 재현 5를 3회 반복해 매번 "해제 완료" 뒤 시드 다시 만들기가 새 경보 번호를 만들고, 이전 경보의 수색, 밀집도, 제보가 새 경보에 0건 보이는지 확인하고 결과(경보 번호, 건수만)를 MR에 적는다([quickstart.md](./quickstart.md))

**Checkpoint**: 리허설을 반복할 수 있다

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: 전체 확인과 상대 검증

- [X] T044 `../backend`에서 `./gradlew test` 전체, `../frontend`에서 `npm run lint`와 `npm run build`를 돌려 모두 통과하는지 확인한다
- [X] T045 [P] 360px 모바일에서 해제 버튼, 확인 단계, 결과 표시, 이력 패널이 가로 스크롤과 겹침 없이 쓰이는지 확인하고 화면 캡처를 MR에 남긴다(FR-023, SC-008)
- [X] T046 B가 다른 기기에서 quickstart 재현 1~6을 진행하고 결과를 MR 댓글로 남긴다(헌법 IV). 검토 전에는 이 작업을 체크하지 않는다
- [X] T047 artifact에서 `python tools/check_lock.py`를 돌리고, 끝난 작업만 이 파일에 체크한다

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001이 통과해야 시작한다(003 base, 004 backend!14 병합)
- **Foundational (Phase 2)**: Setup 뒤. 모든 스토리를 막는다
- **US1 (Phase 3)**: Foundational 뒤
- **US2 (Phase 4)**: US1의 T015~T017(해제 확정과 Runner 첫 시도) 뒤. 화면 T033은 T020 뒤
- **US3 (Phase 5)**: US2의 T030(확인 파기) 뒤. T034 (3)이 확인 파기를 쓴다
- **US4 (Phase 6)**: Foundational 뒤 서버는 시작할 수 있지만, T037은 US2의 파기 흐름이 있어야 끝까지 돈다. 화면 T041은 T033 뒤
- **US5 (Phase 7)**: US1, US2 뒤
- **Polish (Phase 8)**: 원하는 스토리가 모두 끝난 뒤

### Within Each User Story

- 테스트를 먼저 쓰고 실패를 확인한다
- 도메인과 저장소 → 서비스 → API → 화면
- 같은 파일(`AdminReleaseController.java`, `ReleasePurgeRunner.java`, `admin.js`, `ReleaseButton.vue`, `AdminDashboardView.vue`)을 고치는 작업은 차례로 한다

### Parallel Opportunities

- Phase 2의 T004, T007, T008, T009, T010, T011은 서로 다른 파일이라 동시에 할 수 있다
- 각 스토리의 테스트 작업은 [P]로 동시에 쓸 수 있다
- US2의 단계 실행기 T026~T029는 동시에 할 수 있다
- 화면의 `admin.js` 함수 추가(T018, T040)와 부품 작업(T019)은 서버 작업과 동시에 할 수 있다

---

## Parallel Example: User Story 2

```text
# 테스트 세 개를 함께 쓴다
Task: "T022 AlertPurgeServiceTest in {test}/alert/release/AlertPurgeServiceTest.java"
Task: "T023 ReleasePurgeFlowTest in {test}/alert/release/ReleasePurgeFlowTest.java"
Task: "T024 ReleaseIdempotencyTest in {test}/alert/release/ReleaseIdempotencyTest.java"

# 단계 실행기 네 개를 함께 만든다
Task: "T026 AlertPurgeStepExecutor in {main}/alert/release/step/AlertPurgeStepExecutor.java"
Task: "T027 SearchPurgeStepExecutor in {main}/alert/release/step/SearchPurgeStepExecutor.java"
Task: "T028 DensityPurgeStepExecutor in {main}/alert/release/step/DensityPurgeStepExecutor.java"
Task: "T029 ReportPurgeStepExecutor in {main}/alert/release/step/ReportPurgeStepExecutor.java"
```

---

## Implementation Strategy

### MVP First

US1만으로는 화면에서 사라지기만 하고 원자료가 남는다. 헌법 III을 지키려면 **US1 + US2 + US3을 한 묶음의 MVP**로 본다.

1. Phase 1, 2를 끝낸다(`feature/005-base`)
2. US1 → US2 → US3을 차례로 끝내고 T-1~T-6을 통과시킨다
3. **멈추고 확인**: quickstart 재현 1~4
4. 그다음 US4(이력과 금지 정보), US5(리허설 반복)를 더한다

### Incremental Delivery

1. base MR: 마이그레이션, 도메인, 저장소, 001 보조 기능
2. US1 + US2 서버 MR, 화면 MR(서로를 적는다)
3. US3 서버 MR
4. US4 서버 MR, 화면 MR
5. US5 재현 기록과 B 검증

---

## Notes

- [P] 작업은 다른 파일이고 끝나지 않은 작업에 의존하지 않는다
- 사용자 요청 없이 커밋, 병합, 푸시하지 않는다(AGENTS.md)
- B의 검토 전에는 승인이나 완료를 기록하지 않는다(T046)

---

## Phase 9: Convergence

- [X] T048 재시도를 거쳐 완료된 해제도 해제 이력 API와 `ReleaseHistoryPanel.vue`에서 실패했던 도메인을 이름으로 보이게 한다. 지금은 단계가 성공하면 `ReleasePurgeStep`이 `last_error`를 비우고, 패널은 도메인별 "시도 n회"만 보여 준다. 확인 파기도 시도 1회로 세므로 횟수만으로는 어느 도메인이 실패했는지 알 수 없다. 도메인별 실패 횟수(또는 실패 여부)를 남겨 `contracts/admin-release.md` 3장과 `data-model.md`에 더하고, 금지 정보 없이 보여 준다. per US4/AC2, FR-018 (partial)
- [X] T049 [US4] `../frontend/src/components/admin/ReleaseHistoryPanel.vue`가 목록에 진행 중(`IN_PROGRESS`)이나 확인 중(`VERIFYING`)인 해제가 있을 때만 12초마다 해제 이력을 다시 조회하고, 모두 끝나면 멈추게 한다. 지금은 새로 고쳐야 "파기 확인 중"이 "해제 완료"로 바뀐다. 펼친 쪽은 유지하고, 조회에 실패하면 보던 목록을 그대로 둔다. `AdminDashboardView.vue`의 해제 결과 표시도 같은 상태로 맞춘다. 구현은 frontend!37이고, B가 재현한 뒤 체크한다 per US4, FR-018, FR-020 (partial)

## Phase 10: Convergence

- [X] T050 `quickstart.md`의 재현 1, 2, 4, 5를 삭제 영수증과 운영 도구가 있는 지금 화면에 맞추고, 최종 완료 전에는 모두 지웠다고 말하지 않는 것과 영수증에 이름, 장소, 좌표가 없는 것을 확인 절차에 넣는다 per FR-021a, Constitution IV (partial)
