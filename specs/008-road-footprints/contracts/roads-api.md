# Contract: 주변 길 조회와 길 단위 발길 응답

**Feature**: `008-road-footprints` | **Date**: 2026-12-23 | **Spec**: [spec.md](../spec.md)

## 1. 주변 길 조회 (새로 만듦)

### `GET /api/alerts/{alertId}/roads`

- **인증**: 필요 없음. `SecurityConfig`의 공개 조회 목록에 더한다(헌법 I).
- **전제 검사**: `/density`와 같다. `isCitizenVisible`이 `false`면 `404 ALERT_NOT_FOUND`이고, `isReleased`가 `true`일 때만 파기를 다시 부른다.
- **헤더**: `Cache-Control: no-store`

```json
{
  "alertId": 12,
  "status": "READY",
  "roadVersion": "20261223-1",
  "pieces": [
    { "id": "123456-0", "kind": "ALLEY", "path": [[37.50012, 127.03641], [37.50025, 127.0365]] },
    { "id": "888-2", "kind": "OTHER", "path": [[37.5003, 127.037], [37.50041, 127.03715]] }
  ],
  "attribution": { "text": "© OpenStreetMap contributors", "url": "https://www.openstreetmap.org/copyright" }
}
```

| `status` | 언제 | `pieces` | 화면 |
| --- | --- | --- | --- |
| `READY` | 정확한 목격 지점이 있고 그 자리의 길 자료가 있음 | 500m 안의 조각 | 간 길과 점선 |
| `NO_EXACT_LOCATION` | `coordPrecision`이 `REGION`이나 `NONE` | 빈 배열 | 간 길만. 정확한 목격 지점이 알려지지 않았다고 안내 |
| `NO_ROAD_DATA` | 그 자리의 길 자료가 없음 | 빈 배열 | 네모 칸. 골목 표시를 할 수 없다고 안내 |

- `LINK` 조각은 넣지 않는다.
- 간 길인지 아닌지는 이 응답에 넣지 않는다. 화면이 2장의 응답과 합친다.
- 목격 지점은 `AlertQueryService.getActiveDetail`에서 읽는다. 001 코드는 바꾸지 않는다.

## 2. 발길 조회 (004에 더함)

### `GET /api/alerts/{alertId}/density`

기존 필드는 그대로 두고 `roads`를 더한다.

```json
{
  "alertId": 12,
  "updatedAt": "2026-12-23T21:40:12+09:00",
  "cells": [{ "cellHash": "wydm61x2", "participantCount": 1, "level": 1 }],
  "roads": {
    "roadVersion": "20261223-1",
    "lines": [
      { "id": "123456-0", "participantCount": 3, "level": 2, "path": [[37.50012, 127.03641], [37.50025, 127.0365]] }
    ],
    "offRoadCells": [{ "cellHash": "wydm61x8", "participantCount": 1, "level": 1 }]
  }
}
```

- `roads`가 `null`이면 화면은 `cells`를 그린다. 다음 셋 중 하나일 때다.
  - 서버에 길 자료가 하나도 없다.
  - 정확한 목격 지점이 있는데 그 자리의 길 자료가 없다.
  - 정확한 목격 지점이 없고, 공개된 발길이 있는 자리 모두에 길 자료가 없다. 이때 띠만 덩그러니 남지 않게 네모 칸으로 보인다.
- `cells`는 대신 표시용으로 계속 보낸다. 화면이 주변 길을 받지 못했을 때도 쓴다.
- `offRoadCells`는 길 밖이거나 길 자료가 없는 자리의 기록이다(FR-013). 화면은 네모로 그리지 않고 연한 띠로 잇는다. 걸은 순서를 알 수 없게 `cellHash` 순으로 보낸다.
- `updatedAt`은 네모 칸과 길 결과 중 늦은 시각이다.
- **넣지 않는 것**: 004의 금지 필드에 더해, 가린 구간이나 확실하지 않은 구간이 있었다는 표시, 걸은 방향, 조각 사이의 순서. `lines`는 `id` 순으로 보낸다.

### `DENSITY_UPDATED` (WebSocket)

위와 같은 `roads`를 더한다. 다른 필드와 `ALERT_RELEASED`는 004 그대로다.

## 3. 본인 길 (002에 더함)

`GET /api/searches/active`, `GET /api/searches/{sessionId}`, `POST /api/alerts/{alertId}/searches`, `POST /api/searches/{sessionId}/tracks`의 응답에 `myRoad`를 더한다. 기존 `segments`는 그대로다.

```json
{
  "myRoad": {
    "roadVersion": "20261223-1",
    "lines": [{ "id": "123456-0", "path": [[37.50012, 127.03641], [37.50025, 127.0365]] }],
    "loose": [[[37.5003, 127.0366], [37.50034, 127.0367]]]
  }
}
```

- 세션 주인에게만 준다. 이미 있는 주인 확인을 그대로 쓴다.
- 공개 지연과 시작, 끝 가림을 적용하지 않는다(FR-004, FR-010).
- `loose`는 길에 확실히 맞지 않은 부분의 실제 위치다. 방금 걸은 끝부분도 여기에 들어가므로 선이 늦게 따라오지 않는다.
- 맞출 수 없으면 `myRoad`는 `null`이고 화면은 지금처럼 `segments`를 그린다.

## 4. 오류

| 상황 | 응답 | 화면 |
| --- | --- | --- |
| 없는 경보, 해제된 경보, 검증 전 경보 | `404 ALERT_NOT_FOUND` | 선과 점선을 지우고 004의 종료 처리 |
| `/roads`만 실패(네트워크, `5xx`) | | 네모 칸과 안내. 참여는 막지 않고 다음 재동기화 때 다시 받는다 |
| `/density`의 `roadVersion`이 `/roads`와 다름 | | `/roads`를 다시 받는다. 그동안 간 길은 `lines`의 모양으로 그린다 |

## 5. nginx

`/api/alerts/{alertId}/roads`와 `/api/alerts/{alertId}/density`에만 `gzip on`과 `gzip_types application/json`을 더한다. 둘은 로그인 없이 보는 공개 응답이다. 나머지 `/api/` 응답은 로그인 토큰이 섞일 수 있어 압축하지 않는다. 500m 안의 길이 118KB에서 16KB로 줄어든다(역삼동 표본). 접속 로그 형식은 바꾸지 않는다.
