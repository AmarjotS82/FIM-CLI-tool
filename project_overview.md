# Project Overview

## Overview
This program is a command line tool with custom commands that parses user input for necessary information such as the path to the log file. When the user starts the command line tool a background process uses the provided file path to start reading from the log file. It then writes hashed log file content  to a proof file. Once this tool has been started the user can then use the report command to see if the file has been tampered with. I have a separate script to help simulate burst writes where thousands of lines are appended to the log file at once. Another script I have is to test incomplete writes where a line doesn’t end with the new line character. The last script is to test the security of the application making sure all modifications are detected and that an attacker can’t decrypt the proof file. Finally, if the user ever wants to stop the background process themselves they can use the stop command. 

## Setup before you run:
Make sure you are running on a Linux device
Check to see if you have Python installed:
		
        python3 --version 
If not install python using a command for your distribution (Ubuntu example):
		
        sudo apt install -y python3 python3-pip python3-venv

Make sure you have downloaded the `test_log_file.log`. The file should be in a directory where no root permissions are needed to avoid issues with reading from the log file or executing the test scripts.

## Project Architecture
This program consists of the following components:
- CLI Tool: accepts user commands to start the monitoring and check for any modifications. The monitoring is done by the background process that this tool spawns. Finally, when prompted to the tool reports any modifications to the user in the console by reading the log file and  comparing the hashes in the proof file. 
- Background Process: Once started by the CLI tool it will read the existing lines in the log file and write the hash of a line into a proof file. It then monitors the file for appends or other  modifications and hashes them. 
- Log File: The file that is being monitored and will be read from by the background process. 
- Proof file: This will contain the hashed log file content for future reference by the CLI. 

Refer to `project_architecture_security.md` for a more detailed explanation of the architecture and security of the program.

## Testing
There are three test scripts to simulate burst writes to see if the background process can keep up, incomplete writes, and detecting modifications.

Refer to the `testing.md` for how to test the program.