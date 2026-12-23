# Contract: 발길 밀집도, 재조정, 파기 및 합성 참여자 경로 (F16, C4, C8)

**Feature**: `004-density-report` | **Date**: 2026-12-21 | **Spec**: [spec.md](../spec.md)

## 1. 공개 발길 밀집도 조회

### `GET /api/alerts/{alertId}/density`

- **인증**: 불필요 (`SecurityConfig` 기존 `permitAll()` 유지)
- **전제 검사 (003 `contracts/alerts-delta.md` 3절 연동)**: `AlertQueryService.isCitizenVisible(alertId)`가 `false`이면:
  - `AlertQueryService.isReleased(alertId)`가 `true`일 때만 `SearchDensityPurgeService.purgeByAlertId(alertId)`를 멱등 실행한다 (헌법 V).
  - `404 ALERT_NOT_FOUND` 반환 (`PENDING_REVIEW` 검증 전 경보는 파기 없이 없는 경보와 동일한 응답, `HIDDEN_MISSING` 및 `HIDDEN_EXPIRED`는 `200` 허용).
- **응답 `200 OK` (비식별 보장, T-3)**:

```json
{
  "alertId": 12,
  "updatedAt": "2026-12-21T21:40:12+09:00",
  "cells": [
    {
      "cellHash": "wydm61x2",
      "participantCount": 1,
      "level": 1
    },
    {
      "cellHash": "wydm61x8",
      "participantCount": 5,
      "level": 3
    }
  ]
}
```

- **필드 규칙**:
  - `cells`: `participantCount >= 1`인 셀만 포함한다 (`0명` 셀 생략).
  - `level`: `1`(1~2명, 초록), `2`(3~4명, 주황), `3`(5명 이상, 빨강).
  - `roads`: 008이 더한 골목길 발길이다. 모양과 규칙은 [008 roads-api.md](../../008-road-footprints/contracts/roads-api.md)를 따른다. 길 자료가 없으면 `null`이고 화면은 `cells`를 그린다.
  - `updatedAt`: 해당 경보 `density_cells.updated_at` 최댓값. 셀이 비어 있으면 응답 시점 KST 시각.
  - **절대 금지 필드**: `userId`, `sessionId`, `sessionKey`, `participantKey`, `sourceType`, `recordedAt`, `seq`, `lat`, `lng`, `segments`, 완료율, 백분율.
- **행정구역 대표 좌표 폴백 경보**: 대표 좌표 주변 반경으로 필터링하지 않고 `density_cells`의 모든 유효 셀을 반환한다 ([public-api-verification.md](../../../01_plan/public-api-verification.md)).

## 1-1. 발길이 있는 경보

### `GET /api/alerts/footprints`

- **인증**: 불필요. 수색 현황의 경보 목록에 "발길 있음"을 붙일 때 쓴다(FR-004a).
- **응답 `200 OK`**: 공개된 발길(`density_cells`)이 하나라도 있고 시민이 볼 수 있는(`isCitizenVisible`) 경보의 번호만 준다. 없으면 빈 목록이다.

```json
{ "alertIds": [3, 12] }
```

- 인원수, 좌표, 시각은 주지 않는다. 아직 공개되지 않은 발길(진행 중 수색의 가려진 구간)은 없는 것으로 본다.

## 2. 공간 해시 및 보간 규칙 (`Geohash.java` / `geohash.js`)

- **해상도**: Geohash precision **8** (`char(8)`, 위도 `37.5N` 기준 약 `38.2m x 19.1m`).
- **샘플링 간격**: 같은 `segment_no` 내 연속 `ACCEPTED` 두 지점 사이 거리가 `d`미터일 때 `steps = max(1, ceil(d / 10.0))`로 선형 보간해 각 지점(`t = 0..steps`)의 Geohash-8 셀을 수집한다.
- **제외 대상 (`T-2`)**:
  - `filter_status`가 `REJECTED_ACCURACY` 또는 `REJECTED_SPEED`인 점
  - `segment_no`가 다른 두 점 사이(`>= 60s` 단절 구간 직선)
- **중복 제거 (`T-1`)**: `(alert_id, cell_hash, participant_key)` 기준 서로 다른 참여자 수(`COUNT(DISTINCT participant_key)`) 집계.
- **진행 중 수색(`ACTIVE`) 실시간 위치 추적 방지 규칙 (`T-8`)**:
  - `COMPLETED` 실제 수색 세션과 `SYNTHETIC` 합성 참여자 세션은 위 보간으로 산출된 모든 유효 셀을 즉시 공개 밀집도에 반영한다.
  - `ACTIVE` 실제 수색 세션은 `Geohash.collectEligibleActiveCells(segments, now, activeDelay, tailExcludeCells)`로 공개 적격 셀만 선별한다:
    1. 같은 `segment_no` 내 `10m` 선형 보간 셀을 시간순(`recorded_at` 기준)으로 순회하면서 `LinkedHashMap<String, OffsetDateTime>`(셀 -> `departedAt`)으로 최근 방문 순서를 유지한다.
    2. 이전 셀 `prev`에서 다른 셀 `curr`로 넘어갈 때 `prev`의 `departedAt`을 전환 지점의 `recorded_at`으로 기록한다.
    3. `curr`는 최근 순 맨 끝으로 이동하고 `departedAt = null`로 설정한다(현재 체류 셀은 항상 제외되며, 이미 방문했던 셀을 재방문하면 공개 밀집도에서 철회되고 다시 이탈 후 `activeDelay`가 지나야 재반영된다).
    4. 최근 방문 순 마지막 고유 `tailExcludeCells` (`3`)개 셀(위도 `37.5N` 기준 약 `60~110m`)은 `COMPLETED` 전환 전까지 항상 제외한다.
    5. 나머지 셀 중 `departedAt != null && !departedAt.plus(activeDelay).isAfter(now)` (즉 `departedAt + 5m <= now`)인 셀만 적격 집합으로 반환한다.
  - 참여자 본인의 파란 경로(`POST /tracks`, `GET /api/searches/active`)는 이 필터의 영향을 받지 않고 전체 `segments`를 실시간 반환한다.
  - 기본 설정값(`application.yml`):
    - `ondongne.density.active-delay`: `PT5M` (`5분`)
    - `ondongne.density.active-tail-exclude-cells`: `3`
    - `ondongne.density.maturation-sweep-ms`: `30000` (`30초`)

## 3. 내부 서비스 계약

### `DensityRefreshService` (`com.ondongne.search.application`)

```java
public interface DensityRefreshService {
    RefreshResult reconcileRealSession(long alertId, long sessionId, long userId,
            SearchSessionStatus status, List<List<AcceptedSegmentPoint>> segments);

    RefreshResult reconcileSyntheticSession(long alertId, long syntheticSessionId, int participantNo,
            List<List<AcceptedSegmentPoint>> segments);

    void recalculateAffectedCells(long alertId, Set<String> affectedCellHashes);

    void sweepMaturedActiveSessions();
}

public record RefreshResult(long alertId, int affectedCells, boolean skippedDueToInactive) {}
```

- **동작 규칙**:
  1. `pg_advisory_xact_lock(alertId)`로 동일 경보의 파기(`purgeByAlertId`)와 직렬화한다.
  2. 쓰기 직전 `AlertQueryService.isActive(alertId)`를 재확인한다. 비활성이면 아무것도 쓰지 않고 `skippedDueToInactive = true`를 반환한다 (`isReleased`가 `true`이면 트랜잭션 종료 후 `purgeByAlertId` 호출 가능).
  3. `status == SearchSessionStatus.ACTIVE`이면 `Geohash.collectEligibleActiveCells(segments, now, activeDelay, tailExcludeCells)`로 공개 적격 셀을 산출하고, `status == COMPLETED` 또는 `SYNTHETIC`이면 전체 유효 보간 셀을 산출한다.
  4. **무변경 발행 생략**: `ACTIVE` 세션의 새 적격 셀 집합이 `density_cell_visits`의 기존 저장 셀 집합과 동일하면(`oldCells.equals(newCells)`), DB 삭제/삽입과 `DENSITY_UPDATED` WebSocket 발행을 모두 생략한다(`10초` 업로드 타이밍 노출 방지).
  5. 집합이 바뀐 경우 `session_key` (`S:{sessionId}` 또는 `SYN:{syntheticSessionId}`)의 기존 `density_cell_visits` 행을 삭제하고 새 셀 집합을 삽입한다.
  6. 기존 셀 집합과 새 셀 집합의 합집합(`affectedCells`)만 `density_cell_visits`에서 `COUNT(DISTINCT participant_key)`로 재집계해 `density_cells`에 upsert 또는 `0명` 시 delete 한다.
  7. 커밋 후(`afterCommit`) `AlertRealtimePublisher.publishDensityUpdated(alertId)`를 호출한다.
- **성숙 스윕 (`DensitySchedulingConfig`)**: `ondongne.density.maturation-sweep-ms`(`30000ms`) 주기로 `sweepMaturedActiveSessions()`를 실행하여, 새 `POST /tracks` 호출이 없어도 `departedAt + 5m <= now`가 된 셀을 공개 밀집도로 승격한다(실제 변경이 발생한 경보에만 `DENSITY_UPDATED` 발행).
- **호출 지점**: `SearchSessionService.doAppendTracks` (`SearchSessionStatus.ACTIVE` 전달), `SearchSessionService.doFinishSession` (`SearchSessionStatus.COMPLETED` 전달하여 전체 유효 셀 즉시 반영).
- **검증 계약 (`T-8`)**: `ACTIVE` 세션에서 현재 체류 셀, 최근 `3개` 고유 셀, 이탈 후 `5분` 미만 셀 제외, 재방문 시 철회, 무변경 시 DB 쓰기/WebSocket 발행 생략, `30초` 성숙 스윕 승격, `COMPLETED`/`SYNTHETIC` 즉시 전량 반영을 자동 테스트로 검증한다.

### `SearchDensityPurgeService` (`com.ondongne.search.application`, `C4`용)

```java
@Transactional(propagation = Propagation.REQUIRES_NEW)
public DensityPurgeResult purgeByAlertId(long alertId);

public record DensityPurgeResult(
    long alertId,
    int deletedVisits,
    int deletedCells,
    int deletedSyntheticPoints,
    int deletedSyntheticSessions,
    int deletedRoadVisits          // 008
) {}
```

- `pg_advisory_xact_lock(alertId)` 획득 후 `density_cell_visits`, `density_cells`, `synthetic_track_points`, `synthetic_sessions`, `road_footprint_visits`(008)를 전량 삭제한다.
- **멱등성 (`T-7`)**: 이미 삭제된 경보에 재호출해도 예외 없이 모든 건수 `0`으로 반환한다.
- **호출 주체**: `005` 경보 해제 서비스, 그리고 `AlertQueryService.isReleased(alertId)`가 `true`인 경우의 자가 정리 경로.

## 4. 시연용 합성 참여자 경로 (`C8`, `TEST` 경보 전용)

### `POST /api/admin/alerts/{alertId}/synthetic-tracks`

- **인증**: `ROLE_ADMIN` 필수 (비로그인 `401`, 일반 시민 `403`)
- **경보 출처 검증 (`T-6`)**: `AlertQueryService.findActiveSource(alertId)`:
  - 비어 있으면 `404 ALERT_NOT_FOUND` (`isReleased`면 자가 파기 실행)
  - `AlertSource.TEST`가 아니면 `409 SYNTHETIC_NOT_ALLOWED_FOR_REAL_ALERT` 거부 및 `0건` 생성
- **요청 본문**:

```json
{
  "participantCount": 50,
  "pointsPerParticipant": 60,
  "centerLat": 37.5006,
  "centerLng": 127.0364,
  "radiusM": 300,
  "seed": 42
}
```

- `participantCount`: `1 ~ 500` 정수 (`@Min(1) @Max(500)`)
- `pointsPerParticipant`: `2 ~ 200` 정수 (기본 `60`. 008에서 `20`을 바꾸었다)
- `centerLat`/`centerLng`: 선택 (미입력 시 경보의 마지막 목격 지점, 그것도 없으면 서울 테스트 기준 좌표)
- `radiusM`: `50 ~ 2000` (기본 `300`)
- `seed`: 선택 (재현 가능한 결정적 경로 생성용)
- **응답 `201 Created` (비식별 수치만 포함)**:

```json
{
  "alertId": 12,
  "batchId": "5d29c7c0-2f85-4cb2-8f64-8c5f0b8f9f10",
  "participantCount": 50,
  "pointsInserted": 3000,
  "cellsUpdated": 184,
  "elapsedMs": 142
}
```

- 경로는 008 [road-matching.md](../../008-road-footprints/contracts/road-matching.md) 5장대로 골목을 따라 만든다. 길 자료가 없는 곳에서는 직선으로 만든다.
- 응답과 로그에는 생성된 합성 좌표나 사용자 식별 정보를 절대 남기지 않는다(헌법 III).

### `DELETE /api/admin/alerts/{alertId}/synthetic-tracks`

- **인증**: `ROLE_ADMIN` 필수 (비로그인 `401`, 일반 시민 `403`)
- **동작**:
  - `synthetic_track_points`, `synthetic_sessions`에서 `alert_id` 대상 행 삭제
  - `density_cell_visits`에서 `alert_id` 및 `source_type = 'SYNTHETIC'` 행만 삭제 (`REAL` 행 보존)
  - 영향 받은 `cell_hash`만 재집계해 `density_cells` 갱신 후 `afterCommit`으로 `DENSITY_UPDATED` 발행
- **응답 `200 OK`**:

```json
{
  "alertId": 12,
  "deletedSyntheticSessions": 50,
  "deletedSyntheticPoints": 3000,
  "recalculatedCells": 184
}
```

## 5. 오류 코드 (`ErrorCode.java` 추가분)

| 코드 | HTTP | 메시지 |
| --- | --- | --- |
| `SYNTHETIC_NOT_ALLOWED_FOR_REAL_ALERT` | `409` | 실제 경보에는 합성 참여자 경로를 투입할 수 없습니다. |
