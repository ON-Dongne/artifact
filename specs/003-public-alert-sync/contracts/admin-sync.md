# 관제 API 계약 (003)

모두 `/api/admin/**`이다. 권한은 B의 보안 설정이 관리자만 허용한다. 비로그인 `401`, 일반 사용자 `403`(FR-026, SC-008). 응답은 `Cache-Control: no-store`. 오류 형식은 001 [common.md](../../001-alert-appearance/contracts/common.md)를 따른다. 실명은 가린 값만, 원본 응답은 주지 않는다.

## 1. `GET /api/admin/dashboard` — KPI와 동기화 상태

```json
{
  "activeAlerts": { "public": 3, "pendingReview": 1, "hidden": 1, "test": 2 },
  "sources": [
    {
      "source": "DISASTER_SMS",
      "verified": false,
      "unverifiedReason": "NO_DATA_YET",
      "verifiedAt": null,
      "lastCallAt": "2026-12-22T10:02:00+09:00",
      "lastResult": "OK_EMPTY",
      "lastSuccessAt": "2026-12-22T10:02:00+09:00",
      "consecutiveFailures": 0,
      "health": "OK"
    }
  ],
  "updatedAt": "2026-12-22T10:02:05+09:00"
}
```

- `health`: 연속 실패 0이면 `OK`, 1~2 `WARN`, 3 이상 또는 키 없음 `FAIL`.
- `lastResult`: [public-sources.md](public-sources.md) 4절의 값. `RATE_LIMITED`는 하루 호출 한도 초과다.
- 수색 인원·미처리 제보 수는 004의 `GET /api/admin/metrics`에서 화면이 따로 받는다(FR-025).

## 2. `GET /api/admin/alerts` — 관제용 경보 목록

- 진행 중(`ACTIVE`) 경보 전부. `visibility`, `source`, `incidentId`, `coordPrecision`, 좌표, 가린 실종자 정보, `missCount`, `lastSeenInSourceAt`, `expiresAt`, `extractStatus`를 준다. `statusLabel`은 관제 표시 문구다: `검증 대기`, `목록에서 사라짐 · 확인 필요`, `기한 만료 · 확인 필요`(FR-018b), 공개면 `null`.
- 쿼리 `visibility`로 거를 수 있다(`PENDING_REVIEW`, `HIDDEN_MISSING`, `HIDDEN_EXPIRED`).
- `PENDING_REVIEW` 경보는 변환 확인용으로 `rawMessage`와 `appearance` 전체를 함께 준다.

## 3. `POST /api/admin/sync/sources/{source}/verify` — 변환 확인

요청

```json
{ "alertId": 12, "result": "CORRECT" }
```

- `result`: `CORRECT`이면 출처를 검증됨으로 바꾸고 `verifiedBy`·`verifiedAt`을 남기며, 그 출처의 `PENDING_REVIEW` 경보를 모두 `PUBLIC`으로 바꾼다. `WRONG`이면 출처를 미검증(`MAPPING_WRONG`)으로 두고 경보는 그대로 둔다.
- `200`: 바뀐 출처 상태. `404 ALERT_NOT_FOUND`: 경보 없음 또는 다른 출처. `409 SOURCE_ALREADY_VERIFIED`. `409 EXTRACTION_PENDING`: 착의 추출이 끝나지 않은 경보로 `CORRECT`를 보냄(FR-010, 변환을 마친 결과만 확인한다. 추출 실패는 착의 미상으로 끝난 변환이라 받는다).

## 4. `POST /api/admin/incidents` — 같은 사건으로 연결

```json
{ "alertIds": [12, 15] }
```

- 출처가 서로 다른 진행 중 수집 경보 두 개. `TEST`는 안 된다. `201`: `incidentId`. `400 INVALID_LINK`, `409 ALREADY_LINKED`.

## 5. `DELETE /api/admin/incidents/{incidentId}` — 연결 풀기

- `204`. 경보와 수색 기록은 그대로, `incident_id`만 비운다(FR-019a). 사건이 없으면 `404 NOT_FOUND`.

## 수집 켜기

- 자동 수집은 `ondongne.sync.enabled`(기본 `true`, 테스트 프로필 `false`)로 켠다. 관리자 API로 즉시 수집을 부르는 기능은 두지 않는다.
