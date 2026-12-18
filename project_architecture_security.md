# Project Architecture and Security

## Architecture
This project consists of four  components designed to detect and pinpoint log tampering in a Linux environment without disrupting administrator workflows:

- Command-Line Interface (CLI) Tool: A Python-based entry point that accepts user subcommands (start, report, stop) and file path flags. It spawns the background worker and performs file integrity verification by comparing the live log file against the stored proof file.

- Background Monitoring Process: A single detached daemon process spawned by the CLI that runs continuously without blocking the terminal. It reads newly appended log entries through a buffer and writes only when a complete newline delimiter is received. 

- Proof File: A baseline file that stores the hashed log file content. It allows us to verify the file's integrity without storing a completely new file.

- Log File: The log file read by the background process that is hashed. 

These components support an incident response team member by providing lightweight, continuous baseline generation alongside tampering detection.

## Security
To ensure that even an attacker with local access cannot silently alter previous log entries or forge hashes in the proof file, the system uses a forward HMAC chain. It initializes the key using PBKDF2-HMAC-SHA256 and a user supplied secret. This secret is passed through the terminal and can't be seen in the terminal's history. The key is then used to creates the initial hash when hashing log file content. For each line in the log file the current key is generated using the previous key and overwrites that value. This key is then passed along with the current line content and the hash of the previous line to a Hash-based Message Authentication Code (HMAC-SHA256). This concatenates all three values to create a new hash making it impossible for an attacker to get previous hashes in the chain with the current key.
