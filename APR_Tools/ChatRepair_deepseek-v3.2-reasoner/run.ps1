$ROOT_DIR = $args[0]

if (-not $ROOT_DIR) {
    Write-Host "Usage: powershell -ExecutionPolicy Bypass -File run_simplified.ps1 <ROOT_DIR>"
    exit 1
}

function Normalize($s) {
    if (-not $s) { return "" }

    # delete // comment
    $s = $s -replace "//.*", ""

    # delete /* */ comment（line-level）
    $s = [regex]::Replace($s, "/\*.*?\*/", "", "Singleline")

    $s = $s -replace "\s+", ""

    return $s.Trim()
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

$max_tries = 3
$max_conversation_number = 3

$RepairFile_Fixed_original = Join-Path $ROOT_DIR "ChatRepair Deepseek WithBL Bugs Fixed.txt"
$RepairFile_expensive = Join-Path $ROOT_DIR "RepairList_Expensive_LLMs_With_BL.txt"
$RepairList = Get-Content $RepairFile_expensive


$FixedOutputFile = Join-Path $ROOT_DIR "ChatRepair Deepseek_V3.2-reasoner WithBL Bugs Fixed.txt"
$UnFixedOutputFile = Join-Path $ROOT_DIR "ChatRepair Deepseek_V3.2-reasoner WithBL Bugs Unfixed.txt"
#"ChatRepair Deepseek_V3.2-reasoner WithBL Bugs Fixed Statistics:" | Out-File -FilePath $FixedOutputFile -Encoding utf8
#ChatRepair Deepseek_V3.2-reasoner WithBL Bugs Unfixed Statistics:" | Out-File -FilePath $UnFixedOutputFile -Encoding utf8
$SkipList = Get-Content $UnFixedOutputFile, $FixedOutputFile, $RepairFile_Fixed_original

foreach ($DATE_DIR in Get-ChildItem -Path $ROOT_DIR -Directory -Filter "arc207*") {
    foreach ($TASK_DIR in Get-ChildItem -Path $DATE_DIR.FullName -Directory -Filter "arc*") {
        foreach ($CODE_DIR in Get-ChildItem -Path $TASK_DIR.FullName -Directory) {
            foreach ($BUG_DIR in Get-ChildItem -Path $CODE_DIR.FullName -Directory -Filter "bug*") {
                if ($RepairList -notcontains $BUG_DIR.FullName -or $SkipList -contains $BUG_DIR.FullName) {
                    Write-Host "[SKIP] $($BUG_DIR.FullName)"
                    continue
                }
                $INCORRECT = Join-Path $BUG_DIR.FullName "incorrect_with_FL.cpp"
                $CORRECT   = Join-Path $BUG_DIR.FullName "correct.cpp"
                $HunkInfo = Join-Path $BUG_DIR.FullName "hunk_info.json"
                $TOOL_DIR = Join-Path $BUG_DIR.FullName "ChatRepair_Deepseek_V3.2-reasoner"
                $MODE_DIR = Join-Path $TOOL_DIR "With_Bug_Location"
                $TRUE_DIR = Join-Path $TOOL_DIR "true_output"
                $TASK_ROOT = $TASK_DIR.FullName
                $CASES_DIR = Join-Path $TASK_ROOT "cases"
                $BACKGROUND = Join-Path $TASK_ROOT "Readme.txt"
                $pPatch = @()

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
                
                if (!(Test-Path $INCORRECT) -or !(Test-Path $CORRECT)) {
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

                Write-Host "=============================="
                Write-Host "[BUG] $($BUG_DIR.FullName)"
                Write-Host "=============================="

                $tries = 0
                $n = 1
                while ($tries -lt $max_tries -and $pPatch.Count -eq 0) {
                    $TRY_DIR = Join-Path $MODE_DIR "$n"
                    $ROUND_DIR = Join-Path $TRY_DIR "conversation_0"
                    $con_round = 1
                    $OUT_DIR = Join-Path $ROUND_DIR "output"
                    $FAIL_FILE = Join-Path $ROUND_DIR "fail_cases_num.txt"
                    $ORIG_FILE = Join-Path $ROUND_DIR "original_fail_cases_num.txt"
                    $RESULT_FILE = Join-Path $ROUND_DIR "result.txt"
                    $FEED_BACK = Join-Path $TRY_DIR "feedback.txt"

                    New-Item -ItemType Directory -Force -Path $OUT_DIR | Out-Null
                    if (!(Test-Path $ORIG_FILE)) {
                        New-Item -ItemType File -Path $ORIG_FILE | Out-Null
                    }

                    python run_cpp_cases.py $INCORRECT $CASES_DIR --output-dir $OUT_DIR
                    if ($LASTEXITCODE -ne 0) {
                        $tries += 1
                        continue
                    }

                    python check_out.py --out-dir $OUT_DIR --true-dir $TRUE_DIR --output $FAIL_FILE
                    if ($LASTEXITCODE -ne 0) {
                        $tries += 1
                        continue
                    }

                    python check_if_correct.py --previous-fail $ORIG_FILE --current-fail $FAIL_FILE --output $RESULT_FILE
                    if ($LASTEXITCODE -ne 0) {
                        $tries += 1
                        continue
                    }
                    $result_text = ""
                    if (Test-Path $RESULT_FILE) {
                        $result_text = (Get-Content $RESULT_FILE -Raw).Trim()
                    }
                    if ($result_text -match "correct") {
                        Write-Host "[SKIP] The test cases don't cover the bug (all cases passed)"
                        break
                    }

                    python build_feedback.py `
                        --input $FEED_BACK `
                        --result-file $RESULT_FILE `
                        --fail-list $FAIL_FILE `
                        --cases-dir $CASES_DIR `
                        --out-dir $OUT_DIR `
                        --true-dir $TRUE_DIR `
                        --incorrect-code $INCORRECT `
                        --output $FEED_BACK `
                        --seed 42

                    if ($LASTEXITCODE -ne 0) {
                        $tries += 1
                        continue
                    }

                    while ($con_round -le $max_conversation_number -and $tries -lt $max_tries) {
                        $ROUND_DIR = Join-Path $TRY_DIR "conversation_$con_round"
                        $PREV_FAIL_FILE = $FAIL_FILE
                        $FAIL_FILE  = Join-Path $ROUND_DIR "fail_cases_num.txt"
                        $OUT_DIR = Join-Path $ROUND_DIR "output"
                        $RESULT_FILE = Join-Path $ROUND_DIR "result.txt"

                        if (!(Test-Path $ROUND_DIR)) {
                            New-Item -ItemType Directory -Path $ROUND_DIR | Out-Null
                        }

                        if (!(Test-Path $OUT_DIR)) {
                            New-Item -ItemType Directory -Path $OUT_DIR | Out-Null
                        }

                        python LLMs_APR.py `
                            --background $BACKGROUND `
                            --feedback $FEED_BACK `
                            --save-dir $ROUND_DIR `
                            --round-id $con_round `
                            --model "deepseek/deepseek-v3.2"

                        $PATCH = Join-Path $ROUND_DIR "patch.cpp"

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

                        python check_if_correct.py --previous-fail $PREV_FAIL_FILE --current-fail $FAIL_FILE --output $RESULT_FILE
                        if ($LASTEXITCODE -ne 0) {
                            break
                        }

                        $result_text = ""
                        if (Test-Path $RESULT_FILE) {
                            $result_text = (Get-Content $RESULT_FILE -Raw).Trim()
                        }

                        if ($result_text -match "correct") {
                            Write-Host "Bug fixed in conversation $con_round"
                            Add-Content -Path $FixedOutputFile -Value $BUG_DIR.FullName
                            $tries += 1
                            $pPatch += $PATCH
                            break
                        }

                        python build_feedback.py `
                            --input $FEED_BACK `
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
                        $con_round += 1
                        $tries += 1
                    }
                    $n += 1
                }

                if ($pPatch.Count -gt 0) {
                    continue
                    $FEED_BACK = Join-Path $TRY_DIR "additional_feedback.txt"
                    Add-Content -Path $FEED_BACK -Value "These are correct patches. Please generate more patches based on these patches." -Encoding UTF8
                    Add-Content -Path $FEED_BACK -Value "" -Encoding UTF8   # 空行
                    Add-Content -Path $FEED_BACK -Value "CORRECT PATCH:" -Encoding UTF8
                    $patchContent = Get-Content ($pPATCH[-1]) -Raw
                    Add-Content -Path $FEED_BACK -Value $patchContent -Encoding UTF8
                    $extra_patch = 1              
                    while ($tries -lt $max_tries){
                        $EXTRA_PATCH_ROUND = Join-Path $TRY_DIR "extra_patch_$extra_patch"
                        $RESULT_FILE = Join-Path $EXTRA_PATCH_ROUND "result.txt"
                        $FAIL_FILE  = Join-Path $EXTRA_PATCH_ROUND "fail_cases_num.txt"
                        $OUT_DIR = Join-Path $EXTRA_PATCH_ROUND "output"
                        python LLMs_APR.py `
                            --background $BACKGROUND `
                            --feedback $FEED_BACK `
                            --save-dir $EXTRA_PATCH_ROUND `
                            --round-id $extra_patch `
                            --model "deepseek/deepseek-v3.2"
                        $PATCH = Join-Path $EXTRA_PATCH_ROUND "patch.cpp"
                        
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

                        # Check if the new patch is correct
                        python check_if_correct.py --previous-fail $PREV_FAIL_FILE --current-fail $FAIL_FILE --output $RESULT_FILE
                        if ($LASTEXITCODE -ne 0) {
                            break
                        }
                        $result_text = ""
                        if (Test-Path $RESULT_FILE) {
                            $result_text = (Get-Content $RESULT_FILE -Raw).Trim()
                        }

                        # Check if the new patch is the same as any of the previous patches
                        $exists = $false
                        if ($PATCH -and (Test-Path $PATCH)) {

                            $patchContent = Get-Content $PATCH -Raw
                            $normalizedPatch = Normalize $patchContent

                            foreach ($p in $pPATCH) {

                                if ($p -and (Test-Path $p)) {
                                    $prevContent = Get-Content $p -Raw
                                    $normalizedPrev = Normalize $prevContent

                                    if ($normalizedPrev -eq $normalizedPatch) {
                                        $exists = $true
                                        break
                                    }
                                }
                            }
                        }

                        if ($result_text -match "correct" -and -not $exists) {
                            Write-Host "Another correct patch found in extra patch round $extra_patch"
                            $pPatch += $PATCH
                            Add-Content -Path $FEED_BACK -Value "" -Encoding UTF8
                            Add-Content -Path $FEED_BACK -Value "ANOTHER CORRECT PATCH:" -Encoding UTF8
                            $patchContent = Get-Content $PATCH -Raw
                            Add-Content -Path $FEED_BACK -Value $patchContent -Encoding UTF8
                            $extra_patch += 1
                        }
                        else{
                            Remove-Item $PATCH -Force
                        }
                        $tries += 1
                    }

                }
                else{
                    Write-Host "Failed to fix the bug after $max_tries tries."
                    Add-Content -Path $UnFixedOutputFile -Value $BUG_DIR.FullName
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
