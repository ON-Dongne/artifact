# 공개 경보 조회 변경 계약 (001 C3에 더함)

001 [contracts/alerts.md](../../001-alert-appearance/contracts/alerts.md)의 응답 모양은 그대로 두고 값과 필드를 더한다. 기존 필드 이름은 바꾸지 않는다.

## 1. `GET /api/alerts` — 목록

- 대상: `status = ACTIVE`이고 `visibility = PUBLIC`인 경보. 반경 조회는 `coordPrecision`이 `NONE`인 경보를 뺀다(반경 없이 부르면 포함).
- 연결된 사건(`incident_id`)은 한 장으로 나오고 대표는 안전Dream 경보다.

| 필드 | 바뀜 | 값 |
| --- | --- | --- |
| `source` | 값 추가 | `TEST`, `DISASTER_SMS`, `SAFE182` |
| `isTest` | 그대로 | `source == TEST` |
| `sources` | 새 필드 | 사건에 묶인 출처 목록. 단독 경보는 `[source]` |
| `coordPrecision` | 새 필드 | `EXACT`, `REGION`, `NONE` |
| `lastSeenLat`, `lastSeenLng`, `lastSeenAddr`, `distanceKm` | `null` 가능 | `NONE`이면 `null` |

## 2. `GET /api/alerts/{alertId}` — 상세

- `200`: `status = ACTIVE`이고 `visibility`가 `PUBLIC`, `HIDDEN_MISSING`, `HIDDEN_EXPIRED` 중 하나.
- `404 ALERT_NOT_FOUND`: 없음, `RELEASED`, `PENDING_REVIEW`(001과 같은 응답, 구분하지 않음).

| 필드 | 바뀜 | 값 |
| --- | --- | --- |
| `sourceLabel` | 값 추가 | `긴급재난문자`, `안전Dream`, 연결되면 `안전Dream · 긴급재난문자` |
| `sources`, `coordPrecision` | 새 필드 | 목록과 같다 |
| `joinable` | 새 필드 | `visibility == PUBLIC`이면 `true`. 화면은 `false`일 때 수색 참여 버튼을 끄고 "현재 새 참여를 받지 않는 경보" 안내 |
| `missingPerson.missingAt` | `null` 가능 | 화면은 "미상" |

- 사진 `GET /api/alerts/{alertId}/photo`는 상세와 같은 조건으로 `200`/`404`.

## 3. 002에 주는 참여 가능 여부

- `AlertQueryService.isJoinable(long alertId)`: `ACTIVE`이고 `PUBLIC`이면 `true`.
- 002의 수색 **시작**은 `isActive` 대신 `isJoinable`을 쓴다. 거부 응답은 002가 정한다.
- 위치 전송·종료·재전송은 `isActive`를 그대로 쓴다. 숨긴 경보의 기존 수색은 끊기지 않는다(FR-018a).
- 반영 주인: B(002 코드). 003 서버 MR에 이 변경을 짝 MR로 적는다.
