#!/usr/bin/env python3
import argparse
import subprocess
import re
from pathlib import Path

TIME_LIMIT_SECONDS = 2.0


def remove_warning_lines(stderr_text: str) -> str:
    return "\n".join(
        line for line in stderr_text.splitlines()
        if "warning" not in line.lower()
    ).strip()


def extract_case_number(path: Path) -> int:

    match = re.search(r"(\d+)", path.stem)
    if not match:
        raise ValueError(f"Cannot extract case number from filename: {path.name}")
    return int(match.group(1))


def collect_input_files(input_paths):
    files = []

    for p in input_paths:
        path = Path(p)
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            files.extend(f for f in path.iterdir() if f.is_file())

    return sorted(files, key=extract_case_number)


def compile_cpp(source: Path, exe_path: Path):
    try:
        result = subprocess.run(
            [
                "g++",
                "-std=c++23",
                "-O2",
                "-I",
                "ac-library-master",
                str(source),
                "-o",
                str(exe_path),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        stderr = remove_warning_lines(result.stderr)

        if result.returncode != 0:
            return False, stderr

        return True, ""
    except Exception as e:
        return False, str(e)


def run_case(exe_path: Path, input_file: Path):
    try:
        with input_file.open("r", encoding="utf-8", errors="replace") as fin:
            result = subprocess.run(
                [str(exe_path)],
                stdin=fin,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=TIME_LIMIT_SECONDS,
            )

        stdout_text = result.stdout or ""
        stderr_text = remove_warning_lines(result.stderr or "")

        if result.returncode != 0 and not stderr_text:
            stderr_text = f"non-zero exit status: {result.returncode}"

        return stdout_text, stderr_text

    except subprocess.TimeoutExpired:
        return "", "time limited error"
    except Exception as e:
        return "", str(e).strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cpp_file", help="Path to .cpp file")
    parser.add_argument("inputs", nargs="+", help="Input files or directories")
    parser.add_argument("--output-dir", default="res", help="Directory to save outputs")
    args = parser.parse_args()

    cpp_file = Path(args.cpp_file).resolve()
    output_dir = Path(args.output_dir).resolve()
    exe_path = output_dir / "prog.out"

    output_dir.mkdir(parents=True, exist_ok=True)

    input_files = collect_input_files(args.inputs)

    if not input_files:
        print("No input files found.")
        return

    ok, compile_error = compile_cpp(cpp_file, exe_path)

    if not ok:
        for input_file in input_files:
            num = extract_case_number(input_file)
            (output_dir / f"out{num}.txt").write_text("", encoding="utf-8")
            (output_dir / f"error{num}.txt").write_text(compile_error, encoding="utf-8")
        print("Compilation failed")
        return

    for input_file in input_files:
        num = extract_case_number(input_file)
        stdout_text, error_text = run_case(exe_path, input_file)

        (output_dir / f"out{num}.txt").write_text(stdout_text, encoding="utf-8")
        (output_dir / f"error{num}.txt").write_text(error_text, encoding="utf-8")

        if error_text is not None and error_text.strip():
            break

if __name__ == "__main__":
    main()