import hashlib
from locale import atoi
import os
import sys
import time

TARGET_PROOF = "./proof.proof"


def get_proof_lines(proof_path: str):
    """Returns non-empty lines from the proof file."""
    if not os.path.exists(proof_path):
        return []
    with open(proof_path, "r", encoding="utf-8") as pf:
        return [l.strip() for l in pf if l.strip()]

def test_multiple_incomplete_writes():
    TARGET_LOG = sys.argv[1]
    print("[*] Starting multi-stage incomplete write test...")
    print(f"[*] Target log: {TARGET_LOG}")
    print(f"[*] Target proof: {TARGET_PROOF}")


    print("[!] Ensure your background monitor is running against this file now.")
    print(f"    Command: python3 command_line_tool.py start -lf {TARGET_LOG}")
    input("[?] Press Enter once your monitor worker is running...")

    test_scenarios = [
        {
            "name": "Line 1 (Split in 2 parts)",
            "fragments": [
                b"2026-11-03T10:00:01 ubuntu-srv app[101]: Starting batch job ",
                b"with ID=847291.\n",
            ],
        },
        {
            "name": "Line 2 (Split in 3 parts)",
            "fragments": [
                b"2026-11-03T10:00:02 ubuntu-srv app[102]: Processing sub-payload ",
                b"chunk_alpha ",
                b"and finalizing checksum.\n",
            ],
        },
        {
            "name": "Line 3 (Split with tiny partial chunks)",
            "fragments": [
                b"2026-11-03T10:00:03 ubuntu-srv app[103]: Final status ",
                b"O",
                b"K",
                b"\n",
            ],
        },
    ]

    for scenario_idx, scenario in enumerate(test_scenarios, start=1):
        print(f"\n==========================================")
        print(f"[*] Running Scenario {scenario_idx}: {scenario['name']}")
        print(f"==========================================")

        full_expected_line = b"".join(scenario["fragments"])
        expected_hash = hashlib.sha256(full_expected_line).hexdigest()

        baseline_proof = get_proof_lines(TARGET_PROOF)
        baseline_count = len(baseline_proof)

        incomplete_fragments = scenario["fragments"][:-1]
        final_fragment = scenario["fragments"][-1]

        for part_num, frag in enumerate(incomplete_fragments, start=1):
            print(f"  [+] Appending fragment {part_num}/{len(scenario['fragments'])} (no newline, {len(frag)} bytes)...")
            with open(TARGET_LOG, "ab") as f:
                f.write(frag)
                f.flush()

            time.sleep(0.3)

            current_proof = get_proof_lines(TARGET_PROOF)
            if len(current_proof) > baseline_count:
                new_entries = len(current_proof) - baseline_count
                print(f"  [FAIL] Monitor hashed incomplete data prematurely! Proof grew by {new_entries} entries.")
                return False
            else:
                print(f"  [PASS] Fragment buffered: proof count remained steady at {baseline_count}.")

        print(f"  [+] Appending final fragment (contains newline, {len(final_fragment)} bytes)...")
        with open(TARGET_LOG, "ab") as f:
            f.write(final_fragment)
            f.flush()

        time.sleep(0.5)

        after_proof = get_proof_lines(TARGET_PROOF)
        new_entries = len(after_proof) - baseline_count
        
        if new_entries != 1:
            print(f"  [FAIL] Expected exactly 1 new hash, but found {new_entries} new entries!")
            return False

        latest_hash = after_proof[-1]
        if latest_hash == expected_hash:
            print(f"  [PASS] Hash matches expected digest: {latest_hash}")
        else:
            print(f"  [FAIL] Hash mismatch! Expected {expected_hash}, got {latest_hash}")
            return False


    num_of_seconds = atoi(sys.argv[2])
    print(f"\n==========================================")
    print(f"[*] Running Scenario 4: Long delay write ({num_of_seconds} seconds)")
    print(f"==========================================")
    
    frag1 = b"Test message that doesn't end in"
    frag2 = b" new line\n"
    scenario4_expected_line = frag1 + frag2
    scenario4_expected_hash = hashlib.sha256(scenario4_expected_line).hexdigest()

    s4_baseline_count = len(get_proof_lines(TARGET_PROOF))

    with open(TARGET_LOG, "ab") as f:
        f.write(frag1)
        f.flush()

    print(f"[*] Fragment written; waiting {num_of_seconds} seconds...")
    time.sleep(num_of_seconds)

    mid_proof = get_proof_lines(TARGET_PROOF)
    if len(mid_proof) > s4_baseline_count:
        print(f"  [FAIL] Scenario 4 prematurely hashed partial write!")
        return False

    with open(TARGET_LOG, "ab") as f:
        f.write(frag2)
        f.flush()

    time.sleep(0.5)

    after_proof = get_proof_lines(TARGET_PROOF)
    new_entries = len(after_proof) - s4_baseline_count
    
    if new_entries != 1:
        print(f"  [FAIL] Expected exactly 1 new hash, but found {new_entries} new entries!")
        return False

    latest_hash = after_proof[-1]
    if latest_hash == scenario4_expected_hash:
        print(f"  [PASS] Hash matches expected digest: {latest_hash}")
    else:
        print(f"  [FAIL] Hash mismatch! Expected {scenario4_expected_hash}, got {latest_hash}")
        return False

    print("\n[+] All multi-stage incomplete write tests passed successfully!")
    return True


if __name__ == "__main__":
    test_multiple_incomplete_writes()