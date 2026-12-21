# ON동네 브랜드 컬러 & 마스코트 기준

AI 에이전트(Claude · Codex · Antigravity · 이미지 생성 모델)와 팀원이 화면·아이콘·캐릭터 에셋을 만들 때 일관된 톤을 유지하기 위한 기준 문서다.

- **확정 브랜드 에셋 (`assets/`)**:
  - 마스터 마스코트: [`../assets/mascot-master.png`](../assets/mascot-master.png) (`1024×1024`, 투명 배경 RGBA PNG — 파생 에셋 생성 시 기준 원본)
  - PWA 앱 아이콘: [`../assets/pwa-icon.png`](../assets/pwa-icon.png) (`1024×1024`, 딥 네이비 풀블리드 · Maskable 안전 여백 적용, `192×192`·`512×512` 리사이즈 원본)
  - 가로형 브랜드 로고: [`../assets/logo-horizontal.png`](../assets/logo-horizontal.png) (`1344×756`, 투명 배경 RGBA PNG — 라이트 헤더·스플래시·발표 슬라이드용)
- **브랜드 컨셉**: **야간 가로등 수호자** — 딥 네이비(`#1E3A8A`) + 웜 앰버(`#FFB703`) + 쿨 화이트(`#F6F8FB`). 기존 종이색(`#F4F3EF`)·코랄 주황(`#FF5A1F`) 대신 이 팔레트를 `frontend/src/styles/tokens.css` 기준으로 사용한다(헌법 IV).
- **무결성 검증(합의 락 린트)**: 확정 에셋·문서·버전·컬러 토큰은 루트의 [`artifact-lock.json`](../artifact-lock.json)에 SHA-256으로 고정한다. 변경 감지는 아래 명령으로 실행한다.
  ```bash
  python tools/check_lock.py           # 버전·핵심 문서·에셋·컬러 일치 검사
  python tools/check_lock.py --update  # 합의된 변경 시 artifact-lock.json 갱신
  git config core.hooksPath .githooks  # PC당 최초 1회: 커밋 시 자동 검사 활성화
  ```

---

## 1. 확정 브랜드 컬러 팔레트

| 역할 | HEX | 용도 |
| --- | --- | --- |
| **Primary (딥 네이비)** | `#1E3A8A` | 브랜드 메인, 주요 CTA 버튼, 활성 탭, 캐릭터 지붕 모자 |
| **Primary Dark** | `#172554` | 네이비 음영, 호버/눌림 상태 |
| **Accent (웜 앰버)** | `#FFB703` | ON 불빛, 강조 배지, 캐릭터 전구·목도리 |
| **Accent Glow** | `#FFF3B0` | ON 전구 내부 발광 포인트 |
| **Character Body** | `#F8FAFC` | 캐릭터 몸통 (쿨 블루 음영 `#DBEAFE`) |
| **App BG (라이트)** | `#F6F8FB` | 앱 기본 배경 (카드 `#FFFFFF`, 본문 `#111827`) |
| **App BG (다크)** | `#0F1420` | 다크 모드 배경 (카드 `#182032`, 본문 `#EEF2FA`) |
| **Alert / Danger (공통)** | `#D92D20` | 실종경보 발령 배지, 112 신고 전용 (브랜드 메인과 분리) |

---

## 2. 마스코트 기준 스펙

새 포즈·아이콘·배너를 생성할 때 기준 이미지(`assets/mascot-master.png`)와 아래 외형·질감을 맞춘다. 기준 문서·에셋이 의도치 않게 바뀌었는지는 `python tools/check_lock.py`로 감지한다.

- **비율·실루엣**: 2등신 통통하고 둥근 수호 생명체, 짧은 팔과 짧은 다리, 각진 모서리 0개.
- **몸통**: 깨끗한 소프트 화이트(`#F8FAFC`) + 은은한 쿨 블루 음영(`#DBEAFE`). 누런 베이지 톤 금지.
- **머리("동네 + ON" 상징)**:
  - 부드럽게 휜 처마의 **딥 네이비(`#1E3A8A`) 둥근 집 지붕 모자**
  - 지붕 꼭대기 중앙에 자리 잡은 **따뜻하게 빛나는 웜 앰버(`#FFB703` / `#FFF3B0`) ON 전구 방울**
- **목도리**: 굵고 매끄러운 **웜 앰버(`#FFB703`)** 클레이 형태 목도리 (끝자락 한쪽이 살짝 내려옴). 뜨개질/털 질감 금지.
- **얼굴**: 작고 반짝이는 어두운 단추 눈(작은 하이라이트 1점), 은은한 복숭아빛 볼터치, 차분하고 다정한 미소.
- **질감·조명**:
  - 매트 실리콘 / 폴리머 클레이 / 비닐 아트토이 3D 질감 + 은은한 서브서피스 스캐터링(보송한 한국 공공 마스코트 3D 렌더링 톤).
  - 부드러운 스튜디오 확산광과 자연스러운 앰비언트 오클루전.
  - **금지**: 번들거리는 플라스틱 광택, 금속 반사, 사실적 털/니트 질감, 거친 노이즈, 서울시 해치 등 기존 마스코트 직접 모방.
- **출력 기본 규칙**:
  - 특별한 배너 요청이 없으면 **캐릭터 단독 + 투명 배경(RGBA PNG)**.
  - 배경 풍경·건물·나무·바닥면·바닥 그림자·UI 카드·텍스트·워터마크 금지.

---

## 3. 마스터 생성 프롬프트 (기준 원문)

`assets/mascot-master.png`를 생성한 확정 프롬프트다. 마스터를 다시 만들거나 모델에 기준을 설명할 때 사용한다.

```text
Create a single original 3D mascot character for "ON동네" (a Korean neighborhood safety and missing-person citizen search PWA). Do NOT copy any existing mascot (such as Seoul's Haechi); borrow ONLY the lovable, soft matte 3D clay-toy aesthetic and gentle civic warmth of modern Korean public-service mascots.

Character Design (Deep Navy + Warm Amber "Night Streetlight Guardian" Palette):
- Proportions: Lovable, chubby 2-head-tall guardian creature with a pillowy rounded body, stubby short arms and stubby rounded legs, completely smooth chunky silhouette with zero sharp edges.
- Body Color: Clean soft matte off-white / snow-ivory (#F8FAFC) with very gentle cool-blue shadow tint (#DBEAFE) — fresh and clean, NOT yellowed/beige.
- Headpiece ("Neighborhood + ON" motif): Wearing a chunky, softly rounded deep navy blue (#1E3A8A) house-roof cap (gentle curved eaves, thick matte clay form, zero sharp corners) sitting snugly on its head. Perched neatly at the very peak of the navy roof is a cute, rounded, softly glowing warm amber-gold (#FFB703 with soft #FFF3B0 inner glow) light droplet / mini beacon bulb symbolizing "ON" (lighting up the neighborhood).
- Accessory: A simple, thick, smooth rounded warm amber-gold (#FFB703) collar scarf neatly around the neck (smooth clay form, NOT knit texture) with one short rounded scarf end hanging slightly off-center.
- Face: Minimal, trustworthy, and endearing — small glossy dark bead eyes with a tiny catchlight, subtle soft rosy-peach cheeks, and a warm gentle cheerful smile.
- Pose: Full body standing upright in a slight 3/4 front view, one stubby arm raised in a friendly welcoming wave, clean versatile master pose with empty hands (no extra props).

Material & Rendering Style:
- Soft matte silicone / polymer clay / vinyl art-toy 3D texture with a velvety smooth finish and subtle subsurface scattering.
- Zero harsh specular glare, no glossy plastic reflections, no realistic fur, no knit wool grain, no noisy texture.
- High-end C4D / Blender Octane 3D UI character render look with soft diffused studio lighting, gentle global illumination, and clean warm ambient occlusion in the creases.

Composition & Strict Constraints:
- Character ONLY, full body centered with generous margin, 1:1 square aspect ratio.
- Pure transparent background (native alpha RGBA PNG).
- Strictly NO background scenery, NO buildings, NO trees, NO floor plane, NO ground shadow, NO UI cards, NO text, NO letters, NO watermarks.
```

---

## 4. 파생 에셋 생성 규칙 (일관성 유지용)

앱 화면용 파생 이미지를 만들 때는 **반드시 `artifact/assets/mascot-master.png`를 레퍼런스로 첨부**하고 아래 템플릿에서 `[변경할 포즈·소품]`만 바꿔 쓴다.

```text
Using the attached mascot image (mascot-master.png) as the exact character reference, keep the EXACT same character design, proportions, face, deep navy (#1E3A8A) curved roof cap, glowing warm amber (#FFB703) ON bulb, smooth amber scarf, snow-white (#F8FAFC) body, and soft matte silicone/clay 3D texture.

Change ONLY the pose and optional single prop:
- [변경할 포즈·소품 예: holding a chunky matte deep-navy 3D map pin in one hand, gently walking forward]

Strict constraints:
- Character ONLY, centered with generous padding, pure transparent background (native alpha RGBA PNG).
- NO background scenery, NO floor shadow, NO text, NO watermarks.
```

### 권장 파생 에셋 목록 (필요할 때 생성)
- **온보딩 / 홈 환영**: 마스터 이미지(`mascot-master.png`) 또는 가로형 로고(`logo-horizontal.png`) 사용
- **PWA 앱 아이콘 (`192×192`, `512×512`)**: 확정 원본 [`../assets/pwa-icon.png`](../assets/pwa-icon.png)을 리사이즈해 `frontend/public/`에 배치
- **다크 배경용 가로 로고**: 필요 시 `logo-horizontal.png`의 `동네` 글자만 화이트(`#FFFFFF`)로 변경해 생성
- **수색 중 / 지도 마커**: 작은 3D 위치핀을 들거나 앞을 살피는 포즈
- **빈 상태 / 수색 종료 감사**: 두 손을 모으거나 작은 하트/불빛을 안은 차분한 미소 포즈

---

## 5. 확정 로고 생성 프롬프트 기록

### PWA 앱 아이콘 (`assets/pwa-icon.png`)
- 기준 이미지: `assets/mascot-master.png`
- 구성: 1:1 풀블리드 딥 네이비(`#1E3A8A` → `#172554`) 배경 + 80% Maskable 안전 여백 안에 마스터 마스코트 + 하단 굵은 둥근 산세리프 `ON동네`(`ON` `#FFB703`, `동네` `#FFFFFF`).

### 가로형 브랜드 로고 (`assets/logo-horizontal.png`)
- 기준 이미지: `assets/mascot-master.png`
- 구성: 투명 배경(RGBA PNG), 왼쪽 마스터 마스코트 + 오른쪽 세로 중앙 굵은 둥근 산세리프 `ON동네`(`ON` `#F59E0B`, `동네` `#1E3A8A`). 배경·카드·바닥 그림자·부제 없음.
