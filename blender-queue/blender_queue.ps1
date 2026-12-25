# SPDX-License-Identifier: MIT
# One Blender render queue for the whole machine. PowerShell 7, Windows.
# Submitting only writes a small ticket file; a single hidden runner starts Blender when a slot
# and enough free memory are available. A job that is too big right now lets smaller ones pass.
#
#   pwsh -File blender_queue.ps1 -P script.py -GB 1.5 [-Blend scene.blend] [-Rest 'args for the script'] [-NoWait]
#   pwsh -File blender_queue.ps1 -Wait id,id
#
#   -GB      roughly how much memory this job needs; it starts when free memory >= ReserveGB + GB
#   -NoWait  return at once. Later <id>.done holds the exit code and <id>.log the output
#   -Wait    wait for tickets submitted earlier
#   -Config  settings file (default: config.json next to this script, see config.example.json)
# To cancel a job that has not started, delete its <id>.ticket file.
param([string]$P = '', [string]$Blend = '', [double]$GB = 0, [string]$Rest = '', [int]$Threads = 0, [switch]$NoWait, [string[]]$Wait = @(), [string]$Config = "$PSScriptRoot/config.json", [switch]$Runner)
$ErrorActionPreference = 'Stop'; [Console]::OutputEncoding = [Text.Encoding]::UTF8
if (-not (Test-Path $Config)) { "Settings file not found: $Config (copy config.example.json to config.json and edit it)"; exit 2 }
$Config = (Resolve-Path $Config).Path; $cfg = Get-Content $Config -Raw -Encoding utf8 | ConvertFrom-Json
$q = $cfg.QueueDir; New-Item -ItemType Directory -Force $q | Out-Null; $q = (Resolve-Path $q).Path
function Enter-Lock($m, [int]$ms) { try { $m.WaitOne($ms) } catch [Threading.AbandonedMutexException] { $true } }
$one = [Threading.Mutex]::new($false, 'Global\blender_queue_' + ($q.ToLowerInvariant() -replace '\W', '_')) # one runner per queue folder

if ($Runner) {
  if (-not (Enter-Lock $one 0)) { exit } # a runner is already working
  Get-ChildItem $q -File | Where-Object { $_.Name -match '^\d{13}_\d+_' -and $_.LastWriteTime -lt (Get-Date).AddDays(-2) } | Remove-Item -Confirm:$false -ErrorAction Ignore # our own files older than two days
  Get-ChildItem $q -Filter *.run | Where-Object Name -match '^\d{13}_\d+_' | ForEach-Object { Set-Content ($_.FullName -replace '\.run$', '.done') 'interrupted, submit again'; Remove-Item $_.FullName -Confirm:$false }
  $on = @(); $idle = 0
  while ($idle -lt 20) { # leaves after about a minute without work
    foreach ($r in @($on | Where-Object { $_.b.HasExited })) { Set-Content "$q/$($r.id).done" $r.b.ExitCode; Remove-Item "$q/$($r.id).run" -Confirm:$false; $on = @($on | Where-Object id -ne $r.id) }
    $free = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB; $all = @(Get-ChildItem $q -Filter *.ticket | Sort-Object Name)
    $idle = if ($all -or $on) { 0 } else { $idle + 1 }
    $job = $all | Where-Object { [double](($_.BaseName -split '_')[2]) -le $free - $cfg.ReserveGB } | Select-Object -First 1 # third part of the name = GB needed
    if ($job -and $on.Count -lt $cfg.MaxParallel) {
      $id = $job.BaseName; $j = Get-Content $job.FullName -Raw -Encoding utf8 | ConvertFrom-Json; Move-Item $job.FullName "$q/$id.run"
      $a = @('-b') + @(if ($j.Blend) { "`"$($j.Blend)`"" }) + @('-t', $j.Threads, '--factory-startup', '--python-exit-code', '7') + @(if ($cfg.CyclesDevice) { '--python-expr', "`"import _cycles; _cycles.set_device_override('$($cfg.CyclesDevice)')`"" }) + @('-P', "`"$($j.P)`"") + @(if ($j.Rest) { '--'; $j.Rest })
      $b = Start-Process $cfg.BlenderExe -ArgumentList $a -WorkingDirectory $j.Dir -WindowStyle Hidden -PassThru -RedirectStandardOutput "$q/$id.log" -RedirectStandardError "$q/$id.err"; $null = $b.Handle
      $on += [pscustomobject]@{ id = $id; b = $b }; [void]$b.WaitForExit($cfg.SettleSeconds * 1000) # let it take its memory before looking at the next job
    }
    Start-Sleep 3
  }
  $one.ReleaseMutex(); exit
}

function Start-Runner { if (Enter-Lock $one 0) { $one.ReleaseMutex(); Start-Process pwsh -WindowStyle Hidden -ArgumentList '-NoProfile', '-File', "`"$PSCommandPath`"", '-Runner', '-Config', "`"$Config`"" } }
if (-not $Wait) {
  if (-not $P -or $GB -le 0) { 'Usage: blender_queue.ps1 -P script.py -GB 1.5 [-Blend scene.blend] [-Rest "..."] [-NoWait]'; exit 2 }
  if (-not (Get-Command $cfg.BlenderExe -ErrorAction Ignore)) { "BlenderExe not found: $($cfg.BlenderExe) (check $Config)"; exit 2 }
  $id = "$(Get-Date -Format MMddHHmmssfff)_${PID}_$GB"
  [ordered]@{ P = (Resolve-Path $P).Path; Blend = $(if ($Blend) { (Resolve-Path $Blend).Path } else { '' }); Rest = $Rest; Threads = $Threads; Dir = (Get-Location).Path } | ConvertTo-Json | Set-Content "$q/$id.tmp" -Encoding utf8; Move-Item "$q/$id.tmp" "$q/$id.ticket"
  Start-Runner; "Ticket $id, output in $(Join-Path $q "$id.log")"; if ($NoWait) { exit 0 }; $Wait = @($id)
}
$Wait = @($Wait -split ',' | Where-Object { $_ }); $code = 0
foreach ($id in $Wait) {
  $n = 0; while (-not (Test-Path "$q/$id.done")) { if ($n++ % 6 -eq 0) { Start-Runner; [Diagnostics.Process]::GetCurrentProcess().MaxWorkingSet = [IntPtr]10MB }; Start-Sleep 5 } # give memory back while waiting
  $c = Get-Content "$q/$id.done"; Get-Content "$q/$id.log", "$q/$id.err" -Encoding utf8 -Tail 40 -ErrorAction Ignore; "$id finished, exit code $c"; if ($c -ne '0') { $code = if ($c -match '^-?\d+$') { [int]$c } else { 1 } }
}
exit $code
