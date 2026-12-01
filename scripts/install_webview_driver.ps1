# CI only: Microsoft-documented runtime detection and matching driver.
param([Parameter(Mandatory=$true)][string]$OutputDir,[Parameter(Mandatory=$true)][string]$Evidence)
$ErrorActionPreference='Stop'
if ($env:GITHUB_ACTIONS -ne 'true') { throw 'CI only' }
$guid='{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
$keys=@("HKCU:\Software\Microsoft\EdgeUpdate\Clients\$guid","HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\$guid","HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\$guid")
$versions=@(foreach($k in $keys){if(Test-Path $k){$v=(Get-ItemProperty $k -ErrorAction Stop).pv;if($v -match '^\d+\.\d+\.\d+\.\d+$' -and [version]$v -gt [version]'0.0.0.0'){$v}}})
if (!$versions.Count) {throw 'WebView2 runtime registry version not found'}
$runtime=$versions[0]
if (@($versions | Select-Object -Unique).Count -gt 1) {throw "Ambiguous per-user/machine WebView2 versions: $versions"}
$prefix=($runtime -split '\.')[0..2] -join '.'
New-Item -ItemType Directory -Force $OutputDir | Out-Null
$zip=Join-Path $OutputDir 'driver.zip'
$urls=@("https://msedgedriver.microsoft.com/$runtime/edgedriver_win64.zip","https://msedgewebdriverstorage.blob.core.windows.net/edgewebdriver/$runtime/edgedriver_win64.zip")
$downloaded=$false
foreach($url in $urls){
  try{Invoke-WebRequest -Uri $url -OutFile $zip -TimeoutSec 90; $downloaded=$true;break}
  catch{Write-Warning ("Driver download failed at "+$url+": "+$_.Exception.Message);Remove-Item $zip -Force -ErrorAction SilentlyContinue}
}
if(!$downloaded){
  $major=($runtime -split '\.')[0]
  $fallback=(Invoke-WebRequest -Uri ("https://msedgewebdriverstorage.blob.core.windows.net/edgewebdriver/LATEST_RELEASE_"+$major+"_WINDOWS") -TimeoutSec 30).Content.Trim()
  if($fallback -notmatch '^\d+\.\d+\.\d+\.\d+$' -or (($fallback -split '\.')[0..2] -join '.') -ne $prefix){throw "No compatible driver for runtime $runtime; candidate $fallback"}
  $url="https://msedgedriver.microsoft.com/$fallback/edgedriver_win64.zip"
  Invoke-WebRequest -Uri $url -OutFile $zip -TimeoutSec 90
}
Expand-Archive $zip -DestinationPath $OutputDir -Force
$driver=Join-Path $OutputDir 'msedgedriver.exe'
if(!(Test-Path $driver)){throw 'Driver binary missing'}
$sig=Get-AuthenticodeSignature $driver
if($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Microsoft Corporation'){throw "Driver signature invalid: $($sig.Status)"}
$line=(& $driver --version | Out-String).Trim()
if($LASTEXITCODE -ne 0 -or $line -notmatch '(\d+\.\d+\.\d+\.\d+)'){throw "Driver version not returned: $line"}
$actual=$Matches[1]
if((($actual -split '\.')[0..2] -join '.') -ne $prefix){throw "Driver/runtime mismatch: $actual / $runtime"}
@{runtime=$runtime; driver=$actual; source=$url; sha256=(Get-FileHash $driver -Algorithm SHA256).Hash.ToLowerInvariant(); signature=$sig.Status.ToString(); signer=$sig.SignerCertificate.Subject} | ConvertTo-Json | Set-Content $Evidence -Encoding utf8
"TRIBOLAB_EDGE_DRIVER=$driver" | Out-File $env:GITHUB_ENV -Append -Encoding utf8
