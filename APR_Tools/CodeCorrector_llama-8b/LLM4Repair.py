#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

import requests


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


def build_prompt(
    background: str,
    feedback: str,
    direction: str,
) -> str:
    return f"""You are an expert software engineer for automated program repair.

1. Repair the buggy C++ code based on the provided repair direction.
2. Only modify the buggy code in the Buggy Hunks, and the program has commented before and after the Buggy Hunks.
3. Keep the buggy hunk start and end comments unchanged, and only change the code between them.
4. Keep changes minimal and consistent with the direction.
5. Don't change any code outside the Buggy Hunks.
6. Return the FULL fixed code, including main() (if main exists, keep it; if missing, provide a correct main).
7. Output ONLY the code. No explanation, no markdown.
8. Return ONLY the full corrected C++ source code.
Do NOT use markdown.
Do NOT wrap the code in triple backticks.
Do NOT add explanations, comments, or any text before or after the code.
Important: Do not delete or modify the comments that mark the start and end of the buggy hunks.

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
{direction if direction else "[No direction provided]"}
"""


def call_ollama(
    prompt: str,
    model: str,
    host: str = "http://localhost:11434",
    timeout: int = 600,
    temperature: float = 1.0,
) -> dict:
    url = f"{host.rstrip('/')}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
        },
    }

    response = requests.post(url, json=payload, timeout=timeout)
    response.raise_for_status()
    data = response.json()

    if "response" not in data:
        raise RuntimeError(f"Ollama response missing 'response' field: {data}")

    return data


def save_usage_like_stats(
    save_dir: Path,
    model: str,
    round_id: str,
    prompt: str,
    response_text: str,
    ollama_resp: dict,
) -> None:
    usage_file = save_dir / "repair_usage.json"

    usage_data = {
        "model": model,
        "round": round_id,
        "prompt_chars": len(prompt),
        "completion_chars": len(response_text),
        "total_chars": len(prompt) + len(response_text),
        "eval_count": ollama_resp.get("eval_count"),
        "eval_duration": ollama_resp.get("eval_duration"),
        "prompt_eval_count": ollama_resp.get("prompt_eval_count"),
        "prompt_eval_duration": ollama_resp.get("prompt_eval_duration"),
        "total_duration": ollama_resp.get("total_duration"),
        "load_duration": ollama_resp.get("load_duration"),
        "done": ollama_resp.get("done"),
        "done_reason": ollama_resp.get("done_reason"),
    }

    write_text(usage_file, json.dumps(usage_data, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description="Read inputs, call local Ollama, save patch, and save basic generation stats."
    )
    parser.add_argument("--background", required=True, help="Path to problem background text file")
    parser.add_argument("--feedback", required=True, help="Path to prepared feedback.txt")
    parser.add_argument("--direction", required=True, help="Path to repair direction text file")
    parser.add_argument("--save-dir", required=True, help="Directory to save prompt/response/patch")
    parser.add_argument("--round-id", required=True, help="Current round id")
    parser.add_argument("--model", default="llama3.1:8b", help="Ollama model name")
    parser.add_argument("--host", default="http://localhost:11434", help="Ollama host URL")
    parser.add_argument("--timeout", type=int, default=600, help="HTTP timeout in seconds")
    parser.add_argument("--temperature", type=float, default=1.0, help="Sampling temperature")
    args = parser.parse_args()

    background = read_text(Path(args.background))
    feedback = read_text(Path(args.feedback))
    direction = read_text(Path(args.direction))
    save_dir = Path(args.save_dir)
    round_id = str(args.round_id)

    save_dir.mkdir(parents=True, exist_ok=True)

    patch_file = save_dir / "patch.cpp"

    prompt = build_prompt(
        background=background,
        feedback=feedback,
        direction=direction,
    )

    try:
        ollama_resp = call_ollama(
            prompt=prompt,
            model=args.model,
            host=args.host,
            timeout=args.timeout,
            temperature=args.temperature,
        )
        response_text = ollama_resp["response"].strip()

    except requests.exceptions.ConnectionError:
        err_file = save_dir / f"ollama_error_round_{round_id}.txt"
        write_text(
            err_file,
            "Failed to connect to Ollama. Make sure Ollama is running and reachable at "
            f"{args.host}.",
        )
        print(f"Ollama connection failed. Error saved to: {err_file}", file=sys.stderr)
        sys.exit(1)

    except requests.exceptions.Timeout:
        err_file = save_dir / f"ollama_error_round_{round_id}.txt"
        write_text(
            err_file,
            f"Ollama request timed out after {args.timeout} seconds."
        )
        print(f"Ollama request timed out. Error saved to: {err_file}", file=sys.stderr)
        sys.exit(1)

    except Exception as e:
        err_file = save_dir / f"ollama_error_round_{round_id}.txt"
        write_text(err_file, str(e).strip())
        print(f"Ollama call failed. Error saved to: {err_file}", file=sys.stderr)
        sys.exit(1)

    write_text(patch_file, response_text)

    save_usage_like_stats(
        save_dir=save_dir,
        model=args.model,
        round_id=round_id,
        prompt=prompt,
        response_text=response_text,
        ollama_resp=ollama_resp,
    )

    print(f"Patch saved to: {patch_file}")


if __name__ == "__main__":
    main()