# Data Model: 발길 밀집도와 실시간 갱신, 목격 제보와 112 안내

**Feature**: `004-density-report` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## 공통 규칙

- **Cross-domain FK 금지**: `alerts`(`alert` 도메인)와 `users`(`auth` 도메인)에 대한 DB 외래 키(FK)를 두지 않는다. 경보 상태 및 출처 확인은 `AlertQueryService`로만 수행한다.
- **시각 타입**: 모든 시각 컬럼은 `TIMESTAMPTZ`로 저장하고 응답 시 KST(`+09:00`)로 직렬화한다.
- **Flyway 위치**:
  - `../backend/src/main/resources/db/migration/search/V202612211900__create_density_and_synthetic_tables.sql`
  - `../backend/src/main/resources/db/migration/report/V202612211910__create_reports_table.sql`
- **비식별 원칙**: `density_cells`와 공개 API에는 `participant_key`, `session_key`, 시각, 순서, 원경로를 두지 않는다.

---

## 1. `DensityCellVisit` (`density_cell_visits`, search 도메인)

세션 재조정(`reconcileRealSession` / `reconcileSyntheticSession`)과 참여자 중복 제거를 위한 내부 집계 원본 매핑 테이블. 공개 API로 절대 노출하지 않으며 경보 해제 시 전량 삭제된다.

- **저장 범위 규칙 (진행 중 위치 추적 방지)**:
  - `ACTIVE` 실제 수색 세션: `departedAt + 5m <= now` 및 최근 방문 고유 `3개` 셀 제외 규칙을 통과한 **공개 적격 셀만** 저장한다. 기존 저장 셀 집합과 새 적격 셀 집합이 동일하면(`oldCells.equals(newCells)`) DB 쓰기와 `DENSITY_UPDATED` 발행을 생략한다.
  - `COMPLETED` 실제 수색 세션 및 `SYNTHETIC` 세션: 모든 유효 셀을 즉시 저장한다.
- **스키마 마이그레이션 불필요**: 기존 `track_points`에 `recorded_at`이 이미 저장되어 있어 이탈 시각(`departedAt`)과 최근 방문 순서를 결정적으로 재평가할 수 있으므로 `density_cell_visits`나 `track_points`에 컬럼을 추가하지 않는다.

| Field (Entity.field) | Column | Type | Nullable | Constraints / Description |
| --- | --- | --- | --- | --- |
| `DensityCellVisit.alertId` | `alert_id` | `BIGINT` | NO | 논리 참조(`alerts`), FK 없음 |
| `DensityCellVisit.cellHash` | `cell_hash` | `CHAR(8)` | NO | Geohash precision 8 (`^[0-9bcdefghjkmnpqrstuvwxyz]{8}$`) |
| `DensityCellVisit.sessionKey` | `session_key` | `VARCHAR(40)` | NO | `S:{sessionId}`(실제) 또는 `SYN:{syntheticSessionId}`(합성) |
| `DensityCellVisit.participantKey` | `participant_key` | `VARCHAR(40)` | NO | `REAL:{userId}`(실제) 또는 `SYNTH:{n}`(합성) |
| `DensityCellVisit.sourceType` | `source_type` | `VARCHAR(16)` | NO | `CHECK (source_type IN ('REAL', 'SYNTHETIC'))` |
| `DensityCellVisit.updatedAt` | `updated_at` | `TIMESTAMPTZ` | NO | 마지막 재조정 시각 |

- **PK**: `(alert_id, cell_hash, session_key)` (세션 단위 재조정 시 중복 방지)
- **Indexes**:
  - `ix_density_cell_visits_alert_cell_participant` on `(alert_id, cell_hash, participant_key)` (서로 다른 참여자 수 `COUNT(DISTINCT participant_key)` 고속 집계)
  - `ix_density_cell_visits_alert_session` on `(alert_id, session_key)` (세션 재조정 시 기존 행 삭제)
  - `ix_density_cell_visits_alert_source` on `(alert_id, source_type)` (합성 데이터 전용 삭제 및 영향 셀 조회)

- **제약 조건 (`sourceType`)**:
  - `DensityCellVisit.sourceType`이 `REAL`이면 `sessionKey`는 `S:` 접두, `participantKey`는 `REAL:` 접두여야 한다.
  - `DensityCellVisit.sourceType`이 `SYNTHETIC`이면 `sessionKey`는 `SYN:` 접두, `participantKey`는 `SYNTH:` 접두여야 한다.
  - DB 체크 제약 `ck_density_cell_visits_source_prefix`: `((source_type = 'REAL' AND session_key LIKE 'S:%' AND participant_key LIKE 'REAL:%') OR (source_type = 'SYNTHETIC' AND session_key LIKE 'SYN:%' AND participant_key LIKE 'SYNTH:%'))`

---

## 2. `DensityCell` (`density_cells`, search 도메인)

공개 조회 및 지도 표시용 비식별 구체화 테이블. 참여자 수가 `0`인 셀은 저장하지 않는다. `density_cell_visits`에서만 집계하므로 `ACTIVE` 세션의 공개 적격 셀과 `COMPLETED`/`SYNTHETIC` 세션의 전체 유효 셀만 자연스럽게 반영된다.

| Field (Entity.field) | Column | Type | Nullable | Constraints / Description |
| --- | --- | --- | --- | --- |
| `DensityCell.alertId` | `alert_id` | `BIGINT` | NO | 논리 참조(`alerts`), FK 없음 |
| `DensityCell.cellHash` | `cell_hash` | `CHAR(8)` | NO | Geohash precision 8 (`^[0-9bcdefghjkmnpqrstuvwxyz]{8}$`) |
| `DensityCell.participantCount` | `participant_count` | `INTEGER` | NO | `CHECK (participant_count >= 1)` (서로 다른 참여자 수) |
| `DensityCell.level` | `level` | `SMALLINT` | NO | `CHECK (level IN (1, 2, 3))` (`1`: 1~2명, `2`: 3~4명, `3`: 5명 이상) |
| `DensityCell.updatedAt` | `updated_at` | `TIMESTAMPTZ` | NO | 셀 최종 갱신 시각 |

- **PK**: `(alert_id, cell_hash)`
- **Constraints**:
  - `ck_density_cells_level_match`: `((level = 1 AND participant_count BETWEEN 1 AND 2) OR (level = 2 AND participant_count BETWEEN 3 AND 4) OR (level = 3 AND participant_count >= 5))`
- **Index**: `ix_density_cells_alert_updated` on `(alert_id, updated_at DESC)`

---

## 3. `SyntheticSession` (`synthetic_sessions`, search 도메인)

`TEST` 경보 전용 합성 참여자 세션(C8). 실제 `search_sessions`와 완전히 분리된다.

| Field (Entity.field) | Column | Type | Nullable | Constraints / Description |
| --- | --- | --- | --- | --- |
| `SyntheticSession.id` | `synthetic_session_id` | `BIGINT` | NO | `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `SyntheticSession.alertId` | `alert_id` | `BIGINT` | NO | `TEST` 경보 논리 참조, FK 없음 |
| `SyntheticSession.participantNo` | `participant_no` | `INTEGER` | NO | `CHECK (participant_no >= 1)` (`SYNTH:{participantNo}` 생성 기준) |
| `SyntheticSession.batchId` | `batch_id` | `UUID` | NO | 동일 투입 요청 묶음 식별자 |
| `SyntheticSession.createdBy` | `created_by` | `BIGINT` | NO | 투입 실행 관리자 `userId` (FK 없음) |
| `SyntheticSession.createdAt` | `created_at` | `TIMESTAMPTZ` | NO | 생성 시각 |

- **Index**: `ix_synthetic_sessions_alert` on `(alert_id, synthetic_session_id)`

---

## 4. `SyntheticTrackPoint` (`synthetic_track_points`, search 도메인)

`SyntheticSession`의 합성 이동 경로 지점. `TrackEvaluator`로 검증된 유효 구간 번호(`segment_no`)를 저장하며 실제 `track_points`와 분리된다.

| Field (Entity.field) | Column | Type | Nullable | Constraints / Description |
| --- | --- | --- | --- | --- |
| `SyntheticTrackPoint.id` | `point_id` | `BIGINT` | NO | `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `SyntheticTrackPoint.syntheticSessionId` | `synthetic_session_id` | `BIGINT` | NO | FK -> `synthetic_sessions(synthetic_session_id) ON DELETE CASCADE` |
| `SyntheticTrackPoint.seq` | `seq` | `INTEGER` | NO | `CHECK (seq >= 1)` |
| `SyntheticTrackPoint.lat` | `lat` | `NUMERIC(9, 6)` | NO | `CHECK (lat BETWEEN -90 AND 90)` |
| `SyntheticTrackPoint.lng` | `lng` | `NUMERIC(9, 6)` | NO | `CHECK (lng BETWEEN -180 AND 180)` |
| `SyntheticTrackPoint.segmentNo` | `segment_no` | `INTEGER` | NO | `CHECK (segment_no >= 1)` |
| `SyntheticTrackPoint.recordedAt` | `recorded_at` | `TIMESTAMPTZ` | NO | 합성 시각 |

- **Unique**: `uk_synthetic_track_points_session_seq` on `(synthetic_session_id, seq)`

---

## 5. `Report` (`reports`, report 도메인)

시민 목격 제보 엔티티(F18, F20). 관리자만 열람 가능하며 경보 해제 시 DB 행과 첨부 사진 파일이 모두 영구 파기된다.

| Field (Entity.field) | Column | Type | Nullable | Constraints / Description |
| --- | --- | --- | --- | --- |
| `Report.id` | `report_id` | `BIGINT` | NO | `GENERATED ALWAYS AS IDENTITY PRIMARY KEY` |
| `Report.alertId` | `alert_id` | `BIGINT` | NO | 논리 참조(`alerts`), FK 없음 |
| `Report.reporterId` | `reporter_id` | `BIGINT` | NO | 제보 작성 시민 `userId` (FK 없음, 공개/비관리자 미노출) |
| `Report.lat` | `lat` | `NUMERIC(9, 6)` | NO | `CHECK (lat BETWEEN -90 AND 90)` (1회 목격 좌표) |
| `Report.lng` | `lng` | `NUMERIC(9, 6)` | NO | `CHECK (lng BETWEEN -180 AND 180)` (1회 목격 좌표) |
| `Report.seenAt` | `seen_at` | `TIMESTAMPTZ` | NO | 목격 시각 (클라이언트 입력 또는 서버 기본 현재 시각) |
| `Report.memo` | `memo` | `VARCHAR(1000)` | NO | `CHECK (char_length(btrim(memo)) >= 1)` (공백만 허용 안 함) |
| `Report.photoPath` | `photo_path` | `VARCHAR(255)` | YES | `${ondongne.upload-dir}` 기준 상대 경로 `reports/{alertId}/{uuid}.{ext}` |
| `Report.photoContentType` | `photo_content_type` | `VARCHAR(50)` | YES | `image/jpeg`, `image/png`, `image/webp` 중 하나 (사진 없을 때 `NULL`) |
| `Report.status` | `status` | `VARCHAR(20)` | NO | `CHECK (status IN ('UNHANDLED', 'FORWARDED', 'HIDDEN'))`, 기본값 `UNHANDLED` |
| `Report.handledBy` | `handled_by` | `BIGINT` | YES | 마지막 상태 변경 관리자 `userId` (`UNHANDLED`일 때 `NULL` 허용) |
| `Report.handledAt` | `handled_at` | `TIMESTAMPTZ` | YES | 마지막 상태 변경 시각 |
| `Report.createdAt` | `created_at` | `TIMESTAMPTZ` | NO | 제보 등록 시각 |

- **Constraints**:
  - `ck_reports_photo_meta`: `((photo_path IS NULL) = (photo_content_type IS NULL))`
  - `ck_reports_photo_type`: `(photo_content_type IS NULL OR photo_content_type IN ('image/jpeg', 'image/png', 'image/webp'))`
- **Indexes**:
  - `ix_reports_alert_created` on `(alert_id, created_at DESC, report_id DESC)` (관리자 경보별 최신순 조회)
  - `ix_reports_status` on `(status)` (전체 미처리 제보 수 `unhandledReports` 집계)

### `Report.status` 상태 전이 (Q3=A 양방향 되돌리기 허용)

```text
UNHANDLED  <-->  FORWARDED
    ^                ^
    |                |
    v                v
          HIDDEN
```

- 신규 생성: 항상 `UNHANDLED`
- 관리자 변경(`PATCH /api/admin/reports/{reportId}/status`): `UNHANDLED`, `FORWARDED`, `HIDDEN` 중 어느 상태로든 전이 가능
- `unhandledReports` 지표: `status = 'UNHANDLED'`인 행만 합산 (따라서 `HIDDEN -> UNHANDLED` 되돌리기 시 `unhandledReports`가 즉시 +1 반영됨)
- 상태 변경 시 `Report.handledBy`와 `Report.handledAt`을 갱신한다 (`UNHANDLED`로 되돌리면 `handledBy = NULL`, `handledAt = NULL`로 초기화).

---

## 6. 실시간 이벤트 모델 (비영속)

DB 테이블 없이 `AlertRealtimePublisher`를 통해 JSON 메시지로 발행한다. 상세 스키마는 [contracts/realtime.md](./contracts/realtime.md)를 참조한다.

| Event `type` | 대상 채널 | 주요 필드 | 비고 |
| --- | --- | --- | --- |
| `DENSITY_UPDATED` | `/ws/alerts/{alertId}`, `/ws/admin` | `alertId`, `updatedAt`, `cells` | `ACTIVE` 세션 적격 셀 집합 무변경 시 발행 생략 |
| `REPORT_UPDATED` | `/ws/admin` | `alertId`, `reportId`, `action`(`CREATED`/`STATUS_CHANGED`), `status`, `unhandledReports` | 관리자 전용 |
| `KPI_UPDATED` | `/ws/admin` | `alertId`(nullable), `activeSearchers`, `unhandledReports`, `updatedAt` | 관리자 전용 |
| `ALERT_RELEASED` | `/ws/alerts/{alertId}`, `/ws/admin` | `alertId`, `releasedAt` | 공식 해제 확정 시 발행 |
