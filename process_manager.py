"""
Process Management Module
- PCB (Process Control Block)
- Process scheduling (Round Robin)
- Process creation, termination, blocking, waking
"""

import time
import random
from collections import deque
from enum import Enum


class ProcessState(Enum):
    NEW = "NEW"
    READY = "READY"
    RUNNING = "RUNNING"
    BLOCKED = "BLOCKED"
    TERMINATED = "TERMINATED"


class PCB:
    """Process Control Block"""
    _pid_counter = 1

    def __init__(self, name, priority=1, burst_time=None, memory_required=64):
        self.pid = PCB._pid_counter
        PCB._pid_counter += 1
        self.name = name
        self.state = ProcessState.NEW
        self.priority = priority
        self.burst_time = burst_time if burst_time else random.randint(5, 20)
        self.remaining_time = self.burst_time
        self.memory_required = memory_required  # KB
        self.memory_address = None
        self.created_at = time.time()
        self.started_at = None
        self.finished_at = None
        self.cpu_time_used = 0
        self.waiting_time = 0
        self.io_waiting_for = None

    def to_dict(self):
        return {
            "PID": self.pid,
            "Name": self.name,
            "State": self.state.value,
            "Priority": self.priority,
            "Burst": self.burst_time,
            "Remaining": self.remaining_time,
            "CPU Used": self.cpu_time_used,
            "Memory(KB)": self.memory_required,
            "Mem Addr": f"0x{self.memory_address:04X}" if self.memory_address else "N/A",
        }


class ProcessManager:
    def __init__(self, memory_manager=None):
        self.processes = {}          # pid -> PCB
        self.ready_queue = deque()
        self.blocked_queue = []
        self.running_process = None
        self.memory_manager = memory_manager
        self.time_quantum = 4        # Round Robin quantum
        self.tick = 0
        self.log = []

    def _log(self, msg):
        entry = f"[Tick {self.tick:04d}] {msg}"
        self.log.append(entry)
        return entry

    def create_process(self, name, priority=1, burst_time=None, memory_kb=64):
        pcb = PCB(name, priority, burst_time, memory_kb)

        # Allocate memory
        if self.memory_manager:
            addr = self.memory_manager.allocate(pcb.pid, pcb.memory_required)
            if addr is None:
                return None, f"Not enough memory to create process '{name}' (needs {memory_kb} KB)"
            pcb.memory_address = addr

        pcb.state = ProcessState.READY
        self.processes[pcb.pid] = pcb
        self.ready_queue.append(pcb.pid)
        msg = self._log(f"Process '{name}' (PID={pcb.pid}) created → READY")
        return pcb.pid, msg

    def terminate_process(self, pid):
        if pid not in self.processes:
            return False, f"PID {pid} not found."
        pcb = self.processes[pid]
        if pcb.state == ProcessState.RUNNING:
            self.running_process = None
        if pid in self.ready_queue:
            self.ready_queue.remove(pid)
        if pid in self.blocked_queue:
            self.blocked_queue.remove(pid)

        pcb.state = ProcessState.TERMINATED
        pcb.finished_at = time.time()

        if self.memory_manager and pcb.memory_address is not None:
            self.memory_manager.free(pid)

        msg = self._log(f"Process '{pcb.name}' (PID={pid}) terminated.")
        return True, msg

    def block_process(self, pid, reason="I/O"):
        if pid not in self.processes:
            return False, f"PID {pid} not found."
        pcb = self.processes[pid]
        if pcb.state not in (ProcessState.RUNNING, ProcessState.READY):
            return False, f"Cannot block process in state {pcb.state.value}"
        if pcb.state == ProcessState.RUNNING:
            self.running_process = None
        if pid in self.ready_queue:
            self.ready_queue.remove(pid)
        pcb.state = ProcessState.BLOCKED
        pcb.io_waiting_for = reason
        self.blocked_queue.append(pid)
        msg = self._log(f"Process '{pcb.name}' (PID={pid}) BLOCKED waiting for {reason}")
        return True, msg

    def wake_process(self, pid):
        if pid not in self.processes:
            return False, f"PID {pid} not found."
        pcb = self.processes[pid]
        if pcb.state != ProcessState.BLOCKED:
            return False, f"Process PID={pid} is not blocked."
        self.blocked_queue.remove(pid)
        pcb.state = ProcessState.READY
        pcb.io_waiting_for = None
        self.ready_queue.append(pid)
        msg = self._log(f"Process '{pcb.name}' (PID={pid}) woken → READY")
        return True, msg

    def schedule(self, ticks=1):
        """Run Round Robin scheduler for N ticks"""
        output = []
        for _ in range(ticks):
            self.tick += 1

            # If nothing is running, pick next from ready queue
            if self.running_process is None:
                if self.ready_queue:
                    pid = self.ready_queue.popleft()
                    pcb = self.processes[pid]
                    pcb.state = ProcessState.RUNNING
                    if pcb.started_at is None:
                        pcb.started_at = time.time()
                    self.running_process = pid
                    output.append(self._log(f"Scheduler: PID={pid} ({pcb.name}) → RUNNING"))

            if self.running_process is not None:
                pcb = self.processes[self.running_process]
                pcb.remaining_time -= 1
                pcb.cpu_time_used += 1

                # Check if process finished
                if pcb.remaining_time <= 0:
                    pcb.state = ProcessState.TERMINATED
                    pcb.finished_at = time.time()
                    if self.memory_manager and pcb.memory_address is not None:
                        self.memory_manager.free(self.running_process)
                    output.append(self._log(f"PID={self.running_process} ({pcb.name}) finished execution."))
                    self.running_process = None
                # Preempt after quantum
                elif pcb.cpu_time_used % self.time_quantum == 0:
                    pcb.state = ProcessState.READY
                    self.ready_queue.append(self.running_process)
                    output.append(self._log(f"PID={self.running_process} ({pcb.name}) preempted → back to READY"))
                    self.running_process = None

            # Update waiting times for ready processes
            for pid in self.ready_queue:
                self.processes[pid].waiting_time += 1

        return output

    def list_processes(self):
        return [p.to_dict() for p in self.processes.values()
                if p.state != ProcessState.TERMINATED]

    def all_processes(self):
        return [p.to_dict() for p in self.processes.values()]

    def get_process(self, pid):
        return self.processes.get(pid)

    def get_stats(self):
        total = len(self.processes)
        states = {}
        for p in self.processes.values():
            s = p.state.value
            states[s] = states.get(s, 0) + 1
        return {
            "Total Processes": total,
            "Running": states.get("RUNNING", 0),
            "Ready": states.get("READY", 0),
            "Blocked": states.get("BLOCKED", 0),
            "Terminated": states.get("TERMINATED", 0),
            "Current Tick": self.tick,
            "Time Quantum": self.time_quantum,
        }
