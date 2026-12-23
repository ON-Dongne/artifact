---

description: "Task list for 007 우리 동네 경보 알림"
---

# Tasks: 우리 동네 경보 알림

**Input**: Design documents from `/specs/007-neighborhood-alerts/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: [spec.md](./spec.md) 확인 방법의 서버 자동 시험 `T-1`~`T-8`과, [quickstart.md](./quickstart.md) 2장과 3장이 정한 암호화, 문구, 기다림, 로그, 화면 상태, 서비스 워커 시험만 만든다. 화면 동작은 상대(A)가 재현해 확인한다.

**Organization**: 코드는 형제 저장소 `../backend`와 `../frontend`에 쓴다. `artifact` 안에 코드 폴더를 만들지 않는다. 사용자 스토리마다 따로 만들고 확인할 수 있게 나눈다.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 다른 파일을 고치고, 끝나지 않은 작업을 기다리지 않아 함께 할 수 있음
- **[Story]**: 사용자 스토리 라벨. Setup, Foundational, Polish에는 붙이지 않는다
- 필드 규칙은 옮겨 적지 않고 `data-model.md`의 `Entity.field`로 가리킨다
- 줄임말: `B/`는 `../backend/src/main/java/com/ondongne/`, `BT/`는 `../backend/src/test/java/com/ondongne/`, `F/`는 `../frontend/src/`

---

## Phase 1: Setup

**Purpose**: 서명 키와 설정 자리를 준비한다. 키가 없으면 기능이 꺼져 있다.

- [X] T001 [P] 서명 키를 만드는 도구를 `../backend/tools/push/VapidKeys.java`에 만든다. `.env`에 바로 쓰고 값은 화면에 찍지 않으며, 이미 키가 있으면 덮어쓰지 않고 멈춘다. 형식은 `contracts/push-delivery.md` 5장
- [X] T002 [P] 설정을 `../backend/src/main/resources/application.yml`과 `B/push/config/PushProperties.java`에 두고 `../backend/.env.example`에 키 이름 네 개를 설명과 함께 더한다. 이름과 기본값은 `contracts/push-delivery.md` 5장. 시험 설정에서는 `scheduler-enabled`를 끈다
- [X] T003 [P] `../backend/deploy/nginx.conf`의 `/api/`에 `X-Real-IP`를 더하고 `/push-sw.js`에 `no-cache`를 준다(`contracts/push-api.md` 7장)

---

## Phase 2: Foundational

**Purpose**: 저장, 암호화, 전달 서비스로 보내기, 등록 API를 만든다. 화면은 달라지지 않는다.

**이 단계가 끝나야 사용자 스토리를 시작한다.**

### 저장

- [X] T004 `../backend/src/main/resources/db/migration/push/V{구현 시각}__create_push_tables.sql`에 테이블 세 개를 만든다. 컬럼, PK, Check, Index, `ON DELETE CASCADE`는 `data-model.md` 1장부터 3장까지를 따른다. 번호는 `V202612231431`보다 뒤로 한다
- [X] T005 `B/push/domain/PushDevice.java`와 `B/push/infra/PushDeviceRepository.java`를 만든다(T004). `data-model.md`의 `PushDevice.id`, `PushDevice.endpointHash`, `PushDevice.endpoint`, `PushDevice.p256dh`, `PushDevice.auth`, `PushDevice.regionCode`, `PushDevice.regionName`, `PushDevice.regionLat`, `PushDevice.regionLng`, `PushDevice.radiusKm`, `PushDevice.demoDevice`, `PushDevice.regionSetAt`을 따른다

### 시험 먼저

- [X] T006 [P] `BT/push/infra/WebPushCryptoTest.java`에 RFC 8291 5장 예시와 같은 결과, 길이를 `2048`바이트로 맞추기, 서명을 만들고 확인하기, `exp`가 24시간을 넘지 않는지를 시험으로 쓴다
- [X] T007 [P] `BT/push/infra/WebPushGatewayTest.java`에 요청 헤더, 2xx와 404와 410과 429와 5xx와 시간 초과의 구분, 3xx를 따라가지 않는지를 이 PC에 띄운 가짜 서버로 시험한다. 바깥으로 요청하지 않는다
- [X] T008 [P] `BT/push/api/PushControllerTest.java`에 `T-8`과 `T-4`의 끄기 부분, `contracts/push-api.md` 1장부터 4장까지의 응답을 시험으로 쓴다. 목록에 없는 주소, `http`, 다른 포트, 내부망 주소, 31번째 등록, 동 코드가 다름, 카카오 무응답, 키 없음, 로그인 토큰이 붙어 온 요청, 같은 값으로 다시 등록해도 `region_set_at`이 그대로인지를 넣는다(T005)

### 만들기

- [X] T009 [P] `B/push/infra/WebPushCrypto.java`에 암호화와 서명을 만든다. JDK와 이미 있는 Nimbus만 쓴다(`research.md` 1장, `contracts/push-delivery.md` 3장, T006)
- [X] T010 `B/push/domain/PushGateway.java` 인터페이스와 `B/push/infra/WebPushGateway.java`를 만든다. 예외는 이름만 남기고 주소를 로그에 쓰지 않는다(T002, T007, T009)
- [X] T011 [P] `B/alert/sync/infra/KakaoGeocoder.java`에 `findRegion`을 더하고 `BT/alert/sync/infra/KakaoGeocoderRegionTest.java`로 법정동, 행정동 이름, 읍과 면, 없는 이름, 무응답을 시험한다. 지금 있는 `locate`는 바꾸지 않는다(`contracts/push-delivery.md` 6장, `research.md` 10장)
- [X] T012 [P] `B/push/application/RegisterLimiter.java`를 만든다. IP는 메모리에만 두고 `10분`이 지나면 버린다(`research.md` 9장, T002)
- [X] T013 `B/common/error/ErrorCode.java`에 오류 다섯 개를 더하고 `B/push/application/PushDeviceService.java`, `B/push/api/PushController.java`를 만든다. 횟수 제한, 주소 확인, 동 확인, 저장 순서를 지키고 `B/auth/infra/SecurityConfig.java`에 공개 경로 네 개를 더한다(`contracts/push-api.md` 1장부터 4장과 7장, T005, T008, T010~T012)

**Checkpoint**: `.\gradlew.bat test`가 통과한다. 키가 없으면 `GET /api/push/config`가 `enabled: false`이고 다른 동작은 달라지지 않는다. 여기까지가 `feature/007-base`다.

---

## Phase 3: User Story 1 - 로그인 없이 우리 동네 알림을 켜고, 바꾸고, 끈다 (Priority: P1)

**Goal**: 시민이 홈에서 동네와 거리를 골라 알림을 켜고 마이에서 바꾸고 끈다.

**Independent Test**: 로그인하지 않은 안드로이드 휴대폰에서 켜고, 마이에서 거리를 바꾸고, 끈다. 끈 뒤 `push_devices`가 0건인지 본다. 시작하기 전에 `quickstart.md` 4장의 1번과 2번처럼 연다.

- [X] T014 [US1] Penpot "v3 UX 개편 (12/22)"에서 시연 휴대폰 등록, 시연 휴대폰의 켠 직후 문구, 숨긴 경보의 알림, 관제의 보낸 대수를 `spec.md`에 맞추고 한 장으로 보여 확인받는다(FR-005, FR-012, FR-014a, FR-021)

### 시험 먼저

- [X] T015 [P] [US1] `F/utils/pushState.test.js`에 상태 여섯 가지와 겹칠 때의 순서를 시험으로 쓴다(`contracts/frontend-push.md` 3장)
- [X] T016 [P] [US1] `F/utils/region.test.js`에 좌표를 소수 셋째 자리로 줄이기, 행정동을 법정동으로 바꾸기, 읍과 면 코드, 같은 곳을 하나로 합치기를 시험으로 쓴다(`contracts/frontend-push.md` 5장)

### 만들기

- [X] T017 [P] [US1] `F/api/push.js`에 여섯 요청과 목 자료를 만든다. 로그인 토큰을 붙이지 않게 `F/api/client.js`에 선택값 하나를 더하고, 관리자 요청 두 개에만 토큰을 붙인다(`contracts/push-api.md`)
- [X] T018 [P] [US1] `F/utils/region.js`를 만든다(T016)
- [X] T019 [US1] `F/utils/pushState.js`와 `F/composables/usePushAlerts.js`의 `turnOn`, `change`, `turnOff`를 만든다. 누른 즉시 권한을 묻고, 끌 때 떠 있는 우리 알림을 닫는다(`contracts/frontend-push.md` 3장, T015, T017)
- [X] T020 [US1] `../frontend/public/push-sw.js`를 빈 처리기로 만들어 `../frontend/vite.config.js`의 `importScripts`와 `globIgnores`에 잇고, 빌드한 `sw.js`에 붙었는지와 미리 저장하는 목록에 없는지를 `../frontend/scripts/check-push-sw.mjs`로 확인한다(`research.md` 3장). 새 화면을 적용하는 지금 동작이 그대로인지도 본다
- [X] T021 [US1] `F/components/push/PushSetupSheet.vue`에 동네와 거리 고르기를 만든다. 지금 위치는 시민이 누른 때만 쓴다(FR-003, FR-004, T018, T019)
- [X] T022 [US1] `F/components/push/PushHomeCard.vue`를 만들어 `F/views/HomeView.vue`에 넣는다. 허용 창이 저절로 뜨지 않고, 켠 휴대폰에는 안내가 보이지 않으며, 켠 직후 안내를 보인다(FR-002, FR-005, T021)
- [X] T023 [US1] `F/components/push/PushMyRow.vue`를 만들어 `F/views/MyView.vue`의 로그인 전과 뒤 화면에 넣는다(FR-006, T021)
- [X] T024 [US1] `F/composables/usePushAlerts.js`에 `syncOnOpen`의 2번부터 4번까지를 더하고 `F/App.vue`에서 부른다. 막은 휴대폰은 꺼짐으로, 서버가 모르는 휴대폰은 다시 등록, 못 보낸 끄기는 다시 보낸다(`contracts/frontend-push.md` 4장, T019)

**Checkpoint**: 안드로이드에서 켜기, 바꾸기, 끄기가 되고 360px 폭에서 깨지지 않는다. 배포 서버에는 아직 키를 넣지 않는다.

---

## Phase 4: User Story 2 - 경보가 뜨면 알림을 받고 바로 상세를 본다 (Priority: P1)

**Goal**: 거리 안에 경보가 공개되면 화면이 꺼진 휴대폰에 알림이 오고, 누르면 상세가 열린다.

**Independent Test**: `quickstart.md` 4장의 2번과 3번. 거리 밖 경보와 시연 휴대폰이 아닌 휴대폰에는 오지 않는지도 본다.

### 시험 먼저

- [X] T025 [P] [US2] `BT/push/application/PushPlannerTest.java`에 `T-1`, `T-2`, `T-5`의 보내는 대상 부분, 켜기 전 경보, 기다림을 시험으로 쓴다. 시각은 고정한 `Clock`으로 옮긴다(`quickstart.md` 2장)
- [X] T026 [P] [US2] `BT/push/application/PushMessageComposerTest.java`에 `contracts/push-delivery.md` 2장의 문구, 모르는 항목 빼기, 이름이 들어가지 않는지, 애플에는 정보가 없는지, `T-6`, `1900`바이트 한도를 시험으로 쓴다
- [X] T027 [P] [US2] `BT/push/application/PushSenderTest.java`에 다시 보내는 간격, 그만두는 때, 받았을 수도 있는 휴대폰, `T-4`의 404와 410, 보내던 중 끈 휴대폰, 서버를 다시 켠 뒤 이어 보내기를 가짜 `PushGateway`로 시험한다
- [X] T028 [P] [US2] `BT/push/api/AdminPushControllerTest.java`에 `T-5`의 권한 부분과 대수 응답을 시험으로 쓴다(`contracts/push-api.md` 5장과 6장)
- [X] T029 [P] [US2] `F/utils/pushSw.test.js`에서 `../frontend/public/push-sw.js`를 불러 상태 확인 결과별 글, 3초 넘김, 밤 시각, 눌렀을 때 열린 창이 있을 때와 없을 때를 시험한다(`contracts/frontend-push.md` 1장)

### 만들기

- [X] T030 [P] [US2] `B/alert/application/AlertQueryService.java`에 읽기 메서드 세 개를 더한다. 이미 있는 메서드는 바꾸지 않는다(`contracts/push-delivery.md` 6장)
- [X] T031 [P] [US2] `B/push/domain/PushAlert.java`, `B/push/domain/PushDelivery.java`와 `B/push/infra/PushAlertRepository.java`, `B/push/infra/PushDeliveryRepository.java`를 만든다. `data-model.md`의 `PushAlert.alertId`, `PushAlert.test`, `PushAlert.firstSeenAt`, `PushAlert.targetedAt`, `PushAlert.sentCount`, `PushAlert.failedCount`, `PushAlert.releasedSentCount`, `PushAlert.releasedFailedCount`, `PushDelivery.deviceId`, `PushDelivery.alertId`, `PushDelivery.topic`, `PushDelivery.withPerson`, `PushDelivery.reached`, `PushDelivery.hiddenDone`, `PushDelivery.pending`, `PushDelivery.attempts`, `PushDelivery.nextAttemptAt`, `PushDelivery.giveUpAt`을 따른다
- [X] T032 [US2] `B/push/application/PushMessageComposer.java`를 만든다(T026, T030)
- [X] T033 [US2] `B/push/application/PushPlanner.java`에 공개된 경보 찾기, 기다림, 받을 휴대폰 고르기를 만든다(`contracts/push-delivery.md` 4장 3번, `research.md` 7장, T025, T030, T031)
- [X] T034 [US2] `B/push/application/PushSender.java`에 보내기와 결과 적기를 만든다. HTTP를 기다리는 동안 DB 연결을 잡지 않는다(`research.md` 8장, T027, T031, T032)
- [X] T035 [US2] `B/push/config/PushWorker.java`에 전용 스레드 하나로 5초마다 도는 작업을 만든다. 한 단계가 실패해도 나머지를 하고, 서버를 끌 때 멈춘다(`research.md` 6장, T033, T034)
- [X] T036 [P] [US2] `B/push/api/AdminPushController.java`에 시연 휴대폰 등록과 대수 조회를 만든다. 누가 등록했는지 남기지 않는다(T028, T031)
- [X] T037 [US2] `../frontend/public/push-sw.js`에 `ALERT` 받기와 누르기를 만들고 `../frontend/public/push-badge.png`를 더한다(T020, T029)
- [X] T038 [US2] `F/App.vue`가 `OPEN_ALERT`를 받아 `from=push`로 상세를 열고, `F/utils/navigation.js`가 알림으로 처음 연 상세 밑에 홈을 깐다. `F/utils/navigation.test.js`에 뒤로 가기를 더한다(`contracts/frontend-push.md` 2장)
- [X] T039 [P] [US2] `F/components/admin/DemoDevicePanel.vue`를 만들어 `F/views/admin/AdminToolsView.vue`에 넣고 `F/views/admin/MockAlertView.vue`의 알림 문구를 고친다(FR-012, T014, T017)
- [X] T040 [P] [US2] `F/components/admin/PushCounts.vue`를 만들어 `F/views/admin/AdminDashboardView.vue`에 넣는다(FR-021, T017)
- [X] T041 [US2] 안드로이드 휴대폰으로 `quickstart.md` 4장의 1번부터 3번과 6번(밤 무음)을 확인하고 5장의 표에 적는다. TEST 경보와 시연 휴대폰만 쓴다. 안드로이드폰이 없어 맥의 `pwa-probe` 가상 안드로이드로 본다

**Checkpoint**: 화면을 끈 안드로이드에 TEST 알림이 오고 누르면 상세가 열린다.

---

## Phase 5: User Story 3 - 경보가 해제되면 처음 알림이 해제 알림으로 바뀐다 (Priority: P1)

**Goal**: 해제하거나 숨기면 알림함에 실종자 정보가 남지 않는다.

**Independent Test**: `quickstart.md` 4장의 4번, 5번, 7번.

### 시험 먼저

- [X] T042 [P] [US3] `BT/push/application/PushReleaseTest.java`에 `T-3`을 시험으로 쓴다. 005의 해제와 파기를 그대로 부르고, 묶인 경보, 각각 보낸 뒤 묶은 경보, 하루 동안 실패, 받지 않은 휴대폰을 넣는다
- [X] T043 [P] [US3] `BT/push/application/PushHiddenTest.java`에 `T-7`을 시험으로 쓴다. 숨김, 기한 만료, 다시 보임, 또 숨김, 그 뒤 해제와 숨긴 동안 아직 못 보낸 경보 알림을 넣는다
- [X] T044 [P] [US3] `F/utils/pushSw.test.js`에 `RELEASED`와 `HIDDEN`, 떠 있는 알림이 없을 때, 늦게 온 `ALERT`를 더한다(T029)

### 만들기

- [X] T045 [US3] `B/push/application/PushPlanner.java`에 해제와 숨김 찾기를 더한다. 해제를 먼저 본다(`contracts/push-delivery.md` 4장 1번과 2번, T033, T042, T043)
- [X] T046 [US3] `B/push/application/PushSender.java`에 해제 알림을 받은 즉시 기록 지우기, 하루 뒤 지우기, 숨긴 뒤 문구의 끝맺음을 더한다(`data-model.md` 3장 상태 변화, T034)
- [X] T047 [US3] `../frontend/public/push-sw.js`에 `RELEASED`와 `HIDDEN`을 더한다(T037, T044)
- [X] T048 [US3] `F/composables/usePushAlerts.js`의 `syncOnOpen`에 해제된 경보의 알림 닫기를 더하고, 앱을 다시 앞으로 가져왔을 때와 수색 저장소가 해제를 알았을 때(`handleAlertReleased`)도 부른다(FR-017a, T024)
- [X] T049 [US3] `F/views/AlertDetailView.vue`에서 알림으로 들어온 `404`를 "경보가 해제됐어요" 화면으로 보인다. 앱이 열려 있을 때와 닫혀 있을 때를 모두 본다(`contracts/frontend-push.md` 2장)
- [X] T050 [US3] 안드로이드 휴대폰으로 `quickstart.md` 4장의 4번, 5번, 7번을 확인하고 5장의 표에 적는다. 5번에서 브라우저가 대신 띄우는 알림이 보이면 `research.md` 12장대로 바꾼다

**Checkpoint**: 서버 자동 시험 `T-1`~`T-8`이 모두 통과한다. 여기까지 병합한 뒤에 배포 서버에 키를 넣을 수 있다.

---

## Phase 6: User Story 4 - 알림을 바로 켤 수 없는 휴대폰에서도 켜는 길을 안내받는다 (Priority: P2)

**Goal**: 아이폰, 알림을 막은 휴대폰, 받을 수 없는 브라우저에서 다음에 할 일이 보인다.

**Independent Test**: `quickstart.md` 6장의 6번.

- [X] T051 [US4] `F/components/push/PushHelpSheet.vue`에 아이폰에서 홈 화면에 추가하는 순서와 다시 켜는 방법을 만들고, "알림 없이 볼게요"로 닫히게 한다(FR-018, FR-019)
- [X] T052 [US4] `F/components/push/PushHomeCard.vue`와 `F/components/push/PushMyRow.vue`에서 상태에 맞는 안내를 연다. 받을 수 없는 브라우저에는 누를 수 없는 버튼 대신 글로 알린다(T022, T023, T051)

**Checkpoint**: 네 상태를 목 자료로 모두 볼 수 있고 360px 폭에서 깨지지 않는다.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T053 [P] `BT/push/PushLogAndDelayTest.java`에서 등록, 보내기, 실패를 모두 돌린 로그에 알림 주소, 동네, 옷, 장소가 없는지 보고, 전달 서비스가 모두 5초씩 답하지 않을 때와 평소의 발령, 해제 시간을 재어 `quickstart.md` 2장의 표에 적는다(FR-020, SC-006)
- [X] T054 [P] `02_design/erd.md`와 `02_design/api.md`의 옛 알림 설계를 이 기능의 테이블과 API로 바꾼다. `01_plan/usecase.md`의 UC-13과 맞는지도 본다
- [X] T055 [P] `../frontend`에서 `npm test`, `npm run lint`, `npm run build`를 통과시키고 360px 폭의 시민 화면과 PC 관리자 화면을 확인한다(FR-022)
- [X] T056 사용자가 배포 서버 `.env`에 서명 키와 사이트 주소를 넣는다. US3까지 병합한 뒤에 하고, 값은 대화와 MR에 옮기지 않는다(`quickstart.md` 5장 1번)
- [ ] T057 iOS 16.6 이상 아이폰으로 `quickstart.md` 5장의 2번부터 5번을 확인하고 표에 적는다. 처음 알림이 아홉 번 모두 사라질 때만 `ONDONGNE_PUSH_APPLE_DETAILS`를 켠다(FR-013, FR-015)
- [ ] T058 TEST 경보 10번으로 도착 시간과 남은 정보를 재어 `quickstart.md` 7장의 표에 적는다(SC-002~SC-005)
- [ ] T059 상대(A)가 다른 기기에서 `quickstart.md` 6장의 7개 항목을 따라 확인한다(헌법 IV). 작성자가 대신 체크하지 않는다
- [ ] T060 처음 보는 5명이 설명 없이 1분 안에 알림을 켜는지 재고 걸린 시간만 `quickstart.md` 7장에 적는다(SC-001). 끝나면 그 휴대폰의 알림을 끈다

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1**: 바로 시작할 수 있다
- **Phase 2**: Phase 1 뒤. 모든 사용자 스토리가 이 단계를 기다린다
- **Phase 3 (US1)**: Phase 2 뒤. T014는 언제든 할 수 있다
- **Phase 4 (US2)**: 서버 작업 T025~T028, T030~T036은 Phase 2 뒤에 할 수 있다. 화면 작업은 US1의 T017, T020을, 휴대폰 확인 T041은 US1 전체를 기다린다
- **Phase 5 (US3)**: US2 뒤
- **Phase 6 (US4)**: US1 뒤. US2, US3과 나란히 할 수 있다
- **Phase 7**: US1~US4 뒤. T054는 Phase 2 뒤에 언제든, T056은 US3 뒤에, T057과 T058은 T056 뒤에 한다

### 같은 파일을 여러 번 고치는 곳

| 파일 | 순서 |
| --- | --- |
| `B/push/application/PushPlanner.java` | T033, T045 |
| `B/push/application/PushSender.java` | T034, T046 |
| `../frontend/public/push-sw.js` | T020, T037, T047 |
| `F/utils/pushSw.test.js` | T029, T044 |
| `F/composables/usePushAlerts.js` | T019, T024, T048 |
| `F/App.vue` | T024, T038, T048 |
| `F/components/push/PushHomeCard.vue`, `PushMyRow.vue` | T022와 T023, 그다음 T052 |

### Parallel Opportunities

- Phase 1: T001, T002, T003
- Phase 2: T005 뒤에 T006, T007, T008을 함께 쓰고, T009, T011, T012를 함께 한다
- US1: T015, T016, T017
- US2: 시험 T025~T029를 함께 쓴다. T030, T031 뒤에 T036과 서버 작업을, 화면은 T039와 T040을 나란히 할 수 있다
- US3: T042, T043, T044
- Phase 7: T053, T054, T055

## Parallel Example: User Story 2

```text
서버: T030 경보 읽기 메서드, T031 저장
화면: T039 시연 휴대폰 등록, T040 보낸 대수
시험: T025 대상, T026 문구, T027 보내기, T028 권한, T029 서비스 워커
```

---

## Implementation Strategy

### MVP

US1부터 US3까지가 한 묶음이다. US2에서 멈추면 해제해도 잠금 화면에 실종자 정보가 남으므로 시민에게 켜지 않는다. 키를 넣지 않은 배포 서버에서는 US1, US2를 병합해도 시민 화면이 달라지지 않는다.

### 브랜치와 MR

| 브랜치 | 작업 | 저장소 |
| --- | --- | --- |
| `feature/007-base` | T001~T013 | backend |
| `feature/007-us1` | T014~T024 | frontend |
| `feature/007-us2` | T025~T041 | backend, frontend |
| `feature/007-us3` | T042~T050 | backend, frontend |
| `feature/007-us4` | T051, T052 | frontend |
| 남은 확인 | T053~T060 | 고친 저장소 |

서버와 화면이 함께 바뀌면 서버 MR을 먼저 병합한다. 마이그레이션 번호는 병합 직전에 다시 확인한다.

### 요구사항이 들어간 작업

표에 없는 T002, T004, T005, T014, T020, T030, T031, T054, T056은 여러 요구사항이 함께 쓰는 준비, 시안, 문서 작업이다.

| 요구사항 | 작업 |
| --- | --- |
| FR-001 | T008, T013, T017, T023 |
| FR-001a | T003, T008, T012, T013 |
| FR-002, FR-005 | T022 |
| FR-003 | T011, T013, T016, T018, T021 |
| FR-004 | T021 |
| FR-006 | T015, T023, T024 |
| FR-007 | T008, T013, T019, T024, T027, T034 |
| FR-008, FR-009 | T025, T033 |
| FR-010 | T026, T032 |
| FR-011 | T029, T037, T038 |
| FR-012 | T025, T028, T033, T036, T039 |
| FR-013 | T026, T029, T032, T037, T041, T057 |
| FR-014 | T042, T045, T046, T047 |
| FR-014a | T043, T044, T045~T047, T050 |
| FR-015 | T026, T032, T042, T047, T049, T057 |
| FR-016 | T029, T037, T044, T050 |
| FR-017 | T035, T042, T046, T053 |
| FR-017a | T048 |
| FR-018 | T051, T052 |
| FR-019 | T051, T052, T059 |
| FR-020 | T001, T006, T007, T009, T010, T053 |
| FR-021 | T028, T036, T040 |
| FR-022 | T055 |
| SC-001 | T060 |
| SC-002, SC-003, SC-004, SC-005 | T058 |
| SC-006 | T053 |

## Notes

- 시험을 먼저 쓰고 실패하는 것을 본 뒤 만든다
- 실제 시민에게 시험 알림을 보내지 않는다. 자동 시험은 전달 서비스를 부르지 않는다(헌법)
- 시험 기록과 로그에 알림 주소, 키, 좌표를 남기지 않는다(헌법 III)
- 끝난 작업은 이 파일에서 바로 체크한다. 상대가 할 T059는 상대가 체크한다

## Phase 8: Convergence

- [X] T061 `02_design/erd.md`에 남은 `NOTIFICATIONS` 관계 두 줄을 지우고, `02_design/api.md`의 모의 경보 발령에서 "알림을 보내지 않는다"를 시연 휴대폰에만 보낸다고 고친다 per T054, FR-012 (partial)
