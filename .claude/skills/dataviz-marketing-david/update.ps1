<#
 dataviz-marketing-david 업데이트 (Windows PowerShell) — 저장소의 최신 버전을 받아 스킬 폴더를 교체한다.

   .\update.ps1                 # 전역 스킬(%USERPROFILE%\.claude\skills\dataviz-marketing-david)을 최신으로 교체
   .\update.ps1 -Check          # 버전만 비교하고 바꾸지 않음
   .\update.ps1 -Target C:\내프로젝트\.claude\skills\dataviz-marketing-david
   .\update.ps1 -Ref 브랜치명 -Repo URL또는경로

 기존 폴더는 삭제하지 않고 %USERPROFILE%\.claude\skill-backups\ 로 옮긴다(스킬 폴더 안에 두면 같은 스킬이 두 번 로드됨).
 내 스펙(JSON)·결과물은 스킬 폴더 밖에 두세요. 폴더가 통째로 교체됩니다.
 실행 정책 오류가 나면:  powershell -ExecutionPolicy Bypass -File .\update.ps1
#>
param(
  [switch]$Check,
  [string]$Ref = "main",
  [string]$Target = (Join-Path $env:USERPROFILE ".claude\skills\dataviz-marketing-david"),
  [string]$Repo = $(if ($env:DVM_REPO) { $env:DVM_REPO } else { "https://github.com/david-k1080/test_260623.git" })
)

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Write-Host "git이 필요합니다. 설치 후 다시 실행하세요."; exit 1 }
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("dvm-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
  Write-Host "받는 중: $Repo ($Ref)"
  & git clone --quiet --depth 1 --branch $Ref $Repo (Join-Path $tmp "repo") 2>$null
  if ($LASTEXITCODE -ne 0) { Write-Host "저장소를 받지 못했습니다. 주소·브랜치·네트워크(또는 GitHub 로그인)를 확인하세요."; exit 1 }
  $src = Join-Path $tmp "repo\.claude\skills\dataviz-marketing-david"
  if (-not (Test-Path (Join-Path $src "SKILL.md"))) { Write-Host "저장소에서 스킬 폴더(.claude\skills\dataviz-marketing-david)를 찾지 못했습니다."; exit 1 }

  $new = "unknown"; $verNew = Join-Path $src "VERSION"; if (Test-Path $verNew) { $new = (Get-Content $verNew -Raw).Trim() }
  $old = "없음";    $verOld = Join-Path $Target "VERSION"; if (Test-Path $verOld) { $old = (Get-Content $verOld -Raw).Trim() }
  $rev = (& git -C (Join-Path $tmp "repo") rev-parse --short HEAD).Trim()
  Write-Host "설치된 버전: $old  ->  최신 버전: $new (커밋 $rev)"

  # 옛 이름(dataviz-marketing) 폴더가 남아 있으면 같은 스킬이 두 번 로드되므로 백업으로 옮긴다
  $legacy = Join-Path (Split-Path $Target -Parent) "dataviz-marketing"
  if (((Split-Path $Target -Leaf) -eq "dataviz-marketing-david") -and (Test-Path (Join-Path $legacy "SKILL.md"))) {
    if ($Check) { Write-Host "옛 이름 폴더가 있습니다: $legacy - 적용하면 백업으로 옮겨 같은 스킬이 두 번 로드되지 않게 합니다." }
    else {
      $bk2 = Join-Path $env:USERPROFILE ".claude\skill-backups"; New-Item -ItemType Directory -Force -Path $bk2 | Out-Null
      $ldest = Join-Path $bk2 ("dataviz-marketing-legacy-" + (Get-Date -Format "yyyyMMdd-HHmmss")); Move-Item -Path $legacy -Destination $ldest
      Write-Host "옛 이름 폴더를 백업했습니다: $ldest"
    }
  }

  if (($old -eq $new) -and ($new -ne "unknown")) { Write-Host "이미 최신입니다."; exit 0 }
  if ($Check) { Write-Host "업데이트가 있습니다. -Check 없이 다시 실행하면 적용됩니다."; exit 0 }

  if (Test-Path $Target) {
    $bk = Join-Path $env:USERPROFILE ".claude\skill-backups"; New-Item -ItemType Directory -Force -Path $bk | Out-Null
    $safe = ($old -replace '[^0-9A-Za-z.]', '_'); $dest = Join-Path $bk ("dataviz-marketing-david-$safe-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
    Move-Item -Path $Target -Destination $dest
    Write-Host "기존 폴더를 백업했습니다: $dest"
  }
  New-Item -ItemType Directory -Force -Path (Split-Path $Target -Parent) | Out-Null
  Copy-Item -Recurse -Path $src -Destination $Target
  Write-Host "업데이트 완료: $new -> $Target"
  Write-Host "Claude Code 창을 새로 시작해야 반영됩니다 (스킬은 세션 시작 때 읽힙니다)."
}
finally {
  Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}
