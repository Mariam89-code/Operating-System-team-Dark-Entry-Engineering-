"""
SimOS Shell - Terminal Interface
All commands for process, memory, file system, and I/O management.
"""

import os
import sys
import shlex

from process_manager import ProcessManager
from memory_manager import MemoryManager
from file_system import FileSystem
from io_manager import IOManager


# ANSI colors
class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    RED    = "\033[91m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    BLUE   = "\033[94m"
    CYAN   = "\033[96m"
    WHITE  = "\033[97m"
    DIM    = "\033[2m"
    MAGENTA= "\033[95m"


def color(text, *codes):
    return "".join(codes) + str(text) + C.RESET


def table(headers, rows, col_widths=None):
    """Render an ASCII table"""
    if not rows:
        return color("  (empty)", C.DIM)
    if col_widths is None:
        col_widths = [max(len(str(h)), max((len(str(r.get(h, ""))) for r in rows), default=0))
                      for h in headers]
    sep = "+" + "+".join("-" * (w + 2) for w in col_widths) + "+"
    header_row = "|" + "|".join(
        color(f" {h:<{w}} ", C.BOLD, C.CYAN) for h, w in zip(headers, col_widths)
    ) + "|"
    lines = [sep, header_row, sep]
    for row in rows:
        line = "|" + "|".join(f" {str(row.get(h, '')):<{w}} " for h, w in zip(headers, col_widths)) + "|"
        lines.append(line)
    lines.append(sep)
    return "\n".join(lines)


BANNER = f"""
{C.CYAN}{C.BOLD}
  ███████╗██╗███╗   ███╗ ██████╗ ███████╗
  ██╔════╝██║████╗ ████║██╔═══██╗██╔════╝
  ███████╗██║██╔████╔██║██║   ██║███████╗
  ╚════██║██║██║╚██╔╝██║██║   ██║╚════██║
  ███████║██║██║ ╚═╝ ██║╚██████╔╝███████║
  ╚══════╝╚═╝╚═╝     ╚═╝ ╚═════╝ ╚══════╝
{C.RESET}{C.YELLOW}  Simulated Operating System v1.0{C.RESET}
{C.DIM}  Type 'help' to see available commands.{C.RESET}
"""


HELP_TEXT = {
    "PROCESS MANAGEMENT": {
        "ps":            "List running processes",
        "ps -a":         "List all processes (including terminated)",
        "fork <name> [priority] [burst] [mem_kb]": "Create a new process",
        "kill <pid>":    "Terminate a process",
        "block <pid>":   "Block a process (simulate I/O wait)",
        "wake <pid>":    "Wake a blocked process",
        "schedule [n]":  "Run scheduler for N ticks (default 1)",
        "pinfo <pid>":   "Show detailed process info",
        "pstats":        "Show process manager statistics",
        "quantum <n>":   "Set Round Robin time quantum",
    },
    "MEMORY MANAGEMENT": {
        "memmap":        "Show memory allocation map",
        "memstats":      "Show memory usage statistics",
        "membar":        "Show ASCII memory usage bar",
    },
    "FILE SYSTEM": {
        "ls [path]":     "List directory contents",
        "pwd":           "Print working directory",
        "cd <path>":     "Change directory",
        "mkdir <path>":  "Create directory",
        "touch <file>":  "Create empty file",
        "write <file> <content>": "Write content to file",
        "append <file> <content>": "Append content to file",
        "cat <file>":    "Read file contents",
        "rm <path>":     "Remove file",
        "rm -r <path>":  "Remove directory recursively",
        "cp <src> <dst>":"Copy file",
        "mv <src> <dst>":"Move/rename file",
        "find <name>":   "Search for file/dir by name",
        "stat <path>":   "Show file/directory metadata",
        "tree":          "Show filesystem tree",
    },
    "I/O DEVICES": {
        "lsdev":         "List all I/O devices",
        "devlog <name>": "Show device event log",
        "devstatus <name> <status>": "Set device status (IDLE/BUSY/ERROR/OFFLINE)",
        "adddev <name> <type>": "Add new device (type: input/output/storage/network/display)",
        "rmdev <name>":  "Remove a device",
        "io <device> <pid> <op> [data]": "Submit I/O request",
        "iorun <device>":"Process next I/O request on device",
        "iorunall":      "Process all pending I/O requests",
        "irqlog":        "Show interrupt log",
        "iostats":       "Show I/O statistics",
    },
    "SHELL": {
        "help [topic]":  "Show help (topic: proc/mem/fs/io)",
        "sysinfo":       "Show system overview",
        "clear":         "Clear screen",
        "history":       "Show command history",
        "exit / quit":   "Exit SimOS",
    },
}


class Shell:
    def __init__(self):
        self.memory = MemoryManager(total_kb=512)
        self.pm = ProcessManager(memory_manager=self.memory)
        self.fs = FileSystem()
        self.io = IOManager(process_manager=self.pm)
        self.history = []
        self.running = True

    def prompt(self):
        cwd = self.fs.pwd()
        running = self.pm.running_process
        pid_str = color(f"[cpu:{running}]", C.GREEN) if running else color("[cpu:idle]", C.DIM)
        return f"{color('simos', C.CYAN)}{color(':', C.WHITE)}{color(cwd, C.YELLOW)} {pid_str} {color('$', C.BOLD)} "

    def run(self):
        print(BANNER)
        # Print MOTD
        content, _ = self.fs.read("/etc/motd")
        if content:
            print(color(content, C.DIM))

        while self.running:
            try:
                line = input(self.prompt()).strip()
                if not line:
                    continue
                self.history.append(line)
                self.dispatch(line)
            except (KeyboardInterrupt, EOFError):
                print()
                self.dispatch("exit")

    def dispatch(self, line):
        try:
            parts = shlex.split(line)
        except ValueError as e:
            print(color(f"Parse error: {e}", C.RED))
            return

        if not parts:
            return
        cmd = parts[0].lower()
        args = parts[1:]

        handlers = {
            # Process
            "ps": self.cmd_ps,
            "fork": self.cmd_fork,
            "kill": self.cmd_kill,
            "block": self.cmd_block,
            "wake": self.cmd_wake,
            "schedule": self.cmd_schedule,
            "pinfo": self.cmd_pinfo,
            "pstats": self.cmd_pstats,
            "quantum": self.cmd_quantum,
            # Memory
            "memmap": self.cmd_memmap,
            "memstats": self.cmd_memstats,
            "membar": self.cmd_membar,
            # File system
            "ls": self.cmd_ls,
            "pwd": self.cmd_pwd,
            "cd": self.cmd_cd,
            "mkdir": self.cmd_mkdir,
            "touch": self.cmd_touch,
            "write": self.cmd_write,
            "append": self.cmd_append,
            "cat": self.cmd_cat,
            "rm": self.cmd_rm,
            "cp": self.cmd_cp,
            "mv": self.cmd_mv,
            "find": self.cmd_find,
            "stat": self.cmd_stat,
            "tree": self.cmd_tree,
            # I/O
            "lsdev": self.cmd_lsdev,
            "devlog": self.cmd_devlog,
            "devstatus": self.cmd_devstatus,
            "adddev": self.cmd_adddev,
            "rmdev": self.cmd_rmdev,
            "io": self.cmd_io,
            "iorun": self.cmd_iorun,
            "iorunall": self.cmd_iorunall,
            "irqlog": self.cmd_irqlog,
            "iostats": self.cmd_iostats,
            # Shell
            "help": self.cmd_help,
            "sysinfo": self.cmd_sysinfo,
            "clear": self.cmd_clear,
            "history": self.cmd_history,
            "exit": self.cmd_exit,
            "quit": self.cmd_exit,
        }

        handler = handlers.get(cmd)
        if handler:
            handler(args)
        else:
            print(color(f"simos: command not found: '{cmd}'. Type 'help' for commands.", C.RED))

    # ─────────────────────── PROCESS ───────────────────────

    def cmd_ps(self, args):
        show_all = "-a" in args
        rows = self.pm.all_processes() if show_all else self.pm.list_processes()
        if not rows:
            print(color("  No processes.", C.DIM))
            return
        headers = ["PID", "Name", "State", "Priority", "Burst", "Remaining", "CPU Used", "Memory(KB)", "Mem Addr"]
        print(table(headers, rows))

    def cmd_fork(self, args):
        if not args:
            print(color("Usage: fork <name> [priority] [burst] [mem_kb]", C.YELLOW))
            return
        name = args[0]
        priority = int(args[1]) if len(args) > 1 else 1
        burst = int(args[2]) if len(args) > 2 else None
        mem_kb = int(args[3]) if len(args) > 3 else 64
        pid, msg = self.pm.create_process(name, priority, burst, mem_kb)
        if pid is None:
            print(color(f"Error: {msg}", C.RED))
        else:
            print(color(f"✓ {msg}", C.GREEN))

    def cmd_kill(self, args):
        if not args:
            print(color("Usage: kill <pid>", C.YELLOW)); return
        try:
            pid = int(args[0])
        except ValueError:
            print(color("PID must be a number.", C.RED)); return
        ok, msg = self.pm.terminate_process(pid)
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_block(self, args):
        if not args:
            print(color("Usage: block <pid>", C.YELLOW)); return
        try:
            pid = int(args[0])
        except ValueError:
            print(color("PID must be a number.", C.RED)); return
        reason = args[1] if len(args) > 1 else "I/O"
        ok, msg = self.pm.block_process(pid, reason)
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_wake(self, args):
        if not args:
            print(color("Usage: wake <pid>", C.YELLOW)); return
        try:
            pid = int(args[0])
        except ValueError:
            print(color("PID must be a number.", C.RED)); return
        ok, msg = self.pm.wake_process(pid)
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_schedule(self, args):
        n = int(args[0]) if args else 1
        output = self.pm.schedule(n)
        if output:
            for line in output:
                print(color(line, C.CYAN))
        else:
            print(color(f"Scheduled {n} tick(s). No active processes.", C.DIM))

    def cmd_pinfo(self, args):
        if not args:
            print(color("Usage: pinfo <pid>", C.YELLOW)); return
        try:
            pid = int(args[0])
        except ValueError:
            print(color("PID must be a number.", C.RED)); return
        pcb = self.pm.get_process(pid)
        if not pcb:
            print(color(f"PID {pid} not found.", C.RED)); return
        print(color(f"\n  Process Info — PID {pid}", C.BOLD))
        for k, v in pcb.to_dict().items():
            print(f"    {color(k+':', C.CYAN)} {v}")
        if pcb.io_waiting_for:
            print(f"    {color('Waiting for:', C.CYAN)} {pcb.io_waiting_for}")
        print()

    def cmd_pstats(self, args):
        stats = self.pm.get_stats()
        print(color("\n  Process Manager Stats", C.BOLD))
        for k, v in stats.items():
            print(f"    {color(k+':', C.CYAN)} {v}")
        print()

    def cmd_quantum(self, args):
        if not args:
            print(color(f"Current quantum: {self.pm.time_quantum}", C.CYAN)); return
        try:
            n = int(args[0])
            self.pm.time_quantum = max(1, n)
            print(color(f"✓ Time quantum set to {self.pm.time_quantum}.", C.GREEN))
        except ValueError:
            print(color("Quantum must be a number.", C.RED))

    # ─────────────────────── MEMORY ───────────────────────

    def cmd_memmap(self, args):
        blocks = self.memory.get_map()
        rows = []
        for b in blocks:
            rows.append({
                "Start": f"0x{b.start:04X}",
                "End": f"0x{b.end:04X}",
                "Size(KB)": b.size,
                "Status": color("FREE", C.GREEN) if b.is_free else color(f"PID={b.pid}", C.YELLOW),
            })
        headers = ["Start", "End", "Size(KB)", "Status"]
        print(color("\n  Memory Map", C.BOLD))
        print(table(headers, rows))

    def cmd_memstats(self, args):
        stats = self.memory.get_stats()
        print(color("\n  Memory Statistics", C.BOLD))
        for k, v in stats.items():
            print(f"    {color(k+':', C.CYAN)} {v}")
        print()

    def cmd_membar(self, args):
        bar = self.memory.render_bar()
        stats = self.memory.get_stats()
        print(f"\n  {color('Memory Usage:', C.BOLD)} [{color(bar, C.YELLOW)}]")
        print(f"  {stats['Used']} used / {stats['Free']} free  ({stats['Usage %']})\n")

    # ─────────────────────── FILE SYSTEM ───────────────────────

    def cmd_ls(self, args):
        path = args[0] if args else None
        items, err = self.fs.ls(path)
        if err:
            print(color(f"Error: {err}", C.RED)); return
        if not items:
            print(color("  (empty directory)", C.DIM)); return
        headers = ["Name", "Type", "Size", "Permissions", "Owner", "Modified"]
        for item in items:
            name = item["Name"]
            if item["Type"] == "DIR":
                item["Name"] = color(name, C.CYAN, C.BOLD)
            else:
                item["Name"] = color(name, C.WHITE)
        print(table(headers, items))

    def cmd_pwd(self, args):
        print(color(self.fs.pwd(), C.YELLOW))

    def cmd_cd(self, args):
        path = args[0] if args else "/"
        ok, err = self.fs.cd(path)
        if not ok:
            print(color(f"Error: {err}", C.RED))

    def cmd_mkdir(self, args):
        if not args:
            print(color("Usage: mkdir <path>", C.YELLOW)); return
        ok, msg = self.fs.mkdir(args[0])
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_touch(self, args):
        if not args:
            print(color("Usage: touch <file>", C.YELLOW)); return
        ok, msg = self.fs.touch(args[0])
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_write(self, args):
        if len(args) < 2:
            print(color("Usage: write <file> <content>", C.YELLOW)); return
        ok, msg = self.fs.write(args[0], " ".join(args[1:]))
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_append(self, args):
        if len(args) < 2:
            print(color("Usage: append <file> <content>", C.YELLOW)); return
        ok, msg = self.fs.write(args[0], " ".join(args[1:]), append=True)
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_cat(self, args):
        if not args:
            print(color("Usage: cat <file>", C.YELLOW)); return
        content, err = self.fs.read(args[0])
        if err:
            print(color(f"Error: {err}", C.RED)); return
        print(content)

    def cmd_rm(self, args):
        if not args:
            print(color("Usage: rm [-r] <path>", C.YELLOW)); return
        recursive = "-r" in args
        path_args = [a for a in args if a != "-r"]
        if not path_args:
            print(color("Usage: rm [-r] <path>", C.YELLOW)); return
        ok, msg = self.fs.rm(path_args[0], recursive=recursive)
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_cp(self, args):
        if len(args) < 2:
            print(color("Usage: cp <src> <dst>", C.YELLOW)); return
        ok, msg = self.fs.cp(args[0], args[1])
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_mv(self, args):
        if len(args) < 2:
            print(color("Usage: mv <src> <dst>", C.YELLOW)); return
        ok, msg = self.fs.mv(args[0], args[1])
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_find(self, args):
        if not args:
            print(color("Usage: find <name>", C.YELLOW)); return
        results = self.fs.find(args[0])
        if results:
            for r in results:
                print(color(r, C.CYAN))
        else:
            print(color("  No matches found.", C.DIM))

    def cmd_stat(self, args):
        if not args:
            print(color("Usage: stat <path>", C.YELLOW)); return
        info, err = self.fs.stat(args[0])
        if err:
            print(color(f"Error: {err}", C.RED)); return
        print(color(f"\n  Stat — {args[0]}", C.BOLD))
        for k, v in info.items():
            print(f"    {color(k+':', C.CYAN)} {v}")
        print()

    def cmd_tree(self, args):
        lines = self.fs.get_tree()
        print(color("\n  Filesystem Tree", C.BOLD))
        for line in lines:
            print("  " + line)
        print()

    # ─────────────────────── I/O ───────────────────────

    def cmd_lsdev(self, args):
        rows = self.io.list_devices()
        for r in rows:
            s = r["Status"]
            if s == "IDLE":    r["Status"] = color(s, C.GREEN)
            elif s == "BUSY":  r["Status"] = color(s, C.YELLOW)
            elif s == "ERROR": r["Status"] = color(s, C.RED)
            elif s == "OFFLINE": r["Status"] = color(s, C.DIM)
        headers = ["Name", "Type", "Status", "Queue", "Completed", "Errors"]
        print(table(headers, rows))

    def cmd_devlog(self, args):
        if not args:
            print(color("Usage: devlog <device>", C.YELLOW)); return
        log, err = self.io.get_device_log(args[0])
        if err:
            print(color(f"Error: {err}", C.RED)); return
        if not log:
            print(color("  (no log entries)", C.DIM)); return
        for entry in log:
            print(color(f"  {entry}", C.DIM))

    def cmd_devstatus(self, args):
        if len(args) < 2:
            print(color("Usage: devstatus <device> <IDLE|BUSY|ERROR|OFFLINE>", C.YELLOW)); return
        ok, msg = self.io.set_device_status(args[0], args[1])
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_adddev(self, args):
        if len(args) < 2:
            print(color("Usage: adddev <name> <type>", C.YELLOW)); return
        ok, msg = self.io.add_device(args[0], args[1])
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_rmdev(self, args):
        if not args:
            print(color("Usage: rmdev <name>", C.YELLOW)); return
        ok, msg = self.io.remove_device(args[0])
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_io(self, args):
        if len(args) < 3:
            print(color("Usage: io <device> <pid> <operation> [data]", C.YELLOW)); return
        device, pid_str, op = args[0], args[1], args[2]
        data = args[3] if len(args) > 3 else None
        try:
            pid = int(pid_str)
        except ValueError:
            print(color("PID must be a number.", C.RED)); return
        ok, msg = self.io.request_io(device, pid, op, data)
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"Error: {msg}", C.RED))

    def cmd_iorun(self, args):
        if not args:
            print(color("Usage: iorun <device>", C.YELLOW)); return
        ok, msg = self.io.process_device(args[0])
        print(color(f"✓ {msg}", C.GREEN) if ok else color(f"  {msg}", C.DIM))

    def cmd_iorunall(self, args):
        results = self.io.process_all()
        if results:
            for r in results:
                print(color(f"  {r}", C.CYAN))
        else:
            print(color("  No pending I/O requests.", C.DIM))

    def cmd_irqlog(self, args):
        if not self.io.interrupt_log:
            print(color("  (no interrupts yet)", C.DIM)); return
        for entry in self.io.interrupt_log:
            print(color(f"  ⚡ {entry}", C.MAGENTA))

    def cmd_iostats(self, args):
        stats = self.io.get_stats()
        print(color("\n  I/O Statistics", C.BOLD))
        for k, v in stats.items():
            print(f"    {color(k+':', C.CYAN)} {v}")
        print()

    # ─────────────────────── SHELL ───────────────────────

    def cmd_help(self, args):
        filter_map = {
            "proc": "PROCESS MANAGEMENT",
            "mem": "MEMORY MANAGEMENT",
            "fs": "FILE SYSTEM",
            "io": "I/O DEVICES",
            "shell": "SHELL",
        }
        sections = HELP_TEXT
        if args and args[0] in filter_map:
            key = filter_map[args[0]]
            sections = {key: HELP_TEXT[key]}

        for section, commands in sections.items():
            print(color(f"\n  ── {section} ──", C.CYAN, C.BOLD))
            for cmd, desc in commands.items():
                print(f"    {color(cmd, C.YELLOW):<50} {color(desc, C.DIM)}")
        print()

    def cmd_sysinfo(self, args):
        mem = self.memory.get_stats()
        proc = self.pm.get_stats()
        io = self.io.get_stats()
        print(color("\n  ┌─ SimOS System Information ─────────────────────┐", C.CYAN))
        print(color("  │ PROCESS MANAGER", C.BOLD))
        for k, v in proc.items():
            print(f"  │   {color(k+':', C.CYAN)} {v}")
        print(color("  │ MEMORY", C.BOLD))
        bar = self.memory.render_bar(40)
        print(f"  │   [{color(bar, C.YELLOW)}]")
        for k, v in mem.items():
            print(f"  │   {color(k+':', C.CYAN)} {v}")
        print(color("  │ I/O DEVICES", C.BOLD))
        for k, v in io.items():
            print(f"  │   {color(k+':', C.CYAN)} {v}")
        print(color("  └────────────────────────────────────────────────┘\n", C.CYAN))

    def cmd_clear(self, args):
        os.system("clear" if os.name != "nt" else "cls")

    def cmd_history(self, args):
        for i, cmd in enumerate(self.history, 1):
            print(f"  {color(str(i).rjust(4), C.DIM)}  {cmd}")

    def cmd_exit(self, args):
        print(color("\n  Goodbye from SimOS. Shutting down...\n", C.CYAN))
        self.running = False
        sys.exit(0)
