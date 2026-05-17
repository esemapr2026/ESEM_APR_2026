import json
import csv
from pathlib import Path


MAX_ROUNDS = 11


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

    # rounds
    cc_root = bug_dir / apr_tool / mode
    final_status = "unfixed"
    first_correct_round = ""

    for i in range(MAX_ROUNDS):   # round_0 ~ round_9
        round_dir = cc_root / f"round_{i}"
        result_path = round_dir / "result.txt"

        result = read_result(result_path)
        data[f"round_{i}"] = result

        if result == "correct":
            final_status = "fixed"
            first_correct_round = i

            for j in range(i + 1, MAX_ROUNDS):
                data[f"round_{j}"] = "not_run"
            break

    data["first_correct_round"] = first_correct_round
    data["final_status"] = final_status
    return data


def main():
    fixed_file = "CodeCorrector Deepseek-V3.2 With_Partial_Bug_Location Bugs Fixed.txt"
    unfixed_file = "CodeCorrector Deepseek-V3.2 With_Partial_Bug_Location Bugs Unfixed.txt"
    apr_tool = "CodeCorrector_Deepseek"
    mode = "with_partial_FL"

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
    ]

    for i in range(MAX_ROUNDS):
        fieldnames.append(f"round_{i}")

    fieldnames.append("first_correct_round")
    fieldnames.append("final_status")

    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"Saved to {output_file}")


if __name__ == "__main__":
    main()