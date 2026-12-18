import os
import subprocess
import sys
import time

FIM_SCRIPT = "./command_line_tool.py"
PROOF_FILE = "./proof.proof"
PID_FILE = "./fim_tool.pid"
SECRET = "test"


def get_baseline_log_file_content(test_log_file_path):
    if not os.path.exists(test_log_file_path):
        sys.exit(f"Error: '{test_log_file_path}' does not exist. Create or populate it first.")

    with open(test_log_file_path, "r", encoding="utf-8") as f:
        baseline_lines = f.readlines()

    if len(baseline_lines) < 3:
        sys.exit(f"Error: '{test_log_file_path}' needs at least 3 lines to run middle/line-3 tests.")

    with open(PROOF_FILE, "r", encoding="utf-8") as pf:
        proof_count = sum(1 for line in pf if line.strip())
        if proof_count == len(baseline_lines):
            return baseline_lines

    raise TimeoutError("Background monitor did not finish baseline hashing in time.")


def reset_log_to_baseline(test_log_file_path, baseline_lines):
    with open(test_log_file_path, "w", encoding="utf-8") as f:
        f.writelines(baseline_lines)


def run_report(test_log_file_path: str) -> str:
    proc = subprocess.run(
        [sys.executable, FIM_SCRIPT, "report", "-lf", test_log_file_path],
        input=f"{SECRET}\n",
        text=True,
        capture_output=True,
        start_new_session=True,  # Detaches /dev/tty so getpass reads `input` automatically
    )
    return (proc.stdout + proc.stderr).strip()

def test_middle_deletion(TEST_LOG):
    with open(TEST_LOG, "r", encoding="utf-8") as f:
        lines = f.readlines()
    del lines[1]
    with open(TEST_LOG, "w", encoding="utf-8") as f:
        f.writelines(lines)

def test_trailing_deletion(TEST_LOG):
    with open(TEST_LOG, "r", encoding="utf-8") as f:
        lines = f.readlines()
    del lines[-1]
    with open(TEST_LOG, "w", encoding="utf-8") as f:
        f.writelines(lines)

def test_insertion(TEST_LOG):
    with open(TEST_LOG, "r", encoding="utf-8") as f:
        lines = f.readlines()
    lines.insert(1, "2026-11-29T20:00:01 host sshd[999]: Fake injected line\n")
    with open(TEST_LOG, "w", encoding="utf-8") as f:
        f.writelines(lines)

def test_modification(TEST_LOG):
    with open(TEST_LOG, "r", encoding="utf-8") as f:
        lines = f.readlines()
    lines[2] = "2026-11-29T20:00:03 host sudo[103]: alice : COMMAND=/bin/bash\n"
    with open(TEST_LOG, "w", encoding="utf-8") as f:
        f.writelines(lines)

def test_unauthorized_append(TEST_LOG):
    with open(TEST_LOG, "a", encoding="utf-8") as f:
        f.write("2026-11-29T20:00:06 host sshd[666]: Unauthorized trailing append\n")

def run_tests():
    TEST_LOG = sys.argv[1]

    baseline_lines = get_baseline_log_file_content(TEST_LOG)
    print(f"[+] Captured baseline ({len(baseline_lines)} lines) from {TEST_LOG}\n")

    scenarios = []

    scenarios.append(("Middle Line Deletion (Line 2)", test_middle_deletion, "DELETION"))
    scenarios.append(("Trailing Line Deletion (Last Line)", test_trailing_deletion, "DELETION"))
    scenarios.append(("In-Place Modification (Line 3)", test_modification, "IN-PLACE MODIFICATION"))
    scenarios.append(("Line Insertion (Line 2)", test_insertion, "INSERTION"))
    scenarios.append(("Unauthorized EOF Append", test_unauthorized_append, "unauthorized appended"))

    passed = 0
    for name, mutate_fn, expected_substring in scenarios:
        print(f"[*] Running: {name}")
        reset_log_to_baseline(TEST_LOG, baseline_lines)
        mutate_fn(TEST_LOG)
        output = run_report(TEST_LOG)
        print(f"    Output: {output}")

        if expected_substring in output:
            print("    [PASS]\n")
            passed += 1
        else:
            print(f"    [FAIL] Expected substring '{expected_substring}' in output.\n")

    print(f"Results: {passed}/{len(scenarios)} tests passed.")
    print(f"Used secret: {SECRET}")
    sys.exit(0 if passed == len(scenarios) else 1)


if __name__ == "__main__":
    run_tests()