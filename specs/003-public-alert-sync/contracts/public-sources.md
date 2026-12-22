# 외부 호출 계약 (003)

키는 서버 `.env`에만 둔다. 로그와 `sync_calls`에 키, 원본 응답, 실명, 좌표, 원문을 남기지 않는다(FR-009).

> **확인 필요**: 아래 "응답 → 저장" 표의 출처 필드명은 첫 실제 응답으로 확정한다([research 1-1](../research.md#1-1-공공-api-응답-필드)). 확정 전 값은 `?`로 둔다. 확정할 때 값은 가려서 예시를 적는다.

## 1. 행정안전부 긴급재난문자

| 항목 | 값 |
| --- | --- |
| 키 | `SAFETYDATA_SERVICE_KEY` |
| 주기 | 2분(`ondongne.sync.disaster-sms.interval`) |
| 요청 범위 | 직전 성공 조회 시각 이후 발송분(첫 호출은 최근 1시간). 정확한 파라미터는 확인 필요 |
| 제한 | 연결 3초, 응답 10초, 같은 주기 재시도 없음 |

| 응답 → 저장 | 출처 필드 | 저장 위치 |
| --- | --- | --- |
| 일련번호 | ? | `alerts.msg_sn` |
| 본문 | ? | `alerts.raw_message`(1000자까지) |
| 발송 지역 | ? | `alerts.region_name` |
| 발송 시각 | ? | `alerts.issued_at` |
| 재난 종류 | ? | 실종경보 가려내기(research 1-4)에만 쓰고 저장하지 않음 |

## 2. 경찰청 안전Dream 실종경보

| 항목 | 값 |
| --- | --- |
| 키 | `SAFE182_ESNTL_ID`, `SAFE182_AUTH_KEY` |
| 주기 | 10분(`ondongne.sync.safe182.interval`) |
| 요청 범위 | 진행 중 실종경보 전체(페이지가 있으면 끝까지) |
| 제한 | 연결 3초, 응답 10초. 사진은 건당 5MB, jpeg·png |

| 응답 → 저장 | 출처 필드 | 저장 위치 |
| --- | --- | --- |
| 실종자 번호 | ? | `alerts.safe182_id` |
| 이름 | ? | 저장 전에 가려 `missing_persons.name_masked`(김○○) |
| 성별, 나이 | ? | `gender`, `age` |
| 실종 일시 | ? | `missing_at` |
| 발생 장소 | ? | 좌표 변환 입력(2-2). `last_seen_addr` |
| 신체·착의 특징 | ? | `raw_message`에 합쳐 착의 추출 |
| 사진 | ? | 서버 사본 `photo_path`. 출처 주소는 저장하지 않음 |
| 표시 기한 | ? (없을 수 있음) | `expires_at` |

## 3. 카카오 로컬 주소 검색

| 항목 | 값 |
| --- | --- |
| 키 | `KAKAO_REST_API_KEY`(헤더 `Authorization: KakaoAK {키}`) |
| 주소 | `GET https://dapi.kakao.com/v2/local/search/address.json?query={장소}` |
| 사용 | 첫 결과의 `x`(경도), `y`(위도). 결과 없으면 발송 지역 이름으로 다시 검색해 `REGION`. 둘 다 없으면 `NONE` |
| 제한 | 연결 3초, 응답 5초. 호출이 실패하면 일단 `NONE`으로 등록하고, 다음 수집 때 다시 검색해 좌표를 채운다 |

## 4. 결과 분류

| 상황 | `sync_calls.result` | 누락 횟수(안전Dream만, 긴급재난문자는 늘 세지 않음) |
| --- | --- | --- |
| 정상, 1건 이상 | `OK` | 센다 |
| 정상, 0건 | `OK_EMPTY` | 센다 |
| HTTP 오류·출처 오류 코드 | `HTTP_ERROR` | 세지 않음 |
| 시간 초과 | `TIMEOUT` | 세지 않음 |
| 응답 해석 실패 | `PARSE_ERROR` | 세지 않음 |
| 키 없음 | `SKIPPED_NO_KEY` | 세지 않음 |
