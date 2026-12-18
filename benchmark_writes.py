import os
import sys
import concurrent.futures
import datetime
import threading
import time

def count_lines(filepath: str) -> int:
    if not os.path.exists(filepath):
        return 0
    with open(filepath, "rb") as f:
        return sum(1 for _ in f)

def test_latency(log_file_path, num_of_workers,barrier,total_num_of_lines_written, proof_path: str, max_allowed_seconds: float = 5.0):
    initial_proof_count = count_lines(proof_path)
    
    start_time = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=num_of_workers) as executor:
        threads = []
        for i in range(total_num_of_lines_written):
            task = executor.submit(append_lines, i, log_file_path, barrier)
            threads.append(task)
        concurrent.futures.wait(threads)

    target_count = initial_proof_count + 1

    while True:
        elapsed = time.perf_counter() - start_time
        
        if count_lines(proof_path) >= target_count:
            if elapsed <= max_allowed_seconds:
                print(f"[PASS] Synced in {elapsed:.3f}s (under {max_allowed_seconds}s limit).")
                return True
            else:
                print(f"[FAIL] Synced, but took {elapsed:.3f}s (exceeded {max_allowed_seconds}s limit).")
                return False

        if elapsed > max_allowed_seconds:
            print(f"[FAIL] Timed out after {elapsed:.3f}s! Proof file did not update.")
            return False

        time.sleep(0.05)

def append_lines(worker_id, file_path, barrier):
    barrier.wait()
    timestamp = datetime.datetime.now().isoformat()
    log_entry = f"{timestamp} ubuntu-srv app-daemon[{1000 + worker_id}]: Synthetic concurrent payload from writer : {worker_id}\n"

    with open(file_path, "a", encoding='utf-8') as file:
        file.write(log_entry)
        file.flush()

def main(argv):
    log_file_path = argv[0]

    num_of_workers = int(argv[1])
    num_of_lines_written = int(argv[2])
    total_num_of_lines_written = num_of_lines_written * num_of_workers

    barrier = threading.Barrier(num_of_workers)

    test_latency(log_file_path, num_of_workers, barrier, total_num_of_lines_written, "./proof.proof", 2)
    print(f"Successfuly simulated {total_num_of_lines_written} burst writes!")
        

if __name__ == "__main__":
    main(argv=sys.argv[1:])