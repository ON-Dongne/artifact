# 공공 API 3종 실호출 검증 및 도메인 연계 설계 (헌법 V)

- 검증 시각: `2026-12-21T21:30:35+09:00` (KST)
- 원칙: 키 값, 실명, 주소 원문, 문자 원문, 사진 본문은 기록하지 않는다. HTTP 상태, 결과 코드, 건수, 필드 키 이름, 값 유무 통계만 남긴다.
- 담당 연계: `003`(A: 수집, 지오코딩, 관제), `002`(B: 수색 세션 및 공식 해제 파기 경계), `004`(B: 밀집도, 실시간, 제보, 112/182), `005`(A: 공식 해제 판정과 다중 도메인 파기)

## 1. 실호출 결과 요약 (비식별)

| 출처 | 방식 / 경로 | HTTP / 결과 코드 | 수신 건수 | 판정 (헌법 V) |
| --- | --- | --- | --- | --- |
| 경찰청 안전Dream 실종경보 | `POST https://www.safe182.go.kr/api/lcm/amberList.do` | `HTTP 200` / `result=00`, `msg=OK` | `totalCount=113` (표본 `10`건 확인) | **연결 및 실데이터 구조 확인**. `003`은 이 API 대신 `findChildList.do`를 쓴다(2-1) |
| 행안부 긴급재난문자 | `GET https://www.safetydata.go.kr/V2/api/DSSP-IF-00247` (`crtDt=20261218`) | `HTTP 200` / `resultCode=00`, `NORMAL SERVICE` | `totalCount=94` (`실종/배회/찾습니다/발견` `0`건, `해제` `4`건) | **연결 확인(정상 0건)**, 실종경보문자 1건 수신 및 변환은 **미검증** |
| 카카오 주소 -> 좌표 (F08) | `GET https://dapi.kakao.com/v2/local/search/address.json` | `HTTP 200` | `total_count=3` (`address_type=REGION`) | **연결 및 행정구역 대표 좌표 변환 확인** |

## 2. 구현 시 반드시 반영해야 할 실측 함정

### 2-1. 경찰청 안전Dream (`amberList.do`)
- **실제 사용 API(2026-12-22 `003` 확정)**: `POST /api/lcm/findChildList.do`를 10분마다 부른다. 조건 없이 부르면 장기 실종자까지 320건이 오므로 `detailDate1`(오늘-8일)과 `detailDate2`(오늘)로 범위를 좁히고, 발생 7일 이내만 등록한다. 자세한 필드는 [003 public-sources](../specs/003-public-alert-sync/contracts/public-sources.md) 2절을 따른다. 아래는 12/21 `amberList.do` 호출 기록이다.
- **비표준 응답 헤더**: `Content-Type: application/x-json;charset=UTF-8`로 내려온다. Spring `RestClient` 기본 JSON 컨버터가 거부할 수 있으므로 `byte[]`/`String`으로 수신한 뒤 `JsonMapper`로 직접 파싱한다.
- **`occrde` 파라미터 무효**: `occrde` 생략, 당일, 7일 전 호출 모두 동일한 `totalCount=113`, `body_len=199686`을 반환했다. 날짜 필터로 오해하지 말고 응답 내 `occrde` 및 `msspsnIdntfccd`로 증분/중복을 판별한다.
- **비문서화 고유 식별자와 Base64 사진**: 표본 `10/10` 모두 `msspsnIdntfccd`(숫자 ID)와 `tknphotoFile`(Base64 문자열, 건당 약 16KB)이 포함돼 있다.
  - `10`건 본문이 약 `199KB`이므로 `rowSize=100` 전체 호출 시 약 `2MB` 수준이다. 응답 본문 전체를 로그에 남기지 않고, 사진은 디코딩해 저장소 경로에만 둔 뒤 해제 시 파기한다.
- **착의 정보 결측**: `alldressingDscd`는 표본 `2/10`만 값이 있었다(`80%` `null`). 착의 결측을 오류로 취급하지 않고 미상으로 처리한다.
- **출처 표기 의무**: 안전Dream 기반 경보 화면에는 `[자료 출처: 경찰청]` 표기를 유지한다.
- **확인된 19개 필드 키**: `age`, `ageNow`, `alldressingDscd`, `bdwgh`, `faceshpeDscd`, `frmDscd`, `haircolrDscd`, `hairshpeDscd`, `height`, `msspsnIdntfccd`, `nltyDscd`, `nm`, `occrAdres`, `occrde`, `rnum`, `sexdstnDscd`, `tknphotoFile`, `tknphotolength`, `writngTrgetDscd`

### 2-2. 행안부 긴급재난문자 (`DSSP-IF-00247`)
- 최근 3일(`2026-12-18`~`2026-12-21`) `94`건은 모두 `EMRG_STEP_NM=안전안내`였으며 `DST_SE_NM`은 한파(`20`), 대설(`38`), 기타(`15`), 화재(`10`), 산불(`4`), 수도(`3`), 강풍(`2`), 환경오염사고(`1`), 산사태(`1`)였다.
- 실종 관련 키워드가 `0`건이므로, 2026년 2월 실종경보문자 채널 분리 이후에도 이 엔드포인트에 실종경보문자가 적재되는지는 더 긴 조회 기간 또는 실발령 시점에 추가 검증한다. 12/22 `003` 확인에서는 최근 30일 `8,398`건 중 "실종" 문자가 `68`건 있었고, 12월 11일 이후로는 `0`건이었다. 끝내 수신되지 않으면 헌법 V에 따라 미검증 사유를 기록하고 안전Dream 및 모의 경보를 구분해 표시한다.
- `해제` 키워드 `4`건은 일반 재난(화재/기상 등) 해제가 포함될 수 있으므로 단순 문자열 매칭만으로 실종경보를 해제하지 않는다.
- 현재 IP 전체 허용으로 응답이 성공(`00`)했으나, 배포 서버 고정 IP가 확정되면 허용 IP를 좁힌다.
- **확인된 11개 필드 키**: `CRT_DT`, `DST_SE_ID`, `DST_SE_NM`, `EMRG_STEP_ID`, `EMRG_STEP_NM`, `MDFCN_YMD`, `MSG_CN`, `RCPTN_RGN_ID`, `RCPTN_RGN_NM`, `REG_YMD`, `SN`

### 2-3. 카카오 Local 지오코딩
- 행정구역 문자열(`서울특별시 강남구 역삼동`)은 `address_type=REGION`(대표 좌표)으로 반환된다.
- 상세 목격 지점이 없는 공공 경보는 대표 좌표 주변의 좁은 반경으로 밀집도를 자르거나 제보 위치를 대표 좌표로 덮어쓰면 안 된다.

## 3. 도메인 간 공공데이터 설계 경계 (`001`~`005`)

| 경계 | 규칙 | 반영 위치 |
| --- | --- | --- |
| **환경변수 표준화** | `SAFETYDATA_SERVICE_KEY`, `SAFE182_ESNTL_ID`, `SAFE182_AUTH_KEY`, `OPENAI_BASE_URL` | `backend/.env.example` (키 값은 `.env`에만 저장) |
| **조회/쓰기 차단 vs 영구 파기 분리 (헌법 V)** | 새 수색 시작은 `isJoinable`, 제보·공개 밀집도·공개 실시간은 `isCitizenVisible`, 수색 복구/위치 전송/종료는 `isActive`로 막고([003 alerts-delta](../specs/003-public-alert-sync/contracts/alerts-delta.md) 3절), **영구 자가 파기(`SearchPurgeService.purgeByAlertId`)는 `AlertQueryService.isReleased(alertId)`가 `true`(공식 해제 확정)일 때만** 실행한다. 조회 실패(`SYNC_FAILED`), 목록 미검출, 표시 기한 만료만으로 시민 기록을 영구 삭제하지 않는다. | `AlertQueryService`, `SearchSessionService`, `002/contracts/searches.md` |
| **TEST vs 공공 경보 판별** | `004`가 `alerts` 테이블을 직접 읽지 않고 `AlertQueryService.findActiveSource(alertId)`로 출처를 확인한다. 합성 참여자 경로는 `TEST`에만 허용하고, `112` 발신 차단은 `TEST`에만 적용한다. | `AlertQueryService`, `004/spec.md` |
| **불확실 대표 좌표 대응** | 행정구역 대표 좌표 폴백 경보에서도 발길 밀집도는 시민의 실제 유효 구간 전체를 집계하고, 목격 제보는 제보 시점 시민의 1회 위치(또는 수동 지정 핀)를 기록한다. | `004/spec.md` |
