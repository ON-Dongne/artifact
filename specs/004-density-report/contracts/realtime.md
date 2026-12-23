# Contract: 실시간 갱신 WebSocket 및 경보 해제 신호 (C6, C4)

**Feature**: `004-density-report` | **Date**: 2026-12-21 | **Spec**: [spec.md](../spec.md)

## 1. 엔드포인트 및 보안

- **프로토콜**: 원시 JSON 텍스트 프레임 WebSocket (`spring-boot-starter-websocket`, STOMP 미사용).
- **SecurityConfig 규칙**: `/ws/**` HTTP 업그레이드 핸드셰이크는 Spring Security HTTP 필터에서 `permitAll()`로 통과시킨다. 관리자 채널의 실제 인증 및 인가는 연결 직후 **첫 프레임 `AUTH` 핸드셰이크**에서 `JwtTokenService`로 강제한다 (쿼리 파라미터 `?token=...` 금지, 액세스 로그 유출 방지).
- **Origin 검증**: `WebSocketConfig`의 `setAllowedOriginPatterns`는 `ondongne.cors-origins` (로컬) 및 `ONDONGNE_DOMAIN` (배포 동일 출처, 스킴 미포함 시 `https://` 자동 부여)으로 제한한다.

| 채널 | URL | 인증 방식 | 허용 이벤트 |
| --- | --- | --- | --- |
| 공개 경보 채널 | `ws(s)://<host>/ws/alerts/{alertId}` | 비인증 (단, 연결 시 `isCitizenVisible(alertId)` 확인; `RELEASED`이면 즉시 `ALERT_RELEASED` 전송 후 close `1000`, `PENDING_REVIEW` 또는 없음이면 close `4404`, `HIDDEN_*`는 연결 허용) | `DENSITY_UPDATED`, `ALERT_RELEASED` |
| 관리자 관제 채널 | `ws(s)://<host>/ws/admin` | 연결 후 `5초` 이내 첫 프레임 `AUTH` (`ROLE_ADMIN` 필수) | `AUTH_OK`, `REPORT_UPDATED`, `KPI_UPDATED`, `DENSITY_UPDATED`, `ALERT_RELEASED` |

## 2. 관리자 첫 프레임 인증 핸드셰이크

1. 클라이언트 -> 서버 (연결 직후 `5초` 내 전송 필수):

```json
{
  "type": "AUTH",
  "token": "<jwt-access-token>"
}
```

2. 서버 검증:
   - `JwtTokenService.parse(token)` 실패 또는 `5초` 타임아웃: close code **`4401`** (`UNAUTHORIZED`).
   - `user.role() != UserRole.ADMIN`: close code **`4403`** (`FORBIDDEN`).
   - 검증 통과 전에는 어떤 브로드캐스트 이벤트도 전송하지 않는다.
3. 서버 -> 클라이언트 (통과 시):

```json
{
  "type": "AUTH_OK"
}
```

4. 하트비트: 클라이언트가 `{ "type": "PING" }` 전송 시 서버는 `{ "type": "PONG" }` 응답. (프록시 유휴 끊김 방지, 기본 `25초` 주기)

## 3. 서버 -> 클라이언트 이벤트 스키마

### `DENSITY_UPDATED` (공개 `/ws/alerts/{alertId}`, 관리자 `/ws/admin`)

```json
{
  "type": "DENSITY_UPDATED",
  "alertId": 12,
  "updatedAt": "2026-12-21T21:40:12+09:00",
  "cells": [
    { "cellHash": "wydm61x2", "participantCount": 2, "level": 1 }
  ],
  "roads": null
}
```

- `roads`는 008이 더한 골목길 발길이다. `GET /density`의 `roads`와 같은 모양이고 길 자료가 없으면 `null`이다([008 roads-api.md](../../008-road-footprints/contracts/roads-api.md)).

- **진행 중 수색 보호 장치**: `ACTIVE` 세션은 `5분` 이탈 지연(`ondongne.density.active-delay: PT5M`)과 최근 방문 고유 `3개` 셀 제외(`ondongne.density.active-tail-exclude-cells: 3`)를 통과한 공개 적격 셀만 `cells`에 포함된다. `COMPLETED`와 `SYNTHETIC` 세션은 모든 유효 셀을 즉시 반영한다.
- **무변경 발행 생략**: `ACTIVE` 세션의 적격 셀 집합이 이전 `density_cell_visits` 집합과 동일하면(`oldCells.equals(newCells)`) `DENSITY_UPDATED`를 발행하지 않아 `10초` 배치 업로드 주기가 드러나지 않게 한다. `30초` 성숙 스윕(`ondongne.density.maturation-sweep-ms: 30000`) 역시 실제 적격 셀 변화가 생긴 경보에만 발행한다.

### `REPORT_UPDATED` (관리자 `/ws/admin` 전용, 비관리자 절대 미전송)

```json
{
  "type": "REPORT_UPDATED",
  "alertId": 12,
  "reportId": 105,
  "action": "CREATED",
  "status": "UNHANDLED",
  "unhandledReports": 4,
  "updatedAt": "2026-12-21T21:41:00+09:00"
}
```

- `action`: `CREATED` 또는 `STATUS_CHANGED`
- **비식별 원칙**: WebSocket 프레임에는 제보 원문, 좌표, 사진 URL을 싣지 않는다. 관리자 화면은 수신 시 `GET /api/admin/alerts/{alertId}/reports`로 권한 검증된 최신 목록을 다시 읽는다.

### `KPI_UPDATED` (관리자 `/ws/admin` 전용)

```json
{
  "type": "KPI_UPDATED",
  "alertId": 12,
  "activeSearchers": 7,
  "unhandledReports": 4,
  "updatedAt": "2026-12-21T21:41:05+09:00"
}
```

### `ALERT_RELEASED` (C4 확정 신호, 공개 `/ws/alerts/{alertId}` 및 관리자 `/ws/admin`)

```json
{
  "type": "ALERT_RELEASED",
  "alertId": 12,
  "releasedAt": "2026-12-21T21:45:00+09:00"
}
```

- `002`가 임시로 다루던 단말 해제 신호 모양을 위 3개 필드(`type`, `alertId`, `releasedAt`)로 확정한다.
- 단말은 수신 즉시 `search.handleAlertReleased(alertId)`를 호출해 위치 수집과 재전송을 멈추고 화면, 미전송 버퍼, 밀집도, 제보 목록을 비운다.

## 4. `AlertRealtimePublisher` Java 인터페이스 (`C4`, `C6`)

패키지: `com.ondongne.realtime.application`

```java
public interface AlertRealtimePublisher {
    void publishDensityUpdated(long alertId);

    void publishReportUpdated(long alertId, long reportId, String action, String status, long unhandledReports);

    void publishKpiUpdated(Long alertId, long activeSearchers, long unhandledReports);

    /**
     * 005 공식 경보 해제 확정 시 호출한다.
     * 해당 경보 공개 구독자에게 ALERT_RELEASED를 보내고 세션을 정리하며, 관리자 채널에도 동일 신호를 전파한다.
     */
    void publishAlertReleased(long alertId, OffsetDateTime releasedAt);
}
```

- **커밋 후 발행 보장**: DB 변경이 수반되는 호출(`DensityRefreshService`, `ReportService`, `SearchSessionService`, `SyntheticTrackService`, `005` 해제 서비스)은 `TransactionSynchronizationManager.isActualTransactionActive()`일 때 `afterCommit()`에서 발행하도록 감싸 롤백된 변경이 브로드캐스트되지 않게 한다.
- `publishDensityUpdated(alertId)`는 커밋 이후 최신 `density_cells`를 읽어 페이로드를 구성한다. `ACTIVE` 세션 재조정 또는 성숙 스윕에서 적격 셀 집합 변화가 없는 경우(`oldCells.equals(newCells)`) 호출 자체를 생략한다.

## 5. 재접속, 재동기화 및 폴링 폴백 (`useRealtime.js`)

- **재연결 백오프**: 연결 종료 시 `1s -> 2s -> 4s -> 8s -> 16s -> 최대 30s` (0~25% random jitter 적용). 단, `4401`/`4403`/`4404` 종료 코드에서는 자동 재연결하지 않고 권한/종료 처리를 수행한다.
- **재연결 시 즉시 동기화**:
  - 공개 채널: `onResync()` 콜백으로 `GET /api/alerts/{alertId}`(해제 여부 확인)와 `GET /api/alerts/{alertId}/density`를 재조회한다. `404`이면 즉시 `search.handleAlertReleased(alertId)` 실행.
  - 관리자 채널: `AUTH_OK` 수신 시 `onResync()`로 `GET /api/admin/metrics`와 `GET /api/admin/alerts/{alertId}/reports`를 재조회한다.
- **15초 REST 폴링 폴백**: WebSocket 미지원 환경이거나 연속 2회 이상 연결 실패 시 `15_000ms` 간격으로 `onResync()`를 호출한다. 백그라운드에서 연결이 복구되면 폴링 타이머를 해제한다.
- **언마운트 정리**: 컴포넌트 `onBeforeUnmount` 시 WebSocket과 모든 타이머(재접속, 폴링, PING)를 정리한다.

## 6. 배포 환경 nginx 프록시 설정 (반영 완료)

아래 `location /ws/` 블록은 `backend/deploy/nginx.conf` (`feature/004-density-report`, `backend!14`)에 직접 반영되었고, `WebSocketConfig`가 `ONDONGNE_DOMAIN` 환경변수를 자동으로 읽어 허용 출처에 추가한다. 따라서 `backend!14`를 병합한 뒤 `bash deploy/deploy.sh`를 실행하면 별도의 수동 nginx 수정 없이 WebSocket 프록시가 활성화된다.

```nginx
location /ws/ {
    proxy_pass http://backend:8080;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 75s;
    proxy_send_timeout 75s;
}
```
