Team Dark Entry Engineering 
Department: Cyber Security 
First Division
1.محمد وسام رشاد عبدالمقصود
2.ابرار محمد رمضان ظهير 
3.روان محمد سمير نصر 
4.رحمه عمر شرف مصظفي 
5.مرمي محمد عبدالمنعم حسين





# SimOS — Terminal Operating System Simulator

A fully functional simulated operating system running in the terminal, built in Python.

## Features

### 1. Process Management
- **PCB (Process Control Block)** — tracks PID, name, state, priority, burst time, memory address, CPU time
- **Round Robin Scheduler** — configurable time quantum, preemptive scheduling
- **States:** NEW → READY → RUNNING → BLOCKED → TERMINATED
- **Commands:** `fork`, `kill`, `block`, `wake`, `schedule`, `ps`, `pinfo`, `pstats`, `quantum`

### 2. Memory Management
- **512 KB virtual memory pool**
- **First-Fit allocation** strategy
- **Automatic coalescing** of adjacent free blocks
- **Memory freed on process termination**
- **Commands:** `memmap`, `memstats`, `membar`

### 3. File System
- **Hierarchical in-memory virtual filesystem**
- **Default structure:** `/bin`, `/home`, `/tmp`, `/etc`, `/var`, `/dev`
- **Full CRUD:** create, read, write, delete, copy, move, rename
- **File metadata:** size, permissions, owner, timestamps
- **Commands:** `ls`, `cd`, `pwd`, `mkdir`, `touch`, `write`, `append`, `cat`, `rm`, `cp`, `mv`, `find`, `stat`, `tree`

### 4. I/O Device Management
- **Built-in devices:** keyboard, disk0, disk1, printer, network, display
- **Device states:** IDLE, BUSY, ERROR, OFFLINE
- **I/O request queue per device**
- **Interrupt simulation** — wakes blocked processes after I/O completes
- **Commands:** `lsdev`, `io`, `iorun`, `iorunall`, `irqlog`, `adddev`, `rmdev`, `devstatus`, `devlog`, `iostats`

## Running

```bash
cd os_sim
python3 main.py
```

## Example Session

```
$ fork browser 2 20 128    # Create process 'browser', priority 2, 20 burst, 128KB RAM
$ fork editor 1 10 64      # Create process 'editor'
$ ps                        # List processes
$ schedule 10               # Run scheduler for 10 ticks
$ membar                    # Visual memory usage bar
$ memmap                    # Detailed memory map
$ block 2 disk0             # Block process PID=2 waiting for disk I/O
$ io disk0 2 READ file.txt  # Submit I/O request
$ iorun disk0               # Process I/O → fires interrupt → wakes PID=2
$ irqlog                    # View interrupt history
$ mkdir /home/user/docs     # Create directory
$ write notes.txt Hello!    # Write to file
$ cat notes.txt             # Read file
$ tree                      # Show full filesystem tree
$ lsdev                     # List I/O devices
$ sysinfo                   # Full system overview
```

## Architecture

```
main.py              — Entry point
shell.py             — Shell / REPL / command dispatcher
process_manager.py   — PCB, scheduler, process lifecycle
memory_manager.py    — Memory allocation, fragmentation
file_system.py       — Virtual hierarchical filesystem
io_manager.py        — Device registry, I/O queues, interrupts
```
