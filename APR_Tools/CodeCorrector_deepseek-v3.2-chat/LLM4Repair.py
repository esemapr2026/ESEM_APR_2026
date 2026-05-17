#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

from openai import OpenAI
import os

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
    direction: str,
) -> str:
    return f"""You are an expert software engineer for automated program repair.".

1. Repair the buggy C++ code based on the provided repair direction.
2. Only modify the buggy code in the Buggy Hunks, and the program has commented before and after the Buggy Hunks.
3. Keep the buggy hank start and end comments unchanged, and only change the code between them.
4. Keep changes minimal and consistent with the direction.
5. Don't change any code outside the Buggy Hunks.
6. Return the FULL fixed code, including main() (if main exists, keep it; if missing, provide a correct main).
7. Output ONLY the code. No explanation, no markdown.
8. Return ONLY the full corrected C++ source code.
Do NOT use markdown.
Do NOT wrap the code in triple backticks.
Do NOT add explanations, comments, or any text before or after the code.
Imoprtant: Do not delete or modify the comments that mark the start and end of the buggy hunks.
========================
Problem Background
========================
{background if background else "[No background provided]"}

========================
Running Feedback
========================

{feedback if feedback else "[No feedback provided]"}

========================
Repair Direction
========================

{direction if direction else "[No feedback provided]"}
"""


def call_deepseek(prompt: str, model: str) -> str:
    import os
    client = OpenAI(
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url="https://api.deepseek.com"
    )
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=1.0,
    )
    return resp

def build_prompt_without_bug_location(
    background: str,
    feedback: str,
    direction: str,
) -> str:
    return f"""You are an expert software engineer for automated program repair.".

1. Repair the buggy C++ code based on the provided repair direction.
2. Please localize the bugs and fix them.
3. You can modify any part of the code, but please keep the changes minimal and consistent with the direction.
4. Keep changes minimal and consistent with the direction.
5. Return the FULL fixed code, including main() (if main exists, keep it; if missing, provide a correct main).
6. Output ONLY the code. No explanation, no markdown.
7. Return ONLY the full corrected C++ source code.
Do NOT use markdown.
Do NOT wrap the code in triple backticks.
Do NOT add explanations, comments, or any text before or after the code.
========================
Problem Background
========================
{background if background else "[No background provided]"}

========================
Running Feedback
========================

{feedback if feedback else "[No feedback provided]"}

========================
Repair Direction
========================

{direction if direction else "[No feedback provided]"}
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
        description="Read inputs, call DeepSeek, save patch, and update previous_patch history."
    )
    parser.add_argument("--background", required=True, help="Path to problem background text file")
    parser.add_argument("--feedback", required=True, help="Path to prepared feedback.txt")
    parser.add_argument("--direction", required=True, help="Path to repair direction text file")
    parser.add_argument("--save-dir", required=True, help="Directory to save prompt/response/patch")
    parser.add_argument("--round-id", required=True, help="Current round id")
    parser.add_argument("--model", default="gpt-5.4", help="Model name")
    args = parser.parse_args()

    background = read_text(Path(args.background))
    feedback = read_text(Path(args.feedback))
    direction = read_text(Path(args.direction))
    save_dir = Path(args.save_dir)
    round_id = str(args.round_id)
    
    save_dir.mkdir(parents=True, exist_ok=True)
    patch_file = save_dir / f"patch.cpp"

    prompt = build_prompt(
        background=background,
        feedback=feedback,
        direction=direction
    )
    
    try:
        resp = call_openrouter(prompt, args.model)
        response_text = resp.choices[0].message.content.strip()
        usage = resp.usage
         
    except Exception as e:
        err_file = save_dir / f"openrouter_error_con_round or extra_round{round_id}.txt"
        write_text(err_file, str(e).strip())
        print(f"OpenRouter call failed. Error saved to: {err_file}", file=sys.stderr)
        sys.exit(1)

    write_text(patch_file, response_text)
    print(f"Patch saved to: {patch_file}")

    data = {
        "model": args.model,
        "input_tokens": getattr(usage, "prompt_tokens", getattr(usage, "input_tokens", 0)),
        "output_tokens": getattr(usage, "completion_tokens", getattr(usage, "output_tokens", 0)),
    }


    usage_file = save_dir / "repair_token_usage.json"

    usage_file.write_text(json.dumps(data, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()