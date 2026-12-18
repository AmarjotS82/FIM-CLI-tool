
# Testing
For testing you will need the following test scripts downloaded: `benchmark_writes.py`, `incomplete_writes_test.py`, and `test_tampering.py`.

### Testing burst writes:
1. Startup the command line tool and background process using the command: 

        python3 command_line_tool.py start -lf <path-to-log-file> 
2. You should see a proof.proof file and a fim-tool.pid file in your current directory after running the ‘ls’ command

3. See if the initial content inside the log file has been read and written to the proof file:

        cat ./proof.proof
4. To verify the correct content was hashed run: 

        python3 command_line_tool.py report -lf <path-to-log-file> 
5. To simulate burst writes where multiple writes are coming in at once run: 

        python3 benchmark_writes.py <path-to-log-file> <number-of-workers> <number-of-lines-written-by-each-worker>
6. See if the benchmark script appended new content to the log and proof files:

    cat <path-to-log-file>
    cat ./proof.proof
7. Verify the new content was correctly hashed:
python3 command_line_tool.py report -lf <path-to-log-file>


### Testing incomplete writes:
1. Startup the command line tool and background process using the command: 

        python3 command_line_tool.py start -lf <path-to-log-file> 
2. You should see a proof.proof file and a fim-tool.pid file in your current directory after running the ‘ls’ command
3. See if the initial content inside the log file has been read and written to the proof file:

        cat ./proof.proof
4. To verify the correct content was hashed run: 
python3 command_line_tool.py report -lf <path-to-log-file> 
5. Simulate incomplete writes by running the script:

        python3 ./incomplete_writes_test.py <path-to-log-file> <seconds-to-delay-write>
6. The final test will simulate a delayed message while the delay is occurring:
    1. check the log file and you should see a line in the log file 
			
                cat <path-to-log-file> 
	    Output last line: “Test message that doesn't end in”
    2. Then check the proof file and see one less line since the message isn’t complete
		
            cat ./proof.proof
    3. Run the report command to see that the status works for incomplete lines

            python3 command_line_tool.py report -lf <path-to-log-file> 

7. Once the delay has stopped check the proof file to now see the corresponding hash for the completed message.

        cat ./proof.proof 
		python3 command_line_tool.py report -lf <path-to-log-file> 
8. Check the log file to see that the complete message was written 

        cat <path-to-log-file>
Should see “Test message that doesn't end in new line”

### Testing attacker tampering log file:
1. Startup the command line tool and background process using the command: 

        python3 command_line_tool.py start -lf <path-to-log-file> 
2. You should see a proof.proof file and a fim-tool.pid file in your current directory after running the ‘ls’ command
3. See if the initial content inside the log file has been read and written to the proof file:

        cat ./proof.proof
4. To verify the correct content was hashed run: 

        python3 command_line_tool.py report -lf <path-to-log-file> 
5. Simulate malicious user modifying the file:

        python3 ./test_tampering.py <path-to-log-file> 

If at any point you want to stop the background process and restart the testing you can use the command: python3 command_line_tool.py stop