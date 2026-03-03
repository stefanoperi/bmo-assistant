import io
import wave
import numpy as np
from piper.voice import PiperVoice

class PiperTTSEngine:
    def __init__(self, model_path="models/tts/en/en_GB-semaine-medium.onnx", config_path="models/tts/en/en_GB-semaine-medium.onnx.json"):
        self.voice = PiperVoice.load(model_path, config_path)
        self.sample_rate = self.voice.config.sample_rate  # tasa real del modelo
        print(f"🔊 Piper sample_rate real: {self.sample_rate}")  

    def synthesize(self, text, apply_effect=True):
        """Converts text to audio (raw PCM bytes)"""
        # audio_stream() is the correct Piper method. It yields raw int16 PCM chunks.
        audio_chunks = []
        for chunk in self.voice.audio_stream(text):
            audio_chunks.append(chunk)
            
        raw_audio = b"".join(audio_chunks)
        
        if not raw_audio:
            print("⚠️ Warning: No audio generated.")
            return b""

        return raw_audio

    def _apply_bmo_effect(self, wav_buffer):
        """Sube el tono un 30% usando numpy, sin ffprobe"""
        with wave.open(wav_buffer, "rb") as wf:
            frames = wf.readframes(wf.getnframes())

        audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
        original_len = len(audio)
        
        # Remuestrear a 1/1.3 del tamaño original → sube el tono
        new_len = int(original_len / 1.3)
        indices = np.linspace(0, original_len - 1, new_len)
        pitched = np.interp(indices, np.arange(original_len), audio)
        
        return np.clip(pitched, -32768, 32767).astype(np.int16).tobytes()