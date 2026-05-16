#!/usr/bin/env python3
"""
SimOS - A Terminal-Based Operating System Simulator
Simulates: Process Management, Memory Management, File System, I/O Device Management
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from shell import Shell

def main():
    shell = Shell()
    shell.run()

if __name__ == "__main__":
    main()
