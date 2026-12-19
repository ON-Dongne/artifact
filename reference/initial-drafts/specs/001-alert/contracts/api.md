# 001 API 계약안

공통 접두사 /api · JSON camelCase · 시각 ISO 8601 +09:00 · 인증은 Bearer · 오류 {status,code,message}. 미인증 401, 권한 없음 403, 입력 오류 400, 해제된 경보 409 ALERT_RELEASED. 해제 후 원문이나 좌표를 오류에 넣지 않는다. [공통 예시](../../shared/demo.json)와 [변경 근거](../../shared/decisions.md)를 참조한다.

| 메서드와 경로 | 권한 | 입력과 결과 |
|---|---|---|
| POST /admin/alerts/test | ADMIN | lastSeenLat, lastSeenLng, lastSeenAddr, rawMessage, missingPerson, sendPush=false → 201 {alertId,status,version,extractStatus} |
| GET /alerts?lat&lng&radius | 공개 | 200 활성 경보 배열. 좌표/반경 생략 시 기본 지역. 빈 배열과 오류 구분 |
| GET /alerts/{alertId} | 공개 | 200 공통 예시의 alert. 이미 해제된 ID는 409 ALERT_RELEASED, 미존재는 404 ALERT_NOT_FOUND |
| PATCH /admin/alerts/{alertId}/release | ADMIN | TEST만 허용. 200 {alertId,status,releasedAt,version,purgeStatus}. 재요청은 같은 결과 |

Alert는 TEST 출처와 ACTIVE → RELEASED 단방향 상태를 갖는다. PENDING, SUCCESS, FAILED는 착의 추출 상태다. 파기 상태 PENDING → DONE은 별도로 둔다. 상세와 사진은 no-store, PWA 캐시 제외. 경보별 기존 /topic/alerts/{alertId}에서 공통 예시의 release를 소비하는 안이다. 홈은 진입·포커스 복귀·목록 새로고침 시 재조회한다. 구독 단절 시 민감 정보는 가리고 재확인한다.
