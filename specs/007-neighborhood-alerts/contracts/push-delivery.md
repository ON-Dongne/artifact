# Contract: 알림 내용과 보내기

**Feature**: `007-neighborhood-alerts` | **Date**: 2026-12-23 | **Spec**: [spec.md](../spec.md)

## 1. 휴대폰이 받는 내용

암호화를 푼 뒤의 JSON이다. 서버의 `PushMessageComposer`가 만들고 `push-sw.js`가 읽는다.

```json
{
  "v": 1,
  "kind": "ALERT",
  "alertId": 128,
  "clear": [128],
  "silent": false,
  "title": "[TEST] 우리 동네에서 실종된 분을 찾고 있어요",
  "body": "78세 남성 · 검정 반소매, 남색 반바지\n역삼공원 정문 · 우리 동네에서 300m",
  "plain": { "title": "[TEST] 우리 동네에 실종경보가 떴어요", "body": "눌러서 자세히 볼 수 있어요." },
  "released": { "title": "[TEST] 경보가 해제됐어요", "body": "함께 살펴봐 주셔서 고마워요." }
}
```

- `kind`는 `ALERT`, `HIDDEN`, `RELEASED`다. `plain`과 `released`는 `ALERT`에만 있다.
- `clear`는 떠 있으면 닫을 경보 번호다. `RELEASED`에서는 같은 사건의 모든 경보다.
- 모르는 `v`나 `kind`가 오면 `title`과 `body`만 그대로 보인다.
- JSON은 `1900`바이트를 넘지 않는다. 암호화하기 전에 `2048`바이트로 길이를 맞춘다.

## 2. 문구

TEST 경보는 모든 제목 앞에 `[TEST] `를 붙인다. 이름, 사진 주소, 경보 원문은 어디에도 넣지 않는다.

| 종류 | 제목 | 내용 |
| --- | --- | --- |
| 경보, 정보 있음 | 우리 동네에서 실종된 분을 찾고 있어요 | 아래 두 줄 |
| 경보, 정보 없음 | 우리 동네에 실종경보가 떴어요 | 눌러서 자세히 볼 수 있어요. |
| 숨긴 뒤 | 경보 상태가 바뀌었어요 | 눌러서 지금 상태를 확인해 주세요. |
| 해제 | 경보가 해제됐어요 | 함께 살펴봐 주셔서 고마워요. |

경보 내용의 첫 줄은 나이와 성별, 옷이고 둘째 줄은 장소와 거리다. 모르는 것은 그 자리를 비우지 않고 뺀다.

| 항목 | 규칙 |
| --- | --- |
| 나이와 성별 | `78세 남성`, `78세`, `남성`. 둘 다 모르면 뺀다 |
| 옷 | `extract_status`가 `SUCCESS`일 때 `top`과 `bottom`의 원문 표기. 하나마다 30자까지 |
| 장소 | `last_seen_addr`, 없으면 `region_name`. 40자까지 |
| 거리 | `EXACT`일 때만. 1km 미만은 100m 단위(가장 작은 값 100m), 그 이상은 `1.4km`처럼 |
| 두 줄이 모두 빔 | 정보 없는 경보의 제목과 내용을 쓴다 |

`with_person`이 `false`인 휴대폰에는 `title`과 `body`에도 정보 없는 문구를 넣는다. 서비스 워커에서 가리는 것이 아니라 아예 보내지 않는다.

## 3. 전달 서비스로 보내는 요청

```http
POST {endpoint}
Authorization: vapid t={JWT}, k={공개 키}
Content-Encoding: aes128gcm
Content-Type: application/octet-stream
TTL: 86400
Urgency: high
Topic: {push_deliveries.topic}
```

| 종류 | `TTL` | `Urgency` |
| --- | ---: | --- |
| `ALERT` | 86400 (하루) | `high` |
| `HIDDEN` | 604800 (7일) | `normal` |
| `RELEASED` | 604800 (7일) | `high` |

- 암호화는 [RFC 8291](https://www.rfc-editor.org/rfc/rfc8291)을 따른다. 보낼 때마다 새 키 쌍과 새 salt를 쓴다. 5장 예시를 자동 시험으로 둔다.
- 서명은 [RFC 8292](https://www.rfc-editor.org/rfc/rfc8292)를 따른다. `aud`는 전달 서비스의 주소, `exp`는 12시간 뒤(규격의 한도는 24시간), `sub`는 사이트 주소다. 같은 서비스에는 만든 JWT를 다시 쓴다.
- 3xx를 따라가지 않는다. 연결 3초, 전체 5초를 넘기면 시간 초과다.
- 응답별 처리와 다시 보내는 간격은 [research.md](../research.md) 8장, 상태 변화는 [data-model.md](../data-model.md) 3장에 있다.

## 4. 5초마다 하는 일

앞 차례가 끝난 뒤 다음 차례를 센다. 한 단계가 실패해도 나머지를 한다.

1. **해제**: 보낸 기록이 있는 경보가 해제됐으면 `RELEASED`를 넣는다.
2. **숨김**: `with_person`으로 보낸 경보가 `isJoinable`이 아니면 `HIDDEN`을 넣는다.
3. **공개**: `isJoinable`인 경보 중 처음 보는 것을 적고, 기다림([research.md](../research.md) 7장)이 끝난 것의 받을 휴대폰을 고른다.
   - TEST 경보는 `demo_device`인 휴대폰만, 그 밖의 경보는 모든 휴대폰이 대상이다.
   - 동의 대표 지점에서 경보 위치까지가 고른 거리 이하인 휴대폰만 고른다.
   - 같은 사건의 다른 경보로 이미 행이 있는 휴대폰은 뺀다.
   - 경보를 처음 본 뒤에 알림을 켜거나 동네, 거리를 바꾼 휴대폰은 뺀다(`region_set_at`이 `first_seen_at`보다 뒤). 앱을 열 때 같은 값으로 다시 등록한 휴대폰은 `region_set_at`이 그대로라 빠지지 않는다. 서버에서 정보가 지워져 새로 등록한 휴대폰은 새로 켠 것으로 본다.
4. **보내기**: `RELEASED`, `HIDDEN`, `ALERT` 순서로 64건을 꺼내 16개씩 동시에 보낸다. 64건이 꽉 찼으면 쉬지 않고 1번부터 다시 한다.

차례마다 10분이 지난 등록 횟수와 IP를 버린다. 서버가 오래 꺼져 있었어도 해제와 숨김은 한 번은 보낸다. 서명 키를 뺀 서버는 보내지 않지만, 해제한 지 하루가 지난 기록은 지운다(FR-017).

HTTP를 기다리는 동안 DB 연결을 잡지 않는다. 보내기 직전의 상태로 판단하므로, 1번에서 해제를 본 경보의 `ALERT`는 나가지 않는다.

## 5. 설정

`ondongne.push.*`. 자동 시험에서는 `scheduler-enabled`를 끄고 한 차례씩 직접 부른다.

| 키 | 기본 | `.env` |
| --- | --- | --- |
| `public-key`, `private-key` | 없음. 없으면 기능을 끈다 | `ONDONGNE_PUSH_PUBLIC_KEY`, `ONDONGNE_PUSH_PRIVATE_KEY` |
| `subject` | 없음. 비었거나 `https:`, `mailto:`가 아니면 기능을 끈다 | `ONDONGNE_PUSH_SUBJECT`(사이트 주소) |
| `apple-details` | `false` | `ONDONGNE_PUSH_APPLE_DETAILS` |
| `allowed-hosts` | [research.md](../research.md) 9장의 네 개 | |
| `poll-interval` | `5s` | |
| `extract-wait`, `region-wait`, `location-wait` | `20s`, `5s`, `30m` | |
| `night-start`, `night-end` | `21:00`, `07:00` (`Asia/Seoul`) | |
| `register-limit`, `register-window` | `30`, `10m` | |
| `scheduler-enabled` | `true` | |

- 키는 base64url로 적는다. 공개 키 65바이트, 개인 키 32바이트다. 서버가 뜰 때 서명하고 확인해 보고, 맞지 않으면 기능을 끄고 `push disabled reason=KEY_MISMATCH`만 남긴다. 키가 없으면 `NO_KEY`, 사이트 주소가 없으면 `NO_SUBJECT`다.
- 키 만들기는 `tools/push/VapidKeys.java`를 서버에서 실행해 `.env`에 바로 넣는다. 값을 화면, 대화, MR에 옮기지 않는다.
- 키를 바꾸면 그때까지 켠 휴대폰이 모두 알림을 받지 못한다. 앱을 다시 열면 새 키로 다시 등록한다([frontend-push.md](./frontend-push.md) 3장).

## 6. 다른 도메인에서 쓰는 것

| 메서드 | 상태 | 쓰는 곳 |
| --- | --- | --- |
| `AlertQueryService.isJoinable(alertId)` | 있음 | 공개와 숨김을 볼 때 |
| `AlertQueryService.listPublicWithDetails()` | 새로. 진행 중 `PUBLIC` 경보를 실종자, 착의와 함께. 이미 있는 저장소 조회를 감싼다 | 공개를 볼 때, 글을 만들 때 |
| `AlertQueryService.findReleasedAt(alertId)` | 새로. 해제된 경보의 해제 시각, 아니면 빈 값 | 해제를 볼 때 |
| `AlertQueryService.findAlertIdsInSameIncident(alertId)` | 새로. 자기 번호를 포함한다. 해제된 경보도 넣는다 | 사건마다 한 번, `clear` |
| `KakaoGeocoder.findRegion(name)` | 새로. 법정동 코드, 이름, 대표 지점. 못 찾으면 빈 값, 카카오가 답하지 않으면 예외 | 등록 |

## 7. 로그

`push alert alertId=128 kind=ALERT sent=12 failed=1 gaveUp=1 removed=0 elapsedMs=840`처럼 경보와 종류마다 한 줄이다. 관제의 실패 대수에는 끝내 못 보낸 휴대폰과 주소가 없어진 휴대폰(404, 410)이 들어가고, 숨긴 뒤의 문구는 세지 않는다. 거절한 등록은 `push register rejected reason=SERVICE host=...`로 호스트 이름만 남긴다. 새 브라우저가 쓰는 주소를 목록에 더하기 위해서다.
