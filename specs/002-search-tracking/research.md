# Research: 002 시민 수색 참여와 이동 경로 기록

**작성일**: 2026-12-21 · **담당**: B 추창우 · **관련**: [spec.md](./spec.md) · [plan.md](./plan.md)

결정마다 "결정 / 이유 / 검토한 대안"을 적는다. 002가 소유한 공통 항목(C2 인증·권한·시험용 로그인, C5 화면 공통·브랜드 토큰·PWA 아이콘, C4 해제 단말 신호 임시 모양과 `search` 원기록 파기 계약)은 여기서 확정하고, 001이 남긴 임시 가정([001 research 7절](../001-alert-appearance/research.md#7-b-소유-항목의-임시-가정))과의 대조 결과를 기록한다.

## 근거 문서와 확인 상태

임시 가정과 데이터·계약 설계는 [기능 분담 4장](../../01_plan/feature-split.md#4-공통-영역과-정하는-곳)의 우선순위를 따라 확인했다. 앞의 것과 뒤의 것이 다르면 앞의 것을 따른다.

| 순서 | 근거 | 확인 상태(2026-12-21) |
| --- | --- | --- |
| 1 | `001` 명세·plan·contracts (`specs/001-alert-appearance/*` 및 `origin/docs/001-alert-appearance` 최신 반영)와 `../backend`·`../frontend` `master` (`001-base` 병합본) | **확인 완료**. C1 백엔드 뼈대(Spring Boot `4.2.1`, Java 17, PostgreSQL 16, Flyway, `ErrorResponse`), `AlertQueryService.isActive(long)`, C3 경보 조회 계약, C2/C5 임시 가정(7절)을 모두 확인했다 |
| 2 | 노션 스토리보드 v2 및 확정 브랜드 기준([brand-mascot.md](../../02_design/brand-mascot.md)) | **확인 완료**. 딥 네이비(`#1E3A8A`) + 웜 앰버(`#FFB703`) + 쿨 화이트(`#F6F8FB`) 팔레트, PWA 아이콘(`assets/pwa-icon.png`), 하단 3탭(홈·수색 현황·마이) 구조를 기준으로 삼았다 |
| 3 | `../frontend/src/mocks`, `../frontend/src/api` (`master` `6bf8b3a`) | **확인 완료**. `request()` 호출 시그니처와 `ApiError`/오류 처리 보완점을 확인했다. 격자 기반 `zones.js`·`ZoneMapView`·`/onboard` 진입 로그인 강제·4탭은 스토리보드 v2 및 [spec.md](./spec.md)에 따라 폐기·교체한다 |
| 참고 | `02_design/api.md`, `02_design/erd.md` | 격자 시절 문서이므로 필드명·오류 코드 형식만 참고하고 실제 계약과 스키마는 002 `contracts/`와 `data-model.md`로 확정한다 |

---

## 1. C1 백엔드 뼈대 계승과 도메인 경계

### 1-1. C1 계승과 기술 스택

- **결정**: `001-base`(`../backend` `master`)가 확정한 **Java 17 대상(`options.release = 17`) · Spring Boot `4.2.1` · Gradle(Groovy DSL) · PostgreSQL 16 · Flyway(`classpath:db/migration`) · Testcontainers · `ErrorResponse`** 구성을 그대로 따른다. 새 프로젝트를 만들지 않고 `com.ondongne.auth`, `com.ondongne.search` 패키지와 `db/migration/auth/`, `db/migration/search/` 마이그레이션 파일만 추가한다.
- **이유**: 기능 분담 4장의 C1 원칙("002 tasks의 Setup에는 백엔드 프로젝트를 새로 만들지 않고 001 base를 따른다고 적는다")과 일치하며, `001-base`가 이미 `master`에 병합되어 `PostgresTestBase`, `RequestLogFilter`, `GlobalExceptionHandler`를 그대로 재사용할 수 있다.
- **검토한 대안**: Spring Boot 3.5로 하향. `001-base`가 이미 4.2.1과 Jackson 3(`tools.jackson.databind.json.JsonMapper`) 기준으로 동작하고 있어 되돌릴 이유가 없다.

### 1-2. 도메인 간 참조 규칙과 무(無)외래키 경계

- **결정**: `auth`는 `users`, `search`는 `search_sessions`·`track_points` 테이블만 소유한다. `search_sessions.alert_id`와 `search_sessions.user_id`는 `BIGINT` 값만 저장하고 `alerts`·`users` 테이블에 DB 외래 키나 리포지토리 참조를 두지 않는다. 경보 진행 여부는 오직 `alert` 도메인의 공개 서비스 메서드 `AlertQueryService.isActive(long alertId)`로만 조회한다.
- **이유**: 기능 분담 3장의 도메인 경계를 지키고, 추후 Kafka(F26)·MSA(F27) 분리 시 DB 결합을 없애며, `005`의 경보·원자료 파기 시 도메인별 독립 파기를 가능하게 하기 위해서다.
- **검토한 대안**: `search_sessions.alert_id`에 `alerts` FK 걸기. 경보 테이블과 강한 결합이 생기고 [001 contracts/alerts.md](../001-alert-appearance/contracts/alerts.md)의 "B가 쓰는 방법(`AlertQueryService.isActive`)"에 어긋나 버렸다.

### 1-3. 공통 설정·오류 코드 조율 (`common`, `application.yml`)

- **결정**: `com.ondongne.common.error.ErrorCode`와 `application.yml`/`.env.example`은 기능 분담 7장상 A 소유 영역이므로, `002-base`에서는 필요한 최소 항목만 줄 단위로 추가하고 PR/MR 본문에 변경 목록을 명시해 A가 확인한다.
  - 추가 `ErrorCode`: `KAKAO_AUTH_FAILED(401)`, `DEMO_LOGIN_DISABLED(403)`, `ALREADY_SEARCHING(409)`, `SESSION_NOT_FOUND(404)`, `SESSION_ENDED(409)`, `ALERT_RELEASED(409)`
  - 추가 설정 키: `ondongne.auth.jwt-secret`, `ondongne.auth.access-token-ttl-seconds`, `ondongne.auth.demo-enabled`, `ondongne.auth.kakao.client-id`, `ondongne.auth.kakao.client-secret`, `ondongne.auth.kakao.token-uri`, `ondongne.auth.kakao.user-info-uri`
- **이유**: `001`의 `ErrorResponse`와 `GlobalExceptionHandler`를 그대로 활용하면서 수색·인증 오류 분기를 일관되게 유지하기 위해서다.
- **검토한 대안**: `auth`·`search` 패키지 안에 별도 예외 처리기 두기. 응답 모양이 둘로 갈라지고 `001` `common` 계약을 깨므로 버렸다.

---

## 2. C2 인증·권한·시험용 로그인

### 2-1. `001` 임시 가정 수용 대조

[001 research 7절](../001-alert-appearance/research.md#7-b-소유-항목의-임시-가정)의 모든 가정을 수정 없이 그대로 수용한다. 따라서 `001` 명세·코드의 재수정 필요 항목은 **0건**이다.

| 항목 | 001 임시 가정 | 002 확정 | 변경 여부 |
| --- | --- | --- | --- |
| 관리자 경로 검사 | `/api/admin/**`는 B 보안 설정이 관리자만 허용 | `/api/admin/**`에 `hasRole("ADMIN")` 적용 | 변경 없음 |
| 공개 경로 | `GET /api/alerts`, `GET /api/alerts/{id}`, `GET /api/alerts/{id}/photo` 무인증 | 3종 공개 유지 + `/api/auth/**` + 추후 004 공개 수색 현황·밀집도 GET 자리 허용 | 변경 없음 |
| 현재 사용자 ID | 표준 보안 컨텍스트의 숫자 사용자 ID | `Authentication.getName()`이 십진수 `userId` 문자열 반환 + `@AuthenticationPrincipal AuthUser(userId, role)` 제공 | 변경 없음 |
| 병합 순서 | `002-base` 병합 뒤 `001 US4` 진행 | `feature/002-base`에 C2·시험용 로그인·C5 공통을 가장 먼저 구현·병합 | 변경 없음 |
| 토큰 전달 | `Authorization: Bearer {accessToken}`, `localStorage.accessToken` | 동일 헤더·동일 저장 키 유지 | 변경 없음 |
| `client.js` 업로드 | `FormData` 지원 시 `admin.js`가 `client.js` 사용 | `request()`에서 `body instanceof FormData` 자동 처리 | 변경 없음 |

### 2-2. Spring Security와 Stateless JWT 스택

- **결정**: Spring Boot `4.2.1` BOM이 관리하는 `spring-boot-starter-security`, `spring-security-oauth2-jose`(Nimbus JOSE + JWT), `spring-boot-starter-security-test`(또는 `spring-security-test` — `002-base` 설정 시 Spring Boot `4.2.1` BOM 모듈명 확인)를 `build.gradle`에 추가하고, HMAC-SHA256(`HS256`) 서명의 **단일 Stateless `accessToken`**(기본 만료 24시간 `86400초`)을 발급·검증한다.
  - 토큰 클레임: `sub` = 십진수 `userId` 문자열(예: `"1"`), `role` = `"USER"` 또는 `"ADMIN"`, `iat`, `exp`.
  - 보안 필터: `OncePerRequestFilter` 또는 Nimbus `JwtDecoder` 기반 `BearerTokenAuthenticationFilter`로 `SecurityContext`에 `AuthUser(long userId, UserRole role)` principal과 `ROLE_USER` / `ROLE_ADMIN` 권한을 세팅한다(`Authentication.getName()`은 `String.valueOf(userId)` 반환).
  - CORS 연동: `001-base`의 `CorsConfig`(@Profile("local") `WebMvcConfigurer`)가 시큐리티 필터 뒤에서 막히지 않도록 `SecurityConfig`에 `http.cors(Customizer.withDefaults())`를 반드시 활성화한다(로컬 개발 시 `Authorization` 헤더 `OPTIONS` preflight 허용).
  - 예외 응답: 커스텀 `AuthenticationEntryPoint`(`401 UNAUTHORIZED`)와 `AccessDeniedHandler`(`403 FORBIDDEN`)가 **Spring Boot `4.2.1`의 Jackson 3 (`tools.jackson.databind.json.JsonMapper`)**을 사용해 `001`의 `ErrorResponse` JSON(`fieldErrors` 생략)을 응답한다. (`com.fasterxml.jackson.databind.ObjectMapper`는 Spring Boot 4 기본 직렬화기가 아니므로 쓰지 않는다.)
  - 비밀키(`ONDONGNE_AUTH_JWT_SECRET`): 32바이트 이상 문자열. `local`·`test` 프로필에서는 개발용 기본값을 두고, `prod` 프로필에서는 미설정 시 부팅 실패하게 강제한다.
- **이유**: 외부 `jjwt` 버전 관리 부담 없이 Spring Boot BOM 호환성과 표준 Security 테스트(`@WithMockUser`·커스텀 `SecurityMockMvcRequestPostProcessors`)를 바로 쓸 수 있다. 또한 MVP 3일 시연 범위에서 Refresh Token 테이블과 재발급 경합을 빼고 만료 시 `401` → 로그인 시트 재유도 + 수집 즉시 중단(`FR-006`)으로 단순화하는 편이 안전하다.
- **검토한 대안**:
  - `jjwt` 라이브러리 + `POST /api/auth/refresh` 토큰 테이블: 시연 범위 대비 구현·테스트 복잡도가 크고, Refresh Token 저장소 파기·회전 관리가 늘어 버렸다.
  - 서버 세션 쿠키(JSESSIONID): Vite 개발 프록시, 모바일 PWA 재기동, `Authorization: Bearer` 기준의 `001` 가정과 맞지 않아 버렸다.

### 2-3. 카카오 OAuth2 인가 코드 교환 (`FR-002`, `FR-003`)

- **결정**: 프론트가 `GET /api/auth/config`로 `kakaoClientId`를 받아 카카오 인가 페이지로 이동하고, 리다이렉트 복귀 경로(`/auth/kakao/callback`)에서 받은 `code`와 `redirectUri`를 `POST /api/auth/kakao`로 보내 JWT를 발급받는다.
  - 서버는 `KakaoOAuthClient` 인터페이스 뒤에서 Spring `RestClient`(연결 3초·읽기 5초 타임아웃)로 카카오 토큰 엔드포인트(`/oauth/token`)와 사용자 정보 엔드포인트(`/v2/user/me`)를 호출한다. `RestClientException` 등 교환 실패 시 토큰·인가 코드·시크릿·응답 본문을 로그에 남기지 않고 `BusinessException(ErrorCode.KAKAO_AUTH_FAILED)`(`401`)로 변환한다.
  - 자동 테스트에서는 가짜 `KakaoOAuthClient`를 주입해 네트워크 없이 결정적으로 검증한다.
  - 카카오 프로필에서는 `id`(문자열 변환)와 표시 닉네임(없으면 `"이웃"`)만 읽고 실명·전화번호·이메일 등은 요청·저장하지 않는다(헌법 III, `FR-025`).
- **이유**: 카카오 앱 설정과 시연 도메인 변경 시 `KakaoOAuthClient`와 `.env`만 맞추면 되고, 로그인 전후 상태 유지에 쿠키·세션을 쓰지 않아 CORS/서드파티 쿠키 차단에 강하다.
- **검토한 대안**: 프론트가 카카오 JS SDK로 액세스 토큰을 받아 바로 서버에 넘기는 방식. 토큰 검증 책임이 애매하고 OAuth redirect 기반 `pendingAction` 복귀 테스트와 통일성이 떨어져 인가 코드 교환 방식을 택했다.

### 2-4. 설정 스위치 기반 시험용 로그인 (`FR-004`, `T-5`)

- **결정**: 서버 설정 스위치 `ondongne.auth.demo-enabled`(`ONDONGNE_AUTH_DEMO_ENABLED`, 기본값 `false`, `application-local.yml`에서는 `true`, 시연용 HTTPS `prod` 서버에서는 리허설·시연 시 `.env`로 `true` 허용 가능)를 둔다.
  - `GET /api/auth/config`가 `{ kakaoEnabled, kakaoClientId, demoLoginEnabled }`를 반환한다.
  - `demoLoginEnabled == false`인 환경에서는 로그인 시트의 시험용 로그인 보조 영역을 아예 렌더링하지 않고, `POST /api/auth/demo` 호출 시에도 서버가 `403 DEMO_LOGIN_DISABLED`로 즉시 거부한다(`T-5`).
  - `demoLoginEnabled == true`일 때 `POST /api/auth/demo` `{ role: "USER" | "ADMIN", slot?: 1 | 2 }`는 고정 시험 계정(`provider = 'DEMO'`, `provider_user_id = 'demo-user-1'|'demo-user-2'|'demo-admin-1'`)을 `users`에 upsert하고 JWT를 발급한다. `slot`은 상대 기기 2인 동시 시연(서로 다른 두 시민 참여자, `T-1` 타인 세션 차단 재현)에 쓴다.
- **이유**: 경보 0건인 초기·해제 직후 상태에서도 관리자가 즉시 로그인해 모의 발령할 수 있고(`001 US4` 선행), 두 기기에서 서로 다른 시민 계정으로 타인 세션 차단(`T-1`)과 복수 참여를 바로 재현할 수 있으며, 실제 운영 전환 시 환경 변수 한 줄로 완전 차단된다.
- **검토한 대안**: 개발 환경용 JWT 문자열 하드코딩. 사용자별 `userId`가 DB와 맞지 않고, `prod` 리허설 서버에서 다른 기기(모바일)로 로그인 테스트를 하기 어려워 설정 스위치 기반 엔드포인트로 결정했다.

---

## 3. 수색 세션과 이동 경로 정합성 (`F12`, `F13`, `F15`)

### 3-1. 전역 1인 동시 1수색 강제 (`FR-011`, `T-2`)

- **결정**: `search_sessions`에 `status` (`'ACTIVE'`, `'COMPLETED'`, `'PURGED'`)를 두고 PostgreSQL **부분 유니크 인덱스**를 건다:
  ```sql
  CREATE UNIQUE INDEX uq_search_sessions_active_user
      ON search_sessions (user_id)
      WHERE status = 'ACTIVE';
  ```
  `POST /api/alerts/{alertId}/searches` 요청 시 서비스는 먼저 기존 `ACTIVE` 세션을 조회한다.
  1. 기존 `ACTIVE` 세션이 **없으면** `ACTIVE` 새 세션을 생성해 `201 Created`(`resumed: false`)를 반환한다. (동시 더블 탭 경합으로 `DataIntegrityViolationException` 발생 시 재조회해 아래 2·3번 규칙으로 응답한다.)
  2. 기존 `ACTIVE` 세션의 `alertId`가 **요청과 같고** `!AlertQueryService.isActive(alertId)`이면(아래 4-2 자가 정리) 즉시 `PURGED`로 정리한 뒤 `404 ALERT_NOT_FOUND`를 반환하고, 경보가 아직 `ACTIVE`이면 기존 세션을 `200 OK`(`resumed: true`, 기존 유효 구간과 `lastClientSeq` 포함)로 복구 반환한다.
  3. 기존 `ACTIVE` 세션의 `alertId`가 **다른 경보**인 경우, 그 다른 경보가 이미 해제되었다면(`!AlertQueryService.isActive(otherAlertId)`) 별도 트랜잭션(`REQUIRES_NEW`)으로 즉시 `PURGED` 정리한 뒤 새 세션을 만들고, 다른 경보도 아직 `ACTIVE`라면 `409 ALREADY_SEARCHING`을 반환해 새 세션을 만들지 않는다.
- **이유**: 앱 레벨 검사만 두면 모바일 더블 터치나 네트워크 재시도 시 `ACTIVE` 세션이 2개 생길 수 있다. DB 부분 유니크 인덱스로 1인 1수색 불변식을 물리적으로 보장한다.
- **검토한 대안**: `(user_id, alert_id)` 기준 유니크 인덱스. 다른 경보에서 동시에 두 번째 세션을 여는 것을 막지 못해 `user_id` 단독 부분 유니크 인덱스로 정했다.

### 3-2. 묶음 위치 전송과 도착 순서 무관 결정적 판정기 (`TrackEvaluator`, `FR-015`~`FR-018`, `T-3`)

- **결정**:
  1. **전송 주기·단위**: 단말은 수색 중 `watchPosition`으로 위치를 받아 각 샘플에 세션 내 단조 증가 순번 `clientSeq`(`1, 2, ...`, 세션 복구 시 `lastClientSeq + 1`부터 이어 붙임)와 기기 기록 시각 `recordedAt`, 오차 반경 `accuracyM`을 기록한다. 단말은 **10초 간격 또는 5개 누적 시** `POST /api/searches/{sessionId}/tracks`로 최대 100개씩 묶음 전송한다.
  2. **DB 중복 제거 및 영속성 컨텍스트 관리**: 요청 내 `points` 자체의 중복 `clientSeq`를 먼저 걸러 `duplicateCount`에 반영한 뒤, `track_points`에 `UNIQUE (session_id, client_seq)`를 두고 PostgreSQL `INSERT ... ON CONFLICT (session_id, client_seq) DO NOTHING`으로 재전송 배치를 멱등 수용한다(`duplicateCount` 합산). 네이티브 벌크 `INSERT`/`UPDATE`와 JPA 읽기를 같은 트랜잭션에서 섞을 때 Hibernate 1차 캐시가 꼬이지 않도록 `JdbcTemplate` 또는 `@Modifying(clearAutomatically = true, flushAutomatically = true)`/`EntityManager.clear()`를 사용한다.
  3. **경합 차단 · 락 순서 · 결정적 재평가**: 데드락을 막기 위해 `SearchSessionService`는 `SELECT ... FOR UPDATE`를 **잡기 전에** 먼저 경보 활성 여부(`AlertQueryService.isActive`)를 확인한다. 비활성이면 행 잠금 없이 `REQUIRES_NEW`로 자가 파기(`SearchPurgeService.purgeByAlertId`)를 실행한 뒤 오류를 돌려준다. 경보가 활성이면 `search_sessions` 행을 `SELECT ... FOR UPDATE`로 잠근 뒤, **잠금 직후** `session.status == ACTIVE` 및 `AlertQueryService.isActive(alertId)`를 다시 확인해 동시 파기/종료 경합을 차단한다. 이어 세션의 모든 `track_points`를 `(recorded_at ASC, client_seq ASC)` 순으로 읽어 순수 자바 도메인 컴포넌트 **`TrackEvaluator`**로 재판정한다(시연 기준 2시간·1초 1점 = 7,200점도 메모리 순회 `< 2ms`로 완료, 실제 10초 묶음 전송 기준 수백 점 수준). `lastClientSeq`는 `REJECTED_*`를 포함한 전체 저장 점의 `COALESCE(MAX(client_seq), 0)`이며, 응답의 `batch.*Count`는 이번 요청으로 새로 들어간 점들의 재평가 후 상태 집계다.
  4. **판정 순서와 수치 (`FR-017`, clarify Q5)**: 시간 차 `Δt`는 밀리초 정밀도(`(t_i - t_prev).toMillis() / 1000.0`)로 계산하며, 정렬된 점 $p_i$마다 다음 순서로 판정한다.
     - ① **오차 필터**: `accuracyM > 50.0` → `filter_status = REJECTED_ACCURACY`, `segment_no = null`. 직전 유효점(`prevValid`)을 갱신하지 않는다.
     - ② **단절 구간 분리**: 첫 유효점(`prevValid == null`)이면 `segment_no = 1`로 시작한다. `prevValid != null`이고 경과 시간 `Δt_ms >= 60_000L`(60초 이상)이면 **속도 비교를 생략하고 직선 거리도 더하지 않은 채** `segment_no = currentSegment + 1`로 새 구간을 시작하고 `prevValid = p_i`로 갱신한다. (장시간 화면 잠금·앱 전환 복귀 첫 점이 멀리 떨어져 있어도 이후 점들이 연쇄 `REJECTED_SPEED`로 잠기는 현상을 방지한다.)
     - ③ **속도 필터**: `0 <= Δt_ms < 60_000L`인 연속 구간에서 하버사인 거리 $d$(m)를 계산한다. **동일 시각(`Δt_ms == 0`)인데 좌표가 다르면($d > 0$)** 비정상 점프로 보아 제외하고(동일 시각·동일 좌표 $d == 0$은 거리 0m로 수용), `Δt > 0`이고 $d / \Delta t > 15.0\text{ m/s}$(약 54km/h)이면 `filter_status = REJECTED_SPEED`, `segment_no = null`로 제외하고 `prevValid`를 유지한다.
     - ④ **유효 수용**: 위 조건을 통과하면 `filter_status = ACCEPTED`, `segment_no = currentSegment`, `totalDistance += d`(직전 점이 같은 구간의 `prevValid`일 때만 누적, 새 구간 첫 점은 `0` 더함), `prevValid = p_i`. 최종 `search_sessions.distance_m = Math.round(totalDistance)`로 저장한다.
- **이유**: 단순 append-only 필터는 지연 배치(과거 시각 점이 뒤늦게 도착)가 들어오면 이미 계산된 이후 점의 속도·거리 판정과 어긋나고, "도착 순서와 무관하게 같은 경로와 거리 유지(`FR-016`)"를 지킬 수 없다. 행 잠금 + `(recorded_at, client_seq)` 전체 재평가 방식은 코드가 단순하고 부수 효과가 없으며 단위 테스트(`T-3`)로 100% 결정성을 증명할 수 있다.
- **검토한 대안**:
  - 1점마다 `POST /track` 전송: 모바일 백그라운드 복귀·지하 구간 후 밀린 30점을 보낼 때 HTTP 왕복이 폭증해 묶음 전송(`points[]`)으로 바꿨다.
  - 최근 N초 점만 부분 재계산: 단절 경계(60초 전후)와 구간 번호(`segment_no`)가 어긋날 버그 위험이 커서 전체 재평가(세션당 최대 수백~수천 행)를 택했다.

### 3-3. 원자적 수색 종료와 재시도 (`FR-019`, `FR-020`)

- **결정**: `PATCH /api/searches/{sessionId}/finish` 요청 본문에 선택적 `points[]`(종료 직전 단말 미전송 큐에 남은 마지막 점들)를 함께 받을 수 있게 한다. 서버는 한 트랜잭션 안에서 경보 활성 pre-check → `selectForUpdate` → `status` 및 `isActive` 재확인(`PURGED` 또는 비활성이면 `409 ALERT_RELEASED`) → 미전송 `points` 병합 및 `TrackEvaluator` 재평가 → `status = 'COMPLETED'`, `ended_at = now()` 저장까지 원자적으로 처리하고 요약(`sessionId, alertId, status, startedAt, endedAt, durationSeconds, distanceM, validPointCount`)만 반환한다(원좌표 목록 미반환).
  - 이미 `COMPLETED`인 세션에 `POST /tracks`가 오면 `409 SESSION_ENDED`로 거부한다(`T-2`).
  - 종료 응답이 통신 단절로 유실되어 단말이 `PATCH /finish`를 다시 보낸 경우(경보 활성 & 이미 `COMPLETED`), `points`가 비어 있거나 **`points` 안의 모든 `clientSeq`가 해당 세션 `track_points`에 이미 저장되어 있으면**(미저장 새 점 0건) `409` 대신 저장된 완료 요약을 `200 OK`로 멱등 반환한다. 종료 뒤 아직 저장되지 않은 새 `clientSeq`가 1건이라도 포함돼 있으면 `409 SESSION_ENDED`로 거부한다.
- **이유**: 사용자가 수색 종료를 눌렀는데 마지막 몇 초간의 위치 저장과 종료 요청이 두 번의 API 호출로 쪼개지면, 첫 번째는 성공하고 두 번째는 실패하는 어중간한 상태가 생긴다. 한 요청으로 묶어야 "종료 실패 시 재시도 가능(`FR-020`)"과 "종료 후 추가 위치 차단(`FR-019`)"이 충돌하지 않는다.
- **검토한 대안**: `POST /tracks` 성공 뒤에야 `PATCH /finish`를 호출하는 2단계 종료. 네트워크 불안정 시 절반만 성공하는 문제가 있어 통합 원자 종료로 정했다.

### 3-4. 화면 자동 꺼짐 방지 (`FR-018`)

- **결정**: `src/composables/useWakeLock.js`를 두고 브라우저 표준 **Screen Wake Lock API** (`navigator.wakeLock.request('screen')`)를 사용한다.
  - 수색 진행 화면(`SearchingView.vue`) 활성 및 수색 세션 진행 중에만 요청하고, `document.visibilitychange`에서 화면이 다시 보일 때(`document.visibilityState === 'visible'`) 자동 재획득한다.
  - 수색 종료·경보 해제 수신·로그아웃·로그아웃/인증 만료 시 즉시 `wakeLockSentinel.release()`를 호출한다.
  - 미지원 브라우저(구형 웹뷰 등)나 배터리 절약 모드 거부 시 예외를 삼키고 수색을 막지 않는다(수동 화면 잠금으로 위치가 끊기면 `FR-017`의 `>= 60초` 새 구간 분리로 안전하게 이어진다).
- **이유**: 무음 `<video>`/`AudioContext`/카메라 트릭은 iOS Safari·Android Chrome에서 불필요한 미디어 권한 팝업, 상단 녹음/카메라 표시등, 미디어 컨트롤 노출을 일으켜 시민 신뢰를 해친다(clarify Q3 확정).
- **검토한 대안**: 무음 루프 비디오(`NoSleep.js` 방식) 및 카메라 스트림 트릭. 권한·UI 부작용 때문에 배제했다.

---

## 4. C4 임시 해제 신호와 원기록 파기 계약

### 4-1. 단말 해제 신호 임시 계약 (`FR-021`)

- **결정**: `004`에서 WebSocket/폴링 전송 수단을 확정하기 전까지, C4 단말 해제 신호의 논리 payload와 프론트 처리 진입점을 다음과 같이 임시 확정한다(`02_design/api.md`의 `ALERT_RELEASED` 형식과 정렬).
  ```json
  { "type": "ALERT_RELEASED", "alertId": 1, "releasedAt": "2026-12-21T15:10:00+09:00" }
  ```
  - 단말 반응 규칙(`searchStore.handleAlertReleased(alertId)`):
    1. `releasedAlertIds` 집합에 `alertId` 등록(001 `useAlertFreshness`와 공유)
    2. 현재 `activeSession?.alertId === Number(alertId)`뿐 아니라 **오프라인 종료 실패 재시도 상태(`pendingFinish?.alertId === Number(alertId)`)까지 포함해** 해당 경보와 연결된 상태·버퍼를 즉시 정리한다: `geolocation.clearWatch()` 즉시 중단, `useWakeLock().release()`, `sessionStorage`(`ondongne.pendingTracks.{sessionId}`, `ondongne.pendingFinish`) 및 메모리 미전송 큐 즉시 삭제, 진행 중 API `AbortController.abort()`, `"다시 저장"` UI 비활성화, 전역 `"수색 중"` 토스트 제거.
    3. 수색 진행 중이던 화면에서는 경보 종료 안내 후 공개 홈/수색 현황으로 안전 이탈.
  - 또한 API 호출(`POST /tracks`, `PATCH /finish`, `GET /searches/active`, `GET /searches/{id}`, `POST /alerts/{id}/searches`, `GET /alerts/{id}`)에서 `409 ALERT_RELEASED` 또는 `404 ALERT_NOT_FOUND`를 받을 때도 동일한 `handleAlertReleased(alertId)`를 즉시 실행한다. 앱 재접속 시 `GET /api/searches/active`가 `204`를 반환하면 오래된 `ondongne.pendingTracks.*`를 비운다(`pendingFinish`가 있으면 `GET /api/alerts/{alertId}`로 활성 여부를 확인하고 `404`면 함께 지운다).
  - 004 연결 전 검증·재현을 위해 브라우저 `window` 커스텀 이벤트 `ondongne:alert-released` (`detail: { type: 'ALERT_RELEASED', alertId, releasedAt }`) 리스너를 앱 루트에 연결한다.
- **이유**: 004의 실시간 채널 구현을 기다리지 않고도 002 단독으로 헌법 III(해제 즉시 중단·버퍼 비우기·재접속 복원 0회)를 완전히 구현하고 재현할 수 있으며, 004는 실시간 수신 핸들러에서 `handleAlertReleased(event.alertId)` 한 줄만 연결하면 된다.
- **검토한 대안**: 002에서 임시 WebSocket/SSE를 먼저 구현하기. C6(실시간 채널) 범위인 004와 구현이 겹쳐 `feature-split.md` 분담에 어긋난다.

### 4-2. 경보별 수색 원기록 파기 계약과 지연 자가 정리 (`FR-022`, `T-4`)

- **결정**: `search` 도메인은 `005`(공식 해제 및 전체 도메인 파기 오케스트레이션)가 호출할 내부 도메인 서비스 **`SearchPurgeService.purgeByAlertId(long alertId)`** 를 제공한다. 실행 시 단일 트랜잭션 안에서 다음을 수행한다.
  1. 해당 `alertId`의 모든 `search_sessions` 행을 `session_id ASC` 순으로 `SELECT ... FOR UPDATE` 잠금을 먼저 잡아 진행 중 `POST /tracks`·`PATCH /finish` 커밋과의 역전 경합을 막는다.
  2. 해당 `alertId`의 모든 `search_sessions`에 속한 `track_points` 행을 전량 `DELETE` 한다.
  3. 해당 `alertId`의 `ACTIVE` 세션을 `status = 'PURGED'`, `ended_at = now()`, `purged_at = now()`로, `COMPLETED` 세션을 `status = 'PURGED'`, `purged_at = now()`로 전환한다(`distance_m`과 `started_at`/`ended_at` 집계치만 남긴다).
  4. 삭제된 `track_points` 건수, 닫힌 `ACTIVE` 세션 건수, 전환된 `PURGED` 세션 건수를 담은 `PurgeResult`를 반환해 `005`가 파기 성공을 확인한 뒤 완료 표시할 수 있게 한다(헌법 III).
  - **지연 자가 정리(005 병합 전 안전장치)**: `005`가 아직 구현되지 않았거나 DB SQL로 직접 `alerts.status = 'RELEASED'`가 된 상태에서 `SearchSessionService`가 **행 잠금(`SELECT ... FOR UPDATE`)을 잡기 전 pre-check 단계에서** `!AlertQueryService.isActive(alertId)`를 감지하면, 별도 트랜잭션(`Propagation.REQUIRES_NEW`)으로 `SearchPurgeService.purgeByAlertId(alertId)`를 즉시 실행한 뒤 `409 ALERT_RELEASED`(시작 시엔 `404 ALERT_NOT_FOUND`)를 응답한다. (`FOR UPDATE` 잠금 중에는 `REQUIRES_NEW`를 부르지 않아 데드락이 발생하지 않는다.) 덕분에 해제된 경보에 묶여 있던 시민의 `uq_search_sessions_active_user` 잠김도 즉시 풀린다.
- **이유**: 정상 경로(005 호출)와 예외 경로(005 연결 전 테스트·지연 요청) 모두에서 원좌표 0건, 재수색 가능, 재노출 0회를 보장한다.
- **검토한 대안**: `005`가 `TrackPointRepository`를 직접 호출해 삭제하기. 도메인 경계 위반(기능 분담 3장)이므로 서비스 메서드 계약으로 제공한다.

### 4-3. 마이 화면 식별 정보 무(無)저장 설계 (`FR-023`, `FR-024`)

- **결정**: `search_sessions` 테이블에는 실종자 가린 이름, 실종 장소(`last_seen_addr`), 지역명(`region_name`)을 **아예 컬럼으로 두지 않는다**.
  - `GET /api/users/me/searches`는 각 세션의 `alertId`에 대해 `AlertQueryService.isActive(alertId)`를 배치 확인해, `status != 'PURGED' && active`인 경우에만 `alertId`(숫자)와 `displayStatus: "ACTIVE" | "COMPLETED"`를 반환한다.
  - 경보가 해제되었거나(`!isActive`) 세션이 `PURGED` 상태이면 `displayStatus: "PURGED"`, `alertId: null`만 반환하고 `startedAt`, `endedAt`, `durationSeconds`, `distanceM`만 노출한다.
  - 프론트 `MyView.vue`는 진행 중인 항목(`alertId != null`)에 한해서만 공개 **`GET /api/alerts`(위치 파라미터 `lat`/`lng` 없이 호출해 반경 필터 없이 전체 진행 중 경보 수신)** 응답과 매칭해 경보 요약을 붙이고 상세 링크(`/alerts/{alertId}`)를 연결한다. 만약 `items[].alertId`가 전체 진행 중 경보 목록에 없으면 동시 해제된 것으로 간주해 `"동선 파기됨"`(클릭 비활성)으로 처리한다. `PURGED` 항목도 동일하게 클릭 비활성 행으로 렌더링한다.
  - `KakaoMap.vue` 연동 (`feature-split.md` 7장): `001-base`의 `KakaoMap.vue`(A 소유)는 지도 인스턴스 외부 노출이 없으므로, `002-us1-us2` MR에서 A와 조율해 `@ready` 이벤트(`{ map, kakao }`)와 `.wrap` 내부 `<slot />` 한 곳을 열고, 다중 구간 `Polyline` 렌더링은 B의 별도 컴포넌트 `SearchPathLayer.vue`로 분리해 올린다.
- **이유**: 세션 테이블에 식별 문자열을 복사해 두지 않으면 파기 누락 버그가 원천적으로 발생할 수 없다.
- **검토한 대안**: `search_sessions`에 `alert_summary_snapshot`을 두고 파기 시 `NULL` 업데이트하기. 파기 전 스냅샷 동기화 문제가 생기고 헌법 III 위반 위험이 커서 버렸다.

---

## 5. C5 프론트 공통, PWA, 브랜드 토큰

### 5-1. `src/api/client.js` 하위 호환 확장 (`FR-006`)

- **결정**: 기존 `001` 코드(`request('GET', '/alerts', { params, mock })`)가 수정 없이 동작하도록 `request(method, path, { params, body, headers, signal, timeoutMs, suppressToast, silentAuth, mock, mockError } = {})` 시그니처를 유지하면서 다음을 보완한다.
  - `ApiError` 클래스 (`status`, `code`, `message`, `fieldErrors`)를 도입해 HTTP 오류(백엔드 `ErrorResponse` JSON 파싱), 네트워크 오류(`status: 0, code: 'NETWORK_ERROR'`), 시간 초과/중단(`code: 'TIMEOUT' | 'ABORTED'`)을 한국어 사용자 메시지로 정규화한다. 백그라운드 위치 재전송처럼 UI를 가리지 않아야 하는 호출은 `suppressToast: true`로 전역 오류 토스트(`GlobalToast`)를 억제한다.
  - `body instanceof FormData`일 때 `Content-Type` 헤더를 강제 설정하지 않아 브라우저가 `multipart/form-data; boundary=...`를 자동 지정하게 한다(`001/research.md 7절`의 `admin.js` 임시 업로드 함수 통합 지원).
  - `params`에서 `null`/`undefined`/빈 문자열 키를 자동 제거해 `?lat=undefined` 같은 잘못된 쿼리를 막는다.
  - `401 UNAUTHORIZED` 응답 시 등록된 인증 만료 핸들러를 호출해 만료 토큰 정리, 진행 중 수색 수집·Wake Lock 중단(`FR-006`), 로그인 시트/안내 전환을 일괄 수행한다. 또한 기존 `001-base` `HomeView.vue`가 마운트 시 비로그인 상태에서 `getMe()`를 호출하거나 만료 토큰으로 홈 진입이 막히지 않도록(`FR-001`, 헌법 I) `002-base`에서 `userStore.restoreAuth()`가 `silentAuth: true`로 토큰을 검증하고 만료(`401`)일 때만 조용히 정리하고 통신 오류·`5xx`면 토큰을 남기며, `HomeView.vue`는 `await user.restoreAuth()`를 부르도록 MR 설명으로 A와 조율한다. `userStore.setMe()`는 `alertRadiusKm`가 없어도 기본값 `radiusKm = 2`를 보존한다.
  - 기본 타임아웃 `10000ms` (`timeoutMs`로 재정의 가능) + 외부 `AbortSignal` 합성.
- **이유**: 헌법 IV("한 번 정한 뒤에는 두 사람이 같은 계층과 토큰을 쓴다")를 지키면서 이미 병합·구현 중인 `001` API 모듈을 깨뜨리지 않기 위해서다.
- **검토한 대안**: Axios 도입 또는 함수 시그니처 변경(`api.get()` 등). `001` 파일(`alerts.js`, `admin.js`) 전부 수정이 필요해 `fetch` 기반 `request()` 확장을 유지한다.

### 5-2. 라우터 가드와 `sessionStorage` 1회 복귀 (`FR-003`, `FR-005`)

- **결정**: 로그인 전후 복귀 의도는 브라우저 **`sessionStorage`(`ondongne.pendingAction`)**에 JSON(`{ type: 'ROUTE' | 'START_SEARCH', alertId?, to, createdAt }`)으로 저장하고, 로그인 완료 직후(카카오 콜백 또는 시험용 로그인 성공) **읽는 즉시 `removeItem`으로 1회 소비**한다.
  - `type: 'ROUTE'`: `/my`나 `/admin/mock` 등 인증·권한이 필요한 경로로 1회 이동한다.
  - `type: 'START_SEARCH'`: `KakaoCallbackView` 또는 `LoginSheet` 시험용 로그인 성공 시 `userStore.pendingStartAlertId = pending.alertId`를 1회 설정한 뒤 `/alerts/{alertId}` 또는 `/status`로 돌아간다(이미 해당 화면에서 시험용 로그인을 완료한 경우에도 `SearchJoinAction.vue`가 `onMounted` + `watch`로 즉시 감지해 `pendingStartAlertId`를 1회 소비·삭제). 소비 시 ① 대상 경보 활성 재확인(`GET /api/alerts/{id}`, `404`면 안내 후 미시작) → ② 브라우저 위치 권한 확인(`FR-008`) → ③ `POST /api/alerts/{id}/searches` 호출 순서로 진행한다.
  - `sessionStorage` **`ondongne.pendingAction`**은 `createdAt` 기준 유효시간(15분)을 두고, 로그인 취소(`LoginSheet` 닫기), 카카오 인가 오류/취소 콜백(`?error=...` 또는 `code` 누락), `/api/auth/kakao` 교환 실패 시에도 즉시 삭제한다.
  - **도메인별 라우트 분리 (`src/router/routes/{alert,admin,public,search}.js`)**: 현행 종류별 폴더(`api/`, `views/`, `components/`, `stores/`, `mocks/`)는 유지하되, 라우트 배열만 도메인별 파일(`alert.js`·`admin.js` A, `public.js`·`search.js` B)로 쪼개 `router/index.js`에서 전개(`...`) 합병해 2인 협업 시 라우터 병합 충돌을 차단한다(기능 분담 7장 정렬). Vue Router 5 권장 규약대로 `beforeEach`는 `next` 콜백 없이 반환값(`true` / `false` / route 객체)만 쓰며, Pinia 4 Setup Store(`user`, `search`, `toast`)는 모듈 최상위가 아닌 가드 콜백 내부에서 호출하고 명시적 `reset()` 메서드를 둔다.
  - `router.beforeEach`는 `meta.requiresAuth`, `meta.requiresAdmin`을 검사한다. 비로그인이면 `pendingAction`을 저장한 뒤 `LoginSheet`(모달/시트)를 띄우고, 로그인은 되었으나 `role !== 'ADMIN'`이면 `/forbidden`(`ForbiddenView.vue`, `"관리자 권한이 필요합니다"`)으로 진입을 차단한다(`FR-005`). (`AdminLayout.vue`·`AlertDetailView.vue`·`MyView.vue`가 아직 참조하는 `admin-test-alert`, `zone-map`, `onboard` 라우트 이름은 각 후속 작업이 교체하기 전까지 리다이렉트·별칭으로 유지해 `002-base` 단독 병합 시 런타임 오류를 막는다.)
  - `localStorage.accessToken` 복원: 앱 부팅 시(`main.js` 또는 루트 가드 전) 토큰이 있으면 `GET /api/users/me`와 `GET /api/searches/active`를 확인해 로그인 상태와 진행 중 수색 세션을 복구한다(`FR-011`).
- **이유**: 카카오 OAuth 리다이렉트는 전체 페이지를 새로 불러와 Pinia 메모리가 초기화되므로 스토리지가 필요하고, `localStorage` 대신 `sessionStorage`를 쓰면 탭을 닫았다 다시 열 때 오래된 복귀 의도가 되살아나지 않는다. 또한 로그인 복귀 직후 곧바로 `POST /searches`를 부르지 않고 위치 권한과 경보 상태를 먼저 확인해야 헌법 I·III("취소·해제·권한 거부 시 수색을 시작하지 않는다")를 지킬 수 있다.
- **검토한 대안**: Pinia 상태만 유지 또는 쿼리 파라미터 `redirect=...`로 수색 자동 시작. Pinia는 OAuth 리다이렉트에서 날아가고, 쿼리 URL은 새로 고침할 때마다 재실행(1회성 위반)될 위험이 있어 버렸다.

### 5-3. 하단 3탭(`홈·수색 현황·마이`)과 전역 `"수색 중"` 토스트 (`FR-007`)

- **결정**:
  - 격자 시절의 `/onboard` 첫 진입 로그인 강제와 `/alerts/:id/zones` 4탭을 제거하고, `MobileLayout.vue` 하단 메뉴를 **홈(`/`) · 수색 현황(`/status`) · 마이(`/my`) 3탭**으로 개편한다(이 3개 라우트 `meta.tab === true`에서만 표시).
  - `/status`(`StatusView.vue`)는 비로그인 사용자도 열 수 있는 공개 수색 현황 화면으로, 진행 중 경보 목록을 불러와 선택 경보의 합산 밀집도 지도 영역(002는 경보 목격 지점·기본 지도 틀·`수색 참여하기` 버튼과 종료 직후 요약 배너, 004에서 4단계 밀집도 오버레이 결합)을 표시하고, 진행 중 경보가 0건일 때만 `"현재 진행 중인 경보가 없습니다"`를 표시한다.
  - 전역 `ActiveSearchToast.vue`(`role="status" aria-live="polite"`)와 일시 오류 안내 `GlobalToast.vue`, 로그인 시트 `LoginSheet.vue`(공용 `ModalSheet.vue` 재사용)는 **`App.vue` 루트에서 `<Teleport to="body">`로 마운트**한다(일시 오류 토스트가 상시 `"수색 중"` 바를 지우지 않게 분리하며, `/admin/**` 직접 진입 시에도 로그인 시트가 정상 표시되고 카카오 지도·Three.js 캔버스와의 z-index 충돌을 막는다). `ActiveSearchToast.vue`는 `searchStore.activeSession != null`이고 현재 라우트가 `searching`·`report`·`admin*`·로그인 시트 열림 상태가 아닐 때 표시한다. 하단 탭이 있는 3개 화면에서는 탭 위(`bottom: calc(var(--bottom-nav-height) + 12px + env(safe-area-inset-bottom, 0px))`), `AlertDetailView` 등 비탭 화면에서는 상단 헤더 바 바로 아래 고정 위치에 두고, 클릭 시 `/alerts/{activeAlertId}/searching`으로 즉시 복귀한다.
- **이유**: 스토리보드 v2 및 clarify Q2/Q6 확정 동작과 100% 일치한다.

### 5-4. PWA 서비스 워커와 확정 브랜드 토큰 (`FR-026`, 헌법 III)

- **결정**:
  - `vite.config.js` 및 `index.html`: `VitePWA`의 `registerType`을 `'autoUpdate'`에서 **`'prompt'`**로 변경해 수색 진행 중 새 서비스 워커가 강제 `skipWaiting` + 새로 고침을 일으키지 않게 막는다. Workbox에 `navigateFallbackDenylist: [/^\/api\//]`, `runtimeCaching: []`, `cleanupOutdatedCaches: true`, `maximumFileSizeToCacheInBytes: 4 * 1024 * 1024`(`three 0.187` 번들 빌드 초과 방지)를 설정해 `/api/**` 응답이 절대 서비스 워커 캐시에 남지 않도록 보장한다(헌법 III). `Vite 8`에서는 구형 객체형 `rollupOptions.output.manualChunks`를 쓰지 않는다. `index.html`의 `<meta name="theme-color">`도 `#1E3A8A`로 바꾸고 `apple-touch-icon.png` 링크를 더한다.
  - `public/` 아이콘: 확정 원본 `../artifact/assets/pwa-icon.png`에서 `192×192`, `512×512`(regular + maskable) 및 `apple-touch-icon.png`(`180×180`)를 생성해 `frontend/public/`에 배치하고 manifest `theme_color: '#1E3A8A'`, `background_color: '#F6F8FB'`로 맞춘다.
  - `src/styles/tokens.css`: 기존 CSS 변수 이름(`--bg`, `--card`, `--ink`, `--mute`, `--line`, `--on`, `--onbg`, `--ok`, `--okbg`, `--go`, `--gobg`, `--danger`, `--me`, `--kakao`, `--radius`, `--radius-lg`, `--tap`)을 **유지**하면서 색상 값을 [brand-mascot.md](../../02_design/brand-mascot.md) 팔레트로 교체하고 브랜드/레이어 토큰(`--brand`, `--brand-dark`, `--alert-red`, `--unknown`, `--bottom-nav-height`, `--z-appbar`~`--z-sheet`)을 추가한다. 다크 모드에서도 카카오 로그인 버튼(`#FEE500` / `#191919`)은 반전하지 않는다.
- **이유**: 기존 CSS 변수명을 유지해야 A가 만든 `001` 컴포넌트(`AlertCard`, `AppButton`, `AppTag`, `Figure3D`)가 수정 없이 새 브랜드 톤으로 자연스럽게 전환된다.
- **검토한 대안**: `autoUpdate` 유지 및 전면 새 CSS 토큰명 도입. 수색 중 세션 새로 고침 위험과 `001` 화면 전수 수정 부담이 커서 버렸다.

---

## 6. 타 도메인 의존 항목 정리

| 대상 | 내용 | 처리 방법 |
| --- | --- | --- |
| `001` (`alert`, A) | 경보 활성 판별, 경보 목록·상세 조회 | 백엔드는 `AlertQueryService.isActive(alertId)` 호출. 프론트는 `GET /api/alerts`, `GET /api/alerts/{id}` 사용(미병합 시 목 데이터로 시드 1건 대체 가능) |
| `004` (`search`·`report`·`realtime`, B) | 합산 발길 밀집도(F16), 목격 제보·112(F18·F19), 실시간 해제 채널(C6) | `SearchingView`와 `StatusView`에 `[data-slot="density-layer"]`, `[data-slot="report-112-actions"]` 자리를 두고, 실시간 채널에서 `searchStore.handleAlertReleased(alertId)`를 호출하도록 연결 |
| `005` (`alert`, A) | 공식 해제 시 수색 원기록 파기(F06) | `SearchPurgeService.purgeByAlertId(long alertId)`를 공개 도메인 서비스로 제공 |
