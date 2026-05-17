#!/usr/bin/env python3
import argparse
import random
from pathlib import Path


def read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace").strip()


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def read_fail_list(path: Path) -> list[int]:
    if not path.exists():
        return []

    nums = []
    text = path.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        nums.append(int(line))
    return nums


def truncate_text(text: str, max_lines: int = 20, max_chars: int = 500) -> str:
    lines = text.splitlines()

    if len(lines) <= max_lines and len(text) <= max_chars:
        return text
    elif len(text) > max_chars:
        return text[:max_chars] + "\n... (truncated due to length) ..."
    else:
        head = lines[:10]
        tail = lines[-10:]

    return "\n".join(head + ["... (truncated) ..."] + tail)

def build_case_block(case_num: int, cases_dir: Path, out_dir: Path, true_dir: Path) -> str:
    case_input = truncate_text(read_text(cases_dir / f"case{case_num}.txt"))
    wrong_output = truncate_text(read_text(out_dir / f"out{case_num}.txt"))
    correct_output = truncate_text(read_text(true_dir / f"out{case_num}.txt"))
    error_output = truncate_text(read_text(out_dir / f"error{case_num}.txt"))

    parts = [f"[Failing Test Case {case_num}]"]

    parts.append("Input:")
    parts.append(case_input if case_input else "[Empty input]")

    if error_output:
        parts.append("")
        parts.append("Error Message:")
        parts.append(error_output)

    parts.append("")
    parts.append("Wrong Output:")
    parts.append(wrong_output if wrong_output else "[Empty wrong output]")

    parts.append("")
    parts.append("Correct Output:")
    parts.append(correct_output if correct_output else "[Empty correct output]")

    return "\n".join(parts)


def build_header(incorrect_code: str) -> str:
    parts = [
        "[Incorrect Code]",
        incorrect_code if incorrect_code else "[Empty incorrect code]",
        "",
        "================================",
        "",
    ]
    return "\n".join(parts)


def merge_feedback(old_feedback: str, new_content: str) -> str:
    old_feedback = old_feedback.strip()
    new_content = new_content.strip()

    if old_feedback and new_content:
        return old_feedback + "\n\n" + new_content
    if old_feedback:
        return old_feedback
    return new_content


def main():
    parser = argparse.ArgumentParser(
        description="Build new_feedback.txt based on old feedback and current result.txt"
    )
    parser.add_argument("--input", required=True, help="Path to old_feedback.txt")
    parser.add_argument("--result-file", required=True, help="Path to result.txt")
    parser.add_argument("--fail-list", required=True, help="Path to fail_cases_num.txt")
    parser.add_argument("--cases-dir", required=True, help="Directory containing caseN.txt")
    parser.add_argument("--out-dir", required=True, help="Directory containing outN.txt and errorN.txt")
    parser.add_argument("--true-dir", required=True, help="Directory containing caseN.out")
    parser.add_argument("--incorrect-code", required=True, help="Path to current incorrect.cpp")
    parser.add_argument("--output", required=True, help="Path to new_feedback.txt")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    old_feedback = read_text(Path(args.input))
    result_text = read_text(Path(args.result_file))
    incorrect_code = read_text(Path(args.incorrect_code))
    output_file = Path(args.output)

    header = build_header(incorrect_code)

    if result_text == "still doesn't fix original failure":
        current_content = header + "still doesn't fix original failure"
        final_content = merge_feedback(old_feedback, current_content)
        write_text(output_file, final_content)
        print(f"new_feedback.txt saved to: {output_file}")
        return

    if result_text == "importing new bug":
        fail_cases = read_fail_list(Path(args.fail_list))
        random.seed(args.seed)
        sampled = random.sample(fail_cases, min(3, len(fail_cases))) if fail_cases else []

        blocks = []
        for case_num in sampled:
            blocks.append(
                build_case_block(
                    case_num=case_num,
                    cases_dir=Path(args.cases_dir),
                    out_dir=Path(args.out_dir),
                    true_dir=Path(args.true_dir),
                )
            )

        if blocks:
            current_content = header + "[Failing Test Cases]\n\n" + "\n\n".join(blocks)
        else:
            current_content = header + "[No failed cases found]"

        final_content = merge_feedback(old_feedback, current_content)
        write_text(output_file, final_content)
        print(f"new_feedback.txt saved to: {output_file}")
        print(f"Sampled failed cases: {sampled}")
        return

    if result_text == "correct":
        current_content = header + "correct"
        final_content = merge_feedback(old_feedback, current_content)
        write_text(output_file, final_content)
        print(f"new_feedback.txt saved to: {output_file}")
        return

    raise ValueError(f"Unsupported result.txt content: {result_text!r}")


if __name__ == "__main__":
    main()
