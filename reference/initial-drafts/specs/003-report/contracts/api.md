# 003 API 계약안

공통 접두사 /api · JSON camelCase · 시각 ISO 8601 +09:00 · 인증은 Bearer · 오류 {status,code,message}. 미인증 401, 권한 없음 403, 입력 오류 400, 해제된 경보 409 ALERT_RELEASED. 해제 후 원문이나 좌표를 오류에 넣지 않는다. [공통 예시](../../shared/demo.json)와 [변경 근거](../../shared/decisions.md)를 참조한다.

| 메서드와 경로 | 권한 | 입력과 결과 |
|---|---|---|
| POST /alerts/{alertId}/reports | 회원 | multipart data={lat,lng,seenAt,description,requestId}, photo 선택(10MB 이하) → 201 {reportId,status} |
| GET /admin/summary | ADMIN | 200 경보별 참여·제보 건수 요약. 원경로 제외 |
| GET /admin/reports?alertId&status | ADMIN | 200 해당 경보 제보 목록. 타 경보 혼합 금지 |
| PATCH /admin/reports/{reportId} | ADMIN | {status} → 200 {reportId,status}. 전달 완료는 해제와 독립 |

제보 상태 기존 NEW → FORWARDED 유지. HIDDEN은 관리자 숨김이며 해제와 별개다. requestId는 경보와 작성자 범위에서 유일하다. 같은 성공 요청은 기존 결과를 반환한다. 입력 오류 400, 사진 용량 초과 413, 해제 시 409. 사진 접근에도 권한과 활성 상태를 재검사한다. 112 안내는 단말 기능이다.
