# Windows PowerShell: syncs the canonical skill into Claude, Gemini CLI, Antigravity, and Gemini Config skill folders.
# Usage:  .\install.ps1
$src = Join-Path $PSScriptRoot ".claude\skills\meanwhile-mayank-style-reels"
$targets = @(
  "$HOME\.claude\skills",
  "$HOME\.gemini\skills",
  "$HOME\.gemini\antigravity\skills",
  "$HOME\.gemini\config\skills"
)
foreach ($t in $targets) {
  New-Item -ItemType Directory -Force -Path $t | Out-Null
  $dst = Join-Path $t "meanwhile-mayank-style-reels"
  if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
  Copy-Item -Recurse $src $dst
  $pycache = Join-Path $dst "scripts\__pycache__"
  if (Test-Path $pycache) { Remove-Item -Recurse -Force $pycache }
  Write-Host "installed -> $dst"
}
Write-Host "All 4 global skill folders updated! Verify setup on native Windows:"
Write-Host "  python `"$HOME\.gemini\config\skills\meanwhile-mayank-style-reels\scripts\win_pipeline.py`" check"
