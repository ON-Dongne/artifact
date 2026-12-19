# 설계 판단과 확인할 차이

기준일 2026-12-19. [주제와 시연](https://app.notion.com/p/432f58c3261e812f971ad12bd71bc120), [사람이 작성한 요구사항](https://app.notion.com/p/432f58c3261e8127a849caef51f2b977), [스토리보드 v2](https://app.notion.com/p/432f58c3261e8154a77ad47cddf1e1c4)를 목표 동작으로 읽었다. [Git 운영](https://app.notion.com/p/432f58c3261e816fb552d9c7a84d763c)과 코드가 기존 구현의 기준이다. artifact f52e753 및 미커밋 문서, frontend 005d31e, backend 30493b6 기준이다.

## 개발 전에 함께 확인할 제안

| 번호 | 발견한 차이 | 검토안과 영향 |
|---|---|---|
| D1 | 기존 API는 전역 인증과 격자 참여를 가정한다. 요구 표의 복귀 지점은 상세, v2는 진행 화면이다. | 읽기와 112 안내는 공개, 참여·제보·마이는 로그인 후 복귀한다. 토스트는 대상 정보가 보이는 S-04를 연다. zones/join은 수색 세션으로 전환한다. |
| D2 | v2의 mock·resolve, tracks 쓰기와 기존 test·release, track 쓰기가 다르다. 제보는 Vue가 JSON, API 문서는 multipart다. | [001](../001-alert/contracts/api.md)은 test·release를 유지한다. [002](../002-search/contracts/api.md)는 단수 track 배치 쓰기와 복수 tracks 집계 읽기로 나눈다. [003](../003-report/contracts/api.md)은 multipart와 요청 키를 채택한다. Vue client.js의 JSON 고정 처리와 오류 코드 유실을 전환한다. 현재 AdminDashboardView의 NEW와 FORWARDED를 그대로 쓴다. |
| D3 | 조사안은 구역 확인과 경로 미저장, 요구는 GPS 경로 저장과 제보를 요구한다. | 가상 경보에 동의한 테스트 참여자로 제한한다. 종료 시 경로·거리·시간을 저장하고 공개는 구간 집계로 제한한다. 해제 시 원경로와 제보를 파기한다. 지연 이벤트는 버전으로 폐기한다. 실서비스 전환·법적 적합성은 별도 검토한다. |
| D4 | 백엔드에는 초기 README만 있다. 보고서에는 여러 서비스와 Kafka가 등장한다. | 단일 Spring Boot에 alert, appearance, auth, search, report, admin 경계를 둔다. 빌드 도구·JDK·DB와 해제 통지 수단은 미확정이다. A가 실행 명령과 잠금 방식, B가 인증 인터페이스를 먼저 제시한다. 기존 WS 주제를 우선 검토한다. |

합의 후 담당자가 01_plan/requirements.md, usecase.md, 02_design/api.md와 erd.md, 03_schedule 및 Notion API 예시, frontend/CLAUDE.md와 docs/screens.md를 함께 정리한다. 구버전 문서와 v2의 차이가 해소될 때까지 이 표를 남긴다.

## 조사에서 채택한 검증 항목

[아키텍처 딥리서치](https://app.notion.com/p/43bf58c3261e81feb0c7e62ce1dc4425) 첫머리에 나온 12/23 단일 서버 조건을 적용했다. 2.1의 네 상태는 외부 연동을 도입할 때 쓸 판정표다. 지금은 관리자 TEST 발령과 해제만 재현한다. TEST 해제는 공식기관의 해제로 표시하지 않는다.

| 외부 신호 | 공개 처리 | 자동으로 해선 안 되는 처리 |
|---|---|---|
| OFFICIAL_RESOLVED | 확인된 건만 차단·파기 | 동명이인 일괄 해제 |
| ABSENT_SUSPECTED | 정상 조회에서 누락된 건은 숨김·재확인 | 발견 완료 표시 |
| DISPLAY_EXPIRED | 표시 기한 만료로 숨김 | 공식 해제로 기록 |
| SYNC_FAILED | 마지막 동기화와 지연 사실을 알리고 상태 재검증 | 통신 실패를 삭제 신호로 처리 |

- 2.3과 [사례 조사](https://app.notion.com/p/43bf58c3261e819daaf6e3a92533c67a)를 참고해 제보는 관리자에게만 보낸다. 주민에게는 직접 접근 금지와 신고 연결을 제공한다. Misper의 경로 사례는 두 번째 주민의 선택을 묻는 검증으로 바꿨다.
- 3.1~3.3의 해제 후 늦은 응답, 불확실 위치, 모델 오인을 검증한다. LLM 실패 시 원문을 유지한다. [W3C Geolocation §6.5](https://www.w3.org/TR/geolocation/#request-a-position) 기준으로 앱 내 화면 이동과 브라우저 숨김을 구별한다.
- 6장의 장애 시연은 해제 직후의 늦은 응답과 추출 실패로 축소한다. 실제 공공 API 호출, 정량 연구 성과, 모든 기기에서의 0초 전파를 가정하지 않는다. 서버 차단 시점과 각 기기 수신·화면 제거 시점을 따로 잰다.
