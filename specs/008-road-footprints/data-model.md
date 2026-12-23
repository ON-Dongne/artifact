# Data Model: 골목길을 따라 보는 발길과 아직 안 간 길

**Feature**: `008-road-footprints` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

## 공통 규칙

- `alerts`, `users`에 외래 키를 두지 않는다. 경보 상태는 `AlertQueryService`로만 확인한다(004와 같음).
- 길 자료는 DB에 넣지 않는다. 파일로 두고 서버가 읽는다.
- 길 조각별 발길에는 좌표, 시각 순서, 원경로를 담지 않는다.

## 1. 길 조각 (`RoadPiece`, 파일)

경보와 관계없는 지도 자료다. 파기 대상이 아니다. 파일 모양은 [contracts/road-data.md](./contracts/road-data.md)에 있다.

| Field | Type | 설명 |
| --- | --- | --- |
| `RoadPiece.id` | String(40 이하) | `{OSM way id}-{순번}`. 같은 `roadVersion` 안에서만 뜻이 있다 |
| `RoadPiece.kind` | `ALLEY`, `OTHER`, `LINK` | `LINK`는 화면과 집계에 나오지 않는다 |
| `RoadPiece.nodeA`, `RoadPiece.nodeB` | String | 양 끝. 같은 값이면 이어진 길이다 |
| `RoadPiece.streetId` | long | 같은 길인지 볼 때 쓰는 OSM way id |
| `RoadPiece.representativeId` | String 또는 null | 겹친 길이면 대신 세는 조각의 `id`. `LINK`에만 있다 |
| `RoadPiece.path` | `[[lat, lng], ...]` | 소수 5자리, 두 점 이상 |

- 길이는 `20m` 이하다. 소수 5자리는 약 1m라 화면에 충분하다.
- `roadVersion`은 `{추출본 날짜}-{변환 규칙 번호}`다. 예: `20261223-1`

## 2. `RoadFootprintVisit` (`road_footprint_visits`, search 도메인, 새 테이블)

수색 하나가 지나간 길 조각 또는 길 밖 칸. 내부 전용이고 공개 응답에 행 그대로 나가지 않는다. 경보가 해제되면 모두 지운다.

| Entity.field | Column | Type | Nullable | 설명 |
| --- | --- | --- | --- | --- |
| `RoadFootprintVisit.alertId` | `alert_id` | `BIGINT` | NO | 논리 참조 |
| `RoadFootprintVisit.unitType` | `unit_type` | `VARCHAR(8)` | NO | `ROAD`(길 조각) 또는 `CELL`(길 밖 칸. 화면에서는 연한 띠로 잇는다) |
| `RoadFootprintVisit.unitKey` | `unit_key` | `VARCHAR(40)` | NO | `ROAD`면 조각 `id`, `CELL`이면 Geohash-8 |
| `RoadFootprintVisit.sessionKey` | `session_key` | `VARCHAR(40)` | NO | `S:{sessionId}` 또는 `SYN:{syntheticSessionId}` |
| `RoadFootprintVisit.participantKey` | `participant_key` | `VARCHAR(40)` | NO | `REAL:{userId}` 또는 `SYNTH:{n}` |
| `RoadFootprintVisit.sourceType` | `source_type` | `VARCHAR(16)` | NO | `REAL` 또는 `SYNTHETIC` |
| `RoadFootprintVisit.roadVersion` | `road_version` | `VARCHAR(20)` | NO | 맞출 때 쓴 길 자료 |
| `RoadFootprintVisit.updatedAt` | `updated_at` | `TIMESTAMPTZ` | NO | 마지막으로 바꿔 넣은 시각 |

- **PK**: `(alert_id, unit_type, unit_key, session_key)`
- **Check**: `unit_type`과 `source_type`의 값, `CELL`이면 `unit_key`가 Geohash-8 모양, `source_type`과 키 접두가 맞는지(`density_cell_visits`와 같은 규칙)
- **Index**: `(alert_id, session_key)`는 바꿔 넣기, `(alert_id, source_type)`은 합성 자료만 지우기에 쓴다. 인원 집계는 PK 앞부분을 쓴다.
- **Migration**: `../backend/src/main/resources/db/migration/search/V{구현 시각}__create_road_footprint_visits.sql`. 지금 마지막 번호 `V202612231100`보다 뒤여야 한다.

### 저장 규칙

- 공개해도 되는 것만 저장한다. 004 공개 지연과 시작, 끝 가림을 통과하지 못한 구간은 행이 아예 없다.
- 확실하지 않은 기록도 행이 없다. "확실하지 않음" 상태를 저장하지 않는다.
- `LINK` 조각은 저장하지 않는다. `representativeId`가 있으면 그 조각으로 저장한다.
- 한 수색의 새 결과가 저장된 것과 같으면 아무것도 쓰지 않는다.
- 서버에 길 자료가 하나도 없으면 행을 만들지 않는다. `RoadFootprintVisit.roadVersion`은 비워 둘 수 없다.

### 인원 단계

`COUNT(DISTINCT participant_key)`로 세고 004와 같은 구간을 쓴다. 1~2명은 `1`, 3~4명은 `2`, 5명 이상은 `3`이다. 현재 `roadVersion`과 다른 행은 세지 않는다.

## 3. 기존 테이블이 달라지는 것

| 대상 | 달라지는 것 |
| --- | --- |
| `density_cell_visits`, `density_cells` | 컬럼은 그대로다. 종료된 수색과 합성 경로도 시작과 끝 약 `50m`를 빼고 저장한다(research 4). 배포 뒤 진행 중 경보는 다시 계산한다 |
| `track_points`, `synthetic_track_points` | 변경 없음 |
| `DensityPurgeResult` | `deletedRoadVisits`를 더한다. 005 `DENSITY` 단계의 건수와 내역에도 더해진다 |

## 4. 안 간 길 범위 (저장하지 않음)

| 값 | 기본 | 어디서 쓰나 |
| --- | ---: | --- |
| 점선을 그리는 반경 | `500m` | 서버. 마지막 목격 지점에서 조각 가운데까지의 직선 거리 |
| 진한 점선, 목격 지점 기준 | `200m` | 화면. `ALLEY`만 |
| 진한 점선, 내 위치 기준 | `130m` | 수색 중 화면. `ALLEY`만 |

`coordPrecision`이 `EXACT`일 때만 범위가 있다. `REGION`과 `NONE`에는 점선이 없다.

## 5. 상태 변화

```text
수색 중 위치 도착 ─→ 002 거르기 ─→ 004 공개 칸 고르기 + 시작과 끝 가림 ─→ 길에 맞추기 ─→ 바꿔 넣기 ─→ DENSITY_UPDATED
30초 스윕, 수색 종료, 합성 투입도 같은 길을 지난다.
경보 해제 ─→ SearchDensityPurgeService ─→ 이 경보의 행 0건, 늦은 반영은 isActive 재확인에서 버림
길 자료 교체 ─→ 서버 시작 ─→ road_version이 다른 진행 중 경보 다시 계산
```
