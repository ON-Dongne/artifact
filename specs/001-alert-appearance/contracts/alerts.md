# 경보 조회 계약 (C3)

**소유**: 001 · A · **쓰는 쪽**: 001 홈·상세, 002 수색 시작, 004 제보·밀집도, 003 관제

공개 API다. 로그인 없이 부른다. 오류 형식은 [common.md](./common.md)를 따른다. 해제된 경보는 어떤 응답에도 나오지 않는다(FR-019).

## `GET /api/alerts` — 진행 중 경보 목록 (S-01)

### 요청

| 쿼리 | 필수 | 설명 |
| --- | --- | --- |
| `lat`, `lng` | 함께 | 시민 위치. 둘 다 없으면 위치 없음으로 처리한다. 하나만 있으면 `400` |
| `radiusKm` | | `1`, `2`, `3`, `5` 중 하나. 없으면 `2`. 위치가 없으면 무시한다 |

### 동작

| 조건 | 결과 |
| --- | --- |
| 위치 있음 | `status = ACTIVE`이고 마지막 목격 지점까지 직선거리 ≤ `radiusKm`인 경보. `distanceKm` 오름차순 |
| 위치 없음 | `status = ACTIVE`인 경보 전체. `issuedAt` 내림차순. `distanceKm`는 `null` |
| 해당 없음 | `200 []` |

### 응답 `200`

```json
[
  {
    "alertId": 1,
    "source": "TEST",
    "isTest": true,
    "status": "ACTIVE",
    "regionName": "서울특별시 강남구 역삼동",
    "lastSeenAddr": "역삼공원 정문",
    "lastSeenLat": 37.5006,
    "lastSeenLng": 127.0364,
    "issuedAt": "2026-12-21T14:05:00+09:00",
    "distanceKm": 0.4,
    "missingPerson": {
      "nameMasked": "김○○",
      "gender": "M",
      "age": 78,
      "photoUrl": "/api/alerts/1/photo"
    },
    "appearanceTags": ["검정 반소매", "남색 반바지", "흰머리"],
    "extractStatus": "SUCCESS"
  }
]
```

| 필드 | 설명 |
| --- | --- |
| `isTest` | `source == "TEST"`. 화면은 TEST 배지를 붙인다(FR-004) |
| `distanceKm` | 소수 첫째 자리. 위치가 없으면 `null` |
| `missingPerson.photoUrl` | 사진이 없으면 `null`. 화면은 대체 이미지를 쓴다 |
| `appearanceTags` | 카드용 착의 태그. 미상이 아닌 상의·하의·신발·특징만, 최대 4개. 추출 중·실패면 `[]` |
| `extractStatus` | `PENDING`, `SUCCESS`, `FAILED` |

`searcherCount`(frontend 목에 있음)는 001이 주지 않는다. 004가 밀집도와 함께 더할지 정한다.

## `GET /api/alerts/{alertId}` — 경보 상세 (S-02)

### 응답 `200` (진행 중일 때만)

```json
{
  "alertId": 1,
  "source": "TEST",
  "isTest": true,
  "sourceLabel": "TEST · 모의 발령",
  "status": "ACTIVE",
  "regionName": "서울특별시 강남구 역삼동",
  "lastSeenAddr": "역삼공원 정문",
  "lastSeenLat": 37.5006,
  "lastSeenLng": 127.0364,
  "rawMessage": "[실종경보] 역삼공원 정문에서 배회 중 실종된 김○○ 씨(남, 78세)를 찾습니다. 170cm, 마른 체형, 검정 반소매, 남색 반바지, 흰머리.",
  "issuedAt": "2026-12-21T14:05:00+09:00",
  "missingPerson": {
    "nameMasked": "김○○",
    "gender": "M",
    "age": 78,
    "missingAt": "2026-12-21T13:30:00+09:00",
    "photoUrl": "/api/alerts/1/photo"
  },
  "appearance": {
    "extractStatus": "SUCCESS",
    "heightCm": 170,
    "bodyType": { "text": "마른", "level": "THIN" },
    "top": { "text": "검정 반소매", "colorKey": "black" },
    "bottom": { "text": "남색 반바지", "colorKey": "navy" },
    "shoes": null,
    "features": "흰머리"
  }
}
```

| 필드 | 설명 |
| --- | --- |
| `sourceLabel` | 출처 표시 문구. TEST는 `TEST · 모의 발령`, 실제 경보는 003이 기관명을 넣는다(FR-015) |
| `missingPerson` | 실종자 정보. 선택 항목을 넣지 않았으면 그 필드가 `null`이고, 화면은 "미상"으로 표시한다 |
| `appearance` | `extractStatus`가 `PENDING`이나 `FAILED`면 나머지 필드는 모두 `null`이다 |
| `appearance.*` 가 `null` | 미상. 화면은 칩 "미상"과 3D 회색 `#9CA3AF`로 그린다 |
| `bodyType.level` | `THIN`, `AVERAGE`, `HEAVY` 또는 `null`(미상). `text`는 원문 표현이며, 단계가 미상이어도 칩에 보인다(clarify Q5) |
| `colorKey` | 색 키. 사전은 서버의 `appearance/lexicon.json`이다. 화면은 키를 3D 색으로 바꾸기만 한다 |

### 오류

| 조건 | 응답 |
| --- | --- |
| 없는 경보, 해제된 경보 | `404 ALERT_NOT_FOUND`. 두 경우의 본문이 같다 |

화면은 `404`를 받으면 실종자 정보 없이 "종료되었거나 없는 경보입니다" 안내만 보여 주고, 그 경보 번호를 세션의 종료 확인 목록에 넣는다([research 2-3](../research.md#2-3-늦게-도착한-응답과-뒤로-가기-fr-020)).

## `GET /api/alerts/{alertId}/photo` — 실종자 사진

- 진행 중 경보에 사진이 있으면 `200`과 이미지 본문을 주고, `Content-Type`은 원본 형식이다. `Cache-Control: no-store`를 붙인다.
- 사진이 없거나 경보가 해제·부재면 `404 ALERT_NOT_FOUND`이다.

## B가 쓰는 방법

- 수색 시작(002)은 시작 전에 상세를 다시 불러 `200`인지 본다. `404`면 시작하지 않는다(헌법 I "경보가 해제되면 수색을 시작하지 않는다").
- 서버 안에서 경보 상태가 필요하면 `alert` 도메인의 조회 서비스 메서드 `AlertQueryService.isActive(alertId)`를 부른다. `alerts` 테이블을 직접 읽지 않는다(기능 분담 3장).
