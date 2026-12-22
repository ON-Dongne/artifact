# 외부 호출 계약 (003)

키는 서버 `.env`에만 둔다. 로그와 `sync_calls`에 키, 원본 응답, 실명, 좌표, 원문을 남기지 않는다(FR-009).

> **확인 필요**: 아래 "응답 → 저장" 표의 출처 필드명은 첫 실제 응답으로 확정한다([research 1-1](../research.md#1-1-공공-api-응답-필드)). 확정 전 값은 `?`로 둔다. 확정할 때 값은 가려서 예시를 적는다.
>
> **T003 확인 기록 (2026-12-22)**: 개발 서버 `.env`의 키로 세 출처를 실제 호출해 필드를 확정했다. 아래 예시 값은 형태만 남기고 가렸다(숫자→9, 한글→가). 확인 중 명세와 맞지 않는 점이 나와 5절에 적었고, 같은 날 clarify로 정했다.

## 1. 행정안전부 긴급재난문자

| 항목 | 값 |
| --- | --- |
| 키 | `SAFETYDATA_SERVICE_KEY` |
| 주기 | 2분(`ondongne.sync.disaster-sms.interval`) |
| 요청 | `GET https://www.safetydata.go.kr/V2/api/DSSP-IF-00247?serviceKey={키}&pageNo=1&numOfRows=1000&returnType=json&crtDt={YYYYMMDD}` |
| 요청 범위 | 날짜(`crtDt`) 단위로만 거를 수 있다. 오늘 날짜로 받아 `CRT_DT`가 직전 성공 조회 시각 이후인 것만 쓴다(첫 호출은 최근 1시간). 자정 직후에는 어제 날짜도 함께 받는다 |
| 페이지 | `numOfRows=1000`이면 하루치가 한 페이지에 들어왔다(최근 30일 하루 최대 수백 건). `totalCount`가 넘으면 `pageNo`를 올린다 |
| 하루 호출 한도 | 숫자는 공개 문서에 없고 활용 신청 화면에서만 보인다. 2분 주기면 하루 720회. 초과하면 게이트웨이가 JSON 대신 XML 오류(`returnReasonCode` `22`, 서비스 요청제한횟수 초과)를 준다(재난안전데이터공유플랫폼 오픈API 에러코드 표). 이 응답은 `RATE_LIMITED`로 기록한다(4절). 숫자는 확인하지 않고 이 기록으로 한도 초과를 알아챈다(2026-12-22 결정) |
| 제한 | 연결 3초, 응답 10초, 같은 주기 재시도 없음 |

| 응답 → 저장 | 출처 필드 | 저장 위치 |
| --- | --- | --- |
| 일련번호 | `SN`(정수) | `alerts.msg_sn`(문자열로) |
| 본문 | `MSG_CN` | `alerts.raw_message`(1000자까지) |
| 발송 지역 | `RCPTN_RGN_NM`(예 `가가가가가가가`, 끝에 공백이 붙어 온다) | `alerts.region_name`(앞뒤 공백 제거) |
| 발송 시각 | `CRT_DT`(`9999/99/99 99:99:99`, KST) | `alerts.issued_at`. `expires_at` = 발송 시각+7일(research 3-4) |
| 재난 종류 | `DST_SE_NM`(예 `한파`, `기타`) | 실종 문자는 모두 `기타`라 가려내기에 쓸 수 없다. 저장하지 않음 |
| 결과 코드 | `header.resultCode`(`00` 정상), `header.resultMsg`, `header.errorMsg` | `sync_calls.source_code` |
| (쓰지 않음) | `EMRG_STEP_NM`, `EMRG_STEP_ID`, `DST_SE_ID`, `RCPTN_RGN_ID`, `REG_YMD`, `MDFCN_YMD` | 저장하지 않음 |

## 2. 경찰청 안전Dream 실종경보

| 항목 | 값 |
| --- | --- |
| 키 | `SAFE182_ESNTL_ID`, `SAFE182_AUTH_KEY` |
| 주기 | 10분(`ondongne.sync.safe182.interval`). 하루 144회, 회당 1페이지 |
| 요청 | `POST https://www.safe182.go.kr/api/lcm/findChildList.do`, 폼 본문 `esntlId={아이디}&authKey={키}&rowSize=100&page={n}&detailDate1={오늘-8일 YYYY-MM-DD}&detailDate2={오늘 YYYY-MM-DD}`. 가이드: [safe182 Open API](https://www.safe182.go.kr/home/api/guide5.do) |
| 요청 범위 | 발생일 최근 8일(`detailDate1`·`detailDate2`). 조건 없이 부르면 장기 실종자까지 든 목록 전체(320건, 4페이지)가 오며 **진행 중 실종경보 목록이 아니다**(5절). 2026-12-22 확인: 8일 범위 `totalCount` 13 |
| 응답 크기 | 사진이 본문에 들어 있다. 8일 범위 13건이 약 283KB(전체 목록은 100건 한 페이지가 수 MB). 10초 제한 안에 들어온다 |
| 제한 | 연결 3초, 응답 10초. 사진은 건당 5MB, jpeg·png |
| 하루 호출 한도 | 있다. 초과하면 `result` `80`(일일 조회 건수 초과). 숫자는 가이드에 없다. `80`은 `RATE_LIMITED`, `99`(필수항목 누락)는 출처 오류로 기록하고 둘 다 누락을 세지 않는다(4절) |
| 이용 조건 | 화면에 "[자료 출처: 경찰청]"을 표기한다(가이드). 안전Dream 경보 시민 상세에 표시 |

| 응답 → 저장 | 출처 필드 | 저장 위치 |
| --- | --- | --- |
| 실종자 번호 | `msspsnIdntfccd`(정수) | `alerts.safe182_id`(문자열로) |
| 이름 | `nm`(가린 값 아님) | 저장 전에 가려 `missing_persons.name_masked`(김○○) |
| 성별 | `sexdstnDscd`(`남자`, `여자`) | `gender`(`M`, `F`) |
| 나이 | `age`(정수, 실종 당시), `ageNow`(문자열, 현재) | `age`에는 `age` |
| 실종 일시 | `occrde`(`99999999`, 날짜만) | `missing_at`(그날 00:00 KST) |
| 발생 장소 | `occrAdres`(예 `가가가가가 가가가 가가가99가`) | 좌표 변환 입력(2-2). `last_seen_addr` |
| 착의 | `alldressingDscd` | `raw_message`에 합쳐 착의 추출 |
| 신체·기타 특징 | `etcSpfeatr`(키·체형 등 문장) | `raw_message`에 합쳐 착의 추출 |
| 대상 구분 | `writngTrgetDscd`: `010` 정상아동(18세 미만), `020` 가출인, `040` 시설보호무연고자, `060` 지적장애인, `061` 지적장애인(18세 미만), `062` 지적장애인(18세 이상), `070` 치매질환자, `080` 불상(기타) | 저장하지 않음. 등록 범위는 거르지 않는다 |
| 사진 | `tknphotoFile`(**JPEG base64 문자열**, 주소가 아님), `tknphotolength` | 디코드해 서버 사본 `photo_path`. 320건 중 37건은 사진 없음 |
| 표시 기한 | 없음 | `expires_at` = 발생일 00:00 KST+7일(research 3-4) |
| 결과 코드 | `result`(`00` 정상, `80` 일일 조회 건수 초과, `99` 필수항목 누락), `msg`(`OK`) | `sync_calls.source_code` |
| (쓰지 않음) | `rnum` | 저장하지 않음 |

## 3. 카카오 로컬 주소 검색

| 항목 | 값 |
| --- | --- |
| 키 | `KAKAO_REST_API_KEY`(헤더 `Authorization: KakaoAK {키}`) |
| 주소 | `GET https://dapi.kakao.com/v2/local/search/address.json?query={장소}` |
| 사용 | 첫 결과의 `x`(경도), `y`(위도). 결과 없으면 발송 지역 이름으로 다시 검색해 `REGION`. 둘 다 없으면 `NONE` |
| 제한 | 연결 3초, 응답 5초. 호출이 실패하면 일단 `NONE`으로 등록하고, 다음 수집 때 다시 검색해 좌표를 채운다 |

- 확인(2026-12-22): `HTTP 200`, 질의 `서울특별시 강남구 역삼동`에 `documents` 3건, 첫 결과 `address_type`은 `REGION`, `x`·`y`는 문자열 좌표. `meta.total_count`, `meta.is_end`가 있다.

## 4. 결과 분류

| 상황 | `sync_calls.result` | 누락 횟수(안전Dream만, 긴급재난문자는 늘 세지 않음) |
| --- | --- | --- |
| 정상, 1건 이상 | `OK` | 센다 |
| 정상, 0건 | `OK_EMPTY` | 센다 |
| HTTP 오류·출처 오류 코드 | `HTTP_ERROR` | 세지 않음 |
| 시간 초과 | `TIMEOUT` | 세지 않음 |
| 응답 해석 실패 | `PARSE_ERROR` | 세지 않음 |
| 하루 호출 한도 초과(긴급재난문자 게이트웨이 `22`, 안전Dream `80`, HTTP `429`) | `RATE_LIMITED` | 세지 않음 |
| 키 없음 | `SKIPPED_NO_KEY` | 세지 않음 |

- `RATE_LIMITED`도 연속 실패에 더한다(관제 `health`가 `WARN`, `FAIL`로 바뀐다). 다만 출처가 고장 난 것이 아니라서 연속 3회가 넘어도 미검증 사유를 `SOURCE_DOWN`으로 바꾸지 않는다. 관제 화면은 마지막 결과를 "호출 한도 초과"로 보여 준다.

## 5. T003에서 나온 명세와 맞지 않는 점 (2026-12-22)

> 1~3은 같은 날 `/speckit-clarify`로 정했다: 안전Dream은 발생 7일 이내만 등록(FR-002a), 기한 만료와 전체 목록 기준 2회 누락으로 숨김(FR-018), 문자 가려내기 규칙(FR-003, research 1-4), 사진 디코드 저장(research 2-1), 두 출처 모두 표시 기한 7일(research 3-4). 4는 안전Dream 가이드로 확인했다(아래). 긴급재난문자 한도만 남았다.

실제 응답을 집계했다(개인정보 없이 건수·분류 코드만).

1. **안전Dream `findChildList`는 진행 중 실종경보가 아니라 장기 실종자 목록이다.** 320건 모두 서로 다른 번호이고, 발생 연도가 1958년부터 2026년까지 퍼져 있다(2026년 29건, 2025년 9건, 그 이전 282건). 표시 기한 필드도 없다. 이대로 받으면 수십 년 전 실종자가 "진행 중 경보"로 올라오고, 2회 누락으로 숨기는 규칙(FR-016~018)도 실종경보 종료를 뜻하지 않는다. 받을 범위(예: 발생일 최근 N일, 대상 구분 코드)나 다른 안전Dream API를 써야 하는지 `/speckit-clarify`로 정해야 한다.
2. **긴급재난문자의 실종 문자는 재난 종류가 따로 없고 모두 `기타`·`안전안내`다.** 최근 30일 8,398건 중 "실종"이 든 문자는 68건이고, research 1-4 본문 규칙(실종 + 찾습니다·배회·목격·연락)으로 66건이 잡혔다. "실종" 없이 "찾습니다"만 있는 `기타` 문자도 28건 있어 놓치는 경보가 있을 수 있다. 실종 문자는 12월 11일 이후 11일째 0건이라, 출처가 실종 문자를 더 주지 않는 것인지도 확인이 필요하다.
3. **안전Dream 사진은 주소가 아니라 본문 안의 base64 JPEG다.** 그래서 research 2-1은 사진을 내려받지 않고 디코드해 저장하며, 사진 다운로드 실패 경우는 없다. 크기 제한(5MB)과 형식 확인은 디코드한 바이트로 한다.
4. **하루 호출 한도**: 안전Dream은 한도가 있고 초과 시 `80`을 준다(숫자는 가이드에 없음). 그래서 발생일 범위 조건으로 최근 8일분만 받도록 바꿨다(Clarification 2026-12-22, research 3-4). 긴급재난문자 한도는 활용 신청 화면에서 확인한다.
