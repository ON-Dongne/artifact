# 착의 추출 계약 (F04)

**소유**: 001 · A · 서버 내부 계약이다. 외부에 노출하지 않는다. 테스트(T-3)와 구현이 같은 기준을 보도록 적는다.

## 언어 모델 호출

| 항목 | 값 |
| --- | --- |
| API | OpenAI Responses API `POST {OPENAI_BASE_URL}/responses` |
| 주소 | `OPENAI_BASE_URL`, 기본값 `https://api.openai.com/v1`. 팀 서버는 SSAFY GMS(`https://gms.ssafy.io/gmsapi/api.openai.com/v1`)를 거친다([research 3-1](../research.md#3-1-모델-선택)) |
| 모델 | `gpt-6-luna` (`OPENAI_MODEL`로 변경) |
| 추론 강도 | `none` |
| 출력 | JSON 스키마 구조화 출력, `strict: true` (GMS에서 받아들임을 확인, [research 3-1](../research.md#3-1-모델-선택)) |
| 제한 시간 | 연결 3초, 전체 10초. 재시도 없음 |
| 키 | 서버 `.env`의 `OPENAI_API_KEY`. 로그·오류 메시지에 남기지 않는다 |

### 지시문 요점

- 입력은 경보 원문 한 건뿐이다. 가린 이름·나이 같은 기본 정보는 보내지 않는다.
- 원문에 적힌 표현을 그대로 옮긴다. 원문에 없는 부위는 `null`로 둔다. 추측하지 않는다.
- 색과 품목을 원문 표현대로 한 값에 담는다(예: `검정 반소매`).

### 출력 스키마

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["heightCm", "bodyType", "top", "bottom", "shoes", "features"],
  "properties": {
    "heightCm": { "type": ["integer", "null"] },
    "bodyType": { "type": ["string", "null"] },
    "top":      { "type": ["string", "null"] },
    "bottom":   { "type": ["string", "null"] },
    "shoes":    { "type": ["string", "null"] },
    "features": { "type": ["string", "null"] }
  }
}
```

응답이 스키마와 다르거나 JSON이 아니면 `FAILED`로 처리한다.

## 원문 대조 규칙 (FR-009)

언어 모델 출력은 저장하기 전에 결정적 검증기를 반드시 거친다. 판정은 같은 입력에 늘 같다.

1. 원문과 값 모두 공백을 지우고 비교한다.
2. **상의·하의·신발**: 사전으로 값에서 색 낱말과 품목 낱말을 찾는다. 찾은 낱말이 모두 원문의 **같은 구절** 안에 있어야 한다. 구절은 원문을 쉼표(`,`·`，`), 마침표(`.`·`。`), 줄바꿈으로 나눈 부분이다. 원문 표현과 같거나 사전의 같은 묶음(동의어)에 있으면 있는 것으로 본다. 사전 낱말이 하나도 없는 값은 값 전체가 원문에 있어야 한다.
3. **키**: 값의 숫자가 원문에 그대로 있어야 한다.
4. **체형**: 값이 원문에 있어야 한다. 사전으로 `THIN`·`AVERAGE`·`HEAVY`에 맞추고, 맞지 않으면 `text`만 두고 단계는 `null`이다.
5. **그 밖의 특징**: 쉼표로 나눈 낱말마다 2번 규칙(같은 구절 포함)을 적용해, 근거 없는 낱말만 뺀다. 다 빠지면 `null`이다.
6. 근거가 없는 항목은 `null`로 바꾸고 `rejectedFields`에 이름을 더한다.

### 사전 `appearance/lexicon.json` 모양

```json
{
  "colors": [
    { "key": "red", "words": ["빨간", "빨간색", "빨강", "붉은", "레드"] },
    { "key": "navy", "words": ["남색", "네이비"] }
  ],
  "items": [
    { "key": "hoodie", "words": ["후드티", "후드티셔츠", "후드"] },
    { "key": "short_sleeve", "words": ["반소매", "반팔", "반팔티"] }
  ],
  "bodyTypes": [
    { "level": "THIN", "words": ["마른", "마름", "왜소한", "날씬한"] },
    { "level": "AVERAGE", "words": ["보통", "중간"] },
    { "level": "HEAVY", "words": ["통통한", "통통", "뚱뚱한"] }
  ]
}
```

색 목록은 frontend `utils/appearance3d.js`의 색 이름에서 시작한다. 한 글자 `청`은 지명(청담동 등)과 겹쳐 색 낱말에서 빼고, 품목 `청바지`에 `"colorKey": "denim"`을 붙여 색을 준다(품목의 `colorKey`는 선택). `건장한`은 일부러 체형 사전에 넣지 않는다(clarify Q5의 예).

### T-3 고정 사례

| 원문 | 언어 모델 값 | 저장 결과 |
| --- | --- | --- |
| `빨간색 후드 티셔츠` | 상의 `빨간 후드티` | 유지 (`red`, 동의어) |
| `회색 점퍼` | 상의 `회색 코트` | 미상, `rejectedFields=top` |
| `키 170cm 마른 체형, 빨간 후드티, 검정 운동화` | 하의 `청바지` | 하의 미상, 나머지 유지 |
| `170cm` | 키 `175` | 키 미상 |
| `건장한 체형` | 체형 `건장한` | `text=건장한`, `level=null` |
| `안경 착용` | 특징 `안경, 모자` | 특징 `안경`, `rejectedFields=features` |
| `검정 반소매, 남색 반바지, 흰머리` | 상의 `흰 반소매` | 미상(색과 품목이 다른 구절), `rejectedFields=top` |
| `상의는 빨간색, 후드티 차림` | 상의 `빨간 후드티` | 미상(쉼표로 갈림), `rejectedFields=top` |
