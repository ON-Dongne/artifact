# Data Model: 001 경보 발령·조회, 착의 추출

**소유 도메인**: `alert` (A) · **DB**: PostgreSQL 16 · **마이그레이션**: `db/migration/alert/` ([research 1-4](./research.md#1-4-스키마-관리))

이 문서는 001이 만드는 테이블만 다룬다. 003(실제 수집)과 005(해제·파기)는 같은 테이블에 열과 상태를 더한다. 격자 시절 ERD의 `ZONES`, `NOTIFICATIONS`, `PUSH_SUBSCRIPTIONS`는 001에서 만들지 않는다.

```mermaid
erDiagram
    ALERTS ||--|| MISSING_PERSONS : "대상"
    MISSING_PERSONS ||--|| APPEARANCES : "착의"

    ALERTS {
        BIGINT alert_id PK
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
```

## 경보 `alerts`

| 열 | 형식 | 필수 | 규칙 | 근거 |
| --- | --- | --- | --- | --- |
| `alert_id` | BIGINT IDENTITY | ✓ | 화면 주소 `/alerts/{id}` | ERD |
| `source` | VARCHAR(20) | ✓ | 001은 `TEST`만 쓴다. 003이 실제 출처 값을 더한다 | ERD, FR-004 |
| `is_seed` | BOOLEAN | ✓ | 시드로 만든 경보면 `true`. FR-006a의 "진행 중인 시드 경보" 판정에 쓴다 | 근거 없음(이 기능 전용) |
| `status` | VARCHAR(20) | ✓ | `ACTIVE`, `RELEASED`. 001에서는 시드와 SQL로만 `RELEASED`가 된다. 미검출·만료·동기화 실패 구분은 003·005가 더한다 | FR-018, 기능 분담 C3 |
| `region_name` | VARCHAR(100) | | 시군구·동 이름. 모의 발령은 카카오 좌표→주소 결과, 없으면 `last_seen_addr` | frontend 목 |
| `last_seen_addr` | VARCHAR(200) | ✓ | 마지막 목격 장소 설명. 상세의 "실종 장소" | ERD, FR-015 |
| `last_seen_lat`, `last_seen_lng` | NUMERIC(9,6) | ✓ | 위도 -90~90, 경도 -180~180. 응답에는 지도 핀용으로만 주고 로그에 남기지 않는다 | FR-001, FR-025 |
| `raw_message` | TEXT | ✓ | 1~1000자. 재난문자 형식 원문 그대로 | FR-001, spec Assumptions |
| `issued_at` | TIMESTAMPTZ | ✓ | 발령 시각. 위치 없는 목록의 정렬 기준 | FR-014 |
| `released_at` | TIMESTAMPTZ | | `RELEASED`일 때만 값 | ERD |
| `issued_by` | BIGINT | | 발령한 관리자 사용자 ID. `auth` 도메인 테이블에 외래 키를 걸지 않는다 | 기능 분담 3장 |

인덱스: `(status, issued_at DESC)`.

## 실종자 `missing_persons`

| 열 | 형식 | 필수 | 규칙 | 근거 |
| --- | --- | --- | --- | --- |
| `person_id` | BIGINT IDENTITY | ✓ | | ERD |
| `alert_id` | BIGINT FK → alerts, UNIQUE | ✓ | 경보 하나에 실종자 하나 | ERD |
| `missing_at` | TIMESTAMPTZ | ✓ | 실종 일시. 관리자가 입력한다. 발령 시각 이후일 수 없다 | clarify Q2, FR-002 |
| `name_masked` | VARCHAR(20) | | 가린 이름(예: `김○○`). 선택 | clarify Q2, frontend 목 |
| `gender` | VARCHAR(1) | | `M`, `F`, 없음 | clarify Q2, ERD |
| `age` | SMALLINT | | 0~120 | clarify Q2 |
| `photo_path` | VARCHAR(300) | | 업로드 폴더 기준 상대 경로. 응답에는 경로 대신 `/api/alerts/{id}/photo`만 준다 | research 2-6 |

해제된 경보는 실종자 행이 파기되어 없을 수 있다(005). 001의 조회 코드는 실종자 행이 없어도 실패하지 않는다.

## 인상착의 `appearances`

| 열 | 형식 | 규칙 | 근거 |
| --- | --- | --- | --- |
| `appearance_id` | BIGINT IDENTITY | | ERD |
| `person_id` | BIGINT FK → missing_persons, UNIQUE | | ERD |
| `extract_status` | VARCHAR(20) | `PENDING` → `SUCCESS` 또는 `FAILED` | FR-010 |
| `height_cm` | SMALLINT | 50~250, 없으면 미상 | FR-007 |
| `body_type_text` | VARCHAR(50) | 원문에서 나온 체형 표현(예: `마른`, `건장한`) | clarify Q5 |
| `body_type_level` | VARCHAR(10) | `THIN`(마름), `AVERAGE`(보통), `HEAVY`(통통), 없으면 미상 | clarify Q5 |
| `top`, `bottom`, `shoes` | VARCHAR(100) | 원문 근거가 확인된 표현. 없으면 미상 | FR-008, FR-009 |
| `top_color_key`, `bottom_color_key`, `shoes_color_key` | VARCHAR(20) | 사전의 색 키(예: `red`, `navy`). 색 낱말이 없으면 없음 | research 3-3 |
| `features` | VARCHAR(200) | 그 밖의 특징, 쉼표 구분 | FR-007 |
| `rejected_fields` | VARCHAR(100) | 원문 대조로 미상이 된 항목 이름, 쉼표 구분(예: `bottom,shoes`). SC-003 확인용 | research 3-3 |
| `model` | VARCHAR(50) | 추출에 쓴 모델 ID | research 3-1 |
| `extracted_at` | TIMESTAMPTZ | 결과 저장 시각 | |

미상은 `NULL`로 저장한다. 화면은 `NULL`을 회색·"미상"으로 그린다. 언어 모델 원본 응답은 저장하지 않는다. 파기 대상을 줄이고, 검증을 거치지 않은 값이 남지 않게 하기 위해서다.

## 메타 `app_meta`

| 열 | 형식 | 규칙 |
| --- | --- | --- |
| `meta_key` | VARCHAR(50) PK | `seed.initialized` |
| `meta_value` | VARCHAR(200) | 처음 시드를 만든 시각 |
| `updated_at` | TIMESTAMPTZ | |

## 상태 전이

### 경보

```text
(발령·시드) ──▶ ACTIVE ──(005 공식 해제 / 001에서는 시드·SQL)──▶ RELEASED
```

- `RELEASED`는 되돌리지 않는다. 시드 다시 만들기는 새 `alert_id`로 새 경보를 만든다(FR-006a).
- `RELEASED` 경보는 목록에서 빠지고 상세·사진은 `404 ALERT_NOT_FOUND`이다(FR-019).

### 착의 추출

```text
발령 저장 ──▶ PENDING ──(10초 안에 스키마에 맞는 응답 + 원문 대조)──▶ SUCCESS
                  │
                  └──(실패·시간 초과·스키마 불일치)──▶ FAILED
```

- `SUCCESS`·`FAILED` 저장은 `UPDATE appearances SET ... WHERE appearance_id = ? AND extract_status = 'PENDING' AND EXISTS (경보 status = 'ACTIVE')` 한 문장으로 한다. 갱신 0행이면 결과를 버린다(FR-021).
- 시드 경보는 착의 결과를 `SUCCESS`로 바로 넣는다(언어 모델을 부르지 않는다). 대신 원문 대조기는 거친다.

## 검증 규칙 요약

| 대상 | 규칙 | 요구사항 |
| --- | --- | --- |
| 모의 발령 입력 | 목격 좌표·장소 설명·원문·실종 일시 필수. 빠지면 `400 INVALID_INPUT` + `fieldErrors` | FR-002 |
| 사진 | JPEG·PNG·WebP, 5MB 이하. 선택 | FR-002, research 2-6 |
| 반경 | `radiusKm` ∈ {1, 2, 3, 5}, 없으면 2. 다른 값은 `400 INVALID_INPUT` | FR-014 |
| 좌표 쿼리 | `lat`·`lng`는 둘 다 있거나 둘 다 없어야 한다 | FR-014 |
| 착의 항목 | 원문 대조를 통과하지 못한 항목은 `NULL` | FR-009 |
