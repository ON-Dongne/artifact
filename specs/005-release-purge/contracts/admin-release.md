# 관리자 해제 API (005)

모두 `/api/admin/**` 아래에 있어 서버가 `ROLE_ADMIN`을 검사한다. 비로그인은 `401 UNAUTHORIZED`, 시민은 `403 FORBIDDEN`이다(FR-003). 오류 응답 모양은 001 `ErrorResponse`를 따른다. 응답과 로그에 실명, 가린 이름, 좌표, 원문, 장소, 사진 경로를 넣지 않는다(FR-019).

## 1. `POST /api/admin/alerts/{alertId}/release` — 공식 해제

요청

```json
{ "reason": "FOUND" }
```

- `reason`: `FOUND`(실종자 발견), `SOURCE_CONFIRMED`(출처의 해제 확인), `ERROR_OR_TEST`(오발령 또는 시험). 다른 값이나 빈 값이면 `400 INVALID_INPUT`.
- 같은 사건으로 묶인 진행 중 경보도 함께 해제한다(FR-005c).
- 응답은 해제 확정 커밋과 첫 파기 시도, 해제 통지가 끝난 뒤에 온다.

`200`

```json
{
  "alreadyReleased": false,
  "releaseGroupId": 31,
  "releasedAt": "2026-12-23T14:05:00+09:00",
  "releases": [
    {
      "releaseId": 31,
      "alertId": 12,
      "source": "SAFE182",
      "isTest": false,
      "reason": "FOUND",
      "purgeStatus": "VERIFYING",
      "steps": [
        { "domain": "ALERT",   "status": "DONE", "deletedCount": 3,  "attempts": 1 },
        { "domain": "SEARCH",  "status": "DONE", "deletedCount": 14, "attempts": 1 },
        { "domain": "DENSITY", "status": "DONE", "deletedCount": 9,  "attempts": 1 },
        { "domain": "REPORT",  "status": "DONE", "deletedCount": 2,  "attempts": 1 }
      ],
      "completedAt": null
    },
    { "releaseId": 32, "alertId": 15, "source": "DISASTER_SMS", "isTest": false, "reason": "FOUND", "purgeStatus": "VERIFYING", "steps": [], "completedAt": null }
  ]
}
```

- 첫 원소가 요청한 경보다. 묶인 경보가 없으면 원소는 하나다.
- 이미 해제된 경보면 새로 지우거나 기록하지 않고, 그 경보가 속한 묶음의 현재 상태를 `alreadyReleased: true`로 돌려준다(FR-006). 요청의 `reason`은 무시한다.
- `404 ALERT_NOT_FOUND`: 경보가 없다.

## 2. `POST /api/admin/releases/{releaseId}/retry` — 다시 시도

- 본문 없음. `next_attempt_at`을 지금으로 바꾸고 바로 파기를 다시 시도한다(FR-012).
- `200`: 1장의 `releases` 원소 하나.
- `404 NOT_FOUND`: 해제 기록이 없다.
- `409 RELEASE_ALREADY_COMPLETED`: 이미 완료됐다(새 오류 코드).

## 3. `GET /api/admin/releases` — 해제 이력

- 쿼리: `page`(0부터, 기본 0), `size`(기본 20, 최대 100), 선택 `purgeStatus`.
- 최근 해제 순(`released_at DESC`, 같으면 `release_id DESC`).

`200`

```json
{
  "items": [
    {
      "releaseId": 31,
      "releaseGroupId": 31,
      "alertId": 12,
      "source": "SAFE182",
      "isTest": false,
      "releasedBy": 3,
      "reason": "FOUND",
      "releasedAt": "2026-12-23T14:05:00+09:00",
      "purgeStatus": "COMPLETED",
      "steps": [ { "domain": "ALERT", "status": "DONE", "deletedCount": 3, "attempts": 1, "lastAttemptAt": "2026-12-23T14:05:00+09:00", "lastError": null } ],
      "completedAt": "2026-12-23T14:05:31+09:00"
    }
  ],
  "page": 0,
  "size": 20,
  "total": 1
}
```

- `releasedBy`는 관리자 사용자 번호만 준다.
- `lastError`는 예외의 짧은 클래스 이름만 준다(예: `PhotoDeleteFailedException`). 재시도로 성공한 뒤에도 남는다. `status`가 `DONE`인데 `lastError`가 있으면 실패한 뒤 재시도로 끝난 도메인이고, 관제 이력에는 "실패 뒤 재시도로 파기: 경보"처럼 보인다(US4/AC2).

## 4. 오류 코드 (`ErrorCode.java` 추가분)

| 코드 | HTTP | 뜻 |
| --- | --- | --- |
| `RELEASE_ALREADY_COMPLETED` | 409 | 완료된 해제는 다시 시도할 수 없다 |

## 5. 설정 (`application.yml`)

| 키 | 기본값 | 설명 |
| --- | --- | --- |
| `ondongne.release.retry-interval` | `30s` | 스케줄러 주기 |
| `ondongne.release.verify-delay` | `30s` | 해제 뒤 확인 파기까지 기다리는 시간 |
| `ondongne.release.max-backoff` | `5m` | 재시도 간격 상한 |
| `ondongne.release.scheduler-enabled` | `true` | 테스트 프로필은 `false`로 두고 테스트가 직접 부른다 |
