# 착의 추출 변경 계약 (001 F04에 더함)

001 [contracts/appearance-extraction.md](../../001-alert-appearance/contracts/appearance-extraction.md)는 완료·재현된 계약이라 고치지 않는다. 003은 아래만 더한다. 001의 착의 항목, 원문 대조 규칙, 사전, 제한 시간, 실패 처리는 그대로다.

## 1. 출력 스키마에 더하는 항목

| 항목 | 형 | 뜻 |
| --- | --- | --- |
| `lastSeenPlace` | `string \| null` | 원문에 적힌 목격·실종 장소 문자열 |
| `nameMasked` | `string \| null` | 원문의 가린 이름(김○○). 실명이 있으면 저장 전에 `NameMasker`로 가린다 |
| `gender` | `"M" \| "F" \| null` | 원문의 성별 |
| `age` | `integer \| null` | 원문의 나이(0~120) |

- 001의 `required` 목록에 네 항목을 더하고, `additionalProperties: false`는 유지한다.
- 지시문에 "원문에 없으면 null, 추측하지 않는다"를 네 항목에도 적용한다.

## 2. 원문 대조

- `lastSeenPlace`: 공백을 뺀 값이 원문(공백 제거)에 그대로 있어야 한다. 없으면 `null`.
- `nameMasked`: 성(첫 글자)이 원문에 있어야 한다. 없으면 `null`.
- `gender`: 원문에 "남"·"여"(남성, 여성, 남자, 여자 포함) 중 해당 글자가 있어야 한다.
- `age`: 원문에 그 숫자와 "세" 또는 "살"이 붙어 있어야 한다.
- 지운 항목 이름은 001과 같이 `appearances.rejected_fields`에 더한다.

## 3. 쓰는 곳

| 경보 | 새 항목 저장 |
| --- | --- |
| 긴급재난문자(`DISASTER_SMS`) | 저장한다. 장소는 좌표 변환 입력(대략 위치 경보면 채운 직후 그 장소로 한 번 다시 찾아 `EXACT`로 바꾸고, 못 찾으면 `REGION`을 둔다), 나머지는 `missing_persons` |
| 안전Dream(`SAFE182`) | 출처 필드가 있으면 출처 값을 쓰고, 비어 있는 항목만 추출 값으로 채운다 |
| 모의 발령(`TEST`) | 저장하지 않는다. 관리자가 넣은 장소·좌표·실종자 정보를 덮어쓰지 않는다 |

## 4. 확인

- 001 테스트 `OpenAiAppearanceExtractorTest`, `AppearanceValidatorTest`가 그대로 통과한다.
- 새 대조 규칙은 003 테스트에서 원문에 없는 장소·이름·나이가 `null`이 되는지 확인한다.
