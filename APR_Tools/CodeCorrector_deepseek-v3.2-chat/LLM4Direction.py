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
) -> str:
    return f"""You are an assistant for code analysis.".

Infer the purpose and intent of the failing test cases.
Based on the source code and the failure evidence, provide a brief repair direction that can help the source code pass ALL failing cases shown. 
The program already comments before and after the Buggy Hunks. Please help repair the Buggy Hunks. Do NOT provide detailed patch; only state the repair strategy clearly.

Desired format:
direction: <intent/purpose>. <repair strategy>.

========================
Problem Background
========================
{background if background else "[No background provided]"}

========================
Running Feedback
========================

{feedback if feedback else "[No feedback provided]"}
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
) -> str:
    return f"""You are an assistant for code analysis.".

Infer the purpose and intent of the failing test cases.
Based on this analysis, provide a brief outline of key repair direction that can help the source code pass the test cases.
(without details of the repair, just clearly state the direction for the repair)

Desired format:
direction: <intent/purpose>. <repair strategy>.

========================
Problem Background
========================
{background if background else "[No background provided]"}

========================
Running Feedback
========================

{feedback if feedback else "[No feedback provided]"}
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
    parser.add_argument("--save-dir", required=True, help="Directory to save prompt/response/patch")
    parser.add_argument("--round-id", required=True, help="Current round id")
    parser.add_argument("--model", default="gpt-5.4", help="Model name")
    args = parser.parse_args()

    background = read_text(Path(args.background))
    feedback = read_text(Path(args.feedback))
    save_dir = Path(args.save_dir)
    round_id = str(args.round_id)
    
    save_dir.mkdir(parents=True, exist_ok=True)
    direction_file = save_dir / f"direction.txt"

    prompt = build_prompt(
        background=background,
        feedback=feedback,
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

    write_text(direction_file, response_text)
    print(f"Direction saved to: {direction_file}")

    data = {
        "model": args.model,
        "input_tokens": getattr(usage, "prompt_tokens", getattr(usage, "input_tokens", 0)),
        "output_tokens": getattr(usage, "completion_tokens", getattr(usage, "output_tokens", 0)),
    }


    usage_file = save_dir / "direction_token_usage.json"

    usage_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    

if __name__ == "__main__":
    main()
