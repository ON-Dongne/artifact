# Implementation Plan: 경보 공식 해제와 원자료 파기

**Branch**: `docs/005-release-purge` | **Date**: 2026-12-22 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `$speckit-plan` command; its definition describes the execution workflow.

## Summary

관리자가 관제 화면에서 경보를 공식 해제하면 서버가 세 단계를 차례로 진행한다.

1. **해제 확정**: 한 트랜잭션에서 경보와 같은 사건으로 묶인 진행 중 경보를 모두 `RELEASED`로 바꾸고, 경보마다 해제 기록 한 건과 도메인별 파기 단계 4개(경보, 수색, 밀집도, 제보)를 만든다. 이 커밋부터 001~004의 기존 `isActive`/`isReleased` 검사가 조회와 신규 쓰기를 막는다.
2. **파기**: 커밋 뒤 도메인별 파기를 부른다. 경보 쪽(식별 정보, 사진, 착의, 원문)은 005가 직접 지우고, 수색은 002 `SearchPurgeService`, 밀집도와 합성 경로는 004 `SearchDensityPurgeService`, 제보는 004 `ReportPurgeService`를 부른다. 단계마다 성공 여부와 지운 건수를 기록한다.
3. **통지**: 첫 파기 시도가 끝나면 성공 여부와 상관없이 004 `AlertRealtimePublisher.publishAlertReleased`로 해제 통지를 보낸다.

모든 단계가 성공해도 바로 완료로 표시하지 않는다. 늦게 커밋된 쓰기를 잡으려고 30초 뒤 모든 파기를 한 번 더 돌리고(확인 파기), 이때 지운 건수가 0일 때만 "해제 완료"로 바꾼다. 실패한 단계는 재시도 스케줄러가 다시 부르고, 관리자도 관제 화면에서 다시 시도할 수 있다. 상태가 DB에 남아 있어 서버가 다시 시작돼도 이어서 진행한다(research 2).

공식 해제는 관리자만 한다(spec Clarifications). 공공 수집 결과는 해제 근거로 해석하지 않는다.

## Technical Context

**Language/Version**: 001과 같다. 서버 Java 17 대상, Spring Boot 4.2.1 / 화면 JavaScript(ES2022), Vue 3.5

**Primary Dependencies**: 서버는 기존 Spring Web MVC, Spring Data JPA, Flyway, Spring Security(`/api/admin/**`는 `ROLE_ADMIN`), `@Scheduled`를 쓴다. 새 외부 연동은 없다. 다른 도메인은 Java 빈 호출로만 쓴다. 002 `SearchPurgeService`, 004 `SearchDensityPurgeService`, `ReportPurgeService`, `AlertRealtimePublisher`가 대상이다([contracts/domain-calls.md](./contracts/domain-calls.md)). 화면은 기존 Vue Router, Pinia, `src/api/client.js`를 쓴다.

**Storage**: PostgreSQL 16. `alerts.raw_message`의 `NOT NULL`을 풀고 `alert_releases`, `release_purge_steps`를 새로 만든다. 사진은 001의 업로드 폴더(`${ondongne.upload-dir}`)에서 지운다([data-model.md](./data-model.md)).

**Testing**: JUnit 5, Spring Boot Test, MockMvc, Testcontainers(PostgreSQL). 파기 실패는 테스트용으로 실패하는 단계 실행기로 흉내 낸다. 화면 동작은 MR 재현으로 확인한다(SDD 12/20 합의).

**Target Platform**: 001과 같은 서버 1대(Docker Compose). 관제 화면은 PC 브라우저와 360px 모바일.

**Project Type**: 웹 서비스(화면 저장소 + 서버 저장소 분리)

**Performance Goals**: 해제 확정 응답이 오는 순간 시민 조회가 막혀 있다(SC-001). 해제 요청 응답은 첫 파기 시도까지 포함해 5초 안에 온다. 확인 파기를 포함한 "해제 완료"는 정상이면 1분 안이다(내부 목표).

**Constraints**: 로그와 감사 이력에 실명(가린 이름 포함), 원좌표, 사진, 경보 원문, 장소 문자열, 제보 원문, 키를 남기지 않는다(FR-019). 해제는 되돌리지 않는다(FR-006). 조회 실패, 목록 미검출, 표시 기한 만료는 해제 근거가 아니다(FR-004, FR-005).

**Scale/Scope**: 시연 기간 해제 수십 건, 한 사건에 묶인 경보는 최대 2건. 관리자 API 3개, 화면 부품 3개, 마이그레이션 1개.

**선행 조건**: 003 base(`visibility`, `incident_id`, 관제 화면 틀)와 004 backend!14(밀집도와 제보 파기, 실시간 통지)가 master에 병합된 뒤 구현한다. 그전까지 문서는 계약에 적힌 모양을 가정한다(research 7).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 원칙 | 확인 내용 | 설계 전 | 설계 후 |
| --- | --- | --- | --- |
| I. 조회와 참여 권한 구분 | 해제 API와 해제 이력은 `/api/admin/**`에 두어 서버에서 `ROLE_ADMIN`을 검사한다. 비로그인은 401, 시민은 403. 해제된 경보는 수색 시작이 막힌다(002 기존 검사). | 통과 | 통과 |
| II. 원문과 기록의 한계 표시 | 해당 없음. 해제된 경보는 어떤 화면에도 원문이나 착의를 보여 주지 않는다. | 통과 | 통과 |
| III. 해제와 파기 보장 | 상태를 먼저 `RELEASED`로 커밋해 조회와 쓰기를 막고, 식별 정보, 사진, 착의, 원문, 동선, 밀집도, 제보를 지운다. 늦은 쓰기는 각 도메인의 자가 파기와 확인 파기로 잡는다. 모든 단계가 성공한 뒤에만 완료를 표시한다. 단말은 통지와 재요청 응답으로 버퍼를 비운다(002, 004). 로그와 이력에 금지 정보가 없다. | 통과 | 통과 |
| IV. 한 사람이 한 기능 | A가 005의 서버, 화면, 테스트를 맡고 B가 다른 기기에서 해제 경합을 재현한다. 002, 004 파기 내부는 고치지 않고 계약대로 부른다. | 통과 | 통과 |
| V. 실제 공공 API 수집 | 공공 수집 결과(목록에서 빠짐, 문자 속 "발견", "해제")로 해제하지 않는다. 12/22 실제 호출로 근거가 될 신호가 없음을 확인했다(spec Clarifications). TEST 경보도 같은 절차로 해제하고 이력에 TEST 표시를 남긴다. | 통과 | 통과 |

위반 없음. Complexity Tracking은 비워 둔다.

## Project Structure

### Documentation (this feature)

```text
specs/005-release-purge/
├── plan.md              # 이 파일
├── research.md          # Phase 0: 결정, 근거, 대안
├── data-model.md        # Phase 1: 테이블 변경, 새 테이블, 상태 전이
├── quickstart.md        # Phase 1: 실행·재현 절차
├── contracts/
│   ├── admin-release.md    # 관리자 API 3개(해제, 다시 시도, 해제 이력)
│   └── domain-calls.md     # 001~004에서 부르는 것과 001에 더하는 것
└── tasks.md             # Phase 2 ($speckit-tasks)
```

### Source Code (repository root)

코드는 artifact 저장소에 두지 않는다. 같은 부모 폴더의 두 저장소에 있다.

```text
../backend/
└── src/
    ├── main/java/com/ondongne/
    │   └── alert/
    │       ├── domain/                       # AlertRelease, ReleasePurgeStep, ReleaseReason, PurgeStatus, PurgeDomain, StepStatus
    │       ├── release/                      # 새 패키지 (005)
    │       │   ├── AlertReleaseService.java      # 해제 확정(묶인 경보 포함), 멱등
    │       │   ├── ReleasePurgeRunner.java       # 단계 실행, 확인 파기, 완료 판정, 통지
    │       │   ├── ReleasePurgeScheduler.java    # 30초마다 미완료 해제를 이어서 진행
    │       │   ├── AlertPurgeService.java        # 경보 쪽 파기(식별 정보, 사진, 착의, 원문)
    │       │   └── step/                         # PurgeStepExecutor 구현 4개(ALERT, SEARCH, DENSITY, REPORT)
    │       ├── api/AdminReleaseController.java   # /api/admin/alerts/{id}/release, /api/admin/releases
    │       ├── application/AppearanceExtractionService.java  # 결과 저장 직전 해제 재확인(작은 수정)
    │       └── infra/                        # AlertReleaseRepository, ReleasePurgeStepRepository, LocalPhotoStorage.delete
    ├── main/resources/
    │   ├── db/migration/alert/V202612231000__release_purge.sql
    │   └── application.yml                   # ondongne.release.* (재시도 주기, 확인 파기 지연)
    └── test/java/com/ondongne/alert/release/ # T-1 ~ T-8

../frontend/
└── src/
    ├── api/admin.js                          # releaseAlert, retryRelease, listReleases 추가
    ├── components/admin/
    │   ├── ReleaseButton.vue                 # 003 ReleaseButtonSlot 자리를 채운다
    │   ├── ReleaseConfirmDialog.vue          # 대상 요약, 묶인 경보 수, 근거 선택, 되돌릴 수 없음 안내
    │   └── ReleaseHistoryPanel.vue           # 해제 이력, 파기 상태, 다시 시도
    └── views/admin/AdminDashboardView.vue    # 해제 이력 패널 끼우기(A 소유)
```

**Structure Decision**: 화면 코드는 `../frontend`, 서버 코드는 `../backend` 저장소에 있다. artifact 안에 `frontend/`, `backend/` 폴더를 만들지 않는다. 해제는 경보 상태를 바꾸는 일이라 서버는 `alert` 모듈 안에 `release` 패키지를 둔다. 002, 004 패키지 파일은 고치지 않는다.

### 구현 순서와 병합 단위

1. **005 base (서버)**: 마이그레이션, 도메인 값, 저장소, `LocalPhotoStorage.delete`, `AlertPurgeService`, 001 착의 추출 저장 직전 재확인.
2. **US1 + US2 (서버)**: 해제 확정, 단계 실행기 4개, 확인 파기, 재시도 스케줄러, 해제 API와 다시 시도 API. T-1~T-5.
3. **US3 (서버)**: 늦은 요청과 재접속 경합 시나리오 묶음 테스트. T-6.
4. **US4 (서버)**: 해제 이력 API, 로그와 이력의 금지 정보 검사. T-7, T-8.
5. **US1, US4 (화면)**: 해제 버튼, 확인 단계, 결과 표시, 해제 이력 패널. 003 관제 화면이 병합된 뒤 그 파일 위에서 고친다.
6. **US5 (재현)**: TEST 경보 해제 뒤 시드 다시 만들기를 MR 재현 절차로 남긴다.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

해당 없음.
