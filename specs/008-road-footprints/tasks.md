---

description: "Task list for 008 골목길을 따라 보는 발길과 아직 안 간 길"
---

# Tasks: 골목길을 따라 보는 발길과 아직 안 간 길

**Input**: Design documents from `/specs/008-road-footprints/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: [spec.md](./spec.md) 확인 방법의 서버 자동 시험 `T-1`~`T-5`와, [quickstart.md](./quickstart.md) 2장과 3장이 정한 길 자료, 길 밖, 합성 경로, 선 잇기 시험만 만든다. 화면 동작은 상대(A)가 재현해 확인한다.

**Organization**: 코드는 형제 저장소 `../backend`와 `../frontend`에 쓴다. `artifact` 안에 코드 폴더를 만들지 않는다. 사용자 스토리마다 따로 만들고 확인할 수 있게 나눈다.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 다른 파일을 고치고, 끝나지 않은 작업을 기다리지 않아 함께 할 수 있음
- **[Story]**: 사용자 스토리 라벨. Setup, Foundational, Polish에는 붙이지 않는다
- 필드 규칙은 옮겨 적지 않고 `data-model.md`의 `Entity.field`로 가리킨다
- 줄임말: `B/`는 `../backend/src/main/java/com/ondongne/`, `BT/`는 `../backend/src/test/java/com/ondongne/`, `F/`는 `../frontend/src/`

---

## Phase 1: Setup

**Purpose**: 길 자료를 만들고 서버가 읽을 자리를 준비한다.

- [X] T001 [P] 길 자료 변환 도구를 `../backend/tools/roads/build_roads.py`와 `../backend/tools/roads/requirements.txt`에 만든다. 입력, 출력, 멈추는 조건은 `contracts/road-data.md` 2장과 3장, 넣고 빼는 길과 큰길 인도 합치기는 `research.md` 2장을 따른다
- [X] T002 T001로 역삼동 표본을 `../backend/src/main/resources/roads/sample/`에 만들고 출처와 ODbL 조건을 `../backend/src/main/resources/roads/sample/NOTICE.md`에 적는다. 입력은 이미 받아 둔 Overpass JSON(`reports/골목길_시험/roads_raw.json`)이고 범위는 `contracts/road-data.md` 2장의 `bbox`다. 새로 내려받지 않는다
- [X] T003 [P] 설정 7개를 `../backend/src/main/resources/application.yml`과 `B/search/config/RoadProperties.java`에 두고 `../backend/.env.example`에 `ONDONGNE_ROADS_DIR`를 더한다. 이름과 기본값은 `contracts/road-matching.md` 6장
- [X] T004 [P] `../backend/compose.prod.yaml`에 길 자료 디렉터리를 읽기 전용으로 붙이고, `../backend/deploy/nginx.conf`의 `location /api/`에 JSON gzip을 더한다(`contracts/roads-api.md` 5장)

---

## Phase 2: Foundational

**Purpose**: 걸은 기록을 길에 맞추는 계산, 가림 규칙, 저장과 파기를 만든다. 화면과 기존 응답은 아직 달라지지 않는다.

**이 단계가 끝나야 사용자 스토리를 시작한다.**

### 타입과 저장

- [X] T005 [P] `../backend/src/main/resources/db/migration/search/V{구현 시각}__create_road_footprint_visits.sql`을 만든다. 컬럼은 `data-model.md`의 `RoadFootprintVisit.alertId`, `RoadFootprintVisit.unitType`, `RoadFootprintVisit.unitKey`, `RoadFootprintVisit.sessionKey`, `RoadFootprintVisit.participantKey`, `RoadFootprintVisit.sourceType`, `RoadFootprintVisit.roadVersion`, `RoadFootprintVisit.updatedAt`을 따르고 PK, Check, Index도 같은 절을 따른다. 번호는 `V202612231100`보다 뒤로 한다
- [X] T006 [P] `B/search/domain/RoadPiece.java`(`data-model.md`의 `RoadPiece.id`, `RoadPiece.kind`, `RoadPiece.nodeA`, `RoadPiece.nodeB`, `RoadPiece.streetId`, `RoadPiece.representativeId`, `RoadPiece.path`), `B/search/domain/RoadStore.java`, `B/search/domain/RoadMatcher.java`를 만든다. 뒤의 두 파일은 `contracts/road-data.md` 4장과 `contracts/road-matching.md` 1장의 인터페이스와 record까지만 둔다
- [X] T007 [P] `B/search/domain/TrackEvaluator.java`의 `AcceptedSegmentPoint`에 `accuracyM`을 더하고 부르는 곳(`B/search/application/SyntheticTrackService.java`는 `5m`, `BT/realtime/PurgeAndRealtimeIntegrationTest.java`, `BT/search/domain/GeohashPrivacyGuardTest.java`)을 맞춘다
- [X] T008 `B/search/infra/RoadFootprintVisitRepository.java`에 수색 하나의 결과 바꿔 넣기, 합성 자료만 지우기, 경보 전체 지우기, 현재 `RoadFootprintVisit.roadVersion`의 단위별 서로 다른 `RoadFootprintVisit.participantKey` 수 세기를 만든다(T005). `data-model.md` 2장의 저장 규칙과 인원 단계를 따른다

### 시험 먼저

- [X] T009 `BT/search/domain/RoadTestFixtures.java`에 시험용 작은 길(긴 골목, 갈림길, 12m 떨어진 나란한 두 골목, 가운데가 빈 공원)과 정해진 `seed`로 위치 오차를 섞은 걸음을 만든다(T006, T007)
- [X] T010 [P] `BT/search/domain/RoadMatcherTest.java`에 `T-1`(절반만 걷기, 왕복해도 1명, 스친 옆 길), `T-2`(나란한 골목 가운데), `T-4`(60초 넘게 끊김), 공원을 가로지르는 걸음(둘레 골목은 칠하지 않고 `offRoad`에만), 같은 입력에 같은 결과를 시험으로 쓴다(T009)
- [X] T011 [P] `BT/search/domain/PublicTrackFilterTest.java`에 `T-3`의 규칙을 시험으로 쓴다. 진행 중, 종료, 50m보다 멀리 안 간 수색, 가만히 서 있던 시작과 끝, 가림이 004의 5분과 최근 3칸 규칙을 느슨하게 하지 않는지를 본다(T009)
- [X] T012 [P] `BT/search/infra/FileRoadStoreTest.java`에 표본 읽기, `bbox` 밖, 깨진 칸, 자료가 없을 때 서버가 뜨는지, 자동차 전용 도로와 출입 제한 길이 표본에 없는지를 시험으로 쓴다(T002, T006)
- [X] T013 [P] `BT/realtime/PurgeAndRealtimeIntegrationTest.java`에 `T-5`의 파기 부분을 더한다. `road_footprint_visits`가 0건이고 두 번 불러도 0건인지 본다(T007, T008)

### 만들기

- [X] T014 [P] `B/search/infra/FileRoadStore.java`를 만든다. 설정한 디렉터리, 표본, 자료 없음 순서로 읽고 최근 칸 `64`개를 메모리에 둔다. 로그에 칸 번호를 남기지 않는다(T003, T006, T012)
- [X] T015 [P] `B/search/domain/HmmRoadMatcher.java`를 만든다. 규칙과 값은 `research.md` 3장, 돌려주는 값은 `contracts/road-matching.md` 1장을 따른다(T003, T010)
- [X] T016 [P] `B/search/domain/PublicTrackFilter.java`를 만든다. `contracts/road-matching.md` 2장의 네 단계를 차례대로 지킨다(T011)
- [X] T017 `B/search/application/SearchDensityPurgeService.java`에서 새 테이블도 지우고 `DensityPurgeResult.deletedRoadVisits`를 더한 뒤, `B/alert/release/step/DensityPurgeStepExecutor.java`의 건수와 내역에 `roadVisits`를 더한다(T008, T013). 005의 단계 수는 그대로다
- [X] T018 `BT/search/domain/RoadMatcherSampleTest.java`에서 표본 길 위의 지어낸 걸음 600번을 정해진 `seed`로 재고, 오차마다 걸은 길이 나온 비율과 잘못 칠한 조각 수를 `research.md` 3장의 표 옆에 적는다(T014, T015). 오차 8m까지 70%를 넘고 잘못 칠한 조각이 0.5%를 넘지 않는지를 시험 기준으로 둔다. SC-002의 0건을 확인했다고 적지 않는다

**Checkpoint**: `.\gradlew.bat test`가 통과한다. 통과하지 못하면 화면 작업으로 넘어가지 않는다. 여기까지가 `feature/008-base`다.

---

## Phase 3: User Story 1 - 시민이 지도에서 아직 안 간 골목을 바로 찾는다 (Priority: P1) MVP

**Goal**: 비로그인 시민과 관리자가 간 길은 초록, 주황, 빨강 실선으로, 안 간 길은 파란 점선으로 본다.

**Independent Test**: 합성 참여자 경로가 있는 TEST 경보를 비로그인으로 열어, 지나간 골목은 세 가지 색 선으로, 지나가지 않은 주변 골목은 파란 점선으로 보이는지 확인한다.

### 시험 먼저

- [X] T019 [P] [US1] `BT/search/RoadFootprintIntegrationTest.java`에 `T-3`을 쓴다. 진행 중, 종료 직전과 직후, 종료된 수색에서 가려야 할 구간이 `lines`, `offRoadCells`, `cells` 어디에도 없고 가렸다는 표시도 없는지 본다. 길 맞추기에서 예외가 나거나 길 자료가 하나도 없어도 위치 저장과 수색 종료가 되는지, 이때 `road_footprint_visits`에 새 행이 없는지도 본다(FR-014). 정확한 목격 지점이 없고 지나간 곳에 길 자료가 없으면 `roads`가 `null`인지 본다. 한 사람이 같은 길을 두 번의 수색으로 걸어도 1명으로 세는지도 본다(`T-1`)
- [X] T020 [P] [US1] `BT/search/api/RoadControllerIntegrationTest.java`에 `GET /api/alerts/{alertId}/roads`의 비로그인 조회, 세 가지 `status`, `no-store`, `LINK`가 없는지, 해제와 검증 전 경보의 `404`를 쓴다
- [X] T021 [P] [US1] `BT/realtime/PurgeAndRealtimeIntegrationTest.java`에 `T-5`의 나머지를 더한다. 해제 뒤 늦게 온 위치와 재조회로 길 집계가 다시 생기지 않고 `DENSITY_UPDATED`가 나가지 않는지 본다. 지금 시험은 위치 한 점(`777L`)이나 합성 위치 10개로 발길을 만들어 50m 가림 뒤에는 아무것도 남지 않으므로, 걸음을 150m 넘게 늘린다
- [X] T022 [P] [US1] `BT/search/DensityRefreshIntegrationTest.java`에서 시작과 끝 50m 가림으로 달라지는 기대값을 고친다. 걸음을 50m보다 길게 늘리고, 종료하면 전부 공개된다는 기대를 시작과 끝을 뺀 공개로 바꾼다. 004의 나머지 규칙을 보는 시험은 지우지 않는다
- [X] T023 [P] [US1] `BT/search/SyntheticTrackIntegrationTest.java`에 10명을 위치 60개로 투입했을 때 세 단계가 모두 나오는지, 같은 `seed`에 같은 경로인지, 중심을 안 보내면 목격 지점을 쓰는지, 길 자료가 없으면 004의 직선 방식인지를 더한다
- [X] T024 [P] [US1] `F/utils/roadLines.test.js`에 `joinPieces`(이어 붙이기, 갈림길에서 끊기)와 `splitTodo`(200m 안 골목, 큰길과 진입로, 기준 위치가 없을 때), `joinOffRoadCells`(붙은 칸, 대각선, 혼자 떨어진 칸, 단계가 다른 이웃, 35m 안과 밖의 간 길) 시험을 쓴다

### 서버

- [X] T025 [US1] `B/search/application/DensityRefreshService.java`에서 `PublicTrackFilter`와 `RoadMatcher`를 거쳐 네모 칸과 길을 한 번에 바꿔 넣는다. 순서, 같은 입력 건너뛰기, 길 자료가 없을 때, 예외 처리, 로그 규칙은 `contracts/road-matching.md` 3장(T019, T022)
- [X] T026 [US1] `B/search/application/DensityQueryService.java`와 `B/search/api/dto/DensityResponse.java`에 `roads`를 더한다. 모양과 넣지 않는 것은 `contracts/roads-api.md` 2장(T025)
- [X] T027 [US1] `B/realtime/infra/DefaultAlertRealtimePublisher.java`의 `DENSITY_UPDATED`에 같은 `roads`를 더한다(T026)
- [X] T028 [P] [US1] `B/search/application/RoadQueryService.java`, `B/search/api/RoadController.java`, `B/search/api/dto/RoadsResponse.java`를 만들고 `B/auth/infra/SecurityConfig.java`의 공개 조회에 더한다. `contracts/roads-api.md` 1장(T020)
- [X] T029 [US1] `B/search/application/RoadRebuildRunner.java`를 만들어 서버가 뜬 뒤 진행 중 경보의 옛 기록을 다시 계산한다. 배포 전에 저장된 네모 칸의 시작과 끝도 이때 가려지고, 길 자료가 하나도 없어도 네모 칸은 다시 계산한다. `contracts/road-matching.md` 4장(T025)
- [X] T030 [P] [US1] `B/search/application/SyntheticTrackService.java`가 골목을 따라 걷는 경로를 만들게 하고 `pointsPerParticipant`의 기본값을 `60`으로 늘린다. `contracts/road-matching.md` 5장(T023)

### 화면

- [X] T031 [US1] Penpot "v3 UX 개편 (12/22)" 페이지의 수색 현황, 수색 중, 상세 아래쪽, 관제 지도와 범례가 `specs/008-road-footprints/contracts/frontend-components.md` 2장과 3장과 맞는지 화면 작업 전에 확인한다. 점선 두 단계, 연한 띠, 새 범례와 안내 문구, OSM 출처 표시는 2026-12-23에 넣어 두었다
- [X] T032 [P] [US1] `F/styles/tokens.css`와 `F/styles/canvasTokens.js`의 색과 테두리를 `contracts/frontend-components.md` 1장대로 바꾸고, `F/components/search/DensityLayer.vue`의 칸 색과 테두리도 같은 토큰을 쓰게 한다
- [X] T033 [P] [US1] `F/api/roads.js`를 만들고 `F/api/density.js`의 목 자료에 `roads`를 더한다. 목 자료는 역삼동 표본의 일부를 쓴다
- [X] T034 [P] [US1] `F/utils/roadLines.js`에 `joinPieces`, `splitTodo`, `joinOffRoadCells`를 만든다. `contracts/frontend-components.md` 3장(T024)
- [X] T035 [US1] `F/composables/useRoadFootprints.js`를 만든다. `/density`와 `/roads` 받기, `DENSITY_UPDATED` 반영, 경보를 바꾸거나 해제된 뒤 늦게 온 응답 버리기, 비우기를 맡는다. `roads`가 없거나 `/roads`를 못 받으면 `mode`를 `CELLS`로 둔다. 브라우저 저장소에 쓰지 않는다(T033)
- [X] T036 [US1] `F/components/search/RoadFootprintLayer.vue`에 먼 점선, 가까운 점선, 길 밖 칸의 연한 띠, 간 길 세 단계를 그린다. 순서와 굵기, 6단계부터 점선 숨기기, 지도 단계에 따른 띠 굵기는 `contracts/frontend-components.md` 2장과 3장(T032, T034)
- [X] T037 [P] [US1] `F/components/search/MapAttribution.vue`에 OSM 출처 표시를 만든다. 카카오 로고와 겹치지 않게 한다
- [X] T038 [US1] `F/components/search/DensityLegend.vue`를 실제 선 모양 범례로 바꾸고 점선 안내, 현장 상황 안내, `NO_EXACT_LOCATION` 안내, 길 밖 칸이 있을 때만 나오는 띠 견본과 "길 표시가 없는 곳"을 넣는다. `mode`를 넘기지 않으면 지금 모양을 유지해 `SearchingView.vue`가 깨지지 않게 한다(T032)
- [X] T039 [US1] `F/views/StatusView.vue`에 T035~T038을 연결한다. `mode`가 `CELLS`면 `DensityLayer`를 쓰고, 처음 지도는 목격 지점을 가운데 두고 3단계로 연다. 간 길 전체에 맞추는 지금의 자동 맞춤은 `CELLS`일 때만 쓴다
- [X] T040 [P] [US1] `F/views/AlertDetailView.vue`의 작은 지도에 연결한다. 대략 위치 경보는 지금의 8단계를 유지한다(T035~T038)
- [X] T041 [P] [US1] `F/components/admin/AdminAlertMap.vue`에서 경보를 고르면 4단계로 확대하고 `F/views/admin/AdminDashboardView.vue`에 연결한다. 고른 경보의 길만 그리고, 합성 위치 수의 처음 값과 빈 값일 때 쓰는 값을 `60`으로 바꾼다(T035~T038)

### 문서

- [X] T042 [P] [US1] 004와 005 문서의 바뀐 부분을 고친다. `specs/004-density-report/spec.md` FR-003과 공개 범위, `specs/004-density-report/research.md` 1장, `specs/004-density-report/contracts/density.md`, `specs/004-density-report/contracts/realtime.md`, `specs/004-density-report/contracts/frontend-components.md`, `specs/004-density-report/quickstart.md`에 008을 가리키는 말과 달라진 규칙을 적고, `specs/005-release-purge/contracts/domain-calls.md`의 `DENSITY` 건수 목록에 `deletedRoadVisits`를 더한다. 005는 A의 문서이므로 고치기 전에 알린다

**Checkpoint**: `T-1`~`T-5`가 통과하고, 비로그인 수색 현황과 상세, 관제 지도에서 세 가지 색, 두 단계 점선, 공원 안의 연한 띠가 보인다. 둘레 골목은 칠해지지 않는다. 상대가 재현한 뒤 병합한다.

---

## Phase 4: User Story 2 - 수색 중인 시민이 점선을 걸어 실선으로 채운다 (Priority: P1)

**Goal**: 걷는 사람은 자기 길을 바로 파란 실선으로 보고, 다른 사람은 공개 지연 뒤에만 본다.

**Independent Test**: 점선 길을 걸으면 본인 화면에는 바로 실선이 보이고, 다른 기기의 수색 현황에는 공개 지연이 지난 뒤에만 색이 바뀌는지 확인한다.

- [X] T043 [P] [US2] `BT/search/api/SearchOwnershipAndAuthTest.java`에 `myRoad`가 세션 주인에게만 가고, 시작과 끝까지 모두 들어 있으며, 같은 때 `/density`에는 아직 공개되지 않은 길이 없는지를 시험으로 쓴다
- [X] T044 [US2] `B/search/api/dto/MyRoadResponse.java`를 만들고 `B/search/api/dto/SearchSessionResponse.java`, `B/search/api/dto/TrackBatchResponse.java`, `B/search/application/SearchSessionService.java`에 `myRoad`를 더한다. `contracts/roads-api.md` 3장(T043). 맞추기에 실패하면 `null`이고 위치 저장은 그대로 된다
- [X] T045 [P] [US2] `F/stores/search.js`에 `myRoad`를 두고 수색 시작, 이어 하기, 위치 전송 응답에서 바꾸며 종료와 해제 때 비운다. 브라우저 저장소에는 쓰지 않는다
- [X] T046 [US2] `F/components/search/RoadFootprintLayer.vue`에 내 길(`lines`와 `loose`)을 맨 위에 그리고, 내 위치가 10m 넘게 움직였을 때만 가까운 점선을 다시 나눈다
- [X] T047 [US2] `F/views/SearchingView.vue`에 연결한다. 진한 점선은 내 위치 130m 기준이고 이 위치를 서버로 새로 보내지 않는다. `myRoad`가 `null`이면 지금의 `SearchPathLayer`를 쓴다. 범례에 내 길을 더하고 OSM 출처 표시를 넣는다(T035, T037, T038, T045, T046)
- [X] T048 [P] [US2] `specs/002-search-tracking/contracts/searches.md`에 `myRoad`를 적고 008을 가리킨다
- [ ] T049 [US2] 두 사람이 휴대폰으로 세 길을 걸어 `quickstart.md` 4장의 표를 채운다(SC-002, T044~T047). 잘못 칠한 곳이 있으면 `../backend/src/main/resources/application.yml`의 `confidence`, `max-accuracy-m` 순서로 조이고 다시 잰다. 좌표, 길 이름, 화면 사진은 남기지 않는다

**Checkpoint**: 본인 화면과 다른 기기의 차이가 재현되고 실제 걷기 결과가 숫자로 남는다.

---

## Phase 5: User Story 3 - 골목길을 그릴 수 없는 곳에서도 발길을 볼 수 있다 (Priority: P2)

**Goal**: 길 자료가 없거나 받지 못하면 네모 칸과 이유를 보여 주고, 다시 받을 수 있게 되면 골목길로 돌아온다.

**Independent Test**: 길 자료를 일부러 불러오지 못하게 한 뒤 수색 현황을 열어 네모 칸 발길과 안내가 보이고 수색 참여가 그대로 되는지 확인한다.

- [X] T050 [P] [US3] `F/composables/useRoadFootprints.js`에서 `/roads`만 실패했을 때 다음 재연결 때 다시 받고, `roadVersion`이 다르거나 `coordPrecision`이 바뀌면 다시 받게 한다. `contracts/roads-api.md` 4장
- [X] T051 [P] [US3] `F/components/search/DensityLegend.vue`에 `CELLS` 안내 문구를 더한다. `contracts/frontend-components.md` 3장의 표
- [X] T052 [US3] `F/views/StatusView.vue`, `F/views/AlertDetailView.vue`, `F/views/SearchingView.vue`, `F/views/admin/AdminDashboardView.vue`에 `CELLS` 안내를 연결하고, 네 화면 모두 `CELLS`로 바뀌거나 돌아와도 수색 참여와 제보 버튼이 그대로인지 확인한다(T050, T051)

**Checkpoint**: `/roads`를 막아도 조회, 수색 시작, 위치 전송, 종료가 모두 된다(SC-006). 길 선과 네모 칸이 한 지도에 함께 나오지 않는다.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T053 `../backend`에서 전체 시험을 돌리고 합성 참여자 10명, 50명, 200명을 위치 20개와 60개로 넣어 시간과 `DENSITY_UPDATED` 크기를 재고, 한 시간 걸은 수색의 위치 전송 응답이 1초 안인지 재어 `quickstart.md` 2장에 적는다. 20개일 때를 004의 111, 461, 2449ms와 비교한다
- [X] T054 [P] `../frontend`에서 `npm test`, `npm run lint`, `npm run build`를 통과시키고 360px 시민 화면과 PC 관제 화면을 확인한다(FR-018)
- [ ] T055 [P] 배포 환경에서 수색 현황을 열고 3초 안에 표시되는지(SC-004), 해제 뒤 5초 안에 사라지고 다시 나타나지 않는지(SC-005)를 재어 `quickstart.md` 5장 끝의 표에 적는다. 개발자 도구에서 길 자료를 얻으려고 밖으로 나가는 요청이 없는지도 본다(FR-012)
- [ ] T056 `../backend/tools/roads/build_roads.py`로 서울 길 자료를 만들어 서버의 `ONDONGNE_ROADS_DIR`에 올린다. 원본 약 281MB를 내려받기 전에 파일명, 출처, 크기를 알리고 사용자 승인을 받는다. 파일 크기와 서버 메모리를 `research.md` 1장에 적고, 괜찮으면 전국으로 넓힌다. 역삼동 표본만으로 시연하면 건너뛸 수 있다
- [ ] T057 상대(A)가 다른 기기에서 `quickstart.md` 5장의 10개 항목을 따라 확인한다(헌법 IV). 작성자가 대신 체크하지 않는다
- [ ] T058 처음 보는 5명에게 `quickstart.md` 6장의 질문을 하고 고른 길의 종류만 적는다(SC-001)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: 바로 시작할 수 있다. T002만 T001을 기다린다
- **Phase 2**: Phase 1 뒤. 모든 사용자 스토리가 이 단계를 기다린다
- **Phase 3 (US1)**: Phase 2 뒤
- **Phase 4 (US2)**: 서버 작업 T043, T044는 Phase 2 뒤에 할 수 있다. 화면 작업은 US1의 T035~T038을 기다린다
- **Phase 5 (US3)**: US1의 T035~T039를 기다린다. T052는 US2의 T047 뒤에 한다
- **Phase 6**: US1~US3 뒤. T056은 Phase 2 뒤에 언제든 할 수 있다

### 같은 파일을 여러 번 고치는 곳

| 파일 | 순서 |
| --- | --- |
| `BT/realtime/PurgeAndRealtimeIntegrationTest.java` | T007, T013, T021 |
| `B/search/application/SyntheticTrackService.java` | T007, T030 |
| `F/utils/roadLines.test.js`, `F/utils/roadLines.js` | T024, T034 |
| `F/composables/useRoadFootprints.js` | T035, T050 |
| `F/components/search/RoadFootprintLayer.vue` | T036, T046 |
| `F/components/search/DensityLegend.vue` | T038, T051 |
| `F/views/StatusView.vue`, `AlertDetailView.vue`, `SearchingView.vue`, `admin/AdminDashboardView.vue` | T039~T041과 T047, 그다음 T052 |

### Parallel Opportunities

- Phase 1: T001, T003, T004
- Phase 2: T005, T006, T007을 함께 하고, T009 뒤에 T010, T011, T012, T013을, 그다음 T014, T015, T016을 함께 한다
- US1: 시험 T019~T024를 함께 쓴다. 서버 T025~T030과 화면 T032~T038은 목 자료로 나란히 할 수 있다. T039~T041은 화면이 달라 함께 할 수 있다
- US2: T043, T045, T048
- US3: T050, T051

## Parallel Example: User Story 1

```text
서버: T028 주변 길 조회, T030 합성 경로
화면: T032 색 토큰, T033 API와 목 자료, T034 선 잇기, T037 출처 표시
문서: T042 004 문서
```

---

## Implementation Strategy

### MVP

Phase 1, 2, 3까지 만들면 비로그인 시민이 안 간 골목을 찾는 화면이 된다. 여기서 멈추고 상대가 재현한 뒤 이어 간다. 길 자료를 못 받는 경우에도 지금의 네모 칸은 보여야 한다.

### 브랜치와 MR

| 브랜치 | 작업 | 저장소 |
| --- | --- | --- |
| `feature/008-base` | T001~T018 | backend |
| `feature/008-us1` | T019~T054(T049 제외) | backend, frontend |
| `docs/008-us1` | 위 작업의 문서 | artifact |
| 남은 확인 | T049, T055~T058 | 고친 저장소 |

US1, US2, US3은 브랜치를 나누려 했으나 같은 화면 파일을 이어서 고쳐 한 브랜치로 묶었다(2026-12-23).

서버와 화면이 함께 바뀌면 서버 MR을 먼저 병합한다. 새 필드는 더하기만 하므로 옛 화면도 그대로 돌아간다. 마이그레이션 번호는 병합 직전에 다시 확인한다.

### 요구사항이 들어간 작업

표에 없는 T003~T009, T031, T033, T042, T048, T053, T056은 여러 요구사항이 함께 쓰는 준비, 시안, 문서, 측정 작업이다.

| 요구사항 | 작업 |
| --- | --- |
| FR-001, FR-002, FR-005 | T026, T032, T036, T038~T041, T047 |
| FR-003, FR-019 | T024, T028, T034, T036, T046, T047 |
| FR-004 | T043~T047 |
| FR-006 | T001, T012 |
| FR-007, FR-018, FR-020 | T038, T051, T054 |
| FR-008, FR-009 | T010, T015, T018, T049 |
| FR-010 | T011, T016, T019, T022, T025, T029, T043 |
| FR-011 | T020, T028, T038, T040 |
| FR-012 | T001, T002, T014, T037, T055 |
| FR-013 | T010, T015, T024, T034, T036, T038 |
| FR-014 | T014, T019, T025, T035, T044, T050~T052 |
| FR-015 | T027, T035 |
| FR-016 | T013, T017, T021, T028, T035, T045, T055 |
| FR-017 | T023, T030, T041 |
| SC-001 | T058 |
| SC-002 | T018, T049 |
| SC-003 | T011, T019, T043 |
| SC-004, SC-005 | T055 |
| SC-006 | T019, T052, T057 |

## Notes

- 시험을 먼저 쓰고 실패하는 것을 본 뒤 만든다
- 시험 기록과 로그에 좌표를 남기지 않는다(헌법 III)
- 끝난 작업은 이 파일에서 바로 체크한다. 상대가 할 T057는 상대가 체크한다

## Phase 7: Convergence

- [X] T059 `quickstart.md` 5장 4번에 수색을 마친 뒤 안 간 길을 한 줄씩 짚는 확인 절차를 더한다 per FR-021, Constitution IV (partial)

## Phase 8: Convergence

- [X] T060 관제 지도에서 경보를 고르면 폭 1000px 이상에서는 3단계로 여는 것을 `contracts/frontend-components.md` 4장과 `research.md` 7장에 적는다 per plan: 관제 지도 확대 단계 (contradicts)
