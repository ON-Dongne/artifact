# Research: 경보 공식 해제와 원자료 파기

**Feature**: 005-release-purge | **Date**: 2026-12-22 | **Plan**: [plan.md](./plan.md)

근거로 읽은 곳: 원격 master의 backend 코드(001 `Alert`, `AlertQueryService`, `SeedAlertService`, `AppearanceExtractionService`, `LocalPhotoStorage`, 002 `SearchPurgeService`, `SearchSessionService`), artifact master의 003 명세(`data-model.md`, `contracts/admin-sync.md`, `research.md` 3-3), 004 브랜치의 계약(`density.md` 3장, `realtime.md` 4장, `reports.md` 4장), 2026-12-22 공공 API 실제 호출 결과(spec Clarifications).

## 1. 해제 확정의 범위와 순서

- **결정**: 한 트랜잭션에서 대상 경보 행을 `SELECT ... FOR UPDATE`로 잠그고, 같은 `incident_id`의 `ACTIVE` 경보도 함께 잠가 모두 `Alert.release(now)`로 바꾼다. 경보마다 `alert_releases` 한 건과 `release_purge_steps` 4건(ALERT, SEARCH, DENSITY, REPORT, 모두 `PENDING`)을 같은 트랜잭션에서 만든다. 함께 해제된 경보는 같은 `release_group_id`를 갖는다. 커밋한 뒤 파기와 통지를 진행한다.
- **근거**: FR-007(상태 먼저), FR-005c(사건 단위), FR-012(재시작해도 이어서). 001~004는 이미 쓰기 직전에 `isActive`를 확인하고 해제면 거부한다(002 `SearchSessionService`, 004 `density.md` 3장, `reports.md` 1장). 그래서 커밋 순간부터 차단이 성립한다. 파기 단계를 커밋 전에 만들어 두면, 파기 중 서버가 죽어도 미완료 단계가 DB에 남는다.
- **대안**: 해제와 파기를 한 트랜잭션에 넣기. 002, 004 파기가 `REQUIRES_NEW`로 따로 커밋하고 사진 파일 삭제는 롤백되지 않아 원자성이 깨진다. 실패하면 상태 변경까지 롤백돼 조회 차단이 늦어진다.

## 2. 파기 실행, 재시도, 확인 파기

- **결정**: `ReleasePurgeRunner`가 해제 한 건의 `PENDING`/`FAILED` 단계를 차례로 부른다(ALERT, SEARCH, DENSITY, REPORT). 단계마다 별도 트랜잭션으로 결과(지운 건수, 시도 횟수, 마지막 시도 시각, 실패 시 오류 종류 이름)를 저장한다. 한 단계가 실패해도 나머지 단계는 계속 부른다.
  - 모두 `DONE`이면 해제는 `VERIFYING`이 된다. 해제 시각에서 30초(`ondongne.release.verify-delay`)가 지난 뒤 네 단계를 다시 부른다(확인 파기). 확인 파기에서 지운 건수의 합이 0이면 `COMPLETED`와 `completed_at`을 남긴다. 0보다 크면 늦은 쓰기를 지운 것이므로 건수를 단계에 더하고 다음 주기에 다시 확인한다.
  - 실패한 단계가 있으면 해제는 `RETRY_NEEDED`가 되고 `next_attempt_at`을 30초, 1분, 2분, 5분(최대) 간격으로 늘린다.
  - `ReleasePurgeScheduler`가 30초마다(`ondongne.release.retry-interval`) `next_attempt_at <= now`인 미완료 해제를 고른다. 관리자의 "다시 시도"는 `next_attempt_at`을 지금으로 바꾸고 즉시 Runner를 부른다. 같은 해제를 두 곳에서 동시에 돌리지 않도록 Runner는 해제 행을 `FOR UPDATE SKIP LOCKED`로 잡는다.
- **근거**: FR-011~013, SC-002, SC-003, SC-005. 모든 도메인 파기가 멱등이라(002 `SearchPurgeService`, 004 T-7) 다시 불러도 안전하다. 확인 파기는 "해제 확정 전에 `isActive`를 통과한 쓰기가 첫 파기 뒤에 커밋되는" 경합을 잡는다(헌법 III 늦은 응답).
- **대안**: (1) 확인 파기 없이 첫 성공에 완료 표시. 경합 창이 남아 SC-003을 장담할 수 없다. (2) 모든 쓰기 경로가 같은 권고 잠금을 잡게 하기. 002, 001 쓰기 경로를 다 고쳐야 하고 004 잠금 방식에 묶인다. (3) 메시지 큐. 서버 1대 MVP에 과하다.

## 3. 해제 통지 시점

- **결정**: 해제 확정 커밋 뒤 첫 파기 시도가 끝나면, 성공 여부와 상관없이 경보마다 `publishAlertReleased(alertId, releasedAt)`를 한 번 부른다. 통지 실패는 잡아서 `alertId`와 오류 종류만 로그에 남기고 진행한다. 재시도나 확인 파기에서는 다시 보내지 않는다.
- **근거**: FR-007(마지막에 통지), FR-014(통지 실패와 상관없이 진행), spec Edge Cases(연결이 없던 단말은 다음 요청에서 해제 응답). 파기가 실패해도 단말 수집은 멈춰야 하므로 통지를 파기 결과에 묶지 않는다.
- **대안**: 커밋 직후 파기보다 먼저 통지하기. 시민 단말이 비우는 것은 빨라지지만 spec 순서(FR-007)와 다르고, 004 계약이 "커밋 후 발행"만 요구해 얻는 것이 적다.

## 4. 경보 쪽 파기 범위와 남는 행

- **결정**: `AlertPurgeService.purge(alertId)`는 다음을 한다.
  1. `missing_persons.photo_path`의 파일을 지운다. 파일이 없으면 지운 것으로 본다. 삭제가 실패하면 예외를 던져 단계를 `FAILED`로 남기고 DB는 건드리지 않는다.
  2. 같은 트랜잭션에서 `appearances`(외래 키 `ON DELETE CASCADE`)와 `missing_persons` 행을 지운다.
  3. `alerts`에서 `raw_message`, `last_seen_addr`, `last_seen_lat`, `last_seen_lng`, `region_name`을 비우고 `coord_precision`을 `NONE`으로 바꾼다.
  - 남는 값: `alert_id`, `source`, `is_seed`, `status`, `issued_at`, `released_at`, `issued_by`, `visibility`, `incident_id`, `msg_sn`, `safe182_id`, `miss_count`, `last_seen_in_source_at`, `expires_at`.
- **근거**: FR-008, FR-009. `msg_sn`, `safe182_id`는 출처의 레코드 번호다. 003 upsert가 같은 키의 `RELEASED` 행을 보고 경보를 다시 만들지 않으려면(003 research 3-3, 005 FR-016) 이 값이 남아야 한다. 이 번호만으로는 출처 기관 시스템 밖에서 사람을 알아볼 수 없다. spec FR-009에 이 예외를 적었다.
- **대안**: (1) 출처 번호도 지우기. 다음 수집에서 같은 사람이 새 `ACTIVE` 경보로 되살아난다(FR-016 위반). (2) 출처 번호를 해시로 바꾸기. 003 upsert의 조회 방식까지 바꿔야 해 003 계약을 고치게 된다.

## 5. 늦게 도착하는 착의 추출 결과

- **결정**: 001 `AppearanceExtractionService`의 결과 저장 트랜잭션에서 `alerts` 행을 `FOR UPDATE`로 다시 읽고, `RELEASED`면 저장하지 않고 `skipped_released`로 로그를 남긴다. 해제 확정은 같은 행을 `FOR UPDATE`로 잡으므로 둘은 직렬화된다. 저장이 해제보다 먼저 커밋되면 경보 쪽 파기가 지운다.
- **근거**: FR-015, spec Edge Cases(착의 추출 진행 중 해제). 001은 A 소유라 005에서 고친다.
- **대안**: 확인 파기에만 맡기기. 결과가 30초 넘게 늦으면 완료 표시 뒤에 행이 생길 수 있다.

## 6. 관리자 API와 화면 흐름

- **결정**: 새 관리자 API는 3개다([contracts/admin-release.md](./contracts/admin-release.md)).
  - `POST /api/admin/alerts/{alertId}/release`: 근거를 받아 해제하고, 첫 파기 시도까지 끝낸 결과를 돌려준다. 이미 해제됐으면 새로 아무것도 하지 않고 현재 결과를 `alreadyReleased: true`로 돌려준다.
  - `POST /api/admin/releases/{releaseId}/retry`: 미완료 해제를 바로 다시 시도한다.
  - `GET /api/admin/releases`: 해제 이력을 최근 순으로 준다.
  - 확인 단계에 필요한 대상 요약(가린 이름, 지역, 발령 시각)과 묶인 경보 수는 003의 `GET /api/admin/alerts` 응답(`incidentId` 포함)으로 화면에서 계산한다. 별도 미리보기 API는 두지 않는다.
  - 해제된 경보는 003 관제 목록(`ACTIVE`만)에서 빠지므로, 파기 상태(진행 중, 확인 중, 재시도 필요, 완료)는 해제 결과 표시와 해제 이력 패널에서 보여 준다(FR-021).
- **근거**: FR-001, FR-012, FR-020, FR-021. 003 계약을 고치지 않는다.
- **대안**: 해제 상태를 003 관제 목록에 섞기. 003 계약(`ACTIVE`만)을 바꿔야 하고 목록이 길어진다.

## 7. 다른 도메인과의 연결

- **결정**: 단계 실행기(`PurgeStepExecutor`)는 도메인마다 하나씩 두고, 002, 004 서비스를 그대로 부른다([contracts/domain-calls.md](./contracts/domain-calls.md)). 004 backend!14가 병합되기 전에는 구현을 시작하지 않는다. 문서는 004 계약(artifact!13)의 메서드 이름과 결과 모양을 가정한다. 병합 뒤 이름이 바뀌면 domain-calls.md와 실행기만 고친다.
- **근거**: 헌법 IV(남의 내부를 고치지 않는다), SDD Plan 단계(남의 공통 항목은 쓰는 데 필요한 만큼만 가정). 002 `SearchPurgeService`는 master에 있다.
- **대안**: 004가 없을 때 쓰는 빈 실행기. 시연에서 밀집도와 제보가 남는 위험을 숨기게 된다.

## 8. 감사 이력과 로그의 금지 정보

- **결정**: `alert_releases`와 `release_purge_steps`에는 경보 번호, 출처 종류, TEST 여부, 관리자 사용자 번호, 근거 코드, 시각, 상태, 건수, 오류 종류 이름(예외 클래스의 짧은 이름)만 둔다. 예외 메시지는 저장하지 않는다(경로나 값이 섞일 수 있다). 로그도 같은 값만 남긴다. T-8은 해제 한 건을 진행한 뒤 이력 행과 로그 출력에서 가린 이름, 원문 일부, 좌표 문자열, 사진 파일명이 0건인지 검사한다.
- **근거**: FR-018, FR-019, SC-007, 헌법 III 마지막 줄.
- **대안**: 이력에 가린 이름을 남겨 관리자가 알아보기 쉽게 하기. FR-019가 가린 이름도 금지한다.

## 9. 해제 근거 값

- **결정**: `FOUND`(실종자 발견), `SOURCE_CONFIRMED`(출처의 해제 확인), `ERROR_OR_TEST`(오발령 또는 시험) 세 값만 받는다. 자유 입력은 받지 않는다.
- **근거**: FR-002, FR-005(관리자가 출처를 직접 확인한 경우 `SOURCE_CONFIRMED`).

## 10. TEST 경보와 시드 다시 만들기

- **결정**: TEST 경보와 모의 발령 경보도 같은 API와 절차로 해제한다. 001 `SeedAlertService.recreate()`는 진행 중 시드가 있으면 `SEED_ALREADY_ACTIVE`로 거부하므로, 해제 뒤 그대로 다시 만들 수 있다. 001 코드는 바꾸지 않는다.
- **근거**: FR-022, US5.

## 11. 자동 테스트 범위

spec의 "자동 테스트로 남길 것"을 다음으로 나눈다. 화면은 MR 재현으로 확인한다.

| 번호 | 내용 | 관련 |
| --- | --- | --- |
| T-1 | 해제 직후 목록, 상세, 사진, 밀집도, 제보 조회가 막힌다 | FR-007, SC-001 |
| T-2 | 해제 직후 수색 시작, 위치 전송, 수색 종료, 제보 등록이 거부된다 | FR-015 |
| T-3 | 같은 경보 재해제는 멱등이다(이력 한 건, 건수 변화 없음) | FR-006, SC-006 |
| T-4 | 파기 단계 하나가 실패하면 완료로 표시되지 않고, 재시도로 끝까지 파기된다. 재시작 뒤에도 이어진다 | FR-011, FR-012, SC-002, SC-005 |
| T-5 | 묶인 사건은 함께 해제되고 각각 파기된다 | FR-005c |
| T-6 | 해제 경합: 늦은 위치 전송, 제보, 착의 추출 결과, 공공 수집 결과가 데이터를 되살리지 않는다. 확인 파기가 늦은 쓰기를 지운다 | FR-015~017, SC-003 |
| T-7 | 비로그인 401, 시민 403으로 해제와 이력 API가 거부된다 | FR-003 |
| T-8 | 감사 이력과 로그에 금지 정보가 0건이다 | FR-019, SC-007 |
