<p align="center">
  <img src="./assets/logo-horizontal.png" alt="ON동네 로고" width="300" />
</p>

<h1 align="center">ON동네 — 명세 및 아키텍처 설계 (artifact)</h1>

<p align="center">
  <b>실종경보 실시간 수집 + 얼굴 비재현 3D 인상착의 + 비식별 발길 밀집도 기반 시민 참여 수색 플랫폼</b><br />
  운영 서비스: <a href="https://ondongne.site"><b>https://ondongne.site</b></a> |
  Organization: <a href="https://github.com/ON-Dongne"><b>github.com/ON-Dongne</b></a>
</p>

<p align="center">
  <a href="https://github.com/ON-Dongne/artifact/actions/workflows/ci.yml"><img src="https://github.com/ON-Dongne/artifact/actions/workflows/ci.yml/badge.svg" alt="Artifact Lock & Spec CI" /></a>
</p>

---

## 저장소 역할

이 저장소는 **ON동네**의 **프로젝트 헌법(`v1.2.0`)**, **Spec-Kit 기반 기능 명세(`specs/001` ~ `specs/006`)**, **도메인 및 실시간 API 계약(`contracts/`)**, 그리고 브랜드 및 합의 기준 무결성 잠금 도구([`tools/check_lock.py`](./tools/check_lock.py))를 관리하는 단일 진실 공급원(SSOT)입니다.

| 연관 저장소 | 설명 |
| :--- | :--- |
| [**ON-Dongne/artifact**](https://github.com/ON-Dongne/artifact) | 프로젝트 헌법, Spec-Kit 기능 명세(`001`~`006`), API 계약, 아키텍처 및 브랜드 기준 (현재 저장소) |
| [**ON-Dongne/backend**](https://github.com/ON-Dongne/backend) | Spring Boot 4.2 / Java 17 / PostgreSQL 16 / Flyway / WebSocket / Testcontainers 서버 |
| [**ON-Dongne/frontend**](https://github.com/ON-Dongne/frontend) | Vue 3 / Vite 8 / PWA / Three.js / Kakao Maps 모바일 수색 앱 및 관리자 관제 웹 |

---

## 핵심 원칙 및 기능 슬라이스 (`specs/`)

모든 구현과 검증은 [프로젝트 헌법 (`v1.2.0`)](./.specify/memory/constitution.md)과 [Spec-Kit 작업 가이드 (`SDD.md`)](./SDD.md), [기능 분류 및 2인 분담](./01_plan/feature-split.md)을 따릅니다. 각 기능은 `Specify -> Clarify -> Plan -> Tasks -> Analyze -> Implement -> Converge` 단계로 진행하며, 담당자가 서버와 화면 및 자동 테스트를 구현하고 상대 팀원이 별도 기기에서 재현 검증한 뒤 병합합니다.

| 번호 | 명세 디렉터리 | 담당 | 핵심 내용 및 계약 |
| :--- | :--- | :--- | :--- |
| **001** | [`specs/001-alert-appearance`](./specs/001-alert-appearance) | 장민주 (`@6luv`) | 실종경보 발령과 반경/전체 조회, LLM 구조화 인상착의 추출 및 얼굴 비재현 참고용 3D 마네킹 표현 |
| **002** | [`specs/002-search-tracking`](./specs/002-search-tracking) | 추창우 (`@CHOOSLA`) | 카카오 로그인 및 1회 동작 복귀, 프론트 공통 API/디자인 토큰 기반, 수색 세션과 오프라인 위치 묶음 저장 |
| **003** | [`specs/003-public-alert-sync`](./specs/003-public-alert-sync) | 장민주 (`@6luv`) | 행안부 긴급재난문자와 경찰청 안전Dream 실종경보 주기 수집, 좌표 변환(`EXACT`/`REGION`/`NONE`), 사건 연결 및 관제 화면 |
| **004** | [`specs/004-density-report`](./specs/004-density-report) | 추창우 (`@CHOOSLA`) | 역추적 방지(이탈 후 5분 지연 + 최근 3셀 제외) Geohash-8 4단계 발길 밀집도, 실시간 WebSocket, 목격 제보 및 112 안전 안내 |
| **005** | [`specs/005-release-purge`](./specs/005-release-purge) | 장민주 (`@6luv`) | 경보 공식 해제 시 조회/쓰기 즉시 차단, 4개 도메인(경보/수색/밀집도/제보) 독립 파기, 실패 재시도와 확인 파기 및 비식별 감사 이력 |
| **006** | [`specs/006-glb-mannequin`](./specs/006-glb-mannequin) | 장민주 (`@6luv`) | 상세 3D 착의 모델을 연령별(유아/어린이/청소년/성인/고령자) 마네킹과 의상 파츠 조립, 제자리걸음으로 개선, 모형을 받지 못하면 도형 인형으로 대체 |

---

## 무결성 잠금 검사 (`ondongne-lock`)

합의 없이 변경되면 안 되는 프로젝트 헌법, 작업 절차(`SDD.md`), 기능 분담(`01_plan/feature-split.md`), 브랜드 컬러 및 원본 에셋(`assets/*.png`), 팀 로컬 스킬 동기화 상태는 [`artifact-lock.json`](./artifact-lock.json)의 SHA-256 해시로 잠겨 있으며 모든 PR과 푸시마다 GitHub Actions에서 자동 검증됩니다.

```bash
python tools/check_lock.py
```

---

## 디렉터리 구조

```text
artifact/
├── .github/workflows/ci.yml   # 잠금 무결성 및 명세 구조 자동 검증 CI
├── .specify/memory/           # 승인된 프로젝트 헌법 (constitution.md v1.2.0)
├── .agents/skills/            # Codex 및 Antigravity 공유 Spec-Kit / handoff / lock 스킬
├── .claude/skills/            # Claude Code용 Spec-Kit / handoff / lock 스킬
├── specs/                     # 활성 기능 명세 (기준 문서)
│   ├── 001-alert-appearance/
│   ├── 002-search-tracking/
│   ├── 003-public-alert-sync/
│   ├── 004-density-report/
│   ├── 005-release-purge/
│   └── 006-glb-mannequin/
├── 01_plan/                   # 기능 분담(feature-split.md), 공공 API 검증 기록 등
├── 02_design/                 # 브랜드 및 마스코트 기준(brand-mascot.md), 초기 설계 문서
├── 03_schedule/               # 일정 및 사후 재현 점검표
├── 04_presentation/           # 최종 발표 자료 (PPT)
├── assets/                    # 확정 브랜드 로고, 마스코트, PWA 아이콘 원본
├── reference/initial-drafts/  # 초기 비교용 초안 (현재 구현 기준 아님)
├── tools/                     # check_lock.py, check-sdd.ps1, select-feature.ps1
├── artifact-lock.json         # 핵심 문서 및 에셋 SHA-256 잠금 매니페스트
└── SDD.md                     # 2인 3저장소 Spec-Kit 협업 절차
```

> 참고: `01_plan/requirements.md`, `01_plan/usecase.md`, `02_design/api.md`, `02_design/erd.md`, `03_schedule/wbs.md`에는 초기 기획 단계의 격자 배정 초안이 일부 포함되어 있으며, 실제 구현과 검증의 최종 기준은 항상 **`specs/001` ~ `specs/006`의 명세 및 `contracts/`** 입니다.
