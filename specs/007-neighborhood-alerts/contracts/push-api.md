# Contract: 알림 등록과 관리자 API

**Feature**: `007-neighborhood-alerts` | **Date**: 2026-12-23 | **Spec**: [spec.md](../spec.md)

## 공통

- 응답은 모두 `Cache-Control: no-store`다. 오류 모양은 001의 `ErrorResponse`를 쓴다.
- `endpoint`, `p256dh`, `auth`는 응답, 오류 글, 로그에 넣지 않는다.
- 1장부터 4장까지는 로그인하지 않아도 부른다. 로그인 토큰이 와도 쓰지 않는다. 5장과 6장은 `ADMIN`만 부른다.

## 1. `GET /api/push/config`

```json
{ "enabled": true, "publicKey": "BP4z9KsN6nGR..." }
```

서명 키가 없거나 두 키가 서로 맞지 않으면 `{ "enabled": false, "publicKey": null }`이다. 화면은 알림과 관련된 것을 모두 숨긴다.

## 2. `PUT /api/push/subscription` (켜기, 바꾸기)

```json
{
  "endpoint": "https://...",
  "keys": { "p256dh": "...", "auth": "..." },
  "regionCode": "1168010100",
  "regionName": "서울 강남구 역삼동",
  "radiusKm": 2
}
```

성공하면 `200`이다. 같은 `endpoint`면 동네와 거리를 바꾼다. 동네와 거리가 그대로면 `region_set_at`을 바꾸지 않는다([data-model.md](../data-model.md) 1장).

```json
{ "enabled": true, "regionCode": "1168010100", "regionName": "서울 강남구 역삼동", "radiusKm": 2, "demoDevice": false }
```

| 상황 | 응답 |
| --- | --- |
| `radiusKm`이 1, 2, 3, 5가 아님, 키 길이나 모양이 틀림, 빈 값 | `400 INVALID_INPUT` |
| 허용한 전달 서비스가 아님, `https`가 아님, 다른 포트 | `400 PUSH_SERVICE_NOT_ALLOWED` |
| 이름으로 찾은 동의 코드가 `regionCode`와 다르거나 없음 | `400 REGION_NOT_FOUND` |
| 같은 IP에서 10분에 30번을 넘김 | `429 TOO_MANY_REQUESTS`, `Retry-After` |
| 카카오 주소 검색이 답하지 않음, 서명 키 없음 | `503 PUSH_UNAVAILABLE` |

- 요청에 좌표를 받는 칸이 없다. 대표 지점은 서버가 찾는다.
- 횟수 제한을 가장 먼저 본다. 넘긴 요청은 카카오를 부르지 않는다.

## 3. `POST /api/push/subscription/status`

```json
{ "endpoint": "https://..." }
```

등록돼 있으면 2장의 응답과 같고, 없으면 `200`에 `{ "enabled": false }`다.

## 4. `POST /api/push/subscription/off`

본문은 3장과 같다. 휴대폰 정보와 보낸 기록을 지우고 `204`를 준다. 이미 없어도 `204`다.

## 5. `PUT /api/admin/push/demo-device` (`ADMIN`)

```json
{ "endpoint": "https://...", "demoDevice": true }
```

성공하면 `200`에 2장의 응답이다. 알림을 켜지 않은 휴대폰이면 `404 PUSH_DEVICE_NOT_FOUND`다. 누가 등록했는지는 저장하지 않고 로그에도 남기지 않는다.

## 6. `GET /api/admin/push/alerts/{alertId}` (`ADMIN`)

```json
{ "alertId": 128, "sent": 12, "failed": 1, "waiting": 0, "releasedSent": 0, "releasedFailed": 0 }
```

- `sent`는 전달 서비스가 받은 대수다. 휴대폰에 도착한 대수가 아니다.
- 알린 적이 없는 경보는 모두 `0`이다. 동네, 거리, 휴대폰을 알 수 있는 값은 넣지 않는다(FR-021).

## 7. 보안 설정과 nginx

- `SecurityConfig`의 공개 경로에 `GET /api/push/config`, `PUT /api/push/subscription`, `POST /api/push/subscription/status`, `POST /api/push/subscription/off`를 더한다. `/api/admin/**`은 그대로 관리자만이다.
- `deploy/nginx.conf`의 `/api/`에 `proxy_set_header X-Real-IP $remote_addr;`를 더한다. 등록 제한은 이 값을 쓰고, 없으면(로컬) 연결한 주소를 쓴다.
- `/push-sw.js`에 `Cache-Control: no-cache`를 준다.
