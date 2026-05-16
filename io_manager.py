"""
I/O Device Management Module
- Device registry (keyboard, disk, printer, network, display)
- Device status tracking: IDLE / BUSY / ERROR / OFFLINE
- I/O request queue per device
- Interrupt simulation
"""

import time
import random
from enum import Enum
from collections import deque


class DeviceStatus(Enum):
    IDLE = "IDLE"
    BUSY = "BUSY"
    ERROR = "ERROR"
    OFFLINE = "OFFLINE"


class DeviceType(Enum):
    INPUT = "INPUT"
    OUTPUT = "OUTPUT"
    STORAGE = "STORAGE"
    NETWORK = "NETWORK"
    DISPLAY = "DISPLAY"


class IORequest:
    _req_counter = 1

    def __init__(self, pid, operation, data=None):
        self.req_id = IORequest._req_counter
        IORequest._req_counter += 1
        self.pid = pid
        self.operation = operation
        self.data = data
        self.created_at = time.time()
        self.completed_at = None
        self.status = "PENDING"
        self.result = None

    def to_dict(self):
        return {
            "ReqID": self.req_id,
            "PID": self.pid,
            "Op": self.operation,
            "Data": str(self.data)[:20] if self.data else "-",
            "Status": self.status,
        }


class Device:
    def __init__(self, name, device_type, speed_ms=100):
        self.name = name
        self.device_type = device_type
        self.status = DeviceStatus.IDLE
        self.speed_ms = speed_ms
        self.queue = deque()
        self.current_request = None
        self.total_requests = 0
        self.completed_requests = 0
        self.error_count = 0
        self.log = []

    def enqueue(self, request):
        self.queue.append(request)
        self.log.append(f"Req#{request.req_id} from PID={request.pid} queued.")

    def process_next(self):
        """Simulate processing one request"""
        if self.status == DeviceStatus.OFFLINE:
            return None, "Device is offline."
        if self.status == DeviceStatus.BUSY:
            return None, "Device is busy."
        if not self.queue:
            return None, "No pending requests."

        req = self.queue.popleft()
        self.current_request = req
        self.status = DeviceStatus.BUSY
        self.total_requests += 1

        # Simulate processing (instant for simulation)
        req.status = "PROCESSING"

        # Randomly fail 5% of the time
        if random.random() < 0.05:
            req.status = "ERROR"
            req.result = "Device error"
            self.error_count += 1
            self.status = DeviceStatus.ERROR
            self.log.append(f"Req#{req.req_id} ERROR on {self.name}")
        else:
            req.status = "COMPLETED"
            req.completed_at = time.time()
            req.result = f"OK: {self.name} processed '{req.operation}'"
            self.completed_requests += 1
            self.status = DeviceStatus.IDLE
            self.log.append(f"Req#{req.req_id} completed by {self.name}")

        self.current_request = None
        return req, req.result

    def set_status(self, status: DeviceStatus):
        old = self.status
        self.status = status
        self.log.append(f"Status changed: {old.value} → {status.value}")

    def to_dict(self):
        return {
            "Name": self.name,
            "Type": self.device_type.value,
            "Status": self.status.value,
            "Queue": len(self.queue),
            "Completed": self.completed_requests,
            "Errors": self.error_count,
        }


class IOManager:
    def __init__(self, process_manager=None):
        self.devices = {}
        self.process_manager = process_manager
        self._init_devices()
        self.interrupt_log = []

    def _init_devices(self):
        defaults = [
            ("keyboard", DeviceType.INPUT, 10),
            ("disk0", DeviceType.STORAGE, 200),
            ("disk1", DeviceType.STORAGE, 150),
            ("printer", DeviceType.OUTPUT, 500),
            ("network", DeviceType.NETWORK, 300),
            ("display", DeviceType.DISPLAY, 16),
        ]
        for name, dtype, speed in defaults:
            self.devices[name] = Device(name, dtype, speed)

    def list_devices(self):
        return [d.to_dict() for d in self.devices.values()]

    def add_device(self, name, dtype_str):
        type_map = {
            "input": DeviceType.INPUT, "output": DeviceType.OUTPUT,
            "storage": DeviceType.STORAGE, "network": DeviceType.NETWORK,
            "display": DeviceType.DISPLAY
        }
        dtype = type_map.get(dtype_str.lower(), DeviceType.INPUT)
        if name in self.devices:
            return False, f"Device '{name}' already exists."
        self.devices[name] = Device(name, dtype)
        return True, f"Device '{name}' ({dtype.value}) added."

    def remove_device(self, name):
        if name not in self.devices:
            return False, f"Device '{name}' not found."
        del self.devices[name]
        return True, f"Device '{name}' removed."

    def request_io(self, device_name, pid, operation, data=None):
        if device_name not in self.devices:
            return False, f"Device '{device_name}' not found."
        device = self.devices[device_name]
        if device.status == DeviceStatus.OFFLINE:
            return False, f"Device '{device_name}' is offline."

        req = IORequest(pid, operation, data)
        device.enqueue(req)

        # Block the process
        if self.process_manager:
            self.process_manager.block_process(pid, reason=device_name)

        return True, f"I/O request #{req.req_id} queued on '{device_name}' for PID={pid}."

    def process_device(self, device_name):
        if device_name not in self.devices:
            return False, f"Device '{device_name}' not found."
        device = self.devices[device_name]
        req, result = device.process_next()
        if req is None:
            return False, result

        # Fire interrupt: wake blocked process
        if req.status == "COMPLETED" and self.process_manager:
            ok, msg = self.process_manager.wake_process(req.pid)
            interrupt = f"IRQ: {device_name} completed req#{req.req_id} for PID={req.pid} → {msg}"
            self.interrupt_log.append(interrupt)
            return True, f"{result}\n  {interrupt}"
        return True, result

    def process_all(self):
        results = []
        for name, device in self.devices.items():
            while device.queue:
                req, result = device.process_next()
                if req and req.status == "COMPLETED" and self.process_manager:
                    self.process_manager.wake_process(req.pid)
                    self.interrupt_log.append(f"IRQ: {name} → PID={req.pid} woken")
                if result:
                    results.append(f"[{name}] {result}")
        return results

    def set_device_status(self, name, status_str):
        if name not in self.devices:
            return False, f"Device '{name}' not found."
        try:
            status = DeviceStatus[status_str.upper()]
        except KeyError:
            return False, f"Unknown status '{status_str}'. Options: IDLE, BUSY, ERROR, OFFLINE"
        self.devices[name].set_status(status)
        return True, f"Device '{name}' status set to {status.value}."

    def get_device_log(self, name):
        if name not in self.devices:
            return None, f"Device '{name}' not found."
        return self.devices[name].log, None

    def get_stats(self):
        total = len(self.devices)
        by_status = {}
        for d in self.devices.values():
            s = d.status.value
            by_status[s] = by_status.get(s, 0) + 1
        return {
            "Total Devices": total,
            **by_status,
            "Total Interrupts": len(self.interrupt_log),
        }
