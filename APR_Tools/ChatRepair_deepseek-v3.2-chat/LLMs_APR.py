#!/usr/bin/env python3
import argparse
import json
import json
import os
import sys
from pathlib import Path

from openai import OpenAI


def read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace").strip()


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def append_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(content)


def extract_response_text(resp) -> str:
    text = getattr(resp, "output_text", None)
    if text:
        return text.strip()

    collected = []
    for item in getattr(resp, "output", []) or []:
        for content in getattr(item, "content", []) or []:
            if getattr(content, "type", "") == "output_text":
                t = getattr(content, "text", "")
                if t:
                    collected.append(t)
    return "\n".join(collected).strip()


def build_prompt(
    background: str,
    feedback: str,
) -> str:
    return f"""You are an Automated Program Repair tool.

Your task is to repair the buggy C++ program based on:
1. the problem background,
2. the current buggy code,
3. the previous conversation history,
4. the current failing test feedback,
5. Please modify the code within the Buggy Code section, and keep the rest of the code unchanged.
6. Don't clean the signature start and the end of the Buggy Code section.
7. Output ONLY the code. No explanation, no markdown.
8. Return ONLY the full corrected C++ source code.
Do NOT use markdown.
Do NOT wrap the code in triple backticks.
Do NOT add explanations, comments, or any text before or after the code.
Imoprtant: Do not delete or modify the comments that mark the start and end of the buggy hunks.
You must learn from both the previous repair attempts and the current failing test feedback.

========================
Problem Background
========================
{background if background else "[No background provided]"}

========================
Previous Feedback History
========================

{feedback if feedback else "[No feedback provided]"}

========================
Repair Instructions
========================
Please generate a corrected version of the FULL C++ program.

Rules:
1. Keep the fix minimal.
2. Do not rewrite unrelated parts.
3. Preserve the original input/output format.
4. Use the current failing test feedback as the main guidance.
5. Learn from the previous conversation history to avoid repeating mistakes.
6. Output ONLY the full repaired C++ code.
7. Do NOT include markdown fences.
8. Do NOT include explanation.

Return only the repaired full source code.
"""

def build_prompt_without_bug_location(
    background: str,
    feedback: str,
) -> str:
    return f"""You are an Automated Program Repair tool.

Your task is to repair the buggy C++ program based on:
1. the problem background,
2. the current buggy code,
3. the previous conversation history,
4. the current failing test feedback,
5. Please localize the buggy code and modify it, and keep the rest of the code unchanged.
6. Please keep the original structure of the code, and only modify the necessary lines to fix the bug.
7. Output ONLY the code. No explanation, no markdown.
8. Return ONLY the full corrected C++ source code.
Do NOT use markdown.
Do NOT wrap the code in triple backticks.
Do NOT add explanations, comments, or any text before or after the code.
You must learn from both the previous repair attempts and the current failing test feedback.

========================
Problem Background
========================
{background if background else "[No background provided]"}

========================
Previous Feedback History
========================

{feedback if feedback else "[No feedback provided]"}

========================
Repair Instructions
========================
Please generate a corrected version of the FULL C++ program.

Rules:
1. Keep the fix minimal.
2. Do not rewrite unrelated parts.
3. Preserve the original input/output format.
4. Use the current failing test feedback as the main guidance.
5. Learn from the previous conversation history to avoid repeating mistakes.
6. Output ONLY the full repaired C++ code.
7. Do NOT include markdown fences.
8. Do NOT include explanation.

Return only the repaired full source code.
"""

def call_openrouter(
    prompt: str,
    model: str,
    timeout: int = 600,
    temperature: float = 1.0,
) -> str:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not set.")

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        timeout=timeout,
    )

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        extra_body={
            "reasoning": {
                "effort": "high",
                "enabled": False,
                "exclude": True,
            }
        },
        temperature=temperature,
    )

    if not response.choices:
        raise RuntimeError(f"OpenRouter returned no choices: {response}")

    return response


def main():
    parser = argparse.ArgumentParser(
        description="Read inputs, call Deepseek, save patch, and update previous_patch history."
    )
    parser.add_argument("--background", required=True, help="Path to problem background text file")
    parser.add_argument("--feedback", required=True, help="Path to prepared feedback.txt")
    parser.add_argument("--save-dir", required=True, help="Directory to save prompt/response/patch")
    parser.add_argument("--round-id", required=True, help="Current round id")
    parser.add_argument("--model", default="gpt-5.4", help="Model name")
    args = parser.parse_args()

    background = read_text(Path(args.background))
    feedback = read_text(Path(args.feedback))
    save_dir = Path(args.save_dir)
    round_id = str(args.round_id)

    save_dir.mkdir(parents=True, exist_ok=True)
    patch_file = save_dir / f"patch.cpp"
    response_file = save_dir / f"openrouter_response_round_{round_id}.txt"


    prompt = build_prompt(
        background=background,
        feedback=feedback,
    )
    
    try:
        resp = call_openrouter(prompt, args.model)
        response_text = resp.choices[0].message.content.strip()
        usage = resp.usage

    except Exception as e:
        err_file = save_dir / f"openrouter_error_round_{round_id}.txt"
        write_text(err_file, str(e).strip())
        print(f"OpenRouter call failed. Error saved to: {err_file}", file=sys.stderr)
        sys.exit(1)

    data = {
        "model": args.model,
        "input_tokens": getattr(usage, "prompt_tokens", getattr(usage, "input_tokens", 0)),
        "output_tokens": getattr(usage, "completion_tokens", getattr(usage, "output_tokens", 0)),
    }

    # ===== 3. 存 JSON =====

    usage_file = save_dir / "token_usage.json"

    usage_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    
    write_text(response_file, response_text)
    write_text(patch_file, response_text)

    print(f"Patch saved to: {patch_file}")


if __name__ == "__main__":
    main()
