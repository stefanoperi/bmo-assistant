"""
🚨 Control de interrupciones
"""

import threading


class InterruptController:
    
    def __init__(self):
        self._flag = threading.Event()
    
    def set_interrupt(self):
        self._flag.set()
        print("🚩 Interrupción activada")
    
    def clear_interrupt(self):
        if self._flag.is_set():
            self._flag.clear()
            print("🏴 Interrupción limpiada")
    
    def is_interrupted(self):
        return self._flag.is_set()