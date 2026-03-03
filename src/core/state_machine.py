"""
🚦 Estados de BMO
"""

import time
from enum import Enum, auto


class BMOState(Enum):
    IDLE = auto()
    LISTENING = auto()
    THINKING = auto()
    SPEAKING = auto()


class StateMachine:
    
    def __init__(self):
        self._current_state = BMOState.IDLE
    
    @property
    def current_state(self):
        return self._current_state
    
    def transition_to(self, new_state):
        if new_state != self._current_state:
            old = self._current_state.name
            new = new_state.name
            print(f"🚦 {old} → {new}")
            self._current_state = new_state