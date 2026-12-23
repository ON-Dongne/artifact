# Quickstart Validation Guide: 004 발길 밀집도와 실시간 갱신, 목격 제보와 112 안내

**Feature**: `004-density-report` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

이 문서는 구현 완료 후 자동 테스트(`T-1`~`T-8`), `C8` 3단계 성능 측정, 상대(A) 타 기기 재현을 실행하는 검증 절차 가이드다. 구현 코드나 테스트 본문은 [tasks.md](./tasks.md) 단계에서 형제 저장소(`../backend`, `../frontend`)에 작성한다.

## 1. 사전 준비

- Docker 실행 중 (백엔드 Testcontainers PostgreSQL 16 테스트용)
- Node `>= 22.18` (프론트엔드 빌드/린트용)
- 환경변수 설정 (`../backend/.env`): 기존 `001`/`002`와 동일하며 추가 비밀 키는 필요 없다. `ONDONGNE_UPLOAD_DIR`가 쓰기 가능해야 한다.
- 배포/프록시 환경의 nginx `/ws/` 설정은 `backend/deploy/nginx.conf` (`feature/004-density-report`, `backend!14`)에 직접 반영되었고 `WebSocketConfig`가 `ONDONGNE_DOMAIN`을 자동 허용한다. `backend!14` 병합 후 `bash deploy/deploy.sh`를 실행하면 별도 수동 nginx 편집 없이 실시간 연결이 활성화된다 ([contracts/realtime.md](./contracts/realtime.md) 6절 참고).

## 2. 서버 자동 테스트 (`T-1`~`T-8`)

`../backend` 폴더에서 실행한다.

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location 'C:\Users\cnckd\Dev\SSAFY\finalproject\backend'
.\gradlew.bat test
```

| 항목 | 검증 내용 | 기대 결과 |
| --- | --- | --- |
| `T-1` | 동일 참여자가 같은 Geohash-8 구간을 여러 번 왕복/체류 | 해당 셀 `participantCount == 1`, `level == 1` |
| `T-2` | `accuracyM > 50`, `speed > 15m/s`, `>= 60s` 단절 직선 구간 포함 | 제외 지점 및 단절 직선 위 중간 셀이 `density_cells`에 반영되지 않음 |
| `T-3` | `GET /api/alerts/{alertId}/density` 응답 JSON 필드 검사 | `alertId`, `updatedAt`, `cells[{cellHash, participantCount, level}]` 외 식별자/시각/순서/원경로 키 `0건` |
| `T-4` | 비로그인 및 해제된 경보에 `POST /api/alerts/{alertId}/reports` (JSON/multipart) | 비로그인 `401`, 해제 경보 `404`/`409` 거부 및 DB `0건` |
| `T-5` | 비로그인/일반 시민의 관리자 제보 목록, 사진, 상태 변경, 지표 조회 | 모두 `401`/`403` 거부, 관리자(`ROLE_ADMIN`)만 `200`, `HIDDEN <-> UNHANDLED <-> FORWARDED` 되돌리기 및 `unhandledReports` 재반영 확인 |
| `T-6` | 실제 경보에 합성 경로 투입 및 비관리자 투입/삭제 요청, `TEST` 경보 투입/삭제 | 실제 경보 거부(`409`), 비관리자 `401`/`403`, `TEST` 경보 투입 후 `REAL`과 분리 저장 및 삭제 시 `REAL` 보존 |
| `T-7` | `SearchDensityPurgeService` 및 `ReportPurgeService` 실행 + 재실행 + 늦은 요청/재접속 | 모든 밀집도/합성/제보 DB 행 및 물리 사진 파일 `0건`, 2회차 호출 오류 없이 `0건`, 늦은 제보/트랙/합성 투입 차단 |
| `T-8` | 진행 중(`ACTIVE`) 수색의 `5분` 이탈 지연, 최근 고유 `3개` 셀 제외, 재방문 철회, 무변경 발행 생략, `30초` 성숙 스윕, `COMPLETED`/`SYNTHETIC` 즉시 반영 | 현재 체류 셀과 최근 `3개` 고유 셀 및 이탈 `5분` 미만 셀 제외, 재방문 시 다시 제외, 공개 셀 무변경 시 DB 쓰기/WebSocket 발행 생략, `5분` 경과 + 꼬리 이탈 셀 승격, 종료 및 합성 기록 전체 즉시 반영 |

## 3. C8 합성 참여자 3단계 갱신 시간 측정

`SyntheticTrackIntegrationTest` 또는 관리자 `TEST` 경보에서 `10 / 50 / 200`명 규모로 투입하며 비식별 소요 시간만 기록한다.

```powershell
.\gradlew.bat test --tests "com.ondongne.search.SyntheticTrackIntegrationTest"
```

기록 형식 (실제 좌표, 사용자 ID, 토큰, 사진 금지):

| 단계 | 참여자 수 | 투입 지점 수 | 갱신 셀 수 | `elapsedMs` | 비고 |
| --- | ---: | ---: | ---: | ---: | --- |
| 1단계 | 10 | 200 | 112 | 111 | `TEST` 경보 실측 (2026-12-21, Testcontainers PostgreSQL 16) |
| 2단계 | 50 | 1000 | 251 | 461 | `TEST` 경보 실측 (2026-12-21, Testcontainers PostgreSQL 16) |
| 3단계 | 200 | 4000 | 339 | 2449 | `TEST` 경보 실측 (2026-12-21, Testcontainers PostgreSQL 16) |

## 4. 프론트엔드 정적 검증

`../frontend` 폴더에서 실행한다.

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Set-Location 'C:\Users\cnckd\Dev\SSAFY\finalproject\frontend'
npm run lint
npm run build
```

- `lint:design`에서 리터럴 색상, 미정의 `var(--*)`, z-index 매직 넘버 오류 `0건`
- 빌드 산출물에 오류 없음

## 5. 상대(A) 타 기기 재현 체크리스트 (헌법 IV)

1. **4단계 발길 밀집도 (비로그인, `360px` 모바일)**:
   - 수색 현황(`/status`)과 실종자 상세(`/alerts/:id`) 미니 지도에서 4단계(안 간 길 파란 점선, 1~2명 초록, 3~4명 주황, 5명 이상 빨강)와 범례 확인. 골목길 표시는 [008 quickstart](../008-road-footprints/quickstart.md) 5장으로 본다.
   - 진행 중 경보가 두 건 이상일 때 수색 현황의 "바꾸기"를 누른다(FR-004a). 위치를 허용한 적이 없으면 위치를 묻지 않고 "전국"이 먼저 열리고, 이미 허용했고 반경 안에 경보가 있으면 "내 주변"이 먼저 열린다. 경보마다 "발길 있음"이나 "아직 발길 없음"이 보이고, 고르면 지도가 그 경보로 바뀐다.
   - 완료율, `%`, `"수색 완료"` 문구와 개인 원경로/참여자 식별 정보 `0건` 확인.
   - 수색 진행(`/alerts/:id/searching`)에서 밀집도 위에 본인 파란 경로가 실시간 중첩되어 구분되는지 확인.
   - **진행 중(`ACTIVE`) 보호 장치 참고**: 진행 중 수색은 단독 위치 추적 방지를 위해 `5분` 이탈 지연과 최근 고유 `3개` 셀 제외가 적용되어 현재 위치와 직전 이동 구간은 공개 밀집도에 즉시 나타나지 않는다. `COMPLETED`(수색 종료)와 `SYNTHETIC`(합성 경로) 기록은 즉시 전체 표시된다.
2. **실시간 갱신 및 재접속 (`5초` 이내)**:
   - 기기 1(수색 현황/진행)과 기기 2(PC 관제 화면)를 연 상태에서 밀집도 변경, 새 제보 등록 시 새로 고침 없이 반영 확인.
   - 한쪽 네트워크를 잠시 끊은 사이 경보를 해제한 뒤 재연결했을 때 해제된 경보의 밀집도, 제보, 수색 상태가 즉시 비워지고 재노출되지 않는지 확인.
   - WebSocket을 차단한 환경(개발자 도구 또는 프록시)에서 새로 고침 시 최신 상태가 정상 조회되는지 확인.
3. **목격 제보 흐름 (`360px` 모바일)**:
   - 비로그인으로 `"비슷한 사람 제보하기"` 클릭 -> 로그인 시트 -> 해당 제보 화면으로 1회 복귀(취소 시 미진입).
   - 화면 최상단 `"직접 접촉하거나 뒤쫓지 마세요"` 경고 문구 우선 노출 확인.
   - 위치 권한 허용 시 1회 위치/시각 자동 입력 및 핀 미세 조정, 권한 거부 시 수동 핀 안내 확인.
   - 메모 공란 제출 차단, 사진 실패 재현 시 `"메모와 위치만 먼저 보내기"` 1탭으로 내용 유실 없이 등록 후 112 안전 안내로 이동 확인.
4. **112 안전 안내 (비로그인, `TEST` 차단)**:
   - 비로그인으로 실종자 상세와 수색 진행의 `112` 버튼 클릭 -> 로그인 요구 없이 안전 안내 문구, 현재 주소, 주소 복사 버튼 확인.
   - 위치 권한 거부 시 주소만 비우고 안전 안내와 발신 선택 유지 확인.
   - `TEST` 경보에서 발신 선택 시 전화 앱(`tel:112`)을 열지 않고 시연 차단 안내만 표시되는지 확인.
   - 실제 공공 경보 기반 화면에서 `[자료 출처: 경찰청]` 표기가 가려지지 않는지 확인.
5. **관제 제보 피드 (PC 화면)**:
   - 관리자 로그인으로 `/admin` 접속 -> 경보별 최신순 제보 목록과 지도 위 제보 핀 확인.
   - `"경찰에 전달했어요"`, `"숨기기"`를 누른 뒤 새 제보 수가 줄고, 숨긴 제보에서 `"다시 보이기"`를 누르면 새 제보 수가 `+1` 되는지 확인.
   - 운영 도구의 "시연용 이웃 발길"에서 TEST 경보를 골라 넣고 뺄 때 관제 지도의 발길이 바뀌는지 확인(FR-027).
   - 일반 시민 계정 및 비로그인으로 제보 API 호출 시 `401`/`403` 확인.
6. **비식별 증거 점검**:
   - 서버 로그, 브라우저 콘솔, 시험 결과 기록에 원좌표, 실명, 원본 사진, JWT 토큰, API 키가 남지 않았는지 확인.
