# Data Model: 002 시민 수색 참여와 이동 경로 기록

**소유 도메인**: `auth`, `search` (B) · **DB**: PostgreSQL 16 · **마이그레이션**: `db/migration/auth/`, `db/migration/search/` ([research 1-1, 1-2](./research.md#1-c1-백엔드-뼈대-계승과-도메인-경계))

이 문서는 `002`가 소유·생성하는 `auth`(`users`)와 `search`(`search_sessions`, `track_points`) 테이블만 다룬다. 격자 시절 ERD(`02_design/erd.md`)의 `ZONES`와 `SEARCH_SESSIONS.zone_id`는 폐기해 만들지 않으며, `004`의 밀집도 집계 테이블은 `004` plan에서 더한다. `search_sessions`에는 실종자 이름·목격 장소 등 식별 정보 열을 두지 않는다([research 4-3](./research.md#4-3-마이-화면-식별-정보-무無저장-설계-fr-023-fr-024)).

```mermaid
erDiagram
    USERS {
        BIGINT user_id PK
        VARCHAR provider "KAKAO, DEMO"
        VARCHAR provider_user_id
        VARCHAR nickname
        VARCHAR role "USER, ADMIN"
        TIMESTAMPTZ created_at
    }
    SEARCH_SESSIONS ||--o{ TRACK_POINTS : "경로 지점"
    SEARCH_SESSIONS {
        BIGINT session_id PK
        BIGINT alert_id "FK 없음 (alert.alerts)"
        BIGINT user_id "FK 없음 (auth.users)"
        VARCHAR status "ACTIVE, COMPLETED, PURGED"
        TIMESTAMPTZ started_at
        TIMESTAMPTZ ended_at "ACTIVE일 때만 NULL"
        TIMESTAMPTZ purged_at "PURGED일 때만 NOT NULL"
        INTEGER distance_m ">= 0"
        INTEGER valid_point_count ">= 0"
    }
    TRACK_POINTS {
        BIGINT point_id PK
        BIGINT session_id FK "ON DELETE CASCADE"
        INTEGER client_seq "단말 순번 >= 1"
        NUMERIC lat "NUMERIC(9,6)"
        NUMERIC lng "NUMERIC(9,6)"
        NUMERIC accuracy_m "NUMERIC(6,2) >= 0"
        TIMESTAMPTZ recorded_at
        VARCHAR filter_status "ACCEPTED, REJECTED_ACCURACY, REJECTED_SPEED"
        INTEGER segment_no "ACCEPTED일 때만 >= 1"
        TIMESTAMPTZ created_at
    }
```

## 사용자 `users` (`db/migration/auth/`)

| 열 | 형식 | 필수 | 규칙 | 근거 |
| --- | --- | --- | --- | --- |
| `user_id` | BIGINT IDENTITY | ✓ | PK. JWT `sub` 및 `alerts.issued_by`·`search_sessions.user_id` 식별자 | [001 research 7절](../001-alert-appearance/research.md#7-b-소유-항목의-임시-가정), FR-005 |
| `provider` | VARCHAR(20) | ✓ | `KAKAO`, `DEMO` 중 하나 | FR-002, FR-004 |
| `provider_user_id` | VARCHAR(100) | ✓ | 카카오 회원번호 문자열 또는 `demo-user-1`·`demo-user-2`·`demo-admin-1` | FR-004 |
| `nickname` | VARCHAR(40) | ✓ | 마이·헤더 표시 이름(실명 저장 불필요, 없으면 `"이웃"`) | FR-023, FR-025 |
| `role` | VARCHAR(20) | ✓ | `USER`, `ADMIN` 중 하나 | FR-005, T-5 |
| `created_at` | TIMESTAMPTZ | ✓ | 최초 가입 시각 | ERD |

- 유니크·CHECK 제약:
  - `uk_users_provider_id UNIQUE (provider, provider_user_id)`
  - `ck_users_provider CHECK (provider IN ('KAKAO', 'DEMO'))`
  - `ck_users_role CHECK (role IN ('USER', 'ADMIN'))`
- 추가 기능(F22)인 `alert_radius_km`, `home_lat`, `home_lng`는 MVP 범위 밖이므로 `002` 테이블에 포함하지 않는다([spec Assumptions](./spec.md#assumptions)).

## 수색 세션 `search_sessions` (`db/migration/search/`)

| 열 | 형식 | 필수 | 규칙 | 근거 |
| --- | --- | --- | --- | --- |
| `session_id` | BIGINT IDENTITY | ✓ | PK | ERD |
| `alert_id` | BIGINT | ✓ | 대상 경보 ID. `alerts` 테이블에 외래 키를 걸지 않고 `AlertQueryService.isActive`로 확인한다 | 기능 분담 3장, FR-012 |
| `user_id` | BIGINT | ✓ | 수색 참여자 ID. `users` 테이블에 외래 키를 걸지 않는다 | 기능 분담 3장, FR-011 |
| `status` | VARCHAR(20) | ✓ | `ACTIVE`, `COMPLETED`, `PURGED` 중 하나 | FR-011, FR-019, FR-022 |
| `started_at` | TIMESTAMPTZ | ✓ | 수색 시작 시각. 경과 시간과 마이 목록 정렬 기준 | FR-014, FR-023 |
| `ended_at` | TIMESTAMPTZ | | `ACTIVE`일 때는 반드시 `NULL`, `COMPLETED`·`PURGED`일 때는 반드시 `NOT NULL` (`(status = 'ACTIVE') = (ended_at IS NULL)`) | FR-019, FR-022 |
| `purged_at` | TIMESTAMPTZ | | `PURGED`일 때만 값 (`(status = 'PURGED') = (purged_at IS NOT NULL)`) | FR-022, T-4 |
| `distance_m` | INTEGER | ✓ | 기본값 `0`, `>= 0`. 유효 구간 내 이동 거리의 반올림 합(단절 구간 직선 거리 제외) | FR-013, FR-017, FR-023 |
| `valid_point_count` | INTEGER | ✓ | 기본값 `0`, `>= 0`. `filter_status = 'ACCEPTED'`인 점 수 | FR-014, FR-017 |

- **인덱스와 CHECK 제약**:
  - `ck_search_sessions_status`: `CHECK (status IN ('ACTIVE', 'COMPLETED', 'PURGED'))`
  - `ck_search_sessions_ended_at`: `CHECK ((status = 'ACTIVE') = (ended_at IS NULL))`
  - `ck_search_sessions_purged_at`: `CHECK ((status = 'PURGED') = (purged_at IS NOT NULL))`
  - `ck_search_sessions_distance`: `CHECK (distance_m >= 0)`
  - `ck_search_sessions_valid_points`: `CHECK (valid_point_count >= 0)`
  - `uq_search_sessions_active_user`: `CREATE UNIQUE INDEX uq_search_sessions_active_user ON search_sessions (user_id) WHERE status = 'ACTIVE'` — 한 시민의 전역 동시 1수색 불변식 보장(FR-011, T-2).
  - `ix_search_sessions_user_started`: `(user_id, started_at DESC)` — 마이 누적·목록 조회(`GET /api/users/me/searches`)용.
  - `ix_search_sessions_alert_status`: `(alert_id, status)` — 경보별 파기(`purgeByAlertId`) 및 진행 세션 정리용.
- **비식별 원칙**: 실종자 가린 이름·성별·나이·실종 장소·원문 컬럼을 일절 두지 않는다. 따라서 경보가 해제되면 `alert_id` 노출만 끊어도(`displayStatus = "PURGED"`, `alertId = null`) 어떤 식별 정보도 복원될 수 없다(FR-024).

## 이동 경로 지점 `track_points` (`db/migration/search/`)

| 열 | 형식 | 필수 | 규칙 | 근거 |
| --- | --- | --- | --- | --- |
| `point_id` | BIGINT IDENTITY | ✓ | PK | ERD |
| `session_id` | BIGINT | ✓ | FK → `search_sessions(session_id) ON DELETE CASCADE` | FR-022 |
| `client_seq` | INTEGER | ✓ | 단말이 세션 내 1부터 단조 증가 부여(`>= 1`). 재전송 중복 제거·동일 시각 Tie-breaker 기준 | FR-015, FR-016 |
| `lat`, `lng` | NUMERIC(9,6) | ✓ | 위도 `-90..90`, 경도 `-180..180`. 응답(종료 후·마이)·로그에 노출 금지 | FR-019, FR-025 |
| `accuracy_m` | NUMERIC(6,2) | ✓ | GPS 오차 반경(m), `>= 0`. `50.00` 초과 시 `REJECTED_ACCURACY` | FR-017 |
| `recorded_at` | TIMESTAMPTZ | ✓ | 단말 위치 수집 시각. 모든 정렬·구간 분리·속도 계산 기준 | FR-016, FR-017 |
| `filter_status` | VARCHAR(25) | ✓ | `ACCEPTED`, `REJECTED_ACCURACY`, `REJECTED_SPEED` 중 하나 | FR-017, T-3 |
| `segment_no` | INTEGER | | `ACCEPTED`일 때만 `NOT NULL`이며 `>= 1`. `60초` 이상 단절 시 `1`씩 증가 (`(filter_status = 'ACCEPTED') = (segment_no IS NOT NULL AND segment_no >= 1)`) | FR-017, FR-018 |
| `created_at` | TIMESTAMPTZ | ✓ | 서버 저장 시각 | |

- **인덱스와 CHECK 제약**:
  - `ck_track_points_client_seq`: `CHECK (client_seq >= 1)`
  - `ck_track_points_lat`: `CHECK (lat BETWEEN -90 AND 90)`, `ck_track_points_lng`: `CHECK (lng BETWEEN -180 AND 180)`
  - `ck_track_points_accuracy`: `CHECK (accuracy_m >= 0)`
  - `ck_track_points_filter_status`: `CHECK (filter_status IN ('ACCEPTED', 'REJECTED_ACCURACY', 'REJECTED_SPEED'))`
  - `ck_track_points_segment_no`: `CHECK ((filter_status = 'ACCEPTED') = (segment_no IS NOT NULL AND segment_no >= 1))`
  - `uk_track_points_session_seq`: `UNIQUE (session_id, client_seq)` — 통신 단절 재전송 시 동일 위치 중복 저장 방지(FR-015, T-3).
  - `ix_track_points_session_order`: `(session_id, recorded_at ASC, client_seq ASC)` — 지연 도착 재평가 및 구간별 폴리라인 조회(`segment_no`, `recorded_at`)용.
- **오프라인 판정**: `REJECTED_*` 행은 DB에 `filter_status`로 기록해 두어 나중에 더 이른 `recorded_at`의 지연 점이 도착하더라도(`FR-016`) 전체 순서 기준으로 일관되게 재평가한다. (이후 경보 해제 시 세션의 모든 `track_points` 행을 전량 `DELETE` 한다.)

## 상태 전이

### 수색 세션 `search_sessions`

```text
수색 시작 ──▶ ACTIVE ──(사용자가 수색 종료 / PATCH finish)──────────▶ COMPLETED
                │                                                       │
                └──(경보 해제 파기 / purgeByAlertId 또는 지연 자가 정리)┴──▶ PURGED
```

- `COMPLETED`와 `PURGED`는 모두 최종 종료 상태이며 되돌리지 않는다(`ended_at IS NOT NULL`이므로 `uq_search_sessions_active_user`에서 즉시 해제된다).
- `COMPLETED` 상태가 되면 추가 `POST /tracks`는 `409 SESSION_ENDED`로 차단되고, 개별 원경로 조회(`GET /searches/{id}`)도 `409 SESSION_ENDED`로 차단된다(FR-019).
- `PURGED` 전환 시(`SearchPurgeService.purgeByAlertId`) 해당 경보의 `track_points`는 **0건**이 되어야 하며, 마이 조회는 참여 일시·소요 시간·이동 거리와 `"PURGED"`(`"동선 파기됨"`)만 반환한다(FR-022, FR-024, T-4).

### 이동 경로 지점 판정 (`TrackEvaluator`)

`(recorded_at ASC, client_seq ASC)` 정렬 순서로 각 점을 순회하며 밀리초 정밀도(`Δt_ms`, `Δt = Δt_ms / 1000.0`) 기준으로 판정한다(FR-017):

1. `accuracy_m > 50.0` → `REJECTED_ACCURACY`, `segment_no = NULL` (직전 유효점 변경 안 함)
2. 첫 유효점이면 `segment_no = 1`, `ACCEPTED`
3. 직전 유효점 대비 `Δt_ms >= 60_000` (60초 이상) → **속도 검사·직선 거리 합산 없이** `segment_no = currentSegment + 1`, `ACCEPTED`
4. `0 <= Δt_ms < 60_000`에서 동일 시각(`Δt_ms == 0`)인데 좌표가 달라 거리 `> 0`이거나 `Δt > 0`이고 이동 속도 `> 15.0 m/s` → `REJECTED_SPEED`, `segment_no = NULL` (직전 유효점 유지; 동일 시각·동일 좌표는 거리 0m로 수용)
5. 그 외 → `ACCEPTED`, `segment_no = currentSegment`, 직전 유효점과의 하버사인 거리를 누적 합산

## 검증 규칙 요약

| 대상 | 규칙 | 요구사항 |
| --- | --- | --- |
| 수색 시작·복구·저장·종료 | 대상 경보가 `AlertQueryService.isActive(alertId) == true`여야 한다 | FR-012, T-4 |
| 동시 수색 제한 | 사용자당 `status = 'ACTIVE'` 행은 최대 1개다(전역 1인 1수색) | FR-011, T-2 |
| 위치 묶음 요청 | `points`는 1~100개. `clientSeq >= 1`, `lat` -90..90, `lng` -180..180, `accuracyM >= 0`, `recordedAt` 필수 | FR-015, T-3 |
| 세션 소유권 | 모든 수색 API(`GET /active`, `GET /{id}`, `POST /tracks`, `PATCH /finish`)는 `session.userId == currentUserId`여야 한다 | FR-011, T-1 |
| 원기록 파기 | `PURGED` 전환과 동시에 `track_points` 전량 삭제, `search_sessions`에 실종자·장소 식별 정보 0건 | FR-022, FR-024 |
