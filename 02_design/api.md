# ON동네 API 명세

## 공통

- 경로는 `/api`로 시작한다. JSON 필드는 camelCase, 이름은 ERD 컬럼을 따른다.
- 배포 환경은 화면과 같은 출처라 CORS가 필요 없다. 개발 환경의 허용 출처는 `ONDONGNE_CORS_ORIGINS`로 정한다.
- 시각은 ISO 8601 (+09:00).
- 로그인(`/api/auth/**`)과 공개 경보 조회(`GET /api/alerts`, `GET /api/alerts/{alertId}`, `GET /api/alerts/{alertId}/photo`, `GET /api/alerts/{alertId}/density`, `GET /api/alerts/{alertId}/roads`, `GET /api/alerts/footprints`)를 빼고 `Authorization: Bearer {accessToken}`을 붙인다. `/api/admin/**`는 ADMIN만. WebSocket(`/ws/**`)은 헤더 대신 아래 요점의 방식을 따른다.
- 성공하면 데이터를 감싸지 않고 그대로 준다. 만들면 201, 본문이 없으면 204. 경보 조회 응답(목록·상세·사진)에는 `Cache-Control: no-store`를 붙인다.
- 실패: `{ "status": 400, "code": "INVALID_INPUT", "message": "...", "fieldErrors": [{ "field": "missingAt", "reason": "REQUIRED" }] }`
  - `fieldErrors`는 400 INVALID_INPUT일 때만. `reason`은 REQUIRED · INVALID_FORMAT · OUT_OF_RANGE · TOO_LARGE · UNSUPPORTED_TYPE
  - 400 INVALID_INPUT · 401 UNAUTHORIZED · 403 FORBIDDEN · 404 ALERT_NOT_FOUND(없는 경보와 해제된 경보를 구별하지 않는다) · 404 NOT_FOUND(없는 API 경로) · 405 METHOD_NOT_ALLOWED · 409 SEED_ALREADY_ACTIVE · 413 PAYLOAD_TOO_LARGE · 500 INTERNAL_ERROR
  - 로그인: 401 KAKAO_AUTH_FAILED · 403 DEMO_LOGIN_DISABLED
  - 수색: 404 SESSION_NOT_FOUND · 409 ALREADY_SEARCHING · SESSION_ENDED · ALERT_RELEASED · ALERT_NOT_JOINABLE(숨긴 경보에 새 수색 참여)
  - 제보·밀집도: 400 UNSUPPORTED_PHOTO_FORMAT · 404 REPORT_NOT_FOUND · 409 SYNTHETIC_NOT_ALLOWED_FOR_REAL_ALERT
  - 관제·해제: 400 INVALID_LINK · 409 SOURCE_ALREADY_VERIFIED · EXTRACTION_PENDING · ALREADY_LINKED · RELEASE_ALREADY_COMPLETED
- 공통 규칙의 원본은 [001 공통 계약](../specs/001-alert-appearance/contracts/common.md)이다.

## 엔드포인트

| 도메인   | 메서드 | 경로                                                  | 화면                        | 요구사항       |
| -------- | ------ | ----------------------------------------------------- | --------------------------- | -------------- |
| Auth     | GET    | `/api/auth/config`                                    | 공통                        | MEM-01         |
| Auth     | POST   | `/api/auth/kakao`                                     | 공통                        | MEM-01         |
| Auth     | POST   | `/api/auth/demo`                                      | 공통                        | MEM-01         |
| User     | GET    | `/api/users/me`                                       | 공통                        | MEM-01         |
| User     | GET    | `/api/users/me/searches`                              | 마이                        | MEM-04         |
| Alert    | GET    | `/api/alerts?lat&lng&radiusKm`                        | 홈                          | MIS-02         |
| Alert    | GET    | `/api/alerts/{alertId}`                               | 상세, 관리자                | MIS-01         |
| Alert    | GET    | `/api/alerts/{alertId}/photo`                         | 홈, 상세                    | MIS-01, MIS-02 |
| Search   | POST   | `/api/alerts/{alertId}/searches`                      | 상세, 현황                  | SRC-08, MEM-03 |
| Search   | GET    | `/api/searches/active`                                | 공통                        | SRC-08         |
| Search   | GET    | `/api/searches/{sessionId}`                           | 수색 중                     | SRC-08         |
| Search   | POST   | `/api/searches/{sessionId}/tracks`                    | 수색 중                     | PRV-02, SRC-05 |
| Search   | PATCH  | `/api/searches/{sessionId}/finish`                    | 수색 중                     | SRC-04         |
| Density  | GET    | `/api/alerts/{alertId}/density`                       | 상세, 현황, 수색 중, 관리자 | SRC-07         |
| Density  | GET    | `/api/alerts/{alertId}/roads`                         | 상세, 현황, 수색 중, 관리자 | SRC-07         |
| Density  | GET    | `/api/alerts/footprints`                              | 현황                        | SRC-07         |
| Realtime | WS     | `/ws/alerts/{alertId}`                                | 상세, 현황, 수색 중         | SRC-07, ALT-04 |
| Realtime | WS     | `/ws/admin`                                           | 관리자                      | ADM-01, ADM-02 |
| Report   | POST   | `/api/alerts/{alertId}/reports` (JSON 또는 multipart) | 제보                        | RPT-01         |
| Admin    | POST   | `/api/admin/alerts/mock` (multipart)                  | 관리자                      | ALT-03         |
| Admin    | POST   | `/api/admin/alerts/mock/seed`                         | 관리자                      | ALT-03         |
| Admin    | POST   | `/api/admin/alerts/{alertId}/release`                 | 관리자                      | ALT-04, PRV-01 |
| Admin    | GET    | `/api/admin/releases?page&size&purgeStatus`           | 관리자                      | PRV-01         |
| Admin    | POST   | `/api/admin/releases/{releaseId}/retry`               | 관리자                      | PRV-01         |
| Admin    | GET    | `/api/admin/dashboard`                                | 관리자                      | ADM-01, ADM-03 |
| Admin    | GET    | `/api/admin/metrics?alertId`                          | 관리자                      | ADM-01         |
| Admin    | GET    | `/api/admin/alerts?visibility`                        | 관리자                      | ADM-01         |
| Admin    | POST   | `/api/admin/sync/sources/{source}/verify`             | 관리자                      | ALT-01, ADM-03 |
| Admin    | POST   | `/api/admin/incidents`                                | 관리자                      | ADM-03         |
| Admin    | DELETE | `/api/admin/incidents/{incidentId}`                   | 관리자                      | ADM-03         |
| Admin    | GET    | `/api/admin/alerts/{alertId}/reports`                 | 관리자                      | ADM-02         |
| Admin    | GET    | `/api/admin/reports/{reportId}/photo`                 | 관리자                      | ADM-02         |
| Admin    | PATCH  | `/api/admin/reports/{reportId}/status`                | 관리자                      | ADM-02         |
| Admin    | POST   | `/api/admin/alerts/{alertId}/synthetic-tracks`        | 관리자                      | SRC-07         |
| Admin    | DELETE | `/api/admin/alerts/{alertId}/synthetic-tracks`        | 관리자                      | SRC-07         |

> 002 확정 (B) - Auth, User, Search 세부 계약은 [002 contracts](../specs/002-search-tracking/contracts/) 참고

> 003~005 확정 - 관제·수집은 [003 contracts](../specs/003-public-alert-sync/contracts/), 밀집도·실시간·제보는 [004 contracts](../specs/004-density-report/contracts/), 해제는 [005 admin-release.md](../specs/005-release-purge/contracts/admin-release.md) 참고. 001 계약에 남은 `PATCH /api/admin/alerts/{alertId}/resolve`는 005의 `POST .../release`로 바뀌었다

> 008 반영 - 주변 길 조회와 `roads`, `myRoad`의 자세한 모양은 [008 roads-api.md](../specs/008-road-footprints/contracts/roads-api.md) 참고

### 우리 동네 알림 (007)

앞의 네 개는 로그인하지 않아도 쓴다. 자세한 계약은 [007 push-api.md](../specs/007-neighborhood-alerts/contracts/push-api.md)를 따른다.

| 도메인 | 메서드 | 경로                               | 화면           | 요구사항       |
| ------ | ------ | ---------------------------------- | -------------- | -------------- |
| Push   | GET    | `/api/push/config`                 | 홈, 마이       | NTF-01         |
| Push   | PUT    | `/api/push/subscription`           | 홈, 마이       | MEM-02, NTF-01 |
| Push   | POST   | `/api/push/subscription/status`    | 앱을 열 때     | NTF-01         |
| Push   | POST   | `/api/push/subscription/off`       | 마이           | MEM-02         |
| Push   | PUT    | `/api/admin/push/demo-device`      | 관리자         | NTF-01         |
| Push   | GET    | `/api/admin/push/alerts/{alertId}` | 관리자         | NTF-01         |

## 요청·응답 요점

경보 조회와 관리자 경보의 자세한 계약은 [001 contracts](../specs/001-alert-appearance/contracts/)를 따른다.

| API                                | 요점                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /auth/config`                 | 로그인 설정 조회(비로그인 허용) → `{ kakaoEnabled, kakaoClientId, demoLoginEnabled }` |
| `POST /auth/kakao`                 | 본문 `{ code, redirectUri }` → `{ accessToken, expiresIn, user: { userId, nickname, role } }`. 실패 시 `401 KAKAO_AUTH_FAILED` |
| `POST /auth/demo`                  | `ondongne.auth.demo-enabled=true`일 때만 동작(`false`면 `403 DEMO_LOGIN_DISABLED`). 본문 `{ role: "USER" \| "ADMIN", slot: 1 \| 2 }` → `POST /auth/kakao`와 동일 응답 |
| `GET /users/me`                    | 내 로그인 정보 복원 → `{ userId, nickname, role }` |
| `GET /users/me/searches`           | `Cache-Control: no-store`. `{ totalCompletedCount, totalDistanceM, items: [{ sessionId, displayStatus, alertId, startedAt, endedAt, durationSeconds, distanceM }] }`. `displayStatus`는 `ACTIVE`, `COMPLETED`, `PURGED`이며 `PURGED`면 `alertId`는 항상 `null` |
| `GET /alerts`                      | 진행 중이고 시민에게 공개된 경보만(검증 전·숨긴 경보 제외). 위치가 있으면 `radiusKm`(1·2·3·5, 없으면 2) 안의 경보를 `distanceKm` 오름차순, 없으면 전체를 `issuedAt` 내림차순으로 주고 `distanceKm`는 `null`. 항목은 `alertId, source(TEST·DISASTER_SMS·SAFE182), sources, coordPrecision(EXACT·REGION·NONE), isTest, status, regionName, lastSeenAddr, lastSeenLat, lastSeenLng, issuedAt, distanceKm, missingPerson { nameMasked, gender, age, photoUrl }, appearanceTags, extractStatus`. `missingPerson.photoUrl`은 사진이 없으면 `null`, `appearanceTags`는 미상이 아닌 상의·하의·신발·특징 최대 4개(추출 중·실패면 `[]`). `lat`·`lng` 중 하나만 있거나 `radiusKm`가 1·2·3·5가 아니면 400 INVALID_INPUT. 좌표를 모르는 경보(`NONE`)는 좌표·주소·거리가 `null`이고 반경 조회에서 빠진다. 같은 사건으로 연결된 경보는 안전Dream 경보 한 건으로 준다 |
| `GET /alerts/{id}`                 | 진행 중일 때만 200(숨긴 경보 포함, 검증 전 경보는 404). `sourceLabel`(`TEST · 모의 발령`, `긴급재난문자`, `안전Dream`), `sources`, `coordPrecision`, `joinable`(`false`면 새 수색 참여 불가), `rawMessage`, `missingPerson`(MISSING_PERSONS, `missingAt` 포함, 모르면 `null`), `appearance { extractStatus, heightCm, bodyType { text, level }, top·bottom·shoes { text, colorKey }, features }`. `null`은 미상이고, 추출 중·실패면 `appearance`의 나머지 필드가 `null`. 없는 경보와 해제된 경보는 같은 본문의 `404 ALERT_NOT_FOUND`                                                                                                                                                                                                                                                                  |
| `GET /alerts/{id}/photo`           | 진행 중 경보의 사진 본문(원본 형식). 사진이 없거나 경보가 해제·부재면 `404 ALERT_NOT_FOUND`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `POST /alerts/{id}/searches`       | 본문 없음. 없음·해제·검증 전 경보면 `404 ALERT_NOT_FOUND`, 숨긴 경보면 `409 ALERT_NOT_JOINABLE`, 다른 경보 수색 중이면 `409 ALREADY_SEARCHING`, 같은 경보 `ACTIVE` 복구면 `200`(`resumed: true`), 신규 시작이면 `201`(`resumed: false`). 응답은 `GET /searches/active`와 같은 모양이고 `myRoad`를 포함한다 |
| `GET /searches/active`             | 내 진행 중 수색 세션 복구. 없으면 `204 No Content`, 있으면 `200`(유효 구간 `segments`, `lastClientSeq`, `myRoad` 포함). `myRoad`는 본인에게만 주는 길에 맞춘 내 길 `{ roadVersion, lines: [{ id, path }], loose }`이고, 맞출 수 없으면 `null`이라 화면은 `segments`를 그린다 |
| `GET /searches/{id}`               | 본인 `ACTIVE` 세션 상세 복구(`myRoad` 포함). 타인 `403 FORBIDDEN`, 해제/파기 `409 ALERT_RELEASED`, 종료 `409 SESSION_ENDED` |
| `POST /searches/{id}/tracks`       | `{ points: [{ clientSeq, lat, lng, accuracyM, recordedAt }] }` (1~100개) → `200` `{ sessionId, status, distanceM, validPointCount, lastClientSeq, batch, segments, myRoad }`. `Cache-Control: no-store` |
| `PATCH /searches/{id}/finish`      | `{ points: [] }` (선택, 최대 100개) → `200` `{ sessionId, alertId, status: "COMPLETED", startedAt, endedAt, durationSeconds, distanceM, validPointCount }`. 원좌표 미포함, 기존 `clientSeq` 재시도 멱등 |
| `GET /alerts/{id}/density` | 비로그인 허용 → `{ alertId, updatedAt, cells: [{ cellHash, participantCount, level }], roads }`. `roads`는 골목길 발길 `{ roadVersion, lines: [{ id, participantCount, level, path }], offRoadCells: [{ cellHash, participantCount, level }] }`이고, 길 자료를 쓸 수 없으면 `null`이라 화면은 `cells`를 그린다. `cellHash`는 Geohash 8자리, `level`은 1(1~2명)·2(3~4명)·3(5명 이상), 0명 칸은 뺀다. 개인 식별 정보와 원좌표는 주지 않는다. 없음·해제·검증 전 경보면 `404 ALERT_NOT_FOUND` |
| `GET /alerts/{id}/roads` | 비로그인 허용, `Cache-Control: no-store`. 마지막 목격 지점 500m 안의 길 → `{ alertId, status, roadVersion, pieces: [{ id, kind(ALLEY·OTHER), path }], attribution { text, url } }`. `status`는 `READY`, `NO_EXACT_LOCATION`(정확한 목격 지점이 없음), `NO_ROAD_DATA`(그 자리의 길 자료가 없음)이며 `READY`가 아니면 `pieces`는 `[]`. 간 길인지는 담지 않고 화면이 `/density`의 `roads`와 합친다. 없음·해제·검증 전 경보면 `404 ALERT_NOT_FOUND` |
| `GET /alerts/footprints` | 비로그인 허용, `Cache-Control: no-store`. 공개된 발길이 있고 시민이 볼 수 있는 경보 번호 → `{ alertIds }`. 없으면 `[]`. 인원수·좌표·시각은 주지 않는다 |
| `POST /alerts/{id}/reports` | 로그인 필요. JSON 또는 multipart로 `memo`(필수, 1~1000자), `lat`·`lng`(필수), `seenAt`(선택, 없으면 서버 시각), `photo`(multipart만, 선택, JPEG·PNG·WebP 5MB 이하) → 201 `{ reportId, alertId, createdAt }`. 없음·해제·검증 전 경보면 `409 ALERT_RELEASED`, 사진 형식은 `400 UNSUPPORTED_PHOTO_FORMAT`, 크기 초과는 `413 PAYLOAD_TOO_LARGE` |
| `PUT /push/subscription` | 비로그인 허용. `{ endpoint, keys, regionCode, regionName, radiusKm }`. 좌표는 받지 않는다. 회원과 잇지 않는다 |
| WS `/ws/alerts/{id}` | JSON 텍스트 프레임(STOMP 아님), 비로그인 허용. `DENSITY_UPDATED { alertId, updatedAt, cells, roads }`, `ALERT_RELEASED { alertId, releasedAt }`. 이미 해제된 경보면 `ALERT_RELEASED`를 보내고 1000으로, 없거나 검증 전이면 4404로 닫는다 |
| WS `/ws/admin` | 연결 뒤 5초 안에 첫 프레임 `{ type: "AUTH", token }` → `AUTH_OK`. 실패·시간 초과 4401, 관리자 아님 4403. `REPORT_UPDATED`, `KPI_UPDATED`, `DENSITY_UPDATED`, `ALERT_RELEASED`를 받는다(제보 원문·좌표·사진은 싣지 않음). 두 채널 모두 `PING`에 `PONG`으로 답한다 |
| `POST /admin/alerts/mock`          | multipart: `data`(JSON `{ lastSeenLat, lastSeenLng, lastSeenAddr, rawMessage, missingAt, missingPerson { nameMasked, gender, age } }`), `photo`(선택, JPEG·PNG·WebP 5MB 이하) → 201 `{ alertId, status, isTest, extractStatus: "PENDING" }`. 착의 추출은 뒤에서 진행하고, 발령 화면은 상세를 2초 간격으로 최대 15번 불러 결과를 본다. `sendPush`, `targetType`은 받지 않는다. 알림은 발령한 뒤에 서버가 따로 시연 휴대폰에만 보낸다(007). 필수 누락·형식 오류는 400 INVALID_INPUT + `fieldErrors`, 사진 형식은 `reason: UNSUPPORTED_TYPE`, 사진 크기 초과는 413 PAYLOAD_TOO_LARGE, 비로그인·관리자 아님은 401·403                                                    |
| `POST /admin/alerts/mock/seed`     | 본문 없음. 진행 중인 시드 경보가 없으면 새 번호로 201 `{ alertId, status, isTest, extractStatus: "SUCCESS" }`, 있으면 409 SEED_ALREADY_ACTIVE                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `POST /admin/alerts/{id}/release` | 실제 경보와 TEST 모두. 본문 `{ reason: "FOUND" \| "SOURCE_CONFIRMED" \| "ERROR_OR_TEST" }`. 조회·쓰기를 막고 파기한 뒤 `ALERT_RELEASED`를 보낸다. 같은 사건으로 묶인 경보도 함께 해제 → 200 `{ alreadyReleased, releaseGroupId, releasedAt, releases: [{ releaseId, alertId, source, isTest, reason, purgeStatus, steps, completedAt }] }`. 이미 해제됐으면 `alreadyReleased: true`로 현재 상태를 준다 |
| `GET /admin/releases` | 해제 이력, 최근 순. `page`(0부터), `size`(기본 20, 최대 100), `purgeStatus`(`IN_PROGRESS`·`VERIFYING`·`RETRY_NEEDED`·`COMPLETED`) → `{ items, page, size, total }`. 개인정보는 없다 |
| `POST /admin/releases/{id}/retry` | 본문 없음. 파기를 바로 다시 시도 → 200 `releases` 원소 하나. 이미 끝났으면 `409 RELEASE_ALREADY_COMPLETED` |
| `GET /admin/dashboard` | `{ activeAlerts: { public, pendingReview, hidden, test }, sources: [{ source, verified, unverifiedReason, verifiedAt, lastCallAt, lastResult, lastSuccessAt, consecutiveFailures, health }], updatedAt }` |
| `GET /admin/metrics` | `alertId`를 빼면 진행 중 경보 전체 → `{ alertId, activeSearchers, unhandledReports, updatedAt }` |
| `GET /admin/alerts` | 진행 중 경보 전부(검증 전·숨김 포함). `visibility`로 거른다. 검증 전 경보는 변환 확인용으로 `rawMessage`와 `appearance`를 함께 준다 |
| `POST /admin/sync/sources/{source}/verify` | `{ alertId, result: "CORRECT" \| "WRONG" }`. `CORRECT`면 출처를 검증됨으로 바꾸고 검증 대기 경보를 공개한다(기한이 지난 경보는 숨김). `409 SOURCE_ALREADY_VERIFIED`, 추출 중이면 `409 EXTRACTION_PENDING` |
| `POST /admin/incidents` | `{ alertIds: [a, b] }`, 출처가 다른 진행 중 수집 경보 두 건 → 201 `incidentId`. `400 INVALID_LINK`, `409 ALREADY_LINKED`. `DELETE /admin/incidents/{incidentId}`는 연결만 풀고 204 |
| `GET /admin/alerts/{id}/reports` | 최신순 → `{ alertId, unhandledCount, reports: [{ reportId, alertId, lat, lng, seenAt, memo, hasPhoto, photoUrl, status, handledBy, handledAt, createdAt }] }`. 사진은 `GET /admin/reports/{reportId}/photo`로만 준다 |
| `PATCH /admin/reports/{id}/status` | `{ status: "UNHANDLED" \| "FORWARDED" \| "HIDDEN" }`, 서로 되돌릴 수 있다 → `{ reportId, alertId, status, handledBy, handledAt, unhandledReports }` |
| `POST /admin/alerts/{id}/synthetic-tracks` | TEST 경보만(아니면 `409 SYNTHETIC_NOT_ALLOWED_FOR_REAL_ALERT`). `{ participantCount(1~500), pointsPerParticipant, centerLat, centerLng, radiusM, seed }` → 201. `participantCount`만 필수. `pointsPerParticipant`는 2~200(기본 60), 중심을 빼면 경보의 마지막 목격 지점을 쓰고, 길 자료가 있으면 골목을 따라 만든다. `DELETE`는 합성 경로만 지우고 200 |

> 002 확정 (B) - track 묶음 전송, finish 원자적 종료, 마이 조회는 [002 searches.md](../specs/002-search-tracking/contracts/searches.md) 참고
