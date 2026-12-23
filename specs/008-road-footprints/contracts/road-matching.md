# Contract: 길 맞추기, 다시 계산, 파기, 합성 경로 (서버 내부)

**Feature**: `008-road-footprints` | **Date**: 2026-12-23 | **Spec**: [spec.md](../spec.md)

## 1. `RoadMatcher` (`com.ondongne.search.domain`)

```java
public interface RoadMatcher {
    MatchResult match(List<List<MatchPoint>> segments, RoadStore roads);
}

public record MatchPoint(double lat, double lng, double accuracyM, OffsetDateTime recordedAt) {}

public record MatchResult(Set<String> pieceIds, List<MatchPoint> offRoad, List<List<MatchPoint>> loose) {}
```

- `pieceIds`: 확실히 지나간 조각. `LINK`는 없고 겹친 길은 대표 조각으로 바뀌어 있다.
- `offRoad`: 확실히 길 밖이거나 길 자료가 없는 자리의 위치
- `loose`: `pieceIds`에 들어가지 못한 나머지를 이어진 묶음으로 나눈 것. 본인 화면에서만 쓴다. `offRoad` 위치도 들어간다. 선이 끊겨 보이지 않게 앞뒤에 간 길 위의 위치를 하나씩 붙인다.
- 같은 입력이면 항상 같은 결과를 낸다. 시계와 난수를 쓰지 않는다.
- 바깥 목록이 다른 묶음은 60초 넘게 끊긴 것이므로 서로 잇지 않는다.
- 지금 `AcceptedSegmentPoint`에는 정확도 값이 없다. `TrackEvaluator`가 넘겨주도록 `accuracyM`을 더한다. 합성 위치는 `5m`로 둔다.
- 규칙과 값은 [research.md](../research.md) 3장이다. 설정 이름은 6장에 있다.

## 2. 공개용 입력 고르기 (`PublicTrackFilter`)

```java
public static PublicTrack select(List<List<AcceptedSegmentPoint>> segments, SearchSessionStatus status,
        OffsetDateTime now, Duration activeDelay, int tailCells, double endpointGuardM);

public record PublicTrack(List<List<AcceptedSegmentPoint>> segments, Set<String> publicCells) {}
```

차례는 바꾸지 않는다.

1. 시작 가림: 첫 위치와 정확도 `15m`(`max-accuracy-m`) 이하인 첫 위치, 두 곳 모두에서 직선 `50m`를 처음 벗어나기 전의 위치를 뺀다. 벗어났는지도 정확도 `15m` 이하인 위치로만 본다. 002는 정확도 `50m`까지 받으므로 첫 위치나 중간의 한 위치가 튀면 하나만 보고는 가림이 일찍 끝난다.
2. 끝 가림: 같은 규칙을 뒤에서부터 적용해, 두 끝점 모두에서 직선 `50m`보다 멀리 있던 마지막 순간 뒤의 위치를 뺀다. `ACTIVE`면 가장 최근 위치가 끝점이다.
   - 정확도 `15m` 이하인 위치가 하나도 없는 수색은 시작과 끝을 알 수 없으므로 길과 네모 칸 모두에 공개하지 않는다.
3. `ACTIVE`면 004의 `collectEligibleActiveCells`를 **가리기 전 전체 기록**으로 계산하고 그 칸 안의 위치만 남긴다. 5분 지연과 최근 3칸이 가림 때문에 느슨해지지 않는다.
4. 빠진 위치의 앞뒤는 잇지 않고 묶음을 나눈다. `ACTIVE`에서 남은 두 위치 사이의 직선이 아직 공개되지 않은 칸을 지나면 거기서도 나눈다.

`publicCells`는 남은 위치로 만든 칸이고 `density_cell_visits`에 저장한다. 맞춘 뒤에는 이 수색이 지나갔지만 아직 공개되지 않은 칸에 걸친 조각을 `pieceIds`에서 뺀다.

## 3. `DensityRefreshService`가 달라지는 것

- 부르는 쪽에서 쓰는 메서드 이름과 인자는 그대로다.
- `reconcileRealSession`, `reconcileSyntheticSession`이 네모 칸과 길을 한 트랜잭션에서 바꿔 넣는다.
- 순서: 입력 고르기 → 길 맞추기 → `acquireAlertLock` → `isActive` 재확인 → 바꿔 넣기 → 둘 중 하나라도 바뀌었으면 `publishDensityUpdated` 한 번
- 입력이 지난번과 같으면 맞추기를 건너뛴다. 비교용으로 수색별 해시만 메모리에 두고 좌표는 두지 않는다.
- 서버에 길 자료가 하나도 없으면(`RoadStore.version()`이 비어 있음) `road_footprint_visits`에는 아무것도 쓰지 않고 네모 칸만 반영한다. `RoadFootprintVisit.roadVersion`에 넣을 값이 없기 때문이다.
- 맞추기에서 예외가 나면 길은 이전 결과를 두고 네모 칸만 반영한다. 위치 저장과 수색 종료는 실패시키지 않는다(FR-014). 로그에는 `alertId`, `sessionId`, 예외 종류만 남긴다.

## 4. 파기와 다시 계산

- `SearchDensityPurgeService.purgeByAlertId`가 `road_footprint_visits`도 지운다. `DensityPurgeResult`에 `deletedRoadVisits`를 더하고, `DensityPurgeStepExecutor`의 건수와 내역(`roadVisits=숫자`)에도 더한다. 두 번 불러도 0건으로 끝난다.
- `RoadRebuildRunner`: 서버가 뜬 뒤 진행 중 경보마다 `road_version`이 다르거나 길 결과가 없는 수색을 다시 계산한다. 수색마다 따로 커밋하고 `isActive`를 다시 확인한다. 한 번에 묶으면 경보 잠금을 오래 쥐어 그동안 위치 전송이 기다린다. 하는 동안에도 조회와 참여는 된다.

## 5. 합성 참여자 경로 (`SyntheticTrackService`)

- 요청과 응답은 [004 density.md](../../004-density-report/contracts/density.md) 그대로다. `centerLat`, `centerLng`, `radiusM`, `pointsPerParticipant`, `seed`의 뜻도 같다. `pointsPerParticipant`의 기본값만 `20`에서 `60`으로 늘린다. 시작과 끝 약 50m를 가리므로 20개(약 190m)로는 90m쯤만 보인다. 관제 화면의 처음 값도 `60`으로 맞춘다.
- 중심을 보내지 않으면 경보의 마지막 목격 지점을 쓴다. 지금은 항상 역삼동 기본 좌표를 쓴다.
- 반경 안의 갈림길에서 출발해 `LINK`를 포함한 이어진 길을 따라 걷고, 막다른 길이 아니면 바로 되돌아가지 않는다. 약 `10m`마다 위치를 하나씩 남기고, 마지막 위치의 시각은 넣은 시각을 넘지 않는다.
- 세 명 중 두 명꼴로 같은 큰 줄기를 지나게 하고, 나머지 가운데 세 명은 다른 줄기를 함께 지나게 한다. 그 밖의 사람과 줄기 앞뒤는 저마다 걷는다. 시작과 끝은 줄기에서 80m 넘게 떨어진 갈림길로 잡아 가려지는 50m가 줄기에 걸리지 않게 한다.
- 참여자가 10명 이상이고 위치가 60개 이상이면 1, 2, 3단계가 모두 공개 지도에 나와야 한다. 길이 짧거나 끊긴 곳에서는 드물게 한 단계가 빠질 수 있다. 표본 안 네 곳에서 `seed` 100개씩 400번 만들었을 때 397번 세 단계가 모두 나왔다. 시연할 때는 결과를 보고 `seed`를 바꾸면 된다.
- 같은 `seed`와 같은 길 자료면 같은 경로가 나온다.
- 길 자료가 없으면 004의 직선 방식으로 만든다.

## 6. 설정 (`application.yml`)

| 이름 | 기본값 |
| --- | --- |
| `ondongne.roads.dir` | `${ONDONGNE_ROADS_DIR:}` |
| `ondongne.roads.dot-radius-m` | `500` |
| `ondongne.footprint.endpoint-guard-m` | `50` |
| `ondongne.footprint.max-accuracy-m` | `15` |
| `ondongne.footprint.min-step-m` | `8` |
| `ondongne.footprint.confidence` | `0.99` |
| `ondongne.footprint.min-branch-m` | `40` |
| `ondongne.footprint.rebuild-on-start` | `true`. 자동 시험에서만 `false` |

실제 걷기 시험 뒤 바꿀 값만 설정으로 둔다. 나머지는 코드 상수로 둔다.
