# ON동네 ERD

```mermaid
erDiagram
    USERS ||--o{ PUSH_SUBSCRIPTIONS : "구독"
    USERS ||--o{ NOTIFICATIONS : "수신"
    USERS ||--o{ SEARCH_SESSIONS : "참여"
    USERS ||--o{ REPORTS : "제보"
    ALERTS ||--|| MISSING_PERSONS : "대상"
    MISSING_PERSONS ||--|| APPEARANCES : "인상착의"
    ALERTS ||--o{ ZONES : "구역"
    ALERTS ||--o{ REPORTS : "제보"
    ALERTS ||--o{ NOTIFICATIONS : "발송"
    ZONES ||--o{ SEARCH_SESSIONS : "참여"
    SEARCH_SESSIONS ||--o{ TRACK_POINTS : "경로"

    USERS {
        BIGINT user_id PK
        VARCHAR kakao_id UK "카카오 회원번호"
        VARCHAR nickname
        ENUM role "USER, ADMIN"
        TINYINT alert_radius_km "1, 2, 3, 5"
        DECIMAL home_lat "동 단위로 반올림"
        DECIMAL home_lng "동 단위로 반올림"
        DATETIME created_at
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
        ENUM source "DISASTER_MSG, MANUAL, TEST"
        ENUM status "ACTIVE, RELEASED"
        VARCHAR region_name
        VARCHAR last_seen_addr
        DECIMAL last_seen_lat
        DECIMAL last_seen_lng
        TEXT raw_message "문자 원문"
        DATETIME issued_at
        DATETIME released_at
    }
    MISSING_PERSONS {
        BIGINT person_id PK
        BIGINT alert_id FK "UK"
        ENUM target_type "CHILD, DEMENTIA, DISABLED"
        VARCHAR name_masked "홍*동"
        ENUM gender
        TINYINT age
        VARCHAR photo_url "파일 저장 안 함"
    }
    APPEARANCES {
        BIGINT appearance_id PK
        BIGINT person_id FK "UK"
        INT height_cm
        VARCHAR body_type
        VARCHAR top
        VARCHAR bottom
        VARCHAR shoes
        TEXT features
        ENUM extract_status "SUCCESS, FAILED"
        JSON raw_json "LLM 응답"
    }
    ZONES {
        BIGINT zone_id PK
        BIGINT alert_id FK
        INT row_idx
        INT col_idx
        DECIMAL center_lat
        DECIMAL center_lng
        INT size_m
    }
    SEARCH_SESSIONS {
        BIGINT session_id PK
        BIGINT user_id FK
        BIGINT zone_id FK
        DATETIME started_at
        DATETIME ended_at "NULL이면 수색 중"
        INT distance_m
    }
    TRACK_POINTS {
        BIGINT point_id PK
        BIGINT session_id FK
        DECIMAL lat
        DECIMAL lng
        DATETIME recorded_at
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

---

## 테이블 설명

| 테이블             | 설명                              | 관련 요구사항       |
| ------------------ | --------------------------------- | ------------------- |
| USERS              | 회원, 알림 반경                   | MEM-01, MEM-02      |
| PUSH_SUBSCRIPTIONS | 기기별 웹푸시 구독 정보           | NTF-01              |
| NOTIFICATIONS      | 알림 발송·열람 기록               | NTF-01, NTF-02      |
| ALERTS             | 실종경보 (재난문자, 수동, 테스트) | ALT-01~04           |
| MISSING_PERSONS    | 실종자 정보 (경보 1건에 1명)      | ALT-02, MIS-01      |
| APPEARANCES        | LLM이 추출한 인상착의             | AI-01, AI-02, AI-03 |
| ZONES              | 수색 격자 구역                    | SRC-01              |
| SEARCH_SESSIONS    | 수색 참여 기록                    | SRC-02~04, MEM-04   |
| TRACK_POINTS       | 수색 중 이동 경로                 | SRC-05, PRV-02      |
| REPORTS            | 목격 제보                         | RPT-01, ADM-02      |

## 설계 규칙

1. **구역은 겹쳐서 참여한다.** 한 구역에 세션이 여러 개 생길 수 있다. 구역별 인원은 `ended_at IS NULL`인 세션 수로 구한다.
2. **경보는 중복 저장하지 않는다.** `msg_sn`을 UK로 두어, 2분마다 조회해도 같은 문자는 한 번만 저장된다.
3. **해제되면 개인정보를 삭제한다.** `status`가 RELEASED가 되면 MISSING_PERSONS, APPEARANCES, TRACK_POINTS 행을 삭제한다(PRV-01). ALERTS는 통계용으로 남긴다.
4. **사진은 파일로 저장하지 않는다.** 안전Dream의 사진 주소(`photo_url`)만 저장한다.
