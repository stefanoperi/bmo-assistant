from faster_whisper import WhisperModel
import numpy as np

from src.audio.AudioPreprocessor import AudioPreprocessor

class WhisperSTTEngine:
    def __init__(self, model_path="small", language="en"):
        # device="cpu", compute_type="int8" es lo ideal para Raspberry Pi
        self.model = WhisperModel(
            model_path,
            device="cpu",
            compute_type="int8",
            cpu_threads=4,
            download_root="./models/whisper",
        )
        self.preprocessor = AudioPreprocessor(sample_rate=16000) 
        self.language = language
        
        # Warmup: evita que la primera transcripción real sea lenta
        dummy = np.zeros(16000, dtype=np.float32)
        list(self.model.transcribe(dummy, language=self.language)[0])

        print("✅ Whisper model loaded successfully")

    def transcribe(self, audio_data, interrupt_controller):
        # 1. Antes de empezar, ¿nos interrumpieron?
        if interrupt_controller.is_interrupted():
            return ""

        # Convertir bytes a float32 si vienen como bytes
        if isinstance(audio_data, bytes):
            audio_np = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
        else:
            audio_np = audio_data

        audio_np = self.preprocessor.process(audio_np)
        # 2. Transcripción
        try:
            # segments es un GENERADOR — procesa segmento a segmento
            segments, _ = self.model.transcribe(
                audio_np,
                language=self.language,
                beam_size=5,                    
                best_of=5,
                temperature=0.0,
                condition_on_previous_text=False,  # evita alucinaciones en frases cortas
                initial_prompt="BMO", 
                no_speech_threshold=0.6,           # descarta si Whisper duda que haya voz
                log_prob_threshold=-1.0,           # descarta segmentos de baja confianza
                compression_ratio_threshold=2.4,   # detecta texto repetitivo (alucinación típica)
                vad_filter=True,                  
                vad_parameters=dict(
                min_silence_duration_ms=300,    # no corta frases pausadas
                speech_pad_ms=200,              # padding alrededor del habla
                )
            )
        except Exception as e:
            print(f"Error in transcribe: {e}")
            return ""

        full_text = ""
        for segment in segments:
            # 3. Revisamos interrupción entre segmentos
            if interrupt_controller.is_interrupted():
                return ""
            full_text += segment.text

        return full_text.strip()