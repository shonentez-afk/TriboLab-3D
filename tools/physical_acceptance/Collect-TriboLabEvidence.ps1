# Read-only local evidence collector. It never installs, uninstalls, kills,
# changes network/security settings, enables debugging, or uploads anything.
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)]
  [ValidateSet('before-install','after-install','running','after-close','after-restart','after-uninstall')]
  [string]$Stage,
  [Parameter(Mandatory=$true)][string]$OutputDir,
  [Parameter(Mandatory=$true)][string]$InstallDir,
  [string]$InstallerPath,
  [ValidatePattern('^[0-9A-Fa-f]{64}$')][string]$ExpectedSha256,
  [switch]$OfflineDeclared
)
$ErrorActionPreference='Stop'
function FileEvidence([string]$Path) {
  if(!(Test-Path -LiteralPath $Path -PathType Leaf)){return @{present=$false}}
  $f=Get-Item -LiteralPath $Path
  return @{present=$true;file=$f.Name;size_bytes=$f.Length;sha256=(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant();file_version=$f.VersionInfo.FileVersion;product_version=$f.VersionInfo.ProductVersion}
}
$errors=@()
$installer=$null
if($InstallerPath){
  $installer=FileEvidence $InstallerPath
  if(!$installer.present){throw 'Installer file is absent'}
  $installer.expected_sha256=$ExpectedSha256
  $installer.hash_matches=if($ExpectedSha256){$installer.sha256 -eq $ExpectedSha256.ToLowerInvariant()}else{$null}
  if($ExpectedSha256 -and !$installer.hash_matches){throw 'Installer SHA256 mismatch; DO NOT run this installer'}
}elseif($ExpectedSha256){throw 'Specify InstallerPath when verifying its expected SHA256'}
$dir=[IO.Path]::GetFullPath($InstallDir)
$hostExe=Join-Path $dir 'tribolab3d.exe'
$workerExe=Join-Path $dir 'sidecar/tribolab-engine/tribolab-engine.exe'
$guid='{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
$keys=@("HKCU:\Software\Microsoft\EdgeUpdate\Clients\$guid","HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\$guid","HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\$guid")
$runtime=@()
try{
  $runtime=@(foreach($k in $keys){if(Test-Path -LiteralPath $k){$v=(Get-ItemProperty -LiteralPath $k).pv;if($v -match '^\d+\.\d+\.\d+\.\d+$' -and [version]$v -gt [version]'0.0.0.0'){@{scope=if($k.StartsWith('HKCU')){'user'}else{'machine'};version=$v}}}})
}catch{$errors+=@{section='webview2-registry';message='Registry query failed';type=$_.Exception.GetType().Name}}
$os=$null;$cpu=@();$gpu=@();$network=$null;$processes=$null
try{$o=Get-CimInstance Win32_OperatingSystem;$os=@{caption=$o.Caption;version=$o.Version;build=$o.BuildNumber;architecture=$o.OSArchitecture}}catch{$errors+=@{section='os';type=$_.Exception.GetType().Name}}
try{$cpu=@(Get-CimInstance Win32_Processor|ForEach-Object{@{name=$_.Name;cores=$_.NumberOfCores;logical_processors=$_.NumberOfLogicalProcessors}})}catch{$errors+=@{section='cpu';type=$_.Exception.GetType().Name}}
try{$gpu=@(Get-CimInstance Win32_VideoController|ForEach-Object{@{name=$_.Name;driver_version=$_.DriverVersion;driver_date=if($_.DriverDate){([datetime]$_.DriverDate).ToString('yyyy-MM-dd')}else{$null};screen_width=$_.CurrentHorizontalResolution;screen_height=$_.CurrentVerticalResolution}})}catch{$errors+=@{section='gpu';type=$_.Exception.GetType().Name}}
try{
  # No IP, MAC, SSID, profile, computer name, username or adapter name saved.
  $network=@(Get-NetAdapter -Physical -ErrorAction Stop|ForEach-Object{@{status=[string]$_.Status;media_state=[string]$_.MediaConnectionState;link_speed=[string]$_.LinkSpeed}})
}catch{$errors+=@{section='network';type=$_.Exception.GetType().Name}}
try{
  $matches=@(Get-CimInstance Win32_Process -Filter "Name='tribolab3d.exe' OR Name='tribolab-engine.exe'"|ForEach-Object{
    if($_.ExecutablePath -and ($_.ExecutablePath -ieq $hostExe -or $_.ExecutablePath -ieq $workerExe)){@{name=$_.Name;pid=$_.ProcessId;parent_pid=$_.ParentProcessId;path_verified=$true}}
    elseif(!$_.ExecutablePath){@{name=$_.Name;pid=$_.ProcessId;path_verified=$false}}
  })
  $processes=@{verified=@($matches|Where-Object path_verified);unresolved=@($matches|Where-Object {-not $_.path_verified})}
}catch{$errors+=@{section='processes';type=$_.Exception.GetType().Name}}
$python=@(Get-Command python.exe,py.exe -ErrorAction SilentlyContinue|ForEach-Object{@{name=$_.Name;store_alias_hint=([string]$_.Source -like '*\WindowsApps\*')}})
$record=[ordered]@{
  schema='tribolab-physical-evidence/1'
  stage=$Stage
  collected_utc=[DateTime]::UtcNow.ToString('o')
  offline_declared_by_operator=[bool]$OfflineDeclared
  warning='Manual evidence only. Adapter/registry/command queries do not prove air gap, absence of every runtime, successful UI, hardware acceleration or accepted engineering methods.'
  installer=$installer
  installed_host=FileEvidence $hostExe
  installed_worker=FileEvidence $workerExe
  registered_webview2=$runtime
  python_commands_on_path=$python
  os=$os;cpu=$cpu;gpu=$gpu;physical_adapters=$network
  exact_path_processes=$processes
  query_errors=$errors
}
New-Item -ItemType Directory -Force -Path $OutputDir|Out-Null
$out=Join-Path $OutputDir ($Stage+'-'+[DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ')+'.json')
if(Test-Path -LiteralPath $out){throw 'Evidence file already exists'}
$record|ConvertTo-Json -Depth 10|Set-Content -LiteralPath $out -Encoding UTF8
Write-Output "Collected local evidence: $out"
