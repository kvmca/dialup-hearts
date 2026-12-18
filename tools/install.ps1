# Installs every theme in ..\themes into the local YapFast.
$exe = Join-Path $env:LOCALAPPDATA 'Programs\Yapfast\yapfast.exe'
$root = Join-Path $PSScriptRoot '..\themes'
foreach ($t in Get-ChildItem $root -Directory) {
    Write-Host "== $($t.Name)"
    & $exe theme install $t.FullName
}
Write-Host ''
Write-Host 'Store now has:'
Get-ChildItem (Join-Path $env:LOCALAPPDATA 'yapfast\Yapfast\data\themes\store') -Directory | Measure-Object | Select-Object -ExpandProperty Count
