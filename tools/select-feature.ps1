#Requires -Version 7
param([Parameter(Mandatory)][ValidatePattern('^[0-9]{3,}$')][string]$Number)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
if ($env:SPECIFY_FEATURE_DIRECTORY -or $env:SPECIFY_INIT_DIR -or $env:SPECIFY_FEATURE_NO_PERSIST -or $env:SPECIFY_FEATURE) {
    throw 'Spec Kit 환경 변수가 우선합니다. 별도 셸을 사용하거나 기존 설정을 확인하세요.'
}
$dirs = @(Get-ChildItem (Join-Path $root 'specs') -Directory -Filter "$Number-*")
if ($dirs.Count -ne 1 -or !(Test-Path (Join-Path $dirs[0].FullName 'spec.md'))) {
    throw "기능 $Number 에 대응하는 단일 명세가 필요합니다."
}
. (Join-Path $root '.specify/scripts/powershell/common.ps1')
Save-FeatureJson -RepoRoot $root -FeatureDirectory "specs/$($dirs[0].Name)"
Write-Output "선택한 기능 $($dirs[0].Name) · Git 브랜치는 그대로입니다."
