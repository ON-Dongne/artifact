# Contract: 발길 밀집도, 재조정, 파기 및 합성 참여자 경로 (F16, C4, C8)

**Feature**: `004-density-report` | **Date**: 2026-12-21 | **Spec**: [spec.md](../spec.md)

## 1. 공개 발길 밀집도 조회

### `GET /api/alerts/{alertId}/density`

- **인증**: 불필요 (`SecurityConfig` 기존 `permitAll()` 유지)
- **전제 검사**: `AlertQueryService.isActive(alertId)`가 `false`이면:
  - `AlertQueryService.isReleased(alertId)`가 `true`일 때만 `SearchDensityPurgeService.purgeByAlertId(alertId)`를 멱등 실행한다 (헌법 V).
  - `404 ALERT_NOT_FOUND` 반환 (없음/해제/만료/미검출 구분 없음).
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
  - `level`: `1`(1~2명, 연노랑), `2`(3~4명, 주황), `3`(5명 이상, 진한 빨강).
  - `updatedAt`: 해당 경보 `density_cells.updated_at` 최댓값. 셀이 비어 있으면 응답 시점 KST 시각.
  - **절대 금지 필드**: `userId`, `sessionId`, `sessionKey`, `participantKey`, `sourceType`, `recordedAt`, `seq`, `lat`, `lng`, `segments`, 완료율, 백분율.
- **행정구역 대표 좌표 폴백 경보**: 대표 좌표 주변 반경으로 필터링하지 않고 `density_cells`의 모든 유효 셀을 반환한다 ([public-api-verification.md](../../../01_plan/public-api-verification.md)).

## 2. 공간 해시 및 보간 규칙 (`Geohash.java` / `geohash.js`)

- **해상도**: Geohash precision **8** (`char(8)`, 위도 `37.5N` 기준 약 `38.2m x 19.1m`).
- **샘플링 간격**: 같은 `segment_no` 내 연속 `ACCEPTED` 두 지점 사이 거리가 `d`미터일 때 `steps = max(1, ceil(d / 10.0))`로 선형 보간해 각 지점(`t = 0..steps`)의 Geohash-8 셀을 수집한다.
- **제외 대상 (`T-2`)**:
  - `filter_status`가 `REJECTED_ACCURACY` 또는 `REJECTED_SPEED`인 점
  - `segment_no`가 다른 두 점 사이(`>= 60s` 단절 구간 직선)
- **중복 제거 (`T-1`)**: `(alert_id, cell_hash, participant_key)` 기준 서로 다른 참여자 수(`COUNT(DISTINCT participant_key)`) 집계.

## 3. 내부 서비스 계약

### `DensityRefreshService` (`com.ondongne.search.application`)

```java
public interface DensityRefreshService {
    RefreshResult reconcileRealSession(long alertId, long sessionId, long userId,
            List<List<AcceptedSegmentPoint>> segments);

    RefreshResult reconcileSyntheticSession(long alertId, long syntheticSessionId, int participantNo,
            List<List<AcceptedSegmentPoint>> segments);

    void recalculateAffectedCells(long alertId, Set<String> affectedCellHashes);
}

public record RefreshResult(long alertId, int affectedCells, boolean skippedDueToInactive) {}
```

- **동작 규칙**:
  1. `pg_advisory_xact_lock(alertId)`로 동일 경보의 파기(`purgeByAlertId`)와 직렬화한다.
  2. 쓰기 직전 `AlertQueryService.isActive(alertId)`를 재확인한다. 비활성이면 아무것도 쓰지 않고 `skippedDueToInactive = true`를 반환한다 (`isReleased`가 `true`이면 트랜잭션 종료 후 `purgeByAlertId` 호출 가능).
  3. `session_key` (`S:{sessionId}` 또는 `SYN:{syntheticSessionId}`)의 기존 `density_cell_visits` 행을 삭제하고 새 셀 집합을 삽입한다.
  4. 기존 셀 집합과 새 셀 집합의 합집합(`affectedCells`)만 `density_cell_visits`에서 `COUNT(DISTINCT participant_key)`로 재집계해 `density_cells`에 upsert 또는 `0명` 시 delete 한다.
  5. 커밋 후(`afterCommit`) `AlertRealtimePublisher.publishDensityUpdated(alertId)`를 호출한다.
- **호출 지점**: `SearchSessionService.doAppendTracks` (트랙 반영 직후), `SearchSessionService.doFinishSession` (세션 종료 시 잔여 반영 및 일관성 보장).

### `SearchDensityPurgeService` (`com.ondongne.search.application`, `C4`용)

```java
@Transactional(propagation = Propagation.REQUIRES_NEW)
public DensityPurgeResult purgeByAlertId(long alertId);

public record DensityPurgeResult(
    long alertId,
    int deletedVisits,
    int deletedCells,
    int deletedSyntheticPoints,
    int deletedSyntheticSessions
) {}
```

- `pg_advisory_xact_lock(alertId)` 획득 후 `density_cell_visits`, `density_cells`, `synthetic_track_points`, `synthetic_sessions`를 전량 삭제한다.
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
  "pointsPerParticipant": 20,
  "centerLat": 37.5006,
  "centerLng": 127.0364,
  "radiusM": 300,
  "seed": 42
}
```

- `participantCount`: `1 ~ 500` 정수 (`@Min(1) @Max(500)`)
- `pointsPerParticipant`: `2 ~ 200` 정수 (기본 `20`)
- `centerLat`/`centerLng`: 선택 (미입력 시 기본 서울 테스트 기준 좌표 사용)
- `radiusM`: `50 ~ 2000` (기본 `300`)
- `seed`: 선택 (재현 가능한 결정적 경로 생성용)
- **응답 `201 Created` (비식별 수치만 포함)**:

```json
{
  "alertId": 12,
  "batchId": "5d29c7c0-2f85-4cb2-8f64-8c5f0b8f9f10",
  "participantCount": 50,
  "pointsInserted": 1000,
  "cellsUpdated": 184,
  "elapsedMs": 142
}
```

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
  "deletedSyntheticPoints": 1000,
  "recalculatedCells": 184
}
```

## 5. 오류 코드 (`ErrorCode.java` 추가분)

| 코드 | HTTP | 메시지 |
| --- | --- | --- |
| `SYNTHETIC_NOT_ALLOWED_FOR_REAL_ALERT` | `409` | 실제 경보에는 합성 참여자 경로를 투입할 수 없습니다. |
