import argparse
import getpass
import hmac
import inspect
from multiprocessing import Process
import signal
import sys
import os
import time
import hashlib


PID_FILE = "./fim_tool.pid"
STATIC_SALT = b"fim-tool-salt"

def create_initial_key(secret):
    return hashlib.pbkdf2_hmac(
        "sha256",
        secret.encode("utf-8"),
        STATIC_SALT,
        iterations=100000,
    )

def generate_key_and_hash(current_key, prev_hash, line_bytes) :
    next_key = hashlib.sha256(current_key).digest()

    mac = hmac.new(next_key, line_bytes + prev_hash, hashlib.sha256)
    hashed_line_bytes = mac.digest()

    return next_key, hashed_line_bytes

def background_process_work(logfile, proof_file, initial_key):

    sys.stdout = open(os.devnull, "w")
    sys.stderr = open(os.devnull, "w")
    sys.stdin = open(os.devnull, "r")

    key = initial_key
    prev_hash = hashlib.sha256(key).digest()

    with open(logfile, "rb") as log_file, open(proof_file, "a", encoding="utf-8") as proof:
        current_inode = os.fstat(log_file.fileno()).st_ino

        for line in log_file:
            next_key, hashed_line_bytes = generate_key_and_hash(key, prev_hash, line)
            proof.write(f"{hashed_line_bytes.hex()}\n")
            key = next_key
            prev_hash = hashed_line_bytes
        proof.flush()

        last_offset = log_file.tell()
        read_buffer = bytearray()
        message_size = 1024 * 4
        baseline_frozen = False

        while True:
            try:
                path_stat = os.stat(logfile)
                fd_stat = os.fstat(log_file.fileno())
            except FileNotFoundError:
                time.sleep(0.1)
                continue

            if fd_stat.st_size < last_offset or path_stat.st_ino != current_inode:
                baseline_frozen = True
  
                if path_stat.st_ino != current_inode:
                    log_file.close()
                    log_file = open(logfile, "rb")
                    current_inode = path_stat.st_ino

            if baseline_frozen:
                time.sleep(0.1)
                continue

            chunk = log_file.read(message_size)
            if not chunk:
                time.sleep(0.1)
                continue

            last_offset = log_file.tell()
            read_buffer.extend(chunk)
            while b"\n" in read_buffer:
                complete_line_index = read_buffer.index(b"\n")
                complete_line = bytes(read_buffer[:complete_line_index + 1])

                next_key, hashed_line_bytes = generate_key_and_hash(key, prev_hash, complete_line)
                proof.write(f"{hashed_line_bytes.hex()}\n")
                proof.flush()
                key = next_key
                prev_hash = hashed_line_bytes
                del read_buffer[:complete_line_index + 1]

def shutdown_background_process():
    if not os.path.exists(PID_FILE):
        print("File not found")
        return

    with open(PID_FILE, "r", encoding="utf-8") as pid_file:
        try:
            pid = int(pid_file.read().strip())
        except ValueError:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
            sys.exit("Error: Corrupted PID file")
        
        try:
            os.kill(pid, signal.SIGTERM)

            for _ in range(10):
                try:
                    os.kill(pid, 0)
                    time.sleep(0.5)
                except OSError:
                    break
            print("background process has been stopped")
        except ProcessLookupError:
            print("Error: process has already been terminated")
        except PermissionError:
            sys.exit("Error: permission denied when trying to terminate process")
        finally:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)

def verify_all_files_exist(log_file_path, proof_file_path):
    if not os.path.exists(PID_FILE):
        sys.exit("Error: PID file not found")

    if not os.path.exists(log_file_path):
        sys.exit("Error: log file not found")

    if not os.path.exists(proof_file_path):
        sys.exit("Error: proof file not found")

def handle_start_program(args):
    log_file_path = args.logfile
    proof_file_path = "./proof.proof"

    if not os.path.exists(log_file_path):
        sys.exit("Error: log file not found")

    if os.path.exists(PID_FILE):
        with open(PID_FILE, "r", encoding="utf-8") as pid_file:
                try:
                    pid = int(pid_file.read().strip())
                except ValueError:
                    if os.path.exists(PID_FILE):
                        os.remove(PID_FILE)
                    sys.exit("Error: Corrupted PID file")
        try:
            os.kill(pid, 0) 
            print("Background process is already running for the command line tool! Use the stop command if you want to restart the tool!")
            return
        except ProcessLookupError:
            print("Background process not running restarting command line tool")
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)

    secret = getpass.getpass("Provide secret: ")
    confirm = getpass.getpass("Confirm secret: ")

    if not secret or not confirm:
        sys.exit("Error: Secret or confimation cannot be empty.")  

    if secret != confirm:
        sys.exit("Error: Secret or confimation are not equal")
    
    initial_key = create_initial_key(secret)
    del secret
    
    p = Process(
        target=background_process_work, 
        args=(args.logfile, proof_file_path, initial_key),
        daemon=False  
    )
    p.start()

    with open(PID_FILE, "w") as f:
        f.write(str(p.pid))

    print(f"Monitoring {log_file_path}!")
    os._exit(0)


def handle_report_file_status(args):
    log_file_path = args.logfile
    proof_file_path = "./proof.proof"

    verify_all_files_exist(log_file_path, proof_file_path)

    secret = getpass.getpass("Enter secret: ")

    if not secret:
        sys.exit("Error: Secret cannot be empty.")  

    key = create_initial_key(secret)
    prev_hash = hashlib.sha256(key).digest()

    with open(log_file_path, "rb") as log_file, open(proof_file_path, "r", encoding="utf-8") as proof_file:
        proof_hashes = [line.strip() for line in proof_file if line.strip()]
        log_lines = log_file.readlines()

    num_total_proof_lines = len(proof_hashes)
    num_total_log_lines = len(log_lines)

    has_incomplete_eof = (num_total_log_lines > 0) and (not log_lines[-1].endswith(b"\n"))
    completed_log_count = num_total_log_lines 
    if has_incomplete_eof:
        completed_log_count = num_total_log_lines - 1 

    compare_limit = min(num_total_proof_lines, completed_log_count)

    for i in range(compare_limit):
        verified_lines = i + 1
        log_line = log_lines[i]
        expected_hash = proof_hashes[i]

        next_key, hashed_line_bytes = generate_key_and_hash(key, prev_hash, log_line)
        if not hmac.compare_digest(hashed_line_bytes.hex(), expected_hash):
            clean_preview = log_line.strip().decode("utf-8", errors="replace")

            if completed_log_count < num_total_proof_lines:
                deleted_count = num_total_proof_lines - completed_log_count
                print(f"Status: Tampering detected (DELETION) — {deleted_count} line(s) deleted starting at line {verified_lines}.")
            elif completed_log_count > num_total_proof_lines:
                inserted_count = completed_log_count - num_total_proof_lines
                print(f"Status: Tampering detected (INSERTION) — {inserted_count} line(s) inserted starting at line {verified_lines}: '{clean_preview}'")
            else:
                print(f"Status: Tampering detected (IN-PLACE MODIFICATION) on line {verified_lines}: '{clean_preview}'")
            return

        key = next_key
        prev_hash = hashed_line_bytes


    if completed_log_count < num_total_proof_lines:
        deleted_count = num_total_proof_lines - completed_log_count
        print(f"Status: Tampering detected (DELETION) — {deleted_count} line(s) deleted starting at line {completed_log_count + 1}.")
        return

    if completed_log_count > num_total_proof_lines:
        unverified_count = completed_log_count - num_total_proof_lines
        print(f"Status: Log file has been tampered with: {unverified_count} unauthorized appended line(s) detected starting at line {num_total_proof_lines + 1}")
        return

    if has_incomplete_eof:
        print(f"Status: Baseline verified (lines 1-{num_total_proof_lines}). Incomplete write pending in buffer at EOF.")
        return

    print("Status: Log file has not been tampered with")
            
        


def build_parser():
    parser = argparse.ArgumentParser(
        prog="fim-tool",
        description="Forward-secure, line-by-line log integrity monitoring CLI.",
        epilog="Use 'fim-tool <command> --help' for details on a specific subcommand.",
    )

    subparsers = parser.add_subparsers(
        title="Commands",
        dest="command",
        required=True,
        help="Action to perform",
    )

    parser_start = subparsers.add_parser(
        "start", 
        help="Start program to monitor a log file"
    )
    parser_start.add_argument("-lf","--logfile", type=str, required=True, help="Path to log file that will be monitored")
    parser_start.set_defaults(func=handle_start_program)

    parser_report = subparsers.add_parser(
        "report", help="Report staus on whether log file has been modified")
    parser_report.add_argument("-lf","--logfile", type=str, required=True, help="Path to log file that will be monitored")
    parser_report.set_defaults(func=handle_report_file_status)

    parser_stop_monitoring = subparsers.add_parser(
            "stop", help="Stop monitoring the log file")
    parser_stop_monitoring.set_defaults(func=shutdown_background_process)

    return parser

def main():
    parser = build_parser()
    args = parser.parse_args()
    sig = inspect.signature(args.func)
    if len(sig.parameters) == 0:
        args.func()
    else:
        args.func(args)

if __name__ == "__main__":
    main()