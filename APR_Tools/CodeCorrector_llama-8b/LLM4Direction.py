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
) -> str:
    return f"""You are an assistant for code analysis.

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
    usage_file = save_dir / "direction_usage.json"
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
        description="Read inputs, call local Ollama, save direction, and save basic generation stats."
    )
    parser.add_argument("--background", required=True, help="Path to problem background text file")
    parser.add_argument("--feedback", required=True, help="Path to prepared feedback.txt")
    parser.add_argument("--save-dir", required=True, help="Directory to save prompt/response/direction")
    parser.add_argument("--round-id", required=True, help="Current round id")
    parser.add_argument("--model", default="llama3.1:8b", help="Ollama model name")
    parser.add_argument("--host", default="http://localhost:11434", help="Ollama host URL")
    parser.add_argument("--timeout", type=int, default=600, help="HTTP timeout in seconds")
    parser.add_argument("--temperature", type=float, default=1.0, help="Sampling temperature")
    args = parser.parse_args()

    background = read_text(Path(args.background))
    feedback = read_text(Path(args.feedback))
    save_dir = Path(args.save_dir)
    round_id = str(args.round_id)

    save_dir.mkdir(parents=True, exist_ok=True)

    direction_file = save_dir / "direction.txt"

    prompt = build_prompt(
        background=background,
        feedback=feedback,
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
            f"Failed to connect to Ollama at {args.host}. Make sure 'ollama serve' is running."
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

    write_text(direction_file, response_text)
    print(f"Direction saved to: {direction_file}")

    save_usage_like_stats(
        save_dir=save_dir,
        model=args.model,
        round_id=round_id,
        prompt=prompt,
        response_text=response_text,
        ollama_resp=ollama_resp,
    )


if __name__ == "__main__":
    main()