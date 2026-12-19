# 001 작업 목록

담당 A · 교차 검토 B · 경로 기준은 artifact 루트다. 같은 기능 안에서는 위에서 아래로 진행한다. 각 US의 실패 테스트를 먼저 작성한다. 화면과 서버를 함께 확인하고 체크한다.

- [ ] T001 A가 contracts/api.md와 ../shared/demo.json의 경계·오류를 B와 대조하고 specs/shared/decisions.md의 관련 제안을 확인한다.

- [ ] T012 A가 D4 합의 후 ../backend/에 Spring Boot 빌드 래퍼·기동 테스트와 활성 경보 조회/잠금 인터페이스를 추가한다. ../backend/README.md에 실행·테스트 명령을 적어 B에게 공유한다.

## US1 모의 경보가 주민에게 보인다 · FR-001

- [ ] T002 [US1] ../backend/src/test 및 ../frontend/docs/screens.md에 SC-001의 재현 조건과 실패 기대값을 작성한다.
- [ ] T003 [US1] ../backend/src/main 아래 alert 모듈에 TEST 생성, ACTIVE 전용 거리순 조회·상세, ADMIN 검사를 구현한다. 원문 저장과 보강 요청을 분리한다.
- [ ] T004 [US1] ../frontend/src 아래 views/admin/TestAlertView.vue, views/HomeView.vue, api/admin.js, api/alerts.js에서 생성·목록과 빈 상태를 연결한다. 다른 경보의 착의 복사, 구역 수, 기본 푸시를 제거한다. SC-001을 실제 응답과 대조한다.

## US2 옷차림의 근거를 확인한다 · FR-002

- [ ] T005 [US2] ../backend/src/test 및 ../frontend/docs/screens.md에 SC-002의 재현 조건과 실패 기대값을 작성한다.
- [ ] T006 [US2] ../backend/src/main 아래 appearance 모듈에 원문 근거가 있는 필드만 허용하고 실패·지연 시 원문 조회를 유지한다. 합성 입력과 실제 추출 결과를 구별한다.
- [ ] T007 [US2] ../frontend/src 아래 views/AlertDetailView.vue, components/alert/Figure3D.vue, utils/appearance3d.js에 회전·미상·원문 대체 화면과 B의 수색 진입점을 연결한다. SC-002를 실제 응답과 대조한다.

## US3 해제 후 노출과 쓰기를 막는다 · FR-003

- [ ] T008 [US3] ../backend/src/test 및 ../frontend/docs/screens.md에 SC-003의 재현 조건과 실패 기대값을 작성한다.
- [ ] T009 [US3] ../backend/src/main 아래 alert 해제 트랜잭션, 수색·제보 정리 호출, 미디어 삭제 재시도, 최소 감사 기록과 ALERT_RELEASED 통지를 구현한다.
- [ ] T010 [US3] ../frontend/src 아래 api/client.js와 경보 상태 모듈에서 버전 검사, 캐시 무효화, 복귀 재검증을 구현하고 views/admin/AdminDashboardView.vue에 해제 결과를 표시한다. SC-003을 실제 응답과 대조한다.

- [ ] T011 B가 specs/shared/rehearsal.md의 해당 단계와 실패 조건을 재현한다. A가 두 코드 저장소의 MR과 결과를 기능 폴더의 review.md에 남긴다.
