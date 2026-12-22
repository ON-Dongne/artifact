# Implementation Plan: 공공 실종경보 자동 수집과 관제 화면

**Branch**: `docs/003-public-alert-sync` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `$speckit-plan` command; its definition describes the execution workflow.

## Summary

서버가 긴급재난문자(2분)와 안전Dream 실종경보(10분)를 주기적으로 받아, 실종경보를 001의 `alerts`·`missing_persons`·`appearances`에 넣는다. 출처마다 호출 기록과 검증 상태를 남기고, 검증 전 출처의 경보는 관제 화면에만 보인다. 관리자가 첫 실데이터의 변환을 확인하면 그 출처가 검증됨이 되고 이후 경보는 자동 공개된다. 목격 장소는 카카오 로컬 주소 검색으로 좌표를 얻고, 못 찾으면 시군구 중심(대략 위치), 그것도 없으면 지도 핀 없이 등록한다.

해제와 다른 세 상태(2회 연속 누락, 표시 기한 만료, 조회 실패)를 구분한다. 앞의 둘은 `alerts.status`를 `ACTIVE`로 둔 채 공개 여부(`visibility`)만 바꾼다. 그래서 002의 `isActive`를 쓰는 기존 수색은 끊기지 않고, 새 참여만 막는다. 시민 쪽 요청은 판정 메서드 두 개로 가른다. 새 수색 참여는 `isJoinable`, 제보·공개 밀집도·공개 실시간 연결은 `isCitizenVisible`을 쓴다. 검증 전 경보는 없는 경보와 같은 응답을 받고, 숨긴 경보는 새 참여만 막힌다(FR-005a·018a, [contracts/alerts-delta.md](./contracts/alerts-delta.md) 3절). 002·004 쪽 반영은 B가 한다. 조회 실패는 경보 상태를 건드리지 않고 호출 기록과 연속 실패 횟수에만 남는다. 해제·파기는 005가 맡는다.

관제 화면(S-08)은 A 소유 `/admin` 화면을 다시 만들되, 004 frontend MR이 병합된 뒤 그 파일 위에서 고친다(research 6-1). KPI 중 진행 중 경보 수·동기화 상태는 003 API에서, 수색 인원·미처리 제보 수는 004의 `GET /api/admin/metrics`에서 받는다. 004가 병합되기 전에는 목 데이터로 채운다.

## Technical Context

**Language/Version**: 001과 같다. 서버 Java 17 대상 · Spring Boot 4.2.1 / 화면 JavaScript(ES2022), Vue 3.5

**Primary Dependencies**: 서버는 001의 Spring Web MVC, Spring Data JPA, Flyway, `RestClient`에 Spring `@Scheduled`(스케줄러)를 더한다. 새 외부 연동은 행정안전부 긴급재난문자 API(safetydata.go.kr), 경찰청 안전Dream 실종경보 API(safe182.go.kr), 카카오 로컬 주소 검색 REST API다. 새 라이브러리는 쓰지 않는다. 화면은 001의 카카오 지도 JS SDK를 그대로 쓴다.

**Storage**: PostgreSQL 16. 001 테이블에 열을 더하고 `sync_calls`, `source_states`, `incidents`를 새로 만든다([data-model.md](./data-model.md)). 안전Dream 사진은 001의 `${ONDONGNE_UPLOAD_DIR}`에 복사한다.

**Testing**: JUnit 5, Spring Boot Test, MockMvc, Testcontainers(PostgreSQL). 공공 API는 기록된 응답 모양(가린 값으로 만든 고정 파일)과 `MockRestServiceServer`로 대신한다. 화면은 자동 테스트 없이 B의 재현으로 확인한다.

**Target Platform**: 001과 같은 서버 1대(Docker Compose). 관제 화면은 PC 브라우저.

**Project Type**: 웹 서비스(화면 저장소 + 서버 저장소 분리)

**Performance Goals**: 검증된 출처의 새 경보는 다음 조회 주기 안에 시민 화면에 나온다(SC-001, 긴급재난문자 2분). 한 번의 수집은 30초 안에 끝난다. 관제 화면 첫 응답 p95 500ms 이하.

**Constraints**: 공공 API 키·카카오 REST 키는 서버 `.env`에만 둔다. 로그·호출 기록에 원좌표·실명·사진·원문 장소·키를 남기지 않는다(FR-009, SC-005). 공공 API 원본 응답은 저장하지 않는다. 호출 한도는 출처 조건을 넘지 않는다(research 1-3). 12/23 시연.

**Scale/Scope**: 하루 실종경보 수 건~수십 건, 동시 진행 수십 건. 공공 API 2개, 관리자 API 5개, 화면 1개(S-08) 다시 만들기와 001 화면 2개 작은 수정.

**확인 필요(구현 첫 작업)**: 두 공공 API의 실제 응답 필드명과 키 승인 상태. 공개 문서만으로 필드명을 확정하지 못했다([research 1-1](./research.md#1-1-공공-api-응답-필드)). 키로 첫 응답을 받아 매핑을 확정하고 MR에 남긴다. 키 승인이 늦으면 그 출처를 미검증으로 두고(FR-011) 모의 경보로 시연한다(헌법 V, SC-006).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 원칙 | 확인 내용 | 설계 전 | 설계 후 |
| --- | --- | --- | --- |
| I. 조회와 참여 권한 구분 | 수집 경보의 시민 조회는 001 공개 API 그대로(비로그인). 관제 API는 `/api/admin/**`에 두고 서버가 관리자만 허용(B의 보안 설정, FR-026). 숨긴 경보는 새 수색 참여를 서버에서 막는다. 검증 전 경보는 시민 쪽 요청을 모두 없는 경보로 거부한다(FR-005a) | 통과 | 통과. [contracts/admin-sync.md](./contracts/admin-sync.md)는 관리자, [contracts/alerts-delta.md](./contracts/alerts-delta.md)는 공개 |
| II. 원문과 기록의 한계 표시 | 원문을 그대로 보여 주고 출처를 표시한다. 대신한 좌표는 "대략 위치", 좌표가 없으면 핀 없음. 착의는 001 원문 대조를 그대로 쓴다 | 통과 | 통과. `coordPrecision`을 응답에 둔다(data-model 2절) |
| III. 해제와 파기 보장 | 해제·파기는 005. 003은 공식 해제된 경보를 되살리지 않고(FR-020), 사진을 서버에 두어 005가 지울 수 있게 한다. 숨김·만료·조회 실패는 수색 기록을 지우지 않는다 | 통과 | 통과. `upsert`가 `RELEASED`를 건드리지 않는 조건을 둔다(research 3-3) |
| IV. 한 사람이 한 기능 | A가 003의 서버·화면·테스트를 맡고 B가 재현한다. 002의 새 참여 차단과 004 관제 부품은 계약(contracts)으로 정하고 각 주인이 붙인다 | 통과 | 통과. 경계는 research 6절 |
| V. 실제 공공 API 수집 | 두 출처를 실제로 호출하고 호출 기록·검증 상태를 남긴다. 정상 0건도 기록. 검증 전에는 공개하지 않는다. 근거 부족 경보는 자동 병합하지 않는다. 누락·만료·조회 실패를 해제와 구분한다. TEST와 분리한다 | 통과 | 통과. 자동 테스트 T-4~T-9([quickstart.md](./quickstart.md)). 검증 전 경보 차단은 002·004 짝 MR 테스트로 확인 |

위반 없음. Complexity Tracking은 비워 둔다.

2026-12-22 재점검: 헌법 1.2.0(master 병합)은 III에서 진행 중 이동 기록의 비식별 구간 집계를 허용했다. 이 개정은 004의 집계 범위에 해당하고 003의 설계를 바꾸지 않는다. 이 브랜치에 master를 합쳐 헌법 파일도 1.2.0이다.

## Project Structure

### Documentation (this feature)

```text
specs/003-public-alert-sync/
├── plan.md              # 이 파일
├── research.md          # Phase 0: 결정, 근거, 확인 필요 항목
├── data-model.md        # Phase 1: 테이블 변경과 상태
├── quickstart.md        # Phase 1: 실행·재현 절차
├── contracts/
│   ├── public-sources.md   # 공공 API 두 곳과 카카오 주소 검색 호출 규칙, 필드 매핑(첫 응답으로 확정)
│   ├── alerts-delta.md     # 001 공개 조회 응답에 더하는 값, 002에 주는 참여 가능 여부
│   ├── appearance-extraction-delta.md  # 001 추출 요청에 더하는 장소·실종자 정보 항목
│   └── admin-sync.md       # 관제 API 5개
└── tasks.md             # Phase 2 ($speckit-tasks)
```

### Source Code (repository root)

코드는 artifact 저장소에 두지 않는다. 같은 부모 폴더의 두 저장소에 있다.

```text
../backend/
├── .env.example                             # SAFETYDATA_SERVICE_KEY, SAFE182_ESNTL_ID, SAFE182_AUTH_KEY, KAKAO_REST_API_KEY 이름만
└── src/
    ├── main/java/com/ondongne/
    │   ├── alert/
    │   │   ├── domain/                      # AlertSource(+DISASTER_SMS, SAFE182), AlertVisibility, CoordPrecision, Incident
    │   │   ├── application/AlertQueryService.java   # 공개 목록·상세 필터 수정, isJoinable·isCitizenVisible 추가
    │   │   └── sync/                        # 새 패키지 (003)
    │   │       ├── SyncScheduler.java       # @Scheduled 2분·10분
    │   │       ├── DisasterSmsCollector.java, Safe182Collector.java
    │   │       ├── MissingAlertFilter.java  # 재난문자 중 실종경보 가려내기
    │   │       ├── CollectedAlertUpserter.java   # 중복 키, 누락 횟수, 만료, RELEASED 보호
    │   │       ├── IncidentLinker.java      # 5개 정보 일치 시에만 연결
    │   │       ├── SyncCallRecorder.java, SourceStateService.java
    │   │       └── infra/                   # DisasterSmsClient, Safe182Client, KakaoGeocoder, PhotoFetcher
    │   └── admin/                           # A: 관제 (003)
    │       ├── api/AdminDashboardController.java, AdminSyncController.java
    │       └── application/AdminDashboardService.java
    ├── main/resources/
    │   ├── db/migration/alert/V202612221000__public_alert_sync.sql
    │   └── application.yml                  # ondongne.sync.* 주기·켜기 설정
    └── test/java/com/ondongne/alert/sync/   # T-4 ~ T-8
        └── test/resources/sync/             # 가린 값으로 만든 응답 고정 파일

../frontend/
└── src/
    ├── api/admin.js                         # 관제 API 함수 추가 (A)
    ├── views/admin/AdminDashboardView.vue   # S-08 다시 만들기 (A 소유 화면)
    ├── components/admin/                    # SyncStatusPanel, KpiRow, AdminAlertMap, PendingAlertReview, ReleaseButtonSlot (A)
    │                                        # AdminReportFeed, 밀집도 레이어는 004(B) 부품을 끼운다
    ├── components/alert/AlertCard.vue        # 출처 표시 2종, 대략 위치 표시
    └── views/AlertDetailView.vue            # 출처·대략 위치·좌표 없음 표시
```

**Structure Decision**: 화면 코드는 `../frontend`, 서버 코드는 `../backend` 저장소에 있다. artifact 안에 `frontend/`, `backend/` 폴더를 만들지 않는다. 서버는 001의 `alert` 도메인 안에 `sync` 하위 패키지를 두고, 관제 집계는 `admin` 패키지에 둔다(001 plan 구조). 화면은 A 소유인 `/admin` 화면을 다시 만들고, 004의 제보 피드·밀집도 부품은 끼울 자리만 둔다. 브랜치는 각 저장소의 `feature/003-base`, `feature/003-us1` 식으로 만든다.

### 구현 순서와 병합 단위

1. **키·응답 확인(구현 첫 작업)**: 서버 `.env`의 키로 두 API를 한 번씩 호출해 응답 필드를 [contracts/public-sources.md](./contracts/public-sources.md)에 확정한다. 실명·좌표는 가려서 적는다.
2. **003 base (서버)**: 마이그레이션, 도메인 값 추가, 호출 기록·출처 상태, 001 공개 조회 필터 수정(`visibility`), `isJoinable`·`isCitizenVisible`. T-6(TEST 분리)·T-8(관리자 권한)·T-9(판정 메서드).
3. **US1·US2 (서버)**: 수집기 2개, 실종경보 가려내기, upsert, 사진 복사, 착의 추출 연결, 검증 확인 API. T-4(조회 실패)·T-5(정상 0건).
4. **US3 (서버)**: 누락 횟수·만료·사건 연결·RELEASED 보호. T-7(2회 누락·되살리지 않음).
5. **US5 (서버)**: 카카오 주소 검색과 시군구 대신하기.
6. **US4 (화면)**: 001 카드·상세의 출처·대략 위치 표시. S-08은 새 부품부터 만들고, 화면 파일은 004 frontend MR 병합 뒤 고친다(research 6-1).
7. **실호출 기록**: 배포 서버에서 실제 호출 결과를 MR에 남긴다(SC-006).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

위반 없음.
