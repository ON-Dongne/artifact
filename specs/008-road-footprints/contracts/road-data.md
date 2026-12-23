# Contract: 길 자료 파일과 변환 도구

**Feature**: `008-road-footprints` | **Date**: 2026-12-23 | **Spec**: [spec.md](../spec.md)

## 1. 놓는 곳

| 자료 | 위치 | 커밋 |
| --- | --- | --- |
| 변환 도구 | `../backend/tools/roads/build_roads.py` | 한다 |
| 역삼동 표본(시험, 시연) | `../backend/src/main/resources/roads/sample/` | 한다. 출처와 이용 조건을 적은 `NOTICE.md`를 함께 둔다 |
| 넓은 지역 자료 | 서버 디렉터리. `ONDONGNE_ROADS_DIR`로 지정하고 컨테이너에는 읽기 전용으로 붙인다 | 하지 않는다 |
| 원본 추출본(`.osm.pbf`) | 개발 PC | 하지 않는다 |

`ONDONGNE_ROADS_DIR`가 비어 있으면 표본을 쓴다. 둘 다 못 읽으면 서버는 경고만 남기고 시작하며, 모든 경보가 네모 칸으로 보인다(FR-014).

## 2. 파일 모양

```text
{디렉터리}/
├── manifest.json
└── 14/{x}/{y}.json.gz      # 웹 지도 14단계 칸. 서울에서 한 변이 약 1.9km
```

`manifest.json`

```json
{
  "roadVersion": "20261223-1",
  "source": "OpenStreetMap",
  "license": "ODbL-1.0",
  "attribution": "© OpenStreetMap contributors",
  "extractedAt": "2026-12-23",
  "zoom": 14,
  "bbox": [127.0305, 37.4959, 127.0423, 37.5053],
  "tileCount": 1
}
```

칸 파일

```json
{
  "pieces": [
    { "i": "123456-0", "k": "A", "a": "n111", "b": "123456:1", "s": 123456, "p": [[37.50012, 127.03641], [37.50025, 127.03650]] },
    { "i": "777-3", "k": "L", "a": "n9", "b": "n12", "s": 777, "r": "123456-0", "p": [[37.50010, 127.03630], [37.50020, 127.03641]] }
  ]
}
```

- `k`: `A`는 `ALLEY`, `O`는 `OTHER`, `L`은 `LINK`
- 조각은 가운데 점이 있는 칸에 한 번만 들어간다. 양 끝 이름이 칸을 넘어도 같아서 옆 칸의 길과 이어진다.
- `bbox`는 길이 빠짐없이 들어 있는 범위(서, 남, 동, 북)다. 이 밖이거나 칸 파일이 없으면 "이 지역은 자료 없음"이다. 표본처럼 칸의 일부만 담은 자료에서 빈 곳을 길 없는 곳으로 잘못 보지 않게 한다. 바다나 산처럼 길이 없는 칸은 빈 `pieces`로 둔다. `bbox` 밖의 조각은 넣지 않는다.
- 위 예시의 `bbox`가 표본의 범위다. 역삼동 기본 목격 지점(`37.5006, 127.0364`) 둘레 500m가 모두 들어간다. 다른 곳의 경보까지 점선으로 보려면 넓은 지역 자료가 있어야 한다.
- 어떤 길을 넣고 빼는지는 [research.md](../research.md) 2장을 따른다.

## 3. 변환 도구

```text
python tools/roads/build_roads.py <입력> <출력 디렉터리> --bbox <서,남,동,북> --version 20261223-1
```

- 입력은 `.osm.pbf`나 Overpass 결과 `.json`이다. 표본은 2026-12-23에 받아 둔 역삼동 JSON으로 만들어 큰 파일을 받지 않아도 된다. 이 JSON은 저장소에 없고 B의 개발 PC(`finalproject/reports/골목길_시험/roads_raw.json`)에 있다. 다른 사람도 다시 만들 수 있게 받은 날과 조건 `way(around:750,37.5006,127.0364)["highway"];out body geom;`을 `NOTICE.md`에 적는다. 두 입력 모두 OSM 자료라 이용 조건이 같다.
- 출력 디렉터리가 비어 있지 않으면 멈춘다. 새 디렉터리에 만든 뒤 바꿔 끼운다.
- 끝나면 조각 수, 종류별 길이, 칸 수, 전체 크기를 출력한다.
- 넣고 빼는 규칙은 `python tools/roads/test_build_roads.py`로 시험한다. 역삼동 원본에는 자동차 전용 도로와 출입 제한 길이 하나도 없어 표본만으로는 확인할 수 없다.
- `osmium`(PyPI, BSD-2-Clause)을 쓴다. 개발 PC에서만 쓰고 서버에는 설치하지 않는다.
- 원본 약 281MB를 내려받는 일은 구현할 때 사용자에게 알리고 진행한다.

## 4. 서버에서 읽기 (`RoadStore`)

```java
public interface RoadStore {
    Optional<String> version();                                  // 자료가 없으면 비어 있음
    boolean covers(double lat, double lng);                      // bbox 안이고 칸 파일이 있는지
    List<RoadPiece> findNear(double lat, double lng, double radiusM);   // LINK 포함
    Map<String, RoadPiece> findByIds(Collection<String> ids, Collection<Point> around);  // 저장한 id로 조각의 모양 찾기
}
```

- `findByIds`의 `around`는 찾는 조각에서 `100m` 안에 있는 자리들이다. 파일이 지역별로 나뉘어 있어 어디를 읽을지 정하는 데 쓴다. 길 자료가 바뀌어 없어진 id는 결과에서 빠진다.
- 필요한 칸만 읽고 최근에 쓴 칸을 메모리에 둔다. 기본 `64`칸이다.
- 깨진 칸 파일은 그 칸만 "자료 없음"으로 보고 경고를 남긴다.
- 로그에는 칸 번호를 남기지 않는다. 경보와 함께 보면 목격 지점을 짐작할 수 있다.
