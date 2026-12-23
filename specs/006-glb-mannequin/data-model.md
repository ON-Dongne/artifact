# Data Model: 006 경보 상세 GLB 마네킹

서버 데이터는 바뀌지 않는다. 입력은 001 [contracts/alerts.md](../001-alert-appearance/contracts/alerts.md)의 `appearance`이고, 화면에서만 아래 값을 만든다.

## FigureSpec (`utils/appearance3d.js`의 `figureSpec(appearance)`)

기존 필드는 그대로 두고 `mode`, `morph`, `shoesKind`를 더한다.

| 필드 | 값 | 출처·규칙 |
| --- | --- | --- |
| `mode` | `'mannequin'` \| `'shapes'` | 아래 지원 판정. WebGL·로드 실패에 따른 SVG·도형 전환은 Figure3D 상태이며 여기에 넣지 않는다 |
| `morph` | `{ THIN: 0\|1, HEAVY: 0\|1 }` | `bodyType.level`: THIN → 1/0, HEAVY → 0/1, AVERAGE·없음 → 0/0 |
| `width` | 0.85 / 1 / 1.2 | 기존. **도형 인형에만** 쓴다 |
| `height` | 0.6 ~ 1.15 | 기존. 마네킹과 도형 모두 그룹 배율 |
| `body` | 마네킹 색 `#d8d4cc` 또는 미상 `#9CA3AF` | 기존. 옷 정보가 전부 없으면 전신 회색이고, 이때 3D는 "모형 보기"를 눌러야 보인다(001 FR-016a) |
| `top.color`·`bottom.color`·`shoes` | 색 키 → 색, 없으면 `#9CA3AF` | 기존 |
| `top.shortSleeve`·`top.outer`·`bottom.shorts`·`bottom.skirt`·`hat` | 불리언 / 색 | 기존 단어 판정 |
| `shoesKind` | `'sneakers'` \| `'other'` \| `null` | 신발 원문에 운동화 외 단어가 있으면 `other`, "운동화"·"스니커즈"면 `sneakers`, 없으면 `null` |

**지원 판정**: `mode = 'mannequin'` ⇔ `!top.shortSleeve && !top.outer && !bottom.shorts && !bottom.skirt && !hat && shoesKind !== 'other'`.

## 마네킹 부위 → FigureSpec

| GLB 메시 | 색 | morph |
| --- | --- | --- |
| Body | `body` | `morph` |
| Top_LongSleeve | `top.color` | `morph` |
| Bottom_Pants | `bottom.color` | `morph` |
| Shoes | `shoes` | 없음(고정) |

## Figure3D 표시 상태

```text
       mount
         │
   WebGL 생성 실패 ──────────────► svg (최종)
         │
   spec.mode == shapes ──────────► shapes
         │ mannequin
   loading (무대 비움, 스피너. 낭독기용 안내 "모형을 불러오는 중이에요")
     │ 성공(순번 일치·마운트 중)       │ 실패
     ▼                                 ▼
   mannequin                         shapes
```

- spec이 바뀌면(같은 인스턴스) 순번을 올리고 위 판정을 다시 한다. 앞선 순번의 로드 결과는 버린다.
- 언마운트되면 순번을 무효로 하고 자원을 돌려준다.

## 연령·걷기·의상 파츠 확장 (US4~US6)

### AgeGroup (`appearance3d.js`의 `AGE_GROUPS`)

| 키 | 나이 | 기준 키(cm) | 폴더 |
| --- | --- | --- | --- |
| INFANT | 0~6 | 102 | mobile/infant |
| CHILD | 7~12 | 134 | mobile/child |
| TEEN | 13~18 | 160 | mobile/teen |
| ADULT | 19~64 | 170 | mobile/adult |
| SENIOR | 65~120 | 158 | mobile/senior |

- `ageGroupOf(age)`: 정수 0~120만 구간, 그 밖은 `null`. `0`은 INFANT.

### Outfit (`outfitOf(appearance)`)

파일 키는 모형 브랜치 `mobile.mjs`의 `slots`와 같다. 규칙과 순서는 spec FR-026·FR-027, 구현 방식은 research 21.

| 필드 | 값 | 규칙 |
| --- | --- | --- |
| `top` | `long` `tee` `sleeveless` `shirt` `sweater` `hoodie` `ziphood` `jacket` `jumper` `puffer` `longpuffer` `coat` `cardigan` `vest` `uniform` `dress` | 종류 없음·"파츠 없음"이면 `long` |
| `topGray` | boolean | 상의 칸에 파츠 없는 단어만 있으면 true → 미상 회색 |
| `bottom` | `pants` `jeans` `slacks` `training` `leggings` `shorts` `skirt` `legs` | `top==='dress'`면 `legs`. 그 밖 기본 `pants` |
| `bottomGray` | boolean | 하의 칸이 교복뿐이거나, 하의 칸 원피스가 상의 겉옷에 밀렸으면 true |
| `shoes` | `sneakers` `dress_shoes` `slides` `sandals` `boots` `crocs` | 기본 `sneakers` |
| `shoesGray` | boolean | 고무신처럼 파츠 없는 단어만 있으면 true |
| `dressColorFrom` | `top` `bottom` `null` | 원피스 색을 가져올 칸 |
| `hat` | `beanie` `bucket` `cap` `null` | 특징. 비니 > 벙거지 > 야구모자 |
| `bag` | `crossbody` `handbag` `backpack` `null` | 특징. 크로스백 > 손가방 > 백팩. 보행기와 손가방이 함께면 `null` |
| `eyes` | `sunglasses` `glasses` `null` | 특징. 선글라스 > 안경 |
| `mask` | `mask` `null` | 특징 |
| `aid` | `walker` `cane` `null` | 특징. 보행기 > 지팡이 |

- 우선순위: 상의 longpuffer > puffer > coat > jacket > jumper > cardigan > vest > dress > uniform > ziphood > hoodie > sweater > shirt > sleeveless > tee > long, 하의 skirt > shorts > leggings > training > jeans > slacks > pants, 신발 boots > dress_shoes > crocs > sandals > slides > sneakers.
- 요청 파일: `base` + `top` + `bottom` + `shoes` + 있는 `hat`·`bag`·`eyes`·`mask`·`aid` = 4~9건(spec SC-011의 "몸 1건 + 파츠 3~8건").

### FigureSpec 추가 필드 (`figureSpec(appearance, age)`)

| 필드 | 값 | 규칙 |
| --- | --- | --- |
| `ageGroup` | AgeGroup 키 | `ageGroupOf(age) ?? 'ADULT'` |
| `ageUnknown` | boolean | `ageGroupOf(age) === null` |
| `modelScale` | number | `heightCm`이 있으면 `clamp(heightCm, 40, 210) / AGE_GROUPS[ageGroup].baseCm`, 없으면 1 |
| `level` | `THIN` `AVERAGE` `HEAVY` | 체형 단계, 미상은 `AVERAGE` (`assemble`의 `setShape` 인자) |
| `outfit` | Outfit | 위 표 |
| `top.color` 등 | 색 | `topGray`면 미상 회색. Hat·Bag 슬롯은 늘 미상 회색 |

- 기존 필드(`mode`, `morph`, `width`, `height`, `shoesKind`, 도형용 `top.shortSleeve`·`outer`, `bottom.shorts`·`skirt`, `hat`)는 도형 인형 대체용으로 남긴다. `mode`는 늘 `mannequin`이다(도형은 로드 실패 때만).

### 재질 슬롯

칠할 주 재질은 파츠 키마다 하나다(research 20). 표에 없는 재질은 모형 색 그대로 둔다. `Body`는 늘 `spec.body`(중립 마네킹 색).

| 슬롯 | 파츠 키 → 주 재질 | 색 |
| --- | --- | --- |
| 상의 | 상의 16종 모두 → `Top_LongSleeve` | `spec.top.color`(원피스는 `dressColorFrom` 칸의 색) |
| 하의 | `pants` `shorts` `skirt` `training` `leggings` → `Bottom_Pants`, `jeans` → `Denim`, `slacks` → `Suit`, `legs` → 없음(피부만) | `spec.bottom.color` |
| 신발 | `sneakers` `slides` → `Shoes`, `dress_shoes` `boots` `sandals` → `Leather`, `crocs` → `Top_LongSleeve` | `spec.shoes` |
| 모자 | `cap` `bucket` → `Hat`, `beanie` → `Trim` | 미상 회색 |
| 가방 | `backpack` → `Bag`, `crossbody` `handbag` → `Leather` | 미상 회색 |
| 눈 | `glasses` `sunglasses` → `Rubber` | 미상 회색 |
| 마스크 | `mask` → `Cotton` | 미상 회색 |
| 보조기구 | `cane` → `Leather`, `walker` → `Metal` | 미상 회색 |

- 같은 재질 이름이라도 다른 파츠에서 온 메시는 칠하지 않는다(예: 가디건의 `Leather` 단추, 교복의 `Cotton` 셔츠). 메시가 어느 파츠에서 왔는지로 판정한다.

### Figure3D 상태

| 상태 | 뜻 |
| --- | --- |
| `status` | `loading` / `mannequin` / `shapes` / `svg` |
| `walking` | 마네킹이고 `WalkCentered` 클립이 있으면 true |
| `visible` | 탭이 보이고 무대가 화면 안에 있으면 true |

- 렌더 루프는 `walking && visible`일 때만 돌고 초당 30프레임으로 묶는다. 그 밖에는 변경 시 1회 렌더.
