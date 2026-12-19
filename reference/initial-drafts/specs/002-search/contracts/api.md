# 002 API 계약안

공통 접두사 /api · JSON camelCase · 시각 ISO 8601 +09:00 · 인증은 Bearer · 오류 {status,code,message}. 미인증 401, 권한 없음 403, 입력 오류 400, 해제된 경보 409 ALERT_RELEASED. 해제 후 원문이나 좌표를 오류에 넣지 않는다. [공통 예시](../../shared/demo.json)와 [변경 근거](../../shared/decisions.md)를 참조한다.

| 메서드와 경로 | 권한 | 입력과 결과 |
|---|---|---|
| POST /auth/kakao | 로그인 | {code,redirectUri} → 200 {accessToken,refreshToken,isNewUser,user}. 로그인 취소 시 이전 화면 |
| POST /alerts/{alertId}/searches | 회원 | 201 {sessionId,alertId,startedAt}. 동시 활성 세션은 409 ALREADY_SEARCHING |
| POST /searches/{sessionId}/track | 소유자 | {batchId,points:[{lat,lng,recordedAt}]} → 204. 같은 배치 재전송은 무시 |
| PATCH /searches/{sessionId}/finish | 소유자 | {batchId,points} 잔여분 포함 → 200 {sessionId,endedAt,durationMinutes,distanceM}. 재종료도 같은 요약 |
| GET /alerts/{alertId}/tracks | 공개 | 200 {alertId,version,segments:[{segmentId,geometry,band}]}. geometry는 공개 기준선 [lng,lat] 배열, band는 0~3 |
| GET /users/me/searches | 본인 | 200 본인 활동 요약 배열. 파기 후에는 비식별 처리 상태만 |

세션 ACTIVE → FINISHED 또는 해제 시 중단. 종료 후 새 배치는 409 SESSION_ENDED. 해제 경합은 ALERT_RELEASED 우선. 재시도는 현재 탭 메모리에서만 하며 해제·로그아웃 시 버린다. 미전송분이 있으면 종료 완료로 표시하지 않는다.
