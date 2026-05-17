#!/usr/bin/env python3
import argparse
from pathlib import Path


def read_fail_list(path: Path) -> list[int]:
    if not path.exists():
        return []

    nums = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        nums.append(int(line))
    return nums


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(
        description="Judge repair result based on previous and current failed case lists."
    )
    parser.add_argument(
        "--previous-fail",
        required=True,
        help="Path to previous/original fail_cases_num.txt"
    )
    parser.add_argument(
        "--current-fail",
        required=True,
        help="Path to current round fail_cases_num.txt"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to result.txt"
    )
    args = parser.parse_args()

    previous_fail = sorted(read_fail_list(Path(args.previous_fail)))
    current_fail = sorted(read_fail_list(Path(args.current_fail)))

    if len(current_fail) == 0:
        result = "correct"
    elif current_fail == previous_fail:
        result = "still doesn't fix original failure"
    else:
        result = "importing new bug"

    write_text(Path(args.output), result)
    print(f"Result saved to: {args.output}")
    print(f"Result: {result}")


if __name__ == "__main__":
    main()