from pathlib import Path
from difflib import SequenceMatcher
import re


def read_bug_list(file_path):
    bugs = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                bugs.append(Path(line))
    return bugs


def read_lines(source: Path):
    try:
        text = source.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None

    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    text = re.sub(r"//.*", "", text)

    lines = text.splitlines()
    lines = [line.strip() for line in lines if line.strip() != ""]
    return lines


def compute_consistency(patch_path: Path, target_path: Path):
    patch_lines = read_lines(patch_path)
    target_lines = read_lines(target_path)

    if patch_lines is None or target_lines is None:
        return None

    if len(patch_lines) == 0:
        return 0.0

    matcher = SequenceMatcher(None, patch_lines, target_lines)

    matched_patch_lines = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            matched_patch_lines += (i2 - i1)

    return matched_patch_lines / len(patch_lines)


def get_all_patch_paths(bug_dir: Path, apr_tool: str, mode: str):
    root = bug_dir / apr_tool / mode
    patch_paths = []

    if not root.exists():
        return patch_paths

    for sub in root.rglob("*"):
        if not sub.is_dir():
            continue

        patch_path = sub / "patch.cpp"
        if patch_path.exists():
            patch_paths.append(patch_path)

    return patch_paths


def main():
    fixed_file = "ChatRepair Deepseek Without_Bug_Location Bugs Fixed.txt"
    unfixed_file = "ChatRepair Deepseek Without_Bug_Location Bugs Unfixed.txt"

    apr_tool = "ChatRepair_Deepseek"
    mode = "Without_Bug_Location"

    bugs = []
    bugs += read_bug_list(fixed_file)
    bugs += read_bug_list(unfixed_file)

    total_patches = 0

    # consistency
    total_consistency_sum = 0.0
    total_consistency_count = 0

    bug_avg_sum_global = 0.0
    bug_avg_count_global = 0

    total_patch_lines_sum = 0
    total_patch_lines_count = 0

    total_bug_lines = 0
    bug_with_patch_count = 0

    missing_target = 0

    for bug in bugs:
        target = bug / "incorrect_with_FL.cpp"
        if not target.exists():
            missing_target += 1
            continue

        patch_paths = get_all_patch_paths(bug, apr_tool, mode)

        if len(patch_paths) > 0:
            target_lines = read_lines(target)
            if target_lines is not None:
                total_bug_lines += len(target_lines)
                bug_with_patch_count += 1

        total_patches += len(patch_paths)

        bug_consistency_sum = 0.0
        bug_consistency_count = 0

        for patch_path in patch_paths:
            patch_lines = read_lines(patch_path)
            if patch_lines is None:
                continue

            total_patch_lines_sum += len(patch_lines)
            total_patch_lines_count += 1

            consistency = compute_consistency(patch_path, target)
            if consistency is None:
                continue

            total_consistency_sum += consistency
            total_consistency_count += 1

            bug_consistency_sum += consistency
            bug_consistency_count += 1

        if bug_consistency_count > 0:
            bug_avg = bug_consistency_sum / bug_consistency_count
            bug_avg_sum_global += bug_avg
            bug_avg_count_global += 1

    print("===== RESULT =====")
    print(f"Total bugs: {len(bugs)}")
    print(f"Missing incorrect_with_FL.cpp: {missing_target}")
    print(f"Total patches: {total_patches}")

    if total_consistency_count > 0:
        print(f"Patch-level avg consistency (ALL): {total_consistency_sum / total_consistency_count:.4f}")
    else:
        print("Patch-level avg consistency (ALL): N/A")

    if bug_avg_count_global > 0:
        print(f"Bug-level avg consistency (ALL): {bug_avg_sum_global / bug_avg_count_global:.4f}")
    else:
        print("Bug-level avg consistency (ALL): N/A")

    if total_patch_lines_count > 0:
        print(f"Avg patch lines (ALL): {total_patch_lines_sum / total_patch_lines_count:.2f}")
    else:
        print("Avg patch lines (ALL): N/A")

    if bug_with_patch_count > 0:
        print(
            f"Avg incorrect_with_FL.cpp lines (bugs with patch): "
            f"{total_bug_lines / bug_with_patch_count:.2f}"
        )
    else:
        print("Avg incorrect_with_FL.cpp lines (bugs with patch): N/A")


if __name__ == "__main__":
    main()