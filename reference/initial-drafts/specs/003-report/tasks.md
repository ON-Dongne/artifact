# 003 작업 목록

담당 A · 교차 검토 B · 경로 기준은 artifact 루트다. 같은 기능 안에서는 위에서 아래로 진행한다. 각 US의 실패 테스트를 먼저 작성한다. 화면과 서버를 함께 확인하고 체크한다.

- [ ] T001 A가 contracts/api.md와 ../shared/demo.json의 경계·오류를 B와 대조하고 specs/shared/decisions.md의 관련 제안을 확인한다.

## US1 목격 내용을 한 번만 보낸다 · FR-001

- [ ] T002 [US1] ../backend/src/test 및 ../frontend/docs/screens.md에 SC-001의 재현 조건과 실패 기대값을 작성한다.
- [ ] T003 [US1] ../backend/src/main 아래 report 모듈에서 인증·활성 상태·입력·파일 검사와 중복 제출 방지, 해제 시 첨부 정리를 구현한다.
- [ ] T004 [US1] ../frontend/src 아래 views/ReportView.vue와 api/reports.js, api/client.js에서 multipart 처리와 폼 검증, 위치 권한, 전송 중 잠금, 사진 제외 재시도를 구현한다. B가 연결한 S-04의 report 라우트를 재사용한다. SC-001을 실제 응답과 대조한다.

## US2 신고 전에 안전 안내를 확인한다 · FR-002

- [ ] T005 [US2] ../backend/src/test 및 ../frontend/docs/screens.md에 SC-002의 재현 조건과 실패 기대값을 작성한다.
- [ ] T006 [US2] ../backend/src/main 아래 제보 저장과 외부 발신을 분리하고 성공 응답에 제보 식별자만 필요한지 검사한다. 신고 단독 동작은 서버에 위치를 기록하지 않는다.
- [ ] T007 [US2] ../frontend/src 아래 공통 안전 모달을 views/AlertDetailView.vue, views/SearchingView.vue, views/ReportView.vue에 연결한다. 위치 부재·취소·명시적 발신을 분리한다. SC-002를 실제 응답과 대조한다.

## US3 관리자가 해당 경보의 제보만 확인한다 · FR-003

- [ ] T008 [US3] ../backend/src/test 및 ../frontend/docs/screens.md에 SC-003의 재현 조건과 실패 기대값을 작성한다.
- [ ] T009 [US3] ../backend/src/main 아래 admin과 report 모듈에서 관리자 전용 조회·상태 변경, 집계 연동, 해제 정리와 감사 상태를 검증한다.
- [ ] T010 [US3] ../frontend/src 아래 views/admin/AdminDashboardView.vue와 api/admin.js에 경보 필터·새 제보 갱신·B의 집계 지도·전달 상태를 연결한다. SC-003을 실제 응답과 대조한다.

- [ ] T011 B가 specs/shared/rehearsal.md의 해당 단계와 실패 조건을 재현한다. A가 두 코드 저장소의 MR과 결과를 기능 폴더의 review.md에 남긴다.
