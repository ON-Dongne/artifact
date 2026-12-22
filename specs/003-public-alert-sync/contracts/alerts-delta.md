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
| `joinable` | 새 필드 | `visibility == PUBLIC`이면 `true`. 사건에 묶인 긴급재난문자 경보는 같은 사건의 진행 중 안전Dream 경보(대표)도 `PUBLIC`이어야 `true`(3절). 화면은 `false`일 때 수색 참여 버튼을 끄고 "현재 새 참여를 받지 않는 경보" 안내 |
| `missingPerson.missingAt` | `null` 가능 | 화면은 "미상" |

- 사진 `GET /api/alerts/{alertId}/photo`는 상세와 같은 조건으로 `200`/`404`.

## 3. 002·004에 주는 시민 요청 판정

003은 `AlertQueryService`에 판정 메서드 두 개를 더한다. 기존 `isActive`, `isReleased`는 뜻을 바꾸지 않는다.

| 메서드 | `true` 조건 | 뜻 |
| --- | --- | --- |
| `isJoinable(long alertId)` | `ACTIVE`이고 `PUBLIC` | 새 수색 참여를 받는다 |
| `isCitizenVisible(long alertId)` | `ACTIVE`이고 `PUBLIC`, `HIDDEN_MISSING`, `HIDDEN_EXPIRED` 중 하나 | 시민 상세가 `200`인 경보. 시민 쪽 요청을 받는다 |

visibility별 결과(FR-005a, FR-018a):

| visibility | `isActive` | `isCitizenVisible` | `isJoinable` |
| --- | --- | --- | --- |
| `PUBLIC` | `true` | `true` | `true` |
| `HIDDEN_MISSING`, `HIDDEN_EXPIRED` | `true` | `true` | `false` |
| `PENDING_REVIEW` | `true` | `false` | `false` |
| (`RELEASED`, 없음) | `false` | `false` | `false` |

사건에 묶인 경보(FR-018, research 3-5): 긴급재난문자 경보가 같은 사건의 진행 중 안전Dream 경보와 묶여 있으면 `isJoinable`과 상세 `joinable`은 자기 결과에 대표의 `isJoinable`을 함께 건다. 대표가 `HIDDEN_MISSING`·`HIDDEN_EXPIRED`면 묶인 문자 경보도 새 참여가 `409 ALERT_NOT_JOINABLE`이고 진행 중 수색은 계속된다. 대표가 해제됐거나 관리자가 연결을 풀면 자기 `visibility`만 본다. `isCitizenVisible`은 연결과 상관없이 자기 `visibility`만 본다(검증 전 경보를 연결로 열지 않는다, FR-005a).

시민 쪽 입구에서 쓰는 판정과 거부 응답:

| 입구 | 주인 | 지금 | 바꾼 뒤 | 거부 응답 |
| --- | --- | --- | --- | --- |
| 수색 시작 `POST /api/searches` | B(002) | `isActive` | `isJoinable` | `PENDING_REVIEW`는 없는 경보와 같은 `404 ALERT_NOT_FOUND`. 숨긴 경보(`HIDDEN_MISSING`, `HIDDEN_EXPIRED`)는 `409 ALERT_NOT_JOINABLE`("현재 새 참여를 받지 않는 경보입니다."), 새 세션을 만들지 않는다 |
| 제보 등록 `POST /api/alerts/{alertId}/reports` | B(004 `ReportService`) | `isActive` | `isCitizenVisible` | 없는 경보 번호와 같은 응답(004 계약의 비활성 응답 그대로) |
| 공개 밀집도 `GET /api/alerts/{alertId}/density` | B(004 `DensityQueryService`) | `isActive` | `isCitizenVisible` | `404 ALERT_NOT_FOUND` |
| 공개 실시간 `ws(s)://<host>/ws/alerts/{alertId}` | B(004 `PublicAlertWebSocketHandler`) | `isActive` | `isCitizenVisible` | close `4404` |

- **검증 전 경보는 없는 경보와 구분되지 않아야 한다.** 응답 코드, 본문, close 코드가 없는 경보 번호와 같다(FR-005a). `ALERT_RELEASED` 신호는 `isReleased`가 `true`일 때만 보낸다.
- **숨긴 경보의 수색 시작 거부는 해제·없음과 다른 코드로 준다.** 상세가 보이는 경보이므로 화면이 `ALERT_NOT_JOINABLE`을 받으면 해제 처리(수색 상태 비우기)를 하지 않고 "새 참여를 받지 않는 경보" 안내만 보여 준다. 코드 추가와 화면 처리는 B(002)가 한다.
- **숨긴 경보는 시민 쪽 요청을 그대로 받는다.** 제보, 밀집도, 실시간 연결이 열려 있고 막히는 것은 새 수색 참여뿐이다(FR-018a).
- **위치 전송·종료·재전송, 내부 집계(`DensityRefreshService`), 관리자 API는 `isActive`를 그대로 쓴다.** 검증 전 경보에는 수색 시작이 막혀 있어 수색 기록이 생기지 않는다. 관리자는 관제 화면에서 검증 전 경보를 본다.
- **`isReleased` 자가 파기 경로는 바뀌지 않는다.** 판정을 바꾼 뒤에도 `isReleased`가 `true`면 지금처럼 파기와 해제 신호를 실행한다.
- **반영 주인은 B다.** 002·004 코드에 반영하고, 위 표의 거부를 확인하는 서버 자동 테스트를 같은 MR에 둔다(spec 확인 방법). 003 서버 MR에는 이 변경을 짝 MR로 적는다. 짝 MR이 병합되기 전에는 FR-005a를 완료로 적지 않는다.
