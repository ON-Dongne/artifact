# ON동네 ERD

```mermaid
erDiagram
    PUSH_DEVICES ||--o{ PUSH_DELIVERIES : "보낼 알림"
    ALERTS ||--o| PUSH_ALERTS : "발송 요약"
    PUSH_ALERTS ||--o{ PUSH_DELIVERIES : "휴대폰별"
    USERS ||--o{ NOTIFICATIONS : "수신 (추가)"
    USERS ||--o{ SEARCH_SESSIONS : "참여"
    USERS ||--o{ REPORTS : "제보"
    ALERTS ||--o| MISSING_PERSONS : "대상 (해제 시 삭제)"
    MISSING_PERSONS ||--|| APPEARANCES : "착의"
    ALERTS ||--o{ REPORTS : "제보"
    ALERTS ||--o{ SEARCH_SESSIONS : "수색"
    INCIDENTS ||--o{ ALERTS : "같은 사건"
    ALERTS ||--o| ALERT_RELEASES : "해제"
    ALERT_RELEASES ||--|{ RELEASE_PURGE_STEPS : "도메인별 파기"
    SOURCE_STATES ||--o{ SYNC_CALLS : "호출 기록"
    ALERTS ||--o{ DENSITY_CELL_VISITS : "구간 방문"
    ALERTS ||--o{ DENSITY_CELLS : "밀집도"
    ALERTS ||--o{ ROAD_FOOTPRINT_VISITS : "골목길 방문"
    ALERTS ||--o{ SYNTHETIC_SESSIONS : "합성 (TEST)"
    SYNTHETIC_SESSIONS ||--o{ SYNTHETIC_TRACK_POINTS : "합성 경로"
    ALERTS ||--o{ NOTIFICATIONS : "발송 (추가)"
    SEARCH_SESSIONS ||--o{ TRACK_POINTS : "경로"

    USERS {
        BIGINT user_id PK
        VARCHAR provider "KAKAO, DEMO"
        VARCHAR provider_user_id
        VARCHAR nickname
        VARCHAR role "USER, ADMIN"
        TIMESTAMPTZ created_at
    }
    PUSH_DEVICES {
        BIGINT device_id PK
        CHAR endpoint_hash UK "알림 주소의 SHA-256"
        VARCHAR endpoint
        VARCHAR p256dh
        VARCHAR auth
        CHAR region_code "법정동, 읍, 면"
        VARCHAR region_name
        NUMERIC region_lat "동의 대표 지점"
        NUMERIC region_lng "동의 대표 지점"
        SMALLINT radius_km "1, 2, 3, 5"
        BOOLEAN demo_device "TEST 알림을 받을 휴대폰"
        TIMESTAMPTZ region_set_at
    }
    PUSH_ALERTS {
        BIGINT alert_id PK "FK 없음"
        BOOLEAN is_test
        TIMESTAMPTZ first_seen_at
        TIMESTAMPTZ targeted_at
        INTEGER sent_count
        INTEGER failed_count
        INTEGER released_sent_count
        INTEGER released_failed_count
    }
    PUSH_DELIVERIES {
        BIGINT device_id PK, FK
        BIGINT alert_id PK "FK 없음"
        VARCHAR topic
        BOOLEAN with_person
        VARCHAR reached "NO, MAYBE, YES"
        BOOLEAN hidden_done
        VARCHAR pending "ALERT, HIDDEN, RELEASED"
        SMALLINT attempts
        TIMESTAMPTZ next_attempt_at
        TIMESTAMPTZ give_up_at
    }
    ALERTS {
        BIGINT alert_id PK
        VARCHAR msg_sn "재난문자 일련번호, source와 함께 유일"
        VARCHAR safe182_id "안전Dream ID, source와 함께 유일"
        VARCHAR source "TEST, DISASTER_SMS, SAFE182"
        BOOLEAN is_seed
        VARCHAR status "ACTIVE, RELEASED"
        VARCHAR region_name
        VARCHAR last_seen_addr "NULL 가능"
        NUMERIC last_seen_lat "NULL 가능"
        NUMERIC last_seen_lng "NULL 가능"
        TEXT raw_message "RELEASED면 NULL 가능"
        TIMESTAMPTZ issued_at
        TIMESTAMPTZ released_at
        BIGINT issued_by "FK 없음"
        VARCHAR visibility "PUBLIC, PENDING_REVIEW, HIDDEN_MISSING, HIDDEN_EXPIRED"
        VARCHAR coord_precision "EXACT, REGION, NONE"
        SMALLINT miss_count "안전Dream 연속 누락"
        TIMESTAMPTZ last_seen_in_source_at
        TIMESTAMPTZ expires_at "표시 기한"
        BIGINT incident_id FK
    }
    MISSING_PERSONS {
        BIGINT person_id PK
        BIGINT alert_id FK "UK"
        TIMESTAMPTZ missing_at "모르면 NULL"
        VARCHAR name_masked
        VARCHAR gender "M, F"
        SMALLINT age
        VARCHAR photo_path
    }
    APPEARANCES {
        BIGINT appearance_id PK
        BIGINT person_id FK "UK"
        VARCHAR extract_status "PENDING, SUCCESS, FAILED"
        SMALLINT height_cm
        VARCHAR body_type_text
        VARCHAR body_type_level "THIN, AVERAGE, HEAVY"
        VARCHAR top
        VARCHAR top_color_key
        VARCHAR bottom
        VARCHAR bottom_color_key
        VARCHAR shoes
        VARCHAR shoes_color_key
        VARCHAR features
        VARCHAR rejected_fields
        VARCHAR model
        TIMESTAMPTZ extracted_at
    }
    APP_META {
        VARCHAR meta_key PK
        VARCHAR meta_value
        TIMESTAMPTZ updated_at
    }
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
    REPORTS {
        BIGINT report_id PK
        BIGINT alert_id "FK 없음 (alert.alerts)"
        BIGINT reporter_id "FK 없음 (auth.users)"
        NUMERIC lat "NUMERIC(9,6)"
        NUMERIC lng "NUMERIC(9,6)"
        TIMESTAMPTZ seen_at
        VARCHAR memo "1~1000자"
        VARCHAR photo_path
        VARCHAR photo_content_type "image/jpeg, image/png, image/webp"
        VARCHAR status "UNHANDLED, FORWARDED, HIDDEN"
        BIGINT handled_by "FK 없음"
        TIMESTAMPTZ handled_at
        TIMESTAMPTZ created_at
    }
    DENSITY_CELL_VISITS {
        BIGINT alert_id PK "FK 없음"
        CHAR cell_hash PK "Geohash 8자리"
        VARCHAR session_key PK
        VARCHAR participant_key
        VARCHAR source_type "REAL, SYNTHETIC"
        TIMESTAMPTZ updated_at
    }
    DENSITY_CELLS {
        BIGINT alert_id PK "FK 없음"
        CHAR cell_hash PK "Geohash 8자리"
        INTEGER participant_count ">= 1"
        SMALLINT level "1 (1~2명), 2 (3~4명), 3 (5명 이상)"
        TIMESTAMPTZ updated_at
    }
    ROAD_FOOTPRINT_VISITS {
        BIGINT alert_id PK "FK 없음"
        VARCHAR unit_type PK "ROAD (길 조각), CELL (길 밖 칸)"
        VARCHAR unit_key PK "ROAD면 길 조각 ID, CELL이면 Geohash 8자리"
        VARCHAR session_key PK
        VARCHAR participant_key
        VARCHAR source_type "REAL, SYNTHETIC"
        VARCHAR road_version "맞출 때 쓴 길 자료"
        TIMESTAMPTZ updated_at
    }
    SYNTHETIC_SESSIONS {
        BIGINT synthetic_session_id PK
        BIGINT alert_id "TEST 경보, FK 없음"
        INTEGER participant_no
        UUID batch_id
        BIGINT created_by "FK 없음"
        TIMESTAMPTZ created_at
    }
    SYNTHETIC_TRACK_POINTS {
        BIGINT point_id PK
        BIGINT synthetic_session_id FK "ON DELETE CASCADE"
        INTEGER seq
        NUMERIC lat "NUMERIC(9,6)"
        NUMERIC lng "NUMERIC(9,6)"
        INTEGER segment_no
        TIMESTAMPTZ recorded_at
    }
    INCIDENTS {
        BIGINT incident_id PK
        VARCHAR linked_by "AUTO, ADMIN"
        BIGINT linked_admin_id "FK 없음"
        TIMESTAMPTZ created_at
    }
    SOURCE_STATES {
        VARCHAR source PK "DISASTER_SMS, SAFE182"
        BOOLEAN verified
        TIMESTAMPTZ verified_at
        BIGINT verified_by
        VARCHAR unverified_reason "KEY_PENDING, KEY_INVALID, SOURCE_DOWN, NO_DATA_YET, MAPPING_WRONG"
        TIMESTAMPTZ last_call_at
        VARCHAR last_result
        TIMESTAMPTZ last_success_at
        SMALLINT consecutive_failures
    }
    SYNC_CALLS {
        BIGINT call_id PK
        VARCHAR source "FK 없음"
        TIMESTAMPTZ started_at
        TIMESTAMPTZ finished_at
        VARCHAR result "OK, OK_EMPTY, HTTP_ERROR, TIMEOUT, PARSE_ERROR, RATE_LIMITED, SKIPPED_NO_KEY"
        VARCHAR source_code
        INT received_count
        INT matched_count
        INT created_count
        INT updated_count
        INT skipped_released_count
        INT missed_count
        INT skipped_invalid_count
    }
    ALERT_RELEASES {
        BIGINT release_id PK
        BIGINT alert_id FK "UK"
        BIGINT release_group_id "함께 해제된 묶음"
        BIGINT released_by "FK 없음"
        VARCHAR reason "FOUND, SOURCE_CONFIRMED, ERROR_OR_TEST"
        VARCHAR source
        BOOLEAN is_test
        TIMESTAMPTZ released_at
        VARCHAR purge_status "IN_PROGRESS, VERIFYING, RETRY_NEEDED, COMPLETED"
        TIMESTAMPTZ next_attempt_at
        TIMESTAMPTZ verify_after
        TIMESTAMPTZ completed_at
    }
    RELEASE_PURGE_STEPS {
        BIGINT release_id PK, FK
        VARCHAR domain PK "ALERT, SEARCH, DENSITY, REPORT"
        VARCHAR status "PENDING, DONE, FAILED"
        INTEGER deleted_count
        VARCHAR detail
        SMALLINT attempts
        TIMESTAMPTZ last_attempt_at
        VARCHAR last_error
    }
```

> alert 도메인의 ALERTS, MISSING_PERSONS, APPEARANCES, APP_META는 [001 data-model](../specs/001-alert-appearance/data-model.md)의 이름과 타입(PostgreSQL 16)을 따른다. 격자 시절의 ZONES와 SEARCH_SESSIONS.zone_id는 삭제했다. 도메인이 다른 테이블 사이의 선은 논리 참조이고 FK는 없다.

> 002 확정 (B) - USERS, SEARCH_SESSIONS, TRACK_POINTS 상세 제약은 [002 data-model](../specs/002-search-tracking/data-model.md) 참고 (도메인 간 FK 없음)

> 007 확정 - 알림은 회원이 아니라 휴대폰마다 등록하므로 USERS와 잇지 않는다. 자세한 규칙은 [007 data-model](../specs/007-neighborhood-alerts/data-model.md) 참고

> 003~005 확정 - 수집·사건은 [003 data-model](../specs/003-public-alert-sync/data-model.md), 제보·밀집도는 [004 data-model](../specs/004-density-report/data-model.md), 해제·파기 기록은 [005 data-model](../specs/005-release-purge/data-model.md) 참고

> 008 반영 - 골목길 발길(ROAD_FOOTPRINT_VISITS)은 [008 data-model](../specs/008-road-footprints/data-model.md) 참고. 길 자료 자체는 DB에 넣지 않고 서버가 파일로 읽는다

---

## 테이블 설명

| 테이블             | 설명                                     | 관련 요구사항       |
| ------------------ | ---------------------------------------- | ------------------- |
| USERS              | 회원 (KAKAO, DEMO 계정) 및 역할 (USER, ADMIN) | MEM-01 |
| PUSH_DEVICES       | 알림을 켠 휴대폰과 고른 동네, 거리. 끄면 바로 지운다 | MEM-02, NTF-01 |
| PUSH_ALERTS        | 경보마다 보낸 대수와 실패한 대수         | NTF-01              |
| PUSH_DELIVERIES    | 휴대폰마다 보낼 알림. 해제 알림을 보내면 지운다 | NTF-01       |
| ALERTS             | 실종경보 (001 모의 TEST, 003 실제 수집)  | ALT-01~05           |
| MISSING_PERSONS    | 실종자 정보 (경보 1건에 1명)             | ALT-02, MIS-01      |
| APPEARANCES        | LLM이 추출하고 원문 대조를 거친 인상착의 | AI-01, AI-02, AI-03 |
| APP_META           | 시드 경보 최초 생성 기록                 | ALT-03              |
| SEARCH_SESSIONS    | 수색 참여 세션 (식별 정보 미저장, 1인 1활성) | SRC-04, MEM-04 |
| TRACK_POINTS       | 수색 중 이동 경로 지점 (중복 방지, 정합성 판정, 해제 시 전량 삭제) | SRC-05, PRV-02 |
| REPORTS            | 목격 제보                                | RPT-01, ADM-02      |
| DENSITY_CELL_VISITS | 수색별로 지나간 구간 (집계용)            | SRC-07              |
| DENSITY_CELLS      | 구간별 서로 다른 참여자 수와 단계        | SRC-07              |
| ROAD_FOOTPRINT_VISITS | 수색별로 지나간 길 조각과 길 밖 칸 (집계용, 좌표와 지나간 시각은 담지 않음) | SRC-07 |
| SYNTHETIC_SESSIONS | TEST 경보용 합성 참여자                  | SRC-07              |
| SYNTHETIC_TRACK_POINTS | 합성 참여자의 경로 지점                  | SRC-07              |
| INCIDENTS          | 두 출처의 경보를 묶은 같은 사건          | ADM-03              |
| SOURCE_STATES      | 출처별 검증 여부와 마지막 호출 상태      | ALT-01, ALT-02, ADM-03 |
| SYNC_CALLS         | 출처 호출 기록 (비식별, 30일 보관)       | ALT-01, ALT-02      |
| ALERT_RELEASES     | 공식 해제 이력 (개인정보 없음, 파기 뒤에도 보관) | ALT-04, PRV-01      |
| RELEASE_PURGE_STEPS | 해제별 도메인 파기 결과                  | PRV-01              |

## 설계 규칙

1. **경보는 중복 저장하지 않는다.** `(source, msg_sn)`과 `(source, safe182_id)`를 각각 유일하게 두어, 긴급재난문자를 2분마다, 안전Dream을 10분마다 조회해도 같은 경보는 한 번만 저장되고 기존 행을 갱신한다. 해제된 경보는 다시 수집돼도 고치지 않는다.

2. **해제되면 원자료와 집계를 파기한다.** `status`가 RELEASED가 되면 먼저 조회와 신규 쓰기를 막고, 식별 정보와 사진 파일, 인상착의(MISSING_PERSONS, APPEARANCES), 동선(TRACK_POINTS), 제보 원문과 첨부, 해당 경보의 밀집도 집계와 골목길 방문 기록(ROAD_FOOTPRINT_VISITS)을 파기한다. 파기 성공을 확인한 뒤에만 완료로 표시한다(헌법 III). 파기는 ALERT, SEARCH, DENSITY, REPORT 순서로 하고, 30초 뒤 확인 파기에서 지운 건수가 0이면 완료다. 실패하면 간격을 늘려(최대 5분) 자동으로 다시 시도한다. ALERTS 행은 남기되 `raw_message`, `region_name`, `last_seen_addr`, 목격 좌표를 비우고 `coord_precision`을 `NONE`으로 바꾼다. 출처 번호(`msg_sn`, `safe182_id`)와 상태·시각은 되살아남을 막기 위해 남긴다.

3. **사진은 서버 로컬 폴더에 저장한다.** 모의 발령은 업로드한 파일을, 안전Dream은 응답 본문의 base64 이미지를 풀어 저장한다(건당 5MB 이하). `photo_path`에 업로드 폴더 기준 상대 경로만 기록하고, 응답에는 `/api/alerts/{alertId}/photo` 경로만 준다.

4. **착의는 원문 대조를 통과한 값만 저장한다.** 미상은 `NULL`이고, 원문 대조로 지운 항목 이름은 `rejected_fields`에 남긴다. 언어 모델 원본 응답은 저장하지 않는다. 해제된 경보의 늦게 끝난 추출 결과는 `extract_status = 'PENDING'`이고 경보가 `ACTIVE`일 때만 갱신하는 조건부 UPDATE로 버린다.

5. **RELEASED는 되돌리지 않는다.** 시드 경보 다시 만들기는 새 `alert_id`로 만들고, 해제된 이전 시드는 되살리지 않는다. 진행 중인 시드는 `is_seed`로 가린다.

6. **alert 도메인은 다른 도메인 테이블에 외래 키를 걸지 않는다.** `issued_by`는 발령한 관리자의 사용자 ID 숫자만 저장한다.
