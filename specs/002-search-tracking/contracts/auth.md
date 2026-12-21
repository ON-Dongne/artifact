# 인증·권한 계약 (C2)

**소유**: 002 · B · **쓰는 쪽**: 002 로그인·수색·마이, 001 관리자 모의 발령·시드, 004 제보·관제 제보 피드, 003 관제, 005 해제

공통 응답과 오류 형식은 [001 공통 계약](../../001-alert-appearance/contracts/common.md)을 따른다. 이 문서는 [001 research 7절](../../001-alert-appearance/research.md#7-b-소유-항목의-임시-가정)의 인증·보안 가정을 모두 수용해 확정한다.

## 경로별 보안 정책 (`SecurityConfig`)

| 경로 패턴 | 메서드 | 접근 권한 | 비고 |
| --- | --- | --- | --- |
| `/api/auth/**` | GET, POST | `permitAll` | 로그인 설정 조회, 카카오 로그인, 시험용 로그인(스위치로 제어) |
| `/api/alerts`, `/api/alerts/*`, `/api/alerts/*/photo` | GET | `permitAll` | 홈·실종자 상세·사진(헌법 I, `001` C3) |
| `/api/alerts/*/density` (004 예정), `/api/status/**` | GET | `permitAll` | 공개 수색 현황·발길 밀집도(헌법 I) |
| `/api/admin/**` | ALL | `hasRole("ADMIN")` | 비로그인 `401`, 일반 시민 `403`(FR-005, T-5) |
| `/api/searches/**`, `/api/users/**`, `/api/alerts/*/searches`, `/api/alerts/*/reports` | ALL | `authenticated` | 비로그인 `401`(FR-001, T-1) |
| 그 외 모든 `/api/**` | ALL | `authenticated` | 기본 닫힘 정책 |

- **토큰 전달**: `Authorization: Bearer {accessToken}` 헤더 (`localStorage.accessToken` 보관). Stateless JWT 검증(`HS256`), 서버 세션 미사용.
- **CORS 연동**: `SecurityConfig`에 `http.cors(Customizer.withDefaults())`를 활성화해 `001-base`의 `CorsConfig`(@Profile("local"))와 preflight(`OPTIONS`)가 함께 동작하게 한다.
- **오류 응답**: 미인증 접근은 `401 UNAUTHORIZED`, 권한 부족(`USER`가 `/api/admin/**` 호출 등)은 `403 FORBIDDEN`을 Jackson 3 `JsonMapper`로 `ErrorResponse` JSON(`{ status, code, message }`)으로 반환한다.

## 서버 보안 컨텍스트 계약 (A의 `001 US4` 연동용)

- `SecurityContextHolder.getContext().getAuthentication().getName()`은 **로그인 사용자의 숫자 `userId` 문자열**(예: `"1"`)을 반환한다. 따라서 `001 US4`가 `Long.parseLong(principal.getName())`으로 `alerts.issued_by`를 바로 저장할 수 있다.
- 컨트롤러에서는 `@AuthenticationPrincipal AuthUser user` (`com.ondongne.auth.api.AuthUser`, 필드 `long userId`, `UserRole role`)도 함께 받을 수 있다.

## 추가 오류 코드

| 상태 | 코드 | 조건 |
| --- | --- | --- |
| 403 | `DEMO_LOGIN_DISABLED` | `ondongne.auth.demo-enabled=false`인 환경에서 `POST /api/auth/demo`를 호출한 경우 |
| 401 | `KAKAO_AUTH_FAILED` | 카카오 인가 코드 교환 또는 프로필 조회가 실패한 경우 ("카카오 로그인에 실패했습니다. 다시 시도해 주세요.") |
| 401 | `UNAUTHORIZED` | 토큰 없음·만료·서명 불일치 |
| 403 | `FORBIDDEN` | 관리자 권한(`ROLE_ADMIN`)이 필요한 요청에 일반 시민이 접근한 경우 |

---

## `GET /api/auth/config` — 로그인 설정 조회

화면이 공통 로그인 시트를 그리기 전에 카카오 인가 정보와 시험용 로그인 노출 여부를 확인한다. 비로그인 허용.

### 응답 `200`

```json
{
  "kakaoEnabled": true,
  "kakaoClientId": "kakao_rest_api_key_or_null",
  "demoLoginEnabled": true
}
```

| 필드 | 설명 |
| --- | --- |
| `kakaoEnabled` | 서버에 `KAKAO_CLIENT_ID`가 설정되어 있으면 `true` |
| `kakaoClientId` | 카카오 인가 URL 생성용 클라이언트 ID. 미설정 시 `null` |
| `demoLoginEnabled` | 서버 설정 `ondongne.auth.demo-enabled` 값(`local` 기본 `true`, 그 외 기본 `false`, 시연용 HTTPS `prod` 서버에서 `.env`로 활성 가능). `false`면 화면에서도 보조 진입을 숨긴다(FR-004) |

---

## `POST /api/auth/kakao` — 카카오 인가 코드 로그인 (S-03 → `/auth/kakao/callback`)

### 요청 `application/json`

```json
{
  "code": "kakao_authorization_code",
  "redirectUri": "https://ondongne.example.com/auth/kakao/callback"
}
```

| 필드 | 필수 | 규칙 |
| --- | --- | --- |
| `code` | ✓ | 빈 문자열 불가 |
| `redirectUri` | ✓ | 카카오 인가 요청에 쓴 콜백 URI와 일치해야 한다 |

### 응답 `200`

```json
{
  "accessToken": "eyJhbGciOiJIUzI1NiJ9...",
  "expiresIn": 86400,
  "user": {
    "userId": 1,
    "nickname": "이웃",
    "role": "USER"
  }
}
```

- 카카오 API 호출 실패·잘못된 인가 코드는 `401 KAKAO_AUTH_FAILED`, 입력 누락은 `400 INVALID_INPUT`. (서버 로그에 인가 코드·시크릿·닉네임·외부 응답을 남기지 않는다.)

---

## `POST /api/auth/demo` — 시험용 로그인 (FR-004, T-5)

서버 설정 `ondongne.auth.demo-enabled=true`일 때만 동작한다.

### 요청 `application/json`

```json
{
  "role": "ADMIN",
  "slot": 1
}
```

| 필드 | 필수 | 규칙 |
| --- | --- | --- |
| `role` | ✓ | `"USER"` 또는 `"ADMIN"` |
| `slot` | | `1` 또는 `2` (기본 `1`). `"USER"`에서 2인 동시 시연·타인 세션 차단(`T-1`) 재현용 계정을 분리할 때 쓴다 (`"ADMIN"`은 `1` 고정) |

### 응답 `200` / 오류

- 성공 `200`: `POST /api/auth/kakao`와 동일한 `{ accessToken, expiresIn, user: { userId, nickname, role } }` (예: 시민1 `"시험시민1"`, 시민2 `"시험시민2"`, 관리자 `"시험관리자"`).
- `ondongne.auth.demo-enabled=false`: `403 DEMO_LOGIN_DISABLED` (T-5).
- 잘못된 `role`/`slot`: `400 INVALID_INPUT`.

---

## `GET /api/users/me` — 내 로그인 정보 복원

앱 부팅·새로 고침 시 `localStorage.accessToken` 유효성을 확인하고 현재 사용자 역할을 복원한다.

### 응답 `200`

```json
{
  "userId": 1,
  "nickname": "시험시민1",
  "role": "USER"
}
```

- 비로그인 또는 만료 토큰: `401 UNAUTHORIZED`.
