# Data Model: 공공 실종경보 자동 수집과 관제 화면

**Feature**: 003-public-alert-sync | **Date**: 2026-12-21 | **Plan**: [plan.md](./plan.md)

001의 `alerts`, `missing_persons`, `appearances`는 그대로 쓰고 열과 CHECK 값을 더한다. 새 마이그레이션 한 파일(`db/migration/alert/V202612221000__public_alert_sync.sql`)로 바꾼다. 001 마이그레이션 파일은 고치지 않는다.

## 1. 바뀌는 테이블

### alerts

| 열 | 바뀜 | 설명 |
| --- | --- | --- |
| `source` | CHECK 값 추가 | `TEST`, `DISASTER_SMS`, `SAFE182` |
| `last_seen_lat`, `last_seen_lng` | `NOT NULL` 해제 | 좌표를 알 수 없으면 비운다(FR-015). 둘 다 있거나 둘 다 없어야 한다(CHECK) |
| `last_seen_addr` | `NOT NULL` 해제 | 장소 미상이면 비운다 |
| `region_name` | 그대로 | 발송 지역 또는 실종 지역(시군구) |
| `msg_sn` | 새 열 `VARCHAR(50)` | 긴급재난문자 일련번호. `(source, msg_sn)` 유일 |
| `safe182_id` | 새 열 `VARCHAR(50)` | 안전Dream 실종자 번호. `(source, safe182_id)` 유일 |
| `visibility` | 새 열 `VARCHAR(20) NOT NULL DEFAULT 'PUBLIC'` | `PUBLIC`, `PENDING_REVIEW`, `HIDDEN_MISSING`, `HIDDEN_EXPIRED`. TEST는 늘 `PUBLIC` |
| `coord_precision` | 새 열 `VARCHAR(10) NOT NULL DEFAULT 'EXACT'` | `EXACT`, `REGION`, `NONE`. `NONE`이면 좌표가 비어 있다(CHECK) |
| `miss_count` | 새 열 `SMALLINT NOT NULL DEFAULT 0` | 안전Dream 정상 조회에서 연속으로 빠진 횟수. `DISASTER_SMS`·`TEST`는 늘 0 |
| `last_seen_in_source_at` | 새 열 `TIMESTAMPTZ` | 출처 응답에서 마지막으로 확인한 시각 |
| `expires_at` | 새 열 `TIMESTAMPTZ` | 표시 기한. 두 출처 모두 기한 필드가 없어 안전Dream은 발생일 00:00 KST+7일, 긴급재난문자는 발송 시각+7일(research 3-4). TEST는 비운다 |
| `incident_id` | 새 열 `BIGINT` | `incidents` 외래 키. 없으면 단독 경보 |

- 기존 001 행은 마이그레이션에서 `visibility = 'PUBLIC'`, `coord_precision = 'EXACT'`가 된다.
- 인덱스: `(status, visibility, issued_at DESC)`, `(source, msg_sn)` 유일, `(source, safe182_id)` 유일, `incident_id`.
- 001의 반경 조회는 `coord_precision <> 'NONE'` 조건을 더한다.

### missing_persons

| 열 | 바뀜 | 설명 |
| --- | --- | --- |
| `missing_at` | `NOT NULL` 해제 | 재난문자에 실종 일시가 없으면 비우고 화면은 "미상"으로 보인다 |
| `name_masked`, `gender`, `age`, `photo_path` | 그대로 | 실명은 저장 전에 가린다(김○○). 사진은 서버 사본 경로 |

## 2. 새 테이블

### incidents

| 열 | 형 | 설명 |
| --- | --- | --- |
| `incident_id` | `BIGINT` PK | |
| `linked_by` | `VARCHAR(10) NOT NULL` | `AUTO`(5개 정보 일치), `ADMIN` |
| `linked_admin_id` | `BIGINT` | 관리자가 연결했을 때 |
| `created_at` | `TIMESTAMPTZ NOT NULL` | |

- 한 사건에 출처마다 경보 하나까지(서비스에서 확인). 연결을 풀면 경보의 `incident_id`를 비우고, 경보가 하나만 남은 사건은 지운다. 수색 기록은 경보 번호에 걸려 있어 그대로다.

### source_states

| 열 | 형 | 설명 |
| --- | --- | --- |
| `source` | `VARCHAR(20)` PK | `DISASTER_SMS`, `SAFE182` |
| `verified` | `BOOLEAN NOT NULL DEFAULT FALSE` | |
| `verified_at`, `verified_by` | `TIMESTAMPTZ`, `BIGINT` | 변환을 확인한 관리자와 시각 |
| `unverified_reason` | `VARCHAR(20)` | `KEY_PENDING`, `KEY_INVALID`, `SOURCE_DOWN`, `NO_DATA_YET`, `MAPPING_WRONG`. 검증되면 비운다 |
| `last_call_at`, `last_result` | `TIMESTAMPTZ`, `VARCHAR(20)` | 마지막 호출 |
| `last_success_at` | `TIMESTAMPTZ` | 마지막 정상 호출(0건 포함) |
| `consecutive_failures` | `SMALLINT NOT NULL DEFAULT 0` | |

- 마이그레이션이 두 행을 `verified = false`, `unverified_reason = 'NO_DATA_YET'`로 넣는다.

### sync_calls

| 열 | 형 | 설명 |
| --- | --- | --- |
| `call_id` | `BIGINT` PK | |
| `source` | `VARCHAR(20) NOT NULL` | |
| `started_at`, `finished_at` | `TIMESTAMPTZ` | |
| `result` | `VARCHAR(20) NOT NULL` | `OK`, `OK_EMPTY`, `HTTP_ERROR`, `TIMEOUT`, `PARSE_ERROR`, `RATE_LIMITED`, `SKIPPED_NO_KEY`. `source_states.last_result`도 같은 값 |
| `source_code` | `VARCHAR(20)` | 출처가 준 결과 코드 또는 HTTP 상태 |
| `received_count` | `INT NOT NULL DEFAULT 0` | 받은 전체 건수 |
| `matched_count` | `INT NOT NULL DEFAULT 0` | 실종경보로 가려낸 건수 |
| `created_count`, `updated_count` | `INT NOT NULL DEFAULT 0` | |
| `skipped_released_count` | `INT NOT NULL DEFAULT 0` | 해제된 경보라 건드리지 않은 건수 |
| `missed_count` | `INT NOT NULL DEFAULT 0` | 이번 조회에서 누락 횟수를 올린 건수 |
| `skipped_invalid_count` | `INT NOT NULL DEFAULT 0` | 유일 키나 원문이 없어 등록하지 않은 건수 |

- 실명·좌표·원문·원본 응답 열은 없다(FR-009). 30일 지난 행은 하루 한 번 지운다.

## 3. 상태 변화

```text
수집 경보 visibility
  (등록) 출처 미검증 ─▶ PENDING_REVIEW ──관리자 "변환 맞음"──▶ PUBLIC (expires_at 전)
                                        └──관리자 "변환 맞음"──▶ HIDDEN_EXPIRED (expires_at 지남)
  (등록) 출처 검증됨 ─▶ PUBLIC
  PUBLIC ──안전Dream 정상 조회에서 2회 연속 누락──▶ HIDDEN_MISSING ──다시 나옴(expires_at 전)──▶ PUBLIC (SAFE182만)
  PUBLIC, HIDDEN_MISSING ──expires_at 지남──▶ HIDDEN_EXPIRED (목록에 다시 나와도, 출처를 검증해도 PUBLIC으로 돌아가지 않음)
  (모든 visibility) ──005 공식 해제──▶ status = RELEASED (003은 이후 건드리지 않음)

조회 실패: visibility·status·miss_count 변화 없음. source_states.consecutive_failures만 오른다.
```

| visibility | 시민 목록 | 시민 상세 | 새 수색 참여 | 기존 수색 | 제보·공개 밀집도·공개 실시간 | 관제 화면 |
| --- | --- | --- | --- | --- | --- | --- |
| `PUBLIC` | 보임 | 보임 | 가능 | 계속 | 받음 | 보임 |
| `PENDING_REVIEW` | 안 보임 | 404 | 불가 | 없음(공개 전) | 없는 경보로 거부(FR-005a) | "검증 대기" |
| `HIDDEN_MISSING` | 안 보임 | 보임(`joinable: false`) | 불가 | 계속 | 받음(FR-018a) | "목록에서 사라짐 · 확인 필요" |
| `HIDDEN_EXPIRED` | 안 보임 | 보임(`joinable: false`) | 불가 | 계속 | 받음(FR-018a) | "기한 만료 · 확인 필요" |

판정 메서드(`isJoinable`, `isCitizenVisible`)는 [contracts/alerts-delta.md](./contracts/alerts-delta.md) 3절을 따른다.

## 4. 확인 규칙

- 같은 출처의 같은 유일 키는 한 행(SC-004).
- upsert는 `status = 'ACTIVE'` 행만 고친다(FR-020).
- 자동 연결은 가린 이름, 성별, 나이, 실종 날짜, 지역(시군구)이 모두 비어 있지 않고 같을 때만(FR-019).
- `TEST` 경보는 수집기가 만들거나 고치지 않고, 누락 계산에서도 빠진다(FR-006).
