# 공통 계약 (C1)

**소유**: 001 · A · **쓰는 쪽**: 모든 서버 API와 화면

`02_design/api.md`의 공통 규칙을 이어받고, 001에서 바뀐 점만 표시한다. B가 002 plan에서 쓰는 API도 이 형식을 따른다.

## 경로와 형식

- 서버 API는 `/api`로 시작한다. 배포 환경에서는 화면과 같은 출처(nginx가 `/api`를 서버로 넘김)라 CORS가 필요 없다. 개발 환경의 허용 출처는 `ONDONGNE_CORS_ORIGINS`로 정한다.
- JSON 필드는 camelCase로 쓴다. 이름은 DB 열을 따른다(`last_seen_addr` → `lastSeenAddr`).
- 시각은 ISO 8601에 시간대를 붙여 쓴다. 서버는 `+09:00`으로 내보낸다(예: `2026-12-21T14:05:00+09:00`).
- 성공 응답은 데이터를 감싸지 않고 그대로 준다. 만들면 `201`, 본문이 없으면 `204`.
- 경보 조회 응답(목록·상세·사진)에는 `Cache-Control: no-store`를 붙인다. **(001 추가)**

## 오류 응답

```json
{
  "status": 400,
  "code": "INVALID_INPUT",
  "message": "입력값을 확인해 주세요.",
  "fieldErrors": [
    { "field": "missingAt", "reason": "REQUIRED" }
  ]
}
```

| 필드 | 설명 |
| --- | --- |
| `status` | HTTP 상태 코드와 같다 |
| `code` | 화면이 분기에 쓰는 고정 문자열 |
| `message` | 사용자에게 그대로 보여 줄 수 있는 한국어 문장. 입력 원문, 좌표, 내부 예외 문구를 넣지 않는다 |
| `fieldErrors` | `400 INVALID_INPUT`일 때만. `reason`은 `REQUIRED`, `INVALID_FORMAT`, `OUT_OF_RANGE`, `TOO_LARGE`, `UNSUPPORTED_TYPE` **(001 추가)** |

### 코드 목록

| 상태 | 코드 | 쓰는 곳 |
| --- | --- | --- |
| 400 | `INVALID_INPUT` | 모든 입력 검증 |
| 401 | `UNAUTHORIZED` | 로그인 필요 (B의 보안 설정이 만든다) |
| 403 | `FORBIDDEN` | 권한 없음 (B의 보안 설정이 만든다) |
| 404 | `ALERT_NOT_FOUND` | 없는 경보와 **해제된 경보** 모두. 둘을 구별하지 않는다 **(001 변경)** |
| 404 | `NOT_FOUND` | 없는 API 경로. 경보의 404와 섞지 않는다 **(001 추가)** |
| 405 | `METHOD_NOT_ALLOWED` | 지원하지 않는 요청 방식 **(001 추가)** |
| 409 | `SEED_ALREADY_ACTIVE` | 진행 중인 시드 경보가 있는데 다시 만들려 할 때 **(001 추가)** |
| 413 | `PAYLOAD_TOO_LARGE` | 업로드 크기 초과 |
| 500 | `INTERNAL_ERROR` | 그 밖의 서버 오류. 스택 트레이스는 응답과 로그 본문에 넣지 않는다 |

`ALREADY_SEARCHING`, `SESSION_ENDED`, `ALERT_RELEASED` 같은 수색 쪽 코드는 002가 정한다.

## 인증 (C2 임시 가정, 주인 002 · B)

- 화면은 로그인 뒤 `Authorization: Bearer {accessToken}`을 붙인다.
- `/api/admin/**`는 관리자만 쓴다. 검사는 B의 보안 설정이 경로 단위로 건다.
- `GET /api/alerts`, `GET /api/alerts/{alertId}`, `GET /api/alerts/{alertId}/photo`는 인증 없이 열린다.

B가 002 plan에서 바꾸면 이 절을 고친다.
