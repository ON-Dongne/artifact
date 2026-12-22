# Contract: 목격 제보, 관리자 피드, 관제 지표 및 파기 (F18, F20, C4, 003 연동)

**Feature**: `004-density-report` | **Date**: 2026-12-21 | **Spec**: [spec.md](../spec.md)

## 1. 시민 목격 제보 등록

### `POST /api/alerts/{alertId}/reports`

- **인증**: 로그인 필수 (`ROLE_USER` 또는 `ROLE_ADMIN`). 비로그인 요청은 `401 UNAUTHORIZED` (`T-4`).
- **경보 상태 검증 (`T-4`, `T-7`, 003 `contracts/alerts-delta.md` 3절 연동)**:
  - `AlertQueryService.isCitizenVisible(alertId)`가 `false`이면:
    - `isReleased(alertId)`가 `true`일 때만 `ReportPurgeService.purgeByAlertId(alertId)` 멱등 실행.
    - `409 ALERT_RELEASED` 반환 (`PENDING_REVIEW` 검증 전 경보는 파기 없이 없는 경보 번호와 동일한 응답, `HIDDEN_MISSING` 및 `HIDDEN_EXPIRED`는 등록 허용, DB 저장 및 사진 저장 `0건`).
- **지원 콘텐츠 타입**: 단일 경로에서 **두 가지 모두** 지원한다.
  1. `application/json` (사진 없음 또는 사진 실패 시 선전송 폴백)
  2. `multipart/form-data` (`memo`, `lat`, `lng`, `seenAt`, 선택 `photo` 파트)
- **검증 규칙**:
  - `memo`: 필수, 앞뒤 공백 제거 후 `1 ~ 1000자` (`400 INVALID_INPUT`)
  - `lat`: 필수, `-90 ~ 90` (`400 INVALID_INPUT`)
  - `lng`: 필수, `-180 ~ 180` (`400 INVALID_INPUT`)
  - `seenAt`: 선택, ISO-8601 시각 (생략 시 서버 현재 KST 시각 사용)
  - `photo` (multipart 선택): 허용 확장자/MIME `jpg`(`image/jpeg`), `png`(`image/png`), `webp`(`image/webp`), 최대 `5MB`. 미허용 형식 `400 UNSUPPORTED_PHOTO_FORMAT`, `5MB` 초과 `413 PAYLOAD_TOO_LARGE`.
- **사진 저장 규칙**: `${ondongne.upload-dir}/reports/{alertId}/{uuid}.{ext}`. 경로 탈출 방지(`normalize()` + `startsWith(rootDir)`). DB에는 상대 경로 `reports/{alertId}/{uuid}.{ext}`만 저장한다.
- **요청 예시 (`application/json`)**:

```json
{
  "lat": 37.501234,
  "lng": 127.037891,
  "seenAt": "2026-12-21T21:35:00+09:00",
  "memo": "버스정류장 앞 횡단보도 쪽으로 이동하는 모습을 보았습니다."
}
```

- **응답 `201 Created`**:

```json
{
  "reportId": 105,
  "alertId": 12,
  "createdAt": "2026-12-21T21:35:10+09:00"
}
```

- **비공개 원칙**: 시민 응답에는 `status`, `photoPath`, 타인의 제보 정보 등을 포함하지 않는다.
- **실시간 연동**: 커밋 후(`afterCommit`) `AlertRealtimePublisher.publishReportUpdated(alertId, reportId, "CREATED", "UNHANDLED", unhandledReports)`와 `publishKpiUpdated`를 관리자 채널에만 발행한다.

## 2. 관리자 제보 피드 및 처리 (`ROLE_ADMIN` 전용, T-5)

모든 `/api/admin/**` 요청은 비로그인 `401`, 일반 시민 `403`으로 차단된다.

### `GET /api/admin/alerts/{alertId}/reports`

- **응답 `200 OK` (최신순: `created_at DESC, report_id DESC`)**:

```json
{
  "alertId": 12,
  "unhandledCount": 2,
  "reports": [
    {
      "reportId": 105,
      "alertId": 12,
      "lat": 37.501234,
      "lng": 127.037891,
      "seenAt": "2026-12-21T21:35:00+09:00",
      "memo": "버스정류장 앞 횡단보도 쪽으로 이동하는 모습을 보았습니다.",
      "hasPhoto": true,
      "photoUrl": "/api/admin/reports/105/photo",
      "status": "UNHANDLED",
      "handledBy": null,
      "handledAt": null,
      "createdAt": "2026-12-21T21:35:10+09:00"
    }
  ]
}
```

- 경보가 공식 해제(`isReleased`)된 상태면 `ReportPurgeService.purgeByAlertId(alertId)` 실행 후 빈 목록(`reports: []`, `unhandledCount: 0`) 또는 `404 ALERT_NOT_FOUND` 반환.

### `GET /api/admin/reports/{reportId}/photo`

- **인증**: `ROLE_ADMIN` 필수 (정적 파일 경로로 직접 노출하지 않고 이 API로만 제공).
- **응답**: 원본 `Content-Type`(`image/jpeg`, `image/png`, `image/webp`)과 바이너리 본문. `Cache-Control: no-store`.
- 제보 또는 사진 파일이 없거나 경보가 해제됐으면 `404 REPORT_NOT_FOUND` 반환.

### `PATCH /api/admin/reports/{reportId}/status` (Q3=A 양방향 되돌리기)

- **요청 본문**:

```json
{
  "status": "FORWARDED"
}
```

- `status`: `UNHANDLED`, `FORWARDED`, `HIDDEN` 중 하나 (잘못된 값은 `400 INVALID_INPUT`).
- **전이 규칙**: 모든 상태 간 양방향 전이를 허용한다 (`UNHANDLED <-> FORWARDED <-> HIDDEN`).
  - `FORWARDED` 또는 `HIDDEN` 변경 시 `handledBy = adminUserId`, `handledAt = nowKst()`.
  - `UNHANDLED`로 되돌리면 `handledBy = null`, `handledAt = null`로 초기화되고 미처리 제보 수 집계에 다시 반영된다.
- **응답 `200 OK`**:

```json
{
  "reportId": 105,
  "alertId": 12,
  "status": "UNHANDLED",
  "handledBy": null,
  "handledAt": null,
  "unhandledReports": 3
}
```

- **실시간 연동**: 커밋 후 관리자 채널에 `REPORT_UPDATED(action="STATUS_CHANGED")`와 `KPI_UPDATED`를 발행한다.

## 3. 관제 연동 지표 (003 연동)

### `GET /api/admin/metrics`

- **인증**: `ROLE_ADMIN` 필수
- **쿼리 파라미터**: `alertId` (선택. 지정하면 해당 경보 기준, 생략하면 전체 진행 중 경보 기준)
- **응답 `200 OK`**:

```json
{
  "alertId": 12,
  "activeSearchers": 7,
  "unhandledReports": 3,
  "updatedAt": "2026-12-21T21:42:00+09:00"
}
```

### `AdminMetricsQueryService` (내부 Java 서비스)

`003` 관제 컨트롤러나 서비스가 직접 호출할 수 있다.

```java
public interface AdminMetricsQueryService {
    AdminMetrics getMetrics(Long alertId);
}

public record AdminMetrics(Long alertId, long activeSearchers, long unhandledReports, OffsetDateTime updatedAt) {}
```

- `activeSearchers`: `search_sessions`에서 `status = 'ACTIVE'`인 서로 다른 `user_id` 수 (단, `alertId` 지정 시 해당 경보 기준, 미지정 시 `AlertQueryService.isActive`인 경보들의 합산).
- `unhandledReports`: `reports`에서 `status = 'UNHANDLED'`인 행 수.

## 4. `ReportPurgeService` (`C4`용)

패키지: `com.ondongne.report.application`

```java
@Transactional(propagation = Propagation.REQUIRES_NEW)
public ReportPurgeResult purgeByAlertId(long alertId);

public record ReportPurgeResult(long alertId, int deletedReports, int deletedPhotoFiles) {}
```

- `pg_advisory_xact_lock(alertId)` 획득 후:
  1. `reports`에서 `alert_id` 대상 행들의 `photo_path` 목록 조회.
  2. DB 행 전량 삭제(`DELETE FROM reports WHERE alert_id = :alertId`).
  3. 물리 사진 파일 및 빈 디렉터리 `${ondongne.upload-dir}/reports/{alertId}` 삭제 (경로 탈출 검증 포함).
- **멱등성 (`T-7`)**: 재호출 시 오류 없이 `ReportPurgeResult(alertId, 0, 0)` 반환.
- 로그에는 `alertId`, 삭제 건수만 남기고 메모 원문, 좌표, 파일명은 남기지 않는다(헌법 III).

## 5. 오류 코드 (`ErrorCode.java` 추가분)

| 코드 | HTTP | 메시지 |
| --- | --- | --- |
| `REPORT_NOT_FOUND` | `404` | 제보를 찾을 수 없습니다. |
| `UNSUPPORTED_PHOTO_FORMAT` | `400` | 지원하지 않는 사진 형식입니다. (jpg, png, webp만 가능) |
