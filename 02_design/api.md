# ON동네 API 명세

## 공통

- 경로는 `/api`로 시작한다. JSON 필드는 camelCase, 이름은 ERD 컬럼을 따른다.
- 배포 환경은 화면과 같은 출처라 CORS가 필요 없다. 개발 환경의 허용 출처는 `ONDONGNE_CORS_ORIGINS`로 정한다.
- 시각은 ISO 8601 (+09:00).
- 로그인·토큰 재발급과 공개 경보 조회(`GET /api/alerts`, `GET /api/alerts/{alertId}`, `GET /api/alerts/{alertId}/photo`)를 빼고 `Authorization: Bearer {accessToken}`을 붙인다. `/api/admin/**`는 ADMIN만.
- 성공하면 데이터를 감싸지 않고 그대로 준다. 만들면 201, 본문이 없으면 204. 경보 조회 응답(목록·상세·사진)에는 `Cache-Control: no-store`를 붙인다.
- 실패: `{ "status": 400, "code": "INVALID_INPUT", "message": "...", "fieldErrors": [{ "field": "missingAt", "reason": "REQUIRED" }] }`
  - `fieldErrors`는 400 INVALID_INPUT일 때만. `reason`은 REQUIRED · INVALID_FORMAT · OUT_OF_RANGE · TOO_LARGE · UNSUPPORTED_TYPE
  - 400 INVALID_INPUT · 401 UNAUTHORIZED · 403 FORBIDDEN · 404 ALERT_NOT_FOUND(없는 경보와 해제된 경보를 구별하지 않는다) · 404 NOT_FOUND(없는 API 경로) · 405 METHOD_NOT_ALLOWED · 409 SEED_ALREADY_ACTIVE · 413 PAYLOAD_TOO_LARGE · 500 INTERNAL_ERROR
  - 409 ALREADY_SEARCHING · SESSION_ENDED · ALERT_RELEASED
- 공통 규칙의 원본은 [001 공통 계약](../specs/001-alert-appearance/contracts/common.md)이다.

> 002 명세 후 확정 (B) — 인증 방식(C2 임시 가정), 409 수색 코드

## 엔드포인트

| 도메인 | 메서드 | 경로                                        | 화면         | 요구사항       |
| ------ | ------ | ------------------------------------------- | ------------ | -------------- |
| Auth   | GET    | `/api/auth/config`                          | 공통         | MEM-01         |
| Auth   | POST   | `/api/auth/kakao`                           | 공통         | MEM-01         |
| Auth   | POST   | `/api/auth/demo`                            | 공통         | MEM-01         |
| User   | GET    | `/api/users/me`                             | 공통         | MEM-01         |
| User   | GET    | `/api/users/me/searches`                    | 마이         | MEM-04         |
| Alert  | GET    | `/api/alerts?lat&lng&radiusKm`              | 홈           | MIS-02         |
| Alert  | GET    | `/api/alerts/{alertId}`                     | 상세, 관리자 | MIS-01         |
| Alert  | GET    | `/api/alerts/{alertId}/photo`               | 홈, 상세     | MIS-01, MIS-02 |
| Search | POST   | `/api/alerts/{alertId}/searches`            | 상세, 현황   | SRC-01         |
| Search | GET    | `/api/searches/active`                      | 공통         | SRC-01         |
| Search | GET    | `/api/searches/{sessionId}`                 | 수색 중      | SRC-01         |
| Search | POST   | `/api/searches/{sessionId}/tracks`          | 수색 중      | PRV-02, SRC-05 |
| Search | PATCH  | `/api/searches/{sessionId}/finish`          | 수색 중      | SRC-04         |
| Search | WS     | `/ws` 구독 `/topic/alerts/{alertId}`        | 수색 중      | ALT-04         |
| Report | POST   | `/api/alerts/{alertId}/reports` (multipart) | 제보         | RPT-01         |
| Admin  | POST   | `/api/admin/alerts/mock` (multipart)        | 관리자       | ALT-03         |
| Admin  | POST   | `/api/admin/alerts/mock/seed`               | 관리자       | ALT-03         |
| Admin  | PATCH  | `/api/admin/alerts/{alertId}/release`       | 관리자       | ALT-04         |
| Admin  | GET    | `/api/admin/summary`                        | 관리자       | ADM-01         |
| Admin  | GET    | `/api/admin/reports?status&alertId`         | 관리자       | ADM-02         |
| Admin  | PATCH  | `/api/admin/reports/{reportId}`             | 관리자       | ADM-02         |

> 005에서 결정: 해제 경로 이름. 이 표는 `release`, 001 계약([admin-alerts.md](../specs/001-alert-appearance/contracts/admin-alerts.md))은 스토리보드 v2의 `PATCH /api/admin/alerts/{alertId}/resolve`를 적었다.

> 002 확정 (B) - Auth, User, Search 세부 계약은 [002 contracts](../specs/002-search-tracking/contracts/) 참고 (WS 해제 통지는 004에서 확정)

> 004 명세 후 확정 (B) — Report, `/api/admin/reports`

> 003 명세 후 확정 (A) — `/api/admin/summary`

> 005 명세 후 확정 (A) — 해제 API

### 추가 기능

| 도메인 | 메서드 | 경로                                       | 화면 | 요구사항 |
| ------ | ------ | ------------------------------------------ | ---- | -------- |
| Push   | POST   | `/api/push/subscriptions`                  | 시작 | NTF-01   |
| Push   | PATCH  | `/api/notifications/{notificationId}/open` | 상세 | NTF-02   |

## 요청·응답 요점

경보 조회와 관리자 경보의 자세한 계약은 [001 contracts](../specs/001-alert-appearance/contracts/)를 따른다.

| API                                | 요점                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `GET /auth/config`                 | 로그인 설정 조회(비로그인 허용) → `{ kakaoEnabled, kakaoClientId, demoLoginEnabled }` |
| `POST /auth/kakao`                 | 본문 `{ code, redirectUri }` → `{ accessToken, expiresIn, user: { userId, nickname, role } }`. 실패 시 `401 KAKAO_AUTH_FAILED` |
| `POST /auth/demo`                  | `ondongne.auth.demo-enabled=true`일 때만 동작(`false`면 `403 DEMO_LOGIN_DISABLED`). 본문 `{ role: "USER" \| "ADMIN", slot: 1 \| 2 }` → `POST /auth/kakao`와 동일 응답 |
| `GET /users/me`                    | 내 로그인 정보 복원 → `{ userId, nickname, role }` (F22 알림 반경 및 거주 좌표는 MVP 제외) |
| `GET /users/me/searches`           | `Cache-Control: no-store`. `{ totalCompletedCount, totalDistanceM, items: [{ sessionId, displayStatus, alertId, startedAt, endedAt, durationSeconds, distanceM }] }`. `displayStatus`는 `ACTIVE`, `COMPLETED`, `PURGED`이며 `PURGED`면 `alertId`는 항상 `null` |
| `GET /alerts`                      | 진행 중 경보만. 위치가 있으면 `radiusKm`(1·2·3·5, 없으면 2) 안의 경보를 `distanceKm` 오름차순, 없으면 전체를 `issuedAt` 내림차순으로 주고 `distanceKm`는 `null`. 항목은 `alertId, source, isTest, status, regionName, lastSeenAddr, lastSeenLat, lastSeenLng, issuedAt, distanceKm, missingPerson { nameMasked, gender, age, photoUrl }, appearanceTags, extractStatus`. `missingPerson.photoUrl`은 사진이 없으면 `null`, `appearanceTags`는 미상이 아닌 상의·하의·신발·특징 최대 4개(추출 중·실패면 `[]`). `lat`·`lng` 중 하나만 있거나 `radiusKm`가 1·2·3·5가 아니면 400 INVALID_INPUT. `searcherCount`는 001 응답에 없다 |
| `GET /alerts/{id}`                 | 진행 중일 때만 200. `sourceLabel`, `rawMessage`, `missingPerson`(MISSING_PERSONS, `missingAt` 포함), `appearance { extractStatus, heightCm, bodyType { text, level }, top·bottom·shoes { text, colorKey }, features }`. `null`은 미상이고, 추출 중·실패면 `appearance`의 나머지 필드가 `null`. 없는 경보와 해제된 경보는 같은 본문의 `404 ALERT_NOT_FOUND`                                                                                                                                                                                                                                                                  |
| `GET /alerts/{id}/photo`           | 진행 중 경보의 사진 본문(원본 형식). 사진이 없거나 경보가 해제·부재면 `404 ALERT_NOT_FOUND`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `POST /alerts/{id}/searches`       | 본문 없음. 진행 중 경보가 아니면 `404 ALERT_NOT_FOUND`, 다른 경보 수색 중이면 `409 ALREADY_SEARCHING`, 같은 경보 `ACTIVE` 복구면 `200`(`resumed: true`), 신규 시작이면 `201`(`resumed: false`) |
| `GET /searches/active`             | 내 진행 중 수색 세션 복구. 없으면 `204 No Content`, 있으면 `200`(유효 구간 `segments`, `lastClientSeq` 포함) |
| `GET /searches/{id}`               | 본인 `ACTIVE` 세션 상세 복구. 타인 `403 FORBIDDEN`, 해제/파기 `409 ALERT_RELEASED`, 종료 `409 SESSION_ENDED` |
| `POST /searches/{id}/tracks`       | `{ points: [{ clientSeq, lat, lng, accuracyM, recordedAt }] }` (1~100개) → `200` `{ sessionId, status, distanceM, validPointCount, lastClientSeq, batch, segments }`. `Cache-Control: no-store` |
| `PATCH /searches/{id}/finish`      | `{ points: [] }` (선택, 최대 100개) → `200` `{ sessionId, alertId, status: "COMPLETED", startedAt, endedAt, durationSeconds, distanceM, validPointCount }`. 원좌표 미포함, 기존 `clientSeq` 재시도 멱등 |
| `POST /alerts/{id}/reports`        | multipart: `data`(JSON `{ lat, lng, seenAt, description }`), `photo`(선택, 10MB 이하) → 201 `{ reportId, status }`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `POST /push/subscriptions`         | `PushSubscription.toJSON()` 그대로 → 201 `{ subId }`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| WS `/topic/alerts/{id}`            | `{ type: "ALERT_RELEASED", alertId, releasedAt }`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| `POST /admin/alerts/mock`          | multipart: `data`(JSON `{ lastSeenLat, lastSeenLng, lastSeenAddr, rawMessage, missingAt, missingPerson { nameMasked, gender, age } }`), `photo`(선택, JPEG·PNG·WebP 5MB 이하) → 201 `{ alertId, status, isTest, extractStatus: "PENDING" }`. 착의 추출은 뒤에서 진행하고, 발령 화면은 상세를 2초 간격으로 최대 15번 불러 결과를 본다. `sendPush`, `targetType`은 받지 않고 알림을 보내지 않는다. 필수 누락·형식 오류는 400 INVALID_INPUT + `fieldErrors`, 사진 형식은 `reason: UNSUPPORTED_TYPE`, 사진 크기 초과는 413 PAYLOAD_TOO_LARGE, 비로그인·관리자 아님은 401·403                                                    |
| `POST /admin/alerts/mock/seed`     | 본문 없음. 진행 중인 시드 경보가 없으면 새 번호로 201 `{ alertId, status, isTest, extractStatus: "SUCCESS" }`, 있으면 409 SEED_ALREADY_ACTIVE                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `PATCH /admin/alerts/{id}/release` | TEST 경보만. 실제 해제와 같은 처리(수색 종료, 참여자에게 ALERT_RELEASED, 실종자 정보 삭제) → `{ alertId, status: "RELEASED", releasedAt }`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |

> 004 명세 후 확정 (B) — `searcherCount`를 경보 응답에 다시 넣을지, 제보 요청 세부

> 002 확정 (B) - track 묶음 전송, finish 원자적 종료, 마이 조회는 [002 searches.md](../specs/002-search-tracking/contracts/searches.md) 참고 (WS 해제 통지는 004에서 확정)

> 005 명세 후 확정 (A) — release 처리 범위(헌법 III의 집계 파기 포함)
