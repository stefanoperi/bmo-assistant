"""
🎙️ Audio Preprocessor - Mejora de señal antes de STT
Diseñado para ser liviano y compatible con Raspberry Pi
"""

import numpy as np
from scipy import signal


class AudioPreprocessor:
    def __init__(self, sample_rate: int = 16000):
        self.sample_rate = sample_rate
        
        # High-pass filter: elimina todo bajo 80Hz (ruidos mecánicos, hum eléctrico)
        # butterworth orden 4, corte en 80Hz
        self._hp_b, self._hp_a = signal.butter(
            4, 80.0 / (sample_rate / 2), btype='high'
        )
        
        # Pre-énfasis: coeficiente estándar para ASR
        # Refuerza frecuencias altas donde está la inteligibilidad de la voz
        self._pre_emphasis = 0.97
    
    def process(self, audio_float32: np.ndarray) -> np.ndarray:
        """
        Aplica el pipeline completo.
        Entrada/salida: float32 normalizado [-1.0, 1.0]
        """
        if len(audio_float32) == 0:
            return audio_float32
        
        audio = audio_float32.copy()
        
        # 1. High-pass filter
        audio = signal.lfilter(self._hp_b, self._hp_a, audio)
        
        # 2. Pre-énfasis
        audio = np.append(audio[0], audio[1:] - self._pre_emphasis * audio[:-1])
        
        # 3. Normalización RMS (objetivo: RMS ~ 0.1)
        rms = np.sqrt(np.mean(audio ** 2))
        if rms > 1e-6:  # evita división por cero en silencio
            audio = audio * (0.1 / rms)
        
        # 4. Clip para no saturar
        audio = np.clip(audio, -1.0, 1.0)
        
        return audio.astype(np.float32)