# Implementation Plan: 우리 동네 경보 알림

**Branch**: `docs/007-neighborhood-alerts` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

## Summary

로그인하지 않은 시민이 동네와 거리를 고르면, 그 안에 실종경보가 뜰 때와 해제될 때 휴대폰으로 알려 준다. 브라우저 표준 웹 푸시로 우리 서버가 직접 보내고, 내용은 휴대폰만 풀 수 있게 암호화한다. 서버는 고른 동과 대표 지점만 알고 휴대폰의 위치와 계정은 모른다.

알림 작업은 5초마다 경보의 지금 상태를 보고 보낼 것을 찾는다. 발령, 수집, 해제 코드는 알림을 부르지 않으므로 알림이 모두 실패해도 늦어지지 않는다. 서버가 다시 떠도 이어서 보낸다.

가장 불확실한 부분은 아이폰에서 처음 알림을 지울 수 있는지다. 확인하기 전까지 아이폰에는 실종자 정보를 적지 않고 보낸다. 되는 것이 확인되면 설정 하나로 바꾼다. 실제 휴대폰으로 볼 세 가지와 그 전의 기본값은 [research.md](./research.md) 12장에 있다.

## Technical Context

**Language/Version**: 서버 Java 17, 화면과 서비스 워커 JavaScript

**Primary Dependencies**: Spring Boot 4.2.1, Vue 3.5, Vite 8, Pinia 4, `vite-plugin-pwa`(지금의 `generateSW` 그대로), Kakao Maps JavaScript SDK, 카카오 로컬 API. 서버와 화면에 새로 더하는 라이브러리는 없다

**Storage**: PostgreSQL 16에 테이블 3개 추가(`push_devices`, `push_alerts`, `push_deliveries`, Flyway `push/`)

**Testing**: JUnit 5, Spring Boot Test, Testcontainers PostgreSQL(T-1~T-8), `node --test`, `npm run lint`, `npm run build`, 실제 안드로이드와 아이폰, 상대(A) 재현

**Target Platform**: Docker와 nginx로 배포한 Linux 서버, 안드로이드 크롬과 삼성 인터넷, 홈 화면에 추가한 iOS 16.4 이상 앱

**Project Type**: 저장소가 나뉜 웹 서비스(`../backend`, `../frontend`)

**Performance Goals**: 공개된 뒤 10번 중 9번 이상 1분 안 도착(SC-002), 누른 뒤 3초 안 상세(SC-004), 해제 1분 뒤 남은 정보 0건(SC-005)

**Constraints**: 전달 서비스가 내용과 동네를 알 수 없음, 로그에 알림 주소와 알림 글 금지, 해제와 파기를 늦추지 않음, 실사용자에게 시험 알림 금지, 서명 키는 서버 `.env`에만

**Scale/Scope**: 새 API 6개, 테이블 3개, 새 서버 도메인 1개, 새 화면 컴포넌트 6개와 고치는 화면 7개. 서버 한 대, 켠 휴대폰 1,000대까지를 기준으로 본다

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### 설계 전

| 헌법 원칙 | 판정 | 근거 |
| --- | --- | --- |
| I. 조회와 참여 권한 구분 | PASS, A 확인 필요 | 헌법은 "마이 설정은 인증 후"라고 적었고 이 기능은 마이에서 로그인 없이 알림을 바꾼다. 계정이 아니라 그 휴대폰에만 붙는 설정이라 헌법의 마이 설정에 들지 않는다고 보았다. 관리 기능은 서버에서 권한을 검사한다 |
| II. 원문과 통행 기록 한계 | PASS | 원문에 없는 옷은 적지 않는다. 이름과 사진을 넣지 않는다 |
| III. 경보 해제와 원자료 파기 | PASS | 해제하면 처음 알림을 바꾸거나 지운다. 지울 수 있는지 모르는 휴대폰에는 처음부터 정보를 보내지 않는다 |
| IV. 한 사람이 한 기능 완수 | PASS | B가 서버, 화면, 시험을 맡고 A가 검증한다 |
| V. 실제 공공 API 검증 경계 | PASS | 숨김과 만료를 해제로 알리지 않는다. TEST 경보는 시연 휴대폰에만 보낸다 |

### 설계 후

| 헌법 원칙 | 판정 | 확인 |
| --- | --- | --- |
| I | PASS | 로그인 없이 부르는 API는 네 개이고 모두 그 휴대폰의 알림만 다룬다. 시연 휴대폰 등록과 대수 조회는 `/api/admin` 아래에 있다 |
| II | PASS | 옷은 `SUCCESS`일 때 원문 표기만 쓴다. 거리는 정확한 위치일 때만 적는다 |
| III | PASS | 알림 글을 저장하지 않는다. 늦게 도착한 알림은 띄우기 직전에 상태를 확인하고, 확인하지 못하면 정보를 보이지 않는다. 보낸 기록은 해제 알림을 받은 즉시, 늦어도 하루 뒤에 지운다. 005의 단계와 완료 조건은 그대로다 |
| IV | PASS | 다른 사람이 맡은 부분에 닿는 것은 아래 "함께 확인할 것"에 적었다 |
| V | PASS | 해제 시각이 있는 경보에만 해제 알림을 보낸다. 조회 실패로는 아무것도 보내지 않는다 |

## Project Structure

### Documentation (this feature)

```text
specs/007-neighborhood-alerts/
├── spec.md
├── checklists/requirements.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── tasks.md
└── contracts/
    ├── push-api.md          # 등록, 끄기, 시연 휴대폰, 대수
    ├── push-delivery.md     # 알림 내용과 문구, 보내기, 설정, 다른 도메인에서 쓰는 것
    └── frontend-push.md     # 서비스 워커, 화면 파일, 문구
```

### Source Code (sibling repositories)

```text
../backend/
├── tools/push/VapidKeys.java                          # (새) 서명 키를 만들어 .env에 넣는다
├── deploy/nginx.conf                                  # /api/에 X-Real-IP, /push-sw.js no-cache
├── .env.example                                       # 키 이름과 설명
└── src/
    ├── main/java/com/ondongne/
    │   ├── push/api/PushController.java               # (새) 켜기, 상태, 끄기
    │   ├── push/api/AdminPushController.java          # (새) 시연 휴대폰, 대수
    │   ├── push/application/PushDeviceService.java    # (새) 등록과 지우기
    │   ├── push/application/PushCountService.java     # (새) 관제 화면의 보낸 대수
    │   ├── push/application/RegisterLimiter.java      # (새) 10분에 30번
    │   ├── push/application/PushPlanner.java          # (새) 해제, 숨김, 공개를 찾아 보낼 것을 적는다
    │   ├── push/application/PushSender.java           # (새) 보내고 결과를 적는다
    │   ├── push/application/PushMessageComposer.java  # (새) 알림 글
    │   ├── push/config/PushProperties.java, PushWorker.java # (새) 설정과 5초 작업
    │   ├── push/domain/                               # (새) PushDevice, PushAlert, PushDelivery, PushKind, PushGateway, PushServiceHosts
    │   ├── push/infra/WebPushGateway.java, WebPushCrypto.java, VapidSigner.java # (새) 전달 서비스로 보내기, 암호화, 서명
    │   ├── push/infra/PushDeviceRepository.java, PushAlertRepository.java, PushDeliveryRepository.java # (새) 저장
    │   ├── alert/application/AlertQueryService.java   # 읽기 메서드 세 개
    │   ├── alert/sync/infra/KakaoGeocoder.java        # 동 이름으로 코드와 대표 지점
    │   ├── auth/infra/SecurityConfig.java             # 공개 경로 네 개
    │   └── common/error/ErrorCode.java                # 오류 다섯 개
    ├── main/resources/application.yml                 # ondongne.push
    ├── main/resources/db/migration/push/              # (새) 테이블 세 개
    └── test/java/com/ondongne/push/                   # T-1~T-8, 암호화, 문구, 로그

../frontend/
├── public/push-sw.js, push-badge.png                  # (새) 받기와 누르기
├── vite.config.js                                     # importScripts, globIgnores
├── scripts/check-push-sw.mjs                          # (새) 빌드한 sw.js에 붙었는지 확인
└── src/
    ├── api/push.js, mocks/push.js                     # (새)
    ├── api/client.js                                  # 로그인 토큰을 붙이지 않는 선택값
    ├── composables/usePushAlerts.js                   # (새)
    ├── utils/pushState.js, pushClient.js, region.js 와 시험 # (새) 상태, 켜기와 끄기 순서, 동네 찾기
    ├── utils/pushDevice.js                            # (새) 브라우저의 알림 기능과 화면 확인용 목
    ├── utils/pushSw.test.js                           # (새) push-sw.js 시험
    ├── utils/kakaoMap.js                              # 시험에서 가짜 지도를 쓸 수 있게 키를 부를 때 읽는다
    ├── utils/navigation.js                            # 알림으로 처음 열었을 때 홈을 바닥에
    ├── components/push/                               # (새) 다섯 개
    ├── components/admin/DemoDevicePanel.vue, PushCounts.vue # (새)
    ├── components/common/RadiusPicker.vue             # 거리 버튼 모양을 시안에 맞춘다
    ├── App.vue
    └── views/HomeView.vue, MyView.vue, AlertDetailView.vue,
              admin/AdminToolsView.vue, admin/AdminDashboardView.vue, admin/MockAlertView.vue
```

**Structure Decision**: 서버에 새 도메인 `push`를 만든다. 경보는 `AlertQueryService`로 읽기만 하고 다른 도메인은 `push`를 부르지 않는다. 그래서 이 도메인을 통째로 꺼도 나머지가 그대로 돈다.

## 구현 순서

1. `feature/007-base`(서버만): 설정, 테이블, 암호화와 서명, 보내기, 등록 API, 등록 제한. 가짜 전달 서비스로 시험한다. 키가 없으면 꺼져 있어 달라지는 것이 없다.
2. `feature/007-us1`: 시안 네 곳 맞추기, 동네 찾기, 켜기와 바꾸기와 끄기, 홈과 마이. 끄면 떠 있던 알림을 닫는 것까지.
3. `feature/007-us2`: 공개된 경보 찾기, 기다림, 알림 글, `push-sw.js`, 누르면 상세, 시연 휴대폰, 보낸 대수. 끝나면 안드로이드로 본다([quickstart.md](./quickstart.md) 4장).
4. `feature/007-us3`: 해제와 숨김, 기록 지우기, 앱을 열 때 닫기, 해제 화면.
5. `feature/007-us4`: 아이폰 순서, 다시 켜는 방법, 받을 수 없는 브라우저.

**배포 서버에는 US3까지 병합한 뒤에 서명 키를 넣는다.** 그 전에 켜면 해제해도 잠금 화면에 실종자 정보가 남는다. 키가 없는 동안에는 병합해도 시민 화면에 아무것도 보이지 않는다. 아이폰 확인은 키를 넣은 뒤에 한다.

## 함께 확인할 것

| 내용 | 누구와 |
| --- | --- |
| 헌법 I에 "계정과 잇지 않는 휴대폰 알림 설정은 예외"라고 한 줄 적을지. 해석은 확인했고, 적으려면 합의와 버전 올림이 필요해 따로 한다 | 두 사람 |
| 옷차림 20초, 위치 30분 기다리기 | A 장민주, 확인함. 명세에 적음 |
| `AlertQueryService`에 읽기 메서드 세 개, `KakaoGeocoder`에 한 개를 더한다. 001, 003, 005의 동작은 바꾸지 않는다 | A 장민주 |
| `ErrorCode`, `application.yml`, `deploy/nginx.conf`를 고친다 | A 장민주 |
| `AdminToolsView`에 시연 휴대폰 등록, `AdminDashboardView`에 보낸 대수를 끼운다. `MockAlertView`의 "알림은 보내지 않아요."를 고친다. `AlertDetailView`가 알림으로 들어온 `404`를 해제로 보인다 | A 장민주 |
| `SecurityConfig`의 공개 경로 네 개 | A 장민주 |
| `02_design/erd.md`의 `PUSH_SUBSCRIPTIONS`, `NOTIFICATIONS`와 `02_design/api.md`의 `POST /api/push/subscriptions`, `PATCH /api/notifications/{notificationId}/open`은 사용자 계정에 잇던 옛 설계다. 구현할 때 이 plan의 테이블과 API로 바꾼다. 알림을 열어 본 기록은 명세에 없어 만들지 않는다 | A 장민주 |
| 시험에 쓸 iOS 16.6 이상 아이폰 한 대 | 두 사람 |
| 배포 서버 `.env`에 서명 키를 넣는다. 값은 대화와 MR에 옮기지 않는다 | B 추창우 |

## Complexity Tracking

헌법 위반은 없다. 원칙 I의 "마이 설정은 인증 후"는 계정에 붙는 설정을 말하고, 그 휴대폰에만 붙는 알림 설정은 들지 않는다고 A와 확인했다(2026-12-23).

웹 푸시 암호화를 직접 만드는 것이 가장 큰 복잡도다. 파일 하나이고 RFC의 예시로 맞는지 시험할 수 있어, 쓰지 않는 HTTP 클라이언트 두 개가 딸려 오는 라이브러리보다 작다고 보았다([research.md](./research.md) 1장). 상태를 5초마다 보는 방법은 신호를 받는 방법보다 최대 5초 늦지만, 다른 사람이 맡은 코드 여러 곳에 알림 호출을 넣지 않아도 된다(6장).
