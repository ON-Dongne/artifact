# Data Model: 우리 동네 경보 알림

**Feature**: `007-neighborhood-alerts` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

## 공통 규칙

- 새 도메인 `push`가 아래 세 테이블을 가진다. `alerts`와 `users`에 외래 키를 두지 않고, 경보는 `AlertQueryService`로만 읽는다.
- 사용자 번호, 수색 번호, IP, 휴대폰의 정확한 위치를 담는 칸이 없다(FR-001, FR-003).
- 알림 글은 저장하지 않는다. 보낼 때마다 지금 경보로 만든다. 그래서 해제 때 지울 실종자 정보가 이 도메인에 없다(헌법 III).
- **Migration**: `../backend/src/main/resources/db/migration/push/V{구현 시각}__create_push_tables.sql`. 지금 마지막 번호 `V202612231431`보다 뒤여야 한다.

## 1. `PushDevice` (`push_devices`)

알림을 켠 휴대폰. 끄면 행을 지운다.

| Entity.field | Column | Type | Nullable | 설명 |
| --- | --- | --- | --- | --- |
| `PushDevice.id` | `device_id` | `BIGINT` | NO | PK, 자동 번호. 응답에 내보내지 않는다 |
| `PushDevice.endpointHash` | `endpoint_hash` | `CHAR(64)` | NO | 알림 주소의 SHA-256. Unique |
| `PushDevice.endpoint` | `endpoint` | `VARCHAR(1000)` | NO | 알림 주소. 이 값으로 알림을 보낼 수 있으므로 응답과 로그에 내보내지 않는다 |
| `PushDevice.p256dh` | `p256dh` | `VARCHAR(100)` | NO | 휴대폰의 공개 키(base64url) |
| `PushDevice.auth` | `auth` | `VARCHAR(32)` | NO | 암호화에 쓰는 값(base64url) |
| `PushDevice.regionCode` | `region_code` | `CHAR(10)` | NO | 법정동 또는 읍, 면 코드 |
| `PushDevice.regionName` | `region_name` | `VARCHAR(60)` | NO | 예: `서울 강남구 역삼동` |
| `PushDevice.regionLat`, `regionLng` | `region_lat`, `region_lng` | `NUMERIC(9,6)` | NO | 서버가 찾은 동의 대표 지점 |
| `PushDevice.radiusKm` | `radius_km` | `SMALLINT` | NO | `1`, `2`, `3`, `5` |
| `PushDevice.demoDevice` | `demo_device` | `BOOLEAN` | NO | 시연 휴대폰. 기본 `false` |
| `PushDevice.regionSetAt` | `region_set_at` | `TIMESTAMPTZ` | NO | 지금의 동네와 거리를 정한 시각. 처음 등록하거나 `region_code`, `radius_km`이 실제로 달라질 때만 바뀐다. 같은 값으로 다시 등록하거나 키, `demo_device`만 바뀌면 그대로 둔다 |

- **Index**: `(region_lat, region_lng)`. 5km 상자로 먼저 거르고 `GeoDistance`로 정확히 잰다.
- 같은 주소로 다시 등록하면 동네와 거리, 두 키만 바꾼다. `demo_device`는 그대로다.
- 애플로 가는 휴대폰인지는 `endpoint`의 호스트로 그때그때 본다. 따로 저장하지 않는다.

## 2. `PushAlert` (`push_alerts`)

경보마다 한 행. 이미 알렸는지와 대수만 담는다. 휴대폰을 가리키는 값이 없어 해제 뒤에도 남긴다.

| Entity.field | Column | Type | Nullable | 설명 |
| --- | --- | --- | --- | --- |
| `PushAlert.alertId` | `alert_id` | `BIGINT` | NO | PK, 논리 참조 |
| `PushAlert.test` | `is_test` | `BOOLEAN` | NO | TEST 경보인지. 해제된 뒤에도 제목에 `[TEST]`를 붙이고 시연 휴대폰만 고르는 데 쓴다 |
| `PushAlert.firstSeenAt` | `first_seen_at` | `TIMESTAMPTZ` | NO | 공개된 것을 처음 본 시각. 20초와 30분을 여기서부터 센다 |
| `PushAlert.targetedAt` | `targeted_at` | `TIMESTAMPTZ` | YES | 받을 휴대폰을 고른 시각. 채워지면 다시 고르지 않는다 |
| `PushAlert.sentCount`, `failedCount` | `sent_count`, `failed_count` | `INTEGER` | NO | 경보 알림을 전달 서비스가 받은 대수와 끝내 못 보낸 대수 |
| `PushAlert.releasedSentCount`, `releasedFailedCount` | `released_sent_count`, `released_failed_count` | `INTEGER` | NO | 해제 알림도 같은 방법으로 센다 |

## 3. `PushDelivery` (`push_deliveries`)

명세의 "보낸 기록"이면서 아직 할 일이다. 휴대폰과 경보마다 한 행이다.

| Entity.field | Column | Type | Nullable | 설명 |
| --- | --- | --- | --- | --- |
| `PushDelivery.deviceId` | `device_id` | `BIGINT` | NO | FK `push_devices`, `ON DELETE CASCADE` |
| `PushDelivery.alertId` | `alert_id` | `BIGINT` | NO | 논리 참조 |
| `PushDelivery.topic` | `topic` | `VARCHAR(32)` | NO | 임의 글자(base64url). 전달 서비스가 앞 메시지를 바꿀 때 쓴다 |
| `PushDelivery.withPerson` | `with_person` | `BOOLEAN` | NO | 실종자 정보를 담아 보내는 휴대폰인지. 애플은 기본 `false` |
| `PushDelivery.reached` | `reached` | `VARCHAR(8)` | NO | 경보 알림을 전달 서비스가 받았는지. `NO`, `MAYBE`(응답을 못 받음), `YES` |
| `PushDelivery.hiddenDone` | `hidden_done` | `BOOLEAN` | NO | 숨긴 뒤의 문구를 보냈거나 그만뒀는지 |
| `PushDelivery.pending` | `pending` | `VARCHAR(8)` | YES | 지금 보낼 것. `ALERT`, `HIDDEN`, `RELEASED`. 없으면 `null` |
| `PushDelivery.attempts` | `attempts` | `SMALLINT` | NO | 지금 보낼 것을 시도한 횟수 |
| `PushDelivery.nextAttemptAt` | `next_attempt_at` | `TIMESTAMPTZ` | YES | 다음에 보낼 시각 |
| `PushDelivery.giveUpAt` | `give_up_at` | `TIMESTAMPTZ` | YES | 이때까지 못 보내면 그만둔다 |

- **PK**: `(device_id, alert_id)`
- **Check**: `reached`와 `pending`의 값, `pending`이 있으면 `next_attempt_at`과 `give_up_at`도 있는지
- **Index**: `(pending, next_attempt_at)`은 보낼 것을 꺼낼 때, `(alert_id)`는 해제와 숨김을 볼 때 쓴다.

### 상태 변화

```text
공개된 경보를 봄 ─→ push_alerts 행 ─→ (옷차림과 위치 기다림) ─→ 받을 휴대폰 고르기
                                                                  │
                                                      push_deliveries 행: pending = ALERT
                                                                  │
      ┌───────────────────────────────┬───────────────────────────┴───────────┐
   2xx: reached = YES              시간 초과: reached = MAYBE               1시간 동안 거절만 받음
   pending 비움                     다시 보냄                                 행 삭제, 실패 1
      │                               │
      ├── 숨김: with_person이고 hidden_done이 아니면 pending = HIDDEN
      │         2xx 또는 하루 지남: hidden_done = true, pending 비움. 행은 남긴다
      │
      └── 해제: pending = RELEASED, give_up_at = 해제 시각 + 하루
                2xx: 행 삭제   하루 지남: 행 삭제, 실패 1

어느 단계든 404, 410 또는 알림 끄기: push_devices 행 삭제, 보낸 기록도 함께 삭제
```

- 해제를 봤을 때 `reached = NO`인 행은 보내지 않고 지운다. 경보 알림을 받지 않은 휴대폰이다.
- 숨긴 동안에는 `pending = ALERT`를 보내지 않는다. 1시간 안에 다시 보이면 보내고, 아니면 그만둔다.
- 시간 초과가 섞여 `MAYBE`인 채 1시간이 지나면 `pending`만 비우고 행은 남긴다. 실패로 세고, 해제하면 해제 알림을 보낸다.
- 해제할 때 한 휴대폰에 같은 사건의 행이 둘 이상이면 하나만 남기고 지운다. 남은 알림이 두 경보의 처음 알림을 모두 지운다.
- 결과를 적을 때 `pending`이 보낸 것과 같을 때만 고친다. 보내는 사이에 휴대폰이 알림을 껐으면 고칠 행이 없어 그대로 끝난다.

## 4. 저장하지 않는 것

| 값 | 어디에 있나 |
| --- | --- |
| 등록 횟수와 IP | 서버 메모리. 10분이 지나면 버린다. 서버를 다시 켜면 0부터 센다 |
| 전달 서비스 서명 키 | 서버 `.env`. 저장소와 DB에 넣지 않는다 |
| 알림을 켰다는 것과 동네, 거리 | 휴대폰의 `localStorage`에도 둔다. 서버 정보가 지워졌을 때 다시 등록하고, 화면을 바로 그리기 위해서다 |
| 끄기 요청을 못 보낸 알림 주소 | 휴대폰의 `localStorage`. 다음에 앱을 열 때 보내고 지운다 |

## 5. 다른 도메인이 달라지는 것

| 대상 | 달라지는 것 |
| --- | --- |
| `alerts`, `users`, 수색과 발길 테이블 | 변경 없음 |
| 005 파기 단계 | 변경 없음. 단계 수와 완료 조건이 그대로다 |
| `AlertQueryService`, `KakaoGeocoder` | 읽기 메서드를 더한다([contracts/push-delivery.md](./contracts/push-delivery.md) 6장) |
