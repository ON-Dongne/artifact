# ON동네 명세 작업

- 여기는 GitLab 03_team의 artifact다. [SDD.md](SDD.md)와 [헌법](.specify/memory/constitution.md)을 먼저 읽는다. 구현 시 ../frontend와 ../backend의 브랜치 및 작업 지침을 별도로 확인한다.
- 브랜드 컬러(딥 네이비 `#1E3A8A` + 웜 앰버 `#FFB703`)와 마스코트 스펙·이미지 생성 프롬프트는 [02_design/brand-mascot.md](02_design/brand-mascot.md)와 [assets/mascot-master.png](assets/mascot-master.png)를 기준으로 따른다. 합의 없이 바뀌면 안 되는 핵심 기준 문서·버전·에셋은 [artifact-lock.json](artifact-lock.json)으로 잠겨 있으므로, 관련 작업·커밋 전에는 `ondongne-lock` 스킬과 `python tools/check_lock.py`를 따른다.
- 활성 명세는 specs/ 아래에서만 읽는다. reference/initial-drafts는 과거 검토 자료다. 예전 작업의 번호·배정·API 계약을 현재 명세로 추론하지 않는다.
- Notion의 행사 통제 MOCK은 제외한다. 01_plan, 02_design, 03_schedule과 frontend/CLAUDE.md에 남아 있는 격자 배정 가정은 최신 시나리오와 대조한다. 실데이터 수집은 필수다.
- 한 기능은 한 사람이 화면과 서버, 테스트를 맡고 나머지 한 사람이 검증한다. 검토 전에 승인이나 구현 완료를 기록하지 않는다. 사용자 요청 없이 커밋·병합·푸시·외부 이슈 생성을 하지 않는다.
- 상대방이 올린 MR·최신 변경을 확인·인수인계받거나 새 MR을 올릴 때는 `handoff` 스킬(`/handoff` 또는 "올라온 거 있어?")을 따른다.
