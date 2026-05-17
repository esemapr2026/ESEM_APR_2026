import json
import csv
from pathlib import Path


MAX_ROUNDS = 10


def read_bug_list(file_path):
    bugs = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                bugs.append(Path(line))
    return bugs


def load_json_safe(path):
    if not path.exists():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def parse_gumtree(gumtree_json):
    return {
        "insert": gumtree_json.get("insert", 0),
        "delete": gumtree_json.get("delete", 0),
        "update": gumtree_json.get("update", 0),
        "move": gumtree_json.get("move", 0),
    }


def parse_hunk(hunk_json):
    return {
        "hunk_type": hunk_json.get("hunk_type", hunk_json.get("category", "")),
        "buggy_line_number": hunk_json.get("buggy_line_number", 0),
    }


def read_result(result_path):
    if not result_path.exists():
        return "missing"

    try:
        text = result_path.read_text(encoding="utf-8").strip().lower()
        if "correct" in text:
            return "correct"
        elif "still" in text:
            return "still_fail"
        elif "importing" in text:
            return "new_bug"
        else:
            return text if text else "unknown"
    except Exception:
        return "error"


def extract_number(name: str, prefix: str):
    if not name.startswith(prefix):
        return 10**9
    try:
        return int(name[len(prefix):])
    except Exception:
        return 10**9


def collect_attempt_dirs(cc_root: Path):

    attempts = []

    if not cc_root.exists():
        return attempts

    major_round_dirs = []
    for p in cc_root.iterdir():
        if p.is_dir() and p.name.isdigit():
            major_round_dirs.append(p)

    major_round_dirs.sort(key=lambda x: int(x.name))

    for major_dir in major_round_dirs:
        conv_dirs = []
        for p in major_dir.iterdir():
            if p.is_dir() and p.name.startswith("conversation_"):
                idx = extract_number(p.name, "conversation_")
                if idx >= 1:
                    conv_dirs.append(p)

        conv_dirs.sort(key=lambda x: extract_number(x.name, "conversation_"))
        attempts.extend(conv_dirs)

        extra_dirs = []
        for p in major_dir.iterdir():
            if p.is_dir() and p.name.startswith("extra_patch_"):
                if (p / "patch.cpp").exists():
                    extra_dirs.append(p)

        extra_dirs.sort(key=lambda x: extract_number(x.name, "extra_patch_"))
        attempts.extend(extra_dirs)

    return attempts


def process_bug(bug_dir: Path, apr_tool: str, mode: str):
    data = {}
    data["bug_path"] = str(bug_dir)

    # gumtree
    gumtree_path = bug_dir / "gumtree_result.json"
    gumtree_json = load_json_safe(gumtree_path)
    gumtree_info = parse_gumtree(gumtree_json)
    data["insert_count"] = gumtree_info["insert"]
    data["delete_count"] = gumtree_info["delete"]
    data["update_count"] = gumtree_info["update"]
    data["move_count"] = gumtree_info["move"]

    # hunk
    hunk_path = bug_dir / "hunk_info.json"
    hunk_json = load_json_safe(hunk_path)
    hunk_info = parse_hunk(hunk_json)
    data["hunk_type"] = hunk_info["hunk_type"]
    data["buggy_line_number"] = hunk_info["buggy_line_number"]

    cc_root = bug_dir / apr_tool / mode
    attempts = collect_attempt_dirs(cc_root)

    final_status = "unfixed"
    first_correct_round = ""

    for i in range(MAX_ROUNDS):
        data[f"round_{i + 1}"] = "not_found"

    for i, attempt_dir in enumerate(attempts[:MAX_ROUNDS]):
        result_path = attempt_dir / "result.txt"
        result = read_result(result_path)
        data[f"round_{i + 1}"] = result

        if result == "correct":
            final_status = "fixed"
            first_correct_round = i + 1

            for j in range(i + 1, MAX_ROUNDS):
                data[f"round_{j + 1}"] = "not_run"
            break

    data["attempt_count"] = min(len(attempts), MAX_ROUNDS)
    data["total_discovered_attempts"] = len(attempts)
    data["first_correct_round"] = first_correct_round
    data["final_status"] = final_status

    return data


def main():
    fixed_file = "ChatRepair Llama-405b WithBL Bugs Fixed.txt"
    unfixed_file = "ChatRepair Llama-405b WithBL Bugs Unfixed.txt"

    apr_tool = "ChatRepair_Llama-405B"
    mode = "With_Bug_Location"

    bugs = []
    bugs += read_bug_list(fixed_file)
    bugs += read_bug_list(unfixed_file)

    print(f"Total bugs: {len(bugs)}")

    results = []
    for bug in bugs:
        try:
            row = process_bug(bug, apr_tool, mode)
            results.append(row)
        except Exception as e:
            print(f"Error processing {bug}: {e}")

    output_file = "analysis.csv"

    fieldnames = [
        "bug_path",
        "hunk_type",
        "buggy_line_number",
        "insert_count",
        "delete_count",
        "update_count",
        "move_count",
        "attempt_count",
        "total_discovered_attempts",
    ]

    for i in range(MAX_ROUNDS):
        fieldnames.append(f"round_{i + 1}")

    fieldnames.extend([
        "first_correct_round",
        "final_status",
    ])

    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"Saved to {output_file}")


if __name__ == "__main__":
    main()