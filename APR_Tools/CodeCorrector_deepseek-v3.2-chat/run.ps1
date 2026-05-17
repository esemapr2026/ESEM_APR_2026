$ROOT_DIR = $args[0]
if (-not $ROOT_DIR) {
    Write-Host "Usage: powershell -ExecutionPolicy Bypass -File run_simplified.ps1 <ROOT_DIR>"
    exit 1
}

function Normalize($s) {
    if (-not $s) { return "" }

    $s = $s -replace "//.*", ""

    $s = [regex]::Replace($s, "/\*.*?\*/", "", "Singleline")

    $s = $s -replace "\s+", ""

    return $s.Trim()
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

$max_tries = 10

$FixedOutputFile = Join-Path $ROOT_DIR "CodeCorrector Deepseek-V3.2 With_Partial_Bug_Location Bugs Fixed.txt"
$UnFixedOutputFile = Join-Path $ROOT_DIR "CodeCorrector Deepseek-V3.2 With_Partial_Bug_Location Bugs Unfixed.txt"
#"CodeCorrector Deepseek-V3.2 With_Partial_Bug_Location Bugs Fixed Statistics:" | Out-File -FilePath $FixedOutputFile -Encoding utf8
#"CodeCorrector Deepseek-V3.2 With_Partial_Bug_Location Bugs Unfixed Statistics:" | Out-File -FilePath $UnFixedOutputFile -Encoding utf8
$SkipList = Get-Content $UnFixedOutputFile, $FixedOutputFile

foreach ($DATE_DIR in Get-ChildItem -Path $ROOT_DIR -Directory -Filter "arc207") {
    foreach ($TASK_DIR in Get-ChildItem -Path $DATE_DIR.FullName -Directory -Filter "arc207*") {
        foreach ($CODE_DIR in Get-ChildItem -Path $TASK_DIR.FullName -Directory -Filter "*") {
            foreach ($BUG_DIR in Get-ChildItem -Path $CODE_DIR.FullName -Directory -Filter "*") {
                if ($SkipList -contains $BUG_DIR.FullName) {
                    Write-Host "[SKIP] $($BUG_DIR.FullName)"
                    continue
                }
                $TASK_ROOT = $TASK_DIR.FullName
                $CASES_DIR = Join-Path $TASK_ROOT "cases"
                $INCORRECT = Join-Path $BUG_DIR.FullName "incorrect_with_partial_FL.cpp"
                $CORRECT   = Join-Path $BUG_DIR.FullName "correct.cpp"
                $HunkInfo = Join-Path $BUG_DIR.FullName "hunk_info.json"
                $TOOL_DIR = Join-Path $BUG_DIR.FullName "CodeCorrector_Deepseek"
                $BACKGROUND = Join-Path $TASK_ROOT "Readme.txt"                
                $MODE_DIR = Join-Path $TOOL_DIR "with_partial_FL"
                $TRUE_DIR = Join-Path $TOOL_DIR "true_output"
                
                if (Test-Path $TRUE_DIR) {
                    Remove-Item $TRUE_DIR -Recurse -Force
                }

                # filter buggy_line_number > 5 samples
                if (Test-Path $HunkInfo) {
                    try {
                        $json = Get-Content $HunkInfo -Raw | ConvertFrom-Json

                        $buggyLineNumber = $json.buggy_line_number

                        if ($buggyLineNumber -gt 5) {
                            Write-Host "[SKIP] buggy_line_number > 5 ($buggyLineNumber)"
                            continue
                        }
                    }
                    catch {
                        Write-Host "[ERROR] Failed to parse hunk_info.json: $HunkInfo"
                        continue
                    }
                }
                else {
                    Write-Host "[SKIP] Missing hunk_info.json"
                    continue
                }
                
                python run_cpp_cases.py $CORRECT $CASES_DIR --output-dir $TRUE_DIR
                if ($LASTEXITCODE -ne 0) {
                    continue
                }
                

                if (Test-Path $MODE_DIR) {
                    Remove-Item $MODE_DIR -Recurse -Force
                }
                New-Item -ItemType Directory -Path $MODE_DIR | Out-Null

                if (!(Test-Path $INCORRECT) -or !(Test-Path $CORRECT)) {
                    continue
                }

                Write-Host "=============================="
                Write-Host "[BUG] $($BUG_DIR.FullName)"
                Write-Host "=============================="                
                
                
                $TRIES_DIR = Join-Path $MODE_DIR "round_0"
                $OUT_DIR = Join-Path $TRIES_DIR "output"
                $FAIL_FILE = Join-Path $TRIES_DIR "fail_cases_num.txt"
                $RESULT_FILE = Join-Path $TRIES_DIR "result.txt"
                $FEED_BACK = Join-Path $TRIES_DIR "feedback.txt"

                New-Item -ItemType Directory -Force -Path $OUT_DIR | Out-Null

                python run_cpp_cases.py $INCORRECT $CASES_DIR --output-dir $OUT_DIR
                if ($LASTEXITCODE -ne 0) {
                    continue
                }

                python check_out.py --out-dir $OUT_DIR --true-dir $TRUE_DIR --output $FAIL_FILE
                if ($LASTEXITCODE -ne 0) {
                    continue
                }

                python check_if_correct.py --current-fail $FAIL_FILE --output $RESULT_FILE
                if ($LASTEXITCODE -ne 0) {
                    continue
                }

                $result_text = ""
                if (Test-Path $RESULT_FILE) {
                    $result_text = (Get-Content $RESULT_FILE -Raw).Trim()
                }
                if ($result_text -match "correct") {
                    Write-Host "[SKIP] The test cases don't cover the bug (all cases passed)"
                    continue
                }


                python build_feedback.py `
                    --result-file $RESULT_FILE `
                    --fail-list $FAIL_FILE `
                    --cases-dir $CASES_DIR `
                    --out-dir $OUT_DIR `
                    --true-dir $TRUE_DIR `
                    --incorrect-code $INCORRECT `
                    --output $FEED_BACK `
                    --seed 42

                $tries = 1
                while ($tries -le $max_tries) {
                    $TRIES_DIR = Join-Path $MODE_DIR "round_$tries"
                    $FAIL_FILE  = Join-Path $TRIES_DIR "fail_cases_num.txt"
                    $OUT_DIR = Join-Path $TRIES_DIR "output"
                    $RESULT_FILE = Join-Path $TRIES_DIR "result.txt"
                    $DIRECTION = Join-Path $TRIES_DIR "direction.txt"
                    $PATCH = Join-Path $TRIES_DIR "patch.cpp"

                    if (!(Test-Path $TRIES_DIR)) {
                        New-Item -ItemType Directory -Path $TRIES_DIR | Out-Null
                    }

                    if (!(Test-Path $OUT_DIR)) {
                        New-Item -ItemType Directory -Path $OUT_DIR | Out-Null
                    }

                    python LLM4Direction.py `
                        --background $BACKGROUND `
                        --feedback $FEED_BACK `
                        --save-dir $TRIES_DIR `
                        --round-id $tries `
                        --model "deepseek/deepseek-v3.2"


                    python LLM4Repair.py `
                        --background $BACKGROUND `
                        --feedback $FEED_BACK `
                        --direction $DIRECTION `
                        --save-dir $TRIES_DIR `
                        --round-id $tries `
                        --model "deepseek/deepseek-v3.2"

                    $PATCH = Join-Path $TRIES_DIR "patch.cpp"
                    if ($LASTEXITCODE -ne 0 -or !(Test-Path $PATCH)) {
                        break
                    }
                    
                    python run_cpp_cases.py $PATCH $CASES_DIR --output-dir $OUT_DIR
                    if ($LASTEXITCODE -ne 0) {
                        break
                    }

                    python check_out.py --out-dir $OUT_DIR --true-dir $TRUE_DIR --output $FAIL_FILE
                    if ($LASTEXITCODE -ne 0) {
                        break
                    }

                    python check_if_correct.py --current-fail $FAIL_FILE --output $RESULT_FILE
                    if ($LASTEXITCODE -ne 0) {
                        break
                    }

                    $result_text = ""
                    if (Test-Path $RESULT_FILE) {
                        $result_text = (Get-Content $RESULT_FILE -Raw).Trim()
                    }

                    if ($result_text -match "correct") {
                        Add-Content -Path $FixedOutputFile -Value $BUG_DIR.FullName
                        break
                    }
                    elseif($tries -eq $max_tries){
                        Add-Content -Path $UnFixedOutputFile -Value $BUG_DIR.FullName
                    }

                    $FEED_BACK = Join-Path $TRIES_DIR "feedback.txt"
                    python build_feedback.py `
                        --result-file $RESULT_FILE `
                        --fail-list $FAIL_FILE `
                        --cases-dir $CASES_DIR `
                        --out-dir $OUT_DIR `
                        --true-dir $TRUE_DIR `
                        --incorrect-code $PATCH `
                        --output $FEED_BACK `
                        --seed 42

                    if ($LASTEXITCODE -ne 0) {
                        break
                    }
                    $tries += 1
                }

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
