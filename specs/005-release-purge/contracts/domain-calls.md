# 다른 기능과 주고받는 것 (005)

005는 아래 기능을 부르기만 하고 내부를 고치지 않는다. 다만 001은 A 소유라 작은 수정이 있다. 이름이나 모양이 바뀌면 이 문서와 단계 실행기만 고친다.

## 1. 부르는 것

| 단계 | 부르는 곳 | 출처 | 결과에서 쓰는 값 | 상태 |
| --- | --- | --- | --- | --- |
| `ALERT` | `AlertPurgeService.purge(alertId)` (005 새 코드) | 005 | 지운 사진 파일 수, `missing_persons` 행 수, `appearances` 행 수 | 005에서 만든다 |
| `SEARCH` | `SearchPurgeService.purgeByAlertId(alertId)` | 002 `contracts/searches.md` C4 | `deletedTrackPoints`, `purgedSessions`(`closedActiveSessions`는 내역에만) | master에 있다 |
| `DENSITY` | `SearchDensityPurgeService.purgeByAlertId(alertId)` | 004 `contracts/density.md` 3장 | `deletedVisits`, `deletedCells`, `deletedSyntheticPoints`, `deletedSyntheticSessions`, `deletedRoadVisits`(008, 내역 이름은 `roadVisits`) | master에 있다(backend!14) |
| `REPORT` | `ReportPurgeService.purgeByAlertId(alertId)` | 004 `contracts/reports.md` 4장 | `deletedReports`, `deletedPhotoFiles` | master에 있다(backend!14) |
| 통지 | `AlertRealtimePublisher.publishAlertReleased(alertId, releasedAt)` | 004 `contracts/realtime.md` 4장 | 없음 | master에 있다(backend!14) |

- 네 파기 메서드는 모두 멱등이다(같은 경보를 다시 불러도 오류 없이 0건). 005는 이를 전제로 재시도와 확인 파기를 한다.
- 002, 004 파기 메서드는 `REQUIRES_NEW`로 스스로 커밋한다. 005는 단계 결과 저장을 따로 커밋한다.
- 002, 004 파기 메서드는 `AlertQueryService.isReleased(alertId)`가 `true`일 때 자가 정리 경로에서도 불린다. 005가 해제를 먼저 커밋하므로 이 조건을 만족한다.
- `deletedCount`는 결과의 건수를 모두 더한 값이고, `detail`에는 `이름=숫자` 꼴로 내역을 남긴다.

### 단계 실행기 모양 (005 내부)

```java
public interface PurgeStepExecutor {
    PurgeDomain domain();
    StepResult purge(long alertId);   // 실패하면 예외를 던진다
}

public record StepResult(int deletedCount, String detail) {}
```

## 2. 005가 기대는 기존 차단

해제 확정 커밋 뒤 아래 경로는 이미 막혀 있다. 005는 고치지 않고 T-1, T-2, T-6에서 묶어 확인한다.

| 경로 | 차단 | 출처 |
| --- | --- | --- |
| 시민 목록, 상세, 사진 | 해제 경보 제외, 상세와 사진 404 | 001 `AlertQueryService.isActive` |
| 수색 시작 | `404 ALERT_NOT_FOUND` | 002 `SearchSessionService`(002 contracts/searches.md) |
| 위치 전송, 수색 종료 | `409 ALERT_RELEASED`, 자가 파기 | 002 `SearchSessionService` |
| 공개 밀집도, 합성 경로 | `404 ALERT_NOT_FOUND`, 자가 파기 | 004 `density.md` 1장, 3장 |
| 제보 등록과 관리자 제보 피드 | `409 ALERT_RELEASED` 또는 빈 목록, 자가 파기 | 004 `reports.md` 1장, 2장 |
| 공개 실시간 연결 | 연결 즉시 `ALERT_RELEASED` 후 닫음 | 004 `realtime.md` 1장 |
| 공공 수집 upsert | 같은 키의 `RELEASED` 행이 있으면 아무것도 하지 않음 | 003 research 3-3 |
| 목격 장소로 좌표 다시 찾기 | `AlertRepository.refineRegionToExact`가 `ACTIVE`이고 `REGION`인 경보만 바꿈. 파기 뒤 `NONE`이라 되살아나지 않음 | 003 T061 `PlaceGeocodeRefiner` |

## 3. 001에 더하는 것 (A 소유)

- `LocalPhotoStorage.delete(String relativePath)`: 업로드 폴더 안의 파일을 지운다. 파일이 없으면 `false`를 돌려주고 성공으로 본다. 업로드 폴더 밖 경로는 거부한다. 삭제가 실패하면 예외를 던진다.
- `AppearanceExtractionService`: 결과 저장 트랜잭션에서 `alerts` 행을 `FOR UPDATE`로 다시 읽어 `RELEASED`면 저장하지 않는다(research 5). 이때 `fillPerson`과 003 T061의 `LastSeenPlaceFilledEvent` 발행도 건너뛴다.
- `AlertRepository`: 해제 대상과 같은 `incident_id`의 `ACTIVE` 경보를 `FOR UPDATE`로 읽는 조회를 더한다.

## 4. 003 관제 화면에 끼우는 것

- 003의 해제 버튼 자리(`ReleaseButtonSlot`, "준비 중")를 005 `ReleaseButton`으로 바꾼다.
- 확인 단계의 대상 요약(가린 이름, 지역, 발령 시각)과 묶인 경보 수는 003 `GET /api/admin/alerts`의 `incidentId`로 화면에서 센다.
- 해제 이력 패널(`ReleaseHistoryPanel`)을 관제 화면에 더한다. 화면 파일은 003 관제 화면이 병합된 뒤 그 위에서 고친다.
