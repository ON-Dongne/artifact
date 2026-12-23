---

description: "003 공공 실종경보 자동 수집과 관제 화면 작업 목록"
---

# Tasks: 공공 실종경보 자동 수집과 관제 화면

**Input**: Design documents from `/specs/003-public-alert-sync/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: spec "확인 방법"이 요청한 서버 자동 테스트 T-4~T-9만 만든다([quickstart.md](./quickstart.md) 자동 테스트 표). 검증 전 경보의 제보·공개 밀집도·공개 실시간 거부와 숨긴 경보의 새 수색 거부는 차단을 반영하는 B의 002·004 짝 MR에 테스트를 둔다(T039, T059). 화면 동작은 quickstart 재현 절차로 상대(B)가 확인한다.

**Organization**: 사용자 스토리별로 묶는다. 각 스토리는 따로 구현하고 따로 확인할 수 있다.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 동시에 해도 된다(다른 파일, 끝나지 않은 작업에 의존하지 않음)
- **[Story]**: 해당 사용자 스토리(US1~US5)
- 설명에 정확한 파일 경로를 적는다

## Path Conventions

- 코드는 artifact가 아닌 같은 부모 폴더의 두 저장소에 있다(plan.md Structure Decision). artifact 안에 `frontend/`, `backend/` 폴더를 만들지 않는다.
- 서버: `../backend/` · Java 패키지 경로 `../backend/src/main/java/com/ondongne/`. 003 수집 코드는 `alert/sync/`, 관제는 `admin/`
- 화면: `../frontend/src/`
- 브랜치와 MR: Phase 1·2는 `feature/003-base`, 스토리마다 `feature/003-us1`… 서버와 화면이 같이 바뀌면 두 MR이 서로를 적는다.
- `../frontend/src/api/client.js`, 레이아웃, 라우터 가드, 002 수색 코드, 004 코드와 부품은 B 소유라 고치지 않는다(research 6절). B가 고칠 것은 MR에 짝 작업으로 적는다.
- 키 값은 코드·MR·대화·로그에 적지 않는다.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 키 이름, 설정, 실제 응답 확인. 공공 API 필드는 추측하지 않고 첫 응답으로 확정한다(research 1-1).

- [X] T001 `../backend/.env.example`의 003 주석 줄(`SAFETYDATA_SERVICE_KEY`, `SAFE182_ESNTL_ID`, `SAFE182_AUTH_KEY`)을 실제 키 이름 줄로 바꾸고 `KAKAO_REST_API_KEY`를 더한다. 값은 비워 둔다
- [X] T002 [P] `../backend/src/main/resources/application.yml`에 `ondongne.sync.enabled`(기본 `true`), `ondongne.sync.disaster-sms.interval`(2분), `ondongne.sync.safe182.interval`(10분), 연결 3초·응답 10초 제한, 키 4개(`${...:}` 빈 값 허용)를 더하고, 테스트 프로필에서 `ondongne.sync.enabled=false`로 둔다 (research 1-2, 1-3)
- [X] T003 서버 `.env`의 키로 긴급재난문자·안전Dream·카카오 주소 검색을 한 번씩 호출해 요청 파라미터, 응답 필드명, 결과 코드, 페이지 방식, 하루 호출 한도를 확인하고 [contracts/public-sources.md](./contracts/public-sources.md)의 `?` 칸을 채운다. 예시 값은 가린다. 키 승인이 안 된 출처는 사유를 적고 `?`를 남긴다 (research 1-1, 1-2, 1-3)
- [X] T004 [P] T003의 실제 응답 모양에서 값만 가려 고정 파일을 만든다: `../backend/src/test/resources/sync/disaster-sms-missing.json`(실종경보 1건 + 다른 재난문자 1건), `disaster-sms-empty.json`(0건), `safe182-one.json`(1건, 사진은 본문 안 base64), `safe182-empty.json`. 키 승인 전이면 contracts에 적은 모양으로 만들고 확정 뒤 바꾼다

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 데이터 변경, 001 조회 필터, 호출 기록·출처 상태 기반. `feature/003-base` MR로 묶는다.

**⚠️ CRITICAL**: 이 단계가 끝나야 사용자 스토리를 시작할 수 있다

### 데이터

- [X] T005 `../backend/src/main/resources/db/migration/alert/V202612221000__public_alert_sync.sql`을 만든다. data-model.md 1절의 `alerts.source` CHECK 값, `alerts.last_seen_lat`·`alerts.last_seen_lng`·`alerts.last_seen_addr` NOT NULL 해제와 좌표 짝 CHECK, 새 열 `alerts.msg_sn`, `alerts.safe182_id`, `alerts.visibility`, `alerts.coord_precision`, `alerts.miss_count`, `alerts.last_seen_in_source_at`, `alerts.expires_at`, `alerts.incident_id`, 인덱스와 유일 제약, `missing_persons.missing_at` NOT NULL 해제, 2절의 `incidents`, `source_states`(두 행 미리 넣기), `sync_calls` 테이블. 001 마이그레이션 파일은 고치지 않는다
- [X] T006 [P] `../backend/src/main/java/com/ondongne/alert/domain/AlertSource.java`에 `DISASTER_SMS`, `SAFE182`를 더하고, 같은 폴더에 `AlertVisibility.java`(data-model.md `alerts.visibility` 값), `CoordPrecision.java`(data-model.md `alerts.coord_precision` 값)를 만든다
- [X] T007 `../backend/src/main/java/com/ondongne/alert/domain/Alert.java`에 T005의 새 열(data-model.md `alerts.msg_sn`, `alerts.safe182_id`, `alerts.visibility`, `alerts.coord_precision`, `alerts.miss_count`, `alerts.last_seen_in_source_at`, `alerts.expires_at`, `alerts.incident_id`)을 매핑하고 수집 경보용 생성 메서드(`collected(...)`)를 더한다. 좌표·장소 nullable(data-model.md `alerts.last_seen_lat`, `alerts.last_seen_lng`, `alerts.last_seen_addr`). `MissingPerson.java`의 `missing_at`도 nullable(data-model.md `missing_persons.missing_at`)
- [X] T008 [P] `../backend/src/main/java/com/ondongne/alert/domain/`에 `Incident.java`(data-model.md `incidents.incident_id`, `incidents.linked_by`, `incidents.linked_admin_id`, `incidents.created_at`), `SourceState.java`(data-model.md `source_states.source`, `source_states.verified`, `source_states.verified_at`, `source_states.verified_by`, `source_states.unverified_reason`, `source_states.last_call_at`, `source_states.last_result`, `source_states.last_success_at`, `source_states.consecutive_failures`), `SyncCall.java`(data-model.md `sync_calls.call_id`, `sync_calls.source`, `sync_calls.started_at`, `sync_calls.finished_at`, `sync_calls.result`, `sync_calls.source_code`와 건수 열 7개)와 각 Repository를 만든다. `SyncCall`에는 실명·좌표·원문 열이 없다

### 001 조회 수정 (C3 변경 계약)

- [X] T009 `../backend/src/main/java/com/ondongne/alert/application/AlertQueryService.java`의 목록을 `ACTIVE`·`PUBLIC`만, 반경 조회는 `coord_precision <> NONE`만, 상세·사진은 `ACTIVE`이고 `PENDING_REVIEW`가 아닌 것만으로 바꾸고, `isJoinable(long alertId)`와 `isCitizenVisible(long alertId)`를 더한다. 두 메서드의 조건은 contracts/alerts-delta.md 3절 표를 따르고(data-model.md `alerts.visibility`), 상세·사진 필터는 `isCitizenVisible`과 같은 조건으로 맞춘다. `isActive`, `isReleased`는 그대로 둔다 ([contracts/alerts-delta.md](./contracts/alerts-delta.md) 1~3절, research 3-1·3-2, FR-005a)
- [X] T010 `../backend/src/main/java/com/ondongne/alert/api/dto/AlertSummaryResponse.java`, `AlertDetailResponse.java`에 `sources`, `coordPrecision`, `joinable`(상세)를 더하고, 좌표·장소·거리·`missingAt`의 `null`을 허용하며, `sourceLabel`에 두 출처 이름을 더한다 (contracts/alerts-delta.md)
- [X] T011 [P] `../frontend/src/mocks/alerts.js`의 목 데이터(`VITE_USE_MOCK=true`, `src/api/alerts.js`가 불러 씀)에 `sources`, `coordPrecision`, `joinable` 필드와 수집 경보 예시 1건을 더한다

### 호출 기록과 출처 상태

- [X] T012 `../backend/src/main/java/com/ondongne/alert/sync/SyncCallRecorder.java`(호출 시작·끝, 결과 분류는 [contracts/public-sources.md](./contracts/public-sources.md) 4절, 건수는 data-model.md `sync_calls.received_count`, `sync_calls.matched_count`, `sync_calls.created_count`, `sync_calls.updated_count`, `sync_calls.skipped_released_count`, `sync_calls.missed_count`, `sync_calls.skipped_invalid_count`)와 `SourceStateService.java`(마지막 호출·성공 시각, 연속 실패 횟수, 미검증 사유 갱신)를 만든다
- [X] T013 [P] `../backend/src/main/java/com/ondongne/alert/sync/infra/SyncHttpClients.java`에 연결 3초·응답 10초 제한 `RestClient`를 출처별로 만들고, 요청 로그에서 키 파라미터를 가린다 (research 5절)
- [X] T014 `../backend/src/main/java/com/ondongne/alert/sync/SyncScheduler.java`와 `@EnableScheduling` 설정을 만든다. 두 출처를 서로 다른 작업으로 돌려 한쪽 실패가 다른 쪽을 막지 않게 하고(FR-012), `ondongne.sync.enabled=false`면 돌지 않는다. 수집기 호출 자리는 US1에서 채운다

### 테스트 기반

- [X] T015 [P] `../backend/src/test/java/com/ondongne/alert/sync/SyncTestSupport.java`에 Testcontainers PostgreSQL, `MockRestServiceServer`로 고정 파일(T004)을 돌려주는 도우미, 수색 기록을 직접 넣는 도우미(002 테이블에 행 추가)를 만든다
- [X] T058 [P] `../backend/src/test/java/com/ondongne/alert/application/CitizenVisibilityRuleTest.java`(T-9): `PUBLIC`, `PENDING_REVIEW`, `HIDDEN_MISSING`, `HIDDEN_EXPIRED`, `RELEASED`, 없는 번호마다 `isActive`, `isCitizenVisible`, `isJoinable`이 contracts/alerts-delta.md 3절 표대로 나오고, `PENDING_REVIEW` 경보의 상세·사진 응답이 없는 번호와 같은 `404 ALERT_NOT_FOUND`인지 확인한다. T009보다 먼저 쓰고 실패를 확인한다 (FR-005a, FR-018a)

**Checkpoint**: `./gradlew test`에서 기존 테스트가 전부 통과하고 T-9가 통과하며, 마이그레이션 후 001 시드·모의 경보가 그대로 목록에 나온다. `feature/003-base`로 병합하고 B에게 `isJoinable`·`isCitizenVisible` 계약을 알린다.

---

## Phase 3: User Story 1 - 실제 실종경보가 시민 화면에 올라온다 (Priority: P1) 🎯 MVP

**Goal**: 두 출처의 실종경보를 받아 001 경보로 등록하고, 검증된 출처면 시민 화면에 출처와 함께 보인다.

**Independent Test**: 검증된 출처 상태에서 고정 응답 1건으로 수집을 한 번 돌리면 시민 목록·상세에 출처가 표시된 경보가 나오고 TEST 표시가 없다. 미검증이면 시민 화면에 없다.

### 테스트 (T-6)

- [X] T016 [P] [US1] `../backend/src/test/java/com/ondongne/alert/sync/CollectedAlertSeparationTest.java`(T-6): 수집이 TEST 경보를 만들거나 고치지 않고 누락 계산에서도 빼며, 응답의 `source`·`isTest`·`sources`가 맞는지, 미검증 출처 경보가 시민 목록·상세에 없는지 확인한다. 같은 테스트에서 FR-003 문자 가려내기(실종+동반 낱말, 찾습니다+나이 표기, 둘 다 아닌 `기타` 문자와 실종 예방 안내는 제외)와 FR-002a 안전Dream 등록 범위(발생 7일 이내만 새로 등록, 8일 전 건은 등록 안 함)도 확인한다. 먼저 실패를 확인한다

### 서버

- [X] T017 [P] [US1] `../backend/src/main/java/com/ondongne/alert/sync/infra/DisasterSmsClient.java`와 응답 DTO를 T003에서 확정한 필드로 만든다. `crtDt`로 오늘 날짜(자정 직후에는 어제도)를 받고 `CRT_DT`가 직전 성공 조회 시각 이후인 것만 넘긴다. `RCPTN_RGN_NM`은 앞뒤 공백을 지운다 (contracts/public-sources.md 1절)
- [X] T018 [P] [US1] `../backend/src/main/java/com/ondongne/alert/sync/infra/Safe182Client.java`와 응답 DTO를 T003에서 확정한 필드로 만든다(POST 폼, `rowSize=100`, `detailDate1`=오늘-8일, `detailDate2`=오늘). 결과 코드 `80`(일일 한도 초과)·`99`는 출처 오류로 돌려준다. 7일 등록 범위 거르기는 수집기(T023)가 한다. 페이지가 있으면 끝까지 읽고, 한 페이지라도 실패하면 그 호출 전체를 실패로 기록해 누락을 세지 않게 한다 (contracts/public-sources.md 2절, research 3-4)
- [X] T019 [P] [US1] `../backend/src/main/java/com/ondongne/alert/sync/MissingAlertFilter.java`: 재난 종류 값(`DST_SE_NM`)은 쓰지 않고 본문만 본다. "실종"과 함께 "찾습니다"·"배회"·"목격"·"연락" 중 하나가 있거나, "찾습니다"와 나이 표기(`\d{1,3}\s*세`)가 함께 있는 문자만 고른다 (research 1-4, FR-003)
- [X] T020 [P] [US1] `../backend/src/main/java/com/ondongne/alert/sync/NameMasker.java`: 실명을 저장 전에 가린다(김○○, 두 글자 이름은 김○) (data-model.md `missing_persons.name_masked`)
- [X] T021 [P] [US1] `../backend/src/main/java/com/ondongne/alert/sync/infra/PhotoFetcher.java`: 안전Dream 응답의 `tknphotoFile`(base64 JPEG)을 디코드해, 디코드한 바이트가 5MB 이하이고 JPEG·PNG 시작 표식이 맞을 때만 001 `LocalPhotoStorage`에 저장하고 상대 경로만 돌려준다. 비었거나 깨졌거나 제한을 넘으면 비워 두고 다음 수집에서 다시 확인한다. 이미지 데이터는 로그·호출 기록에 남기지 않는다 (research 2-1, data-model.md `missing_persons.photo_path`)
- [X] T022 [US1] `../backend/src/main/java/com/ondongne/alert/sync/CollectedAlertUpserter.java`: 출처 안 유일 키(data-model.md `alerts.msg_sn`, `alerts.safe182_id`)로 새로 만들거나 고친다. 새 경보의 `visibility`는 출처가 검증됐으면 `PUBLIC`, 아니면 `PENDING_REVIEW`(data-model.md `alerts.visibility`). 유일 키(data-model.md `alerts.msg_sn` 또는 `alerts.safe182_id`)나 원문이 없는 건은 등록하지 않고 data-model.md `sync_calls.skipped_invalid_count`를 올린다. 원문은 1000자로 자르고 발송·실종 지역은 data-model.md `alerts.region_name`에 넣는다. 착의 추출(001 `AppearanceExtractionService`)을 새 경보마다 한 번 부른다 (research 1-5, 2-4, FR-004·005·007)
- [X] T023 [US1] `../backend/src/main/java/com/ondongne/alert/sync/DisasterSmsCollector.java`, `Safe182Collector.java`: 클라이언트 호출 → 실종경보 가려내기(문자는 T019, 안전Dream은 발생일 `occrde`가 7일 이내인 건만 새로 등록하고 이미 등록된 건은 기한이 지나도 갱신) → upsert → 호출 기록(T012). 새 경보의 data-model.md `alerts.expires_at`은 안전Dream이 발생일 00:00 KST+7일, 긴급재난문자가 발송 시각+7일이다(research 3-4, FR-002a). 키가 없으면 `SKIPPED_NO_KEY`만 남긴다. 응답의 실종경보는 건별로 처리하고 한 건의 실패는 그 건만 건너뛰고 기록한다. T014 스케줄러에 연결한다
- [X] T024 [US1] 001 착의 추출 요청에 `lastSeenPlace`, `nameMasked`, `gender`, `age`를 더하고 원문 대조 규칙을 [contracts/appearance-extraction-delta.md](./contracts/appearance-extraction-delta.md) 1·2절대로 넣는다. 긴급재난문자는 대조를 통과한 값을 data-model.md `missing_persons.name_masked`, `missing_persons.gender`, `missing_persons.age`에 저장하고(이름은 T020을 한 번 더 거침), 장소가 없으면 장소 미상으로 둔다. 안전Dream은 출처 필드가 비어 있는 항목만 추출 값으로 채운다. TEST 모의 발령은 새 항목을 저장하지 않는다(같은 계약 3절). 파일: `../backend/src/main/java/com/ondongne/alert/infra/OpenAiAppearanceExtractor.java`, `../backend/src/main/java/com/ondongne/alert/domain/AppearanceValidator.java` (research 2-3). 001 테스트 `OpenAiAppearanceExtractorTest`, `AppearanceValidatorTest`가 그대로 통과하는지 확인한다. 001 계약 문서는 고치지 않는다. 좌표 변환은 US5에서 붙인다

### 화면

- [X] T025 [P] [US1] `../frontend/src/components/alert/AlertCard.vue`에 출처 배지(긴급재난문자, 안전Dream, 둘 다)를 더한다. TEST 배지와 겹치지 않게 하고 360px에서 넘치지 않게 한다
- [X] T026 [US1] `../frontend/src/views/AlertDetailView.vue`에 `sourceLabel`과 `missingAt` 미상 표시를 더하고, `joinable`이 `false`면 수색 참여 버튼 자리에 "현재 새 참여를 받지 않는 경보" 안내를 보여 준다(버튼 컴포넌트는 B 것, 끄는 값만 넘긴다). 숨긴 경보에서도 제보·112 버튼은 그대로 둔다. 안전Dream 경보면 "자료 출처: 경찰청"을 표시한다 (FR-005, FR-018a)

### B 짝 작업

- [X] T059 [US1] (B 반영: backend!14 `ReportService`·`DensityQueryService`·`PublicAlertWebSocketHandler`가 `isCitizenVisible`을 쓰고, `CitizenAlertBoundaryIntegrationTest`로 검증 전 경보가 없는 경보와 같은 응답·close 4404임을 확인. 테스트 102건 통과) 004 시민 쪽 입구 세 곳(`ReportService` 제보 등록, `DensityQueryService` 공개 밀집도, `PublicAlertWebSocketHandler` 공개 실시간 연결)이 `isActive` 대신 `isCitizenVisible`을 쓰고, 검증 전 경보에 없는 경보 번호와 같은 응답을 주도록 B에게 요청하는 내용을 003 서버 MR 본문에 적는다. 같은 MR에 거부를 확인하는 서버 자동 테스트를 두도록 요청하고, B의 반영 MR 번호와 테스트 결과를 받아 적는다(코드와 테스트는 B가 고친다). `isReleased` 자가 파기 경로는 그대로 둔다. 파일: 003 backend MR 본문 (contracts/alerts-delta.md 3절, FR-005a, FR-018a)

**Checkpoint**: T-6이 통과한다. 검증된 출처로 고정 응답을 돌리면 휴대폰 홈과 상세에 출처 배지가 보인다. B의 `isCitizenVisible` 반영 MR(T059)이 병합되기 전에는 FR-005a를 완료로 적지 않는다. 반영 후 검증 전 경보 번호로 제보, 공개 밀집도, 공개 실시간 연결을 시도하면 없는 경보와 같은 응답을 받는다.

---

## Phase 4: User Story 2 - 호출마다 기록이 남고 출처별 검증 여부가 보인다 (Priority: P1)

**Goal**: 모든 호출이 비식별 기록으로 남고, 관리자가 첫 실데이터 변환을 확인해야 출처가 검증된다.

**Independent Test**: 0건, 오류, 실종경보 1건 응답을 차례로 받으면 호출 기록 세 줄이 남고, 출처는 관리자가 변환을 확인한 때 검증됨이 된다.

### 테스트 (T-5)

- [X] T027 [P] [US2] `../backend/src/test/java/com/ondongne/alert/sync/SyncCallRecordTest.java`(T-5): 정상 0건은 `OK_EMPTY` 한 행, 키 없음은 `SKIPPED_NO_KEY`, 오류는 `HTTP_ERROR`·`TIMEOUT`·`PARSE_ERROR`와 연속 실패 증가, 기록 행에 실명·좌표·원문이 없음을 확인한다. 먼저 실패를 확인한다

### 서버

- [X] T028 [US2] `../backend/src/main/java/com/ondongne/alert/sync/SourceStateService.java`에 미검증 사유 갱신(data-model.md `source_states.unverified_reason`: 키 없음 `KEY_PENDING`, 401·403 `KEY_INVALID`, 연속 실패 3회 `SOURCE_DOWN`, 실종경보 없음 `NO_DATA_YET`)과 `verify(source, alertId, result, adminId)`를 더한다. `CORRECT`면 `source_states.verified`, `source_states.verified_at`, `source_states.verified_by`를 채우고 그 출처의 `PENDING_REVIEW` 경보를 `PUBLIC`으로(data-model.md `alerts.expires_at`이 이미 지난 건은 `HIDDEN_EXPIRED`로), `WRONG`이면 `MAPPING_WRONG` (research 4절, FR-010·011)
- [X] T029 [US2] `../backend/src/main/java/com/ondongne/admin/api/AdminSyncController.java`에 `POST /api/admin/sync/sources/{source}/verify`를 만든다. 응답·오류는 [contracts/admin-sync.md](./contracts/admin-sync.md) 3절, `no-store`
- [X] T030 [P] [US2] `../backend/src/main/java/com/ondongne/alert/sync/SyncCallCleanup.java`: 30일 지난 `sync_calls` 행을 하루 한 번 지운다 (research 5절)
- [X] T031 [P] [US2] 수집 코드의 로그를 점검한다: `../backend/src/main/java/com/ondongne/alert/sync/` 아래 모든 로그가 출처·결과·건수·경보 번호만 찍고 실명·좌표·원문·사진 주소·키를 찍지 않는다 (FR-009, SC-005)

**Checkpoint**: T-5가 통과한다. 관리자 API로 변환을 확인하면 출처가 검증됨이 되고 대기 경보가 시민 화면에 나온다.

---

## Phase 5: User Story 3 - 조회 실패나 목록 누락으로 경보를 지우지 않는다 (Priority: P1)

**Goal**: 조회 실패·누락·만료를 해제와 구분하고, 해제된 경보를 되살리지 않으며, 근거 없이 합치지 않는다.

**Independent Test**: 진행 중 수집 경보가 있을 때 조회 실패 → 정상 누락 1회 → 2회를 차례로 받으면 실패에는 변화 없고, 1회는 그대로, 2회에 숨김이 되며 수색 기록은 남는다.

### 테스트 (T-4, T-7)

- [X] T032 [P] [US3] `../backend/src/test/java/com/ondongne/alert/sync/SyncFailureKeepsAlertTest.java`(T-4): 조회 실패 세 종류 뒤에도 경보의 `status`·`visibility`·`miss_count`가 그대로이고 수색 기록 행이 남는다. 먼저 실패를 확인한다
- [X] T033 [P] [US3] `../backend/src/test/java/com/ondongne/alert/sync/MissAndReleaseRuleTest.java`(T-7): 안전Dream 정상 누락 1회 그대로, 2회 `HIDDEN_MISSING`, 긴급재난문자 경보는 다음 조회에 없어도 `miss_count` 0·`PUBLIC` 유지, 안전Dream 페이지 중간 실패 때 누락을 세지 않음, 다시 나오면 `PUBLIC`, 실패 회차는 세지 않음, `expires_at` 지나면 `HIDDEN_EXPIRED`(기한 지난 안전Dream 경보는 응답에 없어도 누락으로 세지 않음), 출처 결과 코드 `80` 회차는 누락을 세지 않음, 기한 지난 `HIDDEN_MISSING` 경보가 목록에 다시 나와도 `HIDDEN_EXPIRED` 유지, 기한 지난 `PENDING_REVIEW` 경보는 출처 검증(T028) 뒤에도 `HIDDEN_EXPIRED`, `RELEASED` 경보가 다시 와도 그대로, 같은 키 반복 수집 중복 0건, 숨긴 경보 `isJoinable=false`·`isActive=true`. 먼저 실패를 확인한다

### 서버

- [X] T034 [US3] `../backend/src/main/java/com/ondongne/alert/sync/CollectedAlertUpserter.java`에 `status = ACTIVE` 행만 고치는 조건과 `skipped_released_count` 기록을 더한다 (research 3-3, FR-020)
- [X] T035 [US3] `../backend/src/main/java/com/ondongne/alert/sync/MissTracker.java`: 안전Dream(`SAFE182`) 정상 조회(`OK`, `OK_EMPTY`)이고 모든 페이지를 받았을 때만, data-model.md `alerts.expires_at`이 지나지 않은 안전Dream 진행 중 경보 중 응답(최근 8일 범위)에 없는 것의 `miss_count`를 올리고 있는 것은 0으로, 2가 되면 `HIDDEN_MISSING`, 다시 나오면 data-model.md `alerts.expires_at` 전일 때만 `PUBLIC`(지났으면 `HIDDEN_EXPIRED`). `PENDING_REVIEW`는 숨김으로 바꾸지 않는다. `DISASTER_SMS`·`TEST` 경보는 누락 계산에서 뺀다 (data-model.md `alerts.miss_count`, `alerts.visibility`, `alerts.last_seen_in_source_at`, research 3-4, FR-018)
- [X] T036 [US3] `../backend/src/main/java/com/ondongne/alert/sync/ExpiryChecker.java`: 수집 주기마다 `expires_at`이 지난 `PUBLIC`·`HIDDEN_MISSING` 경보를 `HIDDEN_EXPIRED`로 바꾼다. 두 출처 모두 기한은 7일이고(T023이 채움), TEST 경보는 `expires_at`이 비어 있어 대상이 아니다. 기한이 지난 안전Dream 경보가 목록에 남아 있어도 다시 `PUBLIC`으로 돌리지 않는다 (data-model.md `alerts.expires_at`, research 3-4, FR-016·018)
- [X] T037 [US3] `../backend/src/main/java/com/ondongne/alert/sync/IncidentLinker.java`: 새 경보마다 다른 출처의 진행 중 경보와 5개 정보가 모두 같을 때만 `AUTO` 사건으로 연결하고(data-model.md `alerts.incident_id`, `incidents.linked_by`), 관리자 연결·풀기 메서드를 둔다. 풀 때 수색 기록은 건드리지 않는다 (research 3-5, FR-019·019a)
- [X] T038 [US3] `../backend/src/main/java/com/ondongne/alert/application/AlertQueryService.java` 목록에서 같은 사건 경보를 한 장(대표는 안전Dream)으로 묶고 `sources`를 채운다. 묶인 카드의 표시 여부는 대표(안전Dream) 경보의 `visibility`를 따른다(FR-018) (contracts/alerts-delta.md 1절)

### B 짝 작업

- [X] T039 [US3] (B 반영: backend!14 `SearchSessionService`·`CitizenAlertBoundaryIntegrationTest` 3건 통과, frontend!14 `SearchJoinAction.vue`. A가 대신 올린 backend!16·frontend!19는 겹쳐서 닫음) 002 수색 시작이 `isActive` 대신 `isJoinable`을 쓰고, 검증 전 경보는 `404 ALERT_NOT_FOUND`, 숨긴 경보는 `409 ALERT_NOT_JOINABLE`로 거부하도록 B에게 요청하는 내용을 003 서버 MR 본문에 적는다. 화면(`SearchJoinAction.vue`)이 `ALERT_NOT_JOINABLE`을 해제로 처리하지 않고 안내만 보이도록, 그리고 숨긴 경보의 새 수색 거부와 기존 수색 유지를 확인하는 서버 자동 테스트를 같은 MR에 두도록 함께 요청한다. B의 반영 MR 번호와 테스트 결과를 받아 적는다(코드와 테스트는 B가 고친다). 파일: 003 backend MR 본문 (contracts/alerts-delta.md 3절, FR-018a)

**Checkpoint**: T-4·T-7이 통과한다. B의 `isJoinable` 반영 MR과 그 테스트가 병합되기 전에는 US3를 완료로 적지 않는다. 반영 후 숨긴 경보로 새 수색 시작이 거부되고 기존 수색은 계속된다.

---

## Phase 6: User Story 4 - 관리자가 관제 화면에서 현황과 동기화 상태를 본다 (Priority: P2)

**Goal**: S-08 관제 화면에서 KPI, 동기화 상태, 지도, 검증 대기·확인 필요·사건 연결을 본다. 관리자만 쓴다.

**Independent Test**: 관리자로 `/admin`을 열면 10초 안에 KPI와 출처별 동기화 상태가 보이고, 일반 사용자·비로그인은 관제 API에서 `403`·`401`이다.

### 테스트 (T-8)

- [X] T040 [P] [US4] `../backend/src/test/java/com/ondongne/admin/AdminSyncAuthorizationTest.java`(T-8): 관제 API 5개에 비로그인 `401`, 일반 사용자 `403`, 관리자 `200`/`201`/`204`. 먼저 실패를 확인한다

### 서버

- [X] T041 [US4] `../backend/src/main/java/com/ondongne/admin/application/AdminDashboardService.java`와 `../backend/src/main/java/com/ondongne/admin/api/AdminDashboardController.java`: `GET /api/admin/dashboard`(KPI 경보 수, 출처 상태, `health` 계산), `GET /api/admin/alerts`(`visibility` 거르기, `PENDING_REVIEW`는 원문·착의 전체) ([contracts/admin-sync.md](./contracts/admin-sync.md) 1·2절, FR-021·022)
- [X] T060 [US4] T042보다 먼저, `../backend/src/main/java/com/ondongne/alert/application/AlertQueryService.java`의 `isJoinable`과 상세 `joinable`이, 같은 사건에 진행 중 안전Dream 경보가 있으면 그 경보(대표)의 `visibility`를 따르게 한다. 대표가 `HIDDEN_MISSING`·`HIDDEN_EXPIRED`이면 묶인 긴급재난문자 경보도 새 수색 참여가 `409 ALERT_NOT_JOINABLE`이고 기존 수색은 계속된다. 대표가 해제됐거나 연결을 풀면 자기 `visibility`로 돌아간다. `isCitizenVisible`은 자기 `visibility`만 본다(검증 전 경보를 연결로 열지 않는다, FR-005a). 002 수색 시작은 이미 `isJoinable`을 부르므로 B 코드는 고치지 않는다. 자동 테스트 `../backend/src/test/java/com/ondongne/alert/sync/IncidentLinkTest.java`에 대표 숨김·해제·연결 풀기 세 경우를 더하고 먼저 실패를 확인한다. [contracts/alerts-delta.md](./contracts/alerts-delta.md) 2절 `joinable`과 3절 판정에 연결된 경보 규칙을 적는다 (FR-018, research 3-5. US3 MR backend!19 "남은 것")
- [X] T042 [US4] `../backend/src/main/java/com/ondongne/admin/api/AdminSyncController.java`에 `POST /api/admin/incidents`, `DELETE /api/admin/incidents/{incidentId}`를 더한다. T037의 메서드를 부른다 (contracts/admin-sync.md 4·5절)

### 화면

- [X] T043 [P] [US4] `../frontend/src/api/admin.js`에 관제 API 5개 함수와 004 `GET /api/admin/metrics` 함수를 더한다. 004 API가 없으면(404) 목 값과 "목 데이터" 표시를 돌려준다 (FR-025)
- [X] T044 [P] [US4] `../frontend/src/components/admin/KpiRow.vue`(진행 중 경보, 수색 중 인원, 새 제보, 동기화 상태 4개)와 `SyncStatusPanel.vue`(출처별 마지막 호출·결과·마지막 성공·검증 여부·미검증 사유·연속 실패)
- [X] T045 [P] [US4] `../frontend/src/components/admin/AdminAlertMap.vue`: 001 카카오 지도로 진행 중 경보 핀, TEST는 다른 색, `REGION`은 점선 원, `NONE`은 핀 없음. 004 밀집도 레이어를 끼울 슬롯을 둔다 (FR-023)
- [X] T046 [P] [US4] `../frontend/src/components/admin/PendingAlertReview.vue`(원문·좌표·실종자 정보·착의와 "변환 맞음/틀림"), `HiddenAlertList.vue`("목록에서 사라짐 · 확인 필요", "기한 만료 · 확인 필요"), `IncidentLinkPanel.vue`(두 경보 연결·풀기) (FR-010·018b·019a)
- [X] T047 [P] [US4] `../frontend/src/components/admin/ReleaseButtonSlot.vue`: 누르면 "준비 중" 안내만 보인다(005가 바꿈) (FR-024)
- [X] T048 [US4] 004 frontend MR(`feature/004-density-report`)이 병합된 뒤, 그 버전의 `../frontend/src/views/admin/AdminDashboardView.vue` 위에서 S-08을 고친다: KPI·동기화 상태, 지도, 탭(검증 대기, 확인 필요, 사건 연결, 제보 피드), 30초마다 다시 불러오기. T044~T047 부품을 끼우고, 004 부품(`../frontend/src/components/admin/AdminReportFeed.vue`, `../frontend/src/components/search/DensityLayer.vue`)은 고치지 않고 끼우기만 한다. 004 병합 전에는 이 파일을 고치지 않고 T044~T047 부품만 만든다 (research 6-1·7절)

**Checkpoint**: T-8이 통과하고 quickstart R1·R2·R4·R5·R6이 통과한다(실데이터가 없는 부분은 MR에 사유). 004 frontend MR이 병합되기 전에는 T048을 시작하지 않는다.

---

## Phase 7: User Story 5 - 목격 장소를 지도 좌표로 바꾼다 (Priority: P2)

**Goal**: 장소 → 주소 좌표, 못 찾으면 시군구 중심(대략 위치), 둘 다 없으면 핀 없이 등록.

**Independent Test**: 찾을 수 있는 장소와 찾을 수 없는 장소의 고정 응답을 수집하면 앞은 `EXACT`, 뒤는 `REGION`과 "대략 위치"로 나온다.

- [X] T049 [P] [US5] `../backend/src/main/java/com/ondongne/alert/sync/infra/KakaoGeocoder.java`: 주소 검색(연결 3초·응답 5초), 장소 → 실패 시 발송 지역 → 둘 다 없으면 `NONE`. 호출 실패는 `NONE`으로 두고 다음 수집에서 다시 검색한다. 검색어와 좌표를 로그에 남기지 않는다 ([contracts/public-sources.md](./contracts/public-sources.md) 3절, research 2-2)
- [X] T050 [US5] `../backend/src/main/java/com/ondongne/alert/sync/CollectedAlertUpserter.java`에서 새 경보와 `NONE`인 기존 경보에 T049를 불러 data-model.md `alerts.last_seen_lat`, `alerts.last_seen_lng`, `alerts.coord_precision`을 채운다 (FR-013~015)
- [X] T051 [P] [US5] `../backend/src/test/java/com/ondongne/alert/sync/GeocodeFallbackTest.java`: 고정 카카오 응답으로 `EXACT`·`REGION`·`NONE` 세 경우와 `NONE` 경보가 반경 조회에서 빠지는지 확인한다
- [X] T052 [P] [US5] `../frontend/src/components/alert/AlertCard.vue`, `../frontend/src/views/AlertDetailView.vue`에 `REGION`은 "대략 위치", `NONE`은 "위치 정보 없음"을 보이고, 상세 지도는 `REGION`이면 점선 원, `NONE`이면 지도 대신 안내를 보인다

**Checkpoint**: 좌표 테스트가 통과하고 quickstart R3이 통과한다.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T053 배포 서버 `~/backend/.env`에 키 4개가 있는지 이름과 길이만 확인하고(값은 적지 않음), 배포 후 `GET /api/admin/dashboard`로 두 출처 호출 기록이 쌓이는지 본다
- [X] T054 실제 호출 결과를 003 backend MR에 남긴다: 출처별 호출 시각·결과·결과 코드·받은 건수·실종경보 건수, 잡혔다면 가린 원문 일부·좌표 정밀도·착의 결과·변환 확인 시각, 못 잡았다면 정상 0건 기록과 미검증 사유. 잡혔다면 출처 발송 시각, 수집 시각, 시민 목록에 처음 나온 시각을 적어 다음 조회 주기 안인지 확인한다(미검증 출처는 관리자 확인 시각부터 잰다) (quickstart "실제 호출 기록", SC-001, SC-006, 헌법 V)
- [X] T055 [P] 서버 로그와 `sync_calls`에서 실명·원좌표·사진 주소·원문 장소·키가 0건이고, 관제 응답에서 실명·참여자 원좌표·사진 원본 주소·키가 0건인지 확인하고 MR에 적는다. 경보 목격 좌표는 관제 응답에 있어도 된다 (SC-005)
- [X] T056 [P] `../backend/.env.example` 키 설명과 [quickstart.md](./quickstart.md) 준비 표를 실제 확인 결과(T003)에 맞게 고친다
- [X] T057 B가 다른 기기에서 quickstart R1~R6을 따라 하고 결과를 MR에 남긴다. 실데이터가 없어 건너뛴 시나리오는 사유를 적는다

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 바로 시작한다. T003(실제 응답 확인)은 키가 있어야 하고, 없으면 사유만 적고 다음으로 간다
- **Foundational (Phase 2)**: Setup 다음이고 모든 스토리를 막는다
- **US1 (Phase 3)**: Phase 2 다음. T017·T018은 T003의 필드 확정이 필요하다. FR-005a 완료는 B의 004 반영 MR(T059)이 필요하다
- **US2 (Phase 4)**: Phase 2 다음. 검증 흐름 확인에는 US1 수집이 있어야 한다
- **US3 (Phase 5)**: US1의 T022 다음(같은 upsert 파일을 고친다)
- **US4 (Phase 6)**: 서버는 US2·US3 서비스 다음(T060은 관리자 연결 API T042보다 먼저), 화면 부품(T043~T047)은 Phase 2 다음 목 데이터로 시작할 수 있다. T048은 004 frontend MR 병합 뒤
- **US5 (Phase 7)**: US1의 T022 다음
- **Polish (Phase 8)**: 원하는 스토리가 끝난 뒤

### User Story Dependencies

- **US1 (P1)**: Phase 2만 필요. MVP. 004 짝 작업(T059)은 B
- **US2 (P1)**: 기록은 독립, 검증 확인은 US1 수집 결과를 쓴다
- **US3 (P1)**: US1의 upsert를 보강한다. 002 짝 작업(T039)은 B
- **US4 (P2)**: US2·US3의 관리자 메서드를 화면에 연결한다. 004 부품은 B. 화면 파일(T048)은 004 frontend MR 병합 뒤
- **US5 (P2)**: US1의 upsert에 좌표를 더한다

### Within Each User Story

- 요청된 테스트(T-4~T-9)를 먼저 쓰고 실패를 확인한다
- 클라이언트·도메인 → 서비스 → 컨트롤러 → 화면 API 함수 → 화면 순서다

### MR 묶음

| MR | 저장소 | 작업 |
| --- | --- | --- |
| `docs/003-public-alert-sync` | artifact | T003, T056의 문서 |
| `feature/003-base` | backend | T001, T002, T004~T010, T012~T015, T058 |
| `feature/003-base` | frontend | T011 |
| `feature/003-us1` | backend + frontend | T016~T026, T059(MR 본문) |
| `feature/003-us2` | backend | T027~T031 |
| `feature/003-us3` | backend | T032~T039 |
| `feature/003-us4` | backend + frontend | T040~T047, T060. T048은 004 frontend 병합 뒤 같은 MR에 더하거나 따로 올린다 |
| `feature/003-us5` | backend + frontend | T049~T052 |
| 마무리 | backend MR 본문 | T053~T055, T057 |

### Parallel Opportunities

- Phase 1: T002와 T004(T003 다음)
- Phase 2: T006·T008·T011·T013·T015·T058
- US1: T016~T021 동시, 화면 T025
- US2: T027·T030·T031
- US3: T032·T033
- US4: T040과 화면 T043~T047
- US5: T049·T051·T052
- 화면 작업(T025·T026·T043~T048·T052)은 서버와 다른 저장소라 서버 작업과 동시에 진행된다

---

## Parallel Example: User Story 1

```text
# 서버 부품을 동시에:
T017 DisasterSmsClient.java
T018 Safe182Client.java
T019 MissingAlertFilter.java
T020 NameMasker.java
T021 PhotoFetcher.java
# 테스트도 함께:
T016 CollectedAlertSeparationTest.java (T-6)
# 화면은 다른 저장소:
T025 AlertCard.vue 출처 배지
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1(T003으로 실제 응답 확정)
2. Phase 2
3. US1 → 고정 응답으로 시민 화면에 수집 경보가 나오는지 확인
4. 이 시점에 배포해 실제 호출을 쌓기 시작한다(헌법 V: 시연 전까지 실제 경보가 잡히도록 계속 호출)

### Incremental Delivery

1. US2로 호출 기록·검증 확인 → 첫 실데이터가 잡히면 관리자 확인으로 공개
2. US3으로 누락·만료·해제 보호
3. US5로 좌표
4. US4로 관제 화면
5. 12/23 시연 전까지 실데이터가 없으면 미검증 사유를 기록하고 001 모의 발령으로 시연한다(헌법 V)

## Phase 9: Convergence

- [X] T061 `../backend/src/main/java/com/ondongne/alert/sync/CollectedAlertUpserter.java`에서 긴급재난문자 경보가 착의 추출로 목격 장소(`alerts.last_seen_addr`)를 얻은 뒤에도 좌표 정밀도가 `REGION`이면 그 장소로 `KakaoGeocoder`를 다시 불러 찾으면 `EXACT`로 바꾸고, 못 찾으면 `REGION`을 유지한다. 같은 장소로 매 조회(2분)마다 다시 부르지 않게 한 번만 시도하고, `GeocodeFallbackTest`에 문자 경보 장소 채움 → `EXACT` 경우를 더한다 per FR-013, FR-014 (partial)
- [X] T062 `../backend/src/main/java/com/ondongne/alert/sync/SourceStateService.java`의 `verify`가 착의 추출이 끝나지 않은(`PENDING`) 경보로 `CORRECT`를 받으면 거부하고([contracts/admin-sync.md](./contracts/admin-sync.md) 3절에 오류 코드를 더한다), `../frontend/src/components/admin/PendingAlertReview.vue`는 추출 중인 경보의 "변환 맞음" 버튼을 끄고 이유를 보인다. `SyncCallRecordTest`에 거부 경우를 더한다 per FR-010 (partial)

## Phase 10: Convergence

- [X] T063 `../backend/src/test/java/com/ondongne/alert/sync/SyncCallRecordTest.java`의 `threeCallsThreeRowsWithoutPersonalData`가 금지 값(`"37."`, `"126."` 등)을 찾을 때 호출 기록의 시각 열(`started_at`, `finished_at`)을 빼고 검사하게 고친다. 지금은 실행 시각의 초가 37이면 시각 값의 `37.`에 걸려 좌표가 없어도 실패한다. 시각 열을 뺀 대신 두 열이 시각 형식인지는 따로 확인한다 per FR-009, T027 (partial)

## Phase 11: Convergence

- [X] T064 하루 호출 한도 초과를 `RATE_LIMITED`로 따로 기록한다. 긴급재난문자 게이트웨이의 XML 오류(`returnReasonCode` `22`, HTTP 상태와 무관), 안전Dream `result` `80`, HTTP `429`를 `../backend/src/main/java/com/ondongne/alert/sync/`의 수집기·`SyncCallRecorder`에서 나누고, 새 마이그레이션으로 `data-model.md`의 `sync_calls.result`·`source_states.last_result` 허용 값에 더한다. 연속 실패에는 더하되 `SOURCE_DOWN`으로 올리지 않는다. 관제 `../frontend/src/components/admin/SyncStatusPanel.vue`에 "호출 한도 초과"로 보인다. 자동 테스트로 게이트웨이 `22`(HTTP 200과 오류 상태), 안전Dream `80`, 3회 연속이어도 `SOURCE_DOWN`이 아닌 것을 확인한다 per FR-008, FR-022, contracts/public-sources.md 4절 (missing)

## Phase 12: Convergence

- [ ] T065 `../frontend/src/views/admin/AdminDashboardView.vue`의 `loadAlerts`가 경보 목록을 불러오지 못했을 때 보던 경보와 지도를 그대로 두고 불러오지 못했다고 알리게 한다. 지금은 목록을 비워, 30초마다 하는 조회가 한 번만 실패해도 "진행 중인 경보가 없어요"가 나온다. `AdminToolsView.vue`는 이미 보던 목록을 유지한다 per FR-021a, US4 (contradicts)
- [X] T066 `quickstart.md`의 R1, R2, R4, R5, R6을 관제 현황과 운영 도구로 나뉜 지금 화면에 맞춘다. "검증 대기" 탭, "확인 필요" 탭, "준비 중" 해제 버튼은 이제 없다 per FR-021a, Constitution IV (contradicts)
