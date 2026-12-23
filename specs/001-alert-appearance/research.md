# Research: 001 경보 발령·조회, 착의 추출

**작성일**: 2026-12-20 · **담당**: A 장민주 · **관련**: [spec.md](./spec.md) · [plan.md](./plan.md)

결정마다 "결정 / 이유 / 검토한 대안"을 적는다. 001이 소유한 공통 항목(C1, C3, C7, C8)은 여기서 확정한다. B 소유 항목(C2, C4, C5)은 쓰는 데 필요한 만큼만 **임시 가정**으로 적고 주인을 표시한다.

## 근거 문서와 확인 상태

임시 가정과 목 데이터는 아래 순서로 근거를 찾았다([기능 분담 4장](../../01_plan/feature-split.md)). 앞의 것과 뒤의 것이 다르면 앞의 것을 따른다.

| 순서 | 근거 | 상태(12/20) |
| --- | --- | --- |
| 1 | 002 명세·plan | **아직 푸시되지 않음**. `origin`에 `docs/002-*` 브랜치가 없다. 대신 002 specify 입력 초안([specify-drafts.md](../../01_plan/specify-drafts.md) 002절)을 참고했다 |
| 2 | 노션 스토리보드 v2 "ON동네 스토리보드 및 화면 시나리오 (확정본 v2)" | 읽음. 같은 페이지 위쪽의 "MOCK · S-01 행사 통제 상세"는 AGENTS.md 지침대로 제외했다. 토글 안 YAML 디자인 토큰은 접혀 있어 읽지 못했다 |
| 3 | frontend `src/mocks`, `src/api` (master `005d31e`) | 읽음. `zones.js` 같은 격자 부분은 쓰지 않는다 |
| 참고 | `02_design/api.md`, `02_design/erd.md` | 격자 시절 문서다. 필드 이름과 오류 형식만 참고했다 |

---

## 1. C1 백엔드 뼈대

### 1-1. 런타임과 프레임워크

- **결정**: Java 17 대상, Spring Boot 4.2.1(2026-12-20 Spring Initializr 기본 안정판), Spring Web MVC, Spring Data JPA, Bean Validation, Flyway.
- **이유**: Java 17은 노션 메모와 사용자 지시로 정해져 있다. Spring Boot 4는 Java 17을 최소 버전으로 지원한다. 단일 서버(헌법 "MVP와 선택 기능")에 블로킹 MVC면 충분하다.
- **검토한 대안**: Spring Boot 3.5. 4.0과 차이가 이 기능에 영향을 주지 않는다. 같은 해 공부 자료가 3.x 기준이면 B가 002 plan에서 3.5로 바꾸자고 할 수 있다. 그때는 이 결정을 고친다.

### 1-2. 빌드 도구: Gradle

| 기준 | Gradle (Groovy DSL) | Maven |
| --- | --- | --- |
| 초기 생성 | Spring Initializr 기본값 | 선택 가능 |
| 두 사람이 의존성 추가 | `build.gradle` 한 블록, 충돌이 생기면 줄 단위로 보인다 | `pom.xml`의 XML 블록이 길어 병합 충돌 범위가 넓다 |
| 반복 빌드 속도 | 증분 빌드와 빌드 캐시로 테스트 반복이 빠르다 | 매번 전체 단계를 돈다 |
| 래퍼 | `gradlew` 포함, 설치 불필요 | `mvnw` 포함, 설치 불필요 |
| 학습 비용 | 수업 실습 일부가 Maven이면 낯설 수 있다 | 익숙할 수 있다 |

- **결정**: Gradle(Groovy DSL), Gradle Wrapper 커밋.
- **이유**: 남은 기간이 짧아 테스트를 자주 돌리는데, 증분 빌드가 반복 시간을 줄인다. 두 사람이 같은 빌드 파일에 의존성을 더할 때 충돌을 보기 쉽다. Testcontainers 같은 테스트 의존성도 한 줄씩 추가된다.
- **검토한 대안**: Maven. 기능 차이는 없고 익숙함만 장점이다. B가 Maven을 강하게 원하면 001 base 병합 전에만 바꾼다. 그 뒤에는 바꾸지 않는다.

### 1-3. DB: PostgreSQL

| 기준 | PostgreSQL 16 | MySQL 8 |
| --- | --- | --- |
| 공간 연산 | PostGIS 확장으로 거리·격자 집계를 SQL로 할 수 있다(004 밀집도 후보) | 공간 함수가 있지만 PostGIS보다 제한적이다 |
| 조건부 갱신 | `UPDATE ... WHERE ... RETURNING`으로 "해제되지 않았을 때만 저장"을 한 문장으로 확인 | `RETURNING`이 없어 영향 행 수로 판단한다 |
| JSON | `jsonb` | `json` |
| 테스트 | Testcontainers 공식 모듈 | Testcontainers 공식 모듈 |
| 배포 | 공식 Docker 이미지(필요하면 `postgis/postgis`) | 공식 Docker 이미지 |

- **결정**: PostgreSQL 16. 001은 PostGIS를 쓰지 않는다. 004에서 필요하면 같은 버전의 `postgis/postgis` 이미지로 바꾼다.
- **이유**: 001의 거리 계산은 진행 중 경보 수십 건이라 서버 코드로 충분하다. 결정의 근거는 001 바깥에 있다. 004 밀집도가 구간별 서로 다른 참여자 수를 집계할 때 PostGIS가 있으면 선택지가 넓다. 늦게 끝난 착의 추출을 "경보가 진행 중일 때만 저장"(FR-021)하는 조건부 갱신도 깔끔하다.
- **검토한 대안**: MySQL 8. 수업에서 더 익숙할 수 있으나, 004에서 공간 집계가 필요해지면 DB를 바꾸기 어렵다.

### 1-4. 스키마 관리

- **결정**: Flyway. 마이그레이션 파일은 도메인 폴더로 나누고(`db/migration/alert/`, `db/migration/auth/` …) 버전은 작성 시각 `V202612201530__설명.sql` 형식으로 붙인다. Flyway 위치는 `classpath:db/migration` 하나로 두고 하위 폴더를 모두 읽는다. `spring.jpa.hibernate.ddl-auto=validate`.
- **이유**: 기능 분담 7장의 "스키마 파일을 도메인별로 나누어 같은 파일을 동시에 고치지 않는다"를 지킨다. 시각 버전이라 두 사람이 따로 만들어도 번호가 겹치지 않는다.
- **검토한 대안**: `ddl-auto=update`. 해제·파기(005)에서 어떤 테이블이 있는지 확정적으로 알아야 하므로 버렸다.

### 1-5. 패키지 구조

- **결정**: 루트 패키지 `com.ondongne`. 아래에 `common`(오류 응답, 설정, 시간)과 도메인 패키지 `alert`, `admin`, `auth`, `search`, `report`, `realtime`을 둔다([기능 분담 3장](../../01_plan/feature-split.md)). 각 도메인은 `api`(컨트롤러·요청·응답), `application`(서비스), `domain`(엔티티·규칙), `infra`(외부 연동·저장소 구현) 하위 패키지를 쓴다. 다른 도메인의 데이터는 그 도메인의 서비스 메서드로만 가져온다.
- **이유**: 도메인 경계가 Kafka(F26)·MSA(F27)로 옮길 때의 경계가 된다. B는 `auth`, `search`, `report`, `realtime`만 만들면 된다.

### 1-6. 공통 오류 응답

- **결정**: [contracts/common.md](./contracts/common.md)의 `{ status, code, message, fieldErrors? }`. `@RestControllerAdvice` 하나를 `common`에 둔다. 스택 트레이스·입력 원문은 응답과 로그에 넣지 않는다.
- **이유**: `02_design/api.md`의 기존 형식을 그대로 이어 프론트 수정이 없다. `fieldErrors`는 FR-002 "빠진 항목을 알려야 한다"에 필요해서 더했다.

### 1-7. 실행 환경과 비밀 값

- **결정**: 서버 저장소 루트에 `.env`(Git 무시), `.env.example`(키 이름만)을 둔다. Spring은 `spring.config.import=optional:file:.env[.properties]`로 읽는다. 프로필은 `local`(개발 PC, Docker Compose로 DB만), `prod`(배포). 테스트는 `test` 프로필에 Testcontainers를 쓴다.
- **값**: `OPENAI_API_KEY`, `OPENAI_MODEL`, `DB_URL`, `DB_USERNAME`, `DB_PASSWORD`, `ONDONGNE_UPLOAD_DIR`, `ONDONGNE_SEED_LAT`, `ONDONGNE_SEED_LNG`, `ONDONGNE_CORS_ORIGINS`.
- **이유**: 사용자 지시("API 키는 서버 .env에만"), 헌법 III(인증키를 로그·증거에 남기지 않음). Spring Boot는 `.env`를 기본으로 읽지 않으므로 `[.properties]` 확장자 힌트로 가져온다.
- **확인**: 001 base MR에서 `git check-ignore .env`가 통과하는지 본다.

### 1-8. 로그 규칙 (FR-025)

- **결정**: 경보 관련 로그에는 `alertId`, 추출 상태, 소요 시간, 모델 이름만 남긴다. 좌표, 경보 원문, 가린 이름, 사진 경로, 요청 본문, API 키는 남기지 않는다. 요청 로그 필터는 경로와 상태 코드만 기록한다. 테스트 픽스처의 좌표는 가상의 값이고 원문은 가상 인물이다.
- **이유**: 경보 원문에는 실종 장소와 이름이 들어 있다. 헌법 III.

### 1-9. API 문서 화면 (Swagger UI)

- **결정**: `springdoc-openapi-starter-webmvc-ui` 3.3.0을 쓴다. 공통 설정 `application.yml`에서 문서 주소(`/v3/api-docs`)와 화면(`/swagger-ui.html`)을 모두 끄고, `application-local.yml`에서만 켠다.
- **범위**: 001에서 이미 만든 공개 API 세 개에만 설명, 파라미터, 오류 응답을 단다. 경보 목록과 사진(US1), 경보 상세(US2)다. 002~005의 API는 다루지 않는다.
- **기준**: API의 기준은 계속 [contracts/alerts.md](./contracts/alerts.md)다. Swagger는 코드에서 만들어지는 확인용이고, 둘이 다르면 `contracts/`에 맞춘다. 예시 값에는 실명과 실제 좌표를 쓰지 않는다.
- **이유**: 화면 없이도 두 사람이 브라우저에서 API를 바로 불러 볼 수 있다. 기본값을 끔으로 두면 `prod`에 설정을 빠뜨려도 문서가 공개되지 않는다. 배포 주소는 누구나 열 수 있어 API 목록을 내놓지 않는다.
- **확인**: 3.3.0은 Spring Boot 4.2.0을 기준으로 만들어졌다. 우리가 쓰는 4.2.1과 맞는지는 아직 확인하지 않았고, 구현 때 빌드와 실행으로 확인한다. `prod`에서 두 주소가 404인지는 백엔드에 직접 요청해 본다. 배포 주소에서는 nginx가 `/api/` 밖의 경로를 화면으로 넘기므로 200이 나와도 문서가 열린 것이 아니다.
- **검토한 대안**: `prod`에서도 열기. 시연에 꼭 필요하지 않고 nginx 설정도 바꿔야 해서 버렸다. `contracts/`를 없애고 Swagger를 기준으로 삼기. 구현 전에 상대와 계약을 합의할 수 없어 버렸다.

---

## 2. C3 경보 조회와 시드, C8 TEST 경보

### 2-1. 목록 요청과 반경 (FR-013, FR-014)

- **결정**: `GET /api/alerts?lat&lng&radiusKm`. `lat`·`lng`가 있으면 진행 중 경보 중 직선거리(하버사인) ≤ `radiusKm`만 거리순으로 준다. `radiusKm`은 1·2·3·5 중 하나이며 없으면 2. `lat`·`lng`가 없으면 반경 없이 진행 중 경보 전체를 발령 시각 내림차순으로 주고 `distanceKm`는 `null`.
- **이유**: clarify 결정(2026-12-20). 거리 계산은 서버가 한다. 그래야 B의 수색 화면과 홈이 같은 값을 본다.
- **근거**: 스토리보드 v2 5-1절은 `GET /api/alerts?lat&lng`(반경 없음). frontend `getAlerts({ lat, lng, radius })`는 `radius`. 이름은 `radiusKm`으로 정했다. 단위가 이름에 드러나고, `users.alertRadiusKm`(ERD)와 맞는다. frontend는 함수 한 줄만 고치면 된다.
- **검토한 대안**: 위치 권한 거부 때 기본 좌표(역삼동)로 거리 계산(frontend `useGeolocation`의 FALLBACK, 스토리보드 "거부 시 기본 좌표"). clarify에서 "위치가 없으면 전부, 최근 발령순"으로 정했으므로 버렸다. frontend의 FALLBACK 좌표는 지도 중심으로만 쓴다.

### 2-2. 해제·없는 경보의 상세 응답 (FR-019, Edge Case)

- **결정**: 해제된 경보와 없는 경보 모두 `404 ALERT_NOT_FOUND`, 같은 본문을 준다. 목록에서는 빼고, 사진 경로(`/api/alerts/{id}/photo`)도 같은 404를 준다.
- **이유**: spec Edge Case "해제 여부를 구별할 수 없게 한다". `02_design/api.md`의 "해제 경보는 missingPerson null로 200"은 해제 여부가 드러나서 바꿨다. frontend 목의 `RELEASED` 경보 모양은 목록·상세에서 더 이상 나오지 않는다.
- **검토한 대안**: `410 Gone`. 해제와 없음을 구별하게 되어 버렸다.

### 2-3. 늦게 도착한 응답과 뒤로 가기 (FR-020)

- **결정**:
  1. 서버 조회 응답에 `Cache-Control: no-store`를 붙인다(목록·상세·사진).
  2. PWA 서비스 워커는 `/api/**`를 캐시하지 않는다(`navigateFallbackDenylist`에 `/api`, runtime caching 없음).
  3. 화면은 경보 조회마다 요청 순번을 붙여, 마지막으로 반영한 것보다 오래된 응답은 버린다.
  4. 화면은 한 세션 안에서 404를 받은 경보 번호를 "종료 확인됨" 목록에 넣고, 이후 도착한 목록 응답에 그 번호가 있어도 그리지 않는다.
  5. 상세 화면은 진입할 때마다 다시 요청하고, 응답이 오기 전에는 이전에 그린 경보 내용을 보여 주지 않는다(`keep-alive` 미사용).
- **이유**: spec US3 시나리오 3·4. 1·2는 새로 고침과 브라우저 캐시 복원, 3·4는 해제 전 요청의 늦은 응답, 5는 뒤로 가기를 막는다.
- **범위**: 실시간 해제 신호(C4·C6)를 받아 즉시 지우는 일은 002·004. 001은 위 다섯 가지까지만 한다.

### 2-4. 시드 경보 (FR-006, FR-006a, FR-018)

- **결정**:
  - 서버 시작 때 `app_meta` 테이블에 `seed.initialized`가 없으면 시드를 만들고 표시를 남긴다. 그 뒤 재시작에는 만들지 않는다.
  - 시드는 두 건이다. 진행 중 TEST 경보 1건(착의 결과 포함)과, 해제 상태로만 남은 TEST 경보 1건(실종자·착의 없음, 파기 뒤 모습)이다. 해제 건은 US1 독립 테스트와 T-2에 쓴다.
  - 내용은 서버 리소스 `seed/test-alert.json` 하나에 두고, 다시 만들기(FR-006a)도 같은 파일을 쓴다.
  - 목격 지점은 설정값(`ONDONGNE_SEED_LAT/LNG`, 기본값 역삼동 37.5006, 127.0364)이다. 시연 장소가 정해지면 2km 안으로 바꾼다.
  - 사진은 실사가 아닌 가상 인물 일러스트 1장을 리소스로 둔다.
- **이유**: clarify 결정(다시 만들기는 버튼으로만). Flyway 시드 SQL은 한 번만 돌고 다시 만들기와 내용이 둘로 갈라지므로, 코드 한 곳에서 만든다.
- **근거**: 원문과 착의 값은 frontend `mocks/alerts.js` 1번 경보와 스토리보드 v2 1단계 원문("170cm, 마른 체형, 검정 반소매, 남색 반바지, 흰머리")을 따른다. 시연 흐름(신발 미상 회색)이 그대로 나오도록 스토리보드 원문을 썼다. 좌표는 frontend 목의 역삼동, 장소 설명은 스토리보드의 "역삼공원 정문"이다.

### 2-5. TEST 표시와 출처 (FR-004)

- **결정**: `alerts.source`에 `TEST`를 저장하고 응답에 `source`, `isTest`를 함께 준다. 실제 수집 출처 값(재난문자·안전Dream)은 003이 더한다. 001은 출처가 다른 경보를 합치는 코드를 만들지 않는다.
- **근거**: ERD `source` 열, frontend 목 `source: 'TEST'`.

### 2-6. 사진 저장

- **결정**: 모의 발령 사진은 서버 로컬 폴더 `${ONDONGNE_UPLOAD_DIR}/alerts/{alertId}/`에 저장한다. 화면에는 서버 경로 `/api/alerts/{alertId}/photo`로만 준다. JPEG·PNG·WebP, 5MB 이하. 경보가 해제되면 그 경로가 404를 돌려준다. 파일 삭제는 005가 한다.
- **이유**: 정적 파일 경로로 열어 두면 해제 뒤에도 주소를 아는 사람이 볼 수 있다(헌법 III). 서버 경로로 감싸면 상태를 확인할 수 있다.
- **검토한 대안**: S3. 배포 구성이 늘고 해제 때 지우는 대상이 서버 밖에 생긴다. 004의 제보 사진 저장 위치(기능 분담 10장)는 B가 정하지만, 같은 방식을 쓰면 005 파기가 단순해진다고 MR에 적는다.

---

## 3. 착의 추출

### 3-1. 모델 선택

OpenAI 공식 가격·모델·폐기 페이지를 2026-12-20에 확인했다.

| 모델 ID | 입력/출력 ($/1M 토큰) | Structured Outputs | 추론 강도 | 상태 |
| --- | --- | --- | --- | --- |
| `gpt-6-luna` | 0.10 / 0.50 | 지원(Responses, Chat Completions) | `none`~`max` | OpenAI가 "비용에 민감한 대량 작업"에 권장 |
| `gpt-5.6-luna` | 0.20 / 1.20 | 모델 페이지 미확인 | 미확인 | 현행 |
| `gpt-5.4-nano` | 0.20 / 1.25 | 미확인 | 미확인 | 2027-04-01 종료 예정, 대체 `gpt-6-luna` |
| `gpt-5.4-mini` | 0.75 / 4.50 | 미확인 | 미확인 | 현행 |
| `gpt-6.1-terra` | 1.00 / 5.00 | 지원 | `none`~`max` | 중간 등급 |
| `gpt-5-mini`, `gpt-5-nano` | — | — | — | 2026-12-11 종료됨 |

- **결정**: `gpt-6-luna`, Responses API, `reasoning.effort = none`, JSON 스키마 구조화 출력(`strict: true`). 모델 이름은 `OPENAI_MODEL`로 바꿀 수 있게 둔다.
- **이유**: 경보 원문 한두 문단에서 여섯 항목을 뽑는 짧은 작업이다. 가장 싸고 빠른 등급이면 충분하다. 추론을 끄면 지연이 준다. 구조화 출력이 지원되어 응답 모양 검사를 스키마에 맡길 수 있다. 원문 300자·응답 200토큰 기준 한 건 비용은 1원에도 못 미친다.
- **검토한 대안**: `gpt-6.1-terra`는 10배 비싸고 이 작업에 품질 차이가 필요 없다. `gpt-5.4-nano`는 시연 뒤 종료 예정이다.
- **남은 확인(구현 첫 작업)**: 모델 페이지에 `strict` 문구가 직접 나오지 않았다. 001 base 작업에서 실제 키로 한 번 호출해 strict 스키마가 받아들여지는지 확인한다. 거부되면 `strict` 없이 JSON 스키마를 쓰고, 서버의 응답 모양 검사(3-3)를 그대로 둔다.
  - **결과(2026-12-21, T052)**: 받아들였다. SSAFY GMS 주소로 가상 원문을 한 번 보내 HTTP 200, 응답 시간 1.27초, 응답의 `strict`는 `true`, 추론 토큰 0이었다. 여섯 항목이 모두 왔고 원문에 없는 하의와 특징은 `null`이었다.
- **결정(호출 경로)**: OpenAI를 직접 부르지 않고 SSAFY GMS를 거친다. 키를 GMS에서 받았기 때문이다. 주소는 `OPENAI_BASE_URL`(`/responses` 앞까지)로 바꾸며, 기본값은 OpenAI 공식 주소 `https://api.openai.com/v1`, GMS 주소는 `https://gms.ssafy.io/gmsapi/api.openai.com/v1`이다. 경보 원문은 GMS를 지나 모델로 간다.

### 3-2. 호출 방식과 제한 시간 (FR-010)

- **결정**: 발령 요청은 경보·실종자를 저장하고 착의 상태를 `PENDING`으로 둔 뒤 바로 `201`을 돌려준다. 커밋 뒤(`@TransactionalEventListener(AFTER_COMMIT)`) 별도 스레드 풀에서 추출을 호출한다. 제한 시간은 연결 3초·전체 10초, 재시도는 없다. 실패·시간 초과·스키마 불일치는 `FAILED`.
- **이유**: 추출이 늦거나 실패해도 발령은 끝나야 한다(FR-010). 관리자 화면은 상세를 다시 불러 결과를 본다(US4). 재시도를 하면 시연 중 늦은 결과가 해제 뒤에 도착할 가능성이 커진다.
- **HTTP 클라이언트**: Spring `RestClient`로 직접 호출한다. SDK 의존성을 늘리지 않고 제한 시간을 한 곳에서 정한다.
- **검토한 대안**: 발령 요청 안에서 동기 호출. 관리자 화면이 최대 10초 멈추고 SC-002 2분 목표에 부담이 되어 버렸다.

### 3-3. 원문 대조 검증 (FR-009, T-3)

- **결정**: 언어 모델 결과를 저장하기 전에 서버 코드가 항목마다 판정한다. 규칙은 clarify 결정과 같고, 구현은 언어 모델 없이 결정적으로 동작한다.
  - 원문과 값에서 공백을 지운 뒤 비교한다.
  - 상의·하의·신발: 값에서 색 낱말과 품목 낱말을 사전으로 찾는다. 찾은 낱말이 각각(동의어 포함) 원문에 있어야 한다. 사전에 없는 낱말만 남은 값은 그 값 자체가 원문에 있어야 한다.
  - 키: 값의 숫자가 원문에 있어야 한다.
  - 체형: 원문 표현이 원문에 있어야 하고, 동의어 사전으로 마름·보통·통통 중 하나에 맞추며 안 맞으면 단계는 미상이다.
  - 그 밖의 특징: 쉼표로 나눈 낱말마다 원문에 있어야 한다. 없는 낱말만 뺀다.
  - 근거가 없는 항목은 `null`(미상)로 바꾸고 `rejectedFields`에 항목 이름을 남긴다.
- **사전**: 색·품목·체형 동의어는 서버 리소스 `appearance/lexicon.json` 하나에 둔다. 색 목록은 frontend `utils/appearance3d.js`의 색 이름을 옮겨 시작한다. 응답의 `colorKey`(예: `red`)도 이 사전에서 나온다. frontend는 `colorKey`를 3D 색으로 바꾸기만 한다.
- **이유**: 같은 입력에 늘 같은 판정이 나와야 T-3을 자동 테스트로 고정할 수 있다. 사전이 서버에 하나만 있어야 판정 결과와 3D 색이 어긋나지 않는다.

### 3-4. 늦게 끝난 추출 (FR-021, Edge Case)

- **결정**: 결과 저장은 "경보가 `ACTIVE`이고 착의 상태가 `PENDING`일 때만" 갱신하는 조건부 UPDATE 한 문장이다. 갱신된 행이 없으면 결과를 버리고 로그에 `alertId`와 "discarded"만 남긴다.
- **이유**: 추출 중 해제(005)가 끼어들어도 해제 뒤 데이터가 다시 생기지 않는다(헌법 III).

---

## 4. C7 1차 HTTPS 배포

- **결정**: 리눅스 서버 한 대에 Docker Compose로 `nginx`(프론트 정적 파일, `/api` 역방향 프록시, TLS 종료), `backend`(Spring Boot jar), `db`(PostgreSQL 16)를 올린다. 인증서는 Let's Encrypt(certbot)로 받는다. 서버와 도메인은 SSAFY 프로젝트용 EC2와 도메인을 먼저 쓰고, 받지 못하면 개인 클라우드 VM과 무료 동적 DNS 도메인을 쓴다. 주소가 정해지면 [quickstart.md](./quickstart.md)에 적고 카카오 JS 키의 허용 도메인에 더한다. 재난문자 API 허용 IP는 서버 IP로 좁힌다(003).
- **이유**: 휴대폰 위치 추적과 웹푸시는 HTTPS에서만 동작한다(기능 분담 4장 C7). 프론트와 API를 같은 출처로 두면 CORS와 쿠키 문제가 없다.
- **배포 방법**: 처음에는 수동 배포 스크립트(`deploy.sh`: 프론트 빌드 결과 복사, jar 빌드, `docker compose up -d`)로 한다. GitLab CI는 시간이 남으면 더한다.
- **검토한 대안**: 프론트를 정적 호스팅(Vercel 등)에 따로 둔다. 출처가 둘이 되어 CORS 설정과 카카오 도메인 등록이 늘어 버렸다.

---

## 5. 화면 (Vue 3 PWA, Three.js, 카카오 지도)

- **결정**: frontend 저장소의 기존 구성(Vue 3 JS, Vite, Pinia, Vue Router, vite-plugin-pwa, three, `KakaoMap`·`Figure3D`)을 그대로 쓴다. 001 화면과 경로는 홈 `/`, 상세 `/alerts/:id`, 모의 발령 `/admin/mock`이다.
- **근거**: 스토리보드 v2 화면 목록 S-01(`/`), S-02(`/alerts/:id`), S-09(`/admin/mock`). 지금 frontend의 `/admin/alerts/new`(TestAlertView)는 v2 경로로 옮긴다.
- **3D**: 기존 `Figure3D`와 `utils/appearance3d.js`를 고쳐 쓴다. 미상 회색은 스토리보드 v2의 `#9CA3AF`이다. 체형 모형은 마름·보통·통통 세 가지 폭 배율로 둔다. 얼굴 형상은 만들지 않는다. "참고용 착의 모델 (얼굴 비재현)" 배지를 뷰어 위에 고정한다(스토리보드 v2 전역 규칙 4).
- **옷 정보가 없거나 추출이 실패한 화면**: 3D를 접고 사진을 크게, 경보 원문은 펼쳐 보여 준다. 스토리보드 v2 5-2절의 전신 회색 기본 모형은 "모형 보기"를 눌렀을 때만 나온다(spec Clarifications 2026-12-24, FR-016a). 접혀 있는 동안에는 모형 파일(`.glb`)을 받지 않는다. three는 `mannequin/assemble.mjs`가 처음부터 불러와 그대로 받는다.
- **360px**: frontend 기존 규칙(최소 360px, 터치 44px)을 따른다.

---

## 6. 테스트 방식

- **결정**: 서버만 자동 테스트한다(12/20 합의, SDD.md). JUnit 5, Spring Boot Test, MockMvc, Testcontainers(PostgreSQL 16).
  - T-1 관리자만 발령·시드 다시 만들기: MockMvc + `spring-security-test`. 002 base(시큐리티 설정)가 병합된 뒤 001 US4에서 작성한다.
  - T-2 해제 경보가 목록·상세·사진에 나오지 않음: Testcontainers DB에 진행 중·해제 경보를 넣고 MockMvc로 확인한다.
  - T-3 원문 대조: 언어 모델 없이 검증 클래스 단위 테스트. 언어 모델 호출부는 인터페이스(`AppearanceExtractor`)로 두고 테스트에서는 고정 응답 가짜를 쓴다.
- 화면 동작은 상대가 다른 기기에서 MR 재현 절차([quickstart.md](./quickstart.md))로 확인한다.

---

## 7. B 소유 항목의 임시 가정

001이 쓰는 데 필요한 만큼만 적는다. B가 002 plan에서 받거나 바꾸고, 바꾸면 001 명세 MR에 남긴다.

| 항목 | 주인 | 001의 임시 가정 | 근거 |
| --- | --- | --- | --- |
| C2 관리자 권한 | 002 · B | 관리자 API는 `/api/admin/**`에 둔다. B의 보안 설정이 이 경로에 관리자 역할 검사를 건다. 001 서버 코드는 권한을 직접 검사하지 않는다 | 기능 분담 4장, `02_design/api.md` "`/api/admin/**`는 ADMIN만" |
| C2 공개 경로 | 002 · B | `GET /api/alerts`, `GET /api/alerts/{id}`, `GET /api/alerts/{id}/photo`는 인증 없이 열린다 | 헌법 I, 스토리보드 v2 전역 규칙 1 |
| C2 현재 사용자 | 002 · B | 발령자 기록이 필요하면 표준 보안 컨텍스트의 사용자 ID(숫자)를 쓴다. 001은 `alerts.issued_by`에 숫자만 저장하고 사용자 테이블 외래 키를 걸지 않는다 | 기능 분담 3장 "도메인은 자기 테이블만" |
| C2 순서 | 002 · B | 001 base에는 보안 의존성을 넣지 않는다. 002 base가 보안 설정과 시험용 로그인을 넣는다. 001 US4(발령 화면·T-1)는 002 base 병합 뒤에 붙인다 | 기능 분담 4장, spec Assumptions |
| C2 토큰 전달 | 002 · B | 화면은 `Authorization: Bearer {accessToken}`, 토큰은 `localStorage.accessToken` | frontend `api/client.js`, `02_design/api.md` |
| C5 API 호출 계층 | 002 · B | 화면 공통이 나오기 전에는 지금 frontend의 `request()`를 쓴다. 001의 경보 함수는 `src/api/alerts.js`, `src/api/admin.js`에 모은다. 발령은 사진 때문에 `multipart/form-data`인데 지금 `request()`가 JSON만 보낸다. 그래서 `src/api/admin.js` 안에 같은 기본 주소·토큰 규칙을 쓰는 업로드 함수를 임시로 둔다. B가 `client.js`에 FormData를 지원하면 옮긴다 | frontend `api/client.js` |
| C5 레이아웃·오류 안내 | 002 · B | 001 화면은 지금 `MobileLayout`, `AdminLayout`을 그대로 쓴다. 오류 안내는 화면 안 문구로 최소한만 둔다 | 기능 분담 7장 |
| C4 해제 신호 | 002 · B 임시, 004 · B 확정 | 001은 해제 신호를 받지 않는다. 조회 응답의 404로만 해제를 안다(2-2, 2-3) | 기능 분담 4장 |
| 반경 값 | F22(추가) | 마이페이지 반경 선택이 없는 동안 화면은 `radiusKm`을 보내지 않거나 2를 보낸다. 반경 저장 위치(로그인 사용자 `alertRadiusKm`)는 반경 선택 화면을 만드는 쪽이 정한다 | ERD `alert_radius_km`, frontend `stores/user.js` 기본 2 |

**근거 없음**으로 만든 것: `rejectedFields`, `colorKey`, `app_meta` 테이블, `isSeed` 표시, 시드 다시 만들기 경로 `POST /api/admin/alerts/mock/seed`. 이 기능 안에서만 쓰고 B 기능이 읽지 않는다.
