# Implementation Plan: 골목길을 따라 보는 발길과 아직 안 간 길

**Branch**: `docs/008-road-footprints` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

## Summary

발길을 네모 칸 대신 골목길을 따라 그린 선으로 보여 주고, 마지막 목격 지점 500m 안의 아직 안 간 길을 파란 점선으로 보여 준다. 길 자료는 OpenStreetMap 추출본을 미리 잘라 우리 서버에 두므로 경보나 참여자의 위치가 밖으로 나가지 않는다. 서버가 걸은 기록을 길에 맞추고, 확실한 부분만 간 길로 센다. 004의 공개 지연을 그대로 지키고 수색 시작과 끝 약 50m를 더 가린다. 길 자료가 없으면 004의 네모 칸을 보여 준다. 공원처럼 길이 아닌 곳의 기록은 같은 색의 연한 띠로 골목 선에 이어 그린다.

가장 불확실한 부분은 어느 골목을 걸었는지 맞히는 일이다. 실제 역삼동 길에 지어낸 걸음 600번으로 재 보니 오차 8m까지 걸은 길의 약 83%가 나왔고, 잘못 칠한 조각은 0.2% 아래였다. 0건은 아니었고 실제 휴대폰 기록도 아니다. 그래서 휴대폰으로 걷는 시험을 완료 조건에 넣었다([research.md](./research.md) 3장, [quickstart.md](./quickstart.md) 4장).

## Technical Context

**Language/Version**: 서버 Java 17, 화면 JavaScript(ESM), 길 자료 변환 도구 Python 3.12(개발 PC 전용)

**Primary Dependencies**: Spring Boot 4.2.1, Vue 3.5, Vite 8, Pinia 4, Kakao Maps JavaScript SDK. 서버와 화면에 새로 더하는 라이브러리는 없다. 변환 도구만 `osmium`을 쓴다

**Storage**: PostgreSQL 16에 테이블 1개 추가(`road_footprint_visits`, Flyway `search/`). 길 자료는 읽기 전용 파일

**Testing**: JUnit 5, Spring Boot Test, Testcontainers PostgreSQL(T-1~T-5), `node --test`, `npm run lint`, `npm run build`, 휴대폰 실제 걷기, 상대(A) 재현

**Target Platform**: Docker와 nginx로 배포한 Linux 서버, 360px 이상 모바일 웹, PC 관제 화면

**Project Type**: 저장소가 나뉜 웹 서비스(`../backend`, `../frontend`)

**Performance Goals**: 수색 현황을 연 뒤 3초 안에 길이나 대신 표시(SC-004), 발길 변경 반영 5초 안(004 FR-007), 해제 뒤 5초 안에 사라짐(SC-005), 한 시간 걸은 수색의 위치 전송 응답 1초 안

**Constraints**: 개인 원경로와 가린 구간 비공개, 완료율과 백분율 금지, 해제 뒤 길 집계 0건, 로그와 시험 기록에 좌표 금지, 길 자료를 얻으려고 밖으로 요청하지 않음, OSM 출처 표시

**Scale/Scope**: 새 조회 1개, 기존 응답 5종에 필드 추가, 테이블 1개, 변환 도구 1개, 새 화면 파일 5개와 고치는 화면 4개. 길 자료는 역삼동 표본부터 시작해 서울, 전국 순서로 넓힌다

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### 설계 전

| 헌법 원칙 | 판정 | 근거 |
| --- | --- | --- |
| I. 조회와 참여 권한 구분 | PASS | 길과 점선은 비로그인으로 본다. 내 길은 수색 중인 본인에게만 준다 |
| II. 원문과 통행 기록 한계 | PASS | 인원 단계만 보여 준다. 점선은 "아직 발길이 확인되지 않은 길"이라고만 말하고 완료나 안전을 뜻하지 않는다 |
| III. 경보 해제와 원자료 파기 | PASS | 길 집계를 기존 발길 파기에서 함께 지운다. 주변 길 조회도 경보 경로 아래에 두어 해제되면 막힌다 |
| IV. 한 사람이 한 기능 완수 | PASS | B가 서버, 화면, 시험을 맡고 A가 검증한다 |
| V. 실제 공공 API 검증 경계 | PASS | 공공 경보 수집 방식은 바꾸지 않는다. 대략 위치와 좌표 없는 경보를 따로 다룬다 |

### 설계 후

| 헌법 원칙 | 판정 | 확인 |
| --- | --- | --- |
| I | PASS | `GET /api/alerts/{alertId}/roads`만 공개 조회에 더한다. `myRoad`는 기존 주인 확인을 지난 응답에만 있다 |
| II | PASS | 공개 응답에 방향, 순서, 시각, 식별자, 가림 표시가 없다(T-3). 원래 위치를 화면으로 내려 맞추는 방법은 쓰지 않는다 |
| III | PASS | `purgeByAlertId`가 새 테이블까지 지우고 두 번 불러도 0건이다(T-5). 저장 전 `isActive`를 다시 본다. 응답은 `no-store`, 서비스 워커도 저장하지 않는다 |
| IV | PASS | 다른 사람이 맡은 부분에 닿는 것은 아래 "함께 확인할 것"에 적었다 |
| V | PASS | 해제가 확인된 경보만 파기한다. 길 자료가 없다는 이유로 기록을 지우지 않는다 |

## Project Structure

### Documentation (this feature)

```text
specs/008-road-footprints/
├── spec.md
├── checklists/requirements.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── road-data.md             # 길 자료 파일과 변환 도구
│   ├── road-matching.md         # 맞추기, 다시 계산, 파기, 합성 경로
│   ├── roads-api.md             # 새 조회와 기존 응답에 더하는 필드
│   └── frontend-components.md   # 화면 파일, 선 모양, 문구
└── tasks.md                     # 작업 58개와 순서
```

### Source Code (sibling repositories)

```text
../backend/
├── tools/roads/build_roads.py                             # (새) OSM 추출본을 길 조각 파일로 바꾼다
├── deploy/nginx.conf                                      # 주변 길과 발길 응답 gzip
├── compose.prod.yaml                                      # 길 자료 디렉터리를 읽기 전용으로 붙임
└── src/
    ├── main/java/com/ondongne/
    │   ├── auth/infra/SecurityConfig.java                 # /roads 공개 조회
    │   ├── alert/release/step/DensityPurgeStepExecutor.java # 내역에 roadVisits
    │   ├── realtime/infra/DefaultAlertRealtimePublisher.java # DENSITY_UPDATED에 roads
    │   └── search/
    │       ├── domain/RoadPiece.java                      # (새)
    │       ├── domain/RoadStore.java, RoadMatcher.java    # (새) 길 자료와 맞추기 인터페이스
    │       ├── domain/HmmRoadMatcher.java                 # (새) 길 맞추기
    │       ├── domain/PublicTrackFilter.java              # (새) 공개 지연과 시작, 끝 가림
    │       ├── domain/TrackEvaluator.java                 # 정확도 값을 함께 넘김
    │       ├── config/RoadProperties.java                 # (새) 설정
    │       ├── infra/FileRoadStore.java                   # (새) 칸 파일 읽기
    │       ├── infra/RoadFootprintVisitRepository.java    # (새)
    │       ├── application/DensityRefreshService.java     # 네모 칸과 길을 함께 바꿔 넣음
    │       ├── application/DensityQueryService.java       # roads 필드
    │       ├── application/RoadQueryService.java          # (새) 주변 길 조회
    │       ├── application/RoadRebuildRunner.java         # (새) 배포, 자료 교체 뒤 다시 계산
    │       ├── application/SearchDensityPurgeService.java # 새 테이블 파기
    │       ├── application/SearchSessionService.java      # myRoad
    │       ├── application/SyntheticTrackService.java     # 골목을 따라 걷는 경로
    │       ├── api/RoadController.java                    # (새)
    │       └── api/dto/RoadsResponse.java, MyRoadResponse.java # (새) DensityResponse 등 기존 응답에도 필드 추가
    ├── main/resources/roads/sample/                       # (새) 역삼동 표본과 NOTICE.md
    ├── main/resources/db/migration/search/                # (새) road_footprint_visits
    └── test/java/com/ondongne/search/                     # T-1~T-5, 길 자료, 합성 경로

../frontend/src/
├── api/roads.js, density.js                               # (새) 길 조회, 목 자료에 roads
├── composables/useRoadFootprints.js                       # (새)
├── utils/roadLines.js, roadLines.test.js                  # (새)
├── components/search/RoadFootprintLayer.vue               # (새)
├── components/search/MapAttribution.vue                   # (새)
├── components/search/DensityLayer.vue                     # 대신 표시의 색과 테두리 토큰
├── components/search/DensityLegend.vue                    # 실제 선 모양 범례와 안내
├── components/admin/AdminAlertMap.vue                     # 경보를 고르면 확대
├── stores/search.js                                       # myRoad 보관과 비우기
├── styles/tokens.css, canvasTokens.js                     # 색
└── views/StatusView.vue, AlertDetailView.vue, SearchingView.vue, admin/AdminDashboardView.vue
```

**Structure Decision**: 화면 코드는 `../frontend`, 서버 코드와 길 자료 도구는 `../backend`에 둔다. 새 도메인을 만들지 않고 004 발길이 있는 `search`에 더한다. 파기와 공개 지연을 같은 자리에서 지켜야 하기 때문이다.

## 구현 순서

1. `feature/008-base`(서버만): 변환 도구와 표본, `FileRoadStore`, `RoadMatcher`, `PublicTrackFilter`, 새 테이블과 파기. 화면에서 달라지는 것은 없다. **이 단계에서 길 맞추기가 자동 시험을 통과한 뒤 화면으로 넘어간다.**
2. `feature/008-us1`: 공개 집계와 시작, 끝 가림, 진행 중 경보 다시 계산, `/roads`, `/density`의 `roads`, 합성 경로, Penpot 시안, 색 토큰, 새 레이어와 범례, 길 밖 기록의 연한 띠, 수색 현황, 상세, 관제. 004 문서의 바뀐 부분도 함께 고친다. 다시 계산을 빼면 배포 전에 걸은 길이 안 간 길로 보이므로 이 단계에 둔다
3. `feature/008-us2`: `myRoad`, 수색 중 화면, 내 위치 기준 진한 점선. 끝나면 휴대폰으로 실제 걷는다
4. `feature/008-us3`: 자료가 없거나 못 받을 때의 안내와 다시 받기

US1이 병합된 시점에 길 자료를 못 받으면 최소한 지금의 네모 칸은 보여야 한다. 안내 문구와 부분 실패는 US3에서 마무리한다. 연한 띠는 US1에 넣는다. 나중에 넣으면 그사이 004에서 보이던 공원 기록이 지도에서 사라진다.

## 함께 확인할 것

A 장민주와 관련된 것은 2026-12-23에 확인했다. 앞의 네 가지는 A가 괜찮다고 했다. 연한 띠도 같은 날 그림을 보고 괜찮다고 했다. 길 자료는 내려받을 때 다시 확인한다.

| 내용 | 누구와 |
| --- | --- |
| 004의 네모 칸도 시작과 끝 약 50m를 빼고 공개한다. 지금은 종료되면 전부 보인다. 길에서만 가리면 같은 주소의 네모 칸으로 가린 곳을 알 수 있어서다 | A 장민주 |
| 큰길은 양쪽 인도를 선 하나로 합친다. 한쪽 인도만 걸어도 그 큰길은 간 길로 보인다 | A 장민주 |
| 관제 지도는 경보를 고르면 4단계로 확대한다. 003 화면 파일을 고친다 | A 장민주 |
| 005 `DENSITY` 단계의 건수와 내역에 `roadVisits`가 더해진다. 단계 수는 그대로다. 005 `contracts/domain-calls.md`의 건수 목록도 고친다 | A 장민주 |
| 공원처럼 길이 아닌 곳의 기록을 네모 칸 대신 연한 띠로 그린다(FR-013) | A 장민주 |
| 한국 길 자료 약 281MB를 개발 PC에 내려받는다. 표본만으로 시연하면 받지 않아도 된다 | B 추창우 |

## Complexity Tracking

헌법 위반은 없다. 길 맞추기를 직접 만드는 것이 가장 큰 복잡도다. 가까운 길에 그냥 붙이는 단순한 방법은 위치 오차 3m에서도 옆 골목을 칠해 FR-009와 SC-002를 지킬 수 없었다([research.md](./research.md) 3장).
