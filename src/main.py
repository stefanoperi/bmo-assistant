#!/usr/bin/env python3
"""
  BMO - Main
"""

import sys
import time
import signal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.bmo import BMO

bmo = None

def signal_handler(signum, frame):
    print("\n🛑 Ctrl+C detectado")
    if bmo:
        bmo.stop()
    sys.exit(0)

def main():
    global bmo
    
    print("🤖 BMO ASSISTANT")
    print("=" * 40)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    bmo = BMO()
    bmo.start()
    
    print("💡 Presiona Ctrl+C para salir")
    print("=" * 40)
    
    while True:
        time.sleep(1)

if __name__ == "__main__":
    main()


