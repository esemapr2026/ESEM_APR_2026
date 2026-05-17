#!/usr/bin/env python3
import argparse
import re
from pathlib import Path


def read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def normalize_text(text: str) -> str:
    return text.strip()


def extract_case_numbers(out_dir: Path, true_dir: Path) -> list[int]:
    nums = set()

    for f in out_dir.iterdir():
        if f.is_file():
            m = re.match(r"(out|error)(\d+)\.txt", f.name)
            if m:
                nums.add(int(m.group(2)))

    for f in true_dir.iterdir():
        if f.is_file():
            m = re.match(r"true_out(\d+)\.txt", f.name)
            if m:
                nums.add(int(m.group(1)))

    return sorted(nums)


def main():
    parser = argparse.ArgumentParser(
        description="Check failed cases with separate true output directory"
    )
    parser.add_argument(
        "--out-dir",
        required=True,
        help="Directory containing outN.txt and errorN.txt"
    )
    parser.add_argument(
        "--true-dir",
        required=True,
        help="Directory containing true_outN.txt"
    )
    parser.add_argument(
        "--output",
        default="fail_cases_num.txt",
        help="Output file path"
    )
    args = parser.parse_args()

    out_dir = Path(args.out_dir).resolve()
    true_dir = Path(args.true_dir).resolve()
    output_file = Path(args.output).resolve()

    if not out_dir.is_dir():
        raise FileNotFoundError(f"Invalid out_dir: {out_dir}")
    if not true_dir.is_dir():
        raise FileNotFoundError(f"Invalid true_dir: {true_dir}")

    case_nums = extract_case_numbers(out_dir, true_dir)
    failed_cases = []

    for n in case_nums:
        out_file = out_dir / f"out{n}.txt"
        err_file = out_dir / f"error{n}.txt"
        true_file = true_dir / f"out{n}.txt"

        err_text = read_text(err_file)
        out_text = read_text(out_file)
        true_text = read_text(true_file)

        # Rule 1: error exists
        if err_text.strip():
            failed_cases.clear()
            failed_cases.append(n)
            break

        # Rule 2: output mismatch
        if normalize_text(out_text) != normalize_text(true_text):
            failed_cases.append(n)
            continue

    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(
        "\n".join(str(x) for x in failed_cases),
        encoding="utf-8",
        newline="\n"
    )

    print(f"Failed cases saved to: {output_file}")
    print(f"Failed case count: {len(failed_cases)}")


if __name__ == "__main__":
    main()
