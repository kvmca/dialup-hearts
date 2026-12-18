$out = Join-Path $PSScriptRoot '..\inspect.txt'
$data = Join-Path $env:LOCALAPPDATA 'yapfast\Yapfast\data'
& {
  '== processes'; Get-Process yapfast -ErrorAction SilentlyContinue | Select-Object Id,StartTime | Format-Table | Out-String
  '== log tail (theme lines)'
  Get-ChildItem $data -Filter '*.log*' | Select-Object Name,Length,LastWriteTime | Format-Table | Out-String
  Get-Content (Join-Path $data 'yapfast.log') -Tail 400 | Select-String -Pattern 'theme|kvmca|WARN|ERROR' | Select-Object -Last 60 | ForEach-Object { $_.Line }
} *>&1 | Out-File $out -Encoding utf8
