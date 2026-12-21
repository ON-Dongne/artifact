# Quickstart: 001 실행과 재현

B가 MR을 확인할 때 따라 하는 절차다(헌법 IV). 계약은 [contracts/](./contracts/), 테이블은 [data-model.md](./data-model.md)를 본다. 배포 주소는 `https://ondongne.site`다.

## 준비

| 항목 | 값 |
| --- | --- |
| 저장소 | artifact, frontend, backend를 같은 부모 폴더에 둔다 |
| 도구 | JDK 17, Docker Desktop, Node 22.18 이상 |
| 서버 비밀 값 | `../backend/.env.example`을 `.env`로 복사하고 `OPENAI_API_KEY` 등을 채운다. `.env`는 커밋하지 않는다 |
| 화면 비밀 값 | `../frontend/.env.local`에 `VITE_KAKAO_JS_KEY`, `VITE_USE_MOCK=false`, `VITE_API_BASE_URL=/api` |
| 관리자 계정 | 002의 시험용 로그인(관리자). 002 base 병합 전에는 US4 재현을 하지 않는다 |
| 기기 | 휴대폰 1대(시민), PC 1대(관리자). 작성자와 다른 기기나 별도 브라우저 세션에서 한다 |

## 로컬 실행

```powershell
cd ../backend; docker compose up -d db; ./gradlew bootRun --args='--spring.profiles.active=local'
```

```powershell
cd ../frontend; npm install; npm run dev
```

```powershell
cd ../backend; ./gradlew test
```

기대 결과: 테스트가 모두 통과한다(SC-007). T-1은 002 base 병합 뒤에 생긴다.

## 재현 시나리오

### R1. 처음 실행과 시드 (US1, FR-006, SC-001)

1. 빈 DB로 서버를 처음 띄운다.
2. 로그인하지 않은 휴대폰 브라우저로 홈을 열고 위치를 허용한다. 시드 지점에서 2km 안이거나, 개발자 도구에서 위치를 시드 좌표로 바꾼다.
3. **기대**: 지도 핀과 카드에 시드 TEST 경보 1건이 TEST 배지, 사진, 착의 태그, 거리와 함께 보인다. 해제 시드 경보는 보이지 않는다.
4. 카드를 눌러 상세까지 들어간다. **기대**: 30초 안에, 세 번 이하의 누름으로 들어간다.
5. 서버를 재시작한다. **기대**: 시드 경보가 하나 더 생기지 않는다.

### R2. 반경과 정렬 (US1 시나리오 1·4·5, FR-014)

1. 위치를 허용한 상태로 홈을 연다. **기대**: 2km 안의 경보만 가까운 순으로 보인다.
2. API로 직접 확인한다: `GET /api/alerts?lat=…&lng=…&radiusKm=5`. **기대**: 4km 떨어진 경보도 포함된다.
3. 위치 권한을 거부하고 다시 연다. **기대**: 진행 중인 경보가 모두 최근 발령순으로 보이고 거리는 없다.
4. 반경 안에 경보가 없게 위치를 옮긴다. **기대**: "현재 진행 중인 경보가 없습니다" 안내와 현재 반경이 보인다.

### R3. 상세와 3D (US2, FR-015, FR-016)

1. 시드 경보 상세를 연다. **기대**: 원본 사진, 원문 전문, 실종 장소·일시, 가린 이름·성별·나이, 착의 칩, 출처 "TEST · 모의 발령"이 보인다.
2. 3D 앞·옆·뒤 버튼을 누른다. **기대**: 상의 검정, 하의 남색, 신발 회색(`#9CA3AF`)이다. 얼굴 형상이 없고 "참고용 착의 모델 (얼굴 비재현)" 배지가 보인다.
3. 하단에 수색 시작·제보·112 버튼 자리가 있다.

### R4. 해제된 경보 (US3, FR-019, FR-020, SC-005)

관리자 해제(005)가 생기기 전에는 DB에서 상태를 바꾼다.

```powershell
docker compose exec db psql -U ondongne -c "UPDATE alerts SET status='RELEASED', released_at=now() WHERE alert_id=1;"
```

1. 홈을 새로 고친다. **기대**: 그 경보가 없다.
2. `/alerts/1`로 직접 들어간다. **기대**: "종료되었거나 없는 경보입니다"만 보이고 사진·원문·착의는 없다. `/alerts/99999`도 같은 화면이다.
3. 해제 전에 상세를 열어 둔 상태에서 위 SQL을 실행하고, 뒤로 갔다가 다시 들어오거나 새로 고친다. **기대**: 실종자 정보가 다시 보이지 않는다.
4. 늦은 응답을 재현한다. PC Chrome 개발자 도구를 쓴다.
   1. 해제 전 홈에서 Network 탭의 `GET /api/alerts` 응답을 "Override content"로 저장한다. 해제 전 목록, 즉 늦게 도착할 응답이다.
   2. SQL로 경보를 해제하고, 같은 탭에서 그 경보 카드를 눌러 종료 안내(404)를 확인한다.
   3. 홈으로 돌아간다. 이때 목록 요청에는 저장해 둔 해제 전 응답이 돌아온다.
   4. **기대**: 해제 전 응답에 그 경보가 있어도 화면에 다시 그려지지 않는다. 확인 뒤 Override를 끈다.
5. `GET /api/alerts/1/photo`. **기대**: `404`.

### R5. 모의 발령과 추출 (US4, 002 base 병합 뒤)

1. PC에서 관리자 시험용 로그인 뒤 `/admin/mock`을 연다.
2. 지도를 눌러 지점을 찍고, 원문 `키 170cm 마른 체형, 빨간 후드티, 검정 운동화`와 실종 일시를 넣고 사진을 붙여 발령한다. **기대**: 2분 안에 끝난다(SC-002). 결과 카드에 키 170cm, 체형 마름, 상의 빨간 후드티, 신발 검정 운동화가 보이고, 하의와 그 밖의 특징은 미상이다. 고치는 입력란은 없다.
3. 휴대폰 홈을 새로 고친다. **기대**: TEST 배지가 붙은 새 경보가 보인다.
4. 실종 일시를 비우고 발령한다. **기대**: 빠진 항목 안내가 나오고 발령되지 않는다.
5. 서버 `.env`의 `OPENAI_API_KEY`를 잘못된 값으로 바꾸고 재시작한 뒤 발령한다. **기대**: 발령은 성공하고, 상세에 원문과 사진이 보이며, 착의는 "추출 실패"이고 3D는 전신 회색이다(SC-004). 확인 뒤 키를 되돌린다.
6. 시민 계정 토큰이나 토큰 없이 `POST /api/admin/alerts/mock`을 보낸다. **기대**: `401`/`403`이고 경보가 생기지 않는다.
7. R4로 시드 경보를 해제한 뒤 "시드 경보 다시 만들기"를 누른다. **기대**: 새 번호의 시드 경보가 생기고 `/alerts/1`은 여전히 종료 안내다. 한 번 더 누르면 "이미 있다"는 안내가 나온다.

### R6. 휴대폰과 HTTPS (US5, SC-006)

1. 다른 휴대폰 브라우저로 `https://ondongne.site`에 접속한다. **기대**: 인증서 경고가 없고 위치 권한을 요청할 수 있다.
2. 화면 폭 360px(개발자 도구 기기 모드 또는 실제 기기)에서 홈, 상세, `/admin/mock`을 연다. **기대**: 가로 스크롤과 겹침이 없다.

### R7. 시연용 원문 5건의 근거 검사 (SC-003, US4 다음)

실제 키를 쓴 언어 모델 출력이 원문 대조를 거쳐 저장되는지 확인한다. 자동 테스트 T-3은 가짜 추출기로 돌기 때문에 이 절차가 따로 필요하다. 원문은 모두 가상 인물이다.

| # | 원문 | 참고 기대값 |
| --- | --- | --- |
| 1 | `[실종경보] 역삼공원 정문에서 배회 중 실종된 김○○ 씨(남, 78세)를 찾습니다. 170cm, 마른 체형, 검정 반소매, 남색 반바지, 흰머리.` | 키 170, 체형 마름, 상의 검정 반소매, 하의 남색 반바지, 신발 미상, 특징 흰머리 |
| 2 | `[실종경보] ○○초등학교 후문에서 실종된 이○○ 양(여, 9세)을 찾습니다. 130cm, 보통 체형, 빨간색 후드 티셔츠, 청바지, 분홍 운동화, 노란 가방.` | 키 130, 체형 보통, 상의 빨간색 후드 티셔츠, 하의 청바지, 신발 분홍 운동화, 특징 노란 가방 |
| 3 | `[실종경보] ○○동 주민센터 앞에서 실종된 박○○ 씨(남, 45세)를 찾습니다. 건장한 체형, 회색 점퍼, 안경 착용.` | 키 미상, 체형 `건장한`(단계 미상), 상의 회색 점퍼, 하의·신발 미상, 특징 안경 |
| 4 | `[실종경보] ○○역 2번 출구에서 실종된 최○○ 씨(여, 82세)를 찾습니다. 보행 보조기 사용.` | 키·체형·상의·하의·신발 미상, 특징 보행 보조기 |
| 5 | `[실종경보] ○○천 산책로에서 실종된 정○○ 군(남, 15세)을 찾습니다. 175cm, 통통한 체형, 흰색 반팔티, 검은 트레이닝 바지, 모자 착용.` | 키 175, 체형 통통, 상의 흰색 반팔티, 하의 검은 트레이닝 바지, 신발 미상, 특징 모자 |

1. 실제 키가 들어간 서버에서 관리자로 `/admin/mock`에 들어가 다섯 건을 차례로 발령한다. 목격 지점과 실종 일시는 아무 값이나 넣는다.
2. 각 경보의 `GET /api/alerts/{alertId}`에서 `appearance.extractStatus`가 `SUCCESS`가 될 때까지 기다린다. `FAILED`면 그 건을 다시 발령한다.
3. 건마다 미상이 아닌 항목(키·체형·상의·하의·신발·특징)의 낱말이 원문에 있는지 [contracts/appearance-extraction.md](./contracts/appearance-extraction.md) "원문 대조 규칙"으로 하나씩 확인한다.
4. DB에서 대조기가 지운 항목을 본다.

```powershell
docker compose exec db psql -U ondongne -c "SELECT a.alert_id, p.extract_status, p.rejected_fields FROM alerts a JOIN missing_persons m ON m.alert_id=a.alert_id JOIN appearances p ON p.person_id=m.person_id ORDER BY a.alert_id DESC LIMIT 5;"
```

**기대**: 다섯 건 모두에서 원문에 근거가 없는 값이 미상이 아닌 값으로 저장된 경우가 0건이다(SC-003). 참고 기대값과 다르더라도, 모델이 근거 있는 항목을 빠뜨려 미상이 된 경우는 실패가 아니다. MR에는 건별로 "미상이 아닌 항목 수 / 근거 없는 값 수 / `rejected_fields`"만 적고 원문은 옮기지 않는다.

## API 문서 (Swagger UI)

001의 공개 API 세 개(목록·상세·사진)를 브라우저에서 불러 보는 확인용 화면이다. `local` 프로필에서만 열린다(research 1-9). API의 기준은 [contracts/alerts.md](./contracts/alerts.md)이고, 화면과 다르면 계약이 맞다.

1. 위 "로컬 실행"대로 서버를 빈 DB로 띄우고 `http://localhost:8080/swagger-ui.html`을 연다. **기대**: "경보 조회" 아래에 API 세 개가 설명과 함께 보인다. 문서 원본은 `http://localhost:8080/v3/api-docs`다.
2. API를 펼쳐 **Try it out**을 누르고, 아래 값을 넣어 **Execute**를 누른다.

| API | 넣는 값 | 기대 |
| --- | --- | --- |
| 목록 | 비워 둠 | `200`. 진행 중 시드 1건이고 `distanceKm`는 `null` |
| 목록 | `lat`만 넣음 | `400 INVALID_INPUT`. `fieldErrors`에 `lng`, `REQUIRED` |
| 상세 | `alertId` 1 | `200`. `sourceLabel`은 `TEST · 모의 발령`, `shoes`는 `null` |
| 상세 | `alertId` 2 (해제된 시드) | `404 ALERT_NOT_FOUND` |
| 사진 | `alertId` 1 | `200`과 사진 |
| 사진 | `alertId` 2 | `404 ALERT_NOT_FOUND` |

`prod`에서 꺼졌는지는 배포 서버의 `~/backend`에서 백엔드에 직접 요청해 확인한다. **기대**: 두 줄 모두 `404`다.

```bash
for p in v3/api-docs swagger-ui/index.html; do docker compose -f compose.prod.yaml exec nginx curl -s -o /dev/null -w "%{http_code}\n" http://backend:8080/$p; done
```

배포 주소(`https://ondongne.site/swagger-ui.html`)로는 확인할 수 없다. nginx가 `/api/` 밖의 경로를 화면으로 넘겨 `200`이 나온다.

## 로그 확인 (FR-025)

R1~R7을 마친 뒤 서버 로그를 확인한다.

```powershell
docker compose logs backend | Select-String -Pattern "37\.5|127\.0|OPENAI|sk-|실종된"
```

**기대**: 아무 줄도 나오지 않는다.
