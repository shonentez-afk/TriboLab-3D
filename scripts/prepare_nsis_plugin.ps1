# Reproduce the exact upstream Tauri CLI 2.13.0 plugin cache, with
# the SAME ZIP and per-target DLL SHA256 pins as the tagged bundler source.
# The bundler independently rechecks its cached DLL hashes.
# Never use unverified downloads, never modify the upstream lock/hash.
param([Parameter(Mandatory=$true)][string]$Evidence)
$ErrorActionPreference='Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:RUNNER_OS -ne 'Windows') {
  throw 'This prefetch is restricted to disposable GitHub-hosted Windows CI'
}
$uri='https://github.com/tauri-apps/nsis-tauri-utils/releases/download/nsis_tauri_utils-v0.6.1/nsis_tauri_utils.zip'
$zipHash='83AEDE92017AC290A7F2BD606B01950CAB2C0E88093D5F2DC9D2AE83BD94DB96'
$dllHashes=[ordered]@{
  'x86-unicode'='FC918620B9B0CF5166BF2D341E961C60A10B27161F668225E6BFF41E5371A8B9'
  'x86-ansi'='F4987CF181A1B52DCDCE0FC0CE5E1674BEE9B6D10BDA9BFD69E136B36D517014'
  'amd64-unicode'='5DC24F5CEB783D7E90BFBE62548CFBB059B1CB9AD7618CBDBFA28FA5D3B992D6'
}
$root=Join-Path $env:RUNNER_TEMP ('tribolab-nsis-plugin-'+[guid]::NewGuid().ToString())
$cache=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'tauri/NSIS-plugins/nsis_tauri_utils-0.6.1'
$attempts=@()
$record=[ordered]@{status='failure';version='0.6.1';source=$uri;expected_zip_sha256=$zipHash;expected_dll_sha256=$dllHashes;attempts=@();cache=$cache}
New-Item -ItemType Directory -Force $root,(Split-Path -Parent $Evidence)|Out-Null
try{
  $archive=Join-Path $root 'nsis_tauri_utils.zip'
  $valid=$false
  # Different download implementations; both accept only the pinned bytes.
  for($i=1;$i -le 3;$i++){
    Remove-Item $archive -Force -ErrorAction SilentlyContinue
    $seen=$null
    try{
      if($i -eq 1){
        Invoke-WebRequest -Uri $uri -Headers @{'Cache-Control'='no-cache'} -OutFile $archive -TimeoutSec 60
      }else{
        & curl.exe --fail --location --silent --show-error --connect-timeout 15 --max-time 60 --header 'Cache-Control: no-cache' --output $archive $uri
        if($LASTEXITCODE -ne 0){throw "curl exit $LASTEXITCODE"}
      }
      $seen=(Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash
      $attempts+=@{attempt=$i;sha256=$seen;size=(Get-Item $archive).Length;match=($seen -eq $zipHash)}
      if($seen -eq $zipHash){$valid=$true;break}
    }catch{
      $attempts+=@{attempt=$i;error=$_.Exception.Message;sha256=$seen;match=$false}
    }
    Start-Sleep -Seconds 2
  }
  if(!$valid){throw 'Pinned NSIS plugin ZIP SHA256 could not be verified; refusing to build'}
  $stage=Join-Path $root 'extracted'
  Expand-Archive -LiteralPath $archive -DestinationPath $stage
  foreach($target in $dllHashes.Keys){
    $p=Join-Path $stage "Plugins/$target/nsis_tauri_utils.dll"
    if(!(Test-Path -LiteralPath $p) -or (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -ne $dllHashes[$target]){
      throw "Pinned NSIS DLL mismatch for $target; refusing to build"
    }
  }
  # Stage only the exact three validated files. The Tauri cache checker
  # re-hashes these independently; no integrity gate is bypassed.
  foreach($target in $dllHashes.Keys){
    $dest=Join-Path $cache "Plugins/$target"
    New-Item -ItemType Directory -Force $dest|Out-Null
    Copy-Item -LiteralPath (Join-Path $stage "Plugins/$target/nsis_tauri_utils.dll") -Destination $dest -Force
    if((Get-FileHash -LiteralPath (Join-Path $dest 'nsis_tauri_utils.dll') -Algorithm SHA256).Hash -ne $dllHashes[$target]){throw "Staged NSIS DLL mismatch for $target"}
  }
  $record.status='success'
}finally{
  $record.attempts=$attempts
  $record|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $Evidence -Encoding utf8
  Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue
}
