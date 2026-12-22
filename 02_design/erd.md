# ON동네 ERD

```mermaid
erDiagram
    USERS ||--o{ PUSH_SUBSCRIPTIONS : "구독 (추가)"
    USERS ||--o{ NOTIFICATIONS : "수신 (추가)"
    USERS ||--o{ SEARCH_SESSIONS : "참여"
    USERS ||--o{ REPORTS : "제보"
    ALERTS ||--|| MISSING_PERSONS : "대상"
    MISSING_PERSONS ||--|| APPEARANCES : "착의"
    ALERTS ||--o{ REPORTS : "제보"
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
    PUSH_SUBSCRIPTIONS {
        BIGINT sub_id PK
        BIGINT user_id FK
        TEXT endpoint
        VARCHAR p256dh
        VARCHAR auth
        DATETIME created_at
    }
    NOTIFICATIONS {
        BIGINT notification_id PK
        BIGINT alert_id FK
        BIGINT user_id FK
        DATETIME sent_at
        DATETIME opened_at
    }
    ALERTS {
        BIGINT alert_id PK
        VARCHAR msg_sn UK "재난문자 일련번호"
        VARCHAR safe182_id "안전Dream ID"
        VARCHAR source "TEST (003이 실제 출처 추가)"
        BOOLEAN is_seed
        VARCHAR status "ACTIVE, RELEASED"
        VARCHAR region_name
        VARCHAR last_seen_addr
        NUMERIC last_seen_lat
        NUMERIC last_seen_lng
        TEXT raw_message
        TIMESTAMPTZ issued_at
        TIMESTAMPTZ released_at
        BIGINT issued_by "FK 없음"
    }
    MISSING_PERSONS {
        BIGINT person_id PK
        BIGINT alert_id FK "UK"
        TIMESTAMPTZ missing_at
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
        BIGINT alert_id FK
        BIGINT user_id FK
        DECIMAL lat
        DECIMAL lng
        DATETIME seen_at
        TEXT description
        VARCHAR photo_url
        ENUM status "NEW, FORWARDED, HIDDEN"
        FLOAT similarity "AI-04 심화"
    }
```

> alert 도메인의 ALERTS, MISSING_PERSONS, APPEARANCES, APP_META는 [001 data-model](../specs/001-alert-appearance/data-model.md)의 이름과 타입(PostgreSQL 16)을 따른다. 격자 시절의 ZONES와 SEARCH_SESSIONS.zone_id는 삭제했다.

> 002 확정 (B) - USERS, SEARCH_SESSIONS, TRACK_POINTS 상세 제약은 [002 data-model](../specs/002-search-tracking/data-model.md) 참고 (도메인 간 FK 없음, F22 알림 반경 및 거주 좌표는 MVP 제외)

> 004 명세 후 확정 (B) — REPORTS, 밀집도 집계 테이블

> 003 명세 후 확정 (A) — ALERTS의 msg_sn·safe182_id와 실제 출처 source 값, 수집 기록 테이블

> 005 명세 후 확정 (A) — ALERTS의 추가 상태, 파기 감사 테이블

---

## 테이블 설명

| 테이블             | 설명                                     | 관련 요구사항       |
| ------------------ | ---------------------------------------- | ------------------- |
| USERS              | 회원 (KAKAO, DEMO 계정) 및 역할 (USER, ADMIN) | MEM-01 |
| PUSH_SUBSCRIPTIONS | 기기별 웹푸시 구독 정보 (추가 기능)      | NTF-01              |
| NOTIFICATIONS      | 알림 발송·열람 기록 (추가 기능)          | NTF-01, NTF-02      |
| ALERTS             | 실종경보 (001 모의 TEST, 003 실제 수집)  | ALT-01~04           |
| MISSING_PERSONS    | 실종자 정보 (경보 1건에 1명)             | ALT-02, MIS-01      |
| APPEARANCES        | LLM이 추출하고 원문 대조를 거친 인상착의 | AI-01, AI-02, AI-03 |
| APP_META           | 시드 경보 최초 생성 기록                 | ALT-03              |
| SEARCH_SESSIONS    | 수색 참여 세션 (식별 정보 미저장, 1인 1활성) | SRC-04, MEM-04 |
| TRACK_POINTS       | 수색 중 이동 경로 지점 (중복 방지, 정합성 판정, 해제 시 전량 삭제) | SRC-05, PRV-02 |
| REPORTS            | 목격 제보                                | RPT-01, ADM-02      |

## 설계 규칙

1. **경보는 중복 저장하지 않는다.** `msg_sn`을 UK로 두어, 2분마다 조회해도 같은 문자는 한 번만 저장된다.

   > 003 명세 후 확정 (A)

2. **해제되면 원자료와 집계를 파기한다.** `status`가 RELEASED가 되면 먼저 조회와 신규 쓰기를 막고, 식별 정보와 사진 파일, 인상착의(MISSING_PERSONS, APPEARANCES), 동선(TRACK_POINTS), 제보 원문과 첨부, 해당 경보의 밀집도 집계를 파기한다. 파기 성공을 확인한 뒤에만 완료로 표시한다(헌법 III). ALERTS는 통계용으로 남긴다.

   > 005에서 결정: 해제 뒤 ALERTS에 남길 열의 범위 (`raw_message`, 목격 좌표가 식별 정보에 해당하는지)

   > 005 명세 후 확정 (A) — 파기 순서

3. **모의 발령 사진은 서버 로컬 폴더에 저장한다.** `photo_path`에 업로드 폴더 기준 상대 경로만 기록하고, 응답에는 `/api/alerts/{alertId}/photo` 경로만 준다.

   > 003 명세 후 확정 (A) — 안전Dream 사진 처리

4. **착의는 원문 대조를 통과한 값만 저장한다.** 미상은 `NULL`이고, 원문 대조로 지운 항목 이름은 `rejected_fields`에 남긴다. 언어 모델 원본 응답은 저장하지 않는다. 해제된 경보의 늦게 끝난 추출 결과는 `extract_status = 'PENDING'`이고 경보가 `ACTIVE`일 때만 갱신하는 조건부 UPDATE로 버린다.

5. **RELEASED는 되돌리지 않는다.** 시드 경보 다시 만들기는 새 `alert_id`로 만들고, 해제된 이전 시드는 되살리지 않는다. 진행 중인 시드는 `is_seed`로 가린다.

6. **alert 도메인은 다른 도메인 테이블에 외래 키를 걸지 않는다.** `issued_by`는 발령한 관리자의 사용자 ID 숫자만 저장한다.
