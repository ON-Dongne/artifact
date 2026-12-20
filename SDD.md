# ON동네 두 사람의 Spec Kit 작업 가이드

현재 단계는 **001·002 명세 준비**다. [프로젝트 헌법](.specify/memory/constitution.md)은 12/20 4차 회의에서 1.1.0으로 승인했고, 실제 공공 API 수집과 해제 시 원자료·집계 파기, 두 사람의 기능별 책임을 담고 있다. [기능 분류와 2인 분담](01_plan/feature-split.md)에 MVP·추가·심화 분류, 공통 계약, 의존 관계, 명세 번호를 정리했다. 다음은 001·002 specify다.

## 먼저 맞출 범위

- MVP에서 행안부 긴급재난문자와 안전Dream 실종경보를 실제로 수집한다. 정상 0건, 인증 실패, 유효 데이터 수신·변환을 구별한다. 모의 경보는 반복 시연용이다.
- 연속 위치 기록은 수색 중에만 허용한다. 수색을 종료하면 집계에 사용하고 경보가 해제되면 원자료와 구간 집계를 함께 파기한다. 공개 지도에는 집계만 표시한다.
- MVP가 일찍 끝나면 시연 전에도 Kafka와 MSA를 각각 후보로 검토한다. 기본 시연 흐름을 유지하고 효과와 복귀 방법을 확인한다.
- [초기 초안](reference/initial-drafts/README.md)은 비교용이다. 특히 모의 경보만으로 MVP를 완료한다는 가정과 격자 배정은 폐기했다.

## 작업 환경

GitLab 03_team의 artifact, frontend, backend를 같은 부모 폴더 아래 둔다. Spec Kit은 artifact에서 실행한다. 각자 별도 체크아웃을 사용한다. 팀 공유는 Git으로 한다. 기존 변경을 확인한 뒤 문서는 docs/기능명, 화면과 서버는 각각 feature/기능명 브랜치를 사용한다. 명세와 이슈, MR을 잇는 방법은 아래 [이슈·브랜치·MR](#이슈브랜치mr)을 따른다.

| 도구 | 헌법 검토 | 새 기능 명세 | 스킬 위치 |
|---|---|---|---|
| Codex | `$speckit-constitution` | `$speckit-specify` | .agents/skills |
| Claude Code | `/speckit-constitution` | `/speckit-specify` | .claude/skills |
| Antigravity | `/speckit-constitution` | `/speckit-specify` | .agents/skills 공유 |

위 명령은 각 에이전트 채팅에서 쓴다. Codex와 agy의 스킬 경로가 같아 CLI에는 Codex와 Claude만 등록했다. agy에서는 공용 문서 속 `$speckit-...` 예시도 `/speckit-...`로 호출한다. agy를 같은 경로에 강제 중복 설치하면 두 설치 기록이 충돌한다.

PowerShell 7에서 `./tools/check-sdd.ps1`로 설치 상태를 확인한다. 이 검사는 요구사항 정합성, API 연결이나 기능 완료를 판정하지 않는다. CLI 기준 버전은 1.5.1이다. Git으로 받은 기존 체크아웃에 강제 초기화를 반복할 필요는 없다.

## 다음 기능을 둘이 검토하는 순서

명세 번호와 담당은 [기능 분담 9장](01_plan/feature-split.md#9-spec-kit-진행-순서)을 따른다. A는 001(경보 발령과 조회, 착의 추출), 003(공공 경보 수집과 관제 화면), 005(해제와 파기)를 맡고, B는 002(수색과 위치 수집), 004(발길 밀집도, 실시간 채널, 목격 제보)를 맡는다. 001과 002를 동시에 시작하고, 상대 기능이 아직 없으면 목 데이터로 채운다. 두 사람이 동시에 만들 때 번호가 겹치지 않도록 `SPECIFY_FEATURE_DIRECTORY=specs/002-search-tracking`처럼 디렉터리를 직접 지정한다.

1. **Specify**에서 담당자가 사용자 행동과 완료 조건을 작성한다. 상대는 해제 경합, 실패 시 동작, 비로그인 경로를 보완한다. 테스트는 서버의 위험한 규칙만 자동 테스트로 하고 화면 동작은 MR 재현으로 확인한다(12/20 합의). tasks는 명세가 요청한 테스트만 만들기 때문에, 자동 테스트로 확인할 규칙을 명세의 "확인 방법"에 적는다.
2. **Clarify**에서 [기능 분담 10장](01_plan/feature-split.md#10-함께-정할-것)의 해당 항목을 정한다. 003은 두 출처의 동일 사건 판정과 목록에서 사라진 동안의 표시 여부를 여기서 정한다. 결정 전에는 미검출을 해제로 간주하지 않는다.
3. **Plan**에서 수집 주기, 호출 제한, 데이터 모델, 권한, 해제 통지, 실패 복구를 설계한다. 두 사람이 API 예시와 필요한 기술 선택을 확인한다. 상태 변경 전후의 헌법 준수 여부를 점검한다. 남의 공통 항목은 설계하지 않고 쓰는 데 필요한 만큼만 임시 가정으로 적으며, 001·002의 plan 순서는 [기능 분담 4장](01_plan/feature-split.md)을 따른다. 임시 가정과 목 데이터는 상대 명세·plan, 스토리보드 v2, 지금 frontend의 목 순서로 근거를 찾아 만들고, 가져온 곳을 research.md에 적는다. plan 템플릿은 코드가 한 저장소 안에 있다고 가정하므로, Project Structure의 Structure Decision에 화면 코드는 `../frontend`, 서버 코드는 `../backend` 저장소에 있다고 적는다. 그래야 tasks와 implement가 artifact 안에 `frontend/`, `backend/` 폴더를 새로 만들지 않는다.
4. **Tasks → Analyze**에서 공통 선행 작업과 병렬 가능 작업을 구별하고 누락과 모순을 확인한다. 각 기능은 한 사람이 화면과 서버, 테스트를 맡고 상대가 재현한다.
5. **Implement → Converge**에서 두 코드 저장소의 MR과 검증 결과를 연결한다. 미충족 항목을 작업에 추가하고 다시 검증한다. 확인된 명세는 Git에 남긴다.

각 단계를 따로 검토한다. 새 기능의 번호는 기능 분담 9장대로 미리 정해 두고, 명세를 만들면 바로 상대에게 공유한다. 이미 생성된 기능을 다시 선택할 때만 `./tools/select-feature.ps1 001`처럼 해당 번호를 쓴다. 선택값은 Git이 무시하는 .specify/feature.json에 저장된다.

## 이슈·브랜치·MR

Spec Kit에는 GitLab 이슈를 만드는 공식 기능이 없다. 공식 확장은 GitHub용이고, GitLab용은 검증되지 않은 커뮤니티 확장이라 설치할 수 없다. 그래서 아래 흐름을 직접 따른다. 노션 [Git](https://app.notion.com/p/432f58c3261e816fb552d9c7a84d763c) 페이지에도 같은 내용이 있다.

| 무엇 | 어디 | 이름 | 언제 |
|---|---|---|---|
| 이슈 | artifact, 명세 하나에 하나 | `[001] 경보 발령과 조회, 착의 추출` | specify로 명세 폴더를 만들 때 연다. converge가 끝나면 담당자가 닫는다 |
| 명세 브랜치와 MR | artifact | `docs/001-alert-appearance` | specify 때 Draft MR을 열고 단계마다 커밋한다. analyze까지 끝나면 상대가 확인하고 병합한다 |
| 코드 브랜치와 MR | frontend, backend | 공통 작업은 `feature/001-base`, 사용자 스토리는 `feature/001-us1` | tasks.md의 Setup·Foundational 묶음 하나, 사용자 스토리 하나마다 MR 하나. 공통 작업 MR을 먼저 병합한다 |

MR 설명은 각 저장소의 `.gitlab/merge_request_templates/Default.md`를 따른다. 이슈는 다른 저장소에서 `artifact#3`처럼 가리킨다. 화면과 서버가 같이 바뀌면 두 MR이 서로를 적는다. 커밋 메시지는 지금 규칙대로 `type: 설명`이고 이슈 번호는 커밋이 아니라 MR에 적는다.

병합은 상대가 MR의 확인 방법을 다른 기기나 별도 세션에서 따라 해 본 뒤에 한다(헌법 IV). 상대가 승인하면 작성자가 병합하고 브랜치를 지운다. 구현 중 tasks.md의 완료 체크와 converge 기록은 artifact master에 바로 올려도 된다.

[공식 도입 가이드](https://github.github.io/spec-kit/how-to/existing-projects.html) · [단계별 명령](https://github.github.io/spec-kit/reference/agentic-sdd.html)
