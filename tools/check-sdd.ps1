#Requires -Version 7
# Smoke test for Spec Kit only. No project files or feature pointers are written.
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    $settings = Get-Content .specify/integration.json -Raw -Encoding utf8 | ConvertFrom-Json
    if ($env:SPECIFY_INIT_DIR -and (Resolve-Path $env:SPECIFY_INIT_DIR).Path -ne (Get-Location).Path) {
        throw 'SPECIFY_INIT_DIR가 다른 저장소를 가리킵니다.'
    }
    & specify integration status
    if ($LASTEXITCODE -ne 0) { throw 'Spec Kit 설치 상태를 확인하세요.' }
    foreach ($key in 'codex','claude') {
        if ($key -notin $settings.installed_integrations) { throw "연동 누락 $key" }
    }
    foreach ($dir in '.agents/skills','.claude/skills') {
        foreach ($name in 'constitution','specify','clarify','plan','checklist','tasks','analyze','implement','converge') {
            if (!(Test-Path -LiteralPath "$dir/speckit-$name/SKILL.md" -PathType Leaf)) { throw "$dir/$name 누락" }
        }
    }
    foreach ($name in 'constitution','spec','plan','tasks','checklist') {
        $resolved = & ./.specify/scripts/powershell/resolve-template.ps1 "$name-template" -Json | ConvertFrom-Json
        if ([string]::IsNullOrWhiteSpace($resolved.TEMPLATE_CONTENT)) { throw "템플릿 누락 $name" }
    }
    $constitution = Get-Content .specify/memory/constitution.md -Raw -Encoding utf8
    if ($constitution -notmatch '# ON동네 Constitution' -or $constitution -match '\[[A-Z_]+\]') {
        throw '프로젝트 헌법의 미치환 항목을 확인하세요.'
    }
    if (Test-Path -LiteralPath 'tools/check_lock.py' -PathType Leaf) {
        $pyCmd = if (Get-Command python -ErrorAction SilentlyContinue) { 'python' } else { 'python3' }
        & $pyCmd tools/check_lock.py
        if ($LASTEXITCODE -ne 0) { throw '합의 잠금(artifact-lock.json) 린트에 실패했습니다.' }
    }
    Write-Output "Spec Kit $($settings.version) · 스킬 경로 2곳 · 템플릿 5개 · 헌법 형식 확인"
    Write-Output '기능 명세 정합성, API 호출 및 구현 검증은 별도입니다.'
} finally {
    Pop-Location
}
