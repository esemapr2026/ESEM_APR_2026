# Anonymous Artifact for APR Empirical Study

## Repository Structure

This repository contains two major components:

```text
APR_Tools/
AtCoder_Regular/

## APR_Tools/

This directory contains the experimental outputs and execution pipelines of different LLM-based APR techniques evaluated in this study.

The evaluated APR techniques include:├── ChatRepair_deepseek-v3.2-chat/
├── ChatRepair_deepseek-v3.2-reasoner/
├── ChatRepair_deepseek-v4-pro/
├── ChatRepair_deepseek-v4-pro-reasoner/
├── ChatRepair_gpt4o-mini/
├── ChatRepair_gpt5/
├── ChatRepair_gpt5-reasoner/
├── ChatRepair_llama-8b/
├── ChatRepair_llama-405B/
├── CodeCorrector_deepseek-v3.2-chat/
├── CodeCorrector_gpt4o-mini/
└── CodeCorrector_llama-8b/
```

# Directory Structure

```text
AtCoder_Regular/
└── arc207/
    └── arc207_a/
        └── a1a2a3a4a5/
            └── bug2/
                ├── correct.cpp
                ├── diff.txt
                ├── diff_err.txt
                ├── gumtree_result.json
                ├── hunk_info.json
                ├── incorrect.cpp
                ├── incorrect_with_FL.cpp
                └── incorrect_with_partial_FL.cpp
```

## Description

- `AtCoder_Regular/` stores the benchmark dataset.
- `arc207/` represents the contest category.
- `arc207_a/` represents a specific task.
- `a1a2a3a4a5/` represents a user submission.
- `bug2/` represents a buggy program instance used for APR evaluation.