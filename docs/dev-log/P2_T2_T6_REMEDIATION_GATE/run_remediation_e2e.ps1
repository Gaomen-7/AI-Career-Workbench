$ErrorActionPreference = 'Stop'
$repo = 'D:\Project\AI Career Workbench'
$gate = Join-Path $repo 'docs\dev-log\P2_T2_T6_REMEDIATION_GATE'
$apiRoot = Join-Path $repo 'apps\api'
$webRoot = Join-Path $repo 'apps\web'
$py = Join-Path $apiRoot '.venv\Scripts\python.exe'
$node = 'C:\Users\admin\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\node\bin\node.exe'
$chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$base = Join-Path $apiRoot '.pytest_cache\e2e'
if (Test-Path $base) { Remove-Item -Recurse -Force $base -ErrorAction SilentlyContinue }
New-Item -ItemType Directory -Force -Path (Join-Path $base 'workspace'), (Join-Path $base 'uploads') | Out-Null
$env:ACW_E2E_WS = Join-Path $base 'workspace'
$env:ACW_E2E_UPLOADS = Join-Path $base 'uploads'
$api = $null; $next = $null; $chromeProc = $null; $profile = $null
try {
  $apiScript = '"' + (Join-Path $gate 'e2e_server.py') + '"'
  $api = Start-Process -FilePath $py -ArgumentList $apiScript -WorkingDirectory $repo -PassThru -RedirectStandardOutput (Join-Path $gate 'RE_api_server.out.log') -RedirectStandardError (Join-Path $gate 'RE_api_server.err.log') -WindowStyle Hidden
  $ready = $false
  for ($i = 0; $i -lt 80; $i++) {
    try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/api/v1/health' -TimeoutSec 2; if ($r.StatusCode -eq 200) { $ready = $true; break } } catch {}
    Start-Sleep -Milliseconds 500
  }
  if (-not $ready) { throw 'API health never became ready' }
  & $py (Join-Path $gate 'e2e_seed.py') *> (Join-Path $gate 'RE_e2e_stdout.log')
  if ($LASTEXITCODE -ne 0) { throw ('e2e_seed failed with exit ' + $LASTEXITCODE) }
  $ids = Get-Content (Join-Path $gate 'e2e_ids.json') -Raw | ConvertFrom-Json
  $projectId = $ids.project1_id
  $next = Start-Process -FilePath $node -ArgumentList '../../node_modules/next/dist/bin/next','start','-p','3000' -WorkingDirectory $webRoot -PassThru -RedirectStandardOutput (Join-Path $gate 'RE_next_server.out.log') -RedirectStandardError (Join-Path $gate 'RE_next_server.err.log') -WindowStyle Hidden
  $webReady = $false
  for ($i = 0; $i -lt 80; $i++) {
    try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:3000/' -TimeoutSec 2; if ($r.StatusCode -eq 200) { $webReady = $true; break } } catch {}
    Start-Sleep -Milliseconds 500
  }
  if (-not $webReady) { throw 'Next server never became ready' }
  $profile = Join-Path $env:TEMP ('acw-remediation-chrome-' + [guid]::NewGuid().ToString('N'))
  New-Item -ItemType Directory -Force -Path $profile | Out-Null
  $url = 'http://127.0.0.1:3000/?project=' + $projectId + '&tab=projects'
  $chromeArgs = @('--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=9222',('--user-data-dir=' + $profile),'--window-size=1440,1000',$url)
  $chromeProc = Start-Process -FilePath $chrome -ArgumentList $chromeArgs -PassThru -WindowStyle Hidden
  $cdpReady = $false
  for ($i = 0; $i -lt 80; $i++) {
    try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:9222/json/list' -TimeoutSec 2; if ($r.StatusCode -eq 200) { $cdpReady = $true; break } } catch {}
    Start-Sleep -Milliseconds 500
  }
  if (-not $cdpReady) { throw 'Chrome CDP never became ready' }
  Start-Sleep -Seconds 2
  & $node (Join-Path $gate 'ui_e2e_interactions.mjs') *> (Join-Path $gate 'RE_ui_interactions_stdout.log'); $cInt = $LASTEXITCODE
  & $node (Join-Path $gate 'ui_e2e_dom_screens.mjs') *> (Join-Path $gate 'RE_ui_dom_stdout.log'); $cDom = $LASTEXITCODE
  & $node (Join-Path $gate 'ui_e2e_writes.mjs') *> (Join-Path $gate 'RE_ui_writes_stdout.log'); $cWrite = $LASTEXITCODE
  ('DOM=' + $cDom + ' INTERACTIONS=' + $cInt + ' WRITES=' + $cWrite) | Set-Content -Path (Join-Path $gate 'RE_e2e_exit_codes.txt') -Encoding utf8
  if ($cDom -ne 0 -or $cInt -ne 0 -or $cWrite -ne 0) { throw ('UI E2E failed: DOM=' + $cDom + ' INTERACTIONS=' + $cInt + ' WRITES=' + $cWrite) }
  Write-Output ('E2E_OK seed=0 dom=0 interactions=0 writes=0 project=' + $projectId)
}
finally {
  foreach ($p in @($chromeProc, $next, $api)) {
    if ($p -and -not $p.HasExited) {
      try { & taskkill /PID $p.Id /T /F *> $null } catch {}
    }
  }
  if ($profile -and (Test-Path $profile)) { try { Remove-Item -Recurse -Force $profile -ErrorAction SilentlyContinue } catch {} }
}
