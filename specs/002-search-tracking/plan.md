# Implementation Plan: 시민 수색 참여와 이동 경로 기록

**Branch**: `docs/002-search-tracking` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `$speckit-plan` command; its definition describes the execution workflow.

## Summary

비로그인 시민이 홈·실종자 상세를 둘러본 뒤 수색에 참여하면 참여 로그인 시트(3가지 프라이버시 약속 안내 + 카카오 로그인 + 설정 스위치 기반 시험용 로그인)를 거쳐 직전 경보의 수색 흐름으로 **1회만** 복귀하고, 위치 권한 허용을 확인해 구역 선택 없이 바로 수색을 시작한다. 수색 중에는 Screen Wake Lock으로 화면 꺼짐을 막고, 단말 순번(`clientSeq`) 묶음 전송·DB 부분 유니크 인덱스(전역 1인 1수색)·도착 순서 무관 결정적 판정기(`TrackEvaluator`: `accuracyM > 50m` 제외 → `>= 60s` 단절 구간 분리 → `15m/s` 초과 튐 제외)로 경로와 거리를 정확히 기록한다. 수색 종료나 경보 해제 수신 시 즉시 수집·재시도·Wake Lock을 멈추고 미전송 버퍼를 비우며, `005`가 부를 경보별 수색 원기록 파기 계약(`SearchPurgeService.purgeByAlertId`)과 식별 정보 무(無)저장 기반의 마이 `"동선 파기됨"` 표시를 제공한다.

이 plan은 `002`가 소유한 공통 항목(C2 인증·권한·시험용 로그인, C5 프론트 공통 `client.js`·라우터 가드·하단 3탭·전역 토스트·브랜드 토큰·PWA 아이콘, C4 임시 해제 단말 신호와 `search` 원기록 파기 계약)을 확정하며, [001 research 7절](../001-alert-appearance/research.md#7-b-소유-항목의-임시-가정)의 임시 가정을 수정 없이 수용한다.

## Technical Context

**Language/Version**: 서버 Java 17 대상(`options.release = 17`) · Spring Boot `4.2.1` (`001-base` 계승) / 화면 JavaScript(ES2022), Vue `3.5.47`

**Primary Dependencies**: 서버는 Spring Web MVC, Spring Data JPA, Spring Security + OAuth2 JOSE(Nimbus HS256 JWT) + `CorsConfig` 연동(`http.cors()`), Bean Validation, Flyway, Spring `RestClient`(카카오 OAuth2 인가 코드 교환)를 쓴다. 화면은 Vite `8.4.2`, Vue Router `5.6.1`, Pinia `4.1.0`, `vite-plugin-pwa` `2.0.0`, 카카오 지도 JS SDK, 브라우저 `Screen Wake Lock API`를 쓴다.

**Storage**: PostgreSQL 16 (`users` in `db/migration/auth/`, `search_sessions`·`track_points` in `db/migration/search/`). 프론트 1회 복귀 의도는 `sessionStorage`(`ondongne.pendingAction`), 인증 토큰은 `localStorage.accessToken`.

**Testing**: 서버 JUnit 5, Spring Boot Test, MockMvc, Spring Security 테스트(`spring-boot-starter-security-test` 또는 `spring-security-test`), Testcontainers(PostgreSQL 16) — `T-1`~`T-5` 자동 검증. 화면 동작·HTTPS 실기기 위치 추적은 `npm run build` 검증과 상대(A)의 다른 기기 재현([quickstart.md](./quickstart.md))으로 확인한다.

**Target Platform**: 리눅스 서버 Docker Compose(nginx TLS + backend + PostgreSQL 16), 모바일 PWA(Android Chrome, iOS Safari · HTTPS 필수), PC 관리자 브라우저.

**Project Type**: 웹 서비스(화면 `../frontend` 저장소 + 서버 `../backend` 저장소 분리)

**Performance Goals**: 위치 묶음 저장 및 `TrackEvaluator` 재평가는 세션당 2,000점 기준 서버 처리 50ms 이하. 로그인 후 수색 시작까지 불필요한 구역 선택 없이 3단계 이내(SC-001). 수색 종료·경보 해제 직후 추가 위치 수집 요청 0건(SC-003).

**Constraints**: HTTPS 필수(`Geolocation`, `WakeLock`). 모바일 360px 이상 폭 · 터치 영역 44px 이상. 서비스 워커 `/api/**` 절대 비캐시 및 수색 중 강제 새로 고침 차단(`registerType: 'prompt'`). 로그·테스트 증거·세션 테이블에 원좌표·실명·인증키·경보 식별 정보 무저장. 12/23 시연 일정.

**Scale/Scope**: 동시 진행 경보 수십 건, 시민·참여자 수십 명, 수색 세션당 위치 샘플 수백~수천 점. 화면 추가/개편 5개 영역(참여 로그인 시트·카카오 콜백, 공개 수색 현황 `/status`, 수색 진행 `/alerts/:id/searching`, 마이 `/my`, 전역 3탭·토스트), 인증 API 4개, 수색·마이 API 6개.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 원칙 | 확인 내용 | 설계 전 | 설계 후 |
| --- | --- | --- | --- |
| I. 조회와 참여 권한 구분 | 홈·상세·공개 `/status`는 비로그인 허용. 수색 시작·경로 저장·종료·마이는 인증 필수, `/api/admin/**`는 `ROLE_ADMIN` 서버 강제. 로그인 후 `sessionStorage` `pendingAction`으로 1회만 복귀하며 취소·경보 해제·위치 거부 시 미시작 | 통과 | 통과. [contracts/auth.md](./contracts/auth.md) & [contracts/frontend-common.md](./contracts/frontend-common.md) 2절 |
| II. 원문과 기록의 한계 표시 | 개인 원경로는 본인 진행 중에만 표시하고 타인 조회 `403`, 수색 종료 후 `/status`·마이에서 개별 원경로 재조회 차단(`409 SESSION_ENDED`, 응답에 원좌표 미포함). 공개 지도 완료율 단정 금지 | 통과 | 통과. [contracts/searches.md](./contracts/searches.md) `GET/PATCH /searches` 계약 |
| III. 해제와 파기 보장 | 위치 동의·시작 승인 후에만 수집. 종료 즉시 수집·WakeLock 중단. 해제 수신(`handleAlertReleased` / `409 ALERT_RELEASED`) 시 수집·재시도 즉시 중단 및 버퍼·화면 초기화. `SearchPurgeService.purgeByAlertId`로 원좌표 0건 삭제 및 `PURGED` 전환. `search_sessions`에 실종자·장소 식별자 컬럼 무저장. SW `/api` 비캐시·`Cache-Control: no-store`·로그 비식별 | 통과 | 통과. [data-model.md](./data-model.md), [research.md 3~5절](./research.md), [quickstart.md](./quickstart.md) |
| IV. 한 사람이 한 기능 | B가 `002`의 화면·서버·테스트를 맡고 A가 다른 기기에서 재현한다. C2·C4·C5 계약을 `contracts/`에 먼저 확정하고 `001` 임시 가정을 그대로 수용. `feature/002-base`를 먼저 병합해 `001 US4`를 연다 | 통과 | 통과. [quickstart.md](./quickstart.md) R1~R7이 A의 재현 절차 |
| V. 실제 공공 API 수집 | `002`는 경보 수집을 직접 하지 않으며 `AlertQueryService.isActive(alertId)`만 통해 경보 출처와 무관하게 활성 여부만 판단한다 | 통과 | 통과. [research.md 1-2절](./research.md#1-2-도메인-간-참조-규칙과-무無외래키-경계) |

위반 없음. `Complexity Tracking`은 비워 둔다.

## Project Structure

### Documentation (this feature)

```text
specs/002-search-tracking/
├── plan.md                        # 이 파일
├── research.md                    # Phase 0: 결정, 이유, 대안, 001 가정 대조
├── data-model.md                  # Phase 1: users, search_sessions, track_points
├── quickstart.md                  # Phase 1: 실행·T-1~T-5·R1~R7 재현 절차
├── contracts/
│   ├── auth.md                    # C2 인증·권한·시험용 로그인·Spring Security 컨텍스트
│   ├── searches.md                # F12·F13·F15·F17 수색·경로·마이·C4 파기 서비스 계약
│   └── frontend-common.md         # C5 client.js·라우터·3탭·토스트·C4 단말 신호·토큰
└── tasks.md                       # Phase 2 ($speckit-tasks)
```

### Source Code (repository root)

코드는 `artifact` 저장소에 두지 않는다. 같은 부모 폴더의 `../backend`와 `../frontend` 저장소에 있다([SDD.md](../../SDD.md)).

```text
../backend/                                          # GitLab 03_team/backend (001-base 기준 확장)
├── build.gradle                                     # spring-boot-starter-security, oauth2-jose, security test starter 추가
├── .env.example                                     # ONDONGNE_AUTH_* 키 주석 추가
└── src/
    ├── main/java/com/ondongne/
    │   ├── common/error/ErrorCode.java              # DEMO_LOGIN_DISABLED, ALREADY_SEARCHING, SESSION_*, ALERT_RELEASED 추가
    │   ├── auth/                                    # B: C2 인증·권한·시험용 로그인
    │   │   ├── api/                                 # AuthController, UserController, AuthUser, 요청·응답 DTO
    │   │   ├── application/                         # AuthService, JwtTokenService
    │   │   ├── domain/                              # User, AuthProvider, UserRole
    │   │   └── infra/                               # SecurityConfig, JwtAuthenticationFilter, JsonSecurityHandlers,
    │   │                                            # UserRepository, KakaoOAuthClient, RestKakaoOAuthClient
    │   └── search/                                  # B: 수색·경로·정합성·파기 계약
    │       ├── api/                                 # SearchController, MySearchController, 요청·응답 DTO
    │       ├── application/                         # SearchSessionService, SearchPurgeService
    │       ├── domain/                              # SearchSession, SearchSessionStatus, TrackPoint,
    │       │                                        # TrackFilterStatus, TrackEvaluator
    │       └── infra/                               # SearchSessionRepository, TrackPointRepository
    ├── main/resources/
    │   ├── application.yml, application-local.yml   # ondongne.auth.* 설정
    │   ├── db/migration/auth/                       # V202612211500__create_users_table.sql
    │   └── db/migration/search/                     # V202612211510__create_search_tables.sql (부분 유니크 인덱스 포함)
    └── test/java/com/ondongne/
        ├── auth/                                    # T-5: 권한 분리 및 시험용 로그인 스위치 테스트
        └── search/                                  # T-1~T-4: 소유권·1인1수색·TrackEvaluator·파기 통합 테스트

../frontend/                                         # GitLab 03_team/frontend (001-base 기준 확장)
├── index.html                                       # theme-color(#1E3A8A), apple-touch-icon 메타 갱신
├── vite.config.js                                   # PWA prompt, /api 비캐시, cleanupOutdatedCaches, 4MiB 한도
├── public/                                          # pwa-192x192.png, pwa-512x512.png, pwa-maskable-512x512.png, apple-touch-icon.png
└── src/
    ├── App.vue                                      # 루트 <Teleport to="body"> (LoginSheet, GlobalToast, ActiveSearchToast) & 해제 리스너
    ├── styles/tokens.css                            # brand-mascot.md 팔레트(light-dark, --alert-red, --z-* 레이어, 카카오 고정)
    ├── views/HomeView.vue                             # (002-base 조율) 비로그인 401 방지를 위한 getMe() 토큰 가드 확인
    ├── api/
    │   ├── client.js                                # C5: ApiError, FormData, timeout, suppressToast, 401 처리 (기존 시그니처 유지)
    │   ├── auth.js                                  # config, kakao, demo 로그인
    │   ├── searches.js                              # start, active, get, sendTracks, finish
    │   └── users.js                                 # getMe, getMySearches
    ├── router/
    │   ├── index.js                                 # C5: Vue Router 5 반환값 가드, pendingAction 소비, 도메인 라우트 합병
    │   └── routes/                                  # alert.js(A), admin.js(A), public.js(B), search.js(B) — 2인 충돌 차단
    ├── stores/
    │   ├── toast.js                                 # 전역 일시 오류·안내 토스트 스토어 (reset() 포함)
    │   ├── user.js                                  # 로그인 사용자, demoConfig, loginSheet 제어 (reset() 포함)
    │   └── search.js                                # 활성 세션, 미전송 버퍼, handleAlertReleased, releasedAlertIds (reset() 포함)
    ├── utils/
    │   └── pendingAction.js                         # sessionStorage 1회 복귀(15분 TTL, 소비/취소 시 즉시 삭제)
    ├── composables/
    │   ├── useGeolocation.js                        # 권한 상태 확인, 단발·watchPosition 래퍼, 거부/미지원 원인 분류
    │   ├── useWakeLock.js                           # Screen Wake Lock API + visibilitychange 재획득
    │   └── useSearchTracker.js                      # clientSeq·10초/5개 묶음 전송·오프라인 큐·종료/해제 즉시 중단
    ├── layouts/MobileLayout.vue                     # 하단 3탭(홈·수색 현황·마이, meta.tab === true만 노출)
    ├── components/
    │   ├── common/
    │   │   ├── KakaoMap.vue                         # (002-us1-us2 조율) @ready 이벤트·<slot /> 확장 (SearchPathLayer·밀집도용)
    │   │   ├── ModalSheet.vue                       # 공용 바텀시트 틀 (z-sheet 50, safe-area-inset-bottom)
    │   │   ├── LoginSheet.vue                       # 3가지 약속·카카오 버튼(#FEE500 고정)·스위치 조건부 시험용 보조 로그인
    │   │   ├── GlobalToast.vue                      # 일시 오류/안내 토스트 (<Teleport to="body">)
    │   │   └── ActiveSearchToast.vue                # 전역 "수색 중" 플로팅 바 (<Teleport to="body">)
    │   └── search/
    │       ├── SearchJoinAction.vue                 # AlertDetailView·StatusView 슬롯용 수색 참여 버튼·중복 안내
    │       └── SearchPathLayer.vue                  # KakaoMap 위 다중 구간 폴리라인 레이어 컴포넌트
    └── views/
        ├── KakaoCallbackView.vue                    # 인가 코드 교환 및 pendingAction 1회 복귀
        ├── ForbiddenView.vue                        # 일반 시민 관리자 경로 차단(/forbidden) 안내
        ├── StatusView.vue                           # 공개 수색 현황(다중 경보 전환·종료 요약 배너·004 밀집도 자리)
        ├── SearchingView.vue                        # 수색 진행(다중 구간 폴리라인·거리·시간·WakeLock·종료 실패 재시도)
        └── MyView.vue                               # 누적 횟수/거리·세션 목록·해제 건 "동선 파기됨"·로그아웃
```

**Structure Decision**: 화면 코드는 `../frontend` 저장소, 서버 코드는 `../backend` 저장소에 둔다. `artifact` 안에 `frontend/`·`backend/` 폴더를 만들지 않는다. `tasks`와 `implement`는 위 두 저장소 경로를 가리키며 각 저장소의 `feature/002-*` 브랜치와 MR로 진행한다([SDD.md](../../SDD.md) "이슈·브랜치·MR"). `common`과 `application.yml`/`.env.example`, `tokens.css`, `HomeView.vue` `getMe()` 가드, `router` `admin-test-alert` 임시 별칭은 [기능 분담 7장](../../01_plan/feature-split.md#7-충돌-지점과-규칙)에 따라 최소 범위만 맞추고 MR 설명에 적어 A가 확인한다. `AlertDetailView.vue`(A 소유)는 `SearchJoinAction.vue` 컴포넌트 슬롯 연결만 맞춘다.

### 구현 순서와 병합 단위

1. **`feature/002-base` (C2 · 시험용 로그인 · C5 공통 — 최우선 병합, `001 US4` 잠금 해제)**:
   - **서버**: `build.gradle` Spring Security + `oauth2-jose` 추가, `ErrorCode` 확장, `auth` 도메인(`users` Flyway 마이그레이션, `SecurityConfig`, JWT 발급·검증, `GET /api/auth/config`, `POST /api/auth/kakao`, `POST /api/auth/demo`, `GET /api/users/me`), 자동 테스트 **T-5**.
   - **화면**: `brand-mascot.md` 기반 `tokens.css`·`index.html`·PWA 아이콘·`vite.config.js`(`/api` 비캐시·`prompt`·4MiB 한도), `client.js`(`ApiError`·`FormData`·`suppressToast`·`401`), 도메인 분리 라우트(`routes/*.js`) + `router/index.js`(Vue Router 5 반환값 가드, `sessionStorage` 1회 복귀, `/status` 공개 빈 틀 및 `StatusView.vue` 스텁), `ModalSheet.vue` + `LoginSheet.vue`, `GlobalToast.vue`, `ForbiddenView.vue`, `KakaoCallbackView.vue`, 3탭 `MobileLayout.vue`, `App.vue` `<Teleport to="body">` 마운트, `ActiveSearchToast.vue` 틀.
2. **`feature/002-us1-us2` (수색 시작 · 실시간 경로 기록 · 정합성 · 복구)**:
   - **서버**: `search_sessions`·`track_points` 마이그레이션(부분 유니크 인덱스 포함), `SearchController`·`SearchSessionService`(`POST /alerts/{id}/searches`, `GET /searches/active`, `GET /searches/{id}`, `POST /searches/{id}/tracks`), `TrackEvaluator`, 자동 테스트 **T-1, T-2, T-3**.
   - **화면**: `SearchJoinAction.vue`, `useGeolocation.js`(권한 확인·거부/비보안 안내), `useWakeLock.js`, `useSearchTracker.js`(10초/5개 묶음 전송·오프라인 큐), `KakaoMap` `@ready`/`<slot />` 조율 및 `SearchPathLayer.vue`, `SearchingView.vue`(다중 구간 폴리라인·경과 시간·누적 거리·다른 경보 수색 중 안내), `StatusView.vue` 본 기능, `ActiveSearchToast.vue` 실시간 연결.
3. **`feature/002-us3-us4-us6` (수색 종료 · 경보 해제 대응 · 원기록 파기 계약 · 마이)**:
   - **서버**: 원자적 종료(`PATCH /searches/{id}/finish`), `SearchPurgeService.purgeByAlertId`, `GET /api/users/me/searches` 비식별 통계·목록, 자동 테스트 **T-4**.
   - **화면**: 종료 즉시 중단 및 `/status` 완료 요약 배너·오프라인 종료 재저장, `handleAlertReleased`·`ondongne:alert-released` 단말 버퍼/화면 초기화 및 복원 차단, `MyView.vue` 누적 통계·`"동선 파기됨"` 표시, 360px·HTTPS 실기기 점검.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

위반 없음.
