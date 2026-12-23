# Contract: 화면과 서비스 워커

**Feature**: `007-neighborhood-alerts` | **Date**: 2026-12-23 | **Spec**: [spec.md](../spec.md)

## 1. `public/push-sw.js`

`vite.config.js`의 `workbox.importScripts`로 붙는 일반 스크립트다. 가져오는 모듈이 없고 화면 코드를 쓰지 않는다.

### `push`

모든 처리를 `event.waitUntil` 안에서 끝낸다.

| `kind` | 하는 일 |
| --- | --- |
| `ALERT` | `GET /api/alerts/{alertId}`를 3초까지 기다린다. `200`이고 `joinable`이면 `title`, `body`를, `404`면 `released`를, 그 밖에는 `plain`을 띄운다 |
| `HIDDEN` | 같은 경보의 알림이 떠 있으면 그 자리를 바꾼다. 떠 있는 알림이 하나도 없으면 소리 없이 띄웠다가 1초 뒤에 닫는다. 아무것도 띄우지 않으면 크롬이 기본 알림을 대신 띄운다([research.md](../research.md) 12장). 다른 경보의 알림이나 해제 알림이 떠 있으면 아무것도 하지 않는다 |
| `RELEASED` | `clear`에 든 경보의 알림을 모두 닫고 해제 알림을 띄운다 |

```js
showNotification(title, {
  body, tag: `alert-${alertId}`, silent, renotify: kind === 'RELEASED' && !silent,
  icon: '/pwa-192x192.png', badge: '/push-badge.png', lang: 'ko',
  data: { app: 'ondongne', kind, alertId },
})
```

- `silent`는 받은 값이 `true`이거나 띄우는 순간의 한국 시각이 21:00부터 07:00 사이면 `true`다.
- `tag`가 듣지 않는 브라우저를 위해 띄우기 전에 같은 경보의 알림을 `close()`한다.
- 상태 확인이 `404`면 이미 해제된 뒤에 늦게 온 것이다. 해제 글을 소리 없이 띄우고 `kind`를 `RELEASED`로 적는다.
- 상태를 확인한 응답은 저장하지 않는다. 화면에 적는 것은 서버가 보낸 글뿐이다.

### `notificationclick`

1. 알림을 닫는다.
2. 앱 창이 이미 열려 있으면 그 창을 앞으로 가져오고 `{ type: 'OPEN_ALERT', alertId }`를 보낸다. 창의 주소를 바꾸거나 새로 고치지 않는다. 진행 중인 수색의 위치 기록이 끊기지 않게 하기 위해서다(FR-011).
3. 열린 창이 없으면 `/alerts/{alertId}?from=push`를 새로 연다.

## 2. 알림에서 상세로

- `App.vue`가 `OPEN_ALERT`를 받으면 `openFromPush`로 `?from=push`를 붙여 상세를 연다. 수색 화면은 아래에 그대로 있다. 보고 있던 경보면 화면을 쌓지 않고 다시 불러온다.
- 새로 연 창의 첫 화면이 `?from=push`면 홈을 바닥에 깔고 상세를 그 위에 연다. 휴대폰의 뒤로 가기와 화면의 뒤로 가기 모두 홈으로 간다. `utils/navigation.js`의 `settleFromPush`가 한다. 주소만 바꾸고 홈을 그리지 않으므로 위치 권한을 묻지 않는다. 상세 화면은 알림으로 들어왔다는 것을 기억해 두고 주소의 `from`은 지운다.
- 알림으로 들어온 상세가 `404`면 "경보가 해제됐어요"(C6)를 보인다. 지금은 바로 연 주소의 `404`가 해제인지 없는 번호인지 몰라 "종료되었거나 없는 경보예요"로 나온다. 알림을 보낸 경보는 공개된 적이 있으므로 `404`는 해제다.

## 3. `composables/usePushAlerts.js`와 `utils/pushState.js`

```js
pushState({ config, supported, ios, standalone, permission, saved })
// 'HIDDEN'         서버 설정이 꺼져 있음. 알림과 관련된 것을 보이지 않는다
// 'NEEDS_INSTALL'  홈 화면에 추가하지 않은 아이폰
// 'UNSUPPORTED'    알림을 받을 수 없는 브라우저
// 'BLOCKED'        휴대폰에서 알림을 막음
// 'ON', 'OFF'
```

위에서부터 먼저 맞는 것을 쓴다. 단위 시험을 둔다.

| 동작 | 순서 |
| --- | --- |
| `turnOn(region, radiusKm)` | 누른 즉시 `Notification.requestPermission()` → `pushManager.subscribe({ userVisibleOnly: true, applicationServerKey })` → `PUT /push/subscription` → 휴대폰에 저장. 서버 저장이 실패하면 방금 만든 구독도 취소한다 |
| `change(region, radiusKm)` | `PUT /push/subscription`. 휴대폰에 구독이 없으면 새로 만든다 |
| `turnOff()` | 알림 주소를 끌 목록에 적기 → `unsubscribe()` → 떠 있는 우리 알림 모두 닫기 → 저장한 값 지우기 → `POST /push/subscription/off`. 서버가 답하지 않아도 이 휴대폰에서는 바로 꺼지고, 끌 목록에 남은 주소는 다음에 앱을 열 때 다시 보낸다 |
| `syncOnOpen()` | 앱을 열 때 한 번. 아래 4장 |

- 등록하거나 바꾼 답을 기다리는 사이에 끄면 늦게 온 답을 저장하지 않고, 그 주소를 서버에서 한 번 더 지운다(FR-007). 앱을 열 때의 다시 등록이 끝나기 전에 켜거나 바꾸면 그 뒤에 이어서 한다.
- 아이폰은 권한 창이 누른 동작에서 바로 이어져야 한다. 공개 키와 동 정보는 창을 열 때 미리 받아 둔다.
- 서비스 워커는 `navigator.serviceWorker.ready`를 기다린다. 개발 서버(`npm run dev`)에는 서비스 워커가 없으므로 `UNSUPPORTED`다. 목 자료로는 `ON`, `OFF` 화면을 볼 수 있게 한다.

## 4. 앱을 열 때 (`syncOnOpen`)

1. 떠 있는 알림 중 `ALERT`와 `HIDDEN`마다 `GET /api/alerts/{alertId}`를 부르고 `404`면 닫는다(FR-017a). 앱을 다시 앞으로 가져왔을 때도 한다. 확인하지 못하면 그대로 둔다.
2. 켜 두었는데 휴대폰이 알림을 막았으면 저장한 값을 지우고 꺼짐으로 보인다.
3. 켜 두었는데 서버가 그 주소를 모르거나 서명 키가 바뀌었으면 구독을 다시 만들어 등록한다. 실패하면 꺼짐으로 보인다.
4. 보내지 못한 끄기 요청이 있으면 다시 보낸다.

화면이 해제를 알게 됐을 때도 그 경보의 알림을 닫는다. 어느 화면에서 알든 수색 저장소의 `releasedAlertIds`에 남으므로 `App.vue`가 이 목록을 지켜본다. `$onAction`으로 `handleAlertReleased`를 듣지 않는다. 저장소 안에서 부른 것은 알려 주지 않아, 통신이 돌아와 해제를 알게 됐을 때 알림이 남는다. `ondongne:alert-released`는 보내는 곳이 없는 이름이라 쓰지 않는다. 이 과정의 실패는 화면에 알리지 않는다. 경보를 보는 데 지장이 없다(FR-019).

## 5. 동네 찾기 (`utils/region.js`)

```js
regionAt({ lat, lng })   // { code, name, short } 또는 null. 좌표를 소수 셋째 자리로 줄여 묻는다
findRegions(query)       // [{ code, name, short }]. 법정동과 읍, 면만. 같은 곳은 하나로
```

- `short`는 화면에 쓰는 마지막 이름(`역삼동`)이다. 이름이 같은 동이 있으므로 찾은 목록에는 `name`을 함께 보인다.
- 휴대폰 위치는 시민이 "지금 위치로 찾기"를 누르거나 이미 허용한 때만 쓴다. 우리 서버로 보내지 않는다.

## 6. 화면 파일

| 파일 | 하는 일 | 시안 |
| --- | --- | --- |
| `components/push/PushHomeCard.vue` (새) | 홈의 안내와 켠 직후의 안내(FR-005). 화면을 가리지 않고 켠 휴대폰에는 보이지 않는다(FR-002) | P1, P3, 받을 수 없는 브라우저 |
| `components/push/PushOnNotice.vue` (새) | 켠 직후의 안내. 홈과 마이가 함께 쓴다 | P3 |
| `components/push/PushSetupSheet.vue` (새) | 동네와 거리 고르기, 바꾸기, 끄기. `PushHelpSheet`와 함께 `App.vue`에 한 번만 둔다. 거리는 1, 2, 3, 5km 중 2km가 먼저 골라져 있다(FR-004) | P2 |
| `components/push/PushHelpSheet.vue` (새) | 아이폰 순서, 다시 켜는 방법(FR-018) | 갈림 두 장 |
| `components/push/PushMyRow.vue` (새) | 마이의 한 줄. 로그인과 관계없이 보인다(FR-006) | C4, 마이 로그인 전 |
| `components/admin/DemoDevicePanel.vue` (새) | "이 휴대폰으로 TEST 알림 받기" | 갈림, 시연 휴대폰 등록 |
| `components/admin/PushCounts.vue` (새) | "알림 12대 보냄, 1대 실패" | C1 |
| `api/push.js` (새) | [push-api.md](./push-api.md)의 여섯 요청과 목 자료 | |
| `HomeView.vue`, `MyView.vue`, `App.vue` | 위 컴포넌트를 끼우고 `syncOnOpen`을 부른다 | |
| `AdminToolsView.vue`, `AdminDashboardView.vue` | 관리자 컴포넌트 두 개를 끼운다 | |
| `MockAlertView.vue` | "알림은 보내지 않아요."를 "알림은 시연 휴대폰에만 보내요."로 고친다 | |
| `AlertDetailView.vue` | `from=push`로 들어온 `404` | C6 |
| `public/push-badge.png` (새) | 안드로이드 상태 표시줄의 단색 그림 | |

## 7. 문구

| 곳 | 문구 |
| --- | --- |
| 홈 안내 | 우리 동네에 경보가 뜨면 알려 드릴까요? / 앱을 열지 않아도 알림으로 와요. 로그인은 안 해도 돼요. |
| 고르는 창 | 고른 동네만 저장하고, 지금 위치는 따라가지 않아요 |
| 켠 직후 | 역삼동 2km 안에 경보가 뜨면 알려 드릴게요 / 같은 경보는 떴을 때와 해제됐을 때, 두 번만 보내요. 밤 9시부터 아침 7시까지는 소리 없이 와요. 끄는 곳은 마이예요. |
| 켠 직후, 시연 휴대폰 | 위 문구에 "시연 휴대폰으로 등록돼 있어 [TEST] 알림도 와요."를 더한다 |
| 동네를 확인하지 못함 | 지금은 동네를 확인할 수 없어요. 잠시 뒤 다시 눌러 주세요. |
| 너무 많이 등록함 | 잠시 뒤 다시 시도해 주세요. |
| 시연 휴대폰 등록, 알림이 꺼진 휴대폰 | 먼저 이 휴대폰에서 우리 동네 알림을 켜 주세요 |

- 한 화면에 "두 번"이라고 적은 뒤 숨긴 뒤의 문구가 오는 경우는 명세 FR-014a대로 안내하지 않는다.
- 누르는 곳은 44px 이상이고 360px 폭에서 깨지지 않는다(FR-022). 켜짐과 꺼짐은 색만으로 구분하지 않고 글자로도 적는다.
