$ROOT_DIR = $args[0]

if (-not $ROOT_DIR) {
    Write-Host "Usage: powershell -ExecutionPolicy Bypass -File run_simplified.ps1 <ROOT_DIR>"
    exit 1
}


$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir


foreach ($DATE_DIR in Get-ChildItem -Path $ROOT_DIR -Directory -Filter "arc207*") {
    foreach ($TASK_DIR in Get-ChildItem -Path $DATE_DIR.FullName -Directory -Filter "arc207*") {
        foreach ($CODE_DIR in Get-ChildItem -Path $TASK_DIR.FullName -Directory -Filter "*") {
            foreach ($BUG_DIR in Get-ChildItem -Path $CODE_DIR.FullName -Directory -Filter "*") {
                Get-ChildItem -Path $BUG_DIR.FullName -Recurse -Directory -Include output,true_output |
                ForEach-Object {
                    Get-ChildItem -Path $_.FullName -Recurse -File -Filter *.txt |
                    ForEach-Object {
                        Remove-Item $_.FullName -Force
                    }
                }
            }

        }
    }
}
