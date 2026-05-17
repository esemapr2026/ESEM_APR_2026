# ChatRepair

This repository provides an example experimental pipeline using the ChatRepair APR framework with `DeepSeek-V3.2` under the partial fault localization setting. The workflow demonstrates how different APR techniques, LLMs, and fault localization settings can be configured and evaluated on the ARC benchmark.

This example specifically uses:

- APR Framework: `ChatRepair`
- LLM: `DeepSeek-V3.2`
- Fault Localization: `Partial Bug Localization`

The same pipeline can be easily adapted to other APR frameworks, LLMs, and localization settings.

---

# Overview

The pipeline performs the following workflow:

1. Traverse all ARC* bug directories
2. Filter bugs based on `buggy_line_number`
3. Execute the correct program to generate ground-truth outputs
4. Execute the buggy program and identify failing test cases
5. Automatically build repair feedback
6. Invoke ChatRepair with DeepSeek-V3.2
7. Validate generated patches
8. Continue multi-round repair conversations
9. Generate additional diverse correct patches
10. Record fixed and unfixed bugs

---

# Directory Structure

Expected dataset structure:

```text
ROOT_DIR/
├── arc*/
│   ├── arc*_a/
│   │   ├── user_x/
│   │   │   ├── bug1/
│   │   │   │   ├── incorrect_with_partial_FL.cpp
│   │   │   │   ├── correct.cpp
│   │   │   │   ├── hunk_info.json
│   │   │   │   ├── ChatRepair_Deepseek/
│   │   │   │   └── ...
│   │   ├── cases/
│   │   ├── Readme.txt
```

---

# Required Files

Each bug directory must contain:

| File | Description |
|---|---|
| `incorrect_with_partial_FL.cpp` | Buggy program with partial fault localization |
| `correct.cpp` | Correct reference implementation |
| `hunk_info.json` | Bug metadata |
| `cases/` | Input test cases |
| `Readme.txt` | Problem background description |

---

# Bug Filtering

The script skips bugs when:

- `buggy_line_number > 5`
- required files are missing
- the bug already exists in fixed/unfixed logs
- the buggy program already passes all tests

---

# Multi-Round Repair Strategy

The repair process contains:

- Multiple repair attempts (`max_tries`)
- Multi-round conversations (`max_conversation_number`)
- Iterative feedback generation
- Historical patch learning

ChatRepair utilizes previous repair history to improve subsequent repair attempts.

---

# Additional Patch Generation

After obtaining a correct patch:

- the system requests additional correct patches
- duplicate patches are removed through normalization
- comments and whitespace are ignored during comparison

This enables diversity analysis of correct repairs.

---

# Patch Normalization

The `Normalize()` function removes:

- `//` comments
- `/* */` comments
- whitespace

This helps detect semantically identical patches with formatting differences.

---

# Output Files

The script generates:

| File | Description |
|---|---|
| `ChatRepair Deepseek-V3.2 With_Partial_Bug_Location Bugs Fixed.txt` | Fixed bugs |
| `ChatRepair Deepseek-V3.2 With_Partial_Bug_Location Bugs Unfixed.txt` | Unfixed bugs |

---

# Repair Result Structure

Generated repair outputs:

```text
ChatRepair_Deepseek/
└── with_partial_FL/
    ├── 1/
    │   ├── conversation_0/
    │   ├── conversation_1/
    │   ├── conversation_2/
    │   ├── feedback.txt
    │   └── additional_feedback.txt
```

Each conversation directory contains:

| File | Description |
|---|---|
| `patch.cpp` | Generated patch |
| `result.txt` | Repair validation result |
| `fail_cases_num.txt` | Remaining failing test cases |
| `output/` | Program outputs |

---

# Dependencies

Required environment:

- PowerShell
- Python 3
- g++
- DeepSeek API access

Required Python scripts:

- `run_cpp_cases.py`
- `check_out.py`
- `check_if_correct.py`
- `build_feedback.py`
- `LLMs_APR.py`

---

# Running the Pipeline

Example:

```powershell
powershell -ExecutionPolicy Bypass -File run_simplified.ps1 <ROOT_DIR>
```

Example:

```powershell
powershell -ExecutionPolicy Bypass -File run_simplified.ps1 ../../AtCoder_Regular
```

---

# Parameters

| Variable | Description |
|---|---|
| `$max_tries` | Maximum repair attempts |
| `$max_conversation_number` | Maximum conversation rounds |
| `--model` | LLM model name |

Current model:

```text
deepseek/deepseek-v3.2
```

---

# Experimental Setting

This pipeline evaluates:

- ChatRepair
- DeepSeek-V3.2
- Partial Fault Localization
- Multi-round conversational APR

The evaluation focuses on:

- repair effectiveness
- patch diversity
- repair stability
- repair generalizability

---

# Notes

- Temporary `.txt` files inside `output/` and `true_output/` are automatically cleaned.
- Duplicate correct patches are removed automatically.
- Bugs with insufficient test coverage are skipped.

---



# CodeCorrector

This repository provides an example experimental pipeline using the CodeCorrector APR framework with `DeepSeek-V3.2` under the partial fault localization setting. The workflow demonstrates how different APR techniques, LLMs, and fault localization settings can be configured and evaluated on the ARC207 benchmark.

This example specifically uses:

- APR Framework: `CodeCorrector`
- LLM: `DeepSeek-V3.2`
- Fault Localization: `Partial Bug Localization`

The same pipeline can be easily adapted to other APR frameworks, LLMs, and localization settings.

---

# Overview

The pipeline performs the following workflow:

1. Traverse all ARC* bug directories
2. Filter bugs based on `buggy_line_number`
3. Execute the correct program to generate ground-truth outputs
4. Execute the buggy program and identify failing test cases
5. Automatically build repair feedback
6. Generate repair directions using LLMs
7. Generate patches using repair directions
8. Validate generated patches
9. Continue iterative repair rounds
10. Record fixed and unfixed bugs

---

# Directory Structure

Expected dataset structure:

```text
ROOT_DIR/
├── arc*/
│   ├── arc*_a/
│   │   ├── user_x/
│   │   │   ├── bug1/
│   │   │   │   ├── incorrect_with_partial_FL.cpp
│   │   │   │   ├── correct.cpp
│   │   │   │   ├── hunk_info.json
│   │   │   │   ├── CodeCorrector_Deepseek/
│   │   │   │   └── ...
│   │   ├── cases/
│   │   ├── Readme.txt
```

---

# Required Files

Each bug directory must contain:

| File | Description |
|---|---|
| `incorrect_with_partial_FL.cpp` | Buggy program with partial fault localization |
| `correct.cpp` | Correct reference implementation |
| `hunk_info.json` | Bug metadata |
| `cases/` | Input test cases |
| `Readme.txt` | Problem background description |

---

# Bug Filtering

The script skips bugs when:

- `buggy_line_number > 5`
- required files are missing
- the bug already exists in fixed/unfixed logs
- the buggy program already passes all tests

---

# Iterative Repair Strategy

The repair process contains:

- Multiple repair attempts (`max_tries`)
- Automatic feedback generation
- LLM-based repair direction generation
- LLM-based patch generation

CodeCorrector separates the repair process into two stages:

1. Generate repair directions
2. Generate repair patches based on the directions

---

# Repair Direction Generation

The pipeline first invokes:

```text
LLM4Direction.py
```

to generate high-level repair guidance.

Then:

```text
LLM4Repair.py
```

uses the generated directions and feedback information to generate repaired patches.

---

# Patch Normalization

The `Normalize()` function removes:

- `//` comments
- `/* */` comments
- whitespace

This helps detect semantically identical patches with formatting differences.

---

# Output Files

The script generates:

| File | Description |
|---|---|
| `CodeCorrector Deepseek-V3.2 With_Partial_Bug_Location Bugs Fixed.txt` | Fixed bugs |
| `CodeCorrector Deepseek-V3.2 With_Partial_Bug_Location Bugs Unfixed.txt` | Unfixed bugs |

---

# Repair Result Structure

Generated repair outputs:

```text
CodeCorrector_Deepseek/
└── with_partial_FL/
    ├── round_0/
    ├── round_1/
    ├── round_2/
    └── ...
```

Each repair round contains:

| File | Description |
|---|---|
| `direction.txt` | Generated repair direction |
| `patch.cpp` | Generated patch |
| `feedback.txt` | Repair feedback |
| `result.txt` | Repair validation result |
| `fail_cases_num.txt` | Remaining failing test cases |
| `output/` | Program outputs |

---

# Dependencies

Required environment:

- PowerShell
- Python 3
- g++
- DeepSeek API access

Required Python scripts:

- `run_cpp_cases.py`
- `check_out.py`
- `check_if_correct.py`
- `build_feedback.py`
- `LLM4Direction.py`
- `LLM4Repair.py`

---

# Running the Pipeline

Example:

```powershell
powershell -ExecutionPolicy Bypass -File run_simplified.ps1 <ROOT_DIR>
```

Example:

```powershell
powershell -ExecutionPolicy Bypass -File run_simplified.ps1 ../../AtCoder_Regular
```

---

# Parameters

| Variable | Description |
|---|---|
| `$max_tries` | Maximum repair attempts |
| `--model` | LLM model name |

Current model:

```text
deepseek/deepseek-v3.2
```

---

# Experimental Setting

This pipeline evaluates:

- CodeCorrector
- DeepSeek-V3.2
- Partial Fault Localization
- Iterative repair generation

The evaluation focuses on:

- repair effectiveness
- repair stability
- repair generalizability
- iterative repair capability

---

# Notes

- Temporary `.txt` files inside `output/` and `true_output/` are automatically cleaned.
- Bugs with insufficient test coverage are skipped.
- Repair directions and generated patches are stored separately for analysis.

---

# Citation

If you use this framework or dataset in your research, please cite the corresponding paper.


# Citation

If you use this framework or dataset in your research, please cite the corresponding paper.