# ON동네 API 명세

## 공통

- 경로는 `/api`로 시작한다. JSON 필드는 camelCase, 이름은 ERD 컬럼을 따른다.
- 시각은 ISO 8601 (+09:00).
- 로그인·토큰 재발급을 빼고 `Authorization: Bearer {accessToken}`을 붙인다. `/api/admin/**`는 ADMIN만.
- 성공하면 데이터를 감싸지 않고 그대로 준다. 만들면 201, 본문이 없으면 204.
- 실패: `{ "status": 404, "code": "ALERT_NOT_FOUND", "message": "..." }`
  - 400 INVALID_INPUT · 401 UNAUTHORIZED · 403 FORBIDDEN · 404 \*\_NOT_FOUND
  - 409 ALREADY_SEARCHING · SESSION_ENDED · ALERT_RELEASED

## 엔드포인트

| 도메인 | 메서드 | 경로                                    | 화면               | 요구사항       |
| ------ | ------ | --------------------------------------- | ------------------ | -------------- |
| Auth   | POST   | `/auth/kakao`                           | 시작               | MEM-01         |
| Auth   | POST   | `/auth/refresh`                         | 공통               | MEM-01         |
| User   | GET    | `/users/me`                             | 공통               | MEM-01         |
| User   | PATCH  | `/users/me`                             | 시작, 마이         | MEM-02, MEM-03 |
| User   | GET    | `/users/me/searches`                    | 마이               | MEM-04         |
| Push   | POST   | `/push/subscriptions`                   | 시작               | NTF-01         |
| Push   | PATCH  | `/notifications/{notificationId}/open`  | 상세               | NTF-02         |
| Alert  | GET    | `/alerts?lat&lng&radius&status`         | 홈                 | MIS-02         |
| Alert  | GET    | `/alerts/{alertId}?lat&lng`             | 상세               | MIS-01         |
| Search | GET    | `/alerts/{alertId}/zones`               | 수색 지도          | SRC-01, SRC-03 |
| Search | POST   | `/zones/{zoneId}/join`                  | 수색 지도          | SRC-02         |
| Search | POST   | `/searches/{sessionId}/track`           | 수색 중            | PRV-02, SRC-05 |
| Search | PATCH  | `/searches/{sessionId}/finish`          | 수색 중            | SRC-04         |
| Search | WS     | `/ws` 구독 `/topic/alerts/{alertId}`    | 수색 지도, 수색 중 | SRC-03, ALT-04 |
| Report | POST   | `/alerts/{alertId}/reports` (multipart) | 제보               | RPT-01         |
| Admin  | POST   | `/admin/alerts/test`                    | 관리자             | ALT-03         |
| Admin  | PATCH  | `/admin/alerts/{alertId}/release`       | 관리자             | ALT-04         |
| Admin  | GET    | `/admin/summary`                        | 관리자             | ADM-01         |
| Admin  | GET    | `/admin/reports?status&alertId`         | 관리자             | ADM-02         |
| Admin  | PATCH  | `/admin/reports/{reportId}`             | 관리자             | ADM-02         |

## 요청·응답 요점

| API                                | 요점                                                                                                                                                                                                                                         |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /auth/kakao`                 | 본문 `{ code, redirectUri }` → `{ accessToken, refreshToken, isNewUser, user }`                                                                                                                                                              |
| `PATCH /users/me`                  | 보낸 필드만 바꾼다. `{ alertRadiusKm, homeLat, homeLng }`. 좌표는 동 단위로 반올림해 저장                                                                                                                                                    |
| `GET /users/me`                    | `dongName`은 서버가 home 좌표로 구한다                                                                                                                                                                                                       |
| `GET /alerts`, `GET /alerts/{id}`  | `distanceKm`, `searcherCount` 포함. 해제된 경보는 `missingPerson`, `appearance`가 null                                                                                                                                                       |
| `GET /alerts/{id}`                 | `missingPerson`(MISSING_PERSONS), `appearance`(APPEARANCES) 포함. 추출 실패면 `extractStatus: FAILED`                                                                                                                                        |
| `GET /alerts/{id}/zones`           | `{ mySessionId, zones: [{ zoneId, name, rowIdx, colIdx, centerLat, centerLng, sizeM, searcherCount, joinedByMe }] }`                                                                                                                         |
| `POST /zones/{id}/join`            | 201 `{ sessionId, zoneId, zoneName, startedAt }`. 다른 구역 수색 중이면 409 ALREADY_SEARCHING                                                                                                                                                |
| `POST /searches/{id}/track`        | `{ points: [{ lat, lng, recordedAt }] }` → 204. 수색 중에만 30초마다                                                                                                                                                                         |
| `PATCH /searches/{id}/finish`      | `{ sessionId, endedAt, durationMinutes, distanceM }`                                                                                                                                                                                         |
| `POST /alerts/{id}/reports`        | multipart: `data`(JSON `{ lat, lng, seenAt, description }`), `photo`(선택, 10MB 이하) → 201 `{ reportId, status }`                                                                                                                           |
| `POST /push/subscriptions`         | `PushSubscription.toJSON()` 그대로 → 201 `{ subId }`                                                                                                                                                                                         |
| WS `/topic/alerts/{id}`            | `{ type: "ZONE_COUNT", zoneId, searcherCount }`, `{ type: "ALERT_RELEASED", alertId, releasedAt }`                                                                                                                                           |
| `POST /admin/alerts/test`          | 본문 `{ lastSeenLat, lastSeenLng, lastSeenAddr, rawMessage, missingPerson, sendPush }`. 실제 경보와 같은 흐름(LLM 추출 → 구역 생성 → 푸시). `sendPush: false`면 푸시 생략 → 201 `{ alertId, status, extractStatus, zoneCount, pushedCount }` |
| `PATCH /admin/alerts/{id}/release` | TEST 경보만. 실제 해제와 같은 처리(수색 종료, 참여자에게 ALERT_RELEASED, 실종자 정보 삭제) → `{ alertId, status: "RELEASED", releasedAt }`                                                                                                   |
