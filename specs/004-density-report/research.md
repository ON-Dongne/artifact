# Research: 발길 밀집도와 실시간 갱신, 목격 제보와 112 안내

**Feature**: `004-density-report` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## 1. 발길 밀집도 구간 분할 및 집계 알고리즘 (Q1=C, Q2=B, F16)

### Decision
> 2026-12-23: 길에 맞추는 방법은 [008 research](../008-road-footprints/research.md)에서 다시 정했다. 아래의 칸 집계와 공개 지연은 그대로 쓰고, 화면은 길에 맞춘 선을 먼저 보여 주며 칸은 길 자료가 없는 곳에서만 쓴다.

- 순수 Java 17 및 순수 JavaScript로 구현한 **Geohash precision 8 (`char(8)`, 위도 `37.5N` 기준 약 `38.2m x 19.1m`)**을 구간 단위로 사용한다.
- 같은 `segment_no` 내 연속된 `ACCEPTED` 지점 사이를 **`10m` 간격으로 선형 보간 샘플링**하여 각 지점이 속한 Geohash-8 셀 집합을 산출한다. `segment_no`가 다르거나(`>= 60s` 단절) `REJECTED_ACCURACY` / `REJECTED_SPEED`로 걸러진 지점은 절대 보간하거나 반영하지 않는다.
- 참여자 중복 제거는 `(alert_id, cell_hash, participant_key)` 복합 고유 키로 수행한다. 실제 수색 참여자는 `REAL:{userId}`, 합성 참여자는 `SYNTH:{n}`(시연용 투입 실행 내 고유 번호 또는 `SYNTH:{syntheticSessionId}`) 형식을 사용하여, 동일 참여자가 여러 세션이나 반복 왕복으로 같은 셀을 지나가도 `1명`으로 센다.
- 세션 단위 재조정(`reconcileSession`)을 적용한다. `session_key`는 실제 수색 `S:{sessionId}`, 합성 수색 `SYN:{syntheticSessionId}`로 구분한다. 위치 묶음 저장이나 종료로 `TrackEvaluator`가 과거 지점을 재판정할 때마다, 해당 `session_key`의 기존 `density_cell_visits` 행을 지우고 새 유효 셀 집합으로 교체한 뒤 영향 받은 `cell_hash` 집합에 대해서만 `density_cells`를 재집계한다.
- 조회 성능을 위해 비식별 구체화 테이블 `density_cells (alert_id, cell_hash, participant_count, level, updated_at)`를 유지한다. `level`은 `1`(1~2명), `2`(3~4명), `3`(5명 이상)이며 `0명` 셀은 저장 및 응답에서 생략한다.
- 종료된 수색(`COMPLETED`)과 시연용 합성 참여자(`SYNTHETIC`) 세션의 유효 기록은 즉시 전량 반영한다. 진행 중 수색(`ACTIVE`) 세션은 단독 참여자의 실시간 위치 및 경로 역추적을 막기 위해 아래 4가지 보호 장치를 적용한다(사용자 합의 완료):
  1. **이탈 지연 (`ondongne.density.active-delay: PT5M`, `5분`)**: 참여자가 다른 Geohash-8 셀로 이동한 시각(`departedAt`)으로부터 `departedAt + 5m <= now`인 셀만 공개 집계 후보가 된다. 현재 체류 셀(`departedAt == null`)은 항상 제외하며, 이미 방문했던 셀을 재방문하면 최근 순 맨 끝으로 이동하고 `departedAt = null`로 초기화해 다시 이탈 후 `5분`이 지날 때까지 공개 밀집도에서 철회한다.
  2. **최근 꼬리 셀 제외 (`ondongne.density.active-tail-exclude-cells: 3`)**: 가장 최근 방문 순 기준 마지막 고유 Geohash-8 셀 `3개`(위도 `37.5N` 기준 약 `60~110m`)는 `COMPLETED` 전환 전까지 항상 공개 밀집도와 WebSocket 발행에서 제외한다. 5분이 지나도 한 자리에 정차/체류 중인 위치가 노출되는 것을 막는다.
  3. **무변경 발행 생략**: `ACTIVE` 세션의 공개 적격 셀 집합이 기존 `density_cell_visits`에 저장된 셀 집합과 동일하면(`oldCells.equals(newCells)`), DB 쓰기와 `DENSITY_UPDATED` WebSocket 발행을 생략한다. `10초` 배치 업로드 주기가 외부에 드러나는 것을 막는다.
  4. **성숙 스윕 (`ondongne.density.maturation-sweep-ms: 30000`, `30초`)**: `DensitySchedulingConfig`의 스케줄 스윕이 새로운 `POST /tracks` 호출 없이도 `departedAt + 5m <= now`를 충족한 셀을 공개 밀집도로 승격한다.
- 참여자 본인의 파란 경로(`POST /tracks`, `GET /api/searches/active`)는 그대로 실시간 전체 `segments`를 반환해 `SearchingView.vue` 사용 경험을 유지한다.
- 공개 조회 응답에는 `{ alertId, updatedAt, cells: [{ cellHash, participantCount, level }] }`만 내려보낸다. 개인 식별자, 시각, 순서, 원경로, `session_key`, `participant_key`는 공개 응답에 절대 포함하지 않는다.

### Rationale
- Geohash-8은 외부 PostGIS 확장이나 별도 공간 DB 없이 표준 PostgreSQL 16과 Java 17/JS만으로 동일한 결정적 경계를 계산할 수 있다.
- 위도 `37.5N` 기준 약 `38.2m x 19.1m` 크기는 도보 수색 골목 및 블록 구분에 적합하며, `10m` 간격 샘플링은 셀 경계를 가로지르는 빠른 도보 이동에서도 중간 셀 누락을 막는다.
- `session_key` 기준 재조정은 `002`의 `TrackEvaluator`가 늦게 도착한 점(out-of-order) 때문에 기존 지점을 `REJECTED_SPEED`로 바꾸거나 `segment_no`를 분리했을 때 과거 밀집도 잔여물을 깨끗이 제거할 수 있는 가장 단순하고 일관된 방법이다.
- `density_cells` 구체화 테이블은 공개 조회가 매번 `track_points` 원기록을 스캔하지 않도록 차단해 프라이버시 경계와 응답 속도를 함께 확보한다.
- `ACTIVE` 세션의 `5분` 이탈 지연과 최근 `3개` 고유 셀 제외 조합은 실시간 중복 수색 방지 효과를 유지하면서 단독 수색자의 현재 위치, 정차 위치, 이동 방향 역추적 위험을 낮춘다. `track_points`에 이미 `recorded_at`이 저장되어 있어 스키마 마이그레이션 없이도 결정적 재계산(`departedAt`과 최근 방문 순서)이 가능하다. 무변경 발행 생략은 업로드 타이밍 부채널을 차단하고, `30초` 스윕은 이동을 멈추거나 앱이 대기 중일 때도 만료된 과거 셀이 누락되지 않게 한다.

### Alternatives considered
- **고정 미터 격자(기준점 상대 좌표)**: 경보마다 기준점이 달라지고 행정구역 대표 좌표 폴백 경보에서 원점이 이동하거나 경계 오차가 커질 수 있어 제외했다.
- **도로 링크/선분 스냅 매칭**: 외부 도로망 데이터와 맵 매칭 엔진이 필요해 이때는 제외했다. 008에서 OSM 길 자료와 직접 만든 맞추기 규칙으로 더했다.
- **증분 누적(+1만 수행)**: `TrackEvaluator`가 순서 뒤바뀐 점을 재평가해 기존 구간을 무효화할 때 감산이 불가능해 부정확한 밀집도가 남으므로 제외했다.
- **PostGIS `ST_GeoHash`**: 현재 프로젝트 의존성과 Testcontainers `postgres:16` 기본 이미지에 PostGIS가 없어 배포 및 테스트 복잡도가 올라가므로 순수 Java/JS 구현을 택했다.
- **진행 중 수색 종료 후 일괄 반영**: 장시간 수색 중 이웃이 이미 지나간 길을 피해 가는 핵심 가치가 사라져 제외했다.
- **진행 중 수색 전량 즉시 반영**: 단독 수색자의 실시간 현재 위치, 이동 방향, `10초` 업로드 시점이 공개 밀집도와 WebSocket 갱신에 그대로 드러나 스토킹 및 역추적 위험이 있어 보호 장치(`5분` 지연 + 최근 `3개` 고유 셀 제외 + 무변경 발행 생략)를 추가했다.
- **이탈 지연(`5분`)만 적용하고 꼬리 셀 제외 없음**: 한 자리에 `5분` 이상 정차해도 바로 직전 셀들이 노출되거나 직후 위치가 좁혀질 수 있어 최근 고유 `3개` 셀(`60~110m`)을 항상 제외했다.
- **매 배치 업로드마다 `DENSITY_UPDATED` 무조건 발행**: 공개 셀 집합 변화가 없는데도 발행하면 `10초` 업로드 주기 자체가 노출되므로 `oldCells.equals(newCells)`일 때 DB 쓰기와 발행을 생략했다.

## 2. 실시간 갱신 전송 방식 및 경보 해제 신호 확정 (C6, C4)

### Decision
- `spring-boot-starter-websocket` 기반 **원시 JSON WebSocket(STOMP 미사용)**을 사용한다.
- 공개 채널: `ws(s)://<host>/ws/alerts/{alertId}` (인증 불필요). 수신 이벤트는 `DENSITY_UPDATED`, `ALERT_RELEASED` 두 가지다.
- 관리자 채널: `ws(s)://<host>/ws/admin` (연결 직후 첫 프레임으로 `{ "type": "AUTH", "token": "<jwt>" }` 전송). 서버가 `JwtTokenService.parse(token)`으로 `UserRole.ADMIN`임을 검증하기 전까지 어떤 이벤트도 보내지 않고, `5초` 내 인증 실패 또는 권한 부족 시 close code `4401`/`4403`으로 닫는다. 인증 완료 후 `{ "type": "AUTH_OK" }`를 응답하고 `REPORT_UPDATED`, `KPI_UPDATED`, `DENSITY_UPDATED`, `ALERT_RELEASED` 이벤트를 전달한다.
- 발행 시점은 트랜잭션 커밋 이후(`TransactionSynchronizationManager.registerSynchronization`의 `afterCommit`)로 고정하여, 롤백된 변경이나 미커밋 상태가 클라이언트에 노출되지 않게 한다.
- `005` 경보 해제 기능과 `002` 수색 서비스가 호출할 단일 내부 인터페이스 `AlertRealtimePublisher`를 제공한다. `ALERT_RELEASED` 페이로드는 `{ "type": "ALERT_RELEASED", "alertId": 123, "releasedAt": "..." }`로 확정한다.
- 단말(`useRealtime.js`)은 연결 끊김 시 지수 백오프(`1s -> 2s -> 4s -> 8s -> 최대 30s`, jitter 포함)로 재연결하고, 재연결 성공 시 즉시 REST 재조회로 상태를 맞춘다. 연속 실패하거나 WebSocket 지원 불가 환경에서는 `15초` 주기 REST 폴링으로 자동 폴백한다.

### Rationale
- 단일 Spring Boot 서버 + 소수 이벤트(`4종`) 구조에서 STOMP 브로커 프로토콜은 프레임 오버헤드와 설정 복잡도만 늘린다.
- URL 쿼리 스트링(`?token=...`)에 JWT를 넣으면 리버스 프록시/nginx 액세스 로그에 토큰이 평문으로 남는 보안 위험이 있다(헌법 III 인증키 비기록). 첫 프레임 `AUTH` 핸드셰이크는 로그 유출을 원천 차단한다.
- 커밋 후 발행(`afterCommit`)은 클라이언트가 이벤트를 받고 즉시 REST를 다시 조회할 때 최신 커밋 데이터를 보장한다.
- WebSocket + REST 재동기화 + `15초` 폴링 폴백 조합은 지하철, 모바일 백그라운드 전환, 사내/공공 프록시 차단 환경에서도 최신 상태와 해제 반영(SC-003, SC-004)을 안정적으로 유지한다.

### Alternatives considered
- **STOMP over SockJS**: Spring Boot `4.2.1`에서 추가 브로커/메시지 매핑 계층과 클라이언트 라이브러리 의존성이 필요해 단순 JSON WebSocket보다 무겁다.
- **SSE (`EventSource`)**: 단방향이라 관리자 첫 프레임 `AUTH` 전송이 어렵고 브라우저 표준 `EventSource`가 커스텀 `Authorization` 헤더를 지원하지 않는다.
- **Query parameter JWT**: 액세스 로그에 JWT가 노출될 위험이 있어 제외했다.

## 3. 목격 제보 저장 및 사진 실패 폴백 (F18)

### Decision
- `reports` 테이블을 `report` 도메인(`db/migration/report/`)에 생성하고 `memo VARCHAR(1000) NOT NULL`, 1회 목격 좌표(`lat`, `lng`), `seen_at`, `status`(`UNHANDLED`, `FORWARDED`, `HIDDEN`)를 저장한다.
- 사진은 선택 사항이며 허용 형식은 `jpg`, `png`, `webp`, 최대 크기는 `5MB`(기존 `application.yml` `spring.servlet.multipart.max-file-size: 5MB` 재사용)다. 저장 경로는 `${ondongne.upload-dir}/reports/{alertId}/{uuid}.{ext}`로 두며, 기존 `LocalPhotoStorage`의 경로 탈출 방지 규칙(`normalize` + `startsWith`)을 동일하게 따른다.
- `POST /api/alerts/{alertId}/reports`는 단일 경로에서 **`application/json`**과 **`multipart/form-data`** 두 콘텐츠 타입을 모두 받는다.
- 사진 업로드(형식 오류, `413` 용량 초과, 네트워크 실패, 사진 처리 오류)가 실패해도 프론트엔드 `ReportView.vue`는 메모, 목격 좌표, 시각을 그대로 유지한 채 **`"메모와 위치만 먼저 보내기"`** 1탭 버튼으로 JSON 전용 요청을 보낼 수 있게 한다.
- 제보 등록이 성공하면 즉시 `Safety112Sheet` (112 안전 안내)로 이어진다.
- `status`는 Q3=A 결정에 따라 `UNHANDLED <-> FORWARDED <-> HIDDEN` 간 양방향 되돌리기를 허용하며, `UNHANDLED`일 때만 미처리 제보 수 지표(`unhandledReports`)에 포함한다.

### Rationale
- 기존 `application.yml`에 이미 `5MB` 멀티파트 설정과 `ondongne.upload-dir`가 준비되어 있어 추가 인프라가 필요 없다.
- JSON + multipart 단일 엔드포인트 지원은 사진 없는 요청과 사진 실패 폴백 요청을 모두 단순하고 일관되게 처리한다.
- 별도 `photo_path` 열람 엔드포인트(`GET /api/admin/reports/{reportId}/photo`)로 제공해 정적 디렉터리 직접 노출을 막고 매 요청마다 관리자 권한(`ROLE_ADMIN`)을 강제한다(헌법 II, I).

### Alternatives considered
- **사진 먼저 업로드 후 `photoId` 참조**: 2단계 왕복이 생기고 고아 파일 정리 부담이 커져 단일 multipart 요청과 실패 시 JSON 폴백 방식을 택했다.
- **숨김 처리 후 영구 차단**: 현장 관리자가 실수로 숨김 처리한 유효 제보를 복구할 수 없어 Q3=A로 되돌리기를 허용했다.

## 4. 경보 해제 파기 경계 및 경합 방지 (C4, 헌법 III, V)

### Decision
- `005` 경보 해제 기능이 호출할 두 개의 파기 서비스를 제공한다.
  - `SearchDensityPurgeService.purgeByAlertId(long alertId)`: `density_cell_visits`, `density_cells`, `synthetic_track_points`, `synthetic_sessions` 전량 삭제.
  - `ReportPurgeService.purgeByAlertId(long alertId)`: `reports` 행 조회 후 물리 사진 파일 및 `${ondongne.upload-dir}/reports/{alertId}` 디렉터리 삭제, DB 행 전량 삭제.
- 두 서비스 모두 `Propagation.REQUIRES_NEW`로 실행하며, 멱등(여러 번 호출해도 오류 없이 `0건` 삭제 반환)하다.
- 영구 자가 파기(lazy purge)는 `AlertQueryService.isReleased(alertId)`가 `true`(공식 해제 확정)일 때만 실행한다. `!isActive(alertId)`인 것만으로는 신규 쓰기/조회를 차단할 뿐 영구 삭제하지 않는다(헌법 V: `SYNC_FAILED`, 미검출, 만료와 공식 해제 구분).
- 동시성 경합 방지를 위해 `density_refresh` / `report_create` / `synthetic_insert`는 트랜잭션 시작 전과 쓰기 직전(`isActive`) 경보 상태를 재확인하고, `purgeByAlertId`는 PostgreSQL 트랜잭션 권고 잠금(`pg_advisory_xact_lock`) 또는 `alert_id` 기준 직렬화 순서로 잠금을 획득해 파기 후 잔여 데이터가 남거나 부활하지 않게 한다.

### Rationale
- `002`의 `SearchPurgeService`와 동일한 `REQUIRES_NEW` + 멱등 + `isReleased` 가드 패턴을 유지하면 `005`가 다중 도메인 파기 오케스트레이션을 단순하게 조합할 수 있다.
- DB 행 삭제와 물리 사진 파일 삭제를 분리해 실패 시에도 로그에 경로 원문이나 실명 없이 건수/실패 여부만 남기고 재호출 시 멱등 복구되게 한다.
- `alerts` 테이블에 cross-domain FK를 두지 않고 `AlertQueryService`로만 상태를 확인하는 기존 `001`/`002` 도메인 경계를 지킨다.

### Alternatives considered
- **DB `ON DELETE CASCADE` 의존**: 도메인 간 FK 결합이 생기고 물리 사진 파일은 지워지지 않으므로 제외했다.
- **`!isActive` 시 즉시 파기**: 공공 API 일시 장애나 단순 미검출로 시민 제보와 밀집도를 영구 삭제하는 헌법 V 위반이 발생하므로 배제했다.

## 5. 시연용 합성 참여자 경로 및 3단계 성능 측정 (C8)

### Decision
- `POST /api/admin/alerts/{alertId}/synthetic-tracks`와 `DELETE /api/admin/alerts/{alertId}/synthetic-tracks`를 제공한다.
- `SecurityConfig`의 `/api/admin/**` `ROLE_ADMIN` 규칙을 적용하고, 서비스 내부에서 `AlertQueryService.findActiveSource(alertId)`가 `AlertSource.TEST`인지 검증한다. 실제 경보(`SAFE182`, `SAFETYDATA` 등)이거나 비활성이면 즉시 거부(`409` 또는 `400`/`404`)한다.
- 합성 데이터는 `synthetic_sessions`와 `synthetic_track_points`에 별도 저장하고 `density_cell_visits`의 `source_type = 'SYNTHETIC'`, `session_key = 'SYN:{id}'`, `participant_key = 'SYNTH:{n}'`로 기록하여 실제 참여자(`REAL`)와 완벽히 분리한다.
- 삭제 시 `source_type = 'SYNTHETIC'` 행과 `synthetic_*` 테이블 행만 삭제하고, 영향 받은 `cell_hash`만 `density_cell_visits` 기준으로 재집계하여 `REAL` 참여자 기록은 보존한다.
- 성능 측정은 `TEST` 경보에서 **`10`, `50`, `200`명** 3단계 합성 참여자 규모로 밀집도 갱신 소요 시간(`elapsedMs`)을 측정하며, 응답과 기록에는 실제 좌표나 식별자 없이 `participantCount`, `pointsInserted`, `cellsUpdated`, `elapsedMs`만 남긴다.

### Rationale
- 두 사람만으로는 `5명 이상(빨강, level=3)` 구간과 다수 동시 참여자 부하를 검증할 수 없다.
- 실제 `track_points`에 합성 데이터를 섞으면 삭제 시 실데이터가 손상되거나 통계가 오염될 위험이 있으므로 별도 테이블과 `source_type`으로 물리/논리 분리한다.

### Alternatives considered
- **기존 `search_sessions`/`track_points`에 `is_synthetic` 플래그 추가**: `002` 스키마와 마이 화면 누적 통계, `activeSearchers` KPI 집계를 오염시킬 위험이 커서 별도 테이블로 분리했다.

## 6. 기존 코드베이스 통합 지점 및 헌법 확인 결과

- **백엔드 확인**:
  - `AlertQueryService.java`에 이미 `isActive(long)`, `isReleased(long)`, `findActiveSource(long)`가 구현되어 있다.
  - `SecurityConfig.java`에 이미 `GET /api/alerts/*/density`가 `permitAll()`에 등록되어 있다.
  - `application.yml`에 이미 `spring.servlet.multipart.max-file-size: 5MB`, `max-request-size: 6MB`, `ondongne.upload-dir`가 설정되어 있다.
  - `SearchSessionService.java`의 `doAppendTracks`, `doFinishSession`이 `DensityRefreshService.reconcileSession` 및 `AlertRealtimePublisher`를 호출할 진입점이다.
  - `ErrorCode.java`에 `UNSUPPORTED_MEDIA_TYPE` 계열, `SYNTHETIC_NOT_ALLOWED_FOR_REAL_ALERT`, `REPORT_NOT_FOUND` 등 필요한 고정 오류 코드를 추가한다.
- **프론트엔드 확인**:
  - `KakaoMap.vue`에 `<slot name="layers" />`가 이미 열려 있다.
  - `StatusView.vue`와 `SearchingView.vue`에 `<div data-slot="density-layer"></div>`가 이미 존재한다.
  - `SearchingView.vue`에 `<div data-slot="report-112-actions" class="mt">`, `AlertDetailView.vue`에 `<div class="actions" data-slot="search-report-112">`가 이미 존재한다.
  - `AlertDetailView.vue`에는 현재 미니 지도가 없으므로 `KakaoMap` 미니 지도 영역(`data-slot="density-layer"`)을 추가해 `DensityLayer.vue`를 조립한다.
  - `lint-design.mjs`는 `.vue` 파일 내 리터럴 색상과 미정의 `var(--*)` 사용을 차단하므로, 4단계 밀집도 색상은 `src/styles/tokens.css`와 `src/styles/canvasTokens.js`에 추가한다.
- **공공 API 연동 경계**:
  - [public-api-verification.md](../../01_plan/public-api-verification.md)의 실측 결과대로, 행정구역 대표 좌표 폴백 경보에서도 밀집도를 대표 좌표 주변으로 자르지 않고 모든 유효 이동 구간을 집계하며, 제보 위치는 시민의 1회 위치(또는 수동 지정 핀)를 저장한다. `[자료 출처: 경찰청]` 표기도 112 안전 안내 시트와 상세 화면에서 유지한다.
- **헌법 III 문구 정합성**:
  - 종료(`COMPLETED`) 및 합성(`SYNTHETIC`) 세션은 즉시 반영하고, 진행 중(`ACTIVE`) 세션은 `5분` 이탈 지연, 최근 `3개` 고유 셀 제외, 무변경 발행 생략, `30초` 성숙 스윕 보호 장치를 적용해 공개 응답 비식별 및 단독 위치 추적 방지 원칙을 지킨다.
  - 잠금 문서 `.specify/memory/constitution.md`는 이 브랜치(`docs/004-density-report`)에서 수정하지 않으며, 헌법 `v1.2.0` 개정은 별도 MR(`docs/constitution-1.2.0`)에서 진행한다.
