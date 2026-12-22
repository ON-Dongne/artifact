# Data Model: 경보 공식 해제와 원자료 파기

**Feature**: 005-release-purge | **Date**: 2026-12-22 | **Plan**: [plan.md](./plan.md)

새 마이그레이션 한 파일(`db/migration/alert/V202612231000__release_purge.sql`)로 바꾼다. 003 마이그레이션(`V202612221000__public_alert_sync.sql`) 다음 번호다. 001, 003 마이그레이션 파일은 고치지 않는다.

## 1. 바뀌는 테이블

### alerts

| 열 | 바뀜 | 설명 |
| --- | --- | --- |
| `raw_message` | `NOT NULL` 해제, CHECK 교체 | `ACTIVE`이면 1~1000자, `RELEASED`이면 비어 있을 수 있다. `CHECK (status = 'RELEASED' OR raw_message IS NOT NULL)`, `CHECK (raw_message IS NULL OR char_length(raw_message) BETWEEN 1 AND 1000)` |
| `last_seen_addr`, `last_seen_lat`, `last_seen_lng` | 그대로(003에서 `NOT NULL` 해제됨) | 파기 때 비운다 |
| `region_name` | 그대로 | 파기 때 비운다 |
| `coord_precision` | 그대로(003) | 파기 때 `NONE`으로 바꾼다. 003 CHECK(`NONE`이면 좌표 없음)를 만족한다 |

- 파기 뒤 남는 값: `alert_id`, `source`, `is_seed`, `status`, `issued_at`, `released_at`, `issued_by`, `visibility`, `incident_id`, `msg_sn`, `safe182_id`, `miss_count`, `last_seen_in_source_at`, `expires_at`(research 4).
- `status`, `released_at`의 기존 CHECK(`RELEASED`면 `released_at` 있음)는 그대로 쓴다.

### missing_persons, appearances

- 열은 바꾸지 않는다. 경보 쪽 파기에서 해당 경보의 행을 지운다. `appearances`는 `ON DELETE CASCADE`로 함께 지워진다.

## 2. 새 테이블

### alert_releases

경보 한 건의 공식 해제 기록이자 감사 이력이다. 경보 원자료가 파기돼도 지우지 않는다(FR-020).

| 열 | 형 | 설명 |
| --- | --- | --- |
| `release_id` | `BIGINT` PK | |
| `alert_id` | `BIGINT NOT NULL` | `alerts` 외래 키, 유일(경보 하나에 한 건, FR-006) |
| `release_group_id` | `BIGINT NOT NULL` | 함께 해제된 경보 묶음 번호. 요청받은 경보의 `release_id`와 같다. 묶이지 않았으면 자기 `release_id` |
| `released_by` | `BIGINT NOT NULL` | 관리자 사용자 번호. auth 테이블에 외래 키를 걸지 않는다(001 `issued_by`와 같은 방식) |
| `reason` | `VARCHAR(20) NOT NULL` | `FOUND`, `SOURCE_CONFIRMED`, `ERROR_OR_TEST` |
| `source` | `VARCHAR(20) NOT NULL` | 해제 시점의 `alerts.source` 사본(`TEST`, `DISASTER_SMS`, `SAFE182`) |
| `is_test` | `BOOLEAN NOT NULL` | `source = 'TEST'` |
| `released_at` | `TIMESTAMPTZ NOT NULL` | `alerts.released_at`과 같은 값 |
| `purge_status` | `VARCHAR(20) NOT NULL` | `IN_PROGRESS`, `VERIFYING`, `RETRY_NEEDED`, `COMPLETED` |
| `next_attempt_at` | `TIMESTAMPTZ` | 스케줄러가 다음에 볼 시각. `COMPLETED`면 비운다 |
| `verify_after` | `TIMESTAMPTZ NOT NULL` | 확인 파기를 할 수 있는 가장 이른 시각(`released_at` + 30초) |
| `completed_at` | `TIMESTAMPTZ` | `COMPLETED`일 때만 |

- 인덱스: `alert_id` 유일, `(purge_status, next_attempt_at)`, `(released_at DESC)`.
- CHECK: `(purge_status = 'COMPLETED') = (completed_at IS NOT NULL)`.
- 실명, 가린 이름, 좌표, 원문, 장소, 사진 경로 열을 두지 않는다(FR-019).

### release_purge_steps

해제 한 건의 도메인별 파기 결과다.

| 열 | 형 | 설명 |
| --- | --- | --- |
| `release_id` | `BIGINT NOT NULL` | `alert_releases` 외래 키 |
| `domain` | `VARCHAR(10) NOT NULL` | `ALERT`, `SEARCH`, `DENSITY`, `REPORT` |
| `status` | `VARCHAR(10) NOT NULL` | `PENDING`, `DONE`, `FAILED` |
| `deleted_count` | `INTEGER NOT NULL DEFAULT 0` | 이 도메인에서 지운 건수의 누적 합(확인 파기 포함) |
| `detail` | `VARCHAR(200)` | 건수 내역(예: `trackPoints=12,sessions=2`). 숫자와 고정 이름만 |
| `attempts` | `SMALLINT NOT NULL DEFAULT 0` | |
| `last_attempt_at` | `TIMESTAMPTZ` | |
| `last_error` | `VARCHAR(80)` | 실패한 예외의 짧은 클래스 이름만. 메시지는 넣지 않는다. 재시도로 성공해도 비우지 않아 실패했던 도메인을 알 수 있다(T048) |

- PK `(release_id, domain)`. 해제마다 4행을 해제 확정 트랜잭션에서 만든다.

## 3. 상태 전이

### 경보 (`alerts.status`)

`ACTIVE` → `RELEASED` 한 방향뿐이다(FR-006). 003의 `visibility` 값과 상관없이 해제할 수 있다(`PENDING_REVIEW` 포함).

### 해제 (`alert_releases.purge_status`)

| 지금 | 일 | 다음 |
| --- | --- | --- |
| (없음) | 해제 확정 | `IN_PROGRESS` |
| `IN_PROGRESS`, `RETRY_NEEDED` | 실행한 단계가 모두 `DONE` | `VERIFYING` |
| `IN_PROGRESS`, `RETRY_NEEDED` | 한 단계 이상 `FAILED` | `RETRY_NEEDED`(`next_attempt_at` 늘림) |
| `VERIFYING` | `verify_after`가 지난 뒤 확인 파기, 지운 건수 합 0 | `COMPLETED` |
| `VERIFYING` | 확인 파기에서 지운 건수 합 > 0 | `VERIFYING`(다음 주기에 다시) |
| `VERIFYING` | 확인 파기 중 단계 실패 | `RETRY_NEEDED` |

`COMPLETED`에서는 더 바뀌지 않는다. 관리자의 다시 시도는 `RETRY_NEEDED`, `IN_PROGRESS`, `VERIFYING`에서만 받는다.

### 파기 단계 (`release_purge_steps.status`)

`PENDING` → `DONE` 또는 `FAILED`. `FAILED` → 재시도에서 `DONE` 또는 `FAILED`. 확인 파기는 `DONE` 단계를 다시 부르되 상태를 `DONE`으로 유지하고 건수만 더한다. 실패하면 `FAILED`로 바꾼다.

## 4. 화면에 보이는 파기 상태

| `purge_status` | 화면 문구 |
| --- | --- |
| `IN_PROGRESS` | 파기 진행 중 |
| `VERIFYING` | 파기 확인 중 |
| `RETRY_NEEDED` | 파기 재시도 필요(남은 도메인 표시) |
| `COMPLETED` | 해제 완료 |
