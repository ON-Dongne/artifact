---

description: "001 경보 발령·조회, 착의 추출 작업 목록"
---

# Tasks: 실종경보 모의 발령과 시민 조회, 인상착의 추출

**Input**: Design documents from `/specs/001-alert-appearance/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: spec "확인 방법"이 요청한 서버 자동 테스트 T-1, T-2, T-3만 만든다. 화면 동작은 [quickstart.md](./quickstart.md)의 재현 절차로 상대(B)가 확인한다.

**Organization**: 사용자 스토리별로 묶는다. 각 스토리는 따로 구현하고 따로 확인할 수 있다.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 동시에 해도 된다(다른 파일, 끝나지 않은 작업에 의존하지 않음)
- **[Story]**: 해당 사용자 스토리(US1~US5)
- 설명에 정확한 파일 경로를 적는다

## Path Conventions

- 코드는 artifact가 아닌 같은 부모 폴더의 두 저장소에 있다(plan.md Structure Decision). artifact 안에 `frontend/`, `backend/` 폴더를 만들지 않는다.
- 서버: `../backend/` · Java 패키지 경로 `../backend/src/main/java/com/ondongne/`
- 화면: `../frontend/src/`
- 브랜치와 MR: Phase 1·2는 `feature/001-base`, 스토리마다 `feature/001-us1`… (SDD.md "이슈·브랜치·MR"). 서버와 화면이 같이 바뀌면 두 MR이 서로를 적는다.
- `../frontend/src/api/client.js`, 레이아웃, 라우터 가드는 B 소유라 고치지 않는다(기능 분담 7장, research 7절).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 서버 저장소 초기화. 지금 `../backend`에는 README만 있다.

- [X] T001 Spring Initializr 기본 안정판(실제 4.2.1, Gradle Groovy DSL, Java 17 대상 — 툴체인 대신 `options.release = 17`)으로 `../backend/build.gradle`, `../backend/settings.gradle`, Gradle Wrapper, `../backend/src/main/java/com/ondongne/OndongneApplication.java`를 만든다. 의존성은 Web, Data JPA, Validation, Flyway(+ PostgreSQL 모듈), PostgreSQL 드라이버, 테스트용 Spring Boot Test·Testcontainers(PostgreSQL)이다. 보안 의존성은 넣지 않는다(research 7절 C2 순서)
- [X] T002 [P] `../backend/.gitignore`에 `.env`, `build/`, `.gradle/`, `uploads/`를 넣고, `../backend/.env.example`에 키 이름만 적는다: `OPENAI_API_KEY`, `OPENAI_MODEL=gpt-6-luna`, `DB_URL`, `DB_USERNAME`, `DB_PASSWORD`, `ONDONGNE_UPLOAD_DIR`, `ONDONGNE_SEED_LAT`, `ONDONGNE_SEED_LNG`, `ONDONGNE_CORS_ORIGINS` (research 1-7). `git check-ignore .env`로 확인한다
- [X] T003 [P] 로컬 개발용 PostgreSQL 16 서비스 `db`(사용자·DB 이름 `ondongne`, 볼륨 사용)를 `../backend/compose.yaml`에 정의한다
- [X] T004 `../backend/src/main/resources/application.yml`(공통: `spring.config.import=optional:file:.env[.properties]`, `ddl-auto=validate`, Flyway 위치 `classpath:db/migration`(하위 도메인 폴더까지 읽음), 시간대 Asia/Seoul, multipart 최대 파일 5MB·요청 6MB), `application-local.yml`, `application-prod.yml`을 만든다 (research 1-4, 1-7)
- [X] T005 [P] 개발 서버가 `/api`를 `http://localhost:8080`으로 넘기도록 `../frontend/vite.config.js`에 `server.proxy`를 더한다(`VITE_USE_MOCK=false`로 실제 서버를 부를 때 필요)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 모든 스토리가 쓰는 C1 뼈대, C3 데이터와 시드, C7 배포. `feature/001-base` MR로 묶어 B보다 먼저 병합한다(기능 분담 4장).

**⚠️ CRITICAL**: 이 단계가 끝나야 사용자 스토리를 시작할 수 있다

### C1 공통

- [X] T006 [P] [contracts/common.md](./contracts/common.md)의 오류 응답을 `../backend/src/main/java/com/ondongne/common/error/ErrorCode.java`(`INVALID_INPUT`, `UNAUTHORIZED`, `FORBIDDEN`, `ALERT_NOT_FOUND`, `SEED_ALREADY_ACTIVE`, `PAYLOAD_TOO_LARGE`, `INTERNAL_ERROR`), `ErrorResponse.java`(`status`, `code`, `message`, `fieldErrors`), `BusinessException.java`로 만든다
- [X] T007 `../backend/src/main/java/com/ondongne/common/error/GlobalExceptionHandler.java`를 만든다. Bean Validation 오류는 `fieldErrors`의 `reason`(`REQUIRED`, `INVALID_FORMAT`, `OUT_OF_RANGE`, `TOO_LARGE`, `UNSUPPORTED_TYPE`)으로 바꾸고, 업로드 크기 초과는 413으로 보낸다. 응답과 로그에 입력값·스택 트레이스를 넣지 않는다 (T006 다음)
- [X] T008 [P] `../backend/src/main/java/com/ondongne/common/config/TimeConfig.java`에 `Clock` 빈을 두고, Jackson이 시각을 `+09:00` ISO 8601로 내보내게 한다 (contracts/common.md 경로와 형식)
- [X] T009 [P] `../backend/src/main/java/com/ondongne/common/config/CorsConfig.java`에 `ONDONGNE_CORS_ORIGINS`의 출처만 허용하는 CORS 설정을 둔다(local 프로필용)
- [X] T010 [P] `../backend/src/main/java/com/ondongne/common/logging/RequestLogFilter.java`를 만든다. 메서드·경로 템플릿·상태 코드·소요 시간만 남기고 쿼리 문자열(좌표)과 본문은 남기지 않는다 (research 1-8, FR-025)

### C3 데이터

- [X] T011 `../backend/src/main/resources/db/migration/alert/V202612201500__create_alert_tables.sql`에 네 테이블을 만든다. 각 열의 형식·필수·범위·UNIQUE·FK·인덱스는 data-model.md를 따른다. `alerts`는 data-model.md `alerts.source`, `alerts.is_seed`, `alerts.status`, `alerts.region_name`, `alerts.last_seen_addr`, `alerts.last_seen_lat`, `alerts.last_seen_lng`, `alerts.raw_message`, `alerts.issued_at`, `alerts.released_at`, `alerts.issued_by`(FK 없음)이다. `missing_persons`는 data-model.md `missing_persons.alert_id`, `missing_persons.missing_at`, `missing_persons.name_masked`, `missing_persons.gender`, `missing_persons.age`, `missing_persons.photo_path`이다. `appearances`는 data-model.md `appearances.person_id`, `appearances.extract_status`, `appearances.height_cm`, `appearances.body_type_text`, `appearances.body_type_level`, `appearances.top`, `appearances.top_color_key`, `appearances.bottom`, `appearances.bottom_color_key`, `appearances.shoes`, `appearances.shoes_color_key`, `appearances.features`, `appearances.rejected_fields`, `appearances.model`, `appearances.extracted_at`이다. `app_meta`는 data-model.md `app_meta.meta_key`, `app_meta.meta_value`이다. 열거형 값은 CHECK 제약으로 막는다
- [X] T012 [P] `../backend/src/main/java/com/ondongne/alert/domain/`에 열거형 `AlertSource`(data-model.md `alerts.source`), `AlertStatus`(data-model.md `alerts.status`), `ExtractStatus`(data-model.md `appearances.extract_status`), `BodyTypeLevel`(data-model.md `appearances.body_type_level`), `Gender`(data-model.md `missing_persons.gender`)를 만든다
- [X] T013 `../backend/src/main/java/com/ondongne/alert/domain/`에 JPA 엔티티 `Alert.java`, `MissingPerson.java`, `Appearance.java`, `AppMeta.java`를 T011 열과 같게 만들고, 미상은 `null`로 둔다(data-model.md 인상착의 절). 실종자 행이 없는 해제 경보도 읽을 수 있게 관계를 선택적으로 둔다 (T011, T012 다음)
- [X] T014 `../backend/src/main/java/com/ondongne/alert/infra/`에 `AlertRepository`(진행 중 목록 조회, `is_seed`·`ACTIVE` 존재 확인), `MissingPersonRepository`, `AppearanceRepository`, `AppMetaRepository`를 만든다 (T013 다음)
- [X] T015 [P] `../backend/src/main/java/com/ondongne/alert/infra/LocalPhotoStorage.java`를 만든다. `${ONDONGNE_UPLOAD_DIR}/alerts/{alertId}/` 아래 저장·읽기를 맡고, 저장 경로는 data-model.md `missing_persons.photo_path` 형식의 상대 경로로 돌려준다 (research 2-6)

### 착의 사전과 원문 대조 (시드와 US4가 같이 씀)

- [X] T016 [P] `../backend/src/main/resources/appearance/lexicon.json`을 [contracts/appearance-extraction.md](./contracts/appearance-extraction.md)의 사전 모양으로 만든다. 색은 `../frontend/src/utils/appearance3d.js`의 색 이름을 모두 옮기고, 품목(상의·하의·신발·모자·안경 등)과 체형 묶음을 채운다. `건장한`은 체형 사전에 넣지 않는다
- [X] T017 [P] T-3 자동 테스트를 `../backend/src/test/java/com/ondongne/alert/domain/AppearanceValidatorTest.java`에 쓴다. contracts/appearance-extraction.md "T-3 고정 사례" 6건과 spec US4 시나리오 2·3을 넣는다. 구현 전에 실패하는지 확인한다 (FR-009)
- [X] T018 `../backend/src/main/java/com/ondongne/alert/domain/Lexicon.java`(T016 로딩)와 `AppearanceValidator.java`를 만든다. contracts/appearance-extraction.md "원문 대조 규칙" 1~6번대로 data-model.md `appearances.top`, `appearances.bottom`, `appearances.shoes`, `appearances.height_cm`, `appearances.body_type_text`, `appearances.body_type_level`, `appearances.features`를 판정한다. 색 키(data-model.md `appearances.top_color_key`, `appearances.bottom_color_key`, `appearances.shoes_color_key`)와 data-model.md `appearances.rejected_fields`를 채우고, 언어 모델은 부르지 않는다. T017이 통과해야 한다 (T016, T017 다음)

### C3·C8 시드

- [X] T019 [P] `../backend/src/main/resources/seed/test-alert.json`을 만든다. 진행 중 TEST 경보 1건과 해제 TEST 경보 1건이고, 해제 건에는 실종자·착의가 없다. 진행 건의 원문은 스토리보드 v2 1단계 원문(`170cm, 마른 체형, 검정 반소매, 남색 반바지, 흰머리`)이고, 장소는 `역삼공원 정문`, 가린 이름·성별·나이·실종 일시를 넣는다. 착의 결과는 신발이 미상이다. `../backend/src/main/resources/seed/test-person.png`에는 실사가 아닌 가상 인물 일러스트를 둔다 (research 2-4)
- [X] T020 `../backend/src/main/java/com/ondongne/alert/application/SeedAlertService.java`를 만든다. `createSeed()`는 T019를 읽어 경보·실종자·착의를 새 번호로 만들고 data-model.md `alerts.is_seed`를 `true`로, data-model.md `alerts.source`를 `TEST`로 한다. 좌표는 `ONDONGNE_SEED_LAT/LNG`(기본 37.5006, 127.0364), 사진은 T015로 복사하고 착의는 T018을 거친다 (T014, T015, T018, T019 다음)
- [X] T021 `../backend/src/main/java/com/ondongne/alert/application/SeedInitializer.java`(ApplicationRunner)를 만든다. data-model.md `app_meta.meta_key` `seed.initialized`가 없을 때만 T020을 실행하고 표시를 남긴다. 재시작하면 다시 만들지 않는다 (FR-006, T020 다음)

### B가 쓰는 조회 메서드

- [X] T022 `../backend/src/main/java/com/ondongne/alert/application/AlertQueryService.java`에 `isActive(alertId)`를 만든다. 다른 도메인(002·004)이 경보 상태를 확인하는 유일한 입구다 (contracts/alerts.md "B가 쓰는 방법", T014 다음)

### 테스트 기반

- [X] T023 [P] `../backend/src/test/java/com/ondongne/support/PostgresTestBase.java`(Testcontainers PostgreSQL 16, 정적 컨테이너 재사용)와 `../backend/src/test/resources/application-test.yml`을 만든다. 테스트 픽스처의 좌표·원문은 가상 값이다

### C7 1차 배포

- [X] T024 [P] `../backend/Dockerfile`(Java 17 런타임, 빌드된 jar 실행)과 `../backend/compose.prod.yaml`(nginx, backend, db, 업로드 볼륨, `.env` 주입)을 만든다 (research 4절)
- [X] T025 [P] `../backend/deploy/nginx.conf`를 만든다. `/`는 `../frontend` 빌드 결과(정적, SPA fallback), `/api`는 backend로 넘기고, 80→443으로 바꾸고, Let's Encrypt 인증서 경로를 쓴다
- [X] T026 `../backend/deploy/deploy.sh`를 만든다. 프론트 `npm run build` 결과 복사, `./gradlew bootJar`, `docker compose -f compose.prod.yaml up -d` 순서이고 certbot 최초 발급 절차를 주석으로 단다 (T024, T025 다음)
- [X] T027 서버(SSAFY 제공 EC2와 도메인, 없으면 개인 VM과 무료 동적 DNS)에 T026으로 배포한다. 배포 주소를 [quickstart.md](./quickstart.md)의 `{배포 주소}`에 적고, 카카오 개발자 콘솔의 JS 키 허용 도메인에 더한다 (C7, research 4절)

**Checkpoint**: `./gradlew test`가 T-3을 포함해 통과하고, 빈 DB로 처음 띄우면 시드 2건이 생기며, 재시작해도 늘지 않는다. 배포 주소가 HTTPS로 열린다. 여기까지 `feature/001-base`로 병합하고 B에게 알린다.

---

## Phase 3: User Story 1 - 시민이 주변의 진행 중인 경보를 찾는다 (Priority: P1) 🎯 MVP

**Goal**: 로그인 없이 홈에서 반경 안의 진행 중 경보를 지도 핀과 카드(사진, 착의 태그, 거리, TEST 배지)로 본다.

**Independent Test**: 배포 주소에 비로그인으로 접속해 시드 TEST 경보가 핀과 카드로 보이고 해제 시드는 보이지 않는다. 위치를 거부하면 최근 발령순이고 거리는 없다 (quickstart R1, R2).

### 서버

- [X] T028 [P] [US1] `../backend/src/main/java/com/ondongne/alert/domain/GeoDistance.java`에 하버사인 직선거리(km, 소수 첫째 자리 반올림)를 만든다 (spec Assumptions)
- [X] T029 [P] [US1] `../backend/src/main/java/com/ondongne/alert/api/dto/AlertSummaryResponse.java`를 [contracts/alerts.md](./contracts/alerts.md) 목록 응답 필드대로 만든다. `isTest`는 data-model.md `alerts.source`에서, `photoUrl`은 data-model.md `missing_persons.photo_path`가 있을 때만 `/api/alerts/{id}/photo`로 만들고, `appearanceTags`는 미상이 아닌 상의·하의·신발·특징 최대 4개다. 추출 중·실패면 빈 배열이다
- [X] T030 [US1] `AlertQueryService.listActive(lat, lng, radiusKm)`를 `../backend/src/main/java/com/ondongne/alert/application/AlertQueryService.java`에 더한다. 위치가 있으면 반경 안·거리순, 없으면 전체·data-model.md `alerts.issued_at` 내림차순이고 `distanceKm=null`이다. data-model.md `alerts.status`가 `ACTIVE`인 것만 고른다 (FR-013, FR-014, T028, T029 다음)
- [X] T031 [US1] `../backend/src/main/java/com/ondongne/alert/api/AlertController.java`에 `GET /api/alerts`를 만든다. `radiusKm`은 {1,2,3,5}만, 기본 2이다. `lat`·`lng`는 함께 있거나 함께 없어야 하고 그렇지 않으면 `400 INVALID_INPUT`이다(data-model.md 검증 규칙 요약). `Cache-Control: no-store`를 붙인다 (T030 다음)
- [X] T032 [US1] 같은 컨트롤러에 `GET /api/alerts/{alertId}/photo`를 만든다. 진행 중이고 사진이 있을 때만 T015로 읽어 원본 `Content-Type`과 `no-store`로 주고, 나머지는 `404 ALERT_NOT_FOUND`이다 (contracts/alerts.md, T031 다음)

### 화면

- [X] T033 [P] [US1] `../frontend/src/mocks/alerts.js`를 contracts/alerts.md 목록·상세 모양으로 고친다. `RELEASED` 경보는 목록 목에서 빼고, 상세 목은 404처럼 `null`을 준다. 격자 필드와 `searcherCount`도 뺀다
- [X] T034 [US1] `../frontend/src/api/alerts.js`의 `getAlerts`를 `{ lat, lng, radiusKm }`로 바꾼다. 위치가 없으면 쿼리를 보내지 않는다 (contracts/alerts.md, T033 다음)
- [X] T035 [P] [US1] `../frontend/src/components/alert/TestBadge.vue`(TEST 배지)와 `../frontend/public/images/person-placeholder.svg`(사진 대체 이미지)를 만든다
- [X] T036 [US1] `../frontend/src/components/alert/AlertCard.vue`를 고친다. 사진(실패하거나 없으면 대체 이미지), 착의 태그, TEST 배지를 그리고, 거리는 `distanceKm`가 `null`이면 숨긴다 (FR-013, T035 다음)
- [X] T037 [US1] `../frontend/src/views/HomeView.vue`를 고친다. 처음에는 위치 없이 불러 최근 발령순으로 먼저 보여 주고, 위치가 확인되면 반경을 넣어 다시 불러 거리순으로 바꾼다. 거부·실패면 위치 없이 둔다(`useGeolocation`의 FALLBACK 좌표는 지도 중심으로만 쓴다). 빈 결과는 "현재 진행 중인 경보가 없습니다"와 현재 반경을 보여 준다. 지도를 불러오지 못해도 카드 목록과 상세 이동은 된다 (FR-014, spec Edge Cases, research 2-1, T034, T036 다음)

**Checkpoint**: quickstart R1·R2가 통과한다. 배포 주소에서 시드 경보 목록이 나오면 기능 분담 8장 1단계 완료 조건을 채운다.

---

## Phase 4: User Story 2 - 시민이 실종자 상세와 인상착의를 확인한다 (Priority: P1)

**Goal**: 상세에서 원본 사진, 원문 전문, 실종 장소·일시, 가린 이름·성별·나이, 착의 칩, 출처, 얼굴 없는 3D(앞·옆·뒤, 미상 회색)를 본다.

**Independent Test**: 시드 경보 상세에서 quickstart R3의 항목이 모두 보이고, 신발이 회색이며 "참고용 착의 모델 (얼굴 비재현)" 배지가 있다.

### 서버

- [X] T038 [P] [US2] `../backend/src/main/java/com/ondongne/alert/api/dto/AlertDetailResponse.java`를 contracts/alerts.md 상세 응답대로 만든다. `sourceLabel`은 TEST면 `TEST · 모의 발령`이다. `missingPerson`은 data-model.md `missing_persons.missing_at`, `missing_persons.name_masked`, `missing_persons.gender`, `missing_persons.age`에서 채운다. `appearance`는 data-model.md `appearances.extract_status`가 `SUCCESS`일 때만 항목을 채우고 아니면 상태만 준다. `bodyType`은 `{ text, level }`, 의류는 `{ text, colorKey }`이다
- [X] T039 [US2] `AlertQueryService.getActiveDetail(alertId)`를 `../backend/src/main/java/com/ondongne/alert/application/AlertQueryService.java`에 더한다. data-model.md `alerts.status`가 `ACTIVE`가 아니거나 경보가 없으면 같은 `404 ALERT_NOT_FOUND`를 던진다 (FR-019, research 2-2, T038 다음)
- [X] T040 [US2] `../backend/src/main/java/com/ondongne/alert/api/AlertController.java`에 `GET /api/alerts/{alertId}`를 `no-store`로 더한다 (T039 다음)

### 화면

- [X] T041 [P] [US2] `../frontend/src/utils/appearance3d.js`를 고친다. 색은 문장에서 찾지 않고 서버 `colorKey`→색 값 표에서 고르고, 미상은 `#9CA3AF`이다. 체형은 `level`로 THIN 0.85·AVERAGE 1·HEAVY 1.2 폭을 쓰고, `null`이면 보통 폭이다. 키는 기존 비율 계산을 유지한다 (FR-016, research 5절)
- [X] T042 [US2] `../frontend/src/components/alert/Figure3D.vue`를 고친다. 얼굴 형상(눈·코·입·피부 질감)을 만들지 않고, 앞·옆·뒤 버튼과 드래그 회전을 두며, 위에 "참고용 착의 모델 (얼굴 비재현)" 배지를 고정한다. 체형 단계가 미상이면 "체형 미상"을 표시한다 (FR-016, 헌법 II, T041 다음)
- [X] T043 [P] [US2] `../frontend/src/components/alert/AppearanceChips.vue`를 고친다. 여섯 항목을 다 보여 주고 `null`은 회색 "미상"이다. 체형은 단계가 미상이어도 `bodyType.text`를 보여 주고, `PENDING`은 "추출 중", `FAILED`는 "추출 실패"로 보인다 (FR-010, clarify Q5)
- [X] T044 [P] [US2] `../frontend/src/utils/format.js`에 가린 이름·성별·나이 표기(없으면 "미상")와 실종 일시 표기를 더한다
- [X] T045 [US2] `../frontend/src/views/AlertDetailView.vue`를 고친다. 원본 사진(대체 이미지), 원문 전문, 실종 장소·일시, 기본 정보, 착의 칩, 출처, 3D를 그린다. 추출이 실패하면 원문 영역을 펼친다. 하단에는 002·004 버튼 컴포넌트를 끼울 빈 슬롯 `<div class="actions" data-slot="search-report-112">`를 둔다 (FR-015, FR-017, 스토리보드 v2 5-2절, T042, T043, T044 다음)
- [X] T075 [US2] 홈 지도의 경보 핀을 누르면 그 경보의 상세로 이동하게 한다. `../frontend/src/components/common/KakaoMap.vue`는 `alertId`가 있는 마커만 누를 수 있는 버튼으로 그리고(누르는 영역 44px 이상, 화면 낭독기용 이름) 누르면 `select-marker` 이벤트로 `alertId`를 알린다. `alertId`가 없는 내 위치 마커와 다른 화면의 지도(`pick`, `select-zone`)는 지금처럼 동작한다. `../frontend/src/views/HomeView.vue`는 경보 마커에 `alertId`를 넣고 이벤트를 받아 `/alerts/:id`로 이동한다 (FR-015, US2 인수 시나리오 1, T037, T045 다음)

**Checkpoint**: quickstart R3이 통과한다. US1과 이어서 홈→상세가 30초, 세 번 이하의 누름이다(SC-001).

---

## Phase 5: User Story 3 - 해제된 경보는 다시 보이지 않는다 (Priority: P1)

**Goal**: 해제된 경보는 서버가 목록·상세·사진에서 막고, 화면은 늦은 응답·뒤로 가기·새로 고침·주소 직접 접속에서 다시 보여 주지 않는다.

**Independent Test**: quickstart R4의 SQL로 경보를 해제한 뒤 네 가지 재현에서 실종자 정보가 한 번도 보이지 않는다(SC-005). 서버 T-2가 통과한다.

### 테스트 (T-2)

- [X] T046 [US3] T-2 자동 테스트를 `../backend/src/test/java/com/ondongne/alert/api/ReleasedAlertVisibilityTest.java`(T023 상속, MockMvc)에 쓴다. 진행 중 1건·해제 1건(실종자 행 있음/없음 두 경우)을 넣는다. 목록에 해제 건이 없는지, 해제 건과 없는 번호의 상세가 같은 `404 ALERT_NOT_FOUND` 본문인지, 해제 건 사진이 404인지, 세 응답 모두 `Cache-Control: no-store`인지 확인한다 (FR-019, T032, T040 다음)

### 화면

- [X] T047 [P] [US3] `../frontend/src/composables/useAlertFreshness.js`를 만든다. 경보 조회 요청마다 순번을 붙여 마지막으로 반영한 순번보다 오래된 응답을 버리고, 404를 받은 경보 번호를 모듈 단위 "종료 확인" 목록에 넣는다. 목록 응답에서 그 번호를 걸러 내는 함수를 준다 (research 2-3, FR-020)
- [X] T048 [US3] `../frontend/src/views/HomeView.vue`에 T047을 적용한다. 목록 응답은 순번 확인과 종료 확인 필터를 거쳐서만 그린다 (T037, T047 다음)
- [X] T049 [US3] `../frontend/src/views/AlertDetailView.vue`에 T047을 적용한다. 진입할 때마다 다시 요청하고, 응답 전에는 이전 경보 내용을 그리지 않는다(`keep-alive` 미사용). 404면 실종자 정보 없이 "종료되었거나 없는 경보입니다"만 보여 주고 번호를 종료 확인 목록에 넣는다 (spec US3 시나리오 2·3, T045, T047 다음)
- [X] T050 [P] [US3] `../frontend/vite.config.js`의 VitePWA 설정에 `workbox.navigateFallbackDenylist: [/^\/api/]`를 두고 `/api` 런타임 캐시를 두지 않는다 (research 2-3)

**Checkpoint**: T-2가 통과하고 quickstart R4 1~5가 통과한다.

---

## Phase 6: User Story 4 - 관리자가 시연용 경보를 발령하고 추출 결과를 확인한다 (Priority: P2)

**Goal**: 관리자가 S-09에서 목격 지점·원문·실종 일시·사진·기본 정보로 TEST 경보를 발령하고, 추출 결과를 고칠 수 없는 화면에서 확인한다. 시드 경보를 버튼으로 다시 만든다.

**Independent Test**: 시험용 관리자 로그인으로 quickstart R5 1~7이 통과한다. 서버 T-1이 통과한다.

**⚠️ 선행 조건**: B의 002 base(보안 설정, `/api/admin/**` 관리자 검사, 시험용 로그인)가 병합된 뒤 시작한다(spec Assumptions, research 7절).

### 테스트 (T-1)

- [X] T051 [US4] T-1 자동 테스트를 `../backend/src/test/java/com/ondongne/alert/api/AdminAlertAuthorizationTest.java`(T023 상속, MockMvc + `spring-security-test`)에 쓴다. `POST /api/admin/alerts/mock`과 `POST /api/admin/alerts/mock/seed`에 대해 관리자는 201, 일반 사용자는 403, 비로그인은 401이고, 거부된 경우 `alerts` 행 수가 늘지 않는지 확인한다. 언어 모델은 T055의 가짜 구현으로 바꾼다. 구현 전에 실패하는지 확인한다 (FR-003, FR-006a)

### 서버

- [X] T052 [US4] 실제 키로 `gpt-6-luna` Responses API에 [contracts/appearance-extraction.md](./contracts/appearance-extraction.md) 스키마를 `strict: true`로 한 번 보내 받아들여지는지 확인한다. 결과(받아들임/거부, 응답 시간)를 research.md 3-1 "남은 확인"에 적는다. 키와 원문은 기록하지 않는다 (research 3-1)
- [X] T053 [P] [US4] `../backend/src/main/java/com/ondongne/alert/api/dto/MockAlertRequest.java`를 Bean Validation으로 만든다. data-model.md `alerts.last_seen_lat`, `alerts.last_seen_lng`, `alerts.last_seen_addr`, `alerts.raw_message`, `missing_persons.missing_at`, `missing_persons.name_masked`, `missing_persons.gender`, `missing_persons.age`를 따른다. 이 요청에서만 `missingAt`이 현재 시각 이전이어야 한다는 규칙을 더한다(contracts/admin-alerts.md). `sendPush`, `targetType`은 받지 않는다
- [X] T054 [P] [US4] `../backend/src/main/java/com/ondongne/alert/domain/AppearanceExtractor.java` 인터페이스(원문 → 여섯 항목 또는 실패)와 `../backend/src/main/java/com/ondongne/alert/infra/OpenAiProperties.java`(`OPENAI_API_KEY`, `OPENAI_MODEL`, 연결 3초·전체 10초)를 만든다
- [X] T055 [US4] `../backend/src/main/java/com/ondongne/alert/infra/OpenAiAppearanceExtractor.java`를 Spring `RestClient`로 만든다. `POST /v1/responses`에 `reasoning.effort=none`과 contracts/appearance-extraction.md의 JSON 스키마를 보내고, 원문만 보내며 기본 정보는 보내지 않는다. 시간 초과·비정상 응답·스키마 불일치는 실패로 돌려주고 재시도하지 않는다. 테스트용 고정 응답 가짜 `../backend/src/test/java/com/ondongne/alert/support/FakeAppearanceExtractor.java`도 만든다 (T052, T054 다음)
- [X] T056 [P] [US4] `../backend/src/main/java/com/ondongne/common/config/AsyncConfig.java`에 추출 전용 스레드 풀(코어 2, 큐 20)을 둔다
- [X] T057 [US4] `../backend/src/main/java/com/ondongne/alert/infra/AppearanceRepository.java`에 조건부 갱신 메서드를 더한다. data-model.md `appearances.extract_status`가 `PENDING`이고 경보의 data-model.md `alerts.status`가 `ACTIVE`일 때만 결과를 쓰고, 갱신된 행 수를 돌려준다 (data-model.md 착의 추출 상태 전이, FR-021)
- [X] T058 [US4] `../backend/src/main/java/com/ondongne/alert/application/AppearanceExtractionService.java`를 만든다. `AlertIssuedEvent`를 `@TransactionalEventListener(AFTER_COMMIT)` + `@Async`로 받아 T055 → T018 → T057 순서로 처리한다. 실패면 `FAILED`, 갱신 0행이면 결과를 버린다. data-model.md `appearances.model`과 `appearances.extracted_at`를 채우고, 로그에는 `alertId`·상태·소요 시간·모델만 남긴다 (FR-010, FR-021, research 1-8, T055, T056, T057 다음)
- [X] T059 [US4] `../backend/src/main/java/com/ondongne/alert/application/MockAlertService.java`를 만든다. 경보(data-model.md `alerts.source`=`TEST`, `alerts.is_seed`=`false`, `alerts.status`=`ACTIVE`, `alerts.issued_by`=현재 사용자 ID), 실종자, 착의(`PENDING`)를 한 트랜잭션에 저장하고, 사진은 T015로 저장한 뒤 `AlertIssuedEvent`를 발행한다. 알림은 보내지 않는다 (FR-001, FR-004, FR-005, T053, T058 다음)
- [X] T060 [US4] `../backend/src/main/java/com/ondongne/alert/api/AdminAlertController.java`에 `POST /api/admin/alerts/mock`(multipart `data` + 선택 `photo`)을 만든다. 사진이 JPEG·PNG·WebP가 아니면 `400 UNSUPPORTED_TYPE`, 5MB 초과면 413이고, 성공하면 contracts/admin-alerts.md의 201 응답이다 (T059 다음)
- [X] T061 [US4] `SeedAlertService.recreate()`를 `../backend/src/main/java/com/ondongne/alert/application/SeedAlertService.java`에 더하고 `POST /api/admin/alerts/mock/seed`를 `AdminAlertController`에 더한다. data-model.md `alerts.is_seed`=`true`이고 data-model.md `alerts.status`=`ACTIVE`인 경보가 있으면 `409 SEED_ALREADY_ACTIVE`, 없으면 T020으로 새 번호를 만든다. 해제된 이전 시드는 건드리지 않는다 (FR-006a, T060 다음)

### 화면

- [X] T062 [P] [US4] `../frontend/src/api/admin.js`를 고친다. `createMockAlert(data, photo)`는 multipart로 보내는 임시 업로드 함수다. `client.js`와 같은 `VITE_API_BASE_URL`과 `Authorization` 규칙을 쓰고 `client.js`는 고치지 않는다(research 7절 C5). `recreateSeed()`를 더하고, 기존 `createTestAlert`와 그 목은 지운다. `releaseAlert`는 005 몫이라 그대로 둔다 (현재 `client.js`가 FormData를 직접 지원해 `request()`를 사용한다)
- [X] T063 [US4] `../frontend/src/views/admin/TestAlertView.vue`를 `../frontend/src/views/admin/MockAlertView.vue`로 옮겨 고친다. 지도 클릭으로 목격 지점을 고르고, 장소 설명·원문·실종 일시(필수)와 가린 이름·성별·나이·사진(선택)을 입력한다. `fieldErrors`는 항목 옆에 보여 준다. 발령 뒤에는 상세를 2초 간격으로 최대 15번 불러 결과 카드(항목별, 입력란 없음, TEST 배지)를 그린다. "시드 경보 다시 만들기" 버튼과 409 안내를 둔다. `sendPush`, 대상 구분 입력은 뺀다 (FR-001, FR-002, FR-011, contracts/admin-alerts.md, T062 다음)
- [X] T064 [US4] `../frontend/src/router/index.js`에서 `/admin/alerts/new`를 스토리보드 v2 경로 `/admin/mock`(이름 `admin-mock`, T063 화면)으로 바꾸고, `../frontend/src/views/admin/AdminDashboardView.vue`의 링크를 고친다. 가드는 건드리지 않는다 (기능 분담 7장, T063 다음; 현재 `/admin/mock` 라우트 정의는 `../frontend/src/router/routes/admin.js`에 분리됨)

**Checkpoint**: T-1이 통과하고 quickstart R5가 통과한다. 발령 후 홈 목록에 바로 나타난다(SC-002). 추출 실패에서도 발령 성공률이 100%다(SC-004).

---

## Phase 7: User Story 5 - 휴대폰 브라우저로 배포 주소에서 쓴다 (Priority: P2)

**Goal**: 다른 휴대폰에서 HTTPS 배포 주소로 홈·상세·발령 화면을 360px 이상 폭에서 깨짐 없이 쓴다.

**Independent Test**: quickstart R6.

- [X] T065 [US5] T026으로 US1~US4 결과를 배포 주소에 다시 배포하고, 다른 휴대폰 브라우저에서 인증서 경고 없이 열리고 위치 권한 요청이 뜨는지 확인한다 (FR-023, T027 다음)
- [X] T066 [P] [US5] 360px 폭에서 `../frontend/src/views/HomeView.vue`, `../frontend/src/components/alert/AlertCard.vue`의 가로 스크롤·겹침·44px 미만 터치 영역을 고친다 (FR-024)
- [X] T067 [P] [US5] 360px 폭에서 `../frontend/src/views/AlertDetailView.vue`, `../frontend/src/components/alert/Figure3D.vue`, `../frontend/src/components/alert/AppearanceChips.vue`를 같은 기준으로 고친다 (FR-024)
- [X] T068 [P] [US5] 360px 폭에서 `../frontend/src/views/admin/MockAlertView.vue`를 같은 기준으로 고친다 (FR-024)

**Checkpoint**: 상대가 다른 휴대폰으로 quickstart R6을 통과한다(SC-006).

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: 여러 스토리에 걸친 확인과 문서

- [X] T069 [P] `../artifact/02_design/api.md`의 경보·관리자 경보 행을 contracts/ 기준으로 고친다(`radiusKm`, 해제·없음 404, `/admin/alerts/mock`, `/mock/seed`, 사진 경로). 격자 관련 행은 건드리지 않는다
- [X] T070 [P] `../frontend/docs/screens.md`의 홈·상세·모의 발령 상태와 경로를 갱신한다(frontend 완료 기준 3)
- [X] T071 `../frontend`에서 `npm run build`와 `npm run lint`, `../backend`에서 `./gradlew test`를 돌려 모두 통과시킨다(SC-007)
- [X] T072 quickstart "로그 확인"으로 배포 서버 로그에 좌표·원문·키가 없는지 확인하고, 나오면 해당 로그 문을 고친다 (FR-025)
- [X] T073 실제 키가 들어간 서버에서 [quickstart.md](./quickstart.md) R7(시연용 원문 5건)을 실행해 근거 없는 값이 0건인지 확인하고, 건별 결과(미상이 아닌 항목 수, 근거 없는 값 수, data-model.md `appearances.rejected_fields`)를 US4 MR에 적는다. 1건이라도 나오면 `../backend/src/main/resources/appearance/lexicon.json`이나 `../backend/src/main/java/com/ondongne/alert/domain/AppearanceValidator.java`를 고치고 그 사례를 T017 테스트에 더한다 (SC-003, T060·T061 다음)
- [X] T074 상대(B)가 다른 기기에서 quickstart R1~R7을 따라 하고 결과를 MR에 남긴다. 통과 전에는 완료로 기록하지 않는다(헌법 IV, AGENTS.md)

### API 문서 (Swagger UI, research 1-9)

이미 만든 공개 API 세 개(US1 목록·사진, US2 상세)만 다룬다. API의 동작과 응답 모양은 바꾸지 않는다. `feature/001-swagger`로 따로 병합하며 T069~T074를 기다리지 않는다.

- [X] T076 `../backend/build.gradle`에 `org.springdoc:springdoc-openapi-starter-webmvc-ui:3.3.0`을 더하고, Spring Boot 4.2.1에서 빌드되고 서버가 뜨는지 확인한다. 맞지 않으면 다른 버전으로 바꾸지 말고 멈춰서 알린다 (T040 다음)
- [X] T077 `../backend/src/test/java/com/ondongne/common/config/ApiDocsProfileTest.java`에 프로필별 테스트를 쓰고 실패를 확인한다. `local`에서는 `/v3/api-docs`가 200이고 경로 `/api/alerts`, `/api/alerts/{alertId}`, `/api/alerts/{alertId}/photo`와 T080·T081의 응답 코드가 들어 있으며 `/swagger-ui/index.html`이 열린다. `prod`에서는 `/v3/api-docs`, `/swagger-ui.html`, `/swagger-ui/index.html`이 모두 404다. `PostgresTestBase`의 DB를 쓰되 `test` 프로필은 물려받지 않고, `prod`에 필요한 값은 시험용 값으로, 업로드 폴더는 임시 폴더로 넣는다 (T076 다음)
- [X] T078 `../backend/src/main/resources/application.yml`에서 springdoc의 문서 주소와 화면을 모두 끄고, `../backend/src/main/resources/application-local.yml`에서만 둘 다 켠다. `application-prod.yml`은 고치지 않는다 (T077 다음)
- [X] T079 [P] `../backend/src/main/java/com/ondongne/common/config/OpenApiConfig.java`에 문서 제목, 설명, 버전을 담은 `OpenAPI` 설정을 만든다. 설명에 "API의 기준은 `contracts/`이고 이 화면은 확인용"이라고 적는다. 로그인 인증 표시는 넣지 않는다(002 몫) (T076 다음)
- [X] T080 `../backend/src/main/java/com/ondongne/alert/api/AlertController.java`의 US1 API에 설명을 단다. 목록은 `lat`·`lng`(함께 보냄), `radiusKm`(1·2·3·5, 기본 2)와 200·400, 사진은 `alertId`와 200(이미지)·400·404를 적는다. 오류 본문은 `../backend/src/main/java/com/ondongne/common/error/ErrorResponse.java` 모양이다. 문구는 contracts/alerts.md와 contracts/common.md를 따르고 예시에 실명과 실제 좌표를 쓰지 않는다 (T078 다음)
- [X] T081 같은 `../backend/src/main/java/com/ondongne/alert/api/AlertController.java`의 US2 상세 API에 `alertId`와 200·400·404 설명을 단다. 없는 경보와 해제된 경보가 같은 404라는 것을 적는다 (contracts/alerts.md, T080 다음)
- [X] T082 `./quickstart.md`에 "API 문서 (Swagger UI)" 절을 더한다. 로컬에서 여는 주소, 세 API를 불러 보는 순서와 기대 결과, `prod`에서 꺼졌는지 백엔드에 직접 요청해 확인하는 방법(배포 주소는 nginx가 화면으로 넘겨 200이 나올 수 있음)을 적고, 적은 절차를 그대로 따라 해 확인한다. 이어서 `../backend`에서 `./gradlew test`를 모두 통과시킨다 (T079·T081 다음)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 바로 시작한다
- **Foundational (Phase 2)**: Setup 다음이고 모든 스토리를 막는다. `feature/001-base`로 B의 002 base보다 먼저 병합한다
- **US1 (Phase 3)**: Phase 2 다음
- **US2 (Phase 4)**: Phase 2 다음. 화면 진입은 US1 카드에서 하지만 `/alerts/1` 직접 접속으로 따로 확인할 수 있다
- **US3 (Phase 5)**: 서버 T-2는 US1의 T032, US2의 T040 다음이다. 화면은 US1·US2 화면 위에 덧붙인다
- **US4 (Phase 6)**: Phase 2와 **B의 002 base 병합** 다음이다. US1~US3과 독립이다
- **US5 (Phase 7)**: T027(배포) 다음이고, 점검 대상 화면이 있어야 하므로 확인하려는 스토리 다음이다
- **Polish (Phase 8)**: 원하는 스토리가 끝난 뒤
- **API 문서 (Phase 8의 T076~T082)**: US2의 T040 다음이면 바로 할 수 있다. US3~US5와 독립이다

### User Story Dependencies

- **US1 (P1)**: 다른 스토리에 의존하지 않는다. 시드만으로 동작한다
- **US2 (P1)**: 다른 스토리에 의존하지 않는다. 시드 착의 결과로 확인한다
- **US3 (P1)**: US1·US2의 조회 경로를 검증·보강한다
- **US4 (P2)**: 002 base에 의존한다. 화면 결과 확인은 US2 상세 API(T040)를 부른다
- **US5 (P2)**: 배포(T027)와 각 화면

### Within Each User Story

- 요청된 테스트(T-1, T-2, T-3)를 먼저 쓰고 실패를 확인한다. T-2는 서버 구현이 US1·US2에 있어 그 뒤에 쓴다
- DTO·도메인 → 서비스 → 컨트롤러 → 화면 API 함수 → 화면 순서다

### MR 묶음 (SDD.md)

| MR | 저장소 | 작업 |
| --- | --- | --- |
| `feature/001-base` | backend | T001~T004, T006~T027 |
| `feature/001-base` | frontend | T005 |
| `feature/001-us1` | backend + frontend | T028~T037 |
| `feature/001-us2` | backend + frontend | T038~T045 |
| `feature/001-us3` | backend + frontend | T046~T050 |
| `feature/001-us4` | backend + frontend | T051~T064 |
| `feature/001-us5` | frontend (+배포) | T065~T068 |
| `feature/001-swagger` | backend | T076~T082 (T082의 quickstart.md는 artifact `docs/001-swagger`) |

### Parallel Opportunities

- Phase 1: T002, T003, T005
- Phase 2: T006·T008·T009·T010, T012, T015, T016·T017, T019, T023, T024·T025
- US1: T028·T029(서버)와 T033·T035(화면)
- US2: T038(서버)와 T041·T043·T044(화면)
- US3: T047·T050과 T046
- US4: T053·T054·T056 다음 T062는 서버와 별개로 진행
- US5: T066·T067·T068
- US1·US2·US3 서버 작업과 B의 002 base 작업은 서로 다른 저장소 영역이라 동시에 진행된다

---

## Parallel Example: User Story 1

```text
Task: "T028 [US1] GeoDistance in ../backend/src/main/java/com/ondongne/alert/domain/GeoDistance.java"
Task: "T029 [US1] AlertSummaryResponse in ../backend/src/main/java/com/ondongne/alert/api/dto/AlertSummaryResponse.java"
Task: "T033 [US1] mocks/alerts.js 계약 모양으로 수정 in ../frontend/src/mocks/alerts.js"
Task: "T035 [US1] TestBadge.vue, person-placeholder.svg in ../frontend/src/components/alert/, ../frontend/public/images/"
```

## Parallel Example: User Story 4

```text
Task: "T053 [US4] MockAlertRequest in ../backend/src/main/java/com/ondongne/alert/api/dto/MockAlertRequest.java"
Task: "T054 [US4] AppearanceExtractor, OpenAiProperties in ../backend/src/main/java/com/ondongne/alert/"
Task: "T056 [US4] AsyncConfig in ../backend/src/main/java/com/ondongne/common/config/AsyncConfig.java"
Task: "T062 [US4] createMockAlert, recreateSeed in ../frontend/src/api/admin.js"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup → Phase 2 Foundational(배포 포함) → `feature/001-base` 병합, B에게 알림
2. Phase 3 US1 → **멈추고 확인**: 배포 주소에서 시드 경보 목록이 나온다(기능 분담 8장 1단계 조건)

### Incremental Delivery

1. Base → US1(홈) → US2(상세·3D) → US3(해제 차단). 여기까지 시드만으로 P1 흐름이 끝나고, B의 수색 시작이 경보를 고를 수 있다
2. B의 002 base가 병합되면 US4(모의 발령·추출) → 시연 1단계를 실제 서버로 할 수 있다
3. US5로 휴대폰·360px을 마무리하고 Polish에서 상대 재현을 받는다

### 2인 진행

- A가 001 전체(화면·서버·테스트)를 맡고, B는 같은 시간에 002 base와 002 스토리를 진행한다
- B는 각 MR에서 quickstart의 해당 R 절차를 다른 기기로 재현한다(헌법 IV)

---

## Notes

- **[P]** = 다른 파일이고 끝나지 않은 작업에 의존하지 않음
- 커밋 메시지는 `type: 설명`이고 이슈 번호는 MR에 적는다(SDD.md)
- 사용자 요청 없이 커밋·병합·푸시하지 않는다(AGENTS.md)
- 로그·테스트 증거에 원좌표, 실명, 원본 사진, 인증키를 남기지 않는다(헌법 III)

## Phase 9: Convergence

- [X] T083 `../frontend/src/views/admin/MockAlertView.vue`가 모의 경보를 보낸 뒤 그 경보가 해제되면 "시민에게는 이렇게 보여요"의 원문, 사진, 3D 인물을 지우고 해제 안내로 바꾸게 한다. 지금은 추출이 끝나면 다시 확인하지 않아, 이 화면을 열어 둔 채 다른 창에서 해제하면 원문과 사진이 그대로 남는다 per FR-020, FR-011a (partial)
- [X] T084 `quickstart.md`의 R3, R4, R5에 사진 크게 보기와 "글이 옷차림으로 바뀐 것" 확인 절차를 더하고, 지금 화면에 없는 문구를 고친다 per FR-011a, FR-015a, Constitution IV (partial)
- [ ] T085 상대가 휴대폰에서 R3의 4번과 R4의 3번을 따라 해, 두 손가락 확대, 뒤로 가기로 닫기, 해제할 때 닫히기를 확인한다. 작성자가 대신 체크하지 않는다 per FR-015a, Constitution IV (partial)

## Phase 10: 옷 정보가 없는 경보 (2026-12-24, FR-016a)

- [X] T086 [US2] `../frontend/src/components/alert/Figure3D.vue`를 고친다. 상의·하의·신발이 모두 미상이면 3D를 접고 그 자리에 사진을 자르지 않고 크게 보여 주며, 안내 글과 "모형 보기" 버튼, 키·체형·특징을 둔다. 접혀 있는 동안에는 모형 파일을 받지 않고, 펼치거나 옷 정보가 들어오면 그때 시작한다. 배치는 Penpot v3 "갈림_상세_옷 정보 없음 가안"을 따른다 (FR-016a, FR-011a)
- [ ] T087 [US2] 상대가 휴대폰에서 quickstart R3의 5번을 따라 한다. 작성자가 대신 체크하지 않는다 (FR-016a, 헌법 IV, T086 다음)
