# 수색 참여·이동 경로·파기 계약 (F12, F13, F15, F17, C4)

**소유**: 002 · B · **쓰는 쪽**: 002 수색 진행·마이, 004 밀집도 조회, 005 경보 해제 파기

모든 `/api/searches/**`와 `/api/users/me/searches` 요청은 로그인(`authenticated`)이 필수이며, 응답에는 `Cache-Control: no-store`를 붙여 브라우저·PWA 캐시에 이동 경로와 수색 이력이 남지 않게 한다(헌법 III). 공통 오류 형식은 [001 common.md](../../001-alert-appearance/contracts/common.md)를 따른다.

## 추가 오류 코드

| 상태 | 코드 | 조건 |
| --- | --- | --- |
| 404 | `ALERT_NOT_FOUND` | 수색 시작 시 대상 경보가 없거나 이미 해제된 경우 (`001` 정의 재사용) |
| 404 | `SESSION_NOT_FOUND` | 존재하지 않는 `sessionId` |
| 409 | `ALREADY_SEARCHING` | 사용자가 이미 **다른 진행 중 경보**에서 `ACTIVE` 세션을 진행 중인 경우 (FR-011, T-2) |
| 409 | `SESSION_ENDED` | 이미 `COMPLETED`로 종료된 세션에 위치 추가·세션 복구 조회를 요청한 경우 (FR-019, T-2) |
| 409 | `ALERT_RELEASED` | 대상 경보가 이미 해제되었거나 세션이 `PURGED` 상태인 경우 (FR-012, FR-021, T-4) |
| 409 | `ALERT_NOT_JOINABLE` | 숨긴 003 수집 경보(`HIDDEN_MISSING`, `HIDDEN_EXPIRED`)에 새 수색을 시작하려는 경우. 해제가 아니다 (003 contracts/alerts-delta.md 3절) |
| 403 | `FORBIDDEN` | 다른 사용자의 수색 세션을 조회·기록·종료하려는 경우 (FR-011, T-1) |

- **잠금 순서와 지연 자가 정리 규칙 (데드락 방지 및 헌법 V 정합)**:
  - `SearchSessionService`는 `SELECT ... FOR UPDATE`를 **획득하기 전에** 먼저 `AlertQueryService.isActive(alertId)`를 확인해 비활성 경보의 신규 시작/복구/위치 저장/종료를 즉시 차단(`404 ALERT_NOT_FOUND` 또는 `409 ALERT_RELEASED`)한다.
  - 단, 영구 자가 파기(`REQUIRES_NEW` 트랜잭션의 `SearchPurgeService.purgeByAlertId(alertId)`)는 **`AlertQueryService.isReleased(alertId)`가 `true`(공식 해제 확정)일 때만** 실행한다. 향후 `003`의 조회 실패, 목록 미검출, 표시 기한 만료 상태가 추가되더라도 공식 해제 전에는 시민 기록을 영구 삭제하지 않기 위해서다(헌법 V).
  - 경보가 활성이면 `search_sessions` 행을 `SELECT ... FOR UPDATE`로 잠근 뒤 **잠금 직후** `session.status`와 `AlertQueryService.isActive(alertId)`를 재확인한다(동시 파기·종료와의 경합 차단).

---

## `POST /api/alerts/{alertId}/searches` — 수색 시작 또는 같은 경보 복구 (FR-010~FR-012)

본문 없음.

### 동작과 응답

| 조건 | 응답 |
| --- | --- |
| 대상 경보가 없거나 이미 해제됨 | `404 ALERT_NOT_FOUND` |
| 003 수집 경보가 검증 전(`PENDING_REVIEW`) | `404 ALERT_NOT_FOUND` (없는 경보와 같은 본문) |
| 003 수집 경보가 숨김(`HIDDEN_MISSING`, `HIDDEN_EXPIRED`)이고 이 경보의 본인 `ACTIVE` 세션이 없음 | `409 ALERT_NOT_JOINABLE` (새 세션 미생성). 본인 세션이 있으면 아래 복구 규칙대로 `200` |
| 다른 진행 중 경보에 `ACTIVE` 세션이 있음 | `409 ALREADY_SEARCHING` (새 세션 미생성, `fieldErrors` 없음) |
| 같은 경보에 본인 `ACTIVE` 세션이 이미 있음 | `200 OK` (`resumed: true`, 기존 유효 구간·`lastClientSeq` 포함) |
| 기존 `ACTIVE` 세션 없음 | `201 Created` (`resumed: false`, 새 세션 생성) |

```json
{
  "sessionId": 42,
  "alertId": 1,
  "status": "ACTIVE",
  "resumed": false,
  "startedAt": "2026-12-21T14:20:00+09:00",
  "distanceM": 0,
  "validPointCount": 0,
  "lastClientSeq": 0,
  "segments": [],
  "myRoad": null
}
```

- 같은 경보 재진입으로 `resumed: true`일 때는 `segments: [[{ "lat": 37.500612, "lng": 127.036411, "recordedAt": "..." }, ...]]`처럼 `segment_no` 오름차순·`recorded_at` 오름차순의 **유효(`ACCEPTED`) 구간별 좌표 묶음**을 함께 내려 주어 화면이 단절 구간을 직선으로 잇지 않고 복구한다(FR-011, FR-018).

---

## `GET /api/searches/active` — 내 진행 중 수색 조회 (새로 고침 복구, FR-011)

앱 부팅·새로 고침 시 전역 `"수색 중"` 토스트와 수색 진행 화면 복구용으로 호출한다.

### 동작과 응답

- 본인 `ACTIVE` 세션이 있고 `AlertQueryService.isActive(alertId)`가 `true`면 `200 OK` (`POST /api/alerts/{alertId}/searches`의 `resumed: true` 응답과 같은 구조).
- 진행 중 세션이 없거나, 기존 세션의 경보가 이미 해제되어 자가 정리된 경우 `204 No Content`.

---

## `GET /api/searches/{sessionId}` — 수색 진행 세션 상세 복구 (본인·진행 중 한정)

직접 세션 ID 기반 복구 조회 시(또는 `/alerts/{id}/searching` 진입 시 화면은 `sessionId`가 필요 없는 `GET /api/searches/active`를 우선 호출하며, `204`면 `/alerts/{id}`로 이동하고 다른 경보 세션이면 `"이미 다른 경보를 수색 중입니다"`를 표시한다) 현재 진행 상태를 가져온다. `sessionId`는 양의 정수(`@Positive`)여야 한다.

### 동작과 응답

| 조건 | 응답 |
| --- | --- |
| 없는 세션 | `404 SESSION_NOT_FOUND` |
| 타인 소유 세션 | `403 FORBIDDEN` (T-1) |
| 세션 `PURGED` 또는 대상 경보 해제 | `409 ALERT_RELEASED` (T-4) |
| 세션 `COMPLETED` (종료 후 원경로 열람 차단) | `409 SESSION_ENDED` (FR-019) |
| 본인 `ACTIVE` 세션 & 경보 진행 중 | `200 OK` (`GET /api/searches/active`와 동일) |

---

## `POST /api/searches/{sessionId}/tracks` — 위치 묶음 저장 및 정합성 판정 (FR-015~FR-018)

### 요청 `application/json`

```json
{
  "points": [
    {
      "clientSeq": 1,
      "lat": 37.500612,
      "lng": 127.036411,
      "accuracyM": 12.5,
      "recordedAt": "2026-12-21T14:20:05+09:00"
    }
  ]
}
```

| 필드 | 필수 | 규칙 |
| --- | --- | --- |
| `points` | ✓ | 배열 크기 `1..100` |
| `points[].clientSeq` | ✓ | `>= 1` 정수. 세션 내 단말 순번 |
| `points[].lat`, `lng` | ✓ | `-90..90`, `-180..180` |
| `points[].accuracyM` | ✓ | `>= 0` |
| `points[].recordedAt` | ✓ | ISO 8601 (`+09:00` 또는 offset 포함) |

### 응답 `200`

```json
{
  "sessionId": 42,
  "status": "ACTIVE",
  "distanceM": 185,
  "validPointCount": 4,
  "lastClientSeq": 5,
  "batch": {
    "receivedCount": 5,
    "acceptedCount": 4,
    "duplicateCount": 0,
    "rejectedAccuracyCount": 1,
    "rejectedSpeedCount": 0
  },
  "segments": [
    [
      { "lat": 37.500612, "lng": 127.036411, "recordedAt": "2026-12-21T14:20:05+09:00" }
    ]
  ],
  "myRoad": null
}
```

- `myRoad`는 008이 더한 본인 길이다. 이 문서에서 `segments`를 주는 응답(수색 시작, 진행 중 수색 조회, 수색 하나 조회, 위치 전송)에 함께 들어가고 세션 주인만 받는다. 모양은 [008 roads-api.md](../../008-road-footprints/contracts/roads-api.md) 3장을 따른다. 길에 맞추지 못하면 `null`이고 위치 저장은 그대로 된다.

- `batch.*Count`는 이번 요청에서 새로 저장·판정된 점들의 재평가 후 상태 집계이며, `lastClientSeq`는 `REJECTED_*`를 포함한 해당 세션 `track_points` 전체의 `MAX(client_seq)`다.
- 서버는 `(recorded_at ASC, client_seq ASC)` 정렬 뒤 `TrackEvaluator`로 전체 세션을 재판정하므로, 지연 도착 배치 직후에도 정확한 누적 `distanceM`과 구간별 `segments`를 즉시 돌려준다(FR-016).
- 오류: `400 INVALID_INPUT`, `401 UNAUTHORIZED`, `403 FORBIDDEN`(타인, T-1), `404 SESSION_NOT_FOUND`, `409 SESSION_ENDED`(종료 후, T-2), `409 ALERT_RELEASED`(해제 후, T-4).

---

## `PATCH /api/searches/{sessionId}/finish` — 원자적 수색 종료 (FR-019, FR-020)

종료 직전 단말 미전송 큐에 남은 마지막 위치(`points`, 생략 또는 빈 배열 가능)를 한 트랜잭션에서 반영한 뒤 세션을 종료한다.

### 요청 `application/json`

```json
{
  "points": []
}
```

| 필드 | 필수 | 규칙 |
| --- | --- | --- |
| `points` | | 선택(생략 시 `[]`). 최대 `100`개, 형식은 `POST /tracks`와 동일 |

### 응답 `200`

```json
{
  "sessionId": 42,
  "alertId": 1,
  "status": "COMPLETED",
  "startedAt": "2026-12-21T14:20:00+09:00",
  "endedAt": "2026-12-21T14:42:30+09:00",
  "durationSeconds": 1350,
  "distanceM": 1240,
  "validPointCount": 38
}
```

- 응답에는 개별 원경로 좌표를 포함하지 않는다(FR-019).
- 이미 `COMPLETED`인 세션(경보 활성 상태)에 `PATCH /finish`가 다시 도착한 경우, `points`가 비어 있거나 **`points`의 모든 `clientSeq`가 해당 세션 `track_points`에 이미 저장된 경우**라면 저장된 완료 요약을 `200 OK`로 멱등 반환한다(네트워크 유실로 인한 재시도 허용, FR-020). 반면 아직 저장되지 않은 새 `clientSeq`가 1건이라도 포함돼 있으면 `409 SESSION_ENDED`로 거부한다.
- 대상 경보가 이미 해제되었거나 세션이 `PURGED` 상태면 `409 ALERT_RELEASED`로 거부한다(FR-020, T-4). 타인 요청은 `403 FORBIDDEN`(T-1).

---

## `GET /api/users/me/searches` — 마이 누적 통계·수색 기록 목록 (FR-023, FR-024)

### 응답 `200`

```json
{
  "totalCompletedCount": 2,
  "totalDistanceM": 2140,
  "items": [
    {
      "sessionId": 42,
      "displayStatus": "COMPLETED",
      "alertId": 1,
      "startedAt": "2026-12-21T14:20:00+09:00",
      "endedAt": "2026-12-21T14:42:30+09:00",
      "durationSeconds": 1350,
      "distanceM": 1240
    },
    {
      "sessionId": 19,
      "displayStatus": "PURGED",
      "alertId": null,
      "startedAt": "2026-12-20T18:10:00+09:00",
      "endedAt": "2026-12-20T18:25:00+09:00",
      "durationSeconds": 900,
      "distanceM": 900
    }
  ]
}
```

| 필드 | 설명 |
| --- | --- |
| `totalCompletedCount` | `COMPLETED`(0m 종료 포함) + `PURGED` 세션 수 합계. 현재 `ACTIVE` 세션은 미포함(FR-023) |
| `totalDistanceM` | `COMPLETED` + `PURGED` 세션의 `distanceM` 합계 |
| `items[].displayStatus` | `ACTIVE` (경보 활성 & 세션 활성) / `COMPLETED` (경보 활성 & 세션 종료) / `PURGED` (경보 해제 또는 파기됨) |
| `items[].alertId` | `displayStatus`가 `ACTIVE` 또는 `COMPLETED`일 때만 경보 번호, `PURGED`면 **항상 `null`** (실종자·장소 식별 정보 완전 차단, FR-024) |
| `items[].endedAt`, `durationSeconds` | `ACTIVE`일 때는 `endedAt: null`, `durationSeconds`: 서버 현재 시각 기준 경과 초 |

---

## 내부 도메인 서비스 계약 (A의 `005` 및 B의 `004` 연동용)

### `SearchPurgeService.purgeByAlertId(long alertId)` (`005` 호출 대상)

`com.ondongne.search.application.SearchPurgeService`가 아래 메서드를 제공한다(트랜잭션 내 원자 실행).

```java
public record PurgeResult(long alertId, int deletedTrackPoints, int closedActiveSessions, int purgedSessions) {}

PurgeResult purgeByAlertId(long alertId);
```

- 동작(T-4):
  1. `alertId`에 속한 `search_sessions` 행을 `session_id ASC` 순으로 `SELECT ... FOR UPDATE` 잠금을 먼저 잡아 진행 중 쓰기(`POST /tracks`, `PATCH /finish`)와의 경합을 직렬화한다.
  2. `alertId`에 속한 세션의 모든 `track_points` 행 삭제 (`DELETE FROM track_points WHERE session_id IN (...)`)
  3. 해당 경보의 `ACTIVE` 세션은 `status = 'PURGED'`, `ended_at = now()`, `purged_at = now()`로, `COMPLETED` 세션은 `status = 'PURGED'`, `purged_at = now()`로 전환
  4. 이미 `PURGED`만 있고 `track_points`가 0건이어도 예외 없이 `(alertId, 0, 0, 0)`으로 멱등 반환

### `004` 발길 밀집도 연동 예정 참고

- `004`에서 구간별 서로 다른 참여자 수를 집계할 때는 `search` 도메인 내부 조회 서비스(`filter_status = 'ACCEPTED'`, `(session_id, segment_no, recorded_at)` 순)로만 읽으며, API 응답으로 타인의 개별 원좌표를 노출하지 않는다(헌법 II).
