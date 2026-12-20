# 관리자 경보 계약 (F01, C8)

**소유**: 001 · A · **권한**: 관리자만(`/api/admin/**`, 검사는 B의 보안 설정 — [common.md](./common.md#인증-c2-임시-가정-주인-002--b))

경로는 스토리보드 v2 5-6절의 `POST /api/admin/alerts/mock`을 따른다. 해제(`PATCH /api/admin/alerts/{alertId}/resolve`)는 005가 정한다.

## `POST /api/admin/alerts/mock` — 모의 경보 발령 (S-09)

### 요청 `multipart/form-data`

| 파트 | 필수 | 내용 |
| --- | --- | --- |
| `data` | ✓ | JSON(아래) |
| `photo` | | JPEG·PNG·WebP, 5MB 이하 |

```json
{
  "lastSeenLat": 37.5006,
  "lastSeenLng": 127.0364,
  "lastSeenAddr": "역삼공원 정문",
  "rawMessage": "[실종경보] 역삼공원 정문에서 ... 170cm, 마른 체형, 검정 반소매, 남색 반바지, 흰머리.",
  "missingAt": "2026-12-21T13:30:00+09:00",
  "missingPerson": { "nameMasked": "김○○", "gender": "M", "age": 78 }
}
```

| 필드 | 필수 | 규칙 |
| --- | --- | --- |
| `lastSeenLat`, `lastSeenLng` | ✓ | 지도에서 찍은 좌표 |
| `lastSeenAddr` | ✓ | 1~200자. 화면이 카카오 좌표→주소로 채우고 관리자가 고칠 수 있다 |
| `rawMessage` | ✓ | 1~1000자 |
| `missingAt` | ✓ | 현재 시각 이전 |
| `missingPerson.nameMasked` | | 최대 20자 |
| `missingPerson.gender` | | `M`, `F` |
| `missingPerson.age` | | 0~120 |

frontend 목에 있던 `sendPush`, `targetType`은 받지 않는다(FR-005 알림 없음, spec 엔터티에 대상 구분 없음).

### 응답 `201`

```json
{ "alertId": 7, "status": "ACTIVE", "isTest": true, "extractStatus": "PENDING" }
```

- 저장 직후 응답하고, 착의 추출은 뒤에서 진행한다([research 3-2](../research.md#3-2-호출-방식과-제한-시간-fr-010)).
- 발령 화면은 `GET /api/alerts/{alertId}`를 2초 간격으로 최대 15번 불러 `appearance.extractStatus`가 `PENDING`이 아니게 되면 결과를 보여 준다. 이 화면에는 수정 기능이 없다(FR-011).
- 실제 시민에게 어떤 알림도 보내지 않는다(FR-005).

### 오류

| 조건 | 응답 |
| --- | --- |
| 필수 항목 누락·형식 오류 | `400 INVALID_INPUT` + `fieldErrors` (예: `[{ "field": "missingAt", "reason": "REQUIRED" }]`) |
| 사진 형식 | `400 INVALID_INPUT`, `reason: UNSUPPORTED_TYPE` |
| 사진 크기 | `413 PAYLOAD_TOO_LARGE` |
| 비로그인 / 관리자 아님 | `401` / `403`. 경보는 만들어지지 않는다(T-1) |

## `POST /api/admin/alerts/mock/seed` — 시드 경보 다시 만들기 (FR-006a)

본문 없음.

| 조건 | 응답 |
| --- | --- |
| 진행 중인 시드 경보 없음 | `201 { "alertId": 12, "status": "ACTIVE", "isTest": true, "extractStatus": "SUCCESS" }`. 새 번호로 만든다. 해제된 이전 시드는 그대로 둔다 |
| 진행 중인 시드 경보 있음 | `409 SEED_ALREADY_ACTIVE`, 메시지 "진행 중인 시드 경보가 이미 있습니다." |
| 비로그인 / 관리자 아님 | `401` / `403`(T-1) |

시드 내용은 서버 리소스 `seed/test-alert.json`이다. 착의 결과도 같은 파일에 있어 언어 모델을 부르지 않는다.
