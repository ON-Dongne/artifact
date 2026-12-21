# Implementation Plan: 실종경보 모의 발령과 시민 조회, 인상착의 추출

**Branch**: `docs/001-alert-appearance` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `$speckit-plan` command; its definition describes the execution workflow.

## Summary

관리자가 시연용 TEST 경보를 발령하면, 시민은 로그인 없이 내 반경 안의 진행 중 경보를 지도와 카드로 보고, 상세에서 원본 사진·원문·착의 칩·얼굴 없는 3D 인물을 확인한다. 착의는 OpenAI `gpt-6-luna`가 구조화 JSON으로 뽑고, 서버의 결정적 원문 대조기가 근거 없는 항목을 미상으로 바꾼 뒤 저장한다. 해제된 경보는 목록·상세·사진 어디서도 나오지 않게 서버가 404로 막고, 화면은 늦은 응답과 뒤로 가기를 걸러 낸다.

이 plan은 001이 소유한 공통 항목도 정한다. C1은 Java 17·Spring Boot·Gradle·PostgreSQL 백엔드 뼈대, C3은 경보 조회 계약과 시드, C7은 Docker Compose와 nginx·Let's Encrypt HTTPS 배포, C8은 TEST 경보다. B 소유 항목(C2 인증, C5 화면 공통, C4 해제 신호)은 [research.md 7절](./research.md#7-b-소유-항목의-임시-가정)에 임시 가정으로만 적었다.

## Technical Context

**Language/Version**: 서버 Java 17 대상(개발 PC JDK 21 가능, `options.release = 17`) · Spring Boot 4.2.1 / 화면 JavaScript(ES2022), Vue 3.5

**Primary Dependencies**: 서버는 Spring Web MVC, Spring Data JPA, Bean Validation, Flyway, Spring `RestClient`(OpenAI Responses API 호출)를 쓴다. API 확인용으로 springdoc-openapi 3.3.0(Swagger UI)을 `local` 프로필에서만 켠다([research 1-9](./research.md#1-9-api-문서-화면-swagger-ui)). 화면은 Vite, Vue Router, Pinia, vite-plugin-pwa, three, 카카오 지도 JS SDK를 쓴다.

**Storage**: PostgreSQL 16(경보·실종자·착의·`app_meta`). 모의 발령 사진은 서버 로컬 폴더 `${ONDONGNE_UPLOAD_DIR}`에 둔다.

**Testing**: JUnit 5, Spring Boot Test, MockMvc, Testcontainers(PostgreSQL), `spring-security-test`(T-1, 002 base 병합 뒤). 화면은 자동 테스트 없이 MR 재현으로 확인한다.

**Target Platform**: 리눅스 서버 1대(Docker Compose: nginx + backend + PostgreSQL), 휴대폰 브라우저(Android Chrome, iOS Safari) PWA, 관리자는 PC 브라우저.

**Project Type**: 웹 서비스(화면 저장소 + 서버 저장소 분리)

**Performance Goals**: 목록·상세 조회는 진행 중 경보 100건 이하에서 서버 응답 p95 300ms 이하. 착의 추출은 10초 안에 끝나거나 실패로 정리된다. 홈 첫 화면부터 상세까지 30초, 3번 이하의 누름(SC-001).

**Constraints**: HTTPS 필수(C7). 360px 이상 폭. API 키는 서버 `.env`에만 둔다. 로그에 원좌표·실명·원본 사진·인증키를 남기지 않는다(FR-025). 서비스 워커는 `/api/**`를 캐시하지 않는다. 12/23 시연.

**Scale/Scope**: 동시 진행 경보 수십 건, 시연 참관자 수십 명. 화면 3개(S-01 홈, S-02 상세, S-09 모의 발령), 공개 API 3개, 관리자 API 2개.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 원칙 | 확인 내용 | 설계 전 | 설계 후 |
| --- | --- | --- | --- |
| I. 조회와 참여 권한 구분 | 홈·상세·사진은 비로그인 공개. 발령과 시드 다시 만들기는 `/api/admin/**`에 두고 서버(B의 보안 설정)가 관리자만 허용. 수색·제보 버튼 자리만 두고 동작은 002·004 | 통과 | 통과. [contracts/alerts.md](./contracts/alerts.md)는 공개, [contracts/admin-alerts.md](./contracts/admin-alerts.md)는 관리자 |
| II. 원문과 기록의 한계 표시 | 원본 사진과 3D를 분리하고, 얼굴은 만들지 않으며 "참고용 착의 모델 (얼굴 비재현)" 배지를 붙인다. 근거 없는 항목은 미상(회색 `#9CA3AF`). 추출이 실패해도 원문과 사진은 보인다 | 통과 | 통과. 원문 대조기(research 3-3)가 저장 전에 근거 없는 값을 지운다 |
| III. 해제와 파기 보장 | 해제 경보는 목록 제외, 상세·사진 404, 늦은 추출 결과는 조건부 UPDATE로 버린다. 화면은 `no-store`, SW 미캐시, 요청 순번, 종료 확인 목록으로 복원을 막는다. 로그 규칙(research 1-8). 파기 자체는 005 | 통과 | 통과. 사진을 정적 경로가 아닌 상태 확인 경로로만 준다(research 2-6) |
| IV. 한 사람이 한 기능 | A가 001의 화면·서버·테스트를 맡고 B가 재현한다. 공통 오류 형식·경보 계약은 `contracts/`에 먼저 둔다. API 호출 계층은 B가 정하는 대로 옮긴다 | 통과 | 통과. [quickstart.md](./quickstart.md)가 B의 재현 절차다 |
| V. 실제 공공 API 수집 | 001은 모의 경보만 만든다. 응답에 `source`·`isTest`를 두어 003의 실제 수집 경보와 섞이지 않게 한다. 출처가 다른 경보를 합치는 코드는 없다 | 통과 | 통과. 실제 수집 검증은 003 범위 |

위반 없음. Complexity Tracking은 비워 둔다.

## Project Structure

### Documentation (this feature)

```text
specs/001-alert-appearance/
├── plan.md              # 이 파일
├── research.md          # Phase 0: 결정, 근거, 임시 가정
├── data-model.md        # Phase 1: 테이블과 상태
├── quickstart.md        # Phase 1: 실행·재현 절차
├── contracts/
│   ├── common.md        # C1 공통 오류 응답·시각·인증 가정
│   ├── alerts.md        # C3 공개 경보 조회 (B가 쓰는 계약)
│   ├── admin-alerts.md  # 모의 발령, 시드 다시 만들기
│   └── appearance-extraction.md  # 언어 모델 입출력 스키마와 원문 대조 규칙
└── tasks.md             # Phase 2 ($speckit-tasks)
```

### Source Code (repository root)

코드는 artifact 저장소에 두지 않는다. 같은 부모 폴더의 두 저장소에 있다.

```text
../backend/                                  # GitLab 03_team/backend (지금은 README만 있음)
├── build.gradle, settings.gradle, gradlew
├── .env.example                             # 키 이름만. .env는 Git 무시
├── compose.yaml                             # local: PostgreSQL / prod: nginx + backend + db
├── deploy/                                  # nginx 설정, deploy.sh
└── src/
    ├── main/java/com/ondongne/
    │   ├── OndongneApplication.java
    │   ├── common/                          # C1: 오류 응답, 예외 처리, 설정, 시간, 로그 필터
    │   ├── alert/                           # A: 001·003·005
    │   │   ├── api/                         # AlertController(공개), AdminAlertController(관리자), 요청·응답 DTO
    │   │   ├── application/                 # AlertQueryService, MockAlertService, SeedAlertService, AppearanceExtractionService
    │   │   ├── domain/                      # Alert, MissingPerson, Appearance, AppearanceValidator, Lexicon
    │   │   └── infra/                       # OpenAiAppearanceExtractor, LocalPhotoStorage
    │   ├── admin/                           # A: 관제 집계 (003)
    │   └── auth/, search/, report/, realtime/   # B: 002·004
    ├── main/resources/
    │   ├── application.yml, application-local.yml, application-prod.yml
    │   ├── db/migration/alert/              # V2026122015xx__*.sql
    │   ├── seed/test-alert.json, seed/test-person.png
    │   └── appearance/lexicon.json          # 색·품목·체형 동의어 사전
    └── test/java/com/ondongne/alert/        # T-1, T-2, T-3

../frontend/                                 # GitLab 03_team/frontend (Vue 3 프로토타입 있음)
└── src/
    ├── api/alerts.js, api/admin.js          # A: 001 호출 함수 (client.js는 B 소유)
    ├── views/HomeView.vue                   # S-01
    ├── views/AlertDetailView.vue            # S-02 (B 컴포넌트 끼울 자리 포함)
    ├── views/admin/MockAlertView.vue        # S-09 (지금 TestAlertView를 옮김)
    ├── components/alert/                    # AlertCard, AppearanceChips, Figure3D, TestBadge
    ├── composables/useAlertFreshness.js     # 요청 순번, 종료 확인 목록 (FR-020)
    ├── utils/appearance3d.js                # colorKey → 색, 체형 단계 → 모형 폭
    └── router/index.js                      # A는 경보·/admin/mock 경로만 추가 (가드는 B)
```

**Structure Decision**: 화면 코드는 `../frontend` 저장소, 서버 코드는 `../backend` 저장소에 있다. artifact 안에 `frontend/`, `backend/` 폴더를 만들지 않는다. tasks와 implement는 위 두 저장소의 경로를 쓰고, 각 저장소의 `feature/001-base`, `feature/001-us1` 같은 브랜치와 MR로 진행한다(SDD.md "이슈·브랜치·MR"). 서버는 도메인 패키지(`alert`, `auth` …) 단위로 나누고, 001은 `common`과 `alert`만 만든다. 화면은 001의 화면·경로·API 함수만 만들고 `client.js`, 레이아웃, 라우터 가드는 건드리지 않는다(기능 분담 7장).

### 구현 순서와 병합 단위

1. **001 base (서버)**: Gradle 프로젝트, `common`(오류 응답·설정·로그 필터), Flyway `alert` 스키마, 시드 초기화, 공개 조회 API 3개, T-2, Docker Compose(local). B보다 먼저 병합한다.
2. **001 base (배포)**: prod Compose, nginx, 인증서, 배포 스크립트. 배포 주소에서 시드 경보 목록이 나오면 1단계 완료 조건을 채운다(기능 분담 8장).
3. **US1·US2·US3 (화면)**: 홈 반경·정렬, 상세·착의 칩·3D, 늦은 응답 걸러 내기. 서버는 base 그대로 쓴다.
4. **US4**: 002 base(보안·시험용 로그인) 병합 뒤 진행한다. 모의 발령 API, 사진 저장, 착의 추출·원문 대조, 시드 다시 만들기, T-1·T-3, S-09 화면.
5. **US5**: 360px 점검과 배포 주소 재현.

**API 문서(서버, 따로 병합)**: US2 병합 뒤 backend `feature/001-swagger`에서 Swagger UI를 더한다. 이미 있는 목록·사진·상세 API만 다루고 동작과 응답 모양은 바꾸지 않는다. US3~US5와 순서가 얽히지 않는다.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

위반 없음.
