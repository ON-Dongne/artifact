# 002 작업 목록

담당 B · 교차 검토 A · 경로 기준은 artifact 루트다. T001 이후 A의 서버 골격을 기다리는 동안 T004를 모의 응답으로 먼저 진행한다. 서버 테스트는 001 T012 이후 연결한다. 각 US의 실패 테스트를 먼저 작성한다. 화면과 서버를 함께 확인하고 체크한다.

- [ ] T001 B가 contracts/api.md와 ../shared/demo.json의 경계·오류를 A와 대조하고 specs/shared/decisions.md의 관련 제안을 확인한다.

## US1 인증 후 바로 걷는다 · FR-001

- [ ] T002 [US1] ../backend/src/test 및 ../frontend/docs/screens.md에 SC-001의 재현 조건과 실패 기대값을 작성한다.
- [ ] T003 [US1] ../backend/src/main 아래 auth와 search 모듈에 카카오 인증 복귀, 본인 확인, 활성 경보 검사, 중복 세션 방지를 구현한다.
- [ ] T004 [US1] ../frontend/src 아래 router/index.js, layouts/MobileLayout.vue, stores/user.js에 세 탭·시트·복귀 의도를 구현하고 S-02용 버튼과 S-04의 제보 진입점을 제공한다. A가 공통 서버를 공유하기 전에는 인증과 수색 응답을 모의로 대체한다. SC-001을 실제 응답과 대조한다.

## US2 기록을 확인하고 돌아온다 · FR-002

- [ ] T005 [US2] ../backend/src/test 및 ../frontend/docs/screens.md에 SC-002의 재현 조건과 실패 기대값을 작성한다.
- [ ] T006 [US2] ../backend/src/main 아래 search 모듈에서 소유자·시각·좌표·중복 배치를 검사하고 종료·해제 뒤 쓰기를 거절한다. 마이 조회는 본인에게만 허용한다.
- [ ] T007 [US2] ../frontend/src 아래 views/SearchingView.vue, views/MyView.vue, stores/search.js, composables/useGeolocation.js에 경로·중단·복귀·파기 상태를 구현한다. SC-002를 실제 응답과 대조한다.

## US3 종료한 발길이 다음 주민에게 보인다 · FR-003

- [ ] T008 [US3] ../backend/src/test 및 ../frontend/docs/screens.md에 SC-003의 재현 조건과 실패 기대값을 작성한다.
- [ ] T009 [US3] ../backend/src/main 아래 search 모듈에서 마지막 배치·종료를 한 번 반영하고 세션별 거리·시간과 경보별 구간 집계를 반환한다.
- [ ] T010 [US3] ../frontend/src 아래 api/searches.js와 views/ZoneMapView.vue의 구역 흐름을 집계 지도로 교체한다. S-02·S-08용 공통 레이어와 종료 재시도를 제공한다. SC-003을 실제 응답과 대조한다.

- [ ] T011 A가 specs/shared/rehearsal.md의 해당 단계와 실패 조건을 재현한다. B가 두 코드 저장소의 MR과 결과를 기능 폴더의 review.md에 남긴다.
