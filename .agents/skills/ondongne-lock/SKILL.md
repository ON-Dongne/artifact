---
name: ondongne-lock
description: >-
  ON동네 artifact 저장소의 합의 잠금 파일(artifact-lock.json) 검증 및 변경 절차를 다룬다.
  헌법(constitution.md), SDD.md, feature-split.md, brand-mascot.md, integration.json,
  브랜드 이미지(mascot-master.png, pwa-icon.png, logo-horizontal.png)를 수정하거나
  artifact에서 커밋·MR을 만들기 전, 또는 브랜드 파생 이미지를 생성할 때 트리거한다.
---

# ON동네 합의 잠금(`artifact-lock.json`) 작업 규칙

`artifact-lock.json`은 두 사람(장민주·추창우)의 합의 없이 바뀌면 안 되는 핵심 기준 문서·버전·브랜드 에셋을 SHA-256으로 감시하는 락 파일이다.

## 절대 규칙

1. **사용자 명시적 합의 없이 `python tools/check_lock.py --update`를 실행하지 않는다.**
   - 커밋이나 검사 중 `check_lock.py`가 실패했을 때, 에러를 없애려고 스스로 `--update`를 돌려 잠금을 풀지 않는다.
   - 실패한 파일과 `reason`을 사용자에게 그대로 보고하고, 의도한 합의 변경인지 먼저 확인한다.
2. **커밋·MR 전 반드시 검증한다.**
   ```bash
   python tools/check_lock.py
   ```
   - 통과(`[OK]`)를 확인한 뒤에만 커밋·푸시한다.
3. **합의된 변경 절차** (사용자가 잠긴 파일 수정을 명시적으로 승인한 경우에만):
   1. 대상 파일 수정 (헌법·Spec Kit 버전이 바뀌면 해당 버전 표기도 함께 수정)
   2. `python tools/check_lock.py --update` 실행해 `artifact-lock.json` 갱신
   3. `python tools/check_lock.py` 재실행으로 통과 확인
   4. `master` 직접 푸시 대신 브랜치 MR로 올리고, MR 설명에 **잠긴 파일 변경 사유와 합의 내용**을 명시한다(`artifact-lock.json` diff로 리뷰어가 변경을 즉시 확인할 수 있게 한다).
4. **브랜드·마스코트 파생 에셋 생성 시**:
   - 반드시 `02_design/brand-mascot.md`의 컬러·스펙·프롬프트 규칙을 읽고 `assets/mascot-master.png`를 기준 이미지로 사용한다.
   - 잠긴 원본 파일(`mascot-master.png`, `pwa-icon.png`, `logo-horizontal.png`)을 덮어쓰지 않고 새 파일명으로 생성한다.

## 락 대상 외 파일

`specs/*`(명세·plan·tasks 체크), `01_plan/specify-drafts.md`, `README.md`, `AGENTS.md`, `tools/*` 등은 활성 작업 파일이므로 락 대상이 아니다. 단, 커밋 전 `python tools/check_lock.py`로 잠긴 파일이 실수로 건드려지지 않았는지는 확인한다.
