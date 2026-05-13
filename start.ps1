Set-Location -LiteralPath $PSScriptRoot
if (Get-Command py -ErrorAction SilentlyContinue) {
  py -3 .\start.py
} else {
  python .\start.py
}

